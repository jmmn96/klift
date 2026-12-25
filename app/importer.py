"""Read lifts from a CSV file (ADR 0015).

The format is the export's (`GET /export/lifts.csv`), so an export can be imported again.
One row per set and a header row; columns may come in any order:

    date, exercise, weight_kg, reps                       required
    set, rpe, side, warmup, notes                         optional
    unit                                                  optional: s when `reps` holds seconds (ADR 0052)
    session, session_start, session_end                   optional (ADR 0016)

Rows become lift entries in file order. A new entry starts when the date, the exercise or the
session changes, or when `set` does not go up. Entries go into sessions by (date, session,
session_start, session_end); without those columns, one session per date. Session times are
ISO 8601 with a UTC offset. This module only parses and groups: it has no database access.
The API matches exercise names and writes the sessions and entries.
"""
from __future__ import annotations

import csv
import io
import re
from collections.abc import Callable, Hashable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from .catalogue import slugify

REQUIRED = ("date", "exercise", "weight_kg", "reps")
OPTIONAL = ("set", "unit", "rpe", "side", "warmup", "notes", "session", "session_start", "session_end")
COLUMNS = REQUIRED + OPTIONAL

MAX_BYTES = 2_000_000   # well under Lambda's 6 MB request limit
MAX_ROWS = 20_000       # one request has to finish inside the 29 s Lambda timeout
MAX_SETS = 60           # sets in one entry, the same limit as a lift entered by hand
MAX_WEIGHT = Decimal(1000)
MAX_NAME = 120
MAX_NOTES = 2000

_TRUE = {"y", "yes", "true", "1", "x"}
_FALSE = {"", "n", "no", "false", "0"}
_UNITS = {"": None, "reps": False, "rep": False, "s": True, "sec": True, "secs": True, "seconds": True}
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_CENT, _TENTH = Decimal("0.01"), Decimal("0.1")


@dataclass(frozen=True)
class Issue:
    row: int                 # line in the file; the header is row 1
    column: str | None
    message: str


@dataclass(frozen=True)
class Row:
    """One set, checked."""
    line: int
    performed_on: date
    exercise: str            # as written, with spaces tidied
    key: str                 # slugify(exercise): how names are matched
    set_no: int | None
    weight_kg: Decimal
    reps: int
    rpe: Decimal | None
    side: str | None
    is_warmup: bool
    notes: str
    session: str = ""                     # title
    session_start: datetime | None = None
    session_end: datetime | None = None
    timed: bool | None = None             # None: the file doesn't say

    def signature(self) -> tuple:
        return set_signature(self.weight_kg, self.reps, self.rpe, self.side, self.is_warmup)

    @property
    def session_key(self) -> tuple:
        return (self.performed_on, self.session, self.session_start, self.session_end)


@dataclass
class Draft:
    """One lift entry to create: an exercise on a day, with its sets in order."""
    line: int
    performed_on: date
    exercise: str
    key: str
    ident: Hashable
    rows: list[Row] = field(default_factory=list)

    @property
    def notes(self) -> str:
        seen: list[str] = []
        for r in self.rows:
            if r.notes and r.notes not in seen:
                seen.append(r.notes)
        return "; ".join(seen)

    def signature(self) -> tuple:
        return tuple(r.signature() for r in self.rows)

    @property
    def session_key(self) -> tuple:
        return self.rows[0].session_key


def set_signature(weight_kg, reps, rpe, side, is_warmup) -> tuple:
    """What makes two sets the same, for spotting lifts that are already in the log."""
    return (Decimal(weight_kg).quantize(_CENT), int(reps),
            None if rpe is None else Decimal(rpe).quantize(_TENTH), side or None, bool(is_warmup))


class CsvError(ValueError):
    """The file can't be read at all (encoding, header, size)."""

    def __init__(self, message: str, row: int = 1, column: str | None = None):
        super().__init__(message)
        self.issue = Issue(row, column, message)


def _decimal(raw: str) -> Decimal | None:
    try:
        d = Decimal(raw.replace(",", ".").replace(" ", ""))
    except InvalidOperation:
        return None
    return d if d.is_finite() else None


def _header(cells: list[str]) -> list[str]:
    names = [c.strip().lower() for c in cells]
    unknown = [n for n in names if n and n not in COLUMNS]
    if unknown:
        raise CsvError(f"Unknown column {', '.join(repr(n) for n in unknown)}. "
                       f"Use these names: {', '.join(COLUMNS)}")
    dupes = sorted({n for n in names if n and names.count(n) > 1})
    if dupes:
        raise CsvError(f"Column {', '.join(repr(n) for n in dupes)} appears twice")
    missing = [n for n in REQUIRED if n not in names]
    if missing:
        raise CsvError(f"Missing column {', '.join(repr(n) for n in missing)}. "
                       f"Required: {', '.join(REQUIRED)}")
    return names


def _delimiter(first_line: str) -> str:
    """Comma, or semicolon or tab as some spreadsheet apps save "CSV" in Europe."""
    if "," in first_line:
        return ","
    if ";" in first_line:
        return ";"
    return "\t" if "\t" in first_line else ","


def _row(line: int, v: dict[str, str], today: date, issues: list[Issue]) -> Row | None:
    errs: list[Issue] = []

    def bad(col: str, msg: str) -> None:
        errs.append(Issue(line, col, msg))

    performed_on = None
    if not v["date"]:
        bad("date", "Enter a date as YYYY-MM-DD")
    elif not _DATE.match(v["date"]):
        bad("date", f"'{v['date']}' is not a date as YYYY-MM-DD")
    else:
        try:
            performed_on = date.fromisoformat(v["date"])
        except ValueError:
            bad("date", f"'{v['date']}' is not a real date")
        else:
            if performed_on > today + timedelta(days=1):
                bad("date", f"{v['date']} is in the future")
            elif performed_on.year < 1900:
                bad("date", f"{v['date']} is before 1900")

    exercise = " ".join(v["exercise"].split())
    key = slugify(exercise)
    if not exercise:
        bad("exercise", "Enter the exercise")
    elif len(exercise) > MAX_NAME:
        bad("exercise", f"The exercise name is longer than {MAX_NAME} characters")
    elif not key:
        bad("exercise", "The exercise name needs letters or digits")

    weight = _decimal(v["weight_kg"])
    if weight is None or not 0 <= weight <= MAX_WEIGHT:
        bad("weight_kg", f"Enter kg from 0 to {MAX_WEIGHT}" + (" (0 for bodyweight)" if not v["weight_kg"] else ""))

    reps_d = _decimal(v["reps"])
    reps = int(reps_d) if reps_d is not None and reps_d == reps_d.to_integral_value() else None
    if reps is None or not 1 <= reps <= 1000:
        bad("reps", "Enter whole reps from 1 to 1000")

    unit = v["unit"].lower()
    if unit not in _UNITS:
        bad("unit", "The unit must be s for seconds, or empty for reps")

    set_no = None
    if v["set"]:
        s = _decimal(v["set"])
        if s is None or s != s.to_integral_value() or s < 1:
            bad("set", "The set number must be a whole number from 1")
        else:
            set_no = int(s)

    rpe = None
    if v["rpe"]:
        rpe = _decimal(v["rpe"])
        if rpe is None or not 1 <= rpe <= 10:
            bad("rpe", "RPE must be from 1 to 10, or empty")

    side = v["side"].upper() or None
    if side not in (None, "L", "R"):
        bad("side", "Side must be L, R or empty")

    wu = v["warmup"].lower()
    if wu not in _TRUE | _FALSE:
        bad("warmup", "Warm-up must be y or empty")

    notes = " ".join(v["notes"].split())
    if len(notes) > MAX_NOTES:
        bad("notes", f"Notes are longer than {MAX_NOTES} characters")

    session = " ".join(v["session"].split())
    if len(session) > MAX_NAME:
        bad("session", f"The session title is longer than {MAX_NAME} characters")
    times = {}
    for col in ("session_start", "session_end"):
        times[col] = None
        if v[col]:
            try:
                t = datetime.fromisoformat(v[col])
            except ValueError:
                bad(col, f"'{v[col]}' is not a time like 2026-12-18T12:18+00:00")
                continue
            if t.tzinfo is None:
                bad(col, f"Add the UTC offset to '{v[col]}', e.g. {v[col]}+00:00")
            else:
                times[col] = t
    if times["session_start"] and times["session_end"] and times["session_end"] < times["session_start"]:
        bad("session_end", "The session ends before it starts")

    if errs:
        issues.extend(errs)
        return None
    return Row(line=line, performed_on=performed_on, exercise=exercise, key=key, set_no=set_no,
               weight_kg=weight.quantize(_CENT, ROUND_HALF_UP), reps=reps,
               rpe=None if rpe is None else rpe.quantize(_TENTH, ROUND_HALF_UP),
               side=side, is_warmup=wu in _TRUE, notes=notes, session=session,
               session_start=times["session_start"], session_end=times["session_end"], timed=_UNITS[unit])


def parse(data: bytes, today: date) -> tuple[list[Row], list[Issue]]:
    """Check every row. Raises CsvError when the file as a whole can't be read."""
    if len(data) > MAX_BYTES:
        raise CsvError(f"The file is larger than {MAX_BYTES // 1_000_000} MB: split it into smaller files")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise CsvError("The file is not UTF-8 text. Save it as \"CSV UTF-8\" and try again") from None
    if not text.strip():
        raise CsvError("The file is empty")

    reader = csv.reader(io.StringIO(text, newline=""), delimiter=_delimiter(text.lstrip().split("\n", 1)[0]))
    header: list[str] | None = None
    rows: list[Row] = []
    issues: list[Issue] = []
    count = 0
    try:
        for cells in reader:
            if not any(c.strip() for c in cells):
                continue
            if header is None:
                header = _header(cells)
                continue
            count += 1
            if count > MAX_ROWS:
                raise CsvError(f"The file has more than {MAX_ROWS:,} sets: split it into smaller files",
                               row=reader.line_num)
            if len(cells) > len(header) and any(c.strip() for c in cells[len(header):]):
                issues.append(Issue(reader.line_num, None,
                                    f"{len(cells)} values but {len(header)} columns: put text with commas in quotes"))
                continue
            v = {n: "" for n in COLUMNS}
            v.update({n: c.strip() for n, c in zip(header, cells) if n})
            row = _row(reader.line_num, v, today, issues)
            if row:
                rows.append(row)
    except csv.Error as e:
        raise CsvError(f"The file is not valid CSV: {e}", row=reader.line_num) from None
    if header is None:
        raise CsvError("The file is empty")
    if not rows and not issues:
        raise CsvError("The file has a header but no sets")
    return rows, issues


def group(rows: list[Row], ident: Callable[[Row], Hashable]) -> tuple[list[Draft], list[Issue]]:
    """Turn sets into entries. `ident` says which exercise a row is (names and aliases of
    the same exercise give the same answer)."""
    drafts: list[Draft] = []
    issues: list[Issue] = []
    cur: Draft | None = None
    for r in rows:
        i = ident(r)
        last = cur.rows[-1] if cur else None
        same = (cur is not None and cur.performed_on == r.performed_on and cur.ident == i
                and cur.session_key == r.session_key
                and not (r.set_no is not None and last.set_no is not None and r.set_no <= last.set_no))
        if not same:
            cur = Draft(line=r.line, performed_on=r.performed_on, exercise=r.exercise, key=r.key, ident=i)
            drafts.append(cur)
        cur.rows.append(r)
    for d in drafts:
        if len(d.rows) > MAX_SETS:
            issues.append(Issue(d.line, None, f"{d.exercise} on {d.performed_on} has {len(d.rows)} sets; "
                                              f"the most in one lift is {MAX_SETS}"))
        if len(d.notes) > MAX_NOTES:
            issues.append(Issue(d.line, "notes", f"Notes for {d.exercise} on {d.performed_on} are longer "
                                                 f"than {MAX_NOTES} characters together"))
    return drafts, issues

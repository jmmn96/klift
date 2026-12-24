"""Migrations only add things (ADR 0004): they run while the previous version of the API is still live.

A file that has to break the rule says why, on a line that starts with `-- not only adding:`.
"""
import re
from pathlib import Path

import pytest

FILES = sorted((Path(__file__).parent.parent / "migrations").glob("*.sql"))
EXCUSE = re.compile(r"^-- not only adding: \S.{20,}", re.M)
BREAKS = {
    "drops something": r"\bDROP\s+(TABLE|COLUMN|CONSTRAINT|INDEX|VIEW|TYPE|SCHEMA|FUNCTION|DEFAULT)\b",
    "renames something": r"\bRENAME\b",
    "changes a type": r"\bALTER\s+(COLUMN\s+)?\w+\s+(SET\s+DATA\s+)?TYPE\b",
    "refuses empty values that were fine": r"\bSET\s+NOT\s+NULL\b",
    "deletes rows": r"\b(DELETE\s+FROM|TRUNCATE)\b",
    "takes a permission away": r"\bREVOKE\b",
    "adds a column that old code can't fill": r"\bADD\s+COLUMN\s+(?:(?!\bADD\s+COLUMN\b|\bDEFAULT\b)[^,;])*\bNOT\s+NULL\b(?:(?!\bDEFAULT\b)[^,;])*(?=[,;])",
}


def breaks(sql: str) -> list[str]:
    code = re.sub(r"--[^\n]*", "", sql)
    found = [what for what, pattern in BREAKS.items() if re.search(pattern, code, re.I)]
    new = {t.lower() for t in re.findall(r"\bCREATE\s+TABLE\s+(\w+)", code, re.I)}
    walled = re.findall(r"\bALTER\s+TABLE\s+(\w+)\s+ENABLE\s+ROW\s+LEVEL\s+SECURITY\b", code, re.I)
    if any(t.lower() not in new for t in walled):   # old code doesn't know a table made in this file
        found.append("hides rows from code that doesn't know")
    return found


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_a_migration_only_adds(path):
    sql = path.read_text()
    assert not breaks(sql) or EXCUSE.search(sql), f"{path.name} {', '.join(breaks(sql))}: see ADR 0004"


def test_numbers_are_unique_and_without_gaps():
    assert [int(p.name[:3]) for p in FILES] == list(range(1, len(FILES) + 1))


@pytest.mark.parametrize("sql,found", [
    ("ALTER TABLE runs DROP COLUMN notes;", 1), ("alter table runs rename to jogs;", 1), ("DELETE FROM runs;", 1),
    ("ALTER TABLE runs ALTER COLUMN kind TYPE integer;", 1), ("ALTER TABLE runs ALTER notes SET NOT NULL;", 1),
    ("ALTER TABLE runs ADD COLUMN shoes text NOT NULL;", 1), ("ALTER TABLE runs ADD COLUMN shoes text NOT NULL CHECK (shoes <> '');", 1),
    ("ALTER TABLE runs ADD COLUMN shoes text NOT NULL DEFAULT '';", 0), ("ALTER TABLE runs ADD COLUMN shoes text;", 0),
    ("ALTER TABLE runs ENABLE ROW LEVEL SECURITY;", 1), ("CREATE TABLE a (id int); ALTER TABLE runs ENABLE ROW LEVEL SECURITY;", 1),
    ("CREATE TABLE shoes (id int); ALTER TABLE shoes ENABLE ROW LEVEL SECURITY;", 0),
    ("-- DROP TABLE runs\nCREATE TABLE shoes (id int NOT NULL, run uuid REFERENCES runs (id) ON DELETE CASCADE);", 0),
])
def test_the_check_itself(sql, found):
    assert len(breaks(sql)) == found

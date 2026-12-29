"""Everything stored about one user: to take away, and to delete (ADR 0041).

Both follow the tables in app/models.py, so a new table with a `user_id` or an `owner_id` is included by itself.
A table under another one needs a line in UNDER. tests/test_mydata.py compares both with the database.
"""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from .models import Base, DeletedAccount, Exercise, LiftEntry, LiftSet, PlannedRunStep, PlannedWorkout, Routine, RoutineItem, RoutineSet, Wod

FORMAT = 1   # raise it when the shape of the file changes
_T = Base.metadata.tables
# table: (its parent, the column that points there, the name of the list in the parent)
UNDER = {
    LiftSet.__tablename__: (LiftEntry.__tablename__, "entry_id", "sets"),
    RoutineItem.__tablename__: (Routine.__tablename__, "routine_id", "items"),
    RoutineSet.__tablename__: (RoutineItem.__tablename__, "item_id", "sets"),
    PlannedRunStep.__tablename__: (PlannedWorkout.__tablename__, "workout_id", "steps"),
}


NOBODYS = {DeletedAccount.__tablename__}   # not the user's data: that an account is gone (ADR 0061)


def owned() -> list[tuple]:
    """(table, the column with the user), parents before what points at them."""
    pairs = [(t, t.c.get("user_id", t.c.get("owner_id"))) for t in Base.metadata.sorted_tables]
    return [(t, c) for t, c in pairs if c is not None]


def _plain(v):
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    return str(v)


def _under(db: Session, parent: str, ids) -> dict:
    """{parent id: {"sets": [...]}} for the tables under `parent`. `ids` is a query, not a list: a log can be long."""
    out: dict = defaultdict(dict)
    for name, (above, key, label) in UNDER.items():
        if above != parent:
            continue
        t = _T[name]
        deeper = _under(db, name, select(t.c.id).where(t.c[key].in_(ids)))
        for row in db.execute(select(t).where(t.c[key].in_(ids)).order_by(t.c[key], t.c.position)).mappings():
            d = {k: v for k, v in row.items() if k not in ("id", key) and v is not None}
            out[row[key]].setdefault(label, []).append(d | deeper.get(row["id"], {}))
    return out


def export(db: Session, user_id: str) -> bytes:
    """One JSON document. Empty values are left out; an exercise or a WOD gets its name next to its id."""
    names = {"exercise_id": dict(db.execute(select(Exercise.id, Exercise.name)).all()),
             "wod_id": dict(db.execute(select(Wod.id, Wod.name)).all())}

    def named(o):
        if isinstance(o, dict):
            for key, known in names.items():
                if key in o:
                    o[key.removesuffix("_id")] = known.get(o[key])
            for v in o.values():
                if isinstance(v, list):
                    for x in v:
                        named(x)
        return o
    doc: dict = {"klift_export": FORMAT, "exported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "units": "kg, m, s"}
    for t, who in owned():
        under = _under(db, t.name, select(t.c.id).where(who == user_id)) if "id" in t.c else {}
        order = [t.c[k] for k in ("performed_on", "measured_on", "planned_on", "created_at", "agreed_at") if k in t.c]
        doc[t.name] = [named({k: v for k, v in row.items() if k != who.name and v is not None} | under.get(row.get("id"), {}))
                       for row in db.execute(select(t).where(who == user_id).order_by(*order)).mappings()]
    return json.dumps(doc, default=_plain, ensure_ascii=False, separators=(",", ":")).encode()


def _ids(name: str, user_id: str):
    """A query for the ids of the user's rows in a table, through its parents when it has no user of its own."""
    t = _T[name]
    if name in UNDER:
        above, key, _ = UNDER[name]
        return select(t.c.id).where(t.c[key].in_(_ids(above, user_id)))
    return select(t.c.id).where(t.c.get("user_id", t.c.get("owner_id")) == user_id)


def delete_all(db: Session, user_id: str) -> None:
    """Every row of the user, what points at others first. The tables without a user are in it too: a routine and a WOD are
    only linked through routine_items, and without that link the order would be a guess."""
    who = {t.name: column for t, column in owned()}
    for t in reversed(Base.metadata.sorted_tables):
        if t.name in who:
            db.execute(delete(t).where(who[t.name] == user_id))
        elif t.name not in NOBODYS:
            above, key, _ = UNDER[t.name]
            db.execute(delete(t).where(t.c[key].in_(_ids(above, user_id))))
    db.commit()


def close_account(db: Session, user_id: str) -> None:
    """Everything, and a note that refuses the sign-ins there are now. One transaction: `delete_all` commits. Again is fine."""
    db.execute(insert(DeletedAccount).values(sub=user_id).on_conflict_do_update(index_elements=["sub"], set_={"deleted_at": func.now()}))
    delete_all(db, user_id)


def is_closed(db: Session, user_id: str, signed_in_at: datetime | None) -> bool:
    """Deleted after this sign-in. Someone who signs in later starts again."""
    return signed_in_at is not None and db.scalar(
        select(DeletedAccount.sub).where(DeletedAccount.sub == user_id, DeletedAccount.deleted_at >= signed_in_at)) is not None

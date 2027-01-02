"""No route may give or change another user's data (ADR 0039).

The routes come from the API itself. A new route without a case here fails `test_every_route_has_a_case`.
"""
import re
import uuid
from dataclasses import replace

import pytest
from sqlalchemy import create_engine, text

from app import auth, consent
from app.config import settings
from app.db import SessionLocal
from app.main import app

P = "/api/v1"
MARK = "ALICE-ONLY"
DAY = "2026-12-01"
CSV = {"content-type": "text/csv"}
AGREE = {"version": consent.VERSION, "old_enough": True, "in_offered_country": True, "health_data": True}
NO_ID = [None]   # a route that takes nothing from the caller that could point at someone else
SPOT = 40.41537  # only in Alice's routes (Retiro park): it may never reach Bob
ROUTE = {"by": "corners", "source": "drawn", "points": [[40.4153, -3.6845], [40.4170, -3.6830]]}   # what Bob sends
HERS = {**ROUTE, "points": [[SPOT, -3.6845], [40.4170, -3.6830]]}


def ok(r):
    assert r.status_code < 300, (r.status_code, r.text)
    return r.json() if r.content else None


def routes() -> list[tuple[str, str]]:
    paths = app.openapi()["paths"]
    found = [(m.upper(), p.removeprefix(P)) for p, ops in paths.items() if p.startswith(P) for m in ops]
    return sorted(found, key=lambda r: r in (("DELETE", "/me/data"), ("DELETE", "/me")))   # last: Bob needs his exercise for the others


def fill(client) -> dict:
    """One of everything, with MARK in every text."""
    ex = ok(client.post(f"{P}/exercises", json={"name": f"{MARK} lift"}))["id"]
    wod = ok(client.post(f"{P}/wods", json={"name": f"{MARK} wod", "score_type": "time", "description": MARK}))["id"]
    ses = ok(client.post(f"{P}/sessions", json={"performed_on": DAY, "title": MARK, "notes": MARK}))["id"]
    entry = ok(client.post(f"{P}/entries", json={"session_id": ses, "exercise_id": ex, "notes": MARK,
                                                 "sets": [{"weight_kg": 77.25, "reps": 3}]}))["id"]
    result = ok(client.post(f"{P}/wod-results", json={"session_id": ses, "wod_id": wod, "time_s": 100, "notes": MARK}))["id"]
    routine = ok(client.post(f"{P}/routines", json={"name": MARK, "items": [{"exercise_id": ex, "sets": [{"reps": 2}]}, {"wod_id": wod}]}))["id"]
    run = ok(client.post(f"{P}/runs", json={"performed_on": DAY, "distance_m": 5000, "duration_s": 1500, "title": MARK, "notes": MARK,
                                            "source": "health", "external_id": "run-1", "route": HERS}))["id"]
    activity = str(uuid.uuid4())
    ok(client.put(f"{P}/activities/{activity}", json={"performed_on": DAY, "kind": "other", "title": MARK, "notes": MARK}))
    ok(client.put(f"{P}/stretching/plan", json={"goal": "toe_touch", "days": [1], "started_on": DAY}))
    ok(client.put(f"{P}/stretching/checks/toe_touch/{DAY}", json={"cm": 14}))
    planned = ok(client.post(f"{P}/planned", json={"planned_on": "2026-12-28", "kind": "gym", "title": MARK, "routine_id": routine}))["id"]
    planned_run = ok(client.post(f"{P}/planned", json={"planned_on": "2026-12-29", "kind": "run", "title": MARK, "source": "klift",
                                                       "steps": [{"block": 1, "kind": "work", "distance_m": 1000}], "route": HERS}))["id"]
    ok(client.put(f"{P}/bodyweight/{DAY}", json={"weight_kg": 81.5}))
    ok(client.put(f"{P}/consent", json=AGREE))
    ok(client.put(f"{P}/settings", json={"rest_s": 200}))
    ok(client.put(f"{P}/exercises/{ex}/rest", json={"rest_s": 99}))
    ok(client.put(f"{P}/profile", json={"level": "runs", "runs_per_week": 3, "gym_days": [1]}))
    ok(client.put(f"{P}/gym-week", json={"days": [{"weekday": 1, "routine_id": routine, "starts_on": DAY}]}))
    imported = ok(client.post(f"{P}/import/lifts.csv?create_missing=true", headers=CSV,
                              content=f"date,exercise,weight_kg,reps\n2026-11-01,{MARK} imported,50,5\n"))["import_id"]
    return {"exercise_id": ex, "wod_id": wod, "session_id": ses, "entry_id": entry, "result_id": result, "routine_id": routine,
            "run_id": run, "activity_id": activity, "planned_id": planned, "planned_run_id": planned_run, "import_id": imported, "measured_on": DAY, "goal": "toe_touch"}


def cases(a: dict, mine: int) -> dict[tuple[str, str], list]:
    """What the other user sends to each route: Alice's ids (`a`) in the body too. `mine` is their own exercise."""
    one = [{"weight_kg": 1, "reps": 1}]
    gym = {"planned_on": "2026-12-28", "kind": "gym", "routine_id": a["routine_id"]}
    free = {"planned_on": "2026-12-28", "kind": "other"}
    jog = {"planned_on": "2026-12-28", "kind": "run", "route": ROUTE}
    reps = {"performed_on": DAY, "title": "x", "score_type": "reps", "reps": 1}
    return {
        ("POST", "/entries"): [{"session_id": a["session_id"], "exercise_id": mine, "sets": one},
                               {"performed_on": DAY, "exercise_id": a["exercise_id"], "sets": one}],
        ("PUT", "/entries/{entry_id}"): [{"session_id": a["session_id"], "exercise_id": mine, "sets": one},
                                         {"performed_on": DAY, "exercise_id": mine, "sets": one}],
        ("POST", "/wod-results"): [{**reps, "session_id": a["session_id"]}, {"performed_on": DAY, "wod_id": a["wod_id"], "time_s": 9}],
        ("PUT", "/wod-results/{result_id}"): [reps],
        ("POST", "/routines"): [{"name": "x", "items": [{"exercise_id": a["exercise_id"]}]},
                                {"name": "x", "items": [{"wod_id": a["wod_id"]}]}],
        ("PUT", "/routines/{routine_id}"): [{"name": "x", "items": [{"exercise_id": mine}]}],
        ("POST", "/planned"): [gym, free, jog],
        ("PUT", "/planned/{planned_id}"): [free, jog],
        ("POST", "/planned/batch"): [{"replace_from": "2020-01-01", "workouts": [free]}, {"workouts": [gym]}, {"workouts": [jog]}],
        ("POST", "/sessions"): [{"performed_on": DAY}],
        ("PUT", "/sessions/{session_id}"): [{"performed_on": "2026-01-01", "title": "x"}],
        ("POST", "/runs"): [{"performed_on": DAY, "distance_m": 1, "duration_s": 1, "source": "health", "external_id": "run-1"},
                            {"performed_on": DAY, "distance_m": 1, "duration_s": 1, "route": ROUTE}],
        ("PUT", "/runs/{run_id}"): [{"performed_on": DAY, "distance_m": 1, "duration_s": 1}, {"performed_on": DAY, "distance_m": 1, "duration_s": 1, "route": ROUTE},
                                    {"performed_on": DAY, "distance_m": 1, "duration_s": 1, "route": {**ROUTE, "points": []}}],
        ("PUT", "/activities/{activity_id}"): [{"performed_on": DAY, "kind": "yoga"}],
        ("POST", "/exercises"): [{"name": "Bob lift 2"}],
        ("PUT", "/exercises/{exercise_id}/muscles"): [{"primary_muscles": []}],
        ("PUT", "/wods/{wod_id}/muscles"): [{"primary_muscles": []}],
        ("PUT", "/exercises/{exercise_id}/rest"): [{"rest_s": 5}],
        ("POST", "/wods"): [{"name": "Bob wod", "score_type": "reps"}],
        ("PUT", "/bodyweight/{measured_on}"): [{"weight_kg": 60}],
        ("PUT", "/settings"): [{"rest_s": 1}],
        ("PUT", "/stretching/plan"): [{"goal": "middle_split", "days": [2], "started_on": DAY}],
        ("PUT", "/stretching/checks/{goal}/{measured_on}"): [{"cm": 3}],
        ("PUT", "/consent"): [AGREE],
        ("PUT", "/profile"): [{"level": "runs", "runs_per_week": 2}],
        ("PUT", "/gym-week"): [{"days": [{"weekday": 1, "starts_on": DAY}]}, {"days": [{"weekday": 1, "starts_on": DAY, "routine_id": a["routine_id"]}]},
                               {"days": [{"weekday": 1, "starts_on": DAY, "routine": {"id": a["routine_id"], "name": "x", "items": [{"exercise_id": mine}]}}]}],
        ("POST", "/import/lifts.csv"): ["date,exercise,weight_kg,reps\n2026-11-01,Bob lift,50,5\n"],
    }


def rows_of(user: str) -> dict[str, list[str]]:
    """Everything stored for a user, read as the owner of the tables."""
    under = {"lift_sets": ("lift_entries", "entry_id"), "routine_items": ("routines", "routine_id"),
             "planned_run_steps": ("planned_workouts", "workout_id")}
    out, eng = {}, create_engine(settings.database_url)
    with eng.connect() as c:
        owned = c.execute(text("SELECT table_name, column_name FROM information_schema.columns "
                               "WHERE table_schema = 'public' AND column_name IN ('user_id', 'owner_id')")).all()
        for table, column in owned:
            out[table] = c.execute(text(f"SELECT to_jsonb(x)::text FROM {table} x WHERE {column} = :u ORDER BY 1"), {"u": user}).scalars().all()
        for table, (parent, key) in under.items():
            out[table] = c.execute(text(f"SELECT to_jsonb(x)::text FROM {table} x JOIN {parent} p ON p.id = x.{key} "
                                        "WHERE p.user_id = :u ORDER BY 1"), {"u": user}).scalars().all()
        out["routine_sets"] = c.execute(text(
            "SELECT to_jsonb(x)::text FROM routine_sets x JOIN routine_items i ON i.id = x.item_id "
            "JOIN routines p ON p.id = i.routine_id WHERE p.user_id = :u ORDER BY 1"), {"u": user}).scalars().all()
    eng.dispose()
    return out


def test_every_route_has_a_case():
    ids = {"exercise_id": 1, "wod_id": 1, **{k: str(uuid.uuid4()) for k in ("session_id", "routine_id")}}
    known = cases(ids, 1)
    missing = [r for r in routes() if r[0] in ("POST", "PUT", "PATCH") and r not in known]
    assert not missing, f"add these routes to cases() in {__file__}: {missing}"


def test_no_route_reaches_another_users_data(client, as_user):
    as_user("iso_alice")
    a = fill(client)
    before = rows_of("iso_alice")
    assert all(before.values()), [t for t, rows in before.items() if not rows]   # fill() covers every table
    as_user("iso_bob")
    mine = ok(client.post(f"{P}/exercises", json={"name": "Bob lift"}))["id"]
    known = cases(a, mine)
    for method, path in routes():
        hers = a | {"planned_id": a["planned_run_id"]} if path == "/planned/{planned_id}/route" else a   # the one that has a route
        url = P + re.sub(r"\{(\w+)\}", lambda m: str(hers[m[1]]), path)
        for body in known.get((method, path), NO_ID):
            if isinstance(body, str):
                r = client.request(method, url, content=body, headers=CSV)
            else:
                r = client.request(method, url, json=body, params={"start": "2026-12-28"} if path.startswith("/plan/") else None)
            assert r.status_code < 500, (method, path, r.text)
            if path.endswith("/route"):
                assert r.status_code == 404, (method, path, r.text)
            assert str(SPOT) not in r.text, (method, path, r.text[:300])
            assert MARK not in r.text, (method, path, r.text[:300])   # Bob never sends it, so it can only be Alice's
            assert rows_of("iso_alice") == before, (method, path, body)


def test_postgres_knows_who_asks_and_forgets_it_at_the_end():
    """Transaction by transaction: a pooled connection must not carry one user into another's request."""
    who = text("SELECT nullif(current_setting('app.user_id', true), '')")
    with SessionLocal() as s:
        s.info["user_id"] = "iso_one"
        assert s.scalar(who) == "iso_one"
        s.commit()
        assert s.scalar(who) == "iso_one"          # said again after a commit
    with SessionLocal() as s:                      # the same connection, from the pool
        assert s.scalar(who) is None


@pytest.mark.parametrize("method,path", [r for r in routes() if r[1] != "/config"])
def test_every_route_needs_a_token(client, monkeypatch, method, path):
    monkeypatch.setattr(auth, "settings", replace(auth.settings, auth_mode="oidc"))
    ids = {"measured_on": DAY, "exercise_id": "1", "wod_id": "1", "goal": "toe_touch"}
    url = P + re.sub(r"\{(\w+)\}", lambda m: ids.get(m[1]) or str(uuid.uuid4()), path)
    assert client.request(method, url, json={}).status_code == 401


# --- the database itself (row-level security), with no filter in the query -----------------------------
def as_db(user: str | None):
    s = SessionLocal()
    if user:
        s.info["user_id"] = user
    return s


def test_every_table_has_row_level_security():
    eng = create_engine(settings.database_url)
    with eng.connect() as c:
        open_ = c.execute(text("""
            SELECT relname FROM pg_class c WHERE relnamespace = 'public'::regnamespace AND relkind IN ('r', 'p') AND relname <> 'schema_migrations'
            AND (NOT relrowsecurity OR NOT EXISTS (SELECT FROM pg_policy WHERE polrelid = c.oid))""")).scalars().all()
    eng.dispose()
    assert not open_, f"add ENABLE ROW LEVEL SECURITY and a policy for {open_} (ADR 0039)"


def test_postgres_shows_only_your_rows(client, as_user):
    for user in ("rls_alice", "rls_bob"):
        as_user(user)
        fill(client)
    counts = {t: len(rows) for t, rows in rows_of("rls_bob").items()}
    for user, factor in (("rls_bob", 1), (None, 0)):          # nobody signed in: no rows at all, never everyone's
        with as_db(user) as s:
            for table, n in counts.items():
                built_in = " WHERE owner_id IS NOT NULL" if table in ("exercises", "wods") else ""
                assert s.scalar(text(f"SELECT count(*) FROM {table}{built_in}")) == n * factor, (user, table)
            assert s.scalar(text("SELECT count(*) FROM exercises WHERE owner_id IS NULL")) >= 150


@pytest.mark.parametrize("sql", [
    "INSERT INTO bodyweight (user_id, measured_on, weight_kg) VALUES ('rls_alice', '2026-01-01', 80)",
    "INSERT INTO exercises (slug, name, category, equipment) VALUES ('new', 'New', 'x', 'barbell')",       # a built-in one
    "INSERT INTO lift_sets (entry_id, position, reps) SELECT '{entry}', 9, 1",
    "UPDATE runs SET user_id = 'rls_alice'",                                                               # give a row away
])
def test_postgres_refuses_rows_for_someone_else(client, as_user, sql):
    from sqlalchemy.exc import ProgrammingError
    as_user("rls_alice")
    entry = client.post(f"{P}/entries", json={"performed_on": DAY, "exercise_id": 1, "sets": [{"reps": 1}]}).json()["id"]
    as_user("rls_mallory")
    ok(client.post(f"{P}/runs", json={"performed_on": DAY, "distance_m": 1000, "duration_s": 300}))
    with as_db("rls_mallory") as s, pytest.raises(ProgrammingError, match="row-level security"):
        s.execute(text(sql.format(entry=entry)))


@pytest.mark.parametrize("sql", ["UPDATE exercises SET name = 'x' WHERE owner_id IS NULL", "DELETE FROM wods WHERE owner_id IS NULL",
                                 "DELETE FROM lift_entries", "UPDATE lift_sets SET reps = 1"])
def test_postgres_finds_nothing_of_others_to_change(client, as_user, sql):
    as_user("rls_alice")
    ok(client.post(f"{P}/entries", json={"performed_on": DAY, "exercise_id": 1, "sets": [{"reps": 1}]}))
    with as_db("rls_empty") as s:
        assert s.execute(text(sql)).rowcount == 0
        s.rollback()

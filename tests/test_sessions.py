"""Training sessions (ADR 0016)."""
from __future__ import annotations

from sqlalchemy import create_engine, text

from app import migrate
from app.config import settings

S = "/api/v1/sessions"


def ex_id(client, name):
    return next(e["id"] for e in client.get("/api/v1/exercises").json() if e["name"] == name)


def lift(client, **kw):
    body = {"exercise_id": ex_id(client, "Snatch"), "sets": [{"weight_kg": 60, "reps": 2}], **kw}
    r = client.post("/api/v1/entries", json=body)
    assert r.status_code == 201, r.text
    return r.json()


def test_session_life_cycle(client, as_user):
    as_user("ses_cycle")
    r = client.post(S, json={"performed_on": "2026-12-20", "title": "  Heavy   singles ", "start": True})
    assert r.status_code == 201, r.text
    s = r.json()
    assert s["title"] == "Heavy singles" and s["started_at"] and s["ended_at"] is None

    a = lift(client, session_id=s["id"], performed_on="1999-01-01")  # the session's date wins
    assert (a["session_id"], a["performed_on"]) == (s["id"], "2026-12-20")
    wod = client.post("/api/v1/wod-results", json={"session_id": s["id"], "title": "Finisher",
                                                   "score_type": "reps", "reps": 50}).json()
    assert (wod["session_id"], wod["performed_on"]) == (s["id"], "2026-12-20")

    detail = client.get(f"{S}/{s['id']}").json()
    assert [e["id"] for e in detail["entries"]] == [a["id"]] and [w["id"] for w in detail["results"]] == [wod["id"]]

    # Finish, then move the whole session to another day.
    r = client.put(f"{S}/{s['id']}", json={"performed_on": "2026-12-19", "title": "Heavy singles",
                                           "started_at": s["started_at"], "ended_at": "2099-01-01T10:00:00+00:00"})
    assert r.status_code == 200 and r.json()["ended_at"].startswith("2099-01-01")
    assert client.get(f"/api/v1/entries/{a['id']}").json()["performed_on"] == "2026-12-19"
    assert client.get("/api/v1/wod-results").json()[0]["performed_on"] == "2026-12-19"
    assert client.get(S).json()[0]["performed_on"] == "2026-12-19"

    bad = client.put(f"{S}/{s['id']}", json={"performed_on": "2026-12-19", "started_at": "2026-12-19T12:00:00+00:00",
                                             "ended_at": "2026-12-19T11:00:00+00:00"})
    assert bad.status_code == 422
    naive = client.put(f"{S}/{s['id']}", json={"performed_on": "2026-12-19", "started_at": "2026-12-19T12:00:00"})
    assert naive.status_code == 422  # times need a timezone

    assert client.delete(f"{S}/{s['id']}").status_code == 204
    assert client.get(f"/api/v1/entries/{a['id']}").status_code == 404  # deleted with the session
    assert client.get("/api/v1/wod-results").json() == []
    assert client.get(f"{S}/{s['id']}").status_code == 404


def test_lifts_without_a_session_go_to_that_days_latest(client, as_user):
    as_user("ses_attach")
    a = lift(client, performed_on="2026-11-01")                  # no session that day: one is made
    b = lift(client, performed_on="2026-11-01")                  # same day: same session
    assert a["session_id"] == b["session_id"]
    later = client.post(S, json={"performed_on": "2026-11-01", "title": "Evening"}).json()
    c = lift(client, performed_on="2026-11-01")                  # the latest session that day
    assert c["session_id"] == later["id"]
    w = client.post("/api/v1/wod-results", json={"performed_on": "2026-11-02", "title": "Class",
                                                 "score_type": "reps", "reps": 10}).json()
    assert w["session_id"] and w["session_id"] not in (a["session_id"], later["id"])
    assert len(client.get(S).json()) == 3

    # Moving a lift into another session takes that session's date.
    other = client.post(S, json={"performed_on": "2026-11-05"}).json()
    body = {"session_id": other["id"], "exercise_id": ex_id(client, "Clean"), "sets": [{"weight_kg": 80, "reps": 1}]}
    moved = client.put(f"/api/v1/entries/{a['id']}", json=body).json()
    assert (moved["session_id"], moved["performed_on"]) == (other["id"], "2026-11-05")

    assert client.post("/api/v1/entries", json={"exercise_id": 1, "sets": [{"reps": 1}]}).status_code == 422


def test_sessions_are_private(client, as_user):
    as_user("ses_owner")
    s = client.post(S, json={"performed_on": "2026-10-01"}).json()
    as_user("ses_intruder")
    assert client.get(f"{S}/{s['id']}").status_code == 404
    assert client.put(f"{S}/{s['id']}", json={"performed_on": "2026-10-02"}).status_code == 404
    assert client.delete(f"{S}/{s['id']}").status_code == 404
    assert client.post("/api/v1/entries", json={"session_id": s["id"], "exercise_id": ex_id(client, "Snatch"),
                                                "sets": [{"weight_kg": 50, "reps": 1}]}).status_code == 404
    assert client.get(S).json() == []


def test_bootstrap_includes_empty_open_sessions(client, as_user):
    as_user("ses_boot")
    lift(client, performed_on="2026-09-01")
    s = client.post(S, json={"performed_on": "2026-12-21", "start": True}).json()
    b = client.get("/api/v1/bootstrap").json()
    ids = {x["id"] for x in b["sessions"]}
    assert s["id"] in ids and b["entries"][0]["session_id"] in ids


def test_migrate_attaches_rows_without_a_session():
    """Existing rows are backfilled, and rows the previous app version writes during a deploy get attached."""
    eng = create_engine(settings.database_url)
    try:
        with eng.begin() as c:
            ex = c.execute(text("SELECT id FROM exercises WHERE slug = 'snatch' AND owner_id IS NULL")).scalar_one()
            mine = c.execute(text("INSERT INTO sessions (user_id, performed_on, title) "
                                  "VALUES ('ses_old', '2026-08-02', 'Mine') RETURNING id")).scalar_one()
            for day in ("2026-08-01", "2026-08-01", "2026-08-02"):
                c.execute(text("INSERT INTO lift_entries (user_id, performed_on, exercise_id) VALUES ('ses_old', :d, :e)"),
                          {"d": day, "e": ex})
            c.execute(text("INSERT INTO wod_results (user_id, performed_on, title, score_type, reps) "
                           "VALUES ('ses_old', '2026-08-03', 'Old WOD', 'reps', 5)"))
        migrate.run()
        with eng.begin() as c:
            assert c.execute(text("SELECT count(*) FROM lift_entries WHERE user_id = 'ses_old' AND session_id IS NULL")).scalar() == 0
            assert c.execute(text("SELECT count(*) FROM wod_results WHERE user_id = 'ses_old' AND session_id IS NULL")).scalar() == 0
            per_day = dict(c.execute(text("SELECT performed_on::text, count(DISTINCT session_id) FROM lift_entries "
                                          "WHERE user_id = 'ses_old' GROUP BY 1")).all())
            assert per_day == {"2026-08-01": 1, "2026-08-02": 1}
            assert c.execute(text("SELECT session_id FROM lift_entries WHERE user_id = 'ses_old' "
                                  "AND performed_on = '2026-08-02'")).scalar_one() == mine  # existing session kept
            assert c.execute(text("SELECT count(*) FROM sessions WHERE user_id = 'ses_old'")).scalar() == 3
        assert migrate.run() == []  # nothing left to do
        with eng.begin() as c:
            assert c.execute(text("SELECT count(*) FROM sessions WHERE user_id = 'ses_old'")).scalar() == 3
    finally:
        eng.dispose()

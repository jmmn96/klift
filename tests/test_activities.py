"""Pilates, yoga and others: logging them, and planning around them (ADR 0046)."""
from __future__ import annotations

import uuid
from datetime import date, timedelta

import pytest

P = "/api/v1"
YOGA = {"performed_on": "2026-12-20", "kind": "yoga", "duration_s": 3_600}
MONDAY = date.today() + timedelta(days=7 - date.today().weekday())


def put(client, body, id=None):
    return client.put(f"{P}/activities/{id or uuid.uuid4()}", json=body)


def test_an_activity_life_cycle(client, as_user):
    as_user("act_a")
    id = str(uuid.uuid4())
    a = put(client, {**YOGA, "rpe": 3.5, "notes": "  calm "}, id)
    assert a.status_code == 200, a.text
    assert (a.json()["id"], a.json()["kind"], a.json()["rpe"], a.json()["notes"], a.json()["title"]) == (id, "yoga", 3.5, "calm", "")
    put(client, {**YOGA, "duration_s": 2_700}, id)                             # the same one again: changed, not a second one
    got = client.get(f"{P}/bootstrap").json()["activities"]
    assert [(x["id"], x["duration_s"], x["rpe"]) for x in got] == [(id, 2_700, None)]
    as_user("act_b")
    assert client.get(f"{P}/activities").json() == []
    assert client.delete(f"{P}/activities/{id}").status_code == 404
    assert put(client, YOGA, id).status_code == 409                            # someone else's id
    as_user("act_a")
    assert client.get(f"{P}/activities", params={"from": "2026-12-21"}).json() == []
    assert client.delete(f"{P}/activities/{id}").status_code == 204
    assert client.get(f"{P}/activities").json() == []


@pytest.mark.parametrize("bad", [{"kind": "crossfit"}, {"kind": "other"}, {"kind": "other", "title": "  "}, {"duration_s": 0}, {"rpe": 11}])
def test_what_does_not_fit(client, as_user, bad):
    as_user("act_bad")
    assert put(client, {**YOGA, **bad}).status_code == 422


def test_something_else_has_a_name_and_the_time_is_optional(client, as_user):
    as_user("act_other")
    a = put(client, {"performed_on": "2026-12-20", "kind": "other", "title": " Bouldering  hall "}).json()
    assert (a["title"], a["duration_s"]) == ("Bouldering hall", None)


DAYS = [{"day": 2, "kind": "pilates"}, {"day": 4, "kind": "hyrox", "tired_legs": False}, {"day": 6, "kind": "cycling", "tired_legs": True}]


def test_the_days_of_a_profile(client, as_user):
    as_user("act_days")
    mine = {"level": "runs", "runs_per_week": 3, "gym_days": [1], "crossfit_days": [3]}
    assert client.put(f"{P}/profile", json=mine).json()["other_days"] == []
    got = client.put(f"{P}/profile", json={**mine, "other_days": [DAYS[2], DAYS[0], DAYS[1], DAYS[0]]}).json()["other_days"]
    assert [(d["day"], d["kind"], d["tired_legs"]) for d in got] == [(2, "pilates", False), (4, "hyrox", True), (6, "cycling", True)]   # functional fitness always does
    # an app from before sends no other_days: they stay
    assert client.put(f"{P}/profile", json={**mine, "gym_days": [5]}).json()["other_days"] == got
    assert client.get(f"{P}/bootstrap").json()["profile"]["other_days"] == got
    assert client.put(f"{P}/profile", json={**mine, "other_days": []}).json()["other_days"] == []
    for bad in ({"day": 8, "kind": "yoga"}, {"day": 1, "kind": "other"}, {"day": 1, "kind": "lifting"}):
        assert client.put(f"{P}/profile", json={**mine, "other_days": [bad]}).status_code == 422


def runs(client, **kw):
    client.put(f"{P}/profile", json={"level": "runs", "runs_per_week": 2, "weekly_run_m": 15_000, "longest_run_m": 8_000, **kw})
    r = client.get(f"{P}/plan/runs", params={"start": MONDAY.isoformat()})
    assert r.status_code == 200, r.text
    return {x["run_kind"]: date.fromisoformat(x["planned_on"]).isoweekday() for x in r.json() if x["planned_on"] < (MONDAY + timedelta(days=7)).isoformat()}


def test_the_plan_knows_them(client, as_user):
    as_user("act_plan")
    assert runs(client)["long"] == 6
    assert runs(client, other_days=[{"day": 6, "kind": "hyrox"}])["long"] == 7                         # as a WOD day
    assert runs(client, other_days=[{"day": 6, "kind": "cycling", "tired_legs": True}])["long"] == 7
    assert runs(client, other_days=[{"day": 6, "kind": "yoga"}])["long"] == 7                          # a free day goes first
    both = [{"day": d, "kind": "yoga"} for d in (6, 7)]
    assert runs(client, other_days=both)["long"] == 6                                                  # and a light weekend day goes before a free weekday
    assert runs(client, other_days=[{**d, "kind": "hyrox"} for d in both])["long"] not in (6, 7)

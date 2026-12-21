"""Routines: sessions planned beforehand (ADR 0024)."""
from __future__ import annotations

import uuid

import pytest

R = "/api/v1/routines"


def ids(client):
    ex = {e["name"]: e["id"] for e in client.get("/api/v1/exercises").json()}
    return ex, {w["name"]: w["id"] for w in client.get("/api/v1/wods").json()}


def test_routine_life_cycle(client, as_user):
    as_user("rt_cycle")
    ex, wod = ids(client)
    body = {"name": "  Snatch   day ", "items": [
        {"exercise_id": ex["Snatch"], "sets": [{"sets": 2, "reps": 3, "weight_kg": 40, "is_warmup": True},
                                               {"sets": 5, "reps": 2, "weight_kg": 72.5}]},
        {"exercise_id": ex["Back squat"], "sets": [{"sets": 3, "reps": 5}]},
        {"exercise_id": ex["Snatch"]},                       # the same lift twice, with no sets of its own
        {"wod_id": wod["Fran"]}]}
    r = client.post(R, json=body)
    assert r.status_code == 201, r.text
    a = r.json()
    assert a["name"] == "Snatch day"
    assert [(i["exercise_id"], i["wod_id"], len(i["sets"])) for i in a["items"]] == [
        (ex["Snatch"], None, 2), (ex["Back squat"], None, 1), (ex["Snatch"], None, 0), (None, wod["Fran"], 0)]
    assert a["items"][0]["sets"][1] == {"sets": 5, "reps": 2, "weight_kg": 72.5, "is_warmup": False}
    assert a["items"][1]["sets"][0]["weight_kg"] is None      # no weight: the weight from last time

    # Saving again replaces everything, in the new order.
    r = client.put(f"{R}/{a['id']}", json={"name": "Snatch", "items": [body["items"][3], body["items"][1]]})
    assert r.status_code == 200, r.text
    assert [(i["exercise_id"], i["wod_id"]) for i in r.json()["items"]] == [(None, wod["Fran"]), (ex["Back squat"], None)]
    assert client.get(R).json() == [r.json()] == client.get("/api/v1/bootstrap").json()["routines"]

    assert client.delete(f"{R}/{a['id']}").status_code == 204
    assert client.get(R).json() == [] and client.delete(f"{R}/{a['id']}").status_code == 404


def test_routines_are_private_and_leave_the_log_alone(client, as_user):
    as_user("rt_a")
    ex, _ = ids(client)
    mine = client.post("/api/v1/exercises", json={"name": "Rt secret lift"}).json()["id"]
    a = client.post(R, json={"name": "A", "items": [{"exercise_id": mine, "sets": [{"reps": 5}]}]}).json()
    s = client.post("/api/v1/sessions", json={"performed_on": "2026-12-20", "title": "A"}).json()
    lift = client.post("/api/v1/entries", json={"session_id": s["id"], "exercise_id": ex["Snatch"],
                                                "sets": [{"weight_kg": 60, "reps": 2}]}).json()
    as_user("rt_b")
    body = {"name": "B", "items": [{"exercise_id": ex["Snatch"]}]}
    assert client.get(R).json() == []
    assert client.put(f"{R}/{a['id']}", json=body).status_code == 404
    assert client.delete(f"{R}/{a['id']}").status_code == 404
    assert client.post(R, json={"name": "B", "items": [{"exercise_id": mine}]}).status_code == 404  # not visible to B
    as_user("rt_a")
    assert client.get(R).json() == [a]                        # B changed nothing
    assert client.delete(f"{R}/{a['id']}").status_code == 204
    assert client.get(f"/api/v1/entries/{lift['id']}").status_code == 200
    assert client.get(f"/api/v1/sessions/{s['id']}").json()["title"] == "A"


@pytest.mark.parametrize("change", [
    {"name": "   "}, {"items": []}, {"items": [{}]}, {"items": [{"exercise_id": 1, "wod_id": 1}]},
    {"items": [{"wod_id": 1, "sets": [{"reps": 5}]}]}, {"items": [{"exercise_id": 1, "sets": [{"reps": 0}]}]},
    {"items": [{"exercise_id": 1, "sets": [{"reps": 5, "sets": 21}]}]},
    {"items": [{"exercise_id": 1, "sets": [{"reps": 5, "weight_kg": 0}]}]},
    {"items": [{"exercise_id": 1, "sets": [{"reps": 5, "weight_kg": 0.001}]}]},
])
def test_bad_routines_are_refused(client, as_user, change):
    as_user("rt_bad")
    assert client.post(R, json={"name": "X", "items": [{"exercise_id": 1}], **change}).status_code == 422
    assert client.get(R).json() == []


def test_unknown_ids_are_refused_and_change_nothing(client, as_user):
    as_user("rt_unknown")
    ex, _ = ids(client)
    a = client.post(R, json={"name": "Keep", "items": [{"exercise_id": ex["Snatch"]}]}).json()
    for item in ({"exercise_id": 999999}, {"wod_id": 999999}):
        assert client.put(f"{R}/{a['id']}", json={"name": "Lost", "items": [item]}).status_code == 404
    assert client.put(f"{R}/{uuid.uuid4()}", json={"name": "X", "items": [{"exercise_id": 1}]}).status_code == 404
    assert client.get(R).json() == [a]


def test_an_exercise_in_a_routine_is_not_deleted(client, as_user):
    as_user("rt_keep")
    mine = client.post("/api/v1/exercises", json={"name": "Rt custom"}).json()["id"]
    a = client.post(R, json={"name": "R", "items": [{"exercise_id": mine}]}).json()
    r = client.delete(f"/api/v1/exercises/{mine}")
    assert r.status_code == 409 and "routine" in r.json()["detail"]

    # Undoing a CSV import removes the exercises it made, but not one a routine now uses.
    csv = "date,exercise,weight_kg,reps\n2026-12-01,Rt imported,50,5\n2026-12-01,Rt unused,50,5\n"
    rep = client.post("/api/v1/import/lifts.csv?create_missing=true", content=csv, headers={"Content-Type": "text/csv"}).json()
    names = {e["name"]: e["id"] for e in client.get("/api/v1/exercises").json()}
    client.put(f"{R}/{a['id']}", json={"name": "R", "items": [{"exercise_id": names["Rt imported"]}]})
    assert client.delete(f"/api/v1/imports/{rep['import_id']}").status_code == 204
    left = {e["name"] for e in client.get("/api/v1/exercises").json()}
    assert "Rt imported" in left and "Rt unused" not in left
    assert client.get(R).json()[0]["items"][0]["exercise_id"] == names["Rt imported"]
    assert client.delete(f"/api/v1/exercises/{mine}").status_code == 204  # out of the routine now

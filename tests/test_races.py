"""Races per city, the name of a race you ran, and every race in the log (ADR 0053)."""
from __future__ import annotations

from datetime import date, timedelta

import pytest

from app import races
from app.db import get_session
from app.main import app

RUN = {"performed_on": "2026-12-20", "distance_m": 21_097, "duration_s": 6_900, "kind": "race"}


def test_every_city_has_races_and_every_race_a_city():
    assert {r.city for r in races.RACES} == set(races.CITIES)
    assert {country for _, country in races.CITIES.values()} <= {"GB", "ES"}   # where Klift is open (ADR 0043)


@pytest.mark.parametrize("race", races.RACES, ids=lambda r: r.id)
def test_a_race_is_complete(race):
    assert race.url.startswith("https://") and race.place and race.name == race.name.strip()
    assert len(race.name) <= 120                       # it becomes the title of a planned run
    assert race.distances_m and list(race.distances_m) == sorted(set(race.distances_m))
    assert all(1_000 <= m <= 100_000 for m in race.distances_m)
    assert races.CHECKED_ON <= race.held_on <= races.CHECKED_ON + timedelta(days=550)   # a later one is a typing mistake


def test_ids_are_unique():
    ids = [r.id for r in races.RACES]
    assert len(set(ids)) == len(ids)


def test_the_list_needs_no_database(client):
    """Looking at races must not wake Aurora, which costs money and up to 15 seconds (ADR 0001)."""
    def asleep():
        raise AssertionError("the race list asked for the database")
    app.dependency_overrides[get_session] = asleep
    try:
        r = client.get("/api/v1/races")
    finally:
        app.dependency_overrides.pop(get_session)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["checked_on"] == races.CHECKED_ON.isoformat() and len(body["races"]) == len(races.RACES)
    assert {"id": "malaga", "name": "Málaga", "country": "ES"} in body["cities"]
    assert [x["held_on"] for x in body["races"]] == sorted(x["held_on"] for x in body["races"])
    double = [x for x in body["races"] if x["name"].startswith("London Marathon")]
    assert [x["held_on"] for x in double] == ["2027-04-24", "2027-04-25"] and double[0]["distances_m"] == [42_195]
    assert next(x for x in body["races"] if x["name"] == "Medio Maratón de Madrid")["starts_at"] == "09:00:00"


def test_a_run_has_the_name_of_its_race(client, as_user):
    as_user("race_name")
    made = client.post("/api/v1/runs", json={**RUN, "title": "  Reading   Half "})
    assert made.status_code == 201, made.text
    run = f"/api/v1/runs/{made.json()['id']}"
    assert made.json()["title"] == "Reading Half"
    # an app that doesn't know names sends none: it stays
    assert client.put(run, json={**RUN, "duration_s": 6_800}).json()["title"] == "Reading Half"
    assert client.put(run, json={**RUN, "title": ""}).json()["title"] == ""
    assert client.put(run, json={**RUN, "title": "x" * 121}).status_code == 422
    assert client.post("/api/v1/runs", json=RUN).json()["title"] == ""


def test_a_race_from_the_watch_keeps_its_name(client, as_user):
    as_user("race_watch")
    body = {**RUN, "source": "health", "external_id": "R-1", "title": "Leeds 10K"}
    assert client.post("/api/v1/runs", json=body).json()["title"] == "Leeds 10K"
    assert client.post("/api/v1/runs", json={**body, "title": "Other"}).json()["title"] == "Leeds 10K"   # sent again


def test_every_race_is_in_the_first_answer_and_none_is_twice(client, as_user):
    as_user("race_old")
    def add(days_ago: int, kind: str) -> str:
        day = (date.today() - timedelta(days=days_ago)).isoformat()
        return client.post("/api/v1/runs", json={**RUN, "performed_on": day, "kind": kind}).json()["id"]
    recent, edge, old, older, _ = add(10, "race"), add(400, "race"), add(401, "race"), add(3_000, "race"), add(500, "easy")
    start = client.get("/api/v1/bootstrap").json()
    assert [r["id"] for r in start["runs"]] == [recent, edge]
    assert [r["id"] for r in start["older_races"]] == [old, older]   # and not the easy run
    as_user("race_other")
    assert client.get("/api/v1/bootstrap").json()["older_races"] == []

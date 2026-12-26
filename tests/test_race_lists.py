"""Lists of races to complete, and the race a run was (ADR 0057)."""
from __future__ import annotations

import re
from datetime import timedelta

import pytest

from app import race_lists, races

RUN = {"performed_on": "2026-10-04", "distance_m": 21_097, "duration_s": 6_900, "kind": "race"}


@pytest.mark.parametrize("event", race_lists.EVENTS.values(), ids=lambda e: e.key)
def test_a_race_is_complete(event):
    assert re.fullmatch(r"[a-z]+(-[a-z]+)*", event.key) and len(event.key) <= 60
    assert event.url.startswith("https://") and event.city and re.fullmatch("[A-Z]{2}", event.country) and 0 < len(event.name) <= 120
    assert event.distance_m == (races.MARATHON if event.key.endswith("-marathon") else races.HALF)
    if event.held_on:
        assert races.CHECKED_ON <= event.held_on <= races.CHECKED_ON + timedelta(days=550)
        assert event.last_day is None or event.held_on < event.last_day <= event.held_on + timedelta(days=1)
    else:
        assert event.last_day is None   # no day, so no second one


def test_the_lists():
    by_key = {s.key: s for s in race_lists.SERIES}
    assert {k: (s.needed, len(s.events)) for k, s in by_key.items()} == {
        "superhalfs-originals": (6, 6), "superhalfs-europa": (6, 6), "european-marathon-classics": (5, 8), "european-marathons": (23, 23), "european-halves": (18, 18)}
    for s in race_lists.SERIES:
        assert len(set(s.events)) == len(s.events) and set(s.events) <= set(race_lists.EVENTS) and set(s.counts_from_for) <= set(s.events)
        assert len({race_lists.EVENTS[k].distance_m for k in s.events}) == 1
    assert {k for s in race_lists.SERIES for k in s.events} == set(race_lists.EVENTS)   # every race is in a list


def test_a_race_in_both_lists_has_one_day(client):
    body = client.get("/api/v1/races").json()
    london = next(r for s in body["series"] for r in s["races"] if r["key"] == "london-marathon")
    assert (london["held_on"], london["last_day"], london["entries"]) == ("2027-04-24", "2027-04-25", "full")
    urls = {(r["url"].rstrip("/"), m): r["held_on"] for r in body["races"] for m in r["distances_m"]}
    for s in body["series"]:
        for r in s["races"]:
            other = urls.get((r["url"].rstrip("/"), r["distance_m"]))
            assert other is None or r["held_on"] <= other <= (r["last_day"] or r["held_on"])


def test_when_a_run_starts_to_count(client):
    originals = next(s for s in client.get("/api/v1/races").json()["series"] if s["id"] == "superhalfs-originals")
    assert {r["key"]: r["counts_from"] for r in originals["races"]} == {
        **dict.fromkeys(["lisbon-half", "prague-half", "copenhagen-half", "cardiff-half", "valencia-half"], "2022-04-02"), "berlin-half": "2024-01-01"}


def test_a_run_says_which_race_it_was(client, as_user):
    as_user("race_key")
    made = client.post("/api/v1/runs", json={**RUN, "race_key": "cardiff-half"})
    assert made.status_code == 201 and made.json()["race_key"] == "cardiff-half", made.text
    run = f"/api/v1/runs/{made.json()['id']}"
    assert client.put(run, json={**RUN, "duration_s": 6_800}).json()["race_key"] == "cardiff-half"   # an app that doesn't know it
    assert client.get("/api/v1/bootstrap").json()["runs"][0]["race_key"] == "cardiff-half"
    assert client.put(run, json={**RUN, "race_key": ""}).json()["race_key"] == ""
    assert client.put(run, json={**RUN, "race_key": "cardiff-half"}).json()["race_key"] == "cardiff-half"
    assert client.put(run, json={**RUN, "kind": "easy"}).json()["race_key"] == ""   # not a race any more
    assert client.post("/api/v1/runs", json=RUN).json()["race_key"] == ""


@pytest.mark.parametrize("wrong", [{"race_key": "moon-half"}, {"race_key": "cardiff-half", "kind": "easy"}])
def test_only_a_race_of_the_lists(client, as_user, wrong):
    as_user("race_key_wrong")
    assert client.post("/api/v1/runs", json={**RUN, **wrong}).status_code == 422

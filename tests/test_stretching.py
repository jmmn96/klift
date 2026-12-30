"""A stretching goal, what was measured for it, and its sessions (ADR 0068)."""
from __future__ import annotations

import uuid

import pytest

P = "/api/v1"
DAY = "2026-12-20"
PLAN = {"goal": "toe_touch", "days": [5, 1, 3, 1], "started_on": DAY}
HELD = {"goal": "toe_touch", "stage": 1, "hold_s": 30, "feel": "good"}
SESSION = {"performed_on": DAY, "kind": "stretching", "duration_s": 480, "stretch": HELD}


def boot(client) -> dict:
    return client.get(f"{P}/bootstrap").json()


def check(client, body, goal="toe_touch", day=DAY):
    return client.put(f"{P}/stretching/checks/{goal}/{day}", json=body)


def test_the_plan_and_the_checks(client, as_user):
    as_user("str_a")
    assert boot(client)["stretching"] == {"plan": None, "checks": []}
    r = client.put(f"{P}/stretching/plan", json=PLAN)
    assert r.status_code == 200, r.text
    assert r.json() == {"goal": "toe_touch", "days": [1, 3, 5], "started_on": DAY}
    new = {"goal": "front_split", "days": [7], "started_on": "2026-12-21"}
    assert client.put(f"{P}/stretching/plan", json=new).json() == new          # replaced, never a second one

    assert check(client, {"cm": 20}).json() == {"goal": "toe_touch", "measured_on": DAY, "cm": 20.0, "left_cm": None, "right_cm": None}
    assert check(client, {"cm": 14.26}).json()["cm"] == 14.3                   # the same day again: replaced, one decimal
    assert check(client, {"left_cm": 24}, "front_split", "2026-12-22").status_code == 200
    assert check(client, {"cm": 0}, "middle_split", "2026-12-01").status_code == 200
    got = boot(client)["stretching"]
    assert got["plan"] == new
    assert [(c["measured_on"], c["goal"], c["cm"], c["left_cm"]) for c in got["checks"]] == [        # oldest first
        ("2026-12-01", "middle_split", 0.0, None), (DAY, "toe_touch", 14.3, None), ("2026-12-22", "front_split", None, 24.0)]
    exported = client.get(f"{P}/export/all.json").json()
    assert [c["measured_on"] for c in exported["stretch_checks"]] == ["2026-12-01", DAY, "2026-12-22"]
    assert exported["stretch_plans"][0]["days"] == [7]

    assert client.delete(f"{P}/stretching/plan").status_code == 204
    assert client.delete(f"{P}/stretching/plan").status_code == 404
    left = boot(client)["stretching"]
    assert left["plan"] is None and len(left["checks"]) == 3                    # what was measured stays
    assert client.delete(f"{P}/stretching/checks/toe_touch/{DAY}").status_code == 204
    assert client.delete(f"{P}/stretching/checks/toe_touch/{DAY}").status_code == 404
    assert len(boot(client)["stretching"]["checks"]) == 2


def test_another_user_sees_nothing(client, as_user):
    as_user("str_mine")
    client.put(f"{P}/stretching/plan", json=PLAN)
    check(client, {"cm": 9})
    as_user("str_other")
    assert boot(client)["stretching"] == {"plan": None, "checks": []}
    assert client.delete(f"{P}/stretching/plan").status_code == 404
    assert client.delete(f"{P}/stretching/checks/toe_touch/{DAY}").status_code == 404
    as_user("str_mine")
    assert boot(client)["stretching"]["plan"] is not None


@pytest.mark.parametrize("goal,body", [
    ("toe_touch", {}), ("toe_touch", {"left_cm": 3}), ("toe_touch", {"cm": 3, "right_cm": 3}), ("middle_split", {"right_cm": 3}),
    ("front_split", {}), ("front_split", {"cm": 3}), ("front_split", {"cm": 3, "left_cm": 3}),
    ("toe_touch", {"cm": -1}), ("toe_touch", {"cm": 150.5}), ("front_split", {"left_cm": 151}), ("backbend", {"cm": 3}),
])
def test_a_check_that_does_not_fit(client, as_user, goal, body):
    as_user("str_bad")
    assert check(client, body, goal).status_code == 422


@pytest.mark.parametrize("bad", [{"goal": "backbend"}, {"days": []}, {"days": [0]}, {"days": [8]}, {"started_on": None}])
def test_a_plan_that_does_not_fit(client, as_user, bad):
    as_user("str_bad")
    assert client.put(f"{P}/stretching/plan", json={**PLAN, **bad}).status_code == 422


def test_a_session_keeps_what_was_done(client, as_user):
    as_user("str_s")
    url = f"{P}/activities/{uuid.uuid4()}"
    r = client.put(url, json=SESSION)
    assert r.status_code == 200, r.text
    assert r.json()["stretch"] == HELD
    # an older app changes it and sends no stretch: it stays
    old_app = {"performed_on": "2026-12-21", "kind": "stretching", "duration_s": 500}
    assert client.put(url, json=old_app).json()["stretch"] == HELD
    assert client.put(url, json={**old_app, "stretch": None}).json()["stretch"] == HELD
    assert boot(client)["activities"][0]["stretch"] == HELD
    assert client.put(url, json={**SESSION, "stretch": {"hold_s": 40}}).json()["stretch"] == {"goal": None, "stage": None, "hold_s": 40, "feel": None}
    assert client.put(url, json={"performed_on": DAY, "kind": "yoga"}).json()["stretch"] is None       # another kind clears it
    assert client.put(url, json=old_app).json()["stretch"] is None
    other = client.put(f"{P}/activities/{uuid.uuid4()}", json={"performed_on": DAY, "kind": "yoga"})   # none at all is fine
    assert other.status_code == 200 and other.json()["stretch"] is None


@pytest.mark.parametrize("bad", [{"goal": "backbend"}, {"stage": 0}, {"stage": 4}, {"hold_s": 9}, {"hold_s": 121}, {"hold_s": None}, {"feel": "fine"}])
def test_holds_that_do_not_fit(client, as_user, bad):
    as_user("str_bad")
    assert client.put(f"{P}/activities/{uuid.uuid4()}", json={**SESSION, "stretch": {**HELD, **bad}}).status_code == 422


def test_only_stretching_has_holds_and_the_planner_does_not_get_it(client, as_user):
    as_user("str_bad")
    assert client.put(f"{P}/activities/{uuid.uuid4()}", json={**SESSION, "kind": "yoga"}).status_code == 422
    profile = {"level": "runs", "runs_per_week": 2, "other_days": [{"day": 2, "kind": "stretching"}]}
    assert client.put(f"{P}/profile", json=profile).status_code == 422


def test_one_date_of_the_stretching_days(client, as_user):
    as_user("str_days")
    skipped = {"planned_on": DAY, "kind": "other", "title": "Stretching", "weekly_on": DAY, "status": "skipped"}
    first = client.post(f"{P}/planned", json=skipped)
    assert first.status_code == 201 and first.json()["weekly_on"] == DAY, first.text
    again = client.post(f"{P}/planned", json=skipped)
    assert again.status_code == 200 and again.json()["id"] == first.json()["id"]                       # stored once
    assert len(client.get(f"{P}/planned").json()) == 1
    url = f"{P}/planned/{first.json()['id']}"
    moved = client.put(url, json={"planned_on": "2026-12-21", "kind": "other", "title": "Stretching"})     # no weekly_on: it stays
    assert moved.json()["weekly_on"] == DAY
    assert client.put(url, json={"planned_on": DAY, "kind": "run"}).json()["weekly_on"] is None
    assert client.post(f"{P}/planned", json={"planned_on": DAY, "kind": "run", "weekly_on": DAY}).status_code == 422


def test_a_gym_day_that_becomes_something_else_leaves_the_weekly_plan(client, as_user):
    as_user("str_yoga")
    gym = client.post(f"{P}/planned", json={"planned_on": DAY, "kind": "gym", "weekly_on": DAY}).json()
    client.post(f"{P}/planned", json={"planned_on": DAY, "kind": "other", "title": "Stretching", "weekly_on": DAY})
    changed = client.put(f"{P}/planned/{gym['id']}", json={"planned_on": DAY, "kind": "other", "title": "Yoga"})
    assert changed.status_code == 200 and changed.json()["weekly_on"] is None, changed.text


def test_a_kind_change_onto_a_taken_date_is_a_409(client, as_user):
    as_user("str_taken")
    gym = client.post(f"{P}/planned", json={"planned_on": DAY, "kind": "gym", "weekly_on": DAY}).json()
    client.post(f"{P}/planned", json={"planned_on": DAY, "kind": "crossfit", "weekly_on": DAY})
    assert client.put(f"{P}/planned/{gym['id']}", json={"planned_on": DAY, "kind": "crossfit"}).status_code == 409

"""Runs, the schedule and the training profile (ADR 0033)."""
from __future__ import annotations

from datetime import date, timedelta

RUN = {"performed_on": "2026-12-20", "distance_m": 8_200, "duration_s": 2_700}
PROFILE = {"level": "runs", "crossfit_days": [5, 1, 3, 3], "gym_days": [6], "runs_per_week": 3, "weekly_run_m": 18_000,
           "longest_run_m": 8_000, "goal": "10k", "watch": "garmin"}


def test_a_run_life_cycle(client, as_user):
    as_user("run_a")
    r = client.post("/api/v1/runs", json={**RUN, "kind": "long", "avg_hr": 148, "notes": "  windy "})
    assert r.status_code == 201, r.text
    a = r.json()
    assert (a["kind"], a["avg_hr"], a["notes"], a["source"], a["external_id"]) == ("long", 148, "windy", "manual", None)
    b = client.put(f"/api/v1/runs/{a['id']}", json={**RUN, "distance_m": 8_500, "rpe": 6.5}).json()
    assert (b["distance_m"], b["rpe"], b["kind"]) == (8_500, 6.5, "easy")
    assert client.get("/api/v1/bootstrap").json()["runs"] == [b]
    as_user("run_b")
    assert client.get("/api/v1/runs").json() == []
    assert client.put(f"/api/v1/runs/{a['id']}", json=RUN).status_code == 404
    assert client.delete(f"/api/v1/runs/{a['id']}").status_code == 404
    as_user("run_a")
    assert client.delete(f"/api/v1/runs/{a['id']}").status_code == 204
    assert client.get("/api/v1/runs").json() == []


def test_a_run_from_the_watch_is_stored_once_and_keeps_your_changes(client, as_user):
    as_user("run_watch")
    body = {**RUN, "source": "health", "external_id": "ABC-1"}
    first = client.post("/api/v1/runs", json=body)
    assert first.status_code == 201, first.text
    client.put(f"/api/v1/runs/{first.json()['id']}", json={**RUN, "kind": "tempo", "notes": "mine"})
    again = client.post("/api/v1/runs", json=body)
    assert again.status_code == 200 and again.json()["id"] == first.json()["id"] and again.json()["notes"] == "mine"
    assert len(client.get("/api/v1/runs").json()) == 1
    as_user("run_watch2")                                     # the same id of someone else is another run
    assert client.post("/api/v1/runs", json=body).status_code == 201
    assert client.post("/api/v1/runs", json={**RUN, "source": "health"}).status_code == 422
    assert client.post("/api/v1/runs", json={**RUN, "external_id": "x"}).status_code == 422
    assert client.post("/api/v1/runs", json={**RUN, "distance_m": 0}).status_code == 422


def test_the_profile_is_asked_once_and_can_change(client, as_user):
    as_user("prof")
    assert client.get("/api/v1/profile").json() is None and client.get("/api/v1/bootstrap").json()["profile"] is None
    r = client.put("/api/v1/profile", json=PROFILE)
    assert r.status_code == 200, r.text
    assert r.json()["crossfit_days"] == [1, 3, 5] and r.json()["goal_on"] is None
    assert client.put("/api/v1/profile", json={"level": "lifts"}).json()["runs_per_week"] == 0
    assert client.get("/api/v1/bootstrap").json()["profile"]["level"] == "lifts"
    for bad in ({"level": "pro"}, {**PROFILE, "gym_days": [8]}, {**PROFILE, "runs_per_week": 7}):
        assert client.put("/api/v1/profile", json=bad).status_code == 422


def test_planning_your_own_week(client, as_user):
    as_user("plan_a")
    ex = client.get("/api/v1/exercises").json()[0]["id"]
    routine = client.post("/api/v1/routines", json={"name": "Legs", "items": [{"exercise_id": ex}]}).json()["id"]
    gym = client.post("/api/v1/planned", json={"planned_on": "2026-12-28", "kind": "gym", "title": " Leg  day ", "routine_id": routine})
    assert gym.status_code == 201, gym.text
    assert gym.json()["title"] == "Leg day" and gym.json()["status"] == "planned" and gym.json()["source"] == "self"
    steps = [{"block": 1, "kind": "warmup", "duration_s": 600}, {"block": 2, "kind": "work", "distance_m": 400, "repeats": 6},
             {"block": 2, "kind": "recovery", "duration_s": 90, "repeats": 6}]
    run = client.post("/api/v1/planned", json={"planned_on": "2026-12-29", "kind": "run", "run_kind": "intervals", "steps": steps}).json()
    assert [(s["block"], s["kind"], s["repeats"]) for s in run["steps"]] == [(1, "warmup", 1), (2, "work", 6), (2, "recovery", 6)]
    done = client.put(f"/api/v1/planned/{run['id']}", json={"planned_on": "2026-12-30", "kind": "run", "distance_m": 5000, "status": "done"}).json()
    assert done["steps"] == [] and done["status"] == "done"
    assert [p["id"] for p in client.get("/api/v1/planned", params={"from": "2026-12-29"}).json()] == [run["id"]]
    # deleting the routine leaves the day on the schedule
    assert client.delete(f"/api/v1/routines/{routine}").status_code == 204
    assert client.get("/api/v1/planned").json()[0]["routine_id"] is None
    # a plan is never training
    assert client.get("/api/v1/sessions").json() == [] and client.get("/api/v1/runs").json() == []
    for bad in ({"kind": "crossfit", "distance_m": 5000}, {"kind": "run", "routine_id": routine}, {"kind": "run", "steps": [{"block": 1, "kind": "work"}]}):
        assert client.post("/api/v1/planned", json={"planned_on": "2026-12-28", **bad}).status_code == 422
    as_user("plan_b")
    assert client.get("/api/v1/planned").json() == []
    assert client.delete(f"/api/v1/planned/{gym.json()['id']}").status_code == 404
    assert client.post("/api/v1/planned", json={"planned_on": "2026-12-28", "kind": "gym", "routine_id": routine}).status_code == 404


def test_klift_proposes_and_you_accept(client, as_user):
    as_user("prop")
    today = date.today()
    monday = today + timedelta(days=7 - today.weekday())
    ask = {"start": monday.isoformat()}
    assert client.get("/api/v1/plan/runs", params=ask).status_code == 422          # not asked yet
    client.put("/api/v1/profile", json=PROFILE)
    proposal = client.get("/api/v1/plan/runs", params=ask).json()
    assert proposal and {p["source"] for p in proposal} == {"klift"} and client.get("/api/v1/planned").json() == []
    assert not {date.fromisoformat(p["planned_on"]).isoweekday() for p in proposal} & {1, 3, 5}

    mine = client.post("/api/v1/planned", json={"planned_on": monday.isoformat(), "kind": "crossfit"}).json()
    r = client.post("/api/v1/planned/batch", json={"workouts": proposal, "replace_from": monday.isoformat()})
    assert r.status_code == 201 and len(r.json()) == len(proposal), r.text
    first = r.json()[0]
    client.put(f"/api/v1/planned/{first['id']}", json={**{k: first[k] for k in ("planned_on", "kind", "run_kind", "distance_m", "source", "title")}, "status": "done"})
    # a second plan replaces what Klift planned, but not your own days or what is done
    again = client.post("/api/v1/planned/batch", json={"workouts": proposal[:1], "replace_from": monday.isoformat()}).json()
    left = {p["id"] for p in client.get("/api/v1/planned").json()}
    assert left == {mine["id"], first["id"], again[0]["id"]}
    # all or nothing
    assert client.post("/api/v1/planned/batch", json={"workouts": [proposal[0], {"planned_on": "x", "kind": "run"}]}).status_code == 422


def test_real_runs_say_more_than_the_profile(client, as_user):
    as_user("real")
    client.put("/api/v1/profile", json={**PROFILE, "goal": "none", "weekly_run_m": 5_000, "longest_run_m": 3_000})
    today = date.today()
    small = sum(p["distance_m"] for p in client.get("/api/v1/plan/runs", params={"start": today.isoformat()}).json())
    for i in range(1, 9):
        client.post("/api/v1/runs", json={"performed_on": (today - timedelta(days=3 * i)).isoformat(), "distance_m": 15_000, "duration_s": 5_000})
    big = sum(p["distance_m"] for p in client.get("/api/v1/plan/runs", params={"start": today.isoformat()}).json())
    assert big > 2 * small


def test_the_profile_counts_until_the_log_goes_back_three_weeks(client, as_user):
    today = date.today()

    def first_week(user, *runs):
        as_user(user)
        client.put("/api/v1/profile", json={**PROFILE, "goal": "none", "crossfit_days": [], "weekly_run_m": 20_000, "longest_run_m": 8_000})
        for days_ago, m in runs:
            client.post("/api/v1/runs", json={"performed_on": (today - timedelta(days=days_ago)).isoformat(), "distance_m": m, "duration_s": 1_800})
        return client.get("/api/v1/plan/runs", params={"start": today.isoformat()}).json()
    asked = first_week("log_none")
    assert first_week("log_new", (20, 5_000)) == asked                     # one run of 5 km is not 1 km a week
    assert sum(p["distance_m"] for p in first_week("log_old", (22, 5_000), (2, 5_000))) < sum(p["distance_m"] for p in asked) / 2
    # nothing in the last four weeks: start again with little, whatever the profile says
    assert max(p["distance_m"] for p in first_week("log_break", (60, 9_000))) <= 3_500
    as_user("real")
    assert client.get("/api/v1/plan/runs", params={"start": "2020-01-01"}).status_code == 422


def test_the_plan_has_paces_and_checks_the_goal(client, as_user):
    as_user("paces")
    today = date.today()
    ask = {"start": today.isoformat()}
    half = {**PROFILE, "goal": "half", "goal_on": (today + timedelta(days=80)).isoformat()}
    client.put("/api/v1/profile", json=half)
    check = client.get("/api/v1/plan/goal", params=ask).json()
    assert check == {"based_on": None, "goal_time_s": None, "estimate_s": None, "too_fast": False, "weekly_m": 18_000, "longest_m": 8_000,
                     "from_log": False, "paces": {}}
    assert not [p for p in client.get("/api/v1/plan/runs", params=ask).json() if p["pace_fast_s"]]
    # real runs, all easy at 6:07: good for about 1:51
    for i in range(1, 9):
        client.post("/api/v1/runs", json={"performed_on": (today - timedelta(days=3 * i)).isoformat(), "distance_m": 10_000, "duration_s": 3_670})
    check = client.get("/api/v1/plan/goal", params=ask).json()
    assert check["based_on"] == "runs" and abs(check["estimate_s"] - 6_660) < 60 and check["paces"]["easy"]["fast_s"] < 367 < check["paces"]["easy"]["slow_s"]
    client.put("/api/v1/profile", json={**half, "goal_time_s": 6_600})
    check = client.get("/api/v1/plan/goal", params=ask).json()
    assert check["based_on"] == "goal" and not check["too_fast"] and check["paces"]["race"] == {"fast_s": 310, "slow_s": 316}
    client.put("/api/v1/profile", json={**half, "goal_time_s": 5_400})
    assert client.get("/api/v1/plan/goal", params=ask).json()["too_fast"] is True
    # a warning, never a refusal; and the paces are saved with the plan, also in the steps
    plan = client.get("/api/v1/plan/runs", params=ask).json()
    saved = client.post("/api/v1/planned/batch", json={"workouts": plan, "replace_from": today.isoformat()})
    assert saved.status_code == 201, saved.text
    for asked, got in zip(plan, saved.json()):
        assert (asked["pace_fast_s"], asked["pace_slow_s"], asked["steps"]) == (got["pace_fast_s"], got["pace_slow_s"], got["steps"])
    assert any(st["pace_fast_s"] for p in saved.json() for st in p["steps"])
    # a goal time means nothing without a race
    client.put("/api/v1/profile", json={**half, "goal": "fitness", "goal_time_s": 5_400})
    check = client.get("/api/v1/plan/goal", params=ask).json()
    assert check["based_on"] == "runs" and check["estimate_s"] is None and "race" not in check["paces"]


def test_a_pace_is_a_range_and_only_for_runs(client, as_user):
    as_user("pace_bad")
    run = {"planned_on": "2026-12-29", "kind": "run", "distance_m": 5_000}
    assert client.post("/api/v1/planned", json={**run, "pace_fast_s": 350, "pace_slow_s": 380}).status_code == 201
    for bad in ({**run, "pace_fast_s": 350}, {**run, "pace_fast_s": 380, "pace_slow_s": 350}, {**run, "pace_fast_s": 60, "pace_slow_s": 90},
                {"planned_on": "2026-12-29", "kind": "gym", "pace_fast_s": 350, "pace_slow_s": 380}):
        assert client.post("/api/v1/planned", json=bad).status_code == 422


def test_the_plan_starts_from_normal_weeks(client, as_user):
    today = date.today()

    def start(user, *runs):
        as_user(user)
        client.put("/api/v1/profile", json={**PROFILE, "crossfit_days": [], "weekly_run_m": 30_000, "longest_run_m": 16_000, "goal": "half"})
        for days_ago, m in runs:
            client.post("/api/v1/runs", json={"performed_on": (today - timedelta(days=days_ago)).isoformat(), "distance_m": m, "duration_s": m * 36 // 100})
        ask = {"start": (today + timedelta(days=1)).isoformat()}
        check = client.get("/api/v1/plan/goal", params=ask).json()
        long = max(p["distance_m"] for p in client.get("/api/v1/plan/runs", params=ask).json()[:3])
        return check["from_log"], check["weekly_m"], check["longest_m"], long
    # days ago count from tomorrow: 0-6 is the last week, 7-13 the one before, and so on
    old = (40, 5_000)
    # two weeks of 27 km, two light ones: the average is 18 km, the normal week 27
    runs = [(1, 16_000), (3, 6_000), (6, 5_000), (8, 9_000), (15, 15_000), (17, 7_000), (20, 5_000), (22, 9_000)]
    assert start("weeks_light", old, *runs)[:3] == (True, 27_000, 16_000)
    # a week belongs to one window only: day 6 is in the last one, day 7 in the one before
    assert start("weeks_edge", old, (6, 10_000), (7, 4_000))[1] == 7_000
    assert start("weeks_one", old, (2, 20_000))[1] == 10_000                    # one week after a break: half of it
    assert start("weeks_none", old)[:3] == (True, 5_000, None)
    assert start("weeks_new", (2, 5_000))[:3] == (False, 30_000, 16_000)       # the answers count until the log goes back three weeks

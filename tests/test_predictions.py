"""Race times from the runs in the log, next to the goal, and how a run felt (ADR 0074)."""
from __future__ import annotations

from datetime import date, timedelta

P = "/api/v1"
TODAY = date.today()


def run(client, days_ago: int, metres: int = 10_000, seconds: int = 3_670, **more) -> dict:
    r = client.post(f"{P}/runs", json={"performed_on": (TODAY - timedelta(days=days_ago)).isoformat(), "distance_m": metres, "duration_s": seconds, **more})
    assert r.status_code == 201, r.text
    return r.json()


def ask(client) -> dict:
    r = client.get(f"{P}/runs/predictions", params={"on": TODAY.isoformat()})
    assert r.status_code == 200, r.text
    return r.json()


def goal(client, **more):
    assert client.put(f"{P}/profile", json={"level": "runs", "runs_per_week": 3, **more}).status_code == 200


def test_too_few_runs_is_no_prediction(client, as_user):
    as_user("pred_none")
    assert ask(client) == {"based_on": None, "race_id": None, "runs": 0, "races": [], "goal": None, "trend_race": "10k",
                           "trend": [{"until": (TODAY - timedelta(weeks=w)).isoformat(), "time_s": None} for w in range(11, -1, -1)]}
    goal(client, goal="half", goal_time_s=6_300)
    run(client, 1), run(client, 3)
    got = ask(client)
    assert got["based_on"] is None and got["races"] == [] and got["goal"] == {"race": "half", "race_on": None, "time_s": 6_300, "pace_s": 299, "verdict": None}


def test_predicts_from_easy_runs_and_compares_with_the_goal(client, as_user):
    as_user("pred_easy")
    for i in range(4):
        run(client, 2 * i)                                                     # today's run counts
    got = ask(client)                                                          # no profile, no goal
    assert (got["based_on"], got["runs"], got["race_id"], got["goal"], got["trend_race"]) == ("runs", 4, None, None, "10k")
    assert [r["race"] for r in got["races"]] == ["5k", "10k", "half", "marathon"]
    assert all(r["fast_s"] < r["time_s"] < r["slow_s"] for r in got["races"]) and [r["pace_s"] for r in got["races"]] == sorted(r["pace_s"] for r in got["races"])
    half = got["races"][2]
    assert abs(half["time_s"] - 6_660) < 60 and abs(half["pace_s"] - 316) <= 3
    for chosen, verdict in ((half["time_s"] + 60, "ahead"), (half["time_s"], "ahead"), (half["time_s"] - 60, "close"), (5_400, "too_fast")):
        goal(client, goal="half", goal_on=(TODAY + timedelta(days=60)).isoformat(), goal_time_s=chosen)
        got = ask(client)
        assert got["goal"]["verdict"] == verdict and got["trend_race"] == "half" and got["trend"][-1]["time_s"] == half["time_s"]
    # the plan says the same
    check = client.get(f"{P}/plan/goal", params={"start": (TODAY + timedelta(days=1)).isoformat()}).json()
    assert check["estimate_s"] == half["time_s"] and check["too_fast"] is True
    goal(client, goal="half", goal_on=(TODAY - timedelta(days=1)).isoformat(), goal_time_s=6_600)   # over
    assert ask(client)["goal"] is None


def test_a_race_counts_most_and_the_trend_goes_back(client, as_user):
    as_user("pred_race")
    for i in range(50, 60, 3):
        run(client, i)                                                         # out of the last six weeks, in those of some weeks ago
    got = ask(client)
    assert got["based_on"] is None and got["trend"][-1]["time_s"] is None and got["trend"][-4]["time_s"]
    slow, best = run(client, 20, 10_000, 3_300, kind="race"), run(client, 10, 10_000, 3_000, kind="race")
    got = ask(client)
    assert slow["id"] != best["id"] == got["race_id"] and got["based_on"] == "race" and got["runs"] == 0
    assert abs(got["races"][1]["time_s"] - 3_000) <= 5
    assert got["races"][1]["slow_s"] - got["races"][1]["time_s"] < 100         # a race says more than easy runs


def test_only_for_about_today(client, as_user):
    as_user("pred_day")
    for day in ("2020-01-01", "0001-01-01", "9999-12-31"):
        assert client.get(f"{P}/runs/predictions", params={"on": day}).status_code == 422
    assert client.get(f"{P}/runs/predictions").status_code == 422


def test_how_a_run_felt(client, as_user):
    as_user("feel")
    r = run(client, 1, feel=4, rpe=3)
    assert r["feel"] == 4 and run(client, 2)["feel"] is None and run(client, 3, feel=0)["feel"] is None
    body = {"performed_on": r["performed_on"], "distance_m": 9_000, "duration_s": 3_000}
    put = lambda **more: client.put(f"{P}/runs/{r['id']}", json={**body, **more})   # noqa: E731
    assert put().json()["feel"] == 4                                           # an older app doesn't know it
    assert put(feel=2).json()["feel"] == 2 and put(feel=0).json()["feel"] is None
    assert put(feel=6).status_code == 422 and put(feel=-1).status_code == 422
    assert client.get(f"{P}/bootstrap").json()["runs"][0]["feel"] is None

"""The kind of a run from a watch comes from its distance and pace (ADR 0055)."""
from __future__ import annotations

import pytest
from sqlalchemy import create_engine, text

from app import migrate, pace
from app.config import settings

HALF_150 = pace.paces(pace.fitness(pace.RACE_M["half"], 6_600), "half", 6_600)      # easy 5:48 to 6:21, tempo 4:57 to 5:09
PROFILE = {"level": "runs", "runs_per_week": 3, "goal": "half", "goal_time_s": 6_600}


def at(metres: int, minutes: int, seconds: int) -> tuple[int, int]:
    """A distance, and its time at a pace per kilometre."""
    return metres, metres * (minutes * 60 + seconds) // 1000


@pytest.mark.parametrize("run,longest,kind", [
    (at(5_000, 4, 45), 16_000, "tempo"), (at(5_000, 5, 27), 16_000, "tempo"), (at(5_000, 5, 30), 16_000, "easy"), (at(8_000, 6, 40), 16_000, "easy"),
    (at(16_000, 5, 30), 15_000, "long"), (at(12_800, 5, 40), 16_000, "long"), (at(12_700, 5, 40), 16_000, "easy"),
    (at(8_000, 6, 0), 8_000, "easy"),                                  # 48 minutes is not long, also when it is your longest
    (at(16_000, 4, 50), 16_000, "long"),                               # long goes before fast
    (at(14_000, 6, 0), None, "easy"), (at(15_000, 6, 0), None, "long"),    # nothing to compare with: 90 minutes
])
def test_the_rule(run, longest, kind):
    assert pace.kind_of(*run, HALF_150, longest) == kind


def test_without_paces_nothing_is_fast():
    assert pace.kind_of(*at(5_000, 3, 30), None, 10_000) == "easy" and pace.kind_of(*at(16_000, 5, 30), None, 16_000) == "long"


def send(client, number: int, day: str, run: tuple[int, int], **more) -> dict:
    r = client.post("/api/v1/runs", json={"performed_on": day, "distance_m": run[0], "duration_s": run[1], "source": "health", "external_id": f"W-{number}", **more})
    assert r.status_code == 201, r.text
    return r.json()


def test_a_run_from_the_watch_gets_its_kind(client, as_user):
    as_user("kinds_a")
    client.put("/api/v1/profile", json=PROFILE)
    assert send(client, 1, "2026-12-05", at(15_000, 5, 50))["kind"] == "easy"            # 87 minutes, and nothing to compare it with
    assert send(client, 2, "2026-12-12", at(16_000, 5, 30))["kind"] == "long"
    fast = send(client, 3, "2026-12-15", at(5_000, 4, 45))
    assert fast["kind"] == "tempo" and send(client, 4, "2026-12-16", at(6_000, 6, 0))["kind"] == "easy"
    # what the plan or the user says stays, and so does a run typed in by hand
    assert send(client, 5, "2026-12-17", at(6_000, 6, 0), kind="intervals")["kind"] == "intervals"
    assert client.post("/api/v1/runs", json={"performed_on": "2026-12-18", "distance_m": 5_000, "duration_s": 1_425}).json()["kind"] == "easy"
    mine = {"performed_on": "2026-12-15", "distance_m": 5_000, "duration_s": 1_425, "kind": "easy"}
    assert client.put(f"/api/v1/runs/{fast['id']}", json=mine).json()["kind"] == "easy"
    migrate.run()
    assert {r["external_id"]: r["kind"] for r in client.get("/api/v1/runs").json()} == {"W-1": "easy", "W-2": "long", "W-3": "easy", "W-4": "easy", "W-5": "intervals", None: "easy"}


def test_a_race_and_old_runs_are_no_measure_for_a_long_run(client, as_user):
    as_user("kinds_race")
    send(client, 1, "2026-09-01", at(30_000, 6, 0), kind="long")                         # more than six weeks before
    send(client, 2, "2026-12-01", at(42_195, 5, 0), kind="race")
    send(client, 3, "2026-12-05", at(12_000, 5, 30))
    assert send(client, 4, "2026-12-12", at(12_000, 5, 30))["kind"] == "long"


def test_paces_from_runs_without_a_goal(client, as_user):
    as_user("kinds_runs")
    for n, day in enumerate(("2026-12-01", "2026-12-03", "2026-12-05")):
        assert send(client, n, day, at(8_000, 6, 7))["kind"] == "easy"
    assert send(client, 9, "2026-12-07", at(5_000, 4, 45))["kind"] == "tempo"


def test_runs_from_before_the_rule_change_once(client, as_user):
    """A deploy looks at them, oldest first. Not at runs by hand, and not at one that someone changed."""
    as_user("kinds_old")
    client.put("/api/v1/profile", json=PROFILE)
    owner = create_engine(settings.database_url)
    try:
        with owner.begin() as conn:
            for source, number, day, run in (("health", "O-1", "2026-12-01", at(14_000, 6, 0)), ("health", "O-2", "2026-12-08", at(16_000, 5, 45)),
                                             ("health", "O-3", "2026-12-10", at(5_000, 4, 45)), ("manual", None, "2026-12-11", at(5_000, 4, 45))):
                conn.execute(text("INSERT INTO runs (user_id, performed_on, distance_m, duration_s, source, external_id) VALUES ('kinds_old', :day, :m, :s, :source, :id)"),
                             {"day": day, "m": run[0], "s": run[1], "source": source, "id": number})
        migrate.run()
        runs = {r["external_id"]: r for r in client.get("/api/v1/runs").json()}
        assert {k: r["kind"] for k, r in runs.items()} == {"O-1": "easy", "O-2": "long", "O-3": "tempo", None: "easy"}
        client.put(f"/api/v1/runs/{runs['O-3']['id']}", json={"performed_on": "2026-12-10", "distance_m": 5_000, "duration_s": 1_425, "kind": "easy"})
        migrate.run()
        assert [r["kind"] for r in client.get("/api/v1/runs").json() if r["external_id"] == "O-3"] == ["easy"]
    finally:
        owner.dispose()

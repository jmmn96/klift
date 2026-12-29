"""The rules of the run planner (ADR 0033). No database."""
from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from itertools import product

import pytest

from app import pace
from app.planner import LONGEST_M, WEEK_M, Wishes, days, propose

MON = date(2027, 1, 4)


def wishes(**kw) -> Wishes:
    return Wishes(**{"gym_days": set(), "crossfit_days": {1, 3, 5}, "runs_per_week": 3, "weekly_run_m": 20_000, "longest_run_m": 8_000, **kw})


def weekly(runs, start=MON):
    out = defaultdict(int)
    for r in runs:
        out[(r.planned_on - start).days // 7] += r.distance_m
    return [out[i] for i in range(max(out) + 1)]


def test_runs_go_between_crossfit_days():
    runs = [r for r in propose(wishes(), MON) if r.planned_on < MON + timedelta(days=7)]
    assert len(runs) == 3 and not {r.planned_on.isoweekday() for r in runs} & {1, 3, 5}
    long = next(r for r in runs if r.run_kind == "long")
    assert long.planned_on.isoweekday() >= 6
    hard = next(r for r in runs if r.run_kind in ("tempo", "intervals"))
    assert abs((long.planned_on - hard.planned_on).days) >= 2


@pytest.mark.parametrize("n", range(2, 7))
def test_the_long_run_takes_a_free_weekend_day(n):
    for gym in (set(), {6}, {7}, {2, 6}):
        assert {r.planned_on.isoweekday() for r in propose(wishes(gym_days=gym, runs_per_week=n), MON) if r.run_kind == "long"} <= {6, 7} - gym


def test_crossfit_most_days_means_easy_runs_only():
    runs = propose(wishes(crossfit_days={1, 2, 3, 4, 5}, runs_per_week=3), MON)
    assert {r.run_kind for r in runs} == {"easy", "long"}
    assert all(r.planned_on.isoweekday() >= 6 for r in runs if r.run_kind == "long")


def test_a_light_day_takes_any_run_and_a_free_day_goes_first():
    def on(**kw):
        return {r.run_kind: r.planned_on.isoweekday() for r in propose(wishes(crossfit_days=set(), **kw), MON) if r.planned_on < MON + timedelta(days=7)}
    assert on(light_days={6})["long"] == 7 and on(light_days={6, 7})["long"] in (6, 7)
    assert on(gym_days={6, 7}, light_days=set())["long"] == on(gym_days={6, 7}, light_days={6, 7})["long"]   # the gym that day counts, not the yoga
    every = {1, 2, 3, 4, 5, 6, 7}
    assert on(light_days=every) == on()                                     # nothing to choose between: as without them


def test_a_hard_run_keeps_away_from_leg_days():
    def on(gym, legs, n=3, **kw):
        return days(wishes(crossfit_days=set(), gym_days=gym, leg_days=legs, runs_per_week=n, **kw), ["long", "hard"] + ["easy"] * (n - 2))
    where = {kind: day for day, kind in on({1, 2, 3, 4, 5}, {1, 3}).items()}
    assert where["hard"] == 5 or where["hard"] not in {1, 2, 3, 4}         # not on Monday or Wednesday, nor the day after
    assert where["long"] in (6, 7)
    # other lifting that day is better than the day after a leg day, and that is better than the leg day itself
    assert {kind: day for day, kind in on({2, 4}, {4}).items()}["hard"] not in {4, 5}
    # legs on Friday: the long run waits until Sunday. On Saturday: still the weekend, not a weekday
    assert {kind: day for day, kind in on({5}, {5}).items()}["long"] == 7
    assert {kind: day for day, kind in on({6}, {6}).items()}["long"] == 7


def test_leg_days_change_only_the_days():
    """The same runs, on other days. The easy runs of someone with only easy runs don't move at all."""
    for n, legs in product(range(1, 7), ({1}, {2, 5}, {1, 3, 5}, {6})):
        w = {"crossfit_days": set(), "gym_days": legs, "runs_per_week": n, "goal": "half", "goal_on": MON + timedelta(weeks=9, days=6)}
        plain, with_legs = propose(wishes(**w), MON), propose(wishes(**w, leg_days=legs), MON)
        def week(runs, i):
            return sorted((r.run_kind, r.distance_m) for r in runs if (r.planned_on - MON).days // 7 == i)
        assert all(week(plain, i) == week(with_legs, i) for i in range(7))  # the weeks before the race depend on the day
    easy = ["easy"] * 3
    assert days(wishes(gym_days={1, 3}, leg_days={1, 3}), easy) == days(wishes(gym_days={1, 3}), easy)


def test_grows_slowly_and_rests_every_fourth_week():
    w = weekly(propose(wishes(goal="half", runs_per_week=5, goal_on=MON + timedelta(weeks=14, days=6)), MON))
    assert w[0] <= 20_000 and all(m <= max(w[:i]) * 1.1 + 0.01 for i, m in enumerate(w) if i)
    assert w[10] > w[0] * 1.5                                              # and it does grow
    assert w[3] < w[2] and w[7] < w[6]


@pytest.mark.parametrize("goal,taper", [("5k", 1), ("10k", 1), ("half", 2), ("marathon", 2)])
def test_tapers_and_ends_with_the_race(goal, taper):
    race = MON + timedelta(weeks=11, days=6)
    runs = propose(wishes(goal=goal, goal_on=race), MON)
    assert runs[-1].planned_on == race and runs[-1].run_kind == "race"
    assert not [r for r in runs if r.planned_on == race - timedelta(days=1)]
    before = [r for r in runs if r.run_kind != "race"]
    w = weekly(before)
    assert w[-1] < max(w[:-taper]) * 0.6
    assert max(r.distance_m for r in before) <= LONGEST_M[goal]


def test_never_plans_the_past_and_nothing_for_no_runs():
    thursday = MON + timedelta(days=3)
    runs = propose(wishes(), thursday)
    assert runs and min(r.planned_on for r in runs) >= thursday
    assert propose(wishes(runs_per_week=0), MON) == []
    past = propose(wishes(goal="10k", goal_on=MON - timedelta(days=30)), MON)  # a race that is over: four weeks
    assert max(r.planned_on for r in past) < MON + timedelta(weeks=4) and all(r.run_kind != "race" for r in past)


def test_steps_add_up_to_the_distance():
    for r in propose(wishes(goal="10k", goal_on=MON + timedelta(weeks=9)), MON):
        if r.steps:
            assert sum((s.distance_m or 0) * s.repeats for s in r.steps) == r.distance_m
            assert [s.kind for s in r.steps][0] == "warmup" and [s.kind for s in r.steps][-1] == "cooldown"


def test_every_profile_gets_a_safe_plan():
    """One run a day at most, the same answer every time, and no run longer than the week's rules allow."""
    for n, cf, gym, goal in product(range(1, 7), (set(), {2, 4}, {1, 2, 3, 4, 5}, set(range(1, 8))), (set(), {1, 4, 6}), LONGEST_M):
        w = wishes(runs_per_week=n, crossfit_days=cf, gym_days=gym, goal=goal, goal_on=MON + timedelta(weeks=8, days=5), weekly_run_m=None, longest_run_m=None)
        runs = propose(w, MON)
        dates = [r.planned_on for r in runs]
        assert runs == propose(w, MON) and len(dates) == len(set(dates)) and dates == sorted(dates)
        assert all(2_000 <= r.distance_m <= LONGEST_M[goal] for r in runs if r.run_kind != "race")


@pytest.mark.parametrize("n", range(1, 7))
def test_the_limits_hold_for_every_profile(n):
    """Week 1 is what you run now, no week and no training run grows by more than 10%, and none is longer than the long run."""
    for cf, now, longest, goal in product((set(), {1, 3, 5}, {1, 2, 3, 4, 5}), (None, 0, 1_000, 3_000, 8_000, 20_000, 60_000),
                                          (None, 1_500, 3_000, 8_000, 15_000), LONGEST_M):
        runs = [r for r in propose(wishes(runs_per_week=n, crossfit_days=cf, weekly_run_m=now, longest_run_m=longest, goal=goal,
                                          goal_on=MON + timedelta(weeks=11, days=6)), MON) if r.run_kind != "race"]
        w, about = weekly(runs), (n, cf, now, longest, goal)
        assert 0 < w[0] <= (now or 5_000), about
        assert all(m <= max(w[:i]) * 1.1 + 0.01 for i, m in enumerate(w) if i), about
        top = longest or max(r.distance_m for r in runs if r.planned_on < MON + timedelta(days=7))
        for i in range(len(w)):
            week = [r for r in runs if (r.planned_on - MON).days // 7 == i]
            grow = 1 if i == 0 else 1.1 if top < 10_000 else 1.07
            assert max(r.distance_m for r in week) <= top * grow + 0.01, about
            assert all(r.distance_m <= max(x.distance_m for x in week if x.run_kind == "long") for r in week if any(x.run_kind == "long" for x in week)), about
            top = max(top, *(r.distance_m for r in week))


@pytest.mark.parametrize("goal", LONGEST_M)
def test_a_week_has_a_ceiling_by_goal_and_number_of_runs(goal):
    for n, now, longest in product(range(1, 7), (5_000, 12_000, 30_000, 64_000, 90_000), (None, 6_000, 25_000)):
        runs = propose(wishes(runs_per_week=n, crossfit_days=set(), weekly_run_m=now, longest_run_m=longest, goal=goal,
                              goal_on=MON + timedelta(weeks=18, days=6)), MON)
        w = weekly([r for r in runs if r.run_kind != "race"])              # the race comes on top
        assert max(w) <= max(WEEK_M[goal][n - 1], now), (goal, n, now, longest)


def test_a_half_marathon_on_three_runs_stays_at_thirty_kilometres():
    def plan(now, n=3):
        return [r for r in propose(wishes(crossfit_days=set(), runs_per_week=n, weekly_run_m=now, longest_run_m=10_000, goal="half",
                                          goal_on=MON + timedelta(weeks=15, days=6)), MON) if r.run_kind != "race"]
    assert 28_000 < max(weekly(plan(20_000))) <= 30_000
    assert 15_000 <= max(r.distance_m for r in plan(20_000)) <= 18_000     # at most 60% of the week; from 10 km it grows by 7%
    assert 38_000 < max(weekly(plan(25_000, n=4))) <= 40_000
    above = weekly(plan(45_000, n=4))                                      # you run more already: kept, not cut and not grown
    assert 40_000 < max(above) <= 45_000


PACES = pace.paces(pace.fitness(pace.RACE_M["half"], 6_600), "half", 6_600)


def half(**kw):
    return propose(wishes(**{"goal": "half", "goal_on": MON + timedelta(weeks=11, days=6), "weekly_run_m": 30_000, "longest_run_m": 16_000, "paces": PACES, **kw}), MON)


def test_the_long_run_grows_by_seven_percent_from_ten_kilometres():
    assert [r.distance_m for r in half() if r.run_kind == "long"][:5] == [16_000, 17_000, 18_000, 13_500, 18_000]


def test_every_run_has_a_pace_and_the_hard_runs_take_turns():
    runs = half()
    for r in runs:
        assert (r.pace is None) == bool(r.steps)
        assert all(s.pace or s.kind == "recovery" for s in r.steps)
        assert not r.steps or sum(s.distance_m * s.repeats for s in r.steps) == r.distance_m
    hard = [r.title.split()[0] for r in runs if r.run_kind in ("tempo", "intervals")]
    assert hard[:4] == ["Tempo", "8", "Race", "Tempo"]
    assert runs[-1].pace == PACES.race


def test_every_second_long_run_ends_at_race_pace():
    weeks = {(r.planned_on - MON).days // 7 + 1 for r in half() if r.run_kind == "long" and r.steps}
    assert weeks == {2, 5, 7, 10}                                              # not 4 and 8, which are lighter, nor 11 and 12, before the race
    # never two race-pace runs in one week, for any length of plan
    long_plan = half(goal_on=MON + timedelta(weeks=18, days=6))
    for i in range(19):
        week = [r for r in long_plan if (r.planned_on - MON).days // 7 == i and r.run_kind != "race"]
        assert sum(any(s.pace == PACES.race for s in r.steps) for r in week) <= 1
    for calm in (half(crossfit_days={1, 2, 3, 4}), half(goal="10k"), half(paces=None)):
        assert not [r for r in calm if r.run_kind == "long" and r.steps]


def test_without_paces_the_plan_has_none():
    assert not [r for r in half(paces=None) if r.pace or any(s.pace for s in r.steps) or "ace pace" in r.title]


@pytest.mark.parametrize("goal,title", [("5k", "Race pace 4 × 1 km"), ("10k", "Race pace 2 × 2 km")])
def test_race_pace_for_short_races_comes_in_parts(goal, title):
    runs = half(goal=goal, paces=pace.paces(40, goal))
    assert title in {r.title for r in runs}


def test_little_running_means_few_short_runs():
    def first(**kw):
        return [r.distance_m for r in propose(wishes(crossfit_days=set(), **kw), MON) if r.planned_on < MON + timedelta(days=7)]
    assert first(runs_per_week=6, weekly_run_m=3_000, longest_run_m=None) == [3_000]
    assert len(first(runs_per_week=6, weekly_run_m=8_000, longest_run_m=None)) == 4
    assert first(runs_per_week=3, weekly_run_m=0, longest_run_m=None) == first(runs_per_week=3, weekly_run_m=None, longest_run_m=None)
    assert sum(first(runs_per_week=3, weekly_run_m=None, longest_run_m=None)) <= 5_000


def test_days_are_whole_weeks():
    assert set(days(wishes(), ["long", "hard", "easy"]).values()) == {"long", "hard", "easy"}

"""Training paces (ADR 0035), against Daniels' published tables. No database."""
from __future__ import annotations

import pytest

from app import pace
from app.pace import Done

# VDOT: race times, then the easy, tempo and interval pace per km (coacheseducation.com, Daniels' tables)
TABLE = {40: ({5_000: "24:08", 10_000: "50:03", 21_097.5: "1:50:59", 42_195: "3:49:45"}, ("6:07", "5:06", "4:42")),
         50: ({5_000: "19:57", 10_000: "41:21", 21_097.5: "1:31:35", 42_195: "3:10:49"}, ("5:07", "4:15", "3:55"))}


def s(text: str) -> int:
    return sum(int(x) * 60 ** i for i, x in enumerate(reversed(text.split(":"))))


@pytest.mark.parametrize("fit", TABLE)
def test_gives_back_the_published_tables(fit):
    races, training = TABLE[fit]
    for metres, time in races.items():
        assert abs(pace.fitness(metres, s(time)) - fit) < 0.1
        assert abs(pace.race_time(fit, metres) - s(time)) <= s(time) * 0.002
    p = pace.paces(fit)
    for (fast, slow), published in zip((p.easy, p.tempo, p.intervals), training):
        assert fast < s(published) < slow and abs((fast + slow) / 2 - s(published)) < 5
    assert p.race is None


def test_race_pace_is_the_goal_time():
    p = pace.paces(pace.fitness(pace.RACE_M["half"], s("1:50:00")), "half", s("1:50:00"))
    assert p.race[0] <= s("5:13") <= p.race[1] and p.race[1] - p.race[0] <= 7
    assert p.intervals < p.tempo < p.race < p.easy


def test_easy_runs_are_read_as_easy():
    easy = [Done(m, m * s("6:07") // 1000, "easy") for m in (6_000, 8_000, 16_000)]
    assert abs(pace.from_runs(easy) - 40) < 0.5                                # not 31, as if they were races
    assert abs(pace.from_runs([*easy, Done(5_000, s("20:00"), "easy"), Done(6_000, 6_000 * 7 // 10, "easy")]) - 40) < 0.5   # odd ones change nothing
    assert pace.from_runs(easy[:2]) is None and pace.from_runs([]) is None
    assert pace.from_runs([Done(8_000, s("40:00"), "tempo")] * 5) is None      # its average includes the warm-up
    assert abs(pace.from_runs([*easy, Done(10_000, s("45:16"), "race")]) - 45) < 0.1


def test_says_when_a_goal_is_out_of_reach():
    fit = 40
    assert pace.estimate(fit, "half") == pytest.approx(s("1:50:59"), abs=10)
    assert pace.is_too_fast(s("1:40:00"), pace.estimate(fit, "half")) and not pace.is_too_fast(s("1:47:00"), pace.estimate(fit, "half"))
    assert pace.estimate(fit, "marathon") > s("3:59:00")                       # the equations are too fast for a marathon


def easy(metres: int = 8_000, at: str = "6:07", **said) -> Done:
    return Done(metres, metres * s(at) // 1000, said.pop("kind", "easy"), **said)


def test_how_hard_a_run_was_goes_before_its_name():
    runs = [easy(), easy(), easy()]
    assert abs(pace.from_runs(runs) - 40) < 0.5
    hard = [easy(at="5:10", rpe=8)] * 4                                        # called easy by its pace, but it wasn't
    assert pace.from_runs([*runs, *hard]) == pace.from_runs(runs)
    assert pace.from_runs([*runs, *[easy(at="5:10", rpe=5)] * 4]) > 45
    assert pace.from_runs([*runs, *[easy(at="5:10", kind="tempo", rpe=3)] * 4]) > 45   # fast, and easy
    assert pace.from_runs([*runs, *[easy(at="5:10", kind="tempo", rpe=6)] * 4]) == pace.from_runs(runs)
    assert pace.from_runs([*runs, *[easy(at="5:10", kind="intervals", rpe=3)] * 4]) == pace.from_runs(runs)
    assert pace.from_runs(hard) is None


def test_a_bad_day_counts_only_without_enough_others():
    runs, bad = [easy(feel=3), easy(feel=5), easy()], [easy(at="7:00", feel=1), easy(at="7:00", feel=2)] * 2
    assert pace.from_runs([*runs, *bad]) == pace.from_runs(runs)
    assert pace.from_runs([*runs[:2], *bad]) < pace.from_runs(runs)            # better than no answer


def test_a_marathon_predicts_itself():
    fit = pace.from_runs([Done(42_195, s("3:50:00"), "race")])
    assert abs(pace.estimate(fit, "marathon") - s("3:50:00")) < 15
    half = pace.from_runs([Done(21_098, s("1:50:59"), "race")])
    assert abs(pace.estimate(half, "half") - s("1:50:59")) < 15 and pace.estimate(half, "marathon") > s("3:59:00")
    assert pace.of_race(Done(1_000, 240, "race")) is None and pace.of_race(Done(10_000, 3_000, "tempo")) is None

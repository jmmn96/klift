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

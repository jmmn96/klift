"""Training paces from a goal time or from real runs (ADR 0035). No AI, no database.

Daniels and Gilbert's equations turn a race into one number for fitness: the oxygen a pace costs, divided by the share of
your maximum you can hold for that long. A training pace is that sum the other way round, at a fixed share. The shares below give
back Daniels' published pace table (tests/test_pace.py). A pace is in seconds per kilometre, as (fastest, slowest).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import median

RACE_M = {"5k": 5_000, "10k": 10_000, "half": 21_097.5, "marathon": 42_195}
EASY, TEMPO, INTERVALS = 0.70, 0.88, 0.973   # of your maximum
EASY_RANGE = (0.74, 0.66)
TOO_FAST = 0.05          # a goal this much faster than the estimate gets a warning
MARATHON_EXTRA = 1.05    # estimates from shorter runs are too fast for the marathon
MIN_EASY_RUNS = 3        # fewer say too little
WAS_HARD, WAS_EASY = 7, 4    # RPE: an easy run from 7 on wasn't easy, a fast one up to 4 was (ADR 0074)
BAD_DAY = 2              # felt weak or very weak
SPREAD = {"race": 0.03, "runs": 0.06}   # how far a prediction can be off, each way
LONG_PERCENT, LONG_S = 80, 3_600     # of your longest run, and at least this long
LONG_UNKNOWN_S = 5_400   # without an earlier run to compare with

Pace = tuple[int, int]


@dataclass(frozen=True)
class Paces:
    easy: Pace
    tempo: Pace
    intervals: Pace
    race: Pace | None = None


@dataclass(frozen=True)
class Done:
    """A run that was really done."""
    distance_m: int
    duration_s: int
    kind: str
    rpe: float | None = None
    feel: int | None = None      # 1 very weak to 5 very strong


def _cost(metres_a_minute: float) -> float:
    return -4.60 + 0.182258 * metres_a_minute + 0.000104 * metres_a_minute ** 2


def _share(minutes: float) -> float:
    return 0.8 + 0.1894393 * math.exp(-0.012778 * minutes) + 0.2989558 * math.exp(-0.1932605 * minutes)


def fitness(distance_m: float, seconds: float) -> float:
    """What a race says."""
    return _cost(distance_m / (seconds / 60)) / _share(seconds / 60)


def race_time(fit: float, distance_m: float) -> int:
    """The time for a race, in seconds: slower means less fitness, so halve the gap until it is found."""
    fast, slow = distance_m / 7.5, distance_m / 1.0      # metres a second
    for _ in range(50):
        middle = (fast + slow) / 2
        fast, slow = (middle, slow) if fitness(distance_m, middle) > fit else (fast, middle)
    return round(slow)


def _pace(fit: float, share: float) -> float:
    a, b, c = 0.000104, 0.182258, -4.60 - fit * share
    return 60_000 / ((-b + math.sqrt(b * b - 4 * a * c)) / (2 * a))


def of_race(r: Done) -> float | None:
    """What a race says, or None when this run is no race or too short. `estimate` makes a marathon slower than the equations do, so a
    marathon that was run is read the other way round: it predicts itself."""
    if r.kind != "race" or r.distance_m < 1_500 or r.duration_s < 300:
        return None
    return fitness(r.distance_m, r.duration_s / (MARATHON_EXTRA if r.distance_m >= 40_000 else 1))


def easy_runs(runs: list[Done]) -> list[Done]:
    """The runs that are read as easy. How hard it was goes before what it is called (ADR 0074). Runs on a bad day are left out when there are
    enough others: they say how someone felt, not how fit they are."""
    def was_easy(r: Done) -> bool:
        if r.distance_m < 3_000 or not 180 <= r.duration_s / r.distance_m * 1000 <= 720:
            return False
        if r.kind in ("easy", "long"):
            return r.rpe is None or r.rpe < WAS_HARD
        return r.kind == "tempo" and r.rpe is not None and r.rpe <= WAS_EASY
    easy = [r for r in runs if was_easy(r)]
    good = [r for r in easy if r.feel is None or r.feel > BAD_DAY]
    return good if len(good) >= MIN_EASY_RUNS else easy


def from_runs(runs: list[Done]) -> float | None:
    """Fitness from recent runs, or None when they say too little. An easy run is read as easy: read as a race it would make
    everyone look a quarter less fit. The middle one counts, so one odd run changes nothing. A race counts as a race. The
    average of a tempo or interval run includes its warm-up and says nothing."""
    races = [fit for r in runs if (fit := of_race(r)) is not None]
    if races:
        return max(races)
    easy = easy_runs(runs)
    return median(_cost(r.distance_m / (r.duration_s / 60)) / EASY for r in easy) if len(easy) >= MIN_EASY_RUNS else None


def estimate(fit: float, goal: str) -> int:
    return round(race_time(fit, RACE_M[goal]) * (MARATHON_EXTRA if goal == "marathon" else 1))


def is_too_fast(goal_time_s: int, estimate_s: int) -> bool:
    return goal_time_s < estimate_s * (1 - TOO_FAST)


def paces(fit: float, goal: str = "none", goal_time_s: int | None = None) -> Paces:
    def about(p: float, part: float) -> Pace:
        return round(p * (1 - part)), round(p * (1 + part))
    race = None
    if goal in RACE_M:
        race = about((goal_time_s or estimate(fit, goal)) / RACE_M[goal] * 1000, 0.01)
    return Paces(easy=(round(_pace(fit, EASY_RANGE[0])), round(_pace(fit, EASY_RANGE[1]))), tempo=about(_pace(fit, TEMPO), 0.02),
                 intervals=about(_pace(fit, INTERVALS), 0.02), race=race)


def kind_of(distance_m: int, duration_s: int, paces: Paces | None, longest_m: int | None) -> str:
    """What a run from a watch was: easy, tempo or long (ADR 0055). `longest_m` is the longest run of the weeks before it. A watch gives
    one average, so intervals look like a tempo run at best."""
    if duration_s >= LONG_S and distance_m * 100 >= longest_m * LONG_PERCENT if longest_m else duration_s >= LONG_UNKNOWN_S:
        return "long"
    if paces and duration_s / distance_m * 1000 < (paces.easy[0] + paces.tempo[1]) / 2:
        return "tempo"
    return "easy"

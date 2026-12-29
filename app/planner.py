"""Fits runs around the gym by fixed rules (ADR 0033). No AI, no database: a profile in, a proposal out.

The rules, on purpose simple and careful:
- The first week is what you run now; 5 km when you don't run or didn't say. After that no week is more than 10% above
  the biggest week before it. Every fourth week is 25% lighter.
- A week has a ceiling, by goal and by how many runs you asked for (ADR 0034). If you run more than that now, it stays at
  what you run and doesn't grow.
- No training run is more than 10% longer than your longest run before it, and from 10 km on no more than 7%: one run that is
  much longer than you are used to goes with more injuries than a longer week does (ADR 0033 has the studies). A race can be longer.
- Every run is at least 2 km, or your longest run now if that is less. When a week is too short for the runs you asked
  for, there are fewer until it has grown.
- The long run is at most 45% of the week (60% with three runs, 55% with two) and has a ceiling for each goal. No other run is longer.
- One hard run a week, and only from three runs a week and at most three CrossFit days: CrossFit is hard already.
  No long or hard run in the last days before a race.
- With a goal time or enough real runs, every run gets a pace (app/pace.py, ADR 0035). Then the hard run takes turns: tempo,
  intervals, race pace. Before a half or full marathon every second long run ends at race pace: about a fifth of it, never in a
  lighter week or the weeks before the race, and not when CrossFit already takes the place of the hard run.
- Days: the long run goes on a free day, at the weekend if it can. The hard run keeps away from the long run and
  from CrossFit. Easy runs take free days first, then gym days, then CrossFit days.
- What goes for CrossFit goes for every day that leaves tired legs, such as HYROX. A light day, such as yoga, can have any run: only a
  free day goes before it (ADR 0046).
- A gym day with work for the legs is worse for a hard run than another gym day, and so is the day after it. The long run keeps away from
  them too, but the weekend counts for more. Easy runs don't mind (ADR 0063).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from functools import lru_cache
from itertools import permutations

from .pace import Pace, Paces

RACE_M = {"5k": 5_000, "10k": 10_000, "half": 21_100, "marathon": 42_200}
LONGEST_M = {"none": 12_000, "fitness": 14_000, "5k": 10_000, "10k": 15_000, "half": 19_000, "marathon": 32_000}
_SHORT = (5_000, 10_000, 15_000, 22_000, 30_000, 35_000)
WEEK_M = {"none": _SHORT, "fitness": _SHORT, "5k": _SHORT,              # the most a week can be, for 1 to 6 runs
          "10k": (6_500, 13_000, 20_000, 30_000, 40_000, 45_000), "half": (10_000, 20_000, 30_000, 40_000, 55_000, 60_000),
          "marathon": (20_000, 40_000, 60_000, 65_000, 65_000, 65_000)}
START_WEEK_M = 5_000  # for someone who doesn't run now, or didn't say
MIN_RUN_M = 2_000
WEEKS = 4             # without a race: this many weeks at a time
MAX_WEEKS = 20


@dataclass
class Step:
    block: int
    kind: str
    distance_m: int | None = None
    duration_s: int | None = None
    repeats: int = 1
    pace: Pace | None = None


@dataclass
class Run:
    planned_on: date
    run_kind: str
    distance_m: int
    title: str
    notes: str = ""
    steps: list[Step] = field(default_factory=list)
    pace: Pace | None = None              # of the whole run. A run with steps has it in the steps


@dataclass
class Wishes:
    gym_days: set[int]        # 1 = Monday
    crossfit_days: set[int]   # and other days that leave tired legs (ADR 0046)
    runs_per_week: int
    weekly_run_m: int | None
    longest_run_m: int | None
    goal: str = "none"
    goal_on: date | None = None
    paces: Paces | None = None
    light_days: set[int] = field(default_factory=set)
    leg_days: set[int] = field(default_factory=set)   # gym days with work for the legs (ADR 0063)


def _down(m: float) -> int:
    """To 500 m, and to 100 m under 5 km, where 10% is less than 500 m. Never up: that would break the 10%."""
    step = 500 if m >= 5_000 else 100
    return int(m) // step * step


def _apart(a: int, b: int) -> int:
    """Days between two weekdays, over the weekend too."""
    return min((a - b) % 7, (b - a) % 7)


def days(w: Wishes, kinds: list[str]) -> dict[int, str]:
    """The best weekday for each run of a week. Small numbers: every way is tried, the lowest cost wins."""
    return dict(_days(frozenset(w.crossfit_days), frozenset(w.gym_days), frozenset(w.light_days), frozenset(w.leg_days), tuple(kinds)))


@lru_cache(maxsize=256)
def _days(crossfit_days: frozenset[int], gym_days: frozenset[int], light_days: frozenset[int],
          leg_days: frozenset[int], kinds: tuple[str, ...]) -> tuple[tuple[int, str], ...]:
    def cost(plan: dict[int, str]) -> tuple[int, tuple[int, ...]]:
        total = 0
        for day, kind in plan.items():
            crossfit, gym, light = day in crossfit_days, day in gym_days, day in light_days
            legs, after_legs = day in leg_days, (day - 2) % 7 + 1 in leg_days
            if kind == "long":
                total += 60 * crossfit + 40 * gym + 8 * light + (0 if day >= 6 else 25)
                total += 6 * ((day % 7) + 1 in crossfit_days)            # tired legs the day after
                total += 10 * legs + 8 * after_legs
            elif kind == "easy":
                total += 14 * crossfit + 5 * gym + 4 * light
            else:
                total += 50 * crossfit + 15 * gym + 6 * light
                total += 12 * sum(_apart(day, c) == 1 for c in crossfit_days)
                total += 25 * legs + 20 * after_legs                      # other lifting that day (15) is better than either
        hard = [d for d, k in plan.items() if k != "easy"]
        total += sum(45 for i, a in enumerate(hard) for b in hard[i + 1:] if _apart(a, b) < 2)
        total += sum(3 for i, a in enumerate(plan) for b in list(plan)[i + 1:] if _apart(a, b) == 1)
        return total, tuple(sorted(plan))                                  # a tie: the earlier days, so it is always the same
    best = min((dict(zip(p, kinds)) for p in permutations(range(1, 8), len(kinds))), key=cost)
    return tuple(sorted(best.items()))


TALK = "Easy pace: you can talk the whole way."


def _hard(week_m: float, number: int, w: Wishes, race_pace: bool) -> Run:
    """The hard run of a week. The kinds take turns. Its distance includes warming up and cooling down."""
    p = w.paces
    turn = number % (3 if p and p.race else 2)
    easy = p and p.easy

    def run(kind: str, metres: int, title: str, notes: str, *work: Step) -> Run:
        return Run(date.min, kind, metres, title, notes, [Step(1, "warmup", distance_m=1_500, pace=easy), *work, Step(3, "cooldown", distance_m=1_000, pace=easy)])
    if turn == 2 and race_pace:
        if w.goal in ("half", "marathon"):
            work = min(8_000, max(2_000, _down(week_m * 0.2)))
            return run("tempo", 2_500 + work, f"Race pace {work / 1000:g} km", "Hold the pace of your race. It should feel under control.",
                       Step(2, "work", distance_m=work, pace=p.race))
        part = 1_000 if w.goal == "5k" else 2_000
        times = min(5, max(2, round(week_m * 0.15 / part)))
        return run("intervals", 2_500 + times * (part + 400), f"Race pace {times} × {part // 1000} km", "The pace of your race, with 400 m easy in between.",
                   Step(2, "work", distance_m=part, repeats=times, pace=p.race), Step(2, "recovery", distance_m=400, repeats=times))
    if turn != 1:
        work = min(6_000, max(2_000, round(week_m * 0.15 / 500) * 500))
        return run("tempo", 2_500 + work, f"Tempo {work / 1000:g} km", "Comfortably hard: you can say a few words.",
                   Step(2, "work", distance_m=work, pace=p and p.tempo))
    times = min(8, max(4, round(week_m * 0.12 / 400)))
    return run("intervals", 2_500 + times * 600, f"{times} × 400 m", "Fast but even. Jog 200 m in between.",
               Step(2, "work", distance_m=400, repeats=times, pace=p and p.intervals), Step(2, "recovery", distance_m=200, repeats=times))


def _long(on: date, metres: int, finish: int, p: Paces | None) -> Run:
    title = f"Long run {metres / 1000:g} km"
    if not finish:
        return Run(on, "long", metres, title, TALK, pace=p and p.easy)
    return Run(on, "long", metres, f"{title}, last {finish / 1000:g} at race pace", "Easy until the last part. Then the pace of your race, if you feel good.",
               [Step(1, "work", distance_m=metres - finish, pace=p.easy), Step(2, "work", distance_m=finish, pace=p.race)])


def propose(w: Wishes, start: date) -> list[Run]:
    """The runs from `start` on: up to the race, or for four weeks. Whole weeks, Monday to Sunday; days before `start` are left out."""
    n = min(6, w.runs_per_week)
    if n < 1:
        return []
    monday = start - timedelta(days=start.weekday())
    race = w.goal_on if w.goal in RACE_M and w.goal_on and w.goal_on >= start else None
    weeks = WEEKS if race is None else (race - timedelta(days=race.weekday()) - monday).days // 7 + 1
    taper = 0 if race is None else 2 if w.goal in ("half", "marathon") else 1
    is_hard = n >= 3 and len(w.crossfit_days) <= 3

    # the biggest week and the longest run so far: everything grows from these, never from a wish
    biggest = max(500, w.weekly_run_m or START_WEEK_M)
    longest = max(500, w.longest_run_m or max(biggest * 55 // 100, min(biggest, 3_000)))
    least = min(MIN_RUN_M, longest, biggest)
    ceiling, out = LONGEST_M[w.goal], []
    most_week = max(WEEK_M[w.goal][n - 1], biggest)                         # what you run now is never cut
    for i in range(min(weeks, MAX_WEEKS)):
        left = weeks - 1 - i                                              # weeks after this one
        if race and left < taper:
            percent = 70 if left == 1 else 45                             # the race itself comes on top
        else:
            percent = 75 if i % 4 == 3 else 110 if i else 100
        long_percent = 107 if percent == 110 and longest >= 10_000 else percent
        total = max(least, min(biggest * percent // 100, most_week))
        for k in range(n, 0, -1):                                         # as many runs as the distance is enough for
            part = {1: 100, 2: 55, 3: 60}.get(k, 45)
            long_m = _down(min(max(least, longest * long_percent // 100), ceiling, total * part // 100, total - least * (k - 1)))
            if k == 1 or long_m >= least:
                break
        long_m = long_m or least
        finish = 0                                                        # how much of the long run is at race pace
        if percent >= 100 and (i - i // 4) % 2 == 1 and is_hard and w.goal in ("half", "marathon") and w.paces and w.paces.race and long_m >= 8_000:
            finish = min(8_000, max(2_000, _down(long_m * 0.2)))
        hard = _hard(total, i, w, not finish) if is_hard and k >= 3 and not (race and left == 0) else None
        if hard and (hard.distance_m > long_m or total - long_m - hard.distance_m < least * (k - 2)):
            hard = None
        count = k - 1 - (hard is not None)
        spare = total - long_m - (hard.distance_m if hard else 0)
        most = max(least, _down(long_m * 0.9))
        easy = []
        for j in range(count):                                            # what one run can't use goes to the next
            easy.append(min(most, max(least, _down(spare // (count - j)))))
            spare -= easy[-1]
        if i == 0:                                                        # from here on: what was planned, and what you said you ran
            biggest, longest = 0, w.longest_run_m or 0
        biggest = max(biggest, long_m + sum(easy) + (hard.distance_m if hard else 0))
        longest = max(longest, long_m)
        # the hard run keeps its day in a week without one
        where = days(w, ["long"] + ["hard"] * (is_hard and k >= 3) + ["easy"] * (k - 1 - (is_hard and k >= 3)))
        for day, kind in where.items():
            on = monday + timedelta(weeks=i, days=day - 1)
            m = 0 if kind == "long" or (kind == "hard" and hard) else easy.pop(0)
            if on < start or (race and on >= race - timedelta(days=1)):   # the day before a race is free
                continue
            soon = race is not None and (left == 0 or (race - on).days < 5)
            if kind == "long" and not soon:
                out.append(_long(on, long_m, finish, w.paces))
            elif kind == "hard" and hard and not soon:
                out.append(Run(on, hard.run_kind, hard.distance_m, hard.title, hard.notes, hard.steps))
            else:
                m = m or max(least, _down(long_m * 0.5))                  # a long or hard run too close to the race
                out.append(Run(on, "easy", m, f"Easy run {m / 1000:g} km", TALK, pace=w.paces and w.paces.easy))
        if race and left == 0:
            out.append(Run(race, "race", RACE_M[w.goal], {"5k": "5 km race", "10k": "10 km race", "half": "Half marathon", "marathon": "Marathon"}[w.goal],
                           pace=w.paces and w.paces.race))
    return out

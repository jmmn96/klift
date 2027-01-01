"""What race times the runs in the log point to, next to the goal (ADR 0074). The equations are in `pace.py`; this reads the log and saves nothing."""
from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy.orm import Session

from . import pace
from .models import TrainingProfile
from .run_kinds import WEEKS, runs_between
from .schemas import GoalRace, Predictions, RaceTime, WeekTime

TREND_WEEKS = 12
TREND_RACE = "10k"     # without a race as the goal


def _pace(time_s: float, race: str) -> int:
    return round(time_s / pace.RACE_M[race] * 1000)


def _goal(profile: TrainingProfile | None, today: date, fit: float | None) -> GoalRace | None:
    """A race that is over is no goal any more."""
    if profile is None or profile.goal not in pace.RACE_M or (profile.goal_on and profile.goal_on < today):
        return None
    chosen, verdict = profile.goal_time_s, None
    if chosen and fit:
        predicted = pace.estimate(fit, profile.goal)
        verdict = "too_fast" if pace.is_too_fast(chosen, predicted) else "close" if chosen < predicted else "ahead"
    return GoalRace(race=profile.goal, race_on=profile.goal_on, time_s=chosen, pace_s=_pace(chosen, profile.goal) if chosen else None, verdict=verdict)


def predict(db: Session, user_id: str, today: date) -> Predictions:
    """From the six weeks up to and with `today`, the same runs and rules as the paces of a plan (ADR 0035)."""
    until = today + timedelta(days=1)
    found = runs_between(db, user_id, until - WEEKS - timedelta(weeks=TREND_WEEKS - 1), until)

    def six_weeks(end: date) -> list[tuple]:
        return [r for r in found if end - WEEKS <= r[1] < end]

    now = six_weeks(until)
    done = [d for _, _, d in now]
    fit = pace.from_runs(done)
    race = max(((f, run_id) for run_id, _, d in now if (f := pace.of_race(d)) is not None), default=None)
    based_on = None if fit is None else "race" if race else "runs"
    times = []
    if fit is not None:
        for name in pace.RACE_M:
            time_s, spread = pace.estimate(fit, name), pace.SPREAD[based_on]
            times.append(RaceTime(race=name, time_s=time_s, pace_s=_pace(time_s, name), fast_s=round(time_s * (1 - spread)), slow_s=round(time_s * (1 + spread))))
    goal = _goal(db.get(TrainingProfile, user_id), today, fit)
    shown = goal.race if goal else TREND_RACE
    trend = []
    for back in range(TREND_WEEKS - 1, -1, -1):
        end = until - timedelta(weeks=back)
        then = pace.from_runs([d for _, _, d in six_weeks(end)])
        trend.append(WeekTime(until=end - timedelta(days=1), time_s=pace.estimate(then, shown) if then is not None else None))
    return Predictions(based_on=based_on, race_id=race[1] if race else None, runs=len(pace.easy_runs(done)) if based_on == "runs" else 0,
                       races=times, goal=goal, trend_race=shown, trend=trend)

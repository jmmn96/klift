"""What kind of run it was, from its distance and pace (ADR 0055). The rule is in `pace.kind_of`; this reads what it needs from the log."""
from __future__ import annotations

import uuid
from datetime import date, timedelta

from sqlalchemy import Connection, select, update
from sqlalchemy.orm import Session

from . import pace
from .models import Run, TrainingProfile

WEEKS = timedelta(weeks=6)


def runs_between(db: Session | Connection, user_id: str, start: date, until: date) -> list[tuple[uuid.UUID, date, pace.Done]]:
    """From `start` up to, but not on, `until`."""
    return [(run_id, day, pace.Done(metres, seconds, kind, float(rpe) if rpe is not None else None, feel)) for run_id, day, metres, seconds, kind, rpe, feel in db.execute(
        select(Run.id, Run.performed_on, Run.distance_m, Run.duration_s, Run.kind, Run.rpe, Run.feel).where(
            Run.user_id == user_id, Run.performed_on >= start, Run.performed_on < until))]


def fitness_and_paces(db: Session | Connection, user_id: str, until: date, goal: str = "none", goal_time_s: int | None = None) -> tuple[float | None, pace.Paces | None]:
    """What the runs of the six weeks before `until` say, and the paces to train at: from the goal time if there is one, else from those runs (ADR 0035)."""
    done = [d for _, _, d in runs_between(db, user_id, until - WEEKS, until)]
    fit, goal_time = pace.from_runs(done), goal_time_s if goal in pace.RACE_M else None
    use = pace.fitness(pace.RACE_M[goal], goal_time) if goal_time else fit
    return fit, pace.paces(use, goal, goal_time) if use else None


def judge(db: Session | Connection, user_id: str, day: date, distance_m: int, duration_s: int) -> str:
    """The kind of a run of that day, next to the runs of the six weeks before. A race is no measure for a long run: after a marathon there would be none."""
    said = db.execute(select(TrainingProfile.goal, TrainingProfile.goal_time_s, TrainingProfile.longest_run_m).where(TrainingProfile.user_id == user_id)).first()
    goal, goal_time, longest_said = said or ("none", None, None)
    longest = max(db.execute(select(Run.distance_m).where(Run.user_id == user_id, Run.kind != "race", Run.performed_on >= day - WEEKS,
                                                          Run.performed_on < day)).scalars(), default=longest_said)
    return pace.kind_of(distance_m, duration_s, fitness_and_paces(db, user_id, day, goal, goal_time)[1], longest)


def judge_unchecked(db: Connection) -> int:
    """Runs from a watch that nobody looked at: the ones from before this rule, and any the previous version wrote during a deploy. Oldest first, because
    the kind of one run counts for the paces of the next. Says how many got another kind."""
    changed = 0
    waiting = db.execute(select(Run.id, Run.user_id, Run.performed_on, Run.distance_m, Run.duration_s).where(
        Run.source != "manual", Run.kind == "easy", ~Run.kind_checked).order_by(Run.user_id, Run.performed_on, Run.created_at)).all()
    for run_id, user_id, day, distance_m, duration_s in waiting:
        kind = judge(db, user_id, day, distance_m, duration_s)
        db.execute(update(Run).where(Run.id == run_id).values(kind=kind, kind_checked=True))
        changed += kind != "easy"
    return changed

"""How much one account can store (ADR 0040). Far above years of real training: the ceiling is there so that one
account can't fill the database for everyone."""
from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import Activity, Bodyweight, Exercise, LiftEntry, PlannedWorkout, Routine, Run, StretchCheck, TrainingSession, Wod, WodResult

# model: (its user column, the most rows, what the user calls it)
CEILING = {
    Exercise: ("owner_id", 1_000, "custom exercises"),
    Wod: ("owner_id", 1_000, "WODs of your own"),
    Routine: ("user_id", 500, "routines"),
    TrainingSession: ("user_id", 20_000, "sessions"),      # two a day for 27 years
    LiftEntry: ("user_id", 60_000, "lifts"),               # eight a day for 20 years
    WodResult: ("user_id", 20_000, "WOD results"),
    Run: ("user_id", 20_000, "runs"),
    Activity: ("user_id", 20_000, "activities"),
    PlannedWorkout: ("user_id", 10_000, "planned workouts"),
    Bodyweight: ("user_id", 20_000, "weigh-ins"),
    StretchCheck: ("user_id", 20_000, "measurements"),
}


def full(db: Session, user_id: str, model, more: int = 1) -> str | None:
    """Why `more` rows don't fit any more, or None when they do."""
    column, most, name = CEILING[model]
    have = db.scalar(select(func.count()).select_from(model).where(getattr(model, column) == user_id))
    if have + more <= most:
        return None
    return f"Your log holds {have:,} {name}, and the most is {most:,}"


def make_room(db: Session, user_id: str, model, more: int = 1) -> None:
    if why := full(db, user_id, model, more):
        raise HTTPException(status.HTTP_409_CONFLICT, why)

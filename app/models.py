"""ORM mapping of migrations/*.sql. The SQL files are the source of truth for the schema."""
from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import ARRAY, Boolean, Date, DateTime, ForeignKey, Identity, Integer, Numeric, SmallInteger, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, column_property, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Exercise(Base):
    __tablename__ = "exercises"
    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    slug: Mapped[str] = mapped_column(Text)
    name: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(Text)
    equipment: Mapped[str] = mapped_column(Text)
    unilateral: Mapped[bool] = mapped_column(Boolean, default=False)
    timed: Mapped[bool] = mapped_column(Boolean, default=False)  # counted in seconds: they are in `reps` of its sets (ADR 0052)
    aliases: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list)
    primary_muscles: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list)
    secondary_muscles: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list)
    owner_id: Mapped[str | None] = mapped_column(Text)
    import_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))  # created by a CSV import (ADR 0015)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TrainingSession(Base):
    """A training session (ADR 0016). Named so it can't be confused with the SQLAlchemy Session."""
    __tablename__ = "sessions"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[str] = mapped_column(Text)
    performed_on: Mapped[date] = mapped_column(Date)
    title: Mapped[str] = mapped_column(Text, default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    import_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LiftEntry(Base):
    __tablename__ = "lift_entries"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[str] = mapped_column(Text)
    session_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("sessions.id", ondelete="CASCADE"))
    performed_on: Mapped[date] = mapped_column(Date)
    exercise_id: Mapped[int] = mapped_column(ForeignKey("exercises.id"))
    notes: Mapped[str] = mapped_column(Text, default="")
    import_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))  # set by a CSV import (ADR 0015)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    exercise: Mapped[Exercise] = relationship(lazy="joined")
    sets: Mapped[list[LiftSet]] = relationship(
        order_by="LiftSet.position", cascade="all, delete-orphan", lazy="selectin")


class LiftSet(Base):
    __tablename__ = "lift_sets"
    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    entry_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("lift_entries.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(SmallInteger)
    weight_kg: Mapped[Decimal] = mapped_column(Numeric(6, 2), default=0)
    reps: Mapped[int] = mapped_column(SmallInteger)
    rpe: Mapped[Decimal | None] = mapped_column(Numeric(3, 1))
    side: Mapped[str | None] = mapped_column(String(1))
    is_warmup: Mapped[bool] = mapped_column(Boolean, default=False)


class Wod(Base):
    __tablename__ = "wods"
    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    slug: Mapped[str] = mapped_column(Text)
    name: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(Text, default="custom")
    score_type: Mapped[str] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text)
    time_cap_s: Mapped[int | None] = mapped_column(Integer)
    primary_muscles: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list)
    secondary_muscles: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list)
    owner_id: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class WodResult(Base):
    __tablename__ = "wod_results"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[str] = mapped_column(Text)
    session_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("sessions.id", ondelete="CASCADE"))
    performed_on: Mapped[date] = mapped_column(Date)
    wod_id: Mapped[int | None] = mapped_column(ForeignKey("wods.id"))
    title: Mapped[str] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text, default="")
    score_type: Mapped[str] = mapped_column(Text)
    time_s: Mapped[int | None] = mapped_column(Integer)
    rounds: Mapped[int | None] = mapped_column(Integer)
    reps: Mapped[int | None] = mapped_column(Integer)
    load_kg: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    amount: Mapped[Decimal | None] = mapped_column(Numeric(8, 1))
    capped: Mapped[bool] = mapped_column(Boolean, default=False)
    scale: Mapped[str] = mapped_column(Text, default="rx")
    rpe: Mapped[Decimal | None] = mapped_column(Numeric(3, 1))
    notes: Mapped[str] = mapped_column(Text, default="")
    # of a class WOD, typed in; a named one has its own
    primary_muscles: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list)
    secondary_muscles: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Bodyweight(Base):
    __tablename__ = "bodyweight"
    user_id: Mapped[str] = mapped_column(Text, primary_key=True)
    measured_on: Mapped[date] = mapped_column(Date, primary_key=True)
    weight_kg: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Consent(Base):
    """Agreed to a version of the privacy notice (ADR 0043). Version 0: used Klift before there was one."""
    __tablename__ = "consents"
    user_id: Mapped[str] = mapped_column(Text, primary_key=True)
    version: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    agreed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class DeletedAccount(Base):
    """Refuses sign-ins from before the account was deleted (ADR 0062). For a day; only the id."""
    __tablename__ = "deleted_accounts"
    sub: Mapped[str] = mapped_column(Text, primary_key=True)
    deleted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class UserSettings(Base):
    __tablename__ = "user_settings"
    user_id: Mapped[str] = mapped_column(Text, primary_key=True)
    body_type: Mapped[str | None] = mapped_column(Text)
    rest_s: Mapped[int] = mapped_column(SmallInteger, default=120)  # rest after a working set (ADR 0019)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ExerciseRest(Base):
    """A user's own rest time for one exercise (ADR 0019). 0 = no automatic timer."""
    __tablename__ = "exercise_rest"
    user_id: Mapped[str] = mapped_column(Text, primary_key=True)
    exercise_id: Mapped[int] = mapped_column(ForeignKey("exercises.id", ondelete="CASCADE"), primary_key=True)
    rest_s: Mapped[int] = mapped_column(SmallInteger)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Routine(Base):
    """A session planned beforehand (ADR 0024). Sessions never point to it."""
    __tablename__ = "routines"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[str] = mapped_column(Text)
    name: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    items: Mapped[list[RoutineItem]] = relationship(
        order_by="RoutineItem.position", cascade="all, delete-orphan", lazy="selectin")


class RoutineItem(Base):
    """One lift or one named WOD of a routine: exactly one of the two ids is set."""
    __tablename__ = "routine_items"
    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    routine_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("routines.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(SmallInteger)
    exercise_id: Mapped[int | None] = mapped_column(ForeignKey("exercises.id"))
    wod_id: Mapped[int | None] = mapped_column(ForeignKey("wods.id"))

    sets: Mapped[list[RoutineSet]] = relationship(
        order_by="RoutineSet.position", cascade="all, delete-orphan", lazy="selectin")


class RoutineSet(Base):
    """`sets` sets of `reps` reps. No weight means the weight from last time."""
    __tablename__ = "routine_sets"
    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("routine_items.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(SmallInteger)
    sets: Mapped[int] = mapped_column(SmallInteger)
    reps: Mapped[int] = mapped_column(SmallInteger)
    weight_kg: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    is_warmup: Mapped[bool] = mapped_column(Boolean, default=False)


# --- hybrid training (ADR 0033) ---------------------------------------------------------
class Run(Base):
    """A run. It stands on its own, not in a session."""
    __tablename__ = "runs"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[str] = mapped_column(Text)
    performed_on: Mapped[date] = mapped_column(Date)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    distance_m: Mapped[int] = mapped_column(Integer)
    duration_s: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(Text, default="easy")
    ascent_m: Mapped[int | None] = mapped_column(Integer)
    avg_hr: Mapped[int | None] = mapped_column(SmallInteger)
    rpe: Mapped[Decimal | None] = mapped_column(Numeric(3, 1))
    feel: Mapped[int | None] = mapped_column(SmallInteger)   # 1 very weak to 5 very strong (ADR 0074)
    title: Mapped[str] = mapped_column(Text, default="")   # the race it was (ADR 0053)
    race_key: Mapped[str] = mapped_column(Text, default="")   # which race of the race lists (ADR 0057)
    kind_checked: Mapped[bool] = mapped_column(default=False)   # Klift or the user looked at its kind (ADR 0055)
    notes: Mapped[str] = mapped_column(Text, default="")
    source: Mapped[str] = mapped_column(Text, default="manual")
    external_id: Mapped[str | None] = mapped_column(Text)
    route: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True), deferred=True)   # schemas.RouteOut (ADR 0078). Read only when asked for
    has_route: Mapped[bool] = column_property(route.is_not(None))   # so that a list never reads the points
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Activity(Base):
    """Training that is not lifting, a WOD or a run, such as Pilates (ADR 0046). It makes a trained day, and counts for nothing else."""
    __tablename__ = "activities"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)   # made by the app
    user_id: Mapped[str] = mapped_column(Text)
    performed_on: Mapped[date] = mapped_column(Date)
    kind: Mapped[str] = mapped_column(Text)
    title: Mapped[str] = mapped_column(Text, default="")
    duration_s: Mapped[int | None] = mapped_column(Integer)
    rpe: Mapped[Decimal | None] = mapped_column(Numeric(3, 1))
    notes: Mapped[str] = mapped_column(Text, default="")
    stretch: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))   # schemas.StretchDone, only for stretching (ADR 0068)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class StretchPlan(Base):
    """The stretching goal and its weekdays (ADR 0068). One per account."""
    __tablename__ = "stretch_plans"
    user_id: Mapped[str] = mapped_column(Text, primary_key=True)
    goal: Mapped[str] = mapped_column(Text)
    days: Mapped[list[int]] = mapped_column(ARRAY(SmallInteger))   # 1 = Monday
    started_on: Mapped[date] = mapped_column(Date)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class StretchCheck(Base):
    """How many cm there were still to go on a day (ADR 0068). It stays when the plan is deleted."""
    __tablename__ = "stretch_checks"
    user_id: Mapped[str] = mapped_column(Text, primary_key=True)
    goal: Mapped[str] = mapped_column(Text, primary_key=True)
    measured_on: Mapped[date] = mapped_column(Date, primary_key=True)
    cm: Mapped[Decimal | None] = mapped_column(Numeric(4, 1))
    left_cm: Mapped[Decimal | None] = mapped_column(Numeric(4, 1))     # the front split has a side each
    right_cm: Mapped[Decimal | None] = mapped_column(Numeric(4, 1))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PlannedWorkout(Base):
    """Something on the schedule. Never training: nothing here counts in the log."""
    __tablename__ = "planned_workouts"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[str] = mapped_column(Text)
    planned_on: Mapped[date] = mapped_column(Date)
    kind: Mapped[str] = mapped_column(Text)
    title: Mapped[str] = mapped_column(Text, default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    routine_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("routines.id", ondelete="SET NULL"))
    run_kind: Mapped[str | None] = mapped_column(Text)
    distance_m: Mapped[int | None] = mapped_column(Integer)
    duration_s: Mapped[int | None] = mapped_column(Integer)
    pace_fast_s: Mapped[int | None] = mapped_column(SmallInteger)   # seconds per km
    pace_slow_s: Mapped[int | None] = mapped_column(SmallInteger)
    source: Mapped[str] = mapped_column(Text, default="self")
    status: Mapped[str] = mapped_column(Text, default="planned")
    weekly_on: Mapped[date | None] = mapped_column(Date)   # the day of the weekly plan it takes the place of (ADR 0056)
    route: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True), deferred=True)   # only for a run, as on Run (ADR 0078)
    has_route: Mapped[bool] = column_property(route.is_not(None))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    steps: Mapped[list[PlannedRunStep]] = relationship(
        order_by="PlannedRunStep.position", cascade="all, delete-orphan", lazy="selectin")


class PlannedRunStep(Base):
    """A step of a planned run. Steps with the same block are repeated together."""
    __tablename__ = "planned_run_steps"
    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    workout_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("planned_workouts.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(SmallInteger)
    block: Mapped[int] = mapped_column(SmallInteger)
    repeats: Mapped[int] = mapped_column(SmallInteger, default=1)
    kind: Mapped[str] = mapped_column(Text)
    distance_m: Mapped[int | None] = mapped_column(Integer)
    duration_s: Mapped[int | None] = mapped_column(Integer)
    pace_fast_s: Mapped[int | None] = mapped_column(SmallInteger)   # seconds per km
    pace_slow_s: Mapped[int | None] = mapped_column(SmallInteger)


class GymDay(Base):
    """What is done on a gym day, every week (ADR 0056). Which days are gym days is in TrainingProfile.gym_days."""
    __tablename__ = "gym_days"
    user_id: Mapped[str] = mapped_column(Text, primary_key=True)
    weekday: Mapped[int] = mapped_column(SmallInteger, primary_key=True)   # 1 = Monday
    routine_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("routines.id", ondelete="SET NULL"))
    source: Mapped[str] = mapped_column(Text, default="self")
    starts_on: Mapped[date] = mapped_column(Date)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TrainingProfile(Base):
    """What the app asked: how much help, and what to plan around. No row = not asked yet."""
    __tablename__ = "training_profiles"
    user_id: Mapped[str] = mapped_column(Text, primary_key=True)
    level: Mapped[str] = mapped_column(Text)
    gym_days: Mapped[list[int]] = mapped_column(ARRAY(SmallInteger), default=list)
    crossfit_days: Mapped[list[int]] = mapped_column(ARRAY(SmallInteger), default=list)
    other_days: Mapped[list[dict]] = mapped_column(JSONB, default=list)   # schemas.OtherDay (ADR 0046)
    runs_per_week: Mapped[int] = mapped_column(SmallInteger, default=0)
    weekly_run_m: Mapped[int | None] = mapped_column(Integer)
    longest_run_m: Mapped[int | None] = mapped_column(Integer)
    goal: Mapped[str] = mapped_column(Text, default="none")
    goal_on: Mapped[date | None] = mapped_column(Date)
    goal_time_s: Mapped[int | None] = mapped_column(Integer)
    watch: Mapped[str] = mapped_column(Text, default="none")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

from __future__ import annotations

import math
import uuid
from datetime import date, datetime, time
from typing import Annotated, Literal

from pydantic import AfterValidator, AwareDatetime, BeforeValidator, BaseModel, ConfigDict, Field, field_validator, model_validator

from . import race_lists
from .catalogue import slugify
from .muscles import MUSCLE_KEYS

ScoreType = Literal["time", "rounds_reps", "reps", "load", "calories", "distance"]
Muscle = Literal[MUSCLE_KEYS]  # type: ignore[valid-type]  # the 18 keys in app/muscles.py
BodyType = Literal["male", "female"]
Equipment = Literal["barbell", "dumbbell", "kettlebell", "bodyweight", "machine", "cable", "medicine_ball", "other"]


class _Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


def _name(v: str) -> str:
    """The name of an exercise or a WOD: tidy spaces, and something in it to find it by."""
    v = " ".join(v.split())
    if not slugify(v):
        raise ValueError("the name needs letters or digits")
    return v


Name = Annotated[str, Field(min_length=1, max_length=120), AfterValidator(_name)]


# --- Exercises ---------------------------------------------------------------
class MusclesIn(BaseModel):
    primary_muscles: list[Muscle] = Field(default_factory=list, max_length=6)
    secondary_muscles: list[Muscle] = Field(default_factory=list, max_length=6)

    @model_validator(mode="after")
    def _distinct(self):
        p, s = self.primary_muscles or [], self.secondary_muscles or []
        if len(set(p)) != len(p) or len(set(s)) != len(s):
            raise ValueError("a muscle is listed twice")
        if set(p) & set(s):
            raise ValueError("a muscle can't be both primary and secondary")
        return self


class ExerciseIn(MusclesIn):
    name: Name
    category: str = Field("Custom", min_length=1, max_length=40)
    equipment: Equipment = "barbell"
    unilateral: bool = False
    timed: bool = False      # counted in seconds, not reps (ADR 0052). It can't change later: the sets in the log would mean something else

    @field_validator("category")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("must not be blank")
        return v


class ExerciseOut(_Out):
    id: int
    name: str
    category: str
    equipment: str
    unilateral: bool
    timed: bool = False
    aliases: list[str]
    primary_muscles: list[str]
    secondary_muscles: list[str]
    custom: bool = False


# --- Lifts ---------------------------------------------------------------------
class SetIn(BaseModel):
    weight_kg: float = Field(0, ge=0, le=1000)
    reps: int = Field(ge=1, le=1000)     # seconds, for an exercise that is counted in seconds (ADR 0052)
    rpe: float | None = Field(None, ge=1, le=10)
    side: Literal["L", "R"] | None = None
    is_warmup: bool = False


class SetOut(_Out, SetIn):
    position: int


class _InSession(BaseModel):
    """A lift or WOD result goes into session_id, or into that day's latest session (ADR 0016)."""
    session_id: uuid.UUID | None = None
    performed_on: date | None = None     # ignored when session_id is given

    @model_validator(mode="after")
    def _where(self):
        if self.session_id is None and self.performed_on is None:
            raise ValueError("give a session_id or a performed_on date")
        return self


class EntryIn(_InSession):
    exercise_id: int
    notes: str = Field("", max_length=2000)
    sets: list[SetIn] = Field(min_length=1, max_length=60)


class EntryOut(_Out):
    id: uuid.UUID
    session_id: uuid.UUID | None
    performed_on: date
    exercise: ExerciseOut
    notes: str
    sets: list[SetOut]
    created_at: datetime
    updated_at: datetime


class RepMax(BaseModel):
    reps: int
    weight_kg: float
    performed_on: date
    rpe: float | None


class SessionTop(BaseModel):
    performed_on: date
    top_weight_kg: float
    work_sets: int
    total_reps: int
    volume_kg: float


class Bests(BaseModel):
    rep_maxes: list[RepMax]          # actual heaviest set per rep count, warm-ups excluded
    best_reps_bodyweight: int | None  # for unweighted work


class Records(Bests):
    exercise: ExerciseOut
    sessions: list[SessionTop]       # oldest first


# --- Sessions (ADR 0016) -------------------------------------------------------------
class SessionIn(BaseModel):
    performed_on: date
    title: str = Field("", max_length=120)
    notes: str = Field("", max_length=2000)
    started_at: AwareDatetime | None = None
    ended_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def _order(self):
        if self.started_at and self.ended_at and self.ended_at < self.started_at:
            raise ValueError("the session can't end before it starts")
        return self


class SessionCreate(SessionIn):
    start: bool = False             # true: started_at = now, unless started_at is given


class SessionOut(_Out):
    id: uuid.UUID
    performed_on: date
    title: str
    notes: str
    started_at: datetime | None
    ended_at: datetime | None
    created_at: datetime
    updated_at: datetime


class SessionDetail(SessionOut):
    entries: list[EntryOut]
    results: list[WodResultOut]


# --- CSV import (ADR 0015) -------------------------------------------------------
class ImportIssue(BaseModel):
    row: int                        # line in the file; the header is row 1
    column: str | None
    message: str


class ImportReport(BaseModel):
    dry_run: bool
    import_id: uuid.UUID | None     # pass to DELETE /imports/{id} to undo; None for a preview
    entries: int                    # lifts added (or that would be added)
    sets: int
    duplicates: int                 # lifts skipped because the log already has them
    first_date: date | None
    last_date: date | None
    exercises: int                  # distinct exercises among the lifts added
    sessions: int                   # sessions added (ADR 0016)
    missing_exercises: list[str]    # names Klift doesn't know
    created_exercises: list[str]    # custom exercises made for them (create_missing=true)
    errors: list[ImportIssue]       # the first 50
    more_errors: int                # errors beyond those


# --- WODs ----------------------------------------------------------------------
class WodIn(MusclesIn):
    name: Name
    score_type: ScoreType
    description: str = Field("", max_length=4000)
    time_cap_s: int | None = Field(None, gt=0, le=6 * 3600)


class WodOut(_Out):
    id: int
    name: str
    category: str
    score_type: str
    description: str
    time_cap_s: int | None
    primary_muscles: list[str]
    secondary_muscles: list[str]
    custom: bool = False


class WodResultIn(_InSession, MusclesIn):
    # Of a class WOD; a named WOD has its own. Nothing sent = an app that doesn't know them: they stay as they are.
    primary_muscles: list[Muscle] | None = Field(None, max_length=6)
    secondary_muscles: list[Muscle] | None = Field(None, max_length=6)
    wod_id: int | None = None
    title: str | None = Field(None, max_length=120)      # required when wod_id is empty
    description: str = Field("", max_length=4000)
    score_type: ScoreType | None = None                   # taken from the WOD when wod_id is set
    time_s: int | None = Field(None, gt=0, le=24 * 3600)
    rounds: int | None = Field(None, ge=0, le=10_000)
    reps: int | None = Field(None, ge=0, le=100_000)
    load_kg: float | None = Field(None, ge=0, le=1000)
    amount: float | None = Field(None, ge=0, le=1_000_000)
    capped: bool = False
    scale: Literal["rx", "scaled", "rx_plus"] = "rx"
    rpe: float | None = Field(None, ge=1, le=10)
    notes: str = Field("", max_length=2000)


class WodResultOut(_Out):
    id: uuid.UUID
    session_id: uuid.UUID | None
    performed_on: date
    wod_id: int | None
    title: str
    description: str
    score_type: str
    time_s: int | None
    rounds: int | None
    reps: int | None
    load_kg: float | None
    amount: float | None
    capped: bool
    scale: str
    rpe: float | None
    notes: str
    primary_muscles: list[str]
    secondary_muscles: list[str]
    score: str = ""                 # display string, e.g. "4:32", "12 + 7"
    created_at: datetime
    updated_at: datetime


class WodBest(BaseModel):
    wod: WodOut
    best: dict[str, WodResultOut]   # keyed by scale: rx_plus / rx / scaled
    results: int


# --- Bodyweight ---------------------------------------------------------------
class BodyweightIn(BaseModel):
    weight_kg: float = Field(ge=20, le=400)


class BodyweightOut(_Out):
    measured_on: date
    weight_kg: float


class Me(BaseModel):
    id: str
    email: str | None
    auth_mode: str


class ConsentIn(BaseModel):
    """All three have to be true: there is no way to agree by leaving something out."""
    version: int                          # the notice the user read
    old_enough: Literal[True]             # 16 or older
    in_offered_country: Literal[True]     # the United Kingdom or Spain
    health_data: Literal[True]            # may store training, bodyweight and heart rate


class ConsentOut(BaseModel):
    version: int                          # the notice as it is now
    agreed: int | None                    # the newest version agreed to; 0 = an account from before the notice, null = a new account
    needed: bool                          # true: ask before opening the log


class SettingsIn(BaseModel):
    """PUT /settings changes only the fields it is sent."""
    body_type: BodyType | None = None
    rest_s: int = Field(default=120, ge=0, le=900)   # 0 = no automatic rest timer (ADR 0019)


# --- Routines (ADR 0024) ---------------------------------------------------------------
class RoutineSetIn(BaseModel):
    sets: int = Field(1, ge=1, le=20)
    reps: int = Field(ge=1, le=1000)
    weight_kg: float | None = Field(None, ge=0.01, le=1000)  # null: the weight from last time
    is_warmup: bool = False


class RoutineSetOut(_Out, RoutineSetIn):
    pass


class RoutineItemIn(BaseModel):
    exercise_id: int | None = None
    wod_id: int | None = None
    sets: list[RoutineSetIn] = Field(default_factory=list, max_length=20)  # empty: the sets from last time

    @model_validator(mode="after")
    def _one_of(self):
        if (self.exercise_id is None) == (self.wod_id is None):
            raise ValueError("give an exercise_id or a wod_id, not both")
        if self.wod_id is not None and self.sets:
            raise ValueError("a WOD has no sets")
        return self


class RoutineItemOut(_Out):
    exercise_id: int | None
    wod_id: int | None
    sets: list[RoutineSetOut]


class RoutineIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    items: list[RoutineItemIn] = Field(min_length=1, max_length=40)

    @field_validator("name")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("must not be blank")
        return v


class RoutineOut(_Out):
    id: uuid.UUID
    name: str
    items: list[RoutineItemOut]
    created_at: datetime
    updated_at: datetime


class SettingsOut(BaseModel):
    body_type: BodyType | None = None
    rest_s: int = 120                                   # default rest after a working set
    exercise_rest: dict[int, int] = Field(default_factory=dict)   # exercise id -> your rest for it


class RestIn(BaseModel):
    rest_s: int | None = Field(default=None, ge=0, le=900)   # null = use the default rest again


class RestOut(BaseModel):
    exercise_id: int
    rest_s: int | None


# --- Hybrid training (ADR 0033) ----------------------------------------------------------
RunKind = Literal["easy", "long", "tempo", "intervals", "race", "other"]
Weekday = Annotated[int, Field(ge=1, le=7)]                  # 1 = Monday


# --- Routes (ADR 0078) -----------------------------------------------------------------
def _five(v: float) -> float:
    return round(v, 5)          # about a metre


def _finite(v):
    """NaN and infinity become null before they are refused: the 422 answer repeats what was sent, and JSON can't hold them."""
    return None if isinstance(v, float) and not math.isfinite(v) else v


Latitude = Annotated[float, Field(ge=-90, le=90, allow_inf_nan=False), BeforeValidator(_finite), AfterValidator(_five)]
Longitude = Annotated[float, Field(ge=-180, le=180, allow_inf_nan=False), BeforeValidator(_finite), AfterValidator(_five)]
ROUTE_PAIRS = {("corners", "klift"), ("corners", "drawn"), ("line", "gpx"), ("line", "health")}   # (by, source)


class RouteIn(BaseModel):
    """`corners`: the points Apple Maps is asked to walk between, because its line may not be kept. `line`: the user's own line.
    No points = take the route off, and then `by` and `source` say nothing."""
    by: str = Field(max_length=20)
    source: str = Field(max_length=20)
    points: list[tuple[Latitude, Longitude]] = Field(max_length=500)

    @model_validator(mode="after")
    def _a_route(self):
        if not self.points:
            return self
        if (self.by, self.source) not in ROUTE_PAIRS:
            raise ValueError("Klift keeps corners it worked out or you tapped, and lines from a file or Apple Health")
        if len(self.points) < 2:
            raise ValueError("a route needs at least 2 points")
        if self.by == "corners" and len(self.points) > 50:
            raise ValueError("at most 50 corners")
        return self


class RouteOut(BaseModel):
    by: Literal["corners", "line"]
    source: Literal["klift", "drawn", "gpx", "health"]
    points: list[tuple[float, float]]               # [latitude, longitude]


class RunIn(BaseModel):
    performed_on: date
    started_at: AwareDatetime | None = None
    distance_m: int = Field(ge=1, le=500_000)
    duration_s: int = Field(ge=1, le=259_200)
    kind: RunKind = "easy"
    ascent_m: int | None = Field(None, ge=0, le=20_000)
    avg_hr: int | None = Field(None, ge=30, le=250)
    rpe: float | None = Field(None, ge=1, le=10)
    feel: int | None = Field(None, ge=0, le=5)        # 1 very weak to 5 very strong. 0 = not said, null = it stays (ADR 0074)
    title: str | None = Field(None, max_length=120)   # the race it was. null, as from an older app: it stays as it is (ADR 0053)
    race_key: str | None = Field(None, max_length=60) # which one of the race lists. "" = none, null = it stays (ADR 0057)
    notes: str = Field("", max_length=2000)
    route: RouteIn | None = None                      # null, as from an older app: it stays. No points: taken off (ADR 0078)

    @field_validator("title")
    @classmethod
    def _one_line(cls, v: str | None) -> str | None:
        return None if v is None else " ".join(v.split())

    @field_validator("race_key")
    @classmethod
    def _a_race_of_the_lists(cls, v: str | None) -> str | None:
        if v and v not in race_lists.EVENTS:
            raise ValueError("Klift doesn't know this race")
        return v

    @model_validator(mode="after")
    def _only_a_race_has_one(self):
        if self.race_key and self.kind != "race":
            raise ValueError("only a race can be in a race list")
        return self


class RunCreate(RunIn):
    source: Literal["manual", "health", "garmin"] = "manual"
    external_id: str | None = Field(None, min_length=1, max_length=200)   # the watch's id: the same run is stored once

    @model_validator(mode="after")
    def _from_a_watch(self):
        if (self.source == "manual") != (self.external_id is None):
            raise ValueError("a run from a watch needs its external_id, and a manual one has none")
        return self


class RunOut(_Out):
    id: uuid.UUID
    performed_on: date
    started_at: datetime | None
    distance_m: int
    duration_s: int
    kind: str
    ascent_m: int | None
    avg_hr: int | None
    rpe: float | None
    feel: int | None                # 1 very weak to 5 very strong. null: not said (ADR 0074)
    title: str
    race_key: str                   # which race of the lists it was. Empty: none (ADR 0057)
    notes: str
    source: str
    external_id: str | None
    has_route: bool                 # the points are at /runs/{id}/route
    created_at: datetime
    updated_at: datetime


class RaceCity(_Out):
    id: str
    name: str
    country: str


class RaceOut(_Out):
    """A race someone can enter, from the list Klift keeps (ADR 0053)."""
    id: str
    city: str                       # RaceCity.id
    held_on: date
    starts_at: time | None          # there, not here
    name: str
    place: str
    distances_m: list[int]
    url: str                        # the organiser's
    closes_on: date | None          # the last day to enter. null: the organiser doesn't say it (ADR 0054)
    closes_usually: bool            # their usual rule, not a day they gave for this race
    entries: Literal["open", "full", "later"] | None   # when the list was checked. null: not clear


class SeriesRace(_Out):
    key: str                        # what RunIn.race_key takes
    name: str
    city: str
    country: str                    # ISO 3166
    distance_m: int
    url: str                        # the organiser's
    held_on: date | None            # the next one. null: Klift hasn't read a day on the organiser's site
    last_day: date | None           # when it is on more days than one
    entries: Literal["open", "full", "later"] | None
    counts_from: date | None        # a run before this day doesn't count here


class RaceSeries(BaseModel):
    """Races to complete, such as the SuperHalfs (ADR 0057)."""
    id: str
    name: str
    organiser: str                  # empty: Klift chose the races
    needed: int
    url: str | None
    note: str
    races: list[SeriesRace]


class RaceList(BaseModel):
    checked_on: date                # when Klift last looked at every organiser's site
    cities: list[RaceCity]
    races: list[RaceOut]
    series: list[RaceSeries]


# "hyrox" and "crossfit" are stored values that installed apps use. People see "Functional fitness" and "WOD" (ADR 0073, 0075)
ActivityKind = Literal["hyrox", "pilates", "yoga", "cycling", "swimming", "other", "stretching"]
# for a day of the week in the profile: the planner doesn't look at stretching, so it isn't one of them
OtherDayKind = Literal["hyrox", "pilates", "yoga", "cycling", "swimming", "other"]


# --- Stretching (ADR 0068) --------------------------------------------------------------
StretchGoal = Literal["toe_touch", "front_split", "middle_split"]
Cm = Annotated[float, Field(ge=0, le=150), AfterValidator(lambda v: round(v, 1))]


class StretchDone(BaseModel):
    """What was done in a stretching session."""
    goal: StretchGoal | None = None                      # null: a session without a goal
    stage: int | None = Field(None, ge=1, le=3)
    hold_s: int = Field(ge=10, le=120)
    feel: Literal["easy", "good", "too_much"] | None = None   # null: stopped early, or not said


class StretchPlanIn(BaseModel):
    goal: StretchGoal
    days: list[Weekday] = Field(min_length=1, max_length=7)
    started_on: date

    @field_validator("days")
    @classmethod
    def _once_each(cls, v: list[int]) -> list[int]:
        return sorted(set(v))


class StretchPlanOut(_Out):
    goal: str
    days: list[int]
    started_on: date


class StretchCheckIn(BaseModel):
    cm: Cm | None = None
    left_cm: Cm | None = None
    right_cm: Cm | None = None


class StretchCheckOut(_Out):
    goal: str
    measured_on: date
    cm: float | None
    left_cm: float | None
    right_cm: float | None


class StretchingOut(BaseModel):
    plan: StretchPlanOut | None
    checks: list[StretchCheckOut]        # oldest first


class ActivityIn(BaseModel):
    """Training that is not lifting, a WOD or a run (ADR 0046)."""
    performed_on: date
    kind: ActivityKind
    title: str = Field("", max_length=120)
    duration_s: int | None = Field(None, ge=1, le=259_200)
    rpe: float | None = Field(None, ge=1, le=10)
    notes: str = Field("", max_length=2000)
    stretch: StretchDone | None = None   # null in a PUT: it stays while the kind is stretching, as from an older app (ADR 0068)

    @model_validator(mode="after")
    def _has_a_name(self):
        self.title, self.notes = " ".join(self.title.split()), self.notes.strip()
        if self.kind == "other" and not self.title:
            raise ValueError("something else needs a name")
        if self.stretch and self.kind != "stretching":
            raise ValueError("only stretching has holds")
        return self


class ActivityOut(_Out):
    id: uuid.UUID
    performed_on: date
    kind: str
    title: str
    duration_s: int | None
    rpe: float | None
    notes: str
    stretch: StretchDone | None
    created_at: datetime
    updated_at: datetime


class OtherDay(BaseModel):
    """An activity on a day of the week, for the planner."""
    day: Weekday
    kind: OtherDayKind
    title: str = Field("", max_length=120)
    tired_legs: bool = False         # asked for cycling and something else. For the others Klift knows it

    @model_validator(mode="after")
    def _makes_sense(self):
        self.title = " ".join(self.title.split()) if self.kind == "other" else ""
        if self.kind == "other" and not self.title:
            raise ValueError("something else needs a name")
        if self.kind not in ("cycling", "other"):
            self.tired_legs = self.kind == "hyrox"
        return self


class _WithPace(BaseModel):
    """A pace range in seconds per kilometre: both ends or neither."""
    pace_fast_s: int | None = Field(None, ge=120, le=1200)
    pace_slow_s: int | None = Field(None, ge=120, le=1200)

    @model_validator(mode="after")
    def _a_range(self):
        if (self.pace_fast_s is None) != (self.pace_slow_s is None) or (self.pace_fast_s or 0) > (self.pace_slow_s or 0):
            raise ValueError("a pace needs its fast end and its slow end")
        return self


class RunStepIn(_WithPace):
    block: int = Field(ge=1, le=100)
    repeats: int = Field(1, ge=1, le=50)
    kind: Literal["warmup", "work", "recovery", "cooldown"]
    distance_m: int | None = Field(None, ge=10, le=100_000)
    duration_s: int | None = Field(None, ge=5, le=36_000)

    @model_validator(mode="after")
    def _one_of(self):
        if (self.distance_m is None) == (self.duration_s is None):
            raise ValueError("a step has a distance or a time, not both")
        return self


class RunStepOut(_Out, RunStepIn):
    pass


class PlannedIn(_WithPace):
    planned_on: date
    kind: Literal["gym", "crossfit", "run", "other"]
    title: str = Field("", max_length=120)
    notes: str = Field("", max_length=2000)
    routine_id: uuid.UUID | None = None
    run_kind: RunKind | None = None
    distance_m: int | None = Field(None, ge=1, le=500_000)
    duration_s: int | None = Field(None, ge=1, le=259_200)
    source: Literal["self", "klift", "ai"] = "self"
    status: Literal["planned", "done", "skipped"] = "planned"
    steps: list[RunStepIn] = Field(default_factory=list, max_length=40)
    # the day of the weekly plan it takes the place of (ADR 0056). null in a PUT: it stays as it is, as from an older app
    weekly_on: date | None = None
    route: RouteIn | None = None                     # only of a run. null: it stays while the distance and the kind of run do (ADR 0078)

    @model_validator(mode="after")
    def _fits_its_kind(self):
        if self.kind != "run" and (self.run_kind or self.distance_m or self.duration_s or self.steps or self.pace_fast_s):
            raise ValueError("only a run has a distance, a time, a pace or steps")
        if self.kind != "run" and self.route and self.route.points:
            raise ValueError("only a run has a route")
        if self.kind != "gym" and self.routine_id:
            raise ValueError("only a gym day has a routine")
        if self.kind == "run" and self.weekly_on:          # "other" is a stretching day (ADR 0068)
            raise ValueError("a run doesn't repeat every week")
        return self


class PlannedOut(_Out):
    id: uuid.UUID
    planned_on: date
    kind: str
    title: str
    notes: str
    routine_id: uuid.UUID | None
    run_kind: str | None
    distance_m: int | None
    duration_s: int | None
    pace_fast_s: int | None
    pace_slow_s: int | None
    source: str
    status: str
    steps: list[RunStepOut]
    weekly_on: date | None
    has_route: bool                 # the points are at /planned/{id}/route
    created_at: datetime
    updated_at: datetime


class PlannedBatch(BaseModel):
    """A proposal the user accepted. What Klift planned from `replace_from` on, and is not done, makes room for it."""
    workouts: list[PlannedIn] = Field(min_length=1, max_length=200)
    replace_from: date | None = None

    @field_validator("workouts")
    @classmethod
    def _not_the_weekly_plan(cls, v: list[PlannedIn]) -> list[PlannedIn]:
        if any(w.weekly_on for w in v):
            raise ValueError("change the weekly plan one day at a time")
        return v


class PaceRange(_Out):
    fast_s: int
    slow_s: int


class GoalCheck(BaseModel):
    """What the paces of the next plan come from, and if the goal time is within reach. An estimate, never a record (ADR 0005)."""
    based_on: Literal["goal", "runs"] | None
    goal_time_s: int | None
    estimate_s: int | None          # for the race, from the recent runs. null: no race, or too few runs
    too_fast: bool
    weekly_m: int                   # what week 1 starts from
    longest_m: int | None           # null: not known
    from_log: bool                  # from the runs of the last four weeks, else from the answers
    paces: dict[Literal["easy", "tempo", "intervals", "race"], PaceRange]


class RaceTime(BaseModel):
    """What the recent runs point to for a distance. An estimate, never a record (ADR 0005, 0074)."""
    race: Literal["5k", "10k", "half", "marathon"]
    time_s: int
    pace_s: int                     # seconds per kilometre
    fast_s: int                     # the time is likely between these two
    slow_s: int


class GoalRace(BaseModel):
    """The goal next to the prediction."""
    race: Literal["5k", "10k", "half", "marathon"]
    race_on: date | None
    time_s: int | None              # the time the user chose. null: none, and then there is nothing to compare
    pace_s: int | None
    verdict: Literal["ahead", "close", "too_fast"] | None   # of the goal time: slower than predicted, up to 5% faster, or more


class WeekTime(BaseModel):
    until: date
    time_s: int | None              # null: too few runs in the six weeks before


class Predictions(BaseModel):
    based_on: Literal["race", "runs"] | None        # null: too few runs, and then `races` is empty
    race_id: uuid.UUID | None       # the race they come from
    runs: int                       # how many easy runs they come from. 0 when it is a race
    races: list[RaceTime]
    goal: GoalRace | None
    trend_race: Literal["5k", "10k", "half", "marathon"]
    trend: list[WeekTime]           # twelve weeks, oldest first, for `trend_race`


class ProfileIn(BaseModel):
    level: Literal["lifts", "journal", "runs", "coach"]
    gym_days: list[Weekday] = Field(default_factory=list, max_length=7)
    crossfit_days: list[Weekday] = Field(default_factory=list, max_length=7)
    runs_per_week: int = Field(0, ge=0, le=6)
    weekly_run_m: int | None = Field(None, ge=0, le=300_000)
    longest_run_m: int | None = Field(None, ge=0, le=100_000)
    goal: Literal["none", "fitness", "5k", "10k", "half", "marathon"] = "none"
    goal_on: date | None = None
    goal_time_s: int | None = Field(None, ge=600, le=43_200)
    watch: Literal["none", "garmin", "apple"] = "none"
    other_days: list[OtherDay] | None = Field(None, max_length=28)    # null, as from an older app: they stay as they are

    @field_validator("gym_days", "crossfit_days")
    @classmethod
    def _once_each(cls, v: list[int]) -> list[int]:
        return sorted(set(v))

    @field_validator("other_days")
    @classmethod
    def _each_once_a_day(cls, v: list[OtherDay] | None) -> list[OtherDay] | None:
        return None if v is None else sorted({(d.day, d.kind, d.title.lower()): d for d in v}.values(), key=lambda d: (d.day, d.kind, d.title))


class ProfileOut(_Out, ProfileIn):
    other_days: list[OtherDay]
    updated_at: datetime


class NewRoutine(RoutineIn):
    """A routine that is made together with the week. The app makes the id, so sending the week again never makes a second one."""
    id: uuid.UUID


class GymDayIn(BaseModel):
    weekday: Weekday
    routine_id: uuid.UUID | None = None     # one you have
    routine: NewRoutine | None = None       # or a new one. Neither: a gym day without a routine
    source: Literal["self", "klift"] = "self"
    starts_on: date

    @model_validator(mode="after")
    def _one_at_most(self):
        if self.routine_id is not None and self.routine is not None:
            raise ValueError("give a routine_id or a routine, not both")
        return self


class GymWeekIn(BaseModel):
    """All gym days: a day that isn't here is no gym day (ADR 0056)."""
    days: list[GymDayIn] = Field(max_length=7)

    @field_validator("days")
    @classmethod
    def _each_day_once(cls, v: list[GymDayIn]) -> list[GymDayIn]:
        if len({d.weekday for d in v}) < len(v):
            raise ValueError("a day can be there once")
        return sorted(v, key=lambda d: d.weekday)


class GymDayOut(_Out):
    weekday: int
    routine_id: uuid.UUID | None
    source: str
    starts_on: date


class GymWeekOut(BaseModel):
    profile: ProfileOut
    gym_week: list[GymDayOut]
    routines: list[RoutineOut]              # all of them, with the new ones


SessionDetail.model_rebuild()  # it refers to WodResultOut, defined after it

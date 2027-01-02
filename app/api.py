from __future__ import annotations

import csv
import gzip
import io
import uuid
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Query, Request, Response, status
from sqlalchemy import delete, exists, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import consent, importer, limits, mydata, pace, planner, predictions, race_lists, races, routine_groups, run_kinds, scoring
from .auth import User, current_user
from .catalogue import slugify
from .config import settings
from .db import get_session
from .models import (Activity, Bodyweight, Exercise, ExerciseRest, GymDay, LiftEntry, LiftSet, PlannedRunStep, PlannedWorkout, Routine, RoutineItem,
                     RoutineSet, Run, StretchCheck, StretchPlan, TrainingProfile, TrainingSession, UserSettings, Wod, WodResult)
from .muscles import LEGS
from .schemas import (ActivityIn, ActivityOut, Bests, BodyweightIn, BodyweightOut, ConsentIn, ConsentOut, EntryIn, EntryOut, ExerciseIn, ExerciseOut, GoalCheck, GymDayOut, GymWeekIn, GymWeekOut, ImportIssue,
                      ImportReport, Me, MusclesIn, PaceRange, PlannedBatch, PlannedIn, PlannedOut, Predictions, ProfileIn, ProfileOut, RaceCity, RaceList, RaceOut, RaceSeries, Records, RepMax,
                      RestIn, RestOut, RouteIn, RouteOut, RoutineIn, RoutineOut, RunCreate, RunIn, RunOut, SessionCreate, SessionDetail, SessionIn,
                      SessionOut, SessionTop, SettingsIn, SettingsOut, WodBest, WodIn, WodOut, WodResultIn,
                      WodResultOut, SeriesRace, StretchCheckIn, StretchCheckOut, StretchGoal, StretchingOut, StretchPlanIn, StretchPlanOut)

router = APIRouter(prefix="/api/v1")
Me_ = Annotated[User, Depends(current_user)]


def closing_session(user: Me_, db: Annotated[Session, Depends(get_session)]) -> Session:
    """The database as the signed-in user (ADR 0039). Every route uses this one or one on top of it, never get_session."""
    db.info["user_id"] = user.id
    return db


def user_session(user: Me_, db: Annotated[Session, Depends(closing_session)]) -> Session:
    """Refuses a device that is still signed in to an account that was deleted (ADR 0062)."""
    if mydata.is_closed(db, user.id, user.signed_in_at):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "This account was deleted", headers={"WWW-Authenticate": "Bearer"})
    return db


def agreed_session(request: Request, user: Me_, db: Annotated[Session, Depends(user_session)]) -> Session:
    """Refuses to store anything for someone who has not agreed to the privacy notice (ADR 0043). Reading and deleting
    always work: what is there stays theirs."""
    if settings.require_consent and request.method not in ("GET", "HEAD", "DELETE") and consent.agreed(db, user.id) is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, consent.FIRST)
    return db


Db = Annotated[Session, Depends(agreed_session)]
DbToAgree = Annotated[Session, Depends(user_session)]   # only for the route that agrees
DbToClose = Annotated[Session, Depends(closing_session)]   # only for the route that deletes the account: it can be sent again
From = Annotated[date | None, Query(alias="from")]
To = Annotated[date | None, Query(alias="to")]
Limit = Annotated[int, Query(ge=1, le=2000)]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _404(what: str) -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, f"{what} not found")


# --- converters ----------------------------------------------------------------
def ex_out(e: Exercise) -> ExerciseOut:
    out = ExerciseOut.model_validate(e)
    out.custom = e.owner_id is not None
    return out


def entry_out(e: LiftEntry) -> EntryOut:
    out = EntryOut.model_validate(e)
    out.exercise = ex_out(e.exercise)
    return out


def wod_out(w: Wod) -> WodOut:
    out = WodOut.model_validate(w)
    out.custom = w.owner_id is not None
    return out


def result_out(r: WodResult) -> WodResultOut:
    out = WodResultOut.model_validate(r)
    out.score = scoring.display(r)
    return out


def _visible(model, user: User):
    return or_(model.owner_id.is_(None), model.owner_id == user.id)


def _get_exercise(db: Session, user: User, exercise_id: int) -> Exercise:
    ex = db.scalar(select(Exercise).where(Exercise.id == exercise_id, _visible(Exercise, user)))
    if not ex:
        raise _404("Exercise")
    return ex


def _get_wod(db: Session, user: User, wod_id: int) -> Wod:
    w = db.scalar(select(Wod).where(Wod.id == wod_id, _visible(Wod, user)))
    if not w:
        raise _404("WOD")
    return w


# --- me ------------------------------------------------------------------------
@router.get("/me", response_model=Me)
def me(user: Me_):
    return Me(id=user.id, email=user.email, auth_mode=settings.auth_mode)


def _consent(db: Session, user: User) -> ConsentOut:
    agreed = consent.agreed(db, user.id)
    return ConsentOut(version=consent.VERSION, agreed=agreed, needed=settings.require_consent and (agreed or 0) < consent.VERSION)


@router.put("/consent", response_model=ConsentOut)
def agree(body: ConsentIn, db: DbToAgree, user: Me_):
    """Agree to the privacy notice (ADR 0043). DELETE /me/data takes it back, with everything stored."""
    if body.version != consent.VERSION:
        raise HTTPException(status.HTTP_409_CONFLICT, "The privacy notice has changed. Reload and read the new one")
    consent.agree(db, user.id)
    return _consent(db, user)


@router.delete("/me/data", status_code=204)
def delete_my_data(db: Db, user: Me_):
    """Deletes everything stored about the user, all or nothing. It can't be undone. The sign-in stays (ADR 0041)."""
    mydata.delete_all(db, user.id)
    return Response(status_code=204)


@router.delete("/me", status_code=204)
def delete_my_account(db: DbToClose, user: Me_):
    """Deletes everything stored about the user, and refuses every sign-in from before now (ADR 0062). The app deletes the sign-in itself
    at Cognito after this, with the user's own token (`delete_sign_in` in /config)."""
    mydata.close_account(db, user.id)
    return Response(status_code=204)


@router.get("/bootstrap")
def bootstrap(db: Db, user: Me_):
    """Everything the app needs on first load, in one request (one Lambda cold start, not six)."""
    since = date.today() - timedelta(days=400)
    entries, results = list_entries(db, user, limit=2000), list_results(db, user, limit=2000)
    days = [x.performed_on for x in [*entries, *results]]
    return {
        "me": me(user),
        "consent": _consent(db, user),
        "settings": get_settings(db, user),
        "exercises": list_exercises(db, user),
        "wods": list_wods(db, user),
        # every session the lifts and WODs below belong to, and newer ones still empty
        "sessions": list_sessions(db, user, from_=min(days) if days else None, limit=5000),
        "entries": entries,
        "results": results,
        "bodyweight": [BodyweightOut.model_validate(r) for r in list_bodyweight(db, user, from_=since)],
        "bests": all_bests(db, user),
        "routines": list_routines(db, user),
        # what "Make me a routine" chooses from (ADR 0047): the same for everybody
        "routine_groups": routine_groups.groups({slug: id_ for slug, id_ in db.execute(
            select(Exercise.slug, Exercise.id).where(Exercise.owner_id.is_(None)))}),
        # hybrid training (ADR 0033): no profile = the app has not asked yet
        "profile": get_profile(db, user),
        "runs": list_runs(db, user, from_=since),
        # the races from before that, for the scoreboard: a race counts for ever (ADR 0053)
        "older_races": _older_races(db, user, since),
        "activities": list_activities(db, user, from_=since),
        "planned": list_planned(db, user, from_=date.today() - timedelta(days=60)),
        "gym_week": _gym_week(db, user),
        "stretching": _stretching(db, user),
    }


def all_bests(db: Session, user: User) -> dict[int, Bests]:
    """Rep maxes of every exercise over the whole log: `entries` above stops at 2000 lifts (ADR 0022).
    Same rules as /exercises/{id}/records: heaviest working set per rep count, the first date wins a tie."""
    mine = select(LiftSet).join(LiftEntry, LiftEntry.id == LiftSet.entry_id).where(LiftEntry.user_id == user.id)
    top = (mine.with_only_columns(LiftEntry.exercise_id, LiftSet.reps, LiftSet.weight_kg, LiftEntry.performed_on, LiftSet.rpe)
           .where(LiftSet.weight_kg > 0, LiftSet.is_warmup.is_(False))
           .distinct(LiftEntry.exercise_id, LiftSet.reps)
           .order_by(LiftEntry.exercise_id, LiftSet.reps, LiftSet.weight_kg.desc(), LiftEntry.performed_on,
                     LiftEntry.created_at, LiftSet.position))
    out: dict[int, Bests] = defaultdict(lambda: Bests(rep_maxes=[], best_reps_bodyweight=None))
    for ex_id, reps, weight, day, rpe in db.execute(top):
        out[ex_id].rep_maxes.append(RepMax(reps=reps, weight_kg=float(weight), performed_on=day,
                                           rpe=float(rpe) if rpe is not None else None))
    unweighted = (mine.with_only_columns(LiftEntry.exercise_id, func.max(LiftSet.reps))
                  .where(LiftSet.weight_kg == 0, LiftSet.is_warmup.is_(False)).group_by(LiftEntry.exercise_id))
    for ex_id, reps in db.execute(unweighted):
        out[ex_id].best_reps_bodyweight = reps
    return dict(out)


# --- settings ------------------------------------------------------------------
@router.get("/settings", response_model=SettingsOut)
def get_settings(db: Db, user: Me_):
    row = db.get(UserSettings, user.id)
    rest = {ex_id: s for ex_id, s in db.execute(select(ExerciseRest.exercise_id, ExerciseRest.rest_s)
                                                  .where(ExerciseRest.user_id == user.id))}
    return SettingsOut(body_type=row.body_type if row else None, rest_s=row.rest_s if row else 120,
                       exercise_rest=rest)


@router.put("/settings", response_model=SettingsOut)
def put_settings(body: SettingsIn, db: Db, user: Me_):
    """Changes only the fields sent, so the body map and the rest timer don't overwrite each other."""
    row = db.get(UserSettings, user.id)
    if row is None:
        row = UserSettings(user_id=user.id, rest_s=120)
        db.add(row)
    for field in body.model_fields_set:
        setattr(row, field, getattr(body, field))
    row.updated_at = _now()
    db.commit()
    return get_settings(db, user)


@router.put("/exercises/{exercise_id}/rest", response_model=RestOut)
def set_exercise_rest(exercise_id: int, body: RestIn, db: Db, user: Me_):
    """Your rest time for one exercise (ADR 0019); null goes back to the default rest."""
    _get_exercise(db, user, exercise_id)
    row = db.get(ExerciseRest, (user.id, exercise_id))
    if body.rest_s is None:
        if row:
            db.delete(row)
    elif row:
        row.rest_s, row.updated_at = body.rest_s, _now()
    else:
        db.add(ExerciseRest(user_id=user.id, exercise_id=exercise_id, rest_s=body.rest_s))
    db.commit()
    return RestOut(exercise_id=exercise_id, rest_s=body.rest_s)


# --- exercises ---------------------------------------------------------------------
@router.get("/exercises", response_model=list[ExerciseOut])
def list_exercises(db: Db, user: Me_):
    rows = db.scalars(select(Exercise).where(_visible(Exercise, user)).order_by(Exercise.category, Exercise.name))
    return [ex_out(e) for e in rows]


@router.post("/exercises", response_model=ExerciseOut, status_code=201)
def create_exercise(body: ExerciseIn, db: Db, user: Me_):
    slug = slugify(body.name)
    clash = db.scalar(select(Exercise).where(Exercise.slug == slug, _visible(Exercise, user)))
    if clash:
        raise HTTPException(status.HTTP_409_CONFLICT, f"'{clash.name}' already exists")
    limits.make_room(db, user.id, Exercise)
    ex = Exercise(slug=slug, name=body.name, category=body.category, equipment=body.equipment,
                  unilateral=body.unilateral, timed=body.timed, aliases=[], owner_id=user.id,
                  primary_muscles=list(body.primary_muscles), secondary_muscles=list(body.secondary_muscles))
    db.add(ex)
    db.commit()
    return ex_out(ex)


@router.put("/exercises/{exercise_id}/muscles", response_model=ExerciseOut)
def set_exercise_muscles(exercise_id: int, body: MusclesIn, db: Db, user: Me_):
    """Only your own custom exercises: built-in muscles come from app/muscles.py."""
    ex = db.scalar(select(Exercise).where(Exercise.id == exercise_id, Exercise.owner_id == user.id))
    if not ex:
        raise _404("Custom exercise")
    ex.primary_muscles = list(body.primary_muscles)
    ex.secondary_muscles = list(body.secondary_muscles)
    db.commit()
    return ex_out(ex)


@router.delete("/exercises/{exercise_id}", status_code=204)
def delete_exercise(exercise_id: int, db: Db, user: Me_):
    ex = db.scalar(select(Exercise).where(Exercise.id == exercise_id, Exercise.owner_id == user.id))
    if not ex:
        raise _404("Custom exercise")
    if db.scalar(select(func.count()).select_from(LiftEntry).where(LiftEntry.exercise_id == ex.id)):
        raise HTTPException(status.HTTP_409_CONFLICT, "This exercise has logged sets; delete those first")
    if db.scalar(select(func.count()).select_from(RoutineItem).where(RoutineItem.exercise_id == ex.id)):
        raise HTTPException(status.HTTP_409_CONFLICT, "This exercise is in a routine; take it out first")
    db.delete(ex)
    db.commit()
    return Response(status_code=204)


@router.get("/exercises/{exercise_id}/records", response_model=Records)
def records(exercise_id: int, db: Db, user: Me_):
    ex = _get_exercise(db, user, exercise_id)
    entries = db.scalars(
        select(LiftEntry).where(LiftEntry.user_id == user.id, LiftEntry.exercise_id == ex.id)
        .order_by(LiftEntry.performed_on, LiftEntry.created_at)).all()

    best: dict[int, RepMax] = {}
    by_day: dict[date, list[LiftSet]] = defaultdict(list)
    best_bw_reps: int | None = None
    for e in entries:
        by_day[e.performed_on].extend(e.sets)
        for s in e.sets:
            if s.is_warmup:
                continue
            w = float(s.weight_kg)
            if w == 0:
                best_bw_reps = max(best_bw_reps or 0, s.reps)
                continue
            cur = best.get(s.reps)
            if cur is None or w > cur.weight_kg:  # entries are oldest first, so ties keep the first date
                best[s.reps] = RepMax(reps=s.reps, weight_kg=w, performed_on=e.performed_on,
                                      rpe=float(s.rpe) if s.rpe is not None else None)

    sessions = []
    for d, sets in by_day.items():
        work = [s for s in sets if not s.is_warmup] or sets
        sessions.append(SessionTop(
            performed_on=d,
            top_weight_kg=max(float(s.weight_kg) for s in work),
            work_sets=len(work),
            total_reps=sum(s.reps for s in work),
            volume_kg=0 if ex.timed else round(sum(float(s.weight_kg) * s.reps for s in work), 1),
        ))
    return Records(exercise=ex_out(ex), rep_maxes=[best[k] for k in sorted(best)],
                   sessions=sessions, best_reps_bodyweight=best_bw_reps)


# --- sessions (ADR 0016) ------------------------------------------------------------
def _get_session(db: Session, user: User, session_id: uuid.UUID) -> TrainingSession:
    s = db.scalar(select(TrainingSession).where(TrainingSession.id == session_id, TrainingSession.user_id == user.id))
    if not s:
        raise _404("Session")
    return s


def _session_for(db: Session, user: User, session_id: uuid.UUID | None, performed_on: date | None) -> TrainingSession:
    """Where a lift or WOD result goes: the given session, else that day's latest, else a new one."""
    if session_id is not None:
        return _get_session(db, user, session_id)
    s = db.scalar(select(TrainingSession).where(TrainingSession.user_id == user.id,
                                                TrainingSession.performed_on == performed_on)
                  .order_by(TrainingSession.created_at.desc()).limit(1))
    if s is None:
        limits.make_room(db, user.id, TrainingSession)
        s = TrainingSession(user_id=user.id, performed_on=performed_on, title="", notes="")
        db.add(s)
        db.flush()
    return s


@router.get("/sessions", response_model=list[SessionOut])
def list_sessions(db: Db, user: Me_, from_: From = None, to: To = None,
                  limit: Annotated[int, Query(ge=1, le=5000)] = 500):
    q = select(TrainingSession).where(TrainingSession.user_id == user.id)
    if from_:
        q = q.where(TrainingSession.performed_on >= from_)
    if to:
        q = q.where(TrainingSession.performed_on <= to)
    q = q.order_by(TrainingSession.performed_on.desc(), TrainingSession.created_at.desc()).limit(limit)
    return [SessionOut.model_validate(s) for s in db.scalars(q)]


@router.post("/sessions", response_model=SessionOut, status_code=201)
def create_session(body: SessionCreate, db: Db, user: Me_):
    limits.make_room(db, user.id, TrainingSession)
    s = TrainingSession(user_id=user.id, performed_on=body.performed_on, title=" ".join(body.title.split()),
                        notes=body.notes.strip(), started_at=body.started_at or (_now() if body.start else None),
                        ended_at=body.ended_at)
    if s.started_at and s.ended_at and s.ended_at < s.started_at:
        raise HTTPException(422, "The session can't end before it starts")
    db.add(s)
    db.commit()
    db.refresh(s)
    return SessionOut.model_validate(s)


@router.get("/sessions/{session_id}", response_model=SessionDetail)
def get_session_detail(session_id: uuid.UUID, db: Db, user: Me_):
    s = _get_session(db, user, session_id)
    entries = db.scalars(select(LiftEntry).where(LiftEntry.session_id == s.id).order_by(LiftEntry.created_at))
    results = db.scalars(select(WodResult).where(WodResult.session_id == s.id).order_by(WodResult.created_at))
    return SessionDetail(**SessionOut.model_validate(s).model_dump(),
                         entries=[entry_out(e) for e in entries], results=[result_out(r) for r in results])


@router.put("/sessions/{session_id}", response_model=SessionOut)
def update_session(session_id: uuid.UUID, body: SessionIn, db: Db, user: Me_):
    """Replaces date, title, notes and times. A new date moves the session's lifts and WODs too."""
    s = _get_session(db, user, session_id)
    if body.performed_on != s.performed_on:
        for model in (LiftEntry, WodResult):
            db.execute(model.__table__.update().where(model.session_id == s.id).values(performed_on=body.performed_on))
    s.performed_on, s.title, s.notes = body.performed_on, " ".join(body.title.split()), body.notes.strip()
    s.started_at, s.ended_at, s.updated_at = body.started_at, body.ended_at, _now()
    db.commit()
    db.refresh(s)
    return SessionOut.model_validate(s)


@router.delete("/sessions/{session_id}", status_code=204)
def delete_session(session_id: uuid.UUID, db: Db, user: Me_):
    """Deletes the session with its lifts and WOD results (ON DELETE CASCADE)."""
    db.delete(_get_session(db, user, session_id))
    db.commit()
    return Response(status_code=204)


# --- lift entries ----------------------------------------------------------------
def _apply_sets(entry: LiftEntry, body: EntryIn) -> None:
    entry.sets = [LiftSet(position=i, weight_kg=s.weight_kg, reps=s.reps, rpe=s.rpe, side=s.side,
                          is_warmup=s.is_warmup) for i, s in enumerate(body.sets, start=1)]


def _get_entry(db: Session, user: User, entry_id: uuid.UUID) -> LiftEntry:
    e = db.scalar(select(LiftEntry).where(LiftEntry.id == entry_id, LiftEntry.user_id == user.id))
    if not e:
        raise _404("Entry")
    return e


@router.get("/entries", response_model=list[EntryOut])
def list_entries(db: Db, user: Me_, from_: From = None, to: To = None,
                 exercise_id: int | None = None, limit: Limit = 500):
    q = select(LiftEntry).where(LiftEntry.user_id == user.id)
    if from_:
        q = q.where(LiftEntry.performed_on >= from_)
    if to:
        q = q.where(LiftEntry.performed_on <= to)
    if exercise_id:
        q = q.where(LiftEntry.exercise_id == exercise_id)
    q = q.order_by(LiftEntry.performed_on.desc(), LiftEntry.created_at).limit(limit)
    return [entry_out(e) for e in db.scalars(q)]


@router.post("/entries", response_model=EntryOut, status_code=201)
def create_entry(body: EntryIn, db: Db, user: Me_):
    limits.make_room(db, user.id, LiftEntry)
    _get_exercise(db, user, body.exercise_id)
    s = _session_for(db, user, body.session_id, body.performed_on)
    entry = LiftEntry(user_id=user.id, session_id=s.id, performed_on=s.performed_on, exercise_id=body.exercise_id,
                      notes=body.notes.strip())
    _apply_sets(entry, body)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry_out(entry)


@router.get("/entries/{entry_id}", response_model=EntryOut)
def get_entry(entry_id: uuid.UUID, db: Db, user: Me_):
    return entry_out(_get_entry(db, user, entry_id))


@router.put("/entries/{entry_id}", response_model=EntryOut)
def update_entry(entry_id: uuid.UUID, body: EntryIn, db: Db, user: Me_):
    entry = _get_entry(db, user, entry_id)
    _get_exercise(db, user, body.exercise_id)
    s = _session_for(db, user, body.session_id, body.performed_on)
    entry.session_id, entry.performed_on = s.id, s.performed_on
    entry.exercise_id, entry.notes = body.exercise_id, body.notes.strip()
    entry.updated_at = _now()
    entry.sets.clear()
    db.flush()  # delete old sets before inserting new ones with the same positions
    _apply_sets(entry, body)
    db.commit()
    db.refresh(entry)
    return entry_out(entry)


@router.delete("/entries/{entry_id}", status_code=204)
def delete_entry(entry_id: uuid.UUID, db: Db, user: Me_):
    db.delete(_get_entry(db, user, entry_id))
    db.commit()
    return Response(status_code=204)


# --- routines (ADR 0024) ------------------------------------------------------------
def _get_routine(db: Session, user: User, routine_id: uuid.UUID) -> Routine:
    r = db.scalar(select(Routine).where(Routine.id == routine_id, Routine.user_id == user.id))
    if not r:
        raise _404("Routine")
    return r


def _apply_routine(db: Session, user: User, r: Routine, body: RoutineIn) -> None:
    """Replace the name and every item. Only exercises and WODs this user can see are accepted."""
    for model, what, ids in ((Exercise, "Exercise", {i.exercise_id for i in body.items if i.exercise_id is not None}),
                             (Wod, "WOD", {i.wod_id for i in body.items if i.wod_id is not None})):
        if ids and len(db.scalars(select(model.id).where(model.id.in_(ids), _visible(model, user))).all()) != len(ids):
            raise _404(what)
    r.name = body.name
    r.items = [RoutineItem(position=n, exercise_id=i.exercise_id, wod_id=i.wod_id,
                           sets=[RoutineSet(position=k, **x.model_dump()) for k, x in enumerate(i.sets, 1)])
               for n, i in enumerate(body.items, 1)]


@router.get("/routines", response_model=list[RoutineOut])
def list_routines(db: Db, user: Me_):
    rows = db.scalars(select(Routine).where(Routine.user_id == user.id).order_by(Routine.created_at, Routine.id))
    return [RoutineOut.model_validate(r) for r in rows]


@router.post("/routines", response_model=RoutineOut, status_code=201)
def create_routine(body: RoutineIn, db: Db, user: Me_):
    limits.make_room(db, user.id, Routine)
    r = Routine(user_id=user.id)
    _apply_routine(db, user, r, body)
    db.add(r)
    db.commit()
    db.refresh(r)
    return r


@router.put("/routines/{routine_id}", response_model=RoutineOut)
def update_routine(routine_id: uuid.UUID, body: RoutineIn, db: Db, user: Me_):
    r = _get_routine(db, user, routine_id)
    _apply_routine(db, user, r, body)
    r.updated_at = _now()
    db.commit()
    db.refresh(r)
    return r


@router.delete("/routines/{routine_id}", status_code=204)
def delete_routine(routine_id: uuid.UUID, db: Db, user: Me_):
    db.delete(_get_routine(db, user, routine_id))
    db.commit()
    return Response(status_code=204)


# --- WODs ------------------------------------------------------------------------
_CAT_ORDER = {"girl": 0, "hero": 1, "benchmark": 2, "custom": 3}


@router.get("/wods", response_model=list[WodOut])
def list_wods(db: Db, user: Me_):
    rows = db.scalars(select(Wod).where(_visible(Wod, user))).all()
    return [wod_out(w) for w in sorted(rows, key=lambda w: (_CAT_ORDER.get(w.category, 9), w.name.lower()))]


@router.post("/wods", response_model=WodOut, status_code=201)
def create_wod(body: WodIn, db: Db, user: Me_):
    name, slug = body.name, slugify(body.name)
    if db.scalar(select(Wod).where(Wod.slug == slug, _visible(Wod, user))):
        raise HTTPException(status.HTTP_409_CONFLICT, f"A WOD called '{name}' already exists")
    limits.make_room(db, user.id, Wod)
    w = Wod(slug=slug, name=name, category="custom", score_type=body.score_type,
            description=body.description.strip(), time_cap_s=body.time_cap_s, owner_id=user.id,
            primary_muscles=list(body.primary_muscles), secondary_muscles=list(body.secondary_muscles))
    db.add(w)
    db.commit()
    return wod_out(w)


@router.put("/wods/{wod_id}/muscles", response_model=WodOut)
def set_wod_muscles(wod_id: int, body: MusclesIn, db: Db, user: Me_):
    """Only your own WODs: those of the built-in ones come from app/wod_muscles.py."""
    w = db.scalar(select(Wod).where(Wod.id == wod_id, Wod.owner_id == user.id))
    if not w:
        raise _404("WOD of your own")
    w.primary_muscles, w.secondary_muscles = list(body.primary_muscles), list(body.secondary_muscles)
    db.commit()
    return wod_out(w)


@router.get("/wods/{wod_id}/best", response_model=WodBest)
def wod_best(wod_id: int, db: Db, user: Me_):
    w = _get_wod(db, user, wod_id)
    rows = db.scalars(select(WodResult).where(WodResult.user_id == user.id, WodResult.wod_id == w.id)
                      .order_by(WodResult.performed_on)).all()
    best: dict[str, WodResult] = {}
    for r in rows:
        if r.scale not in best or scoring.sort_key(r) < scoring.sort_key(best[r.scale]):
            best[r.scale] = r
    ordered = {k: result_out(best[k]) for k in scoring.SCALE_ORDER if k in best}
    return WodBest(wod=wod_out(w), best=ordered, results=len(rows))


def _fill_result(r: WodResult, body: WodResultIn, db: Session, user: User) -> None:
    data = body.model_dump()
    if body.wod_id is not None:
        w = _get_wod(db, user, body.wod_id)
        score_type, title = w.score_type, (body.title or w.name).strip()
        description = body.description.strip() or w.description
    else:
        if not (body.title and body.title.strip()):
            raise HTTPException(422, "Give the WOD a title")
        if not body.score_type:
            raise HTTPException(422, "Choose how the WOD is scored")
        score_type, title, description = body.score_type, body.title.strip(), body.description.strip()
    if score_type != "time":
        data["capped"] = False
    if msg := scoring.missing_score(score_type, data):
        raise HTTPException(422, msg)
    s = _session_for(db, user, body.session_id, body.performed_on)
    r.session_id, r.performed_on, r.wod_id, r.title, r.description, r.score_type = (
        s.id, s.performed_on, body.wod_id, title, description, score_type)
    r.time_s, r.rounds, r.reps, r.load_kg, r.amount = (
        body.time_s, body.rounds, body.reps, body.load_kg, body.amount)
    r.capped, r.scale, r.rpe, r.notes = data["capped"], body.scale, body.rpe, body.notes.strip()
    if body.wod_id is not None:
        r.primary_muscles, r.secondary_muscles = [], []
    elif body.primary_muscles is not None or body.secondary_muscles is not None:
        r.primary_muscles, r.secondary_muscles = body.primary_muscles or [], body.secondary_muscles or []


def _get_result(db: Session, user: User, result_id: uuid.UUID) -> WodResult:
    r = db.scalar(select(WodResult).where(WodResult.id == result_id, WodResult.user_id == user.id))
    if not r:
        raise _404("Result")
    return r


@router.get("/wod-results", response_model=list[WodResultOut])
def list_results(db: Db, user: Me_, from_: From = None, to: To = None,
                 wod_id: int | None = None, limit: Limit = 500):
    q = select(WodResult).where(WodResult.user_id == user.id)
    if from_:
        q = q.where(WodResult.performed_on >= from_)
    if to:
        q = q.where(WodResult.performed_on <= to)
    if wod_id:
        q = q.where(WodResult.wod_id == wod_id)
    q = q.order_by(WodResult.performed_on.desc(), WodResult.created_at).limit(limit)
    return [result_out(r) for r in db.scalars(q)]


@router.post("/wod-results", response_model=WodResultOut, status_code=201)
def create_result(body: WodResultIn, db: Db, user: Me_):
    limits.make_room(db, user.id, WodResult)
    r = WodResult(user_id=user.id)
    _fill_result(r, body, db, user)
    db.add(r)
    db.commit()
    db.refresh(r)
    return result_out(r)


@router.put("/wod-results/{result_id}", response_model=WodResultOut)
def update_result(result_id: uuid.UUID, body: WodResultIn, db: Db, user: Me_):
    r = _get_result(db, user, result_id)
    _fill_result(r, body, db, user)
    r.updated_at = _now()
    db.commit()
    db.refresh(r)
    return result_out(r)


@router.delete("/wod-results/{result_id}", status_code=204)
def delete_result(result_id: uuid.UUID, db: Db, user: Me_):
    db.delete(_get_result(db, user, result_id))
    db.commit()
    return Response(status_code=204)


# --- bodyweight ----------------------------------------------------------------------
@router.get("/bodyweight", response_model=list[BodyweightOut])
def list_bodyweight(db: Db, user: Me_, from_: From = None, to: To = None):
    start = from_ or (date.today() - timedelta(days=365))
    q = select(Bodyweight).where(Bodyweight.user_id == user.id, Bodyweight.measured_on >= start)
    if to:
        q = q.where(Bodyweight.measured_on <= to)
    return list(db.scalars(q.order_by(Bodyweight.measured_on)))


@router.put("/bodyweight/{measured_on}", response_model=BodyweightOut)
def put_bodyweight(measured_on: date, body: BodyweightIn, db: Db, user: Me_):
    row = db.get(Bodyweight, (user.id, measured_on))
    if row:
        row.weight_kg = body.weight_kg
    else:
        limits.make_room(db, user.id, Bodyweight)
        row = Bodyweight(user_id=user.id, measured_on=measured_on, weight_kg=body.weight_kg)
        db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.delete("/bodyweight/{measured_on}", status_code=204)
def delete_bodyweight(measured_on: date, db: Db, user: Me_):
    row = db.get(Bodyweight, (user.id, measured_on))
    if not row:
        raise _404("Weigh-in")
    db.delete(row)
    db.commit()
    return Response(status_code=204)


# --- hybrid training: profile, runs, schedule (ADR 0033) --------------------------------------
@router.get("/profile", response_model=ProfileOut | None)
def get_profile(db: Db, user: Me_):
    row = db.get(TrainingProfile, user.id)
    return ProfileOut.model_validate(row) if row else None


@router.put("/profile", response_model=ProfileOut)
def put_profile(body: ProfileIn, db: Db, user: Me_):
    row = db.get(TrainingProfile, user.id)
    if row is None:
        row = TrainingProfile(user_id=user.id)
        db.add(row)
    for field, value in body.model_dump().items():
        if field != "other_days" or value is not None:        # an older app doesn't know them: they stay (ADR 0046)
            setattr(row, field, value)
    row.updated_at = _now()
    db.commit()
    db.refresh(row)
    return row


def _route_change(db: Session, user: User, sent: RouteIn | None, outdated: bool = False) -> dict:
    """What happens to the stored route of a run or a planned run (ADR 0078): the values to set, none when it stays.
    Nothing sent = it stays, unless it no longer fits (`outdated`). No points = off. Points need the notice that names routes."""
    if sent and sent.points:
        if settings.require_consent and (consent.agreed(db, user.id) or 0) < consent.ROUTES_SINCE:
            raise HTTPException(status.HTTP_403_FORBIDDEN, consent.ROUTES)
        return {"route": sent.model_dump(mode="json")}
    return {"route": None} if sent or outdated else {}


def _get_run(db: Session, user: User, run_id: uuid.UUID) -> Run:
    r = db.scalar(select(Run).where(Run.id == run_id, Run.user_id == user.id))
    if not r:
        raise _404("Run")
    return r


@router.get("/runs", response_model=list[RunOut])
def list_runs(db: Db, user: Me_, from_: From = None, to: To = None, limit: Limit = 1000):
    q = select(Run).where(Run.user_id == user.id)
    if from_:
        q = q.where(Run.performed_on >= from_)
    if to:
        q = q.where(Run.performed_on <= to)
    return [RunOut.model_validate(r) for r in db.scalars(q.order_by(Run.performed_on.desc(), Run.created_at.desc()).limit(limit))]


def _older_races(db: Session, user: User, before: date) -> list[RunOut]:
    q = select(Run).where(Run.user_id == user.id, Run.kind == "race", Run.performed_on < before)
    return [RunOut.model_validate(r) for r in db.scalars(q.order_by(Run.performed_on.desc(), Run.created_at.desc()).limit(1000))]


@router.get("/races", response_model=RaceList)
def list_races(_: Me_):
    """Races per city, the same for everybody. It doesn't touch the database, so looking at them never wakes it (ADR 0053)."""
    return RaceList(checked_on=races.CHECKED_ON, cities=[RaceCity(id=key, name=name, country=land) for key, (name, land) in races.CITIES.items()],
                    races=[RaceOut.model_validate(r) for r in sorted(races.RACES, key=lambda r: (r.held_on, r.city, r.name))],
                    series=[_series(s) for s in race_lists.SERIES])


def _series(s: race_lists.Series) -> RaceSeries:
    return RaceSeries(id=s.key, name=s.name, organiser=s.organiser, needed=s.needed, url=s.url, note=s.note,
                      races=[SeriesRace(**race_lists.EVENTS[k]._asdict(), counts_from=s.counts_from_for.get(k, s.counts_from)) for k in s.events])


@router.post("/runs", response_model=RunOut, status_code=201)
def create_run(body: RunCreate, db: Db, user: Me_, response: Response):
    """A run from a watch that is here already comes back as it is, with 200: what the user changed stays."""
    limits.make_room(db, user.id, Run)
    values = {**body.model_dump(exclude={"route"}), "notes": body.notes.strip(), "title": body.title or "", "race_key": body.race_key or "", "feel": body.feel or None, "kind_checked": True}
    values |= _route_change(db, user, body.route)
    if body.external_id is not None and body.kind == "easy":    # what the app sends when it doesn't know better (ADR 0055)
        values["kind"] = run_kinds.judge(db, user.id, body.performed_on, body.distance_m, body.duration_s)
    if body.external_id is None:
        r = Run(user_id=user.id, **values)
        db.add(r)
        db.commit()
        db.refresh(r)                                                                  # has_route is worked out by the database
        return r
    # two devices can send it at the same moment: the unique index decides
    new = db.scalar(insert(Run).values(id=uuid.uuid4(), user_id=user.id, **values)
                    .on_conflict_do_nothing(index_elements=["user_id", "source", "external_id"], index_where=Run.external_id.is_not(None))
                    .returning(Run.id))
    db.commit()
    if new is None:
        response.status_code = 200
    return db.scalar(select(Run).where(Run.user_id == user.id, Run.source == body.source, Run.external_id == body.external_id))


@router.get("/runs/predictions", response_model=Predictions)
def predict_races(db: Db, user: Me_, on: Annotated[date, Query()]):
    """Race times from the runs of the six weeks up to `on`, next to the goal. `on` is the user's own day, because the server doesn't know their time zone."""
    if abs((on - date.today()).days) > 2:
        raise HTTPException(422, "Ask for today")
    return predictions.predict(db, user.id, on)


@router.put("/runs/{run_id}", response_model=RunOut)
def update_run(run_id: uuid.UUID, body: RunIn, db: Db, user: Me_):
    r = _get_run(db, user, run_id)
    for field, value in _route_change(db, user, body.route).items():
        setattr(r, field, value)
    for field, value in body.model_dump(exclude={"route"}).items():
        if field not in ("title", "race_key", "feel") or value is not None:   # an older app doesn't know them: they stay (ADR 0053, 0057, 0074)
            setattr(r, field, value)
    r.feel = r.feel or None                                    # 0 = not said
    if r.kind != "race":
        r.race_key = ""                                        # an older app made it another kind of run
    r.notes, r.updated_at, r.kind_checked = body.notes.strip(), _now(), True    # someone looked at it: Klift leaves its kind alone
    db.commit()
    db.refresh(r)
    return r


@router.get("/runs/{run_id}/route", response_model=RouteOut)
def run_route(run_id: uuid.UUID, db: Db, user: Me_):
    route = _get_run(db, user, run_id).route
    if route is None:
        raise _404("Route")
    return route


@router.delete("/runs/{run_id}", status_code=204)
def delete_run(run_id: uuid.UUID, db: Db, user: Me_):
    db.delete(_get_run(db, user, run_id))
    db.commit()
    return Response(status_code=204)


# --- other activities (ADR 0046) ---------------------------------------------------------------
@router.get("/activities", response_model=list[ActivityOut])
def list_activities(db: Db, user: Me_, from_: From = None, to: To = None, limit: Limit = 1000):
    q = select(Activity).where(Activity.user_id == user.id)
    if from_:
        q = q.where(Activity.performed_on >= from_)
    if to:
        q = q.where(Activity.performed_on <= to)
    return [ActivityOut.model_validate(a) for a in db.scalars(q.order_by(Activity.performed_on.desc(), Activity.created_at.desc()).limit(limit))]


@router.put("/activities/{activity_id}", response_model=ActivityOut)
def put_activity(activity_id: uuid.UUID, body: ActivityIn, db: Db, user: Me_):
    """Makes it or replaces it. The app makes the id, so sending it again after a lost answer never makes a second one."""
    a = db.scalar(select(Activity).where(Activity.id == activity_id, Activity.user_id == user.id))
    if a is None:
        limits.make_room(db, user.id, Activity)
        a = Activity(id=activity_id, user_id=user.id)
        db.add(a)
    for field, value in body.model_dump().items():
        if field != "stretch" or value is not None or body.kind != "stretching":   # an older app doesn't know it: it stays
            setattr(a, field, value)
    a.updated_at = _now()
    try:
        db.commit()
    except IntegrityError:                                    # the id is someone else's, or was made at this very moment
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Try again") from None
    db.refresh(a)
    return a


@router.delete("/activities/{activity_id}", status_code=204)
def delete_activity(activity_id: uuid.UUID, db: Db, user: Me_):
    a = db.scalar(select(Activity).where(Activity.id == activity_id, Activity.user_id == user.id))
    if a is None:
        raise _404("Activity")
    db.delete(a)
    db.commit()
    return Response(status_code=204)


# --- stretching (ADR 0068) ------------------------------------------------------------------
def _stretching(db: Session, user: User) -> StretchingOut:
    plan = db.get(StretchPlan, user.id)
    checks = db.scalars(select(StretchCheck).where(StretchCheck.user_id == user.id).order_by(StretchCheck.measured_on, StretchCheck.goal))
    return StretchingOut(plan=StretchPlanOut.model_validate(plan) if plan else None, checks=[StretchCheckOut.model_validate(c) for c in checks])


def _commit(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError:                                    # two devices at the same moment
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Try again") from None


@router.put("/stretching/plan", response_model=StretchPlanOut)
def put_stretch_plan(body: StretchPlanIn, db: Db, user: Me_):
    row = db.get(StretchPlan, user.id)
    if row is None:
        row = StretchPlan(user_id=user.id)
        db.add(row)
    for field, value in body.model_dump().items():
        setattr(row, field, value)
    row.updated_at = _now()
    _commit(db)
    return row


@router.delete("/stretching/plan", status_code=204)
def delete_stretch_plan(db: Db, user: Me_):
    """What was measured stays."""
    row = db.get(StretchPlan, user.id)
    if row is None:
        raise _404("Stretching plan")
    db.delete(row)
    db.commit()
    return Response(status_code=204)


@router.put("/stretching/checks/{goal}/{measured_on}", response_model=StretchCheckOut)
def put_stretch_check(goal: StretchGoal, measured_on: date, body: StretchCheckIn, db: Db, user: Me_):
    """Makes it or replaces that day's."""
    sides = body.left_cm is not None or body.right_cm is not None
    if goal == "front_split" and (body.cm is not None or not sides):
        raise HTTPException(422, "The front split needs the left side, the right side or both, and nothing else")
    if goal != "front_split" and (body.cm is None or sides):
        raise HTTPException(422, "This goal needs one number of cm, without sides")
    row = db.get(StretchCheck, (user.id, goal, measured_on))
    if row is None:
        limits.make_room(db, user.id, StretchCheck)
        row = StretchCheck(user_id=user.id, goal=goal, measured_on=measured_on)
        db.add(row)
    row.cm, row.left_cm, row.right_cm = body.cm, body.left_cm, body.right_cm
    _commit(db)
    return row


@router.delete("/stretching/checks/{goal}/{measured_on}", status_code=204)
def delete_stretch_check(goal: StretchGoal, measured_on: date, db: Db, user: Me_):
    row = db.get(StretchCheck, (user.id, goal, measured_on))
    if row is None:
        raise _404("Measurement")
    db.delete(row)
    db.commit()
    return Response(status_code=204)


def _get_planned(db: Session, user: User, planned_id: uuid.UUID) -> PlannedWorkout:
    p = db.scalar(select(PlannedWorkout).where(PlannedWorkout.id == planned_id, PlannedWorkout.user_id == user.id))
    if not p:
        raise _404("Planned workout")
    return p


def _apply_planned(db: Session, user: User, p: PlannedWorkout, body: PlannedIn) -> None:
    if body.routine_id is not None:
        _get_routine(db, user, body.routine_id)
    # a planned route is as long as the run it was made for (ADR 0078). Asked before anything of `p` changes
    outdated = (body.kind, body.distance_m, body.run_kind) != ("run", p.distance_m, p.run_kind)
    route = _route_change(db, user, body.route, outdated)
    keeps = body.kind in ("gym", "crossfit") or body.kind == p.kind == "other"    # "other" is a stretching day (ADR 0068), but not a gym day that became yoga
    for field, value in (body.model_dump(exclude={"steps", "weekly_on", "route"}) | route).items():
        setattr(p, field, value)
    if body.weekly_on or not keeps:                           # else it stays: an older app doesn't know it (ADR 0056)
        p.weekly_on = body.weekly_on
    p.title, p.notes = " ".join(body.title.split()), body.notes.strip()
    p.steps = [PlannedRunStep(position=i, **s.model_dump()) for i, s in enumerate(body.steps, 1)]


def _gym_week(db: Session, user: User) -> list[GymDayOut]:
    return [GymDayOut.model_validate(d) for d in db.scalars(select(GymDay).where(GymDay.user_id == user.id).order_by(GymDay.weekday))]


@router.put("/gym-week", response_model=GymWeekOut)
def put_gym_week(body: GymWeekIn, db: Db, user: Me_):
    """All gym days with their routines, new ones too, all or nothing (ADR 0056). What you changed on one date stays."""
    links: dict[int, uuid.UUID | None] = {}
    for day in body.days:
        links[day.weekday] = day.routine_id
        if day.routine_id is not None:
            _get_routine(db, user, day.routine_id)
        elif day.routine is not None:
            links[day.weekday] = day.routine.id
            if db.scalar(select(Routine.id).where(Routine.id == day.routine.id, Routine.user_id == user.id)) is None:   # else it was saved before, by a request whose answer got lost
                limits.make_room(db, user.id, Routine)
                r = Routine(id=day.routine.id, user_id=user.id)
                _apply_routine(db, user, r, day.routine)
                db.add(r)
                _flush(db)
    profile = db.get(TrainingProfile, user.id)
    if profile is None:                                       # only lifting so far, and the app hasn't asked about runs
        profile = TrainingProfile(user_id=user.id, level="lifts")
        db.add(profile)
    profile.gym_days, profile.updated_at = [d.weekday for d in body.days], _now()
    old = {d.weekday: d for d in db.scalars(select(GymDay).where(GymDay.user_id == user.id))}
    for weekday in old.keys() - links.keys():
        db.delete(old[weekday])
    for day in body.days:
        row = old.get(day.weekday)
        if row is None:
            row = GymDay(user_id=user.id, weekday=day.weekday)
            db.add(row)
        row.routine_id, row.source, row.starts_on, row.updated_at = links[day.weekday], day.source, day.starts_on, _now()
    _flush(db)
    db.commit()
    db.refresh(profile)
    return GymWeekOut(profile=ProfileOut.model_validate(profile), gym_week=_gym_week(db, user), routines=list_routines(db, user))


def _flush(db: Session) -> None:
    try:
        db.flush()
    except IntegrityError:                                    # the id is someone else's, or two devices at the same moment
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Try again") from None


@router.get("/planned", response_model=list[PlannedOut])
def list_planned(db: Db, user: Me_, from_: From = None, to: To = None):
    q = select(PlannedWorkout).where(PlannedWorkout.user_id == user.id)
    if from_:
        q = q.where(PlannedWorkout.planned_on >= from_)
    if to:
        q = q.where(PlannedWorkout.planned_on <= to)
    return [PlannedOut.model_validate(p) for p in db.scalars(q.order_by(PlannedWorkout.planned_on, PlannedWorkout.created_at).limit(1000))]


@router.post("/planned", response_model=PlannedOut, status_code=201)
def create_planned(body: PlannedIn, db: Db, user: Me_, response: Response):
    """One that takes the place of a day of the weekly plan is there once: sending it again changes it, with 200 (ADR 0056)."""
    p = None
    if body.weekly_on:
        p = db.scalar(select(PlannedWorkout).where(PlannedWorkout.user_id == user.id, PlannedWorkout.kind == body.kind, PlannedWorkout.weekly_on == body.weekly_on))
    if p is None:
        limits.make_room(db, user.id, PlannedWorkout)
        p = PlannedWorkout(user_id=user.id)
    else:
        response.status_code, p.updated_at = 200, _now()
    _apply_planned(db, user, p, body)
    db.add(p)
    try:
        db.commit()
    except IntegrityError:                                    # the same day from two devices at this very moment
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Try again") from None
    db.refresh(p)
    return p


@router.post("/planned/batch", response_model=list[PlannedOut], status_code=201)
def accept_plan(body: PlannedBatch, db: Db, user: Me_):
    """Saves a proposal the user accepted, all or nothing. Only what Klift or the AI planned before, and is still to
    do, is replaced: what the user planned stays."""
    if body.replace_from:
        db.execute(delete(PlannedWorkout).where(
            PlannedWorkout.user_id == user.id, PlannedWorkout.planned_on >= body.replace_from,
            PlannedWorkout.source != "self", PlannedWorkout.status == "planned", PlannedWorkout.weekly_on.is_(None)).execution_options(synchronize_session=False))
    limits.make_room(db, user.id, PlannedWorkout, len(body.workouts))
    made = []
    for one in body.workouts:
        p = PlannedWorkout(user_id=user.id)
        _apply_planned(db, user, p, one)
        db.add(p)
        made.append(p)
    db.commit()
    # has_route is worked out by the database: read them again in one query, not one each
    db.scalars(select(PlannedWorkout).where(PlannedWorkout.id.in_([p.id for p in made])).execution_options(populate_existing=True)).all()
    return made


@router.put("/planned/{planned_id}", response_model=PlannedOut)
def update_planned(planned_id: uuid.UUID, body: PlannedIn, db: Db, user: Me_):
    p = _get_planned(db, user, planned_id)
    _apply_planned(db, user, p, body)
    p.updated_at = _now()
    _commit(db)                                               # the kind changed, and that date of the weekly plan has a row of it already
    db.refresh(p)
    return p


@router.get("/planned/{planned_id}/route", response_model=RouteOut)
def planned_route(planned_id: uuid.UUID, db: Db, user: Me_):
    route = _get_planned(db, user, planned_id).route
    if route is None:
        raise _404("Route")
    return route


@router.delete("/planned/{planned_id}", status_code=204)
def delete_planned(planned_id: uuid.UUID, db: Db, user: Me_):
    db.delete(_get_planned(db, user, planned_id))
    db.commit()
    return Response(status_code=204)


LEG_DAY_SETS = 4       # as in the check-in of the app: from here on it is more than a light day for the legs
SETS_WITHOUT_PLAN = 3  # a lift without planned sets, and a WOD (ADR 0048)


def _leg_days(db: Session, user: User) -> set[int]:
    """The weekdays whose routine works the legs (ADR 0064): 1 for each working set, half when they only help."""
    def sets(item: RoutineItem) -> float:
        what = db.get(Exercise, item.exercise_id) if item.exercise_id else db.get(Wod, item.wod_id)
        share = 1 if LEGS & set(what.primary_muscles) else 0.5 if LEGS & set(what.secondary_muscles) else 0
        return share * (sum(s.sets for s in item.sets if not s.is_warmup) or SETS_WITHOUT_PLAN)
    days = db.execute(select(GymDay.weekday, Routine).join(Routine, Routine.id == GymDay.routine_id).where(GymDay.user_id == user.id, Routine.user_id == user.id))
    return {weekday for weekday, routine in days if sum(map(sets, routine.items)) >= LEG_DAY_SETS}


def _wishes(db: Session, user: User, start: date) -> tuple[planner.Wishes, GoalCheck]:
    """What the planner needs: the user's answers, and what the log knows better."""
    row = db.get(TrainingProfile, user.id)
    if row is None or row.runs_per_week < 1:
        raise HTTPException(422, "Say first how many times a week you want to run")
    if abs((start - date.today()).days) > 60:
        raise HTTPException(422, "Start the plan within 60 days of today")
    weekly, longest = row.weekly_run_m, row.longest_run_m
    # once the log goes back three weeks, what was really run says more than what was typed in, also when it is nothing
    until = min(start, date.today() + timedelta(days=1))
    first = db.scalar(select(func.min(Run.performed_on)).where(Run.user_id == user.id))
    from_log = first is not None and first <= until - timedelta(days=21)
    if from_log:
        recent = db.execute(select(Run.performed_on, Run.distance_m).where(
            Run.user_id == user.id, Run.performed_on >= until - timedelta(days=28), Run.performed_on < until)).all()
        weeks = [0, 0, 0, 0]
        for day, metres in recent:
            weeks[((until - day).days - 1) // 7] += metres
        # the two biggest weeks: a light week or two says little about what someone is used to (ADR 0036)
        weekly, longest = round(sum(sorted(weeks)[-2:]) / 2), max((m for _, m in recent), default=None)

    fit, paces = run_kinds.fitness_and_paces(db, user.id, until, row.goal, row.goal_time_s)
    is_race = row.goal in pace.RACE_M
    estimate = pace.estimate(fit, row.goal) if fit and is_race else None
    goal_time = row.goal_time_s if is_race else None
    check = GoalCheck(based_on=None if not paces else "goal" if goal_time else "runs", goal_time_s=goal_time, estimate_s=estimate,
                      too_fast=bool(goal_time and estimate and pace.is_too_fast(goal_time, estimate)),
                      weekly_m=weekly or planner.START_WEEK_M, longest_m=longest, from_log=from_log,
                      paces={k: PaceRange(fast_s=v[0], slow_s=v[1]) for k, v in vars(paces).items() if v} if paces else {})
    tired = set(row.crossfit_days) | {d["day"] for d in row.other_days if d["tired_legs"]}
    light = {d["day"] for d in row.other_days if not d["tired_legs"]}
    return planner.Wishes(set(row.gym_days), tired, row.runs_per_week, weekly, longest, row.goal, row.goal_on, paces, light,
                          _leg_days(db, user) & set(row.gym_days)), check


Start = Annotated[date, Query()]


@router.get("/plan/goal", response_model=GoalCheck)
def check_goal(db: Db, user: Me_, start: Start):
    """The paces of the plan from `start` on, what they are based on, and if the goal time fits the recent runs."""
    return _wishes(db, user, start)[1]


@router.get("/plan/runs", response_model=list[PlannedIn])
def propose_runs(db: Db, user: Me_, start: Start):
    """A proposal by fixed rules (app/planner.py). Nothing is saved: the app shows it, and sends what the user accepts
    to /planned/batch. `start` is the user's own day, because the server doesn't know their time zone."""
    def with_pace(x: planner.Run | planner.Step) -> dict:
        fast, slow = x.pace or (None, None)
        return {"pace_fast_s": fast, "pace_slow_s": slow}
    return [PlannedIn(planned_on=r.planned_on, kind="run", title=r.title, notes=r.notes, run_kind=r.run_kind, distance_m=r.distance_m, source="klift", **with_pace(r),
                      steps=[{**{k: v for k, v in vars(s).items() if k != "pace"}, **with_pace(s)} for s in r.steps])
            for r in planner.propose(_wishes(db, user, start)[0], start)]


# --- export -----------------------------------------------------------------------------
@router.get("/export/lifts.csv")
def export_lifts(db: Db, user: Me_):
    q = (select(LiftEntry).where(LiftEntry.user_id == user.id)
         .order_by(LiftEntry.performed_on, LiftEntry.created_at))
    sessions = {s.id: s for s in db.scalars(select(TrainingSession).where(TrainingSession.user_id == user.id))}

    def utc(t: datetime | None) -> str:
        return t.astimezone(timezone.utc).isoformat(timespec="minutes") if t else ""
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["date", "exercise", "set", "weight_kg", "reps", "unit", "rpe", "side", "warmup", "notes",
                "session", "session_start", "session_end"])
    for e in db.scalars(q):
        ses = sessions.get(e.session_id)
        where = [ses.title, utc(ses.started_at), utc(ses.ended_at)] if ses else ["", "", ""]
        for s in e.sets:
            w.writerow([e.performed_on.isoformat(), e.exercise.name, s.position, float(s.weight_kg), s.reps, "s" if e.exercise.timed else "",
                        "" if s.rpe is None else float(s.rpe), s.side or "", "y" if s.is_warmup else "",
                        e.notes if s.position == 1 else "", *where])
    return Response(buf.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="lifts.csv"'})


@router.get("/export/all.json")
def export_all(db: Db, user: Me_, accept_encoding: Annotated[str, Header()] = ""):
    """Everything stored about the user, in one file (ADR 0041). Compressed: Lambda answers with 6 MB at most."""
    body = mydata.export(db, user.id)
    headers = {"Content-Disposition": 'attachment; filename="klift.json"', "Vary": "Accept-Encoding"}
    if "gzip" in accept_encoding:
        body, headers["Content-Encoding"] = gzip.compress(body, 6), "gzip"
    return Response(body, media_type="application/json", headers=headers)


# --- import (ADR 0015) ---------------------------------------------------------------------
MAX_REPORTED_ERRORS = 50
CsvBody = Annotated[bytes, Body(media_type="text/csv",
                                description="CSV in the export's format: date, exercise, weight_kg, reps "
                                            "and optionally set, unit (s for seconds), rpe, side, warmup, notes")]


def _exercise_keys(db: Session, user: User) -> dict[str, Exercise]:
    """How a name in a file finds an exercise: every name first, then every alias, slugified."""
    exs = db.scalars(select(Exercise).where(_visible(Exercise, user))).all()
    keys: dict[str, Exercise] = {}
    for e in exs:
        keys.setdefault(slugify(e.name), e)
    for e in exs:
        for a in e.aliases:
            keys.setdefault(slugify(a), e)
    return keys


def _logged(db: Session, user: User, drafts: list[importer.Draft]) -> Counter:
    """The lifts already in the log on the import's days, as (date, exercise, sets) signatures."""
    ids = {d.ident for d in drafts if isinstance(d.ident, int)}
    if not ids:
        return Counter()
    days = [d.performed_on for d in drafts]
    q = select(LiftEntry).where(LiftEntry.user_id == user.id, LiftEntry.exercise_id.in_(ids),
                                LiftEntry.performed_on.between(min(days), max(days)))
    return Counter((e.performed_on, e.exercise_id,
                    tuple(importer.set_signature(s.weight_kg, s.reps, s.rpe, s.side, s.is_warmup) for s in e.sets))
                   for e in db.scalars(q))


def _errors_text(errors: list[importer.Issue]) -> str:
    e = errors[0]
    where = f"Row {e.row}" + (f", {e.column}" if e.column else "")
    more = f" ({len(errors) - 1} more errors)" if len(errors) > 1 else ""
    return f"{where}: {e.message}{more}. Nothing was imported"


@router.post("/import/lifts.csv", response_model=ImportReport)
def import_lifts(body: CsvBody, db: Db, user: Me_, dry_run: bool = False, create_missing: bool = False):
    """Add lifts from a CSV file, all or nothing. `dry_run=true` checks the file and reports what
    would happen without writing. Lifts already in the log (same date, exercise and sets) are
    skipped. Unknown exercise names are refused unless `create_missing=true`, which makes them
    custom exercises."""
    try:
        rows, errors = importer.parse(body, today=date.today())
    except importer.CsvError as e:
        raise HTTPException(422, e.issue.message) from None
    keys = _exercise_keys(db, user)
    drafts, more = importer.group(rows, lambda r: keys[r.key].id if r.key in keys else ("new", r.key))
    timed = {e.id: e.timed for e in keys.values()}
    for d in drafts:  # 45 seconds must not become 45 reps, or the other way round (ADR 0052)
        for r in d.rows:
            if r.timed is not None and timed.get(d.ident, r.timed) != r.timed:
                more.append(importer.Issue(r.line, "unit", f"Klift counts {d.exercise} in {'reps' if r.timed else 'seconds'}"))
                break
    errors = sorted(errors + more, key=lambda i: i.row)

    logged, new = _logged(db, user, drafts), []
    for d in drafts:
        sig = (d.performed_on, d.ident, d.signature())
        if logged[sig]:
            logged[sig] -= 1  # each lift in the log matches one lift in the file
        else:
            new.append(d)
    missing: dict[str, str] = {}
    for d in new:
        if not isinstance(d.ident, int):
            missing.setdefault(d.key, d.exercise)
    if not errors:  # the preview says it too, before anything is saved
        for model, more in ((LiftEntry, len(new)), (TrainingSession, len({d.session_key for d in new})), (Exercise, len(missing))):
            limits.make_room(db, user.id, model, more)

    report = ImportReport(
        dry_run=dry_run, import_id=None, entries=len(new), sets=sum(len(d.rows) for d in new),
        duplicates=len(drafts) - len(new),
        first_date=min((d.performed_on for d in new), default=None),
        last_date=max((d.performed_on for d in new), default=None),
        exercises=len({d.ident for d in new}), sessions=len({d.session_key for d in new}),
        missing_exercises=list(missing.values()), created_exercises=[],
        errors=[ImportIssue(row=i.row, column=i.column, message=i.message) for i in errors[:MAX_REPORTED_ERRORS]],
        more_errors=max(0, len(errors) - MAX_REPORTED_ERRORS))
    if dry_run:
        return report
    if errors:
        raise HTTPException(422, _errors_text(errors))
    if missing and not create_missing:
        raise HTTPException(422, f"Klift doesn't know {', '.join(missing.values())}. Rename them in the file to "
                                 "Klift's names, or create them as custom exercises. Nothing was imported")
    if not new:
        return report

    import_id = uuid.uuid4()
    created: dict[str, Exercise] = {}
    for key, name in missing.items():
        sided = any(r.side for d in new if d.ident == ("new", key) for r in d.rows)
        created[key] = Exercise(slug=key, name=name, category="Imported", equipment="other", unilateral=sided,
                                timed=any(r.timed for d in new if d.ident == ("new", key) for r in d.rows),
                                aliases=[], primary_muscles=[], secondary_muscles=[], owner_id=user.id,
                                import_id=import_id)
    db.add_all(created.values())
    now = _now()
    sessions: dict[tuple, TrainingSession] = {}
    for d in new:  # each import makes its own sessions (ADR 0016), in file order
        day, title, start, end = d.session_key
        if d.session_key not in sessions:
            at = now + timedelta(microseconds=len(sessions))
            sessions[d.session_key] = TrainingSession(
                user_id=user.id, performed_on=day, title=title, notes="", started_at=start, ended_at=end,
                import_id=import_id, created_at=at, updated_at=at)
    db.add_all(sessions.values())
    db.flush()  # ids for the new exercises and sessions
    for i, d in enumerate(new):
        at = now + timedelta(microseconds=i)  # keeps the file's order within a day (lists sort by created_at)
        entry = LiftEntry(user_id=user.id, performed_on=d.performed_on, notes=d.notes, import_id=import_id,
                          session_id=sessions[d.session_key].id,
                          exercise_id=d.ident if isinstance(d.ident, int) else created[d.key].id,
                          created_at=at, updated_at=at)
        entry.sets = [LiftSet(position=i, weight_kg=r.weight_kg, reps=r.reps, rpe=r.rpe, side=r.side,
                              is_warmup=r.is_warmup) for i, r in enumerate(d.rows, start=1)]
        db.add(entry)
    db.commit()
    report.import_id = import_id
    report.created_exercises = [e.name for e in created.values()]
    return report


@router.delete("/imports/{import_id}", status_code=204)
def undo_import(import_id: uuid.UUID, db: Db, user: Me_):
    """Delete every lift an import added, edited since or not, the custom exercises it created
    unless other lifts or a routine use them now, and the sessions it made or emptied (ADR 0016)."""
    held = db.execute(delete(LiftEntry).where(LiftEntry.user_id == user.id, LiftEntry.import_id == import_id)
                      .returning(LiftEntry.session_id).execution_options(synchronize_session=False)).scalars().all()
    if not held:
        raise _404("Import")
    db.execute(delete(TrainingSession).where(
        TrainingSession.user_id == user.id,
        or_(TrainingSession.import_id == import_id, TrainingSession.id.in_({h for h in held if h})),
        ~exists().where(LiftEntry.session_id == TrainingSession.id),
        ~exists().where(WodResult.session_id == TrainingSession.id)).execution_options(synchronize_session=False))
    db.execute(delete(Exercise).where(Exercise.owner_id == user.id, Exercise.import_id == import_id,
                                      ~exists().where(LiftEntry.exercise_id == Exercise.id),
                                      ~exists().where(RoutineItem.exercise_id == Exercise.id))
               .execution_options(synchronize_session=False))
    db.commit()
    return Response(status_code=204)

# 0024. Keep routines on the server; starting one copies it into the session's plan

- **Status:** Accepted
- **Date:** 2026-12-21
- **Related:** issue #37, ADR 0004 (migrations), ADR 0016 (sessions), ADR 0021 (suggested sets and plans),
  ADR 0023 (copy of the log)

## Context

People want to write a session beforehand and start it at the gym. Repeat (ADR 0021) already lists
the lifts of an old session as a plan, but that plan needs a session that was already done, has no
sets of its own and lives in one browser. A routine is often written on a computer and started on a
phone. ADR 0021 said planned sets would need their own tables and that its rule should carry over:
a plan is not training until it is done.

## Decision

**Own tables.** `routines` → `routine_items` (one exercise or one named WOD, in order) →
`routine_sets` ("3 sets of 5 at 100 kg" is one row). Routines are never stored as sessions or lifts,
so records, muscle work, history and the CSV export can't count something planned.

**Weights are optional.** A line without a weight takes it from the last time that lift was logged:
first working set from first working set, and so on, and past the end from the last one. Warm-ups
follow warm-ups. A lift without lines uses the sets from last time. The app never works out a weight
from a percentage or adds to it.

**Starting copies.** Start makes a normal session with the routine's name. Its items go into the
plan in `localStorage` (`klift.plan`), and the sets are suggestions: only ticked or typed ones are
saved (ADR 0021). A planned set with no weight to follow can't be saved until the weight is filled
in, for equipment that has one. Sessions don't point to the routine, so changing or deleting it never
changes a started or logged session.

**No silent gaps.** An exercise that a routine uses can't be deleted (409), and undoing the CSV
import that made it keeps it. The foreign keys have no cascade.

**Whole routine at once.** `PUT /routines/{id}` replaces the name and all items. The last save wins.
A routine being written is a draft in `localStorage`, for one user, until it is saved or cancelled.
`/bootstrap` returns the routines, so the first screen still needs one call.

## Alternatives

- **Keep routines in the browser, like the plan.** No migration, but a routine written on a
  computer would not be on the phone, and clearing the browser would lose it.
- **Store a routine as a session with a "planned" mark.** Less code, but every query for records,
  muscles, history and export would have to leave it out. One miss puts lifts in the log that
  never happened.
- **One JSON column.** One table instead of three, but the database could not stop an exercise in use from
  being deleted.
- **Link sessions to their routine.** It would allow "how did this routine go over time". Nothing
  needs it yet, and it can be added later.

## Consequences

- A started session's plan stays on the device that started it. On another device the session is
  there, without its plan.
- "Last done" on the first screen is found by name: rename the routine or the session and it is gone.
- Two devices editing the same routine: the last save replaces the other.
- No weeks, percentages or automatic progress. Those are training programmes and a new decision.
- Migration 006 only adds tables, so the previous app version keeps working (ADR 0004). No new AWS
  resource and no extra cost.

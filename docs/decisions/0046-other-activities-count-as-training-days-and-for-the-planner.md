# 0046. Know more kinds of training than lifting, WODs and running

- **Status:** Accepted
- **Date:** 2026-12-24
- **Related:** #108. Builds on [0033](0033-hybrid-training-runs-schedule-and-a-rule-planner.md) (runs, schedule, planner), [0004](0004-deploy-order-migrate-before-rollout.md)
  (migrations only add), [0026](0026-iphone-app-in-swiftui.md) (installed apps lag behind), [0039](0039-row-level-security.md), [0040](0040-ceiling-per-account.md), [0041](0041-export-everything-delete-everything.md)

## Context

The app asks on which days you go to the gym and do WODs, and plans runs around them. Someone who does Pilates, yoga or functional fitness can't say so. Klift
then puts the long run on the day after functional fitness, and the calendar shows a rest day where there was a class.

## Decision

**A list of activities:** lifting, WODs, functional fitness, Pilates, yoga, cycling, swimming, and something else with a name. The owner chose it.

**For the planner there are three kinds of day.** It doesn't need to know what an activity is, only what it does to a run:

| Kind | Activities | For the runs |
|---|---|---|
| Tired legs | WODs, functional fitness | The rules WOD days had: long and hard runs stay away, also the day before and after if they can |
| Lifting | Lifting | As before |
| Light | Pilates, yoga, swimming | Any run fits. A free day goes first, but a light Saturday goes before a free Wednesday for the long run |
| Asked | Cycling, something else | The user says if their legs are tired after it |

Without the new activities every plan is the same as before.

**Logged activities have their own table.** An activity has a day, a kind, and if the user wants a duration, how hard it was and notes. It makes a trained day. It
counts for nothing else: no records, no muscles, and no kilometres, also not the running in functional fitness.

**The app makes the id** and `PUT /activities/{id}` makes or replaces it. Sending it again after a lost answer can't make a second one.

**`gym_days` and `crossfit_days` stay, and the rest is in `other_days`** (JSON in `training_profiles`). An installed app that doesn't know `other_days` doesn't send
it, and then it stays as it is.

## Options considered

| Option | For | Against |
|---|---|---|
| **Own table for activities** | Like runs; row security, limit, export and delete follow by themselves | One more table |
| As a session with a title | No new table | A session is made of lifts and WODs; an empty one with a name says nothing |
| As a planned workout marked done | It exists already | A plan is never training (0033) |
| One list of days with every activity, gym and WODs too | One place | An older app would save gym days without the others and wipe them |
| **`other_days` as JSON** | One value, always read and written as a whole; checked by the API | The database only checks that it is a list |
| Every activity its own rule in the planner | More precise | Numbers nobody can defend; three kinds are enough to place a run |

## Consequences

- The planner still knows no difference between a hard and an easy WOD class.
- Functional fitness and tired cycling days count for the limit of three hard days, above which there is no hard run in a week.
- The privacy notice (0043) names what Klift stores. It should name these activities too.
- The web app doesn't show any of this yet, like runs.
- Migration 011 only adds. No new AWS resource and no extra cost.

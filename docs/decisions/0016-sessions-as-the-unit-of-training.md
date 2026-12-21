# 0016. Make the training session the unit of the log; Details shows real 1RM and 3RM

- **Status:** Accepted
- **Date:** 2026-12-21
- **Related:** issue [#12](https://github.com/jmmn96/klift/issues/12), branch `sessions`, ADR 0004, 0005, 0015

## Context

Klift logged one lift at a time: a date, an exercise and its sets. People train in sessions: you
start one, do several lifts (and in a CrossFit class, a WOD), and finish. The log should follow
that, show how long a session took, and let you look back at a whole session.

While training you also want to see, for the lift in front of you, what you did last time and
your best real numbers: the heaviest single and the heaviest triple.

The data so far: lift entries and WOD results each carry a date and nothing that groups them.
Imports from Hevy (ADR 0015) came with workout names and start and end times that Klift dropped.

## Decision

**Data.** A new table `sessions`: date, title, notes, optional `started_at` and `ended_at`, and
`import_id` for sessions made by a CSV import. `lift_entries` and `wod_results` get a nullable
`session_id` (`ON DELETE CASCADE`). They keep `performed_on`, which the API keeps equal to the
session's date, so records, the muscle map and the export need no change. The migration only
adds (ADR 0004).

**Every lift and WOD result belongs to a session.** After the SQL migrations, every migrate run
also runs an idempotent repair: it creates one session per (user, date) that has rows but no
session, and attaches every row without a session to the latest session of its day. This
backfills existing data and catches rows the previous app version writes during a deploy.
The lift and WOD endpoints accept `session_id`; without it they use the latest session that
day, or create one. Older clients keep working.

**Session life cycle.** Start saves `started_at`; Finish saves `ended_at`; both can be edited.
Past sessions can be added without times. Deleting a session deletes its lifts and WODs.
Changing its date moves them.

**Details rule (a product rule).** For a lift, Details shows the sets from the last earlier time
you did the exercise, and your 1RM and 3RM: the heaviest working set done for **at least** 1 and
3 reps, with the set and date it came from. Warm-ups are ignored and no formula is used, so ADR
0005 still holds. The Records table keeps its exact-rep-count rows.

**CSV.** Import and export gain optional `session`, `session_start` and `session_end` columns.
Times are ISO 8601 with a UTC offset; a time without one is an error, because the server can't
know the file's timezone. Without these columns, an import makes one session per date. Each
import makes its own sessions; undoing it also removes sessions it leaves empty.

**App.** A Session tab replaces the Lift tab (old `#lift` links open it). Start and Finish use the
phone's clock; the open session is kept in the browser and reopened after a reload. Details
computes the 1RM and 3RM in the browser from `GET /exercises/{id}/records`, so the API needs no
new endpoint for it.

## Options considered

| Option | For | Against |
|---|---|---|
| `sessions` table, rows keep their date (chosen) | Records, muscle map and export unchanged; old clients keep working | The date is stored twice; the API must keep it in step |
| Group by date only, no table | No schema change | No titles, times or two sessions on one day |
| Make `session_id` NOT NULL | The database enforces it | Breaks the previous app version during deploy; a migration that changes rows, not just adds |
| Sessions for lifts only | Smaller change | A class (strength + WOD) splits across two places |
| 1RM/3RM from exact rep counts | Same as the Records table | 100 kg × 5 wouldn't count as a 3RM of 100 kg, though you lifted it 3 times and more |
| Estimated 1RM | One number | Rejected by ADR 0005 |
| CSV times without offset, read in the server's zone | Easier to type | Wrong by an hour or more depending on season and place |

## Consequences

- Every write path must keep `performed_on` equal to the session's date. Tests check the date move.
- History is grouped by session, not by day. Two sessions on one day are fine.
- A session nobody finishes stays open; the app shows it as unfinished and offers Finish.
- The repair runs on every deploy. It is cheap (indexed, usually touches no rows); if it ever
  becomes slow, run it once and drop it.
- `session_id` could become NOT NULL later in a separate change, once no old client remains.

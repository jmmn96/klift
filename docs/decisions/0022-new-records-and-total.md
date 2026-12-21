# 0022. What counts as a new record; the total is best snatch plus best clean & jerk

- **Status:** Accepted
- **Date:** 2026-12-21
- **Related:** issues #26 and #28, ADR 0005 (real rep maxes only)

## Context

Klift now celebrates a new record and opens Records with the snatch, the clean & jerk and their
total. Both need fixed rules. They also need the whole log: `/bootstrap` returns only the latest
2000 lifts, so a best worked out from those alone could be wrong for someone with a long or
imported history.

## Decision

**New record.** A working set is a record when it is heavier than every earlier working set of
the same exercise with at least as many reps. 100 kg × 1 after 95 kg × 3 is a record. 90 kg × 1
is not. Warm-ups never count. With nothing earlier to beat there is no record, so the first time
an exercise is logged is not celebrated. For unweighted sets, more reps than ever before is the
record. A WOD result is a new best when it beats the best result of the same named WOD and scale.

**Total.** The heaviest real snatch plus the heaviest real clean & jerk, whenever each was
lifted. It is not shown until both exist. There are no estimates and no bodyweight formulas.

**Data.** `/bootstrap` also returns `bests`: for each exercise, the heaviest working set per rep
count over the whole log, by the same rules as `/exercises/{id}/records`. After a new lift the
page updates them itself. After an edit or a delete it asks the server, because a best can go down.

**Sharing.** The image of a record is drawn on the device and holds only the lift, the numbers and
the date. It leaves the device only through the phone's own share sheet or a download.

## Options considered

| Option | For | Against |
|---|---|---|
| At least as many reps (chosen) | The same rule as 1RM and 3RM in Details | A first heavy set of ten is not celebrated if ten reps were never done before |
| Exactly the same reps | Easy to explain | 90 × 1 would be a "record" after 95 × 3 |
| Competition total (both lifts on one day) | How a meet scores | Most training days don't have both; can be added later as its own number |
| Work out bests from the loaded lifts | No API change | Wrong beyond 2000 lifts |

## Consequences

- The first load runs two more queries, both over the user's own lifts.
- Correcting a typo upwards in an old lift can show the record screen. That is accepted: it is
  then the heaviest set in the log.

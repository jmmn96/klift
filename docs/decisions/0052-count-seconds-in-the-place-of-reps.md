# 0052. Count seconds in the place of reps, and let the exercise say so

- **Status:** Accepted
- **Date:** 2026-12-26
- **Related:** issue #143, klift-ios #71. ADR [0005](0005-records-actual-rep-maxes.md) and [0022](0022-new-records-and-total.md) (records), [0015](0015-csv-import-of-lifts.md) (CSV),
  [0026](0026-iphone-app-in-swiftui.md) (installed apps lag behind), [0047](0047-routines-made-by-fixed-rules.md) and [0050](0050-several-routines-for-the-same-answers.md) (made routines)

## Context

A plank, a wall sit or a dead hang is done for time. Klift only knows reps, so people could not log them, and a made routine for the core had no plank. The owner asked for
seconds on 25 December 2026. Installed apps read `reps` of every set as a number that must be there: without it they can't open the log at all.

## Decision

**The exercise says how it is counted.** `exercises.timed` is true for the plank, and for your own exercises when you say so. The number stays in `reps`: 45 there means 45 seconds.

**It can't change later.** Your own exercise gets it when you make it, and a built-in one never changes: sets in the log would suddenly mean something else.

**Records follow by themselves.** The longest hold is the record, and with weight the heaviest for at least as long: the rules of ADR 0022, with seconds. There is no 1RM, no table of
percentages and no weight × seconds.

**A weight follows last time** when that hold was no more than 10 seconds shorter, as with 2 reps (ADR 0047).

**The CSV has a column `unit`,** with `s` for seconds. The import refuses a file that says reps for an exercise in seconds, or the other way round.

**Made routines** get the plank from a list of its own (`timed` of a group), 3 × 30 s. Older apps don't read it, or they would say 30 reps.

## Options considered

| Option | For | Against |
|---|---|---|
| **The exercise says it, the number stays in `reps`** | Older apps keep working; records, routines, import and suggestions work as they are | The name `reps` is not always true |
| A column `seconds` next to `reps` | Clear names | `reps` would have to be empty, and installed apps can't open such a log; every rule twice |
| Every set says its unit | One exercise could have both | Nothing to compare: is 45 s more than 12 reps? |
| Minutes and seconds | Nicer for long holds | Two fields to type at the gym. A hold is seldom longer than two minutes |

## Consequences

- An app from before shows "45 reps" for a plank. It saves the right number.
- A set is 1000 seconds at most, about 16 minutes.
- Farmer carry, and others that are sometimes done for time, stay in reps.
- Klift doesn't count the seconds down yet. The timer does, by hand.
- Migration 014 only adds a column. No new AWS resource and no extra cost.

# 0044. On the iPhone, show how a real record moved, and the work next to it

- **Status:** Accepted
- **Date:** 2026-12-24
- **Related:** [klift-ios #41](https://github.com/jmmn96/klift-ios/issues/41) (step 4 of [0037](0037-iphone-four-tabs-planned-first-one-meaning-for-red.md)),
  [0005](0005-records-actual-rep-maxes.md) (real records, no estimates), [0022](0022-new-records-and-total.md)

## Context

The new Progress screen answers "am I getting better?" for each lift in a few words. The prototype compared the heaviest set of ten weeks ago with
the heaviest set now. That number moves when only the reps change: 100 kg × 5 and later 110 kg × 1 gives "+10 kg".

Weight × reps, added up, was the other idea. It is easy to understand, but it measures work: 5 × 5 at 90 kg is 2,250 kg and 3 × 5 at 100 kg
is 1,500 kg, while five singles at 120 kg are 600 kg. For Olympic lifts, with few reps, a better week often has less of it.

## Decision

- **Progress shows how the real record moved in ten weeks.** The heaviest working set of all counts, with its reps. It is compared with the best
  weight for at least that many reps ten weeks ago. Without weight the reps are compared. With nothing to compare there is no number.
- **The screen of a lift also shows "Work per week":** weight × reps of its working sets, for each of the last ten times seven days, and the last five
  weeks next to the five before. Warm-ups don't count. The screen says that it is how much you did, not how strong you are.
- Work is never called a record, and a record is never estimated.
- The ten weeks of work end today, so each has seven days. Kilometres run go by calendar week, as in the Calendar.

## Options considered

| Option | For | Against |
|---|---|---|
| **Real record now and ten weeks ago, at its reps** | Fair between sets of different reps; follows 0005 and 0022 | Stands still for weeks when training goes well |
| Heaviest set then and now | Moves more often | Moves when only the reps change |
| Weight × reps as the main number | Moves every week; simple | More sets look like progress; heavy singles look like less |
| **Weight × reps on the lift's own screen** | Shows the work behind a record | A second number to explain |
| Estimated one-rep max | Compares sets of different reps in one number | An estimate, which 0005 rules out |

## Consequences

- A lift done for the first time less than ten weeks ago shows its date, not a gain.
- The phone has the last 2,000 lifts. That is 28 a day for ten weeks, so the lift to compare with is there.
- Dumbbell weight counts as it is logged, per hand, so work can be compared within a lift, not between lifts.
- The web app does not have this. If it gets it, `Progress.swift` in klift-ios has the rules and the tests.

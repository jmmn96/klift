# 0074. Predict race times from the runs in the log, and ask how hard a run was and how it felt

- **Status:** Proposed
- **Date:** 2027-01-01
- **Related:** [#189](https://github.com/jmmn96/klift/issues/189), [klift-ios #143](https://github.com/jmmn96/klift-ios/issues/143). Builds on [0035](0035-training-paces-from-a-goal-time-or-real-runs.md) (paces and the estimate) and
  [0055](0055-the-kind-of-a-run-from-a-watch-comes-from-its-pace.md) (the kind of a run from a watch); [0005](0005-records-actual-rep-maxes.md) (records are real),
  [0043](0043-privacy-notice-and-consent-before-storing.md) (privacy notice), [0004](0004-deploy-order-migrate-before-rollout.md) (migrations only add)

## Context

The server already estimates one race time, for the goal, and only the run planner shows it. The owner wants to see what race times their runs point to, and how that
compares with the time and pace they chose.

The owner thought this needs a connection with Garmin. It doesn't: Garmin Connect writes runs to Apple Health, and the iPhone app reads the day, the distance and the time
there. The equations of 0035 need nothing else. Tried on 1 January 2027 on a real log without a race in it, the half marathon, 10 km and marathon were within 3% of what the
runner's watch predicted, and 5 km within 6%. That is another estimate, not a race, so it says that the two agree, not that they are right.

The weak spot is which runs are read as easy. Klift guesses that from the pace, and someone who runs easy runs too hard looks fitter than they are (0035).

## Decision

**`GET /runs/predictions?on=`** gives a time, a pace and a range for 5 km, 10 km, half and marathon, from the six weeks up to that day, with the equations and rules of 0035: the
best race, else the middle one of at least three easy runs. With fewer it gives nothing. It compares the goal time with the prediction: `ahead`, `close` (up to 5% faster than
predicted) or `too_fast`, the same line as `/plan/goal`. It also gives the prediction of each of the last twelve weeks. Nothing is stored.

**A range, not only a time.** 3% each way from a race, 6% from easy runs. It is an estimate and never a record (0005).

**How hard a run was goes before what it is called.** An easy or long run with RPE 7 or more isn't read as easy. A tempo run with RPE 4 or less is. A run that felt weak or very weak
is left out when there are at least three others. This holds for the paces of a plan too, because they use the same function.

**Klift asks.** `runs.feel` (migration 020) is 1 (very weak) to 5 (very strong). The iPhone app asks about the newest run from a watch, for three days, on Today and on the Run tab. The
question can be closed, and a run typed in by hand has both in its form.

**A marathon predicts itself.** 0035 adds 5% to a marathon estimate. A marathon that was run is now read with the same 5% taken off, or someone with a 3:50 marathon would get 4:01.

## Options considered

| Option | For | Against |
|---|---|---|
| **The runs from Apple Health** | Works today, for every watch, nothing to ask from anyone | One distance and one time a run: no laps, no heart rate yet |
| A connection with Garmin | Laps and heart rate | Needs Garmin's approval and a Lambda with internet access; only for Garmin; the same predictions |
| Show the prediction of the watch | No rules of our own | Apple Health doesn't have it, and Klift couldn't say what it is based on |
| **On the server** | One place for the equations; the plan and the prediction agree | Needs a connection |
| On the phone | Works without a connection | The equations in two languages, to keep the same |
| **RPE and feel change which runs count** | Simple to explain and to test | 7, 4 and "weak" are a judgement |
| RPE as a number in the equations | Uses more of it | No published table to test it against |

## Consequences

- Without answers the prediction is what it was: the questions only make it better.
- A plan without a goal time can get other paces once runs have an RPE. A plan that is accepted doesn't change.
- 3%, 6%, RPE 7 and RPE 4 are a judgement. Compare them with real races when there are some.
- Distances beyond what someone trains for look too good. The app says so.
- How a run felt is new personal data. The privacy notice names it; it is in the export and goes with the account.
- The question comes when the app opens, not when the run ends: for that the app would have to read Apple Health in the background.
- An installed app that doesn't know `feel` doesn't send it, and then it stays.
- No new AWS resource and no extra cost.

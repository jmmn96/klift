# 0063. Plan hard runs away from leg days, and lift first on a day with an easy run

- **Status:** Accepted
- **Date:** 2026-12-29
- **Related:** issue #173, klift-ios #103. Builds on [0033](0033-hybrid-training-runs-schedule-and-a-rule-planner.md) (the planner), [0037](0037-iphone-four-tabs-planned-first-one-meaning-for-red.md)
  (Today) and [0056](0056-gym-days-repeat-every-week.md) (gym days)

## Context

The run planner knew on which weekdays someone lifts, not what. A day for the chest and a day of squats were the same to it. The gym week already keeps leg days away
from long and hard runs (ADR 0056), but the runs never looked back. And on a day with both, the run came first on Today, only because of how the list is made.

What we read on that day:

- [Silva 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9385928/), a review of 19 studies with male runners: after lifting, running until exhaustion was shorter in 3 of the 4
  studies that measured it. Most measured 6 hours later, one of them 24 hours too. Easy (submaximal) running didn't change.
- [Eddens 2018](https://pmc.ncbi.nlm.nih.gov/articles/PMC5752732/), 10 studies, 245 people, both parts within 15 minutes: lifting first gave 6.9 percentage points more leg strength (1.96 to 11.87).
  Muscle size, endurance and body fat were the same. Most people in them were untrained.
- [Schumann 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC8891239/), 37 studies for maximal strength and 15 for muscle size: running or cycling next to lifting took nothing from either. Explosive strength grew less, mostly with both in one session.

## Decision

**A leg day is a gym weekday whose routine has at least 4 working sets for the legs.** A set counts 1, half when the legs only help; warm-ups don't count, and a WOD or a
lift without planned sets is 3. From 4 sets on the check-in also stops calling it light (ADR 0038). The rule is the same on the server (`_leg_days`) and on the phone (`Log.isForLegs`).

**The planner keeps hard runs away from it** (`leg_days` in `app/planner.py`): the leg day itself is worst, then the day after, and a gym day with other lifting is better than both. The long
run keeps away too, but less: a free day at the weekend counts for more. Easy runs don't look at it. It changes the days of the runs, never their distance.

**On a day with both, the iPhone app shows the legs before an easy run.** A long run, a hard run or a race stays first: there the run matters most.
It is only an order. You start what you like, and nothing on the screen explains it.

## Options considered

| Option | For | Against |
|---|---|---|
| **Costs in the planner, by what the routine has** | Nothing to fill in, and someone with full body days still gets a plan | A gym day without a routine is unknown |
| Never a hard run after a leg day | Clear | No place left for someone with three full body days |
| Ask which days are leg days | Works without routines | One more question, and wrong as soon as a routine changes |
| At least 6 hours between the two | Often advised | A plan has no time of day, and we could not read the study it comes from |
| A warning on a day with both | Says why | The effect is small, and people would skip training for it |

## Consequences

- The 4 sets, the costs, and that a hard run goes before the legs are judgements. The day after rests on one small study.
- Without routines on the gym days, or without leg days, every plan stays exactly as it was.
- A plan that was accepted doesn't move when the gym week changes. Planning the runs again does it.
- One date with another routine (`weekly_on`) isn't looked at, and neither is a leg day when the check-in moves a run.
- No migration, no change to the API, no cost.

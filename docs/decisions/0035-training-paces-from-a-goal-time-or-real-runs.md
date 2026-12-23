# 0035. Give planned runs a pace, from a goal time or from real runs

- **Status:** Accepted
- **Date:** 2026-12-23
- **Related:** issue #82; adds to ADR 0033 (the planner) and 0034 (the weekly ceiling); ADR 0004, 0005, 0026

## Context

The planner used distances and days only. The owner tried it with 14 real runs and found it not personal: no pace, no goal time, and a
long run that went from 16 to 17.5 km in a week.

What we found on 2026-12-23:

- Daniels and Gilbert's equations turn a race time into one number for fitness. They give back
  [Daniels' published race table](https://www.coacheseducation.com/endur/jack-daniels-nov-00.php) to within 0.1. His table of
  training paces fits fixed shares of that fitness: easy 70%, tempo 88%, intervals 97%.
- An easy run read as if it were a race makes a runner look 20–25% less fit.
- A formula of this kind (Riegel's) predicted races well up to the half marathon in 2,303 recreational runners, but was at least 10
  minutes too fast for half of the marathon runners ([PMC5000509](https://pmc.ncbi.nlm.nih.gov/articles/PMC5000509)).

## Decision

**Where paces come from** (`app/pace.py`, pure functions). From the goal time, if there is a race and a goal time. Else from the runs of
the last six weeks: a race counts as a race; else the middle one of at least three easy or long runs, read as easy. Else the plan has
no paces and is as before. Easy is a range, 66–74%.

**The goal is checked, never refused.** `GET /plan/goal` gives the paces, what they are based on, and an estimate for the race from the
recent runs. A goal more than 5% faster than the estimate is `too_fast`. For a marathon 5% is added to the estimate. It is an estimate for
planning: it is never shown as a record or a best (ADR 0005).

**Race pace in the plan.** With a race and paces, the hard run takes turns: tempo, intervals, race pace. Before a half or full marathon
every second long run ends at race pace, about a fifth of it. Not in a lighter week, not in the weeks before the race, never in the same
week as the race-pace run, and not when there are too many CrossFit days for a hard run.

**The long run grows by 7% at most from 10 km on**, and by 10% under it. This narrows the 10% of ADR 0033. The owner chose it.

**A pace is a range** in seconds per kilometre, `pace_fast_s` and `pace_slow_s`, on a planned run and on its steps. A run with steps has it
in the steps. Migration 008 only adds the columns.

## Alternatives

- **Only from real runs.** Safest, but it ignores what the runner is training for.
- **Only from the goal time.** Simple, but a goal that is too fast makes every run too fast, without a warning.
- **Heart rate instead of pace.** Better on hills and in heat, but it needs a maximum heart rate, and Klift doesn't read heart rate from
  Apple Health.
- **An AI that sets paces.** The equations are free, always the same, and can be tested against a table.

## Consequences

- Someone who runs their easy runs too hard looks fitter than they are. Klift can't see this without heart rate.
- Runs from Apple Health come in as easy. A race among them must be marked as a race to count as one.
- 5%, the fifth of the long run and the length of the race-pace runs are a judgement, not research.
- The first runs of a plan are as fast as the goal asks, not as the runner is now. For a goal within 5% that is close.
- Older apps ignore the new fields. When one changes a planned run, its pace is lost.
- No new AWS resource and no extra cost.

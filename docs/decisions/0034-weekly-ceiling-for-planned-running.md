# 0034. Give planned running a weekly ceiling by goal and number of runs

- **Status:** Accepted
- **Date:** 2026-12-23
- **Related:** issue #80; adds to ADR 0033 (the planner and its other rules)

## Context

The planner (ADR 0033) lets a week grow by 10% at most, but only the long run had a ceiling. Over a long plan the week kept
growing: from 60 km a week, twelve weeks to a half marathon went past 100 km. These runs come on top of lifting and CrossFit.

The research gives no clear maximum, and it disagrees with itself:

- Older studies, as cited in Rasmussen et al. 2013 ([PMC3625790](https://pmc.ncbi.nlm.nih.gov/articles/PMC3625790)), link more
  than 64 km a week to more injuries in men who run regularly.
- That study itself, 662 marathon runners, found no higher risk above 60 km a week, but twice the risk under 30 km.
- Fokkema et al. 2020 ([PMC7496388](https://pmc.ncbi.nlm.nih.gov/articles/PMC7496388)), 997 half and full marathon runners, found
  no link between weekly distance and injuries. Few of them ran over 65 km.

Published plans don't explain how they set the maximum, but it follows the race and the number of runs. Peak weeks without the
race, in [Hal Higdon's plans](https://www.halhigdon.com/training-programs/), read on 2026-12-23:

| Goal | 3 runs | 4 runs | 5 runs |
|---|---|---|---|
| 5 km | 13 km | | about 30 km |
| 10 km | 17 km | | 34 km and a tempo run |
| half marathon | | 37 km | 55 km |
| marathon | 60 km | 64 km | 71 km |

The owner trains for a half marathon with 3 runs and about 30 km a week. In these plans the long run is 37–54% of the peak week
with 3 runs.

## Decision

The most a planned week can be, by the number of runs the user asked for:

| Goal | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| none, fitness, 5 km | 5 | 10 | 15 | 22 | 30 | 35 km |
| 10 km | 6.5 | 13 | 20 | 30 | 40 | 45 km |
| half marathon | 10 | 20 | 30 | 40 | 55 | 60 km |
| marathon | 20 | 40 | 60 | 65 | 65 | 65 km |

Someone who already runs more is kept at what they run now: never cut, never grown. The race comes on top.

With three runs the long run can be 60% of the week, so 18 km in a week of 30. It stays 45% with more runs and 55% with two. The
10% limit on its growth (ADR 0033) still holds.

The numbers are in `WEEK_M` in `app/planner.py`. They are fitted to the plans above and the owner's own week, and are a judgement:
no study gives them.

## Alternatives

- **One ceiling for each goal, 40 to 65 km.** The first version of this change. It allowed 60 km for a half marathon on three runs,
  twice what the owner runs.
- **65 km for everyone.** One number, but a lot for someone who trains for 5 km and lifts.
- **Let the user set it.** Fits everyone, but it is one more question and a new column, and still needs a default. It can be added later.
- **No ceiling.** Follows the newer studies most closely, but the plan has no end to its growth, and it doesn't know how tired the
  gym makes you.

## Consequences

- A runner with a high weekly distance gets a plan that keeps it, not one that builds it.
- A long run of 60% is a higher share than in the plans we read. The other two runs are then short.
- These numbers are easy to change in one place. Better research, or users who say they don't fit, is a reason to.
- No change to the API, the database or the infrastructure.

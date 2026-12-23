# 0034. Give planned running a weekly ceiling for each goal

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
- We found no numbers for 5 or 10 km goals.

## Decision

A planned week is at most:

| Goal | Ceiling |
|---|---|
| none, fitness, 5 km | 40 km |
| 10 km | 50 km |
| half marathon | 60 km |
| marathon | 65 km |

Someone who already runs more is kept at what they run now: never cut, never grown. The race comes on top. The numbers are in
`WEEK_M` in `app/planner.py`. The 65 is close to the 64 km in the older studies. The others are a judgement, not research:
shorter races need less, and the gym takes its share.

## Alternatives

- **65 km for everyone.** One number, but a lot for someone who trains for 5 km and lifts.
- **Ask the user.** Fits everyone, but it is one more question, a new column, and still needs a default.
- **No ceiling.** Follows the newer studies most closely, but the plan has no end to its growth, and it doesn't know how tired the
  gym makes you.

## Consequences

- A runner with a high weekly distance gets a plan that keeps it, not one that builds it.
- These numbers are easy to change in one place. Better research, or users who say they are too low, is a reason to.
- No change to the API, the database or the infrastructure.

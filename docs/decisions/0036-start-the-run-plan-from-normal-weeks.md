# 0036. Start the run plan from the two biggest of the last four weeks

- **Status:** Accepted
- **Date:** 2026-12-23
- **Related:** issue #84; replaces the four-week average in ADR 0033

## Context

Once the log goes back three weeks, the planner starts from real runs instead of the profile (ADR 0033). It took the average of the last
four weeks. The owner had run 16 km and normally runs about 30 km a week, but light weeks brought the average to about 18 km. The long run
is at most 60% of a week (ADR 0034), so the plan started with a long run of 11 km.

## Decision

The plan starts from the average of the two biggest of the last four weeks, each seven days up to the start of the plan. The rule that the
log counts after three weeks stays. The longest run is still the longest of those four weeks.

`GET /plan/goal` returns what the plan starts from (`weekly_m`, `longest_m`, `from_log`), so an app can show it.

## Alternatives

- **The four-week average.** The most careful, but one missed week lowers a plan by a quarter.
- **The number in the profile always wins.** The runner knows best, but the number gets old and nobody updates it.
- **Start the long run near the longest run.** Fits this case, but most of the week would then be in one run.
- **The single biggest week.** One unusual week would set the plan.

## Consequences

- One or two light weeks, or runs that were not logged, no longer pull the plan down.
- After a break the plan starts lower: runs in only one of the four weeks count for half, and none means 5 km a week, as before.
- Someone who cut down two weeks ago because of an injury still gets a plan near their old distance. Klift can't see that; they can change
  the plan before accepting it.
- No migration, no new AWS resource and no extra cost.

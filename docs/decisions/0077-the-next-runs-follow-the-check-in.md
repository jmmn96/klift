# 0077. On the iPhone, let the next runs follow when the check-in shortens or skips today's run

- **Status:** Accepted
- **Date:** 2027-01-02
- **Related:** klift-ios #153. Changes one rule of [0038](0038-check-in-rules-decide-on-device-model-reads.md) ("Only today's run changes"). Builds on
  [0033](0033-hybrid-training-runs-schedule-and-a-rule-planner.md) and [0034](0034-weekly-ceiling-for-planned-running.md) (the planner)

## Context

The check-in (ADR 0038) can shorten or skip today's run. The rest of the plan then went on as if all of it was run: a hard run could be waiting the next morning, and the
next long runs grew from a run that never happened. ADR 0038 left this out on purpose: "Harder to predict and to test. Today first." The owner now wants it.

The server can't do it: it doesn't know why a run changed, and must not (sleep and answers stay on the phone). Making the whole plan again with `GET /plan/runs` would
also throw away moved runs and start the four-week rhythm again.

What we found on 2027-01-02, from abstracts and search summaries, not the full papers:

- **Adapting works, in a small trial.** [Nuuttila 2022](https://pubmed.ncbi.nlm.nih.gov/35975912/), 30 recreational runners: with the load changed twice a week by heart rate variability, how recovered they felt
  and a running index, the 10 km got about 6.2% faster, against 2.9% on a fixed plan. The load also went up when recovery was good.
- **One long run matters, the week doesn't.** [Frandsen 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC12421110) (ADR 0033): a run 10 to 30% longer than the longest of the last 30 days went with 64% more injuries. Growth
  from week to week showed no link. It is a link, not a cause.
- **Sleep loss costs endurance** about 5.6% ([Craven 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9584849/)), mostly later in the day, and the studies differ a lot. Training guided by heart rate variability gave a small
  gain in VO2max ([meta-analysis](https://pmc.ncbi.nlm.nih.gov/articles/PMC7663087), effect size 0.40). We found no study that moves the hard run of the next day after one bad night.
- **A missed run costs little.** [Two weeks without running](https://pubmed.ncbi.nlm.nih.gov/1487339/) took about 4% off the VO2max of 12 runners. Marathons got slower after gaps of
  [seven days or more](https://pmc.ncbi.nlm.nih.gov/articles/PMC9871827).

## Decision

**Fixed rules on the phone** (`NextRuns.swift` in klift-ios), when today's run gets shorter, easier or skipped in the check-in:

- **A hard run tomorrow** goes to a free day later that week, or becomes an easy run of the same distance. Only after a short night, or when tired, very sore, ill or in pain.
- **The next runs, in the whole plan,** keep the planner's limit against what was really run: 10% above the longest run, 7% from 10 km on. The end at race pace stays.
- **Weeks are not cut.** The easy runs of later weeks stay as they are, also when a week now grows by more than 10%.
- Only the growth that came from the missed part goes away. What is missed is never added to another run. Nothing gets longer, faster or harder.
- Races, and runs someone planned themselves, never change.

The check-in shows the changes before they are accepted. They can be switched off, and Undo brings all of it back. The server only gets the changed runs.

## Options considered

| Option | For | Against |
|---|---|---|
| **Rules on the phone** | Private, tested, and keeps what was moved | The limits are in two places, here and in `planner.py` |
| Make the plan again on the server | One planner | Throws away moved runs, starts the rhythm again, and doesn't know someone is tired |
| The planner's weekly limit too, in all weeks or only the next one | The same rule as the planner | The evidence shows no link with injuries. In a marathon plan, one skipped 7 km run took 2 to 3 km off most easy runs for seven weeks |
| Also raise the load on a good day, as in the trial | Closest to the evidence | The check-in never makes a run longer, faster or harder (ADR 0038) |
| Add the missed km to other runs | The week stays whole | More work for someone who is tired, and longer runs |

## Consequences

- One skipped long run keeps the next long runs about 1 km shorter until the plan gets to its longest run.
- Often nothing changes, because the plan didn't grow from that run. That is right: one missed run costs little.
- After a skipped run a week can grow by more than 10%. The planner itself never plans that.
- Skipping a run from "…" changes nothing else: Klift doesn't know why.
- That a hard run tomorrow waits is a careful judgement, not research, and so is the 7% from 10 km on.
- When the limit for one run changes in `app/planner.py`, change it in `NextRuns.swift` too.
- No change to the API, the database or AWS, and no cost.

# 0058. Suggest the next small step for a lift that was done before

- **Status:** Accepted
- **Date:** 2026-12-26
- **Related:** issue #163, klift-ios #89. Builds on [0021](0021-suggested-sets-and-plans.md) (suggested sets), [0024](0024-routines.md) (routines) and
  [0047](0047-routines-made-by-fixed-rules.md). Keeps [0005](0005-records-actual-rep-maxes.md): nothing is estimated

## Context

Klift fills in the weights from last time. Going up was left to the user, every time, for every lift. The owner asked for suggestions, so that people progress without
working it out.

What we read on that day:

- [ACSM 2026](https://pmc.ncbi.nlm.nih.gov/articles/PMC12965823/): progression isn't needed to benefit from training, only for longer-term progress, and going on with it can be a personal
  decision. Training to failure isn't needed; 2 to 3 reps in reserve is enough effort. It gives no size for a step.
- [ACSM 2009](https://pubmed.ncbi.nlm.nih.gov/19204579/), which it replaces: 2 to 10% more weight once someone can do one or two reps more than asked.
- [Plotkin 2022](https://pubmed.ncbi.nlm.nih.gov/36199287/), 43 trained people, 8 weeks: adding reps and adding weight worked about equally well.

One step is not the same for every lift: 2.5 kg on 100 kg is 2.5%, but the next dumbbell after 12 kg is 17% more.

## Decision

**The sets show the next step, and one tap brings back last time.** What changed ("+2.5 kg", "+1 rep") stands next to the set, with "Same as last time". It is a suggested set as
in ADR 0021: only what is ticked or typed in is saved. The owner chose this, and the rules below, on 26 December.

**When every working set at the heaviest weight had the reps that were asked:**

- one step is at most 5% more: one step more weight (2.5 kg; 2 kg per dumbbell; 4 kg per kettlebell);
- a bigger step: 1 rep more each time, up to 2 more than asked, and then the weight, with the reps that were asked.

**When reps were missed:** the same numbers again. After three sessions in a row with missed reps at that weight: about 10% less, rounded to a step and at least one step. It is offered
once in three such sessions, so who turns it down isn't asked every time.

**The same numbers again, too:** after a set at RPE 9.5 or 10, when a planned set was left out, and after more than 28 days without the lift.

**What was asked** is what the routine says. Without a routine it is the reps of the first set in the first session at this weight.

**Never:** snatch, clean and jerk, their variations and pulls (technique, and planned by percentages); a weight typed into a routine; warm-ups and sets lighter than the heaviest;
exercises without weight or counted in seconds.

The rules are fixed, on the phone, in `NextStep.swift` of klift-ios. The server and the web app don't change: the web app still fills in last time.

## Options considered

| Option | For | Against |
|---|---|---|
| **Weight for a small step, else reps first** | Fits barbells and light dumbbells | Two cases to explain |
| Always reps first | One rule | Slow for heavy barbell lifts |
| Always weight | Fastest | 12 to 14 kg is 17% more: many would miss reps |
| **Filled in, with a way back** | Nothing to do for who wants to progress | Someone may not notice that the weight went up: so it says what changed |
| A button "Try 62.5 kg" | Nothing changes by itself | A choice for every lift, every time |
| So many kg every week, by the calendar | Simple | Goes up after a bad week too |
| Weights from an estimated 1RM | Usual in programmes | An estimate, which ADR 0005 rules out |

## Consequences

- The 5%, the 2 extra reps, the three sessions, the 10% and the 28 days are judgements, not from a study.
- Three sessions in a week that go well are three steps. It follows training, not the calendar.
- Someone who does fewer reps in each set on purpose, without a routine, looks like someone who missed reps. They get the same numbers again, and one time in three less weight.
- The same exercise in two routines with different reps shares one history, as before (ADR 0047).
- Exercises without weight and in seconds, and the web app, are open. So are steps of one's own, for a gym with other dumbbells.
- No migration, no change to the API, no cost.

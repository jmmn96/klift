# 0051. Count a run for the legs, by its time, for less than a WOD

- **Status:** Accepted
- **Date:** 2026-12-25
- **Related:** #139, klift-ios #67. Changes a consequence of [0048](0048-wods-count-on-the-muscle-map.md) ("a run on its own still doesn't"). Builds on
  [0014](0014-muscle-targets-and-muscle-map.md) (muscle map), [0031](0031-iphone-log-one-set-at-a-time-start-from-the-body.md) (due), [0033](0033-hybrid-training-runs-schedule-and-a-rule-planner.md) (runs)

## Context

A run inside a WOD counts on the muscle map since ADR 0048. Three runs in a week count for nothing. Klift has the time, the kind and, if given, the RPE of each run.

What we found (25 December 2026):

- In running, the quads carry and brake and the calves push off ([Hamner, Seth and Delp 2010](https://pmc.ncbi.nlm.nih.gov/articles/PMC2973845)).
- No study that says how many sets a run is worth.
- Adding running intervals to lifting didn't clearly add muscle size, in a [review of 40 studies](https://pmc.ncbi.nlm.nih.gov/articles/PMC10767279). So a run should count for less
  than the same time of a WOD. The numbers are ours, and the owner chose them.

## Decision

A run counts for the quads and calves, and half as much for the glutes and hamstrings, as in WODs:

| Run | Sets | At most |
|---|---|---|
| Easy, long, or no kind | 1 for every 30 minutes | 3 |
| Hard: tempo, intervals, a race, or RPE 8.5 or more | 2 for every 30 minutes | 4 |

It counts by the minute, without a minimum: 45 easy minutes are 1.5 sets. It counts wherever muscles are counted over days: the map, the week, "due" and "Make me a routine".
It is never a working set or a record.

## Options considered

| Option | For | Against |
|---|---|---|
| **1 for every 30 minutes, 2 when hard** | Uses what Klift has; a runner's legs still count as due for strength work | Four numbers nobody can prove |
| The rate of a WOD, 3 for every 30 minutes | One rate for everything | Three runs a week are about 17 sets: legs full red without one squat |
| Nothing, as before | Simple; the map is about strength | The same run counts inside a WOD and not outside it |
| By distance | Easy to explain | An hour of slow running is as much work as an hour of fast running, not less |
| By heart rate or climb | Closer to the effort | Many runs have neither |

## Consequences

- 40 minutes easy, 40 tempo and 90 long are 7 sets for the quads and calves, just under the 7.5 where a muscle stops being due.
- Someone who runs but doesn't train the legs now sees leg muscles as due, because "due" is for what you trained in the last six weeks.
- "Make me a routine" leaves less room for the legs in a week with runs.
- A short race counts for less than a short WOD that is a run: 5 km in 25 minutes is 1.7 sets, Griff is 3. The price of a simple rule.
- The check-in (0038) still counts only the gym as leg work: it has its own questions about runs. Other activities (0046) still count for no muscle.
- Old runs count too, so past weeks get redder. The web app shows runs for the first time, only as a source on the muscle map.
- No migration, no change to the API and no extra cost: `/bootstrap` sends the runs already. The web app's copy of the log now keeps them.

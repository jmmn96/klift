# 0048. Count a WOD as 3 to 6 sets for the muscles it works most

- **Status:** Accepted
- **Date:** 2026-12-24
- **Related:** #130, klift-ios #56. Changes one rule of [0014](0014-muscle-targets-and-muscle-map.md) ("WOD results do not count"). Builds on
  [0004](0004-deploy-order-migrate-before-rollout.md) (migrations only add), [0026](0026-iphone-app-in-swiftui.md) (installed apps lag behind), [0029](0029-iphone-app-does-what-the-web-app-does.md)

## Context

The muscle map counts working sets of lifts only. A week of CrossFit classes leaves it white, and "due" on the iPhone then names muscles that did
100 pull-ups yesterday. ADR 0014 left WODs out because a result is text, with no link to exercises.

What we found (24 December 2026):

- No study that measures the muscles over a whole WOD, not even Fran or Cindy. There is research on single movements.
- Counting a muscle that helps as half a set fits muscle growth and strength better than counting it in full or not at all
  ([Pelland and others, preprint](https://sportrxiv.org/index.php/server/preprint/view/460)). That is the rule Klift has for lifts.
- Running: the quads carry and brake, the calves push off ([Hamner, Seth and Delp 2010](https://pmc.ncbi.nlm.nih.gov/articles/PMC2973845)).
- A kipping pull-up works the upper body less and the abs and hip flexors more than a strict one
  ([study](https://digitalcommons.wku.edu/ijesab/vol8/iss5/61)). Klift had that as its own exercise already.
- Nothing that says how many sets a WOD is worth. Those numbers are ours, and the owner chose them.

## Decision

**The muscles of a built-in WOD follow from its movements.** `app/wod_muscles.py` lists the movements of each WOD; their muscles are in `app/muscles.py`,
with a few added there for running, rowing and others. Every movement counts the same and gives 1 to the muscles that drive it and a half to those that help.

- Primary: drives a movement, and has at least 1 for every four movements.
- Secondary: has at least a half for every four movements.

A test compares the movements with the text of each WOD, both ways.

**Your own WODs have the muscles you choose**, primary and secondary, up to 6 of each, or none. A named WOD keeps them in `wods` and you can change them.
A class WOD that is only typed in keeps them in its result (`wod_results`).

**A WOD counts as 3 to 6 sets** for each primary muscle, and half of that for each secondary one:

- 3 sets. Many WODs are three rounds, such as 21-15-9.
- 4 when it was hard: RPE 8.5 or more, the line the check-in has for a heavy set (0038). No RPE = not hard.
- 3 for every 30 minutes when that is more, so 4.5 for 45 minutes, and never more than 6.

The time is the one it took. For an AMRAP or a capped result it is the time cap of the named WOD. Without either only the first two lines count.
The score and the scale don't matter. The named WOD's muscles as they are now count, also for old results. A WOD without muscles counts for nothing and is listed as not counted.
It counts wherever muscles are counted: the map, the week, the summary, "due" and "Make me a routine". It never counts as a working set or a record.

## Options considered

| Option | For | Against |
|---|---|---|
| **Muscles from the movements, by a rule** | The same for each WOD; can be checked; follows a change in `muscles.py` | Someone must list the movements of a new WOD |
| Muscles written by hand for each WOD | Free to judge | More than a hundred opinions, and nothing to check them against |
| Weigh the movements by reps | Cindy's 15 squats count more than its 5 pull-ups | Light movements always win; one heavy clean would be nothing next to five wall balls |
| **3 sets, 4 when hard, more above 30 minutes, at most 6** | Murph counts more than Grace; works for WODs typed in; asks nothing new | Three numbers; slower counts more above 30 minutes |
| 3 sets for each WOD | One number | Murph counts as much as Grace |
| 3 sets for every 30 minutes, nothing else | One simple rate | Fran would be half a set, and a slower Fran more; many WODs have no time |
| Hard decided by the WOD, not by the RPE | Nothing to fill in | Any WOD can be done easy or hard |
| Sets from the reps or the load | Closer for some WODs | Needs reps for each movement, which typed WODs and scores don't have; looks more exact than it is |
| Ask for a number of sets | The user knows best | One more question after a WOD, and few could answer it |
| **Muscles of a class WOD in its result** | Most classes are typed in once and never saved under a name | Two more columns |

## Consequences

- Old results of named WODs count from the first day, so the map of past weeks gets redder.
- Five classes a week can turn the legs full red. As with heavy lifting weeks in 0014, that is expected.
- A run inside a WOD counts for the legs; a run on its own still doesn't, and neither do other activities (0046).
- The check-in (0038) still takes any WOD as a medium day for the legs, also one for the arms.
- An older app doesn't send the muscles of a result: they stay as they are. It shows its old map until it is updated.
- A new built-in WOD needs its movements in `app/wod_muscles.py`, or a test fails.
- If the numbers turn out wrong, they are in one function in each app: `wodSets` in `web/app.js` and `Log.sets(of:)`.
- Migration 012 only adds. No new AWS resource and no extra cost.

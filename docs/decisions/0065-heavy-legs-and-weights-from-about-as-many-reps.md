# 0065. Offer a heavy leg routine to people who run, and take weights from a session with about as many reps

- **Status:** Accepted
- **Date:** 2026-12-29
- **Related:** issue #174, klift-ios #104. Changes [0047](0047-routines-made-by-fixed-rules.md), which made routines for growth only, and where [0024](0024-routines.md) and
  [0058](0058-suggest-the-next-small-step.md) take their numbers from

## Context

"Make me a routine" only made routines of 10 to 15 reps. ADR 0047 left strength out: it needs about 80% of a maximum that Klift may not know. For people who run, that is the kind that helps:

- [Llanos-Lagos 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11052887/), 31 studies, 652 runners: lifting at least 80% of a maximum, or what one can lift 7 times at most, made running take a little less energy
  (effect size −0.27, p = 0.039; moderate certainty). Lighter weights didn't. The programmes we could read had 2 or 3 sessions a week for 8 to 10 weeks, with 2 to 4 sets of mostly 3 to 5 reps.

There was a second problem. A plan took its weights from the last session, whatever its reps. After 80 kg × 10, a set of 5 started at 82.5 kg. And someone with 10 reps on
Monday and 5 on Thursday got the numbers of the other day each time.

## Decision

**One more group in `app/routine_groups.py`: "Heavy legs".** Ten steady lifts on two legs, 5 reps, with the usual 3 or 2 sets. The person chooses a weight they could lift 2 more times, which is about
7 at most, so no maximum is needed. Not for someone new to lifting (`simple` is false for all), and only in a gym. The other groups keep their reps. It isn't chosen together with Legs: they are the same lifts.

**On the iPhone, a planned lift follows the last session with about as many reps**: a set at its heaviest weight had from 2 fewer to 3 more than the plan asks, and it was in the last six weeks.
The next step (ADR 0058) and the count of missed sessions look at those sessions only. "Last time" shows the one that was used. Without such a session it is the last one, as before.

**A heavy set doesn't get a light weight.** For 7 planned reps or fewer, when the last session had more than 3 reps more, the weight stays empty and the person types the first one.

## Options considered

| Option | For | Against |
|---|---|---|
| **A group in the list, a weight you choose yourself** | No new question, works in installed apps too, no estimate | The first weight takes some trying |
| 80% of an estimated maximum | Fills in a number | An estimate, which ADR 0005 rules out, and risky when it is wrong |
| A switch "Heavy" for every group | For arms and chest too | Not what the studies are about, and no reason to do it for running |
| Jumps as well | Helped at slower speeds in the same review | No such exercises in Klift, and no way to count them |
| **Follow the reps** | Two routines with the same lift each go on by themselves | One more rule to know |
| A history for each routine | Exact | A session doesn't know its routine (ADR 0024) |
| Always the last session | Simple | Wrong each time the reps change |

## Consequences

- This answers an open point of ADR 0047 and 0058: the same exercise in two routines no longer shares one history.
- Someone with their own routine of 7 reps or fewer sees an empty weight after a session with many more reps, where a light one stood before.
- Installed apps show the group too, but without the new weights and without what it says about warming up. For someone new they say there are too few exercises.
- The web app still fills in the last session (ADR 0058).
- The app says nothing about injuries: programmes of exercises didn't prevent them in [runners](https://pmc.ncbi.nlm.nih.gov/articles/PMC11127851/).
- The choice of lifts, 2 sets for the later ones, the 3 reps and the six weeks are judgements.
- No migration, no change to the shape of the API, no cost.

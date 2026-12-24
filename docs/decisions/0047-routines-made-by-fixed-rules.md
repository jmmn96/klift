# 0047. Make a routine from muscles, time and equipment, by fixed rules on the phone

- **Status:** Proposed
- **Date:** 2026-12-24
- **Related:** issue #122, klift-ios #51. Builds on [0024](0024-routines.md) (routines), [0014](0014-muscle-targets-and-muscle-map.md) (muscles),
  [0021](0021-suggested-sets-and-plans.md) (suggested sets), [0038](0038-check-in-rules-decide-on-device-model-reads.md) (rules decide)

## Context

People want to say "glutes" or "arms" and get a routine. Until now Klift only suggested what someone already had, and on 23 December the owner still said
that Klift doesn't write workouts. On 24 December he changed that: it writes whole routines, for everybody who will use the app from the App Store.

What we read on that day:

- [ACSM 2026](https://pmc.ncbi.nlm.nih.gov/articles/PMC12965823/), 137 reviews: at least 10 sets a week for a muscle to grow, with little extra after 18 to 20.
  At least 2 sets of an exercise. Load, training to failure, the order of exercises and frequency make no clear difference; 2 or 3 reps in reserve is
  enough effort. It is about healthy people from 18.
- [Remmert 2026](https://pubmed.ncbi.nlm.nih.gov/43155272/), a meta-regression: no detectable extra growth above about 11 sets for a muscle in one session, when a
  secondary muscle counts as half. Klift counts the same way. The authors ask for caution with that number, and say that the half is not from data.
- [Singer 2024](https://pubmed.ncbi.nlm.nih.gov/39205815/), 9 studies: resting over 60 seconds helps a little, and nothing more was found above 90.
- Apple says its on-device model isn't made for logical reasoning, and in our own test (ADR 0038) it chose worse than a simple rule.

The muscles of an exercise are not enough to choose from: 102 of the 203 have the glutes as a main muscle, the snatch too.

## Decision

**A list made by hand, on the server** (`app/routine_groups.py`): seven groups and for each the exercises that suit it, best first, with what they need, whether they suit
someone new, the reps, and a kind of movement. No snatch, clean or jerk, and no moves many people can't do ten times, such as pull-ups. `/bootstrap` sends it.

**Fixed rules on the phone** (`RoutineMaker.swift` in klift-ios) make the routine. The same answers and the same log give the same routine:

- The muscle with the fewest sets so far comes next, first with another kind of movement.
- 3 sets of the first two exercises, then 2. Someone new gets 2 of each, and simpler exercises.
- At most 10 sets for a chosen muscle and 11 for any muscle. Less when the last 7 days would go over 20, but never under 4.
- 10 or 12 reps, and 15 without weights. The time is 45 seconds for a set (each side), the user's own rest, and 3 minutes to set up.
- Of two alike exercises, the one done in the last six weeks.
- "Dumbbells instead of a barbell": no barbell, and of two alike the dumbbell one. "One arm or leg at a time": only those; a group with fewer than two gets the usual
  ones, and the app says so.

**A proposal, not training.** It opens in the routine editor and is saved only there. It only builds muscle: strength needs about 80% of a maximum Klift may not know.

**A weight follows last time only when that set had about as many reps**, no more than 2 fewer. Someone who did 120 kg × 3 is not offered 120 kg for 10; the weight stays empty.
This narrows ADR 0024, for every routine, in the web app too.

## Options considered

| Option | For | Against |
|---|---|---|
| **Rules and a list by hand** | Free, offline, on every iPhone, can be tested over every choice | The list is a judgement, and someone has to keep it |
| Ready-made routines | Simple | Don't know the equipment, the time or the week. Many would be needed |
| Apple's model writes it | Understands any wish | Not made for this, needs iOS 26 and a recent iPhone, different each time |
| A model on a server | Better at it | Costs money each time, training data leaves the phone, and the Lambda has no internet |
| Rules on the server | The web app could use them | Not offline |
| Choose by muscles alone | No list | Snatches for the glutes |

## Consequences

- The sets for an exercise, the reps, the times and the list are judgements. The limits per session and per week come from the studies above.
- A better list reaches everybody with a deploy. New rules need an app update.
- There is little to choose from for the core, for legs in a gym (no leg press, leg curl or calf raise in the catalogue), and for the back, shoulders and arms without equipment.
- The studies are about adults and Klift is for 16 and older. The screen says who it is for. Klift doesn't ask for a date of birth (ADR 0043).
- The web app can start and change these routines, but not make them yet.
- A sentence read by Apple's model ("glutes, 40 minutes, no barbell") can fill in the same answers later.
- No migration, no new AWS resource and no extra cost.

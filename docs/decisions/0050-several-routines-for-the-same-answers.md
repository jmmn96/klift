# 0050. Offer several routines for the same answers, always the same ones

- **Status:** Proposed
- **Date:** 2026-12-25
- **Related:** issues #136 and #138, klift-ios #64. Changes one rule of [0047](0047-routines-made-by-fixed-rules.md)

## Context

"Make me a routine" (ADR 0047) gave one routine for the same answers, on purpose: rules that can be tested. The owner used it for a day and found it
too little: someone who trains glutes twice a week got the same four exercises every time. Most kinds of movement had only one or two exercises to
choose from, and an exercise you did lately went first, so using a routine made it even more certain that you got it again.

ACSM's review (ADR 0047) could not say if varying exercises helps muscles grow or not. So this is about what people like to do, not about better results.

## Decision

**Up to eight routines for the same answers.** The first is the one of ADR 0047. "Other exercises" shows the next one: each time the one that has the least in common with
the one before. All keep the limits of ADR 0047, and have at most two sets less than the first.

**They are made by mixing the order of the list, not by free choice.** Heavier kinds of movement stay before lighter ones, and those that are higher in the list
come first more often. Alike exercises count as equally good, but one with weights goes before one without.

**The mix is always the same.** It uses fixed numbers instead of chance, so the same answers and the same log give the same routines, on every phone, and every one of them is tested.

**What is saved under Routines goes last.** Someone who asks again wants something new; the old one is in the list.

**80 exercises to choose from instead of 53.** 77 were in the catalogue already; the dead bug, cable crunch and hanging knee raise are new (#138). The apps from before use the longer list by the rules they have.

## Options considered

| Option | For | Against |
|---|---|---|
| **A fixed mix, one tap for the next** | Can be tested; nothing changes until you ask | At most eight |
| Real chance | Never ends | A bad combination can't be found again, and tests can't cover it |
| Change one exercise at a time | Exact | More taps, and the editor can already do it |
| Always start with another one | No tap needed | Someone who only looks sees something else each time, for no reason |
| Leave it to Apple's model | Any combination | ADR 0047 |

## Consequences

- The weight of an exercise you never did stays empty, so more variety means choosing more weights.
- Changing exercises often makes it harder to see progress in one. The saved routines are there for who wants that.
- The plank is not there: it is done for time, and Klift counts reps. Back, shoulders and arms without equipment still have too few for a routine.
- A change of the list changes the eight.
- No migration, no new AWS resource and no extra cost.

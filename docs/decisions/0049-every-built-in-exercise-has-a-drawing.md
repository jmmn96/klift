# 0049. Give every built-in exercise a drawing, with its equipment

- **Status:** Accepted
- **Date:** 2026-12-25
- **Related:** [#134](https://github.com/jmmn96/klift/issues/134), [0025](0025-moving-drawings-of-lifts.md), [0027](0027-draw-lifts-as-a-jointed-figure.md), [0032](0032-iphone-drawings-from-the-web-app-and-a-copy-of-the-log.md)

## Context

All 152 barbell, dumbbell and kettlebell lifts had a moving drawing. The other 55 of the 207 built-in exercises
(bodyweight, machines, cables, the medicine ball) had none, so the lift editor, the Exercises tab and the lists on the
iPhone showed nothing for them. The jointed figure of ADR 0027 could only stand, or lie, with something in its hands.

## Decision

Klift draws these 55 too, in `web/gym.js`, with the same figure. New there: the body can hang from its hands, feet can be in
the air or against something, and each exercise draws what belongs to it (a bar, rings, a rope, a box, a wall, a bench, a
machine with its cable and weights). Red is the weight, or what moves. Fire hydrant, clamshell and cable lateral raise go
sideways, so they are drawn from another angle, with a figure made of points in space.

Every built-in exercise now has a drawing, and a test fails when one has none. `gym.js` loads only when one of its
exercises is shown. `moveOf` and `drawMove` stay as they are, so the installed iPhone app shows the new drawings too.

The owner asked for all of them at once and accepted them beforehand, so this once they merged before the owner checked each
position by eye. A correction is a few numbers in one line.

## Options considered

| Option | For | Against |
|---|---|---|
| The same figure, with equipment | One style; no licence questions; one file of 46 KB, loaded only when shown | 55 exercises to check by eye; machines differ from gym to gym |
| Everkinetic drawings where they exist | Free; checked by others | No gymnastics moves of WODs; two styles side by side; two poses only |
| A picture of the equipment only | Quick | Doesn't show how it is done |

## Consequences

- A new built-in exercise needs a drawing in the same change.
- A machine is one common version of it: the leg curl is the lying one, the calf raise the standing one, the leg press the
  45-degree one. Your gym's may look different.
- Your own exercises still have no drawing.
- Look again at a position when someone who knows the exercise says it is wrong.

# 0025. Show lifts as moving two-pose drawings from Everkinetic

- **Status:** Accepted
- **Date:** 2026-12-22
- **Related:** [#41](https://github.com/jmmn96/klift/issues/41), [0009](0009-public-repo-all-rights-reserved.md) (public repository, all rights reserved), changed by [0071](0071-one-drawing-style-for-every-exercise.md): every exercise is drawn by Klift

## Context

The lift editor showed a picture of a dumbbell above the sets of every dumbbell lift. It said
nothing useful. A moving picture of the lift does. Barbell lifts show the loaded bar, which is
useful while you load it, so that has to stay.

Constraints: the repository is public, so every file in it must be free to redistribute. The
content security policy allows no other sites. There is no build step, and running costs must stay
where they are.

## Decision

Klift uses the start and end drawings of Everkinetic, by Greg Priday, under CC BY-SA 4.0. Each lift
is one file, `web/moves/NNNN.svg`, with both poses. The browser shows them in turn, about one second
each. Changes to the originals: white background removed, figure filled, colours, crop. The adapted
drawings stay under CC BY-SA 4.0, the credit is in Settings and in `web/moves/LICENSE.txt`, and the
code of Klift keeps its own licence.

`web/moves.js` lists which built-in lift uses which drawing. A lift is listed only after someone
looked at the drawing and it shows that lift.

- Dumbbell lifts show the drawing instead of the dumbbell.
- Barbell lifts open on the loaded bar. A Bar / Movement switch shows the drawing. The choice is not
  remembered: each lift opens on the bar.
- A lift without a drawing shows no picture and no switch.
- A drawing loads only when it is shown. It stands still when the phone asks for reduced motion, and
  a tap pauses it.

## Options considered

| Option | For | Against |
|---|---|---|
| Everkinetic drawings | Free; clear licence; one style; small files; work on dark and light | Two poses, not a film; no Olympic lifts; credit needed |
| GIF collections on GitHub (ExerciseDB copies) | Real movement, over 1,000 exercises | The GIFs belong to another company; not free to redistribute |
| free-exercise-db photos | Many exercises | Its own README warns that the photos may be copyrighted |
| Paid sets (RepDB, MoveKit) | Real animation, clear terms | About $200 to $500; the files could not be in a public repository |
| Draw every lift ourselves | No licence questions, smooth movement | Much work for each lift, and a simpler look |

## Consequences

- 45 lifts have a drawing: 23 of 32 dumbbell lifts and 22 of 112 barbell lifts (39 files, about 1 MB
  in all, about 26 KB for each lift you open).
- Snatch, clean, jerk and their variations have none, because Everkinetic has none. The conventional
  deadlift has none either: the drawing with that name shows high hips and nearly straight legs, so it is
  used for the stiff-leg deadlift.
- A renamed or removed built-in lift must be changed in `web/moves.js` too. A test checks it.
- Look again if we want the Olympic lifts: draw them ourselves, or buy a set and keep it out of the
  repository.

# 0027. Draw the Olympic lifts and the deadlift ourselves, as a jointed figure in code

- **Status:** Accepted
- **Date:** 2026-12-22
- **Related:** [#52](https://github.com/jmmn96/klift/issues/52), [#43](https://github.com/jmmn96/klift/issues/43), [0025](0025-moving-drawings-of-lifts.md), [0026](0026-iphone-app-in-swiftui.md)

## Context

ADR 0025 brought drawings for 45 lifts, but none for the lifts Klift is about: snatch, clean, jerk
and their variations. The free source has none, and its deadlift shows a stiff-leg deadlift. Paid
sets cost about $200 to $500 and could not be in a public repository.

Two poses are also not enough here. A snatch is about what happens between the floor and the catch.

## Decision

Klift draws these lifts itself, from the side, in `web/lifter.js`. A lifter is built from joints with
fixed body proportions. A lift is a list of key positions in centimetres and degrees, and the
browser moves the figure smoothly between them. This version has snatch, clean, split jerk, clean &
jerk (the clean, then the jerk) and deadlift.

- The owner checks every position by eye before a lift is listed in `web/moves.js`. A change to a
  position is shown again before it is merged.
- The module loads only when one of these lifts is shown. It draws at most about 33 pictures a second,
  and stops when the drawing is hidden, replaced or paused.
- With reduced motion it shows one still position: the catch, the split or the lockout.
- The rules of ADR 0025 stay: barbell lifts open on the loaded bar, and a lift without a drawing has
  no switch.

## Options considered

| Option | For | Against |
|---|---|---|
| Jointed figure in code | No licence questions; smooth; one small file (16 KB) for all lifts; a position is a few numbers, easy to correct | Simpler look than the Everkinetic drawings; every lift needs a check by someone who knows it |
| Buy an animation set | Ready made | $200 to $500; not allowed in a public repository; positions cannot be corrected |
| Trace a video of a lifter | Real movement | Rights of the lifter and the filmmaker; much work for each lift |
| GIF or video files of our own figure | Play anywhere | 10 to 50 times larger; blurry on some screens; a correction means a new file |

## Consequences

- Variations (hang, power, pulls, push press) can reuse these positions. That is #43.
- The two styles differ: these figures wear a grey singlet and have see-through plates, so the legs and
  hips stay visible.
- The proportions are those of an average lifter. People with long legs or a short back look different in
  a good start position, so the drawing shows the lift and does not judge technique.
- The iPhone app (ADR 0026) can draw the same lifts from the same numbers. The code that draws them must
  be written again in Swift.
- `web/lifter.js` is Klift's own work and falls under the main `LICENSE`, not under CC BY-SA.

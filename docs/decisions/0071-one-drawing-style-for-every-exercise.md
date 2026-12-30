# 0071. Draw every exercise with Klift's own figure

- **Status:** Proposed
- **Date:** 2026-12-30
- **Related:** [#183](https://github.com/jmmn96/klift/issues/183), changes [0025](0025-moving-drawings-of-lifts.md), [0027](0027-draw-the-olympic-lifts-ourselves.md), [0032](0032-iphone-drawings-from-the-web-app-and-a-copy-of-the-log.md), [0049](0049-every-built-in-exercise-has-a-drawing.md)

## Context

42 built-in exercises still showed two poses by Everkinetic that fade into each other (38 drawings).
All others are one jointed figure that moves. Side by side they looked like two apps, and two poses
can't show a step-up or a walking lunge.

## Decision

Every built-in exercise is drawn by Klift's figure. The 42 are in `web/weights.js`, listed as
`WEIGHTS` in `web/moves.js`, with the joints of `web/gym.js`. The overhead walking lunge moves there
from `lifter.js`, so that it walks: both legs, past marks on the floor. The walking lunges and the
step-up are shown whole.

A lift is seen from the side. When what makes it different can't be seen from there, it uses the
figure of points in space: lateral raise, rear delt fly and cross-body curl go to the side, and the
EZ bar and the narrow grip lie across.

`moves.js` no longer loads files from `web/moves/`. The names, arguments and `.move` markup of
`moveOf` and `drawMove` stay, so the installed iPhone app (0032) gets the new drawings by itself.

## Options considered

| Option | For | Against |
|---|---|---|
| Draw them with our figure | One style; smooth; a position is a few numbers; no licence of others | The owner has to check many positions |
| Keep Everkinetic for what it has | No work | Two styles; step-up and lunges are not whole |
| Put the lifts in `lifter.js` | One list less | `lifter.js` has the positions the owner checked; its joints are made for a bar, not for curls |

## Consequences

- One style, and no drawing is downloaded on its own: `weights.js` is loaded once, with `gym.js`.
- The files in `web/moves/`, their licence file, the credit in Settings and the lines in `README.md`
  and `LICENSE` are removed: the owner asked for it on 2026-12-30.
- The positions have not been checked by the owner (0027 asks for that): show them before the merge.

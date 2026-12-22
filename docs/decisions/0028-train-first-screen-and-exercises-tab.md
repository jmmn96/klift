# 0028. Train always opens the first screen; exercises get their own tab

- **Status:** Accepted
- **Date:** 2026-12-22
- **Related:** [#55](https://github.com/jmmn96/klift/issues/55), [0016](0016-sessions-as-the-unit-of-training.md) (sessions), [0025](0025-moving-drawings-of-lifts.md) and [0027](0027-draw-lifts-as-a-jointed-figure.md) (drawings)

## Context

While a session was open, the Train tab showed only that session. The week, the routines and the
recent sessions could not be reached without closing it. And the only way to see an exercise (its
drawing, muscles and last sets) was to start logging it.

## Decision

The Train tab opens `#train`, the first screen, always. The open session keeps its own address,
`#session`. Leaving it for the first screen changes nothing: the session stays open and a half-typed
lift stays as it is. The first screen then shows **Continue**, and Start session becomes the smaller
"Start another session". Starting something else saves the open lift first, or stops when it can't be
saved. Opening the app still goes straight to the open session, because at the gym that is what you want.

A fifth tab, Exercises (`#exercises`, `#exercises/<exercise id>`), lists every exercise by group, with
search. An exercise shows its drawing, muscles, last sets, real 1RM and 3RM, and a link to its records.
It is for looking only: lifts are logged in a session, and records stay in Records.

## Options considered

| Option | For | Against |
|---|---|---|
| Train opens the first screen, with Continue | One meaning for the tab; everything reachable | One more tap back to the session |
| First tap goes to the session, second tap to the first screen | No extra tap in the gym | Hidden; the same tab does two things |
| Exercises as a tab | One tap away, as asked | Five tabs: small labels on narrow phones |
| Exercises inside Records | Still four tabs | Records lists only what you have logged; harder to find |

## Consequences

- The bottom bar is full. A sixth section needs another place, as Settings has in the header.
- Code that returns to Train must choose: `#train` for the first screen, `#session` for the open session.
- Look again if the extra tap back to the session is annoying during training.

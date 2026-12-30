# 0072. On the iPhone, you choose how an open session looks

- **Status:** Proposed
- **Date:** 2026-12-30
- **Related:** [klift-ios #132](https://github.com/jmmn96/klift-ios/issues/132). Changes [0069](0069-iphone-the-session-is-one-list-and-lifts-are-sent-later.md)
  (one list is the only view). Brings back the screen of [0031](0031-iphone-log-one-set-at-a-time-start-from-the-body.md)

## Context

0069 replaced the screen of one set with a list, because saving from that screen waited for the server and froze the app. The list shows what is left and
lets you log in any order. But one set that fills the screen, with its rest, is easier to read and hit between sets. The freeze came from how the screen
saved, not from how it looked.

## Decision

**Two views of the same session.** The list, and one set at a time. Klift asks once, at the first open session; closing the question means the list. It can be
changed in Settings and in the "…" of a session, at once, and it holds for every session. The choice stays on the iPhone and is deleted at sign-out.

**One way to save.** Both views read the same `SessionSheet` and change it through the same calls. The view of one set has no draft, save or queue of its
own and never waits for the server, so what 0069 says about saving holds for both.

**One set at a time** is dark. After a tick its rest fills the screen. A finished lift stays until you go on, and shows the next one with its own drawing.
The marks at the top open any lift of the session. A set that misses its reps or its weight is not ticked there: it says which.

A forgotten session is asked about as the list does it, in either view.

## Options considered

| Option | For | Against |
|---|---|---|
| Both, chosen by the person (chosen) | Each logs the way they like; switching loses nothing | Two views to keep right |
| The list only | One view to keep right | No large screen for one set, and no rest that fills it |
| One set at a time only | Large and clear | Hides what is left, and other orders are harder |

## Consequences

Whatever is new in a session has to work in both views, and both need UI tests. A wrong view is one tap away from the other. The web app doesn't change.

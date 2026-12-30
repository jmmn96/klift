# 0069. On the iPhone, an open session is one list, and lifts are sent later

- **Status:** Accepted
- **Date:** 2026-12-30
- **Related:** [klift-ios #125](https://github.com/jmmn96/klift-ios/issues/125). Changes [0031](0031-iphone-log-one-set-at-a-time-start-from-the-body.md)
  (one set fills the screen) and [0067](0067-the-iphone-app-is-yours-and-takes-fewer-taps.md) (Start opens the first set, one button after the last one).
  Changed by [0072](0072-choose-the-view-of-a-session.md): the list is one of two views. Extends [0042](0042-iphone-finish-and-delete-at-once-ask-about-a-forgotten-session.md) (send later) to lifts. Builds on
  [0023](0023-copy-of-the-log-on-the-device.md) (the database sleeps)

## Context

The app froze at the gym. Saving a lift and going on waited for the server, and the session screen was disabled until it answered. The database pauses
after 5 idle minutes, and a rest or a chat is often longer than that, so the wait could be half a minute. One set per screen also hid what was left to do, and
made it hard to do lifts in another order.

## Decision

**One list.** An open session shows every lift with its sets, in the normal light or dark look of the phone. Sets are ticked in any order. Rows don't move when
you tick. When every set of a lift is done, the next one that isn't comes to the top. "Finish" is always in the bar at the top, and asks when sets are not done.

**Nothing waits for the server.** The list is kept on the phone (`SessionSheet`). A lift goes into the queue of 0042 (`Unsent`) when all its sets are done, when a
set of another lift is ticked, two seconds after a change to a lift that is saved already, when the app leaves the screen, and at the latest when the session is
finished. The queue sends in order and keeps trying. Saving a lift of a session that is over uses the same queue.

**Never twice, never lost.** A new lift is marked, with the lifts that were already in the session, before its first try. If the answer gets lost, the next try
finds it instead of sending it again. A lift removed while it is on its way is looked for and removed on the server. A lift the server refuses stays in the
list; when its session is over it opens in the editor, so it can be put right.

The lock screen ticks sets of the same list. It has no Save button any more.

## Options considered

| Option | For | Against |
|---|---|---|
| A queue on the phone (chosen) | The screen never waits, and works without a connection; no server change | More states to get right: a lift can be on the phone, on its way, or both |
| Keep waiting, with a better message | No new states | Still half a minute of nothing, between sets |
| Keep waiting, with a shorter timeout | Small change | Fails more often, and the lift still has to be saved by hand |
| Keep the database awake | No change in the app | About $51 a month ([0023](0023-copy-of-the-log-on-the-device.md)), and no help without a connection |
| Ids made on the phone, stored by the server | Sending twice is harmless by itself | A server and API change, for every client; the mark does the job |

## Consequences

The screen of one set is gone, with its full-screen rest: a running rest is a bar at the bottom. The web app doesn't change. For a while the server can have less
than the phone, so another device sees a lift later, and signing in as someone else throws away what was not sent, as before. A saved lift with every tick
taken away keeps its old sets on the server: "Remove" is how to delete it.

# 0032. On the iPhone, show the web app's own drawings, and keep a protected copy of the log

- **Status:** Accepted
- **Date:** 2026-12-22
- **Related:** issue #69, [klift-ios #6](https://github.com/jmmn96/klift-ios/issues/6), ADR 0023 (copy of the log), ADR 0025
  and 0027 (drawings), ADR 0029, ADR 0030

## Context

The last part of bringing the iPhone app level with the web app (ADR 0029) needed two choices.

The moving drawings are SVG files and code (`web/moves.js`, `web/lifter.js`: a jointed figure with positions in cm
and degrees). They change often, and the owner checks every position by eye. iOS can't show SVG files by itself.

The app opened only after `/bootstrap` had answered, which takes up to 20 seconds when the database sleeps, and never
without a connection. Gyms often have a poor signal.

## Decision

- **Drawings.** The app shows them in a small web view that imports `/moves.js` from the live web app and calls
  `moveOf` and `drawMove`. There is one set of drawings. The web view gets no token, opens no other page, and shows
  nothing when there is no drawing or no connection. The credit is in the app's Settings.
- **Copy of the log.** The rules are those of ADR 0023: shown at once, replaced by the fresh log, never written from a
  copy, and deleted whenever the sign-in screen shows. A change waits for the fresh log. Without a connection you can
  look at everything and tick sets; saving waits for a connection.
- **Protection.** The copy is the whole log, so its file can't be read while the phone is locked, and it stays out of
  backups. That is stricter than the lift being logged, which the lock screen needs (ADR 0030).

## Options considered

| Option | For | Against |
|---|---|---|
| **The web app's drawing code in a web view** | One set of drawings; a new one appears without an app update | Needs a connection; the app depends on two web files |
| Write the figure again in Swift | Works offline, no web view | A second copy of positions that were checked by eye, changing every day |
| Ship the web files inside the app | Works offline | Old drawings until the next app update; the CC BY-SA files need their licence in a second repo |
| Video files | Simple to play | Large, and drawn again after every change |
| **Copy for looking, saving needs a connection** | Simple; nothing to merge | A session can't be started or saved offline |
| Queue changes offline and send them later | Log a whole session offline | Two devices can change the same thing; a project of its own |

## Consequences

- `moveOf` and `drawMove` in `web/moves.js`, and the `.move` styles, are now used by installed apps too. Keep their
  names and arguments, or the drawings disappear from the iPhone app. It fails quietly: no drawing, no error.
- If training without any signal turns out to matter, a queue for unsaved lifts is the next step.

# 0023. Keep a copy of the log on the device, so Klift opens at once

- **Status:** Accepted
- **Date:** 2026-12-21
- **Related:** issue #30, ADR 0001 (the database sleeps after 5 idle minutes), ADR 0017 (sign-out)

## Context

The database pauses when idle and takes up to 15 to 20 seconds to wake (ADR 0001). That pause is
what keeps Klift at a few dollars a month, but it means most gym visits start with a waiting
screen. The wait is for data the phone has already shown before.

A copy of the log on the device is personal data at rest: training, bodyweight and the email
address. The access and refresh tokens are already kept in the browser.

## Decision

`web/cache.js` keeps one copy of the `/bootstrap` answer in IndexedDB. It is written after the
first load and after each save.

- On start, a copy that belongs to the signed-in user is shown at once, while the fresh log loads.
  The user id comes from the access token. It only labels the copy: the API still checks the token
  on every call.
- Until the fresh log arrives, every other call waits for it. A save can't be overwritten by an
  older answer, and a lift being typed is left alone.
- If the update fails, the page says that it shows the last saved log, and saving is refused.
- A copy that misses the session or the lift that was open is not shown: the app waits for the fresh log,
  so nothing half-typed is lost.
- Signing out deletes the copy, and so does being sent to the sign-in screen. A copy that belongs
  to another user is deleted, never shown.

## Options considered

| Option | For | Against |
|---|---|---|
| A copy in IndexedDB (chosen) | Opens at once; no cost; no new service | Personal data on the device until sign-out |
| Keep the database awake | Nothing on the device | About $51 a month (0.5 ACU × $0.14 × 730 h), against $2–5 now |
| `localStorage` | Simpler code | 5 MB limit; a long log is larger |
| A service worker with full offline use | Works with no signal | Saving offline needs a queue and conflict rules; a later decision |

## Consequences

- Opening Klift shows the log straight away. Only the first save of a visit waits for the database.
- Someone with the unlocked phone can read the copy, as they can already open the signed-in app.
- This is not offline use: the page itself still needs a connection to load.
- If the shape of the `/bootstrap` answer changes, raise the version number in `cache.js`.

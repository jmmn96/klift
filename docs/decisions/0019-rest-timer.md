# 0019. Run the rest timer in the browser from a saved end time; keep rest times per user and exercise

- **Status:** Accepted
- **Date:** 2026-12-21
- **Related:** issue #22, ADR 0004 (migrations only add), ADR 0016 (sessions)

## Context

Lifters rest a set time between sets: often 2 to 3 minutes for strength work and 3 to 5 for
heavy singles, but less after warm-ups. Until now Klift had no timer, so the user switched to
another app between every set. The user wants a general countdown, plus a rest time per
exercise that starts on its own when a set is done.

Klift is a web app on the iPhone home screen. On iPhone a web page:

- gets no timers while it is hidden or the phone is locked, so a counter that ticks down
  would lose time;
- can't raise an alert or a notification without a push server, and `navigator.vibrate`
  does not exist on iPhone;
- may only play sound after a tap, and the silent switch can mute it;
- can keep the screen on with the Screen Wake Lock API (Safari 16.4 and later).

Rest times should follow the user to another phone or browser, like the rest of the log.

## Decision

**Timer.** `web/timer.js` stores one timer in `localStorage` as an end time (or the time left,
while paused), not as a counter. The page works out what is left from the clock, so a reload,
a tab switch or a locked phone loses no time. When the page is visible again, a timer that
ended while hidden shows "Rest over". While a timer runs, it holds a screen wake lock where
the browser allows it, so the phone stays awake and in front. It beeps at 3, 2 and 1 seconds
left and at the end (Web Audio, started from the tap that starts the timer). It vibrates
where `navigator.vibrate` exists. There are no push notifications.

**Starting it.** Each set row's number is a done button (✓). Marking a set done starts the
rest, and unmarking it does nothing. The done state lives only in the lift draft and is not
saved with the lift. A general timer starts from the header button, with presets and a
custom time up to 99:59. One timer runs at a time: a new one replaces the old one.

**Product rules.**

- A working set rests for the exercise's own rest time if the user set one, or otherwise
  for the user's default rest. The default rest starts at 120 s.
- A warm-up set always rests 60 s, fixed in the front end.
- 0 means no automatic timer, for an exercise or as the default.
- Rest times run from 0 to 900 s (15 min). The API checks the range and so does the database.

**Storage.** Migration 005 adds `user_settings.rest_s` (smallint, default 120) and a table
`exercise_rest (user_id, exercise_id, rest_s)` with `ON DELETE CASCADE` on the exercise.
The table works for built-in and custom exercises, and it adds only (ADR 0004). `GET /settings`,
and so `/bootstrap`, returns `rest_s` and `exercise_rest` (exercise id → seconds).
`PUT /settings` now changes only the fields it is sent, so saving the body type and saving the
rest time can't reset each other. `PUT /exercises/{id}/rest` sets one exercise's rest time.
`null` removes it, so the exercise goes back to the default rest.

## Options considered

| Option | For | Against |
|---|---|---|
| End time in the browser, wake lock, beeps (chosen) | No backend timer; exact after reloads and locks; no cost | No alert while the phone is locked or another app is in front |
| Web Push from the server at the end of the rest | Alerts on a locked iPhone (home-screen apps, iOS 16.4+) | A push service, keys and a scheduler (Lambda can't wait minutes cheaply); permission prompts; a lot for a rest timer |
| Rest times in `localStorage` only | No migration or API | Lost when Safari data is cleared; not on other devices |
| Rest time as a column on `exercises` | One table | Built-in exercises are shared by all users, so a per-user value can't live there |
| Start the rest when "+ Add set" is tapped | No new control | No rest after the last set; you must add the next set before resting |

## Consequences

- A lifter can rest without leaving Klift. With the screen kept on and the phone on the bar
  or the floor, the beeps and the bar cover the usual case.
- Locked phone, another app in front, or the silent switch: no alert until Klift is opened
  again. A native app could use a Live Activity and local notifications; revisit this then.
- `PUT /settings` is now a partial update. A client that wants to clear `body_type` must send
  it as `null`; sending nothing leaves it as it is.
- The 60 s warm-up rest is a fixed rule. If users want to change it, add a setting rather
  than changing the rule silently.
- Done marks are not saved. If "done" ever has to mean something in the log (for example,
  planned against completed sets), that is a new decision.

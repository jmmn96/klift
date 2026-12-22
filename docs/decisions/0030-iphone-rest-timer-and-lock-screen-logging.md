# 0030. On the iPhone, alert at the end of a rest and log sets from the lock screen

- **Status:** Accepted
- **Date:** 2026-12-22
- **Related:** [klift-ios #5](https://github.com/jmmn96/klift-ios/issues/5), ADR 0019 (whose rules stay), ADR 0021,
  ADR 0026, ADR 0029

## Context

ADR 0019 left the locked phone to a native app: a web page can't alert there. The owner also wants to see
the current exercise and set on the lock screen and log from it, without opening the app.

An app doesn't run while the phone is locked, except for a moment when a button of its Live Activity is
tapped. iOS may have removed it from memory by then. The sign-in tokens can't be read while the phone is
locked, and that should stay so.

## Decision

- **Alert.** When a rest starts, the app schedules a local notification for its end. No push server. The rules
  are those of ADR 0019, and the timer is still an end time, not a counter. The screen may turn off, so there
  is no wake lock.
- **Live Activity.** It shows the lift being logged (exercise, set number, weight and reps) and the time left.
  From it you can change the weight by one step, tick the set, add 15 seconds, skip the rest and save the lift.
  A tick starts the rest. The rules are the ones in the app: −/+ is not doing the set (ADR 0021).
- **What can be read while locked.** The lift being logged and the timer are kept so that the app can read
  them on a locked phone (after its first unlock). They hold what the lock screen shows anyway, and the note
  of that lift. The tokens stay readable only on an unlocked phone.
- **Saving asks for Face ID** on a locked phone, because it needs the tokens. Ticking sets doesn't.

## Options considered

| Option | For | Against |
|---|---|---|
| **Local notification** | On time, works offline, no server | Silent in a Focus, unless the user allows Klift there |
| AlarmKit | Sounds through silent mode and Focus | An alarm for every set is too much; iOS 26 only |
| Push from the server | Could also redraw the Live Activity on time | A push service, keys and a scheduler (rejected in ADR 0019); needs the paid Apple programme |
| **Tick on the lock screen, save with Face ID** | A whole lift without opening the app; tokens stay protected | One Face ID at the end of a lift |
| Make the tokens readable while locked | No Face ID | Anyone holding the locked phone could write to the log |
| Show only the timer | Simplest | Opening the app for every set |

## Consequences

- Anyone holding the locked phone can see the current lift, tick its sets and change its weight. They can't
  save it or see the rest of the log. Turning off Live Activities for Klift in iOS Settings hides it.
- iOS redraws the Live Activity at the end of a rest only when it gets to it, up to a minute or two later.
  Until then it shows 0:00. The notification is on time, so that is the signal.
- Apple advises few buttons on a Live Activity. This one has up to five while resting. If taps go wrong at
  the gym, drop +15 and Skip first.
- The web app keeps its own timer (ADR 0019).

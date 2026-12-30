# 0067. The iPhone app looks like yours, and a session takes fewer taps

- **Status:** Accepted; logging a session changed by [0069](0069-iphone-the-session-is-one-list-and-lifts-are-sent-later.md)
- **Date:** 2026-12-30
- **Related:** klift-ios [#114](https://github.com/jmmn96/klift-ios/issues/114), [#115](https://github.com/jmmn96/klift-ios/issues/115),
  [#116](https://github.com/jmmn96/klift-ios/issues/116), [#117](https://github.com/jmmn96/klift-ios/issues/117), [#118](https://github.com/jmmn96/klift-ios/issues/118),
  [#119](https://github.com/jmmn96/klift-ios/issues/119). Builds on [0037](0037-iphone-four-tabs-planned-first-one-meaning-for-red.md) (what red means, Today, the calendar),
  [0031](0031-iphone-log-one-set-at-a-time-start-from-the-body.md) (one set fills the screen) and [0061](0061-iphone-say-it-once-and-red-only-when-it-is-time.md) (say it once). Changes how
  [0022](0022-new-records-and-total.md) shows a new record, and one rule of the muscles on Today

## Context

The app did its work, but it looked like a list of settings, and like everyone else's. The owner wanted it to feel personal, and to be cool to open. Four things were in the way:

- Today was a column of equal cards. What to do now was one of them.
- Nothing in it was yours, except your numbers.
- Starting a planned session took you to a list first, and after every lift you came back to that list.
- A new record was a sheet that you had to close, in the middle of a rest.

## Decision

**A lifter and a platform.** The top of Today is a dark platform with one thing on it: what to do now, its first weight as large as it fits, and Klift's lifter. The lifter says how it
stands: the bar on the floor is still to do, a pull is a session that goes on, the bar in their hands is done. Under it, on a light sheet, are the week, the session, the lift that
moved most, the muscles and what is coming up. The week is a loaded bar: a plate for every day, larger the longer you trained. Red keeps its one meaning: now.

**Your colour and your name.** One of six colours, never red, and a name if you want. The lifter wears the colour, and the days you trained have it. Both stay on this iPhone, for one
person, and a sign-out deletes them. They are never sent: the server has no use for them.

**Three white lights are for a real record only,** as judges give them for a good lift. They come on in the rest after the set, and there is no sheet to close. The sheet stays for what can't
be seen that way: a WOD, a lift saved from the lock screen, and one saved from "All sets".

**Fewer taps.** Start opens the first set. After the last set one button saves the lift and opens the next one, or finishes the session after the last lift. The arrow down goes to the session
at any moment: a lift with something in it waits there and is not lost. Everything else that can be started is behind "Swap", next to the main button.

**The first day asks three things,** and each can be skipped: what you train, one set you really did, and your colour. The set is saved as an ordinary session on the day you say, so it can be changed or
deleted like any other. An empty bar can't be saved by tapping through.

**A month to look back on,** from the Calendar, and offered on Today in the first week of the next month until you open it. It counts only what was done. It compares with the month before
only when the month is over.

**What you share is a picture drawn on the phone.** It has what is on the screen, and your name if you gave one. It leaves the phone only through the share sheet of iOS.

**Widgets: today, the week and the race.** The app leaves them a week of titles, numbers and days, and your colour. They have no tokens, no log, no name and no ids, and never use the network. They move on at
midnight by themselves. A sign-out empties them at once. That small file is in a keychain group of its own: the app can read it and the widgets can, and the widgets can't read the group with
the tokens. A test checks that the two stay apart.

**Six app icons,** all with the same mark. The choice belongs to the phone, so a sign-out keeps it.

**Muscles that are due get one line on Today,** with at most two of them. Before, they only chose the suggestion and were never shown. A list of them stays out: it reads as a reproach.

## Options considered

| Option | For | Against |
|---|---|---|
| **A lifter and a platform on Today** | Shows at a glance if there is something to do; it is drawn by the app, so it is sharp, works offline and takes your colour | More drawing code in the app |
| A photo or a video at the top | Rich | The same for everyone; large; says nothing about your day |
| Your colour as the colour of the buttons | More of it in view | Red would no longer say what to do now, and some colours can't be read as text |
| Your colour and name in the account | Also there on a new iPhone | Personal data on the server that nothing there needs |
| **Widget data in a keychain group** | Signs with the profile the app already has; the tokens stay in their own group | A keychain is made for small secrets; this holds two kilobytes |
| Widget data in a shared folder (app group) | The usual way | Apple only registers the folder for a person signed in to Xcode, not for the API key that makes the TestFlight builds |
| Widgets that ask the server | Always the latest | Tokens in a second process, and it would wake the database many times a day |

## Consequences

- A widget knows what the app knew when it was last open. After a week without opening it, it asks you to open Klift. A change on the web shows after the app was opened.
- The Keychain outlives an app that was deleted. The app empties the widget's group when it starts without a sign-in.
- The web app keeps its look for now. The rules for records, plates and muscles are the same in both.
- Everything under the first card of Today moved. `CLAUDE.md` in klift-ios says where things are.

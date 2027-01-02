# 0081. Give every screen of the iPhone app one of three shapes

- **Status:** Accepted
- **Date:** 2027-01-02
- **Related:** klift-ios [#156](https://github.com/jmmn96/klift-ios/issues/156). Takes the look of [0067](0067-the-iphone-app-is-yours-and-takes-fewer-taps.md) further;
  [0037](0037-iphone-four-tabs-planned-first-one-meaning-for-red.md) (what red means), [0061](0061-iphone-say-it-once-and-red-only-when-it-is-time.md) (say it once),
  [0069](0069-iphone-the-session-is-one-list-and-lifts-are-sent-later.md) and [0072](0072-choose-the-view-of-a-session.md) (the two views of a session) stay as they are

## Context

Today got a look of its own in 0067: a dark platform with one thing on it, and a light sheet under it. The Run tab followed. All other screens were still the grey lists of iOS, so going from
Today to the Calendar or to Settings felt like going to another app. The owner asked for the same look everywhere. These screens are in more than thirty files, and more will come: the look
has to be something a new screen gets by itself, not something each screen draws again.

## Decision

Three rules say where things go:

1. **The dark top has the one thing of the screen:** the number, the picture or the choice you came for. The week has its bar, body weight the average of seven days, a lift its record.
2. **What you read is rows between thin lines on the light sheet,** under a heading with a heavy line.
3. **What asks you something is a white card on that sheet:** forms, editors, Settings and the list of a session.

A screen with no single thing to show has no top, only the dark bar and the round edge of the sheet. Nothing is put there to fill it.

The three shapes are in one file, `Klift/Page.swift`: `Page`, `CardList` and `CardForm`. Inside, each is a list or form of iOS, so swiping, the keyboard, VoiceOver and large text work as
before. A test (`LookTests`) fails when a screen uses a bare `List`, `Form` or `Section("…")`.

Only the look changed: what a screen says, counts and does is the same. On some, the one thing moved up to the top. Screens that are dark from top to bottom stay so: one set at a time, the stretch player, the summary of a session and a month to look back on.

## Options considered

| Option | For | Against |
|---|---|---|
| **Three shapes in one file, with lists of iOS inside** | One place to change the look; swipes, keyboard and accessibility stay those of iOS; a new screen gets it for free | iOS decides some distances in a list, and a new version of iOS can move them |
| Each screen draws the look itself | Free in every screen | Small differences everywhere, and the next change has to be made thirty times |
| Our own scroll view instead of a list | Full control over every distance | Swipe to delete, moving rows, the keyboard and VoiceOver would have to be made again |
| Only the tabs, and leave forms and Settings grey | Less work | The change of look comes back at every tap |

## Consequences

- A change of colour, line or distance is made once, and shows on every screen. So does a mistake in it: after a change in `Page.swift`, look at a screen of each shape, in light, dark and with the largest text.
- The web app keeps its look for now.
- Pictures of a screen on the App Store or in the docs from before this date are old.

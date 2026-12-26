# 0054. Keep the last day to enter a race in the race list, and let the iPhone remind people a week before

- **Status:** Proposed
- **Date:** 2026-12-26
- **Related:** #151 and [klift-ios #77](https://github.com/jmmn96/klift-ios/issues/77). Builds on [0053](0053-iphone-run-tab-and-a-race-list-by-hand.md) (races are a list by hand),
  [0008](0008-deploy-from-main-iam-only-readyz.md) (Aurora has to be able to pause) and [0030](0030-iphone-rest-timer-and-lock-screen-logging.md) (local notifications)

## Context

People miss races because entries close, or sell out, weeks or months before. The owner wants Klift to remind who asks for it, with a banner on the first screen and a
notification a week before entries close, if the race is not full.

What we found on 26 December 2026, at the organisers of the 213 races now in the list:

- 156 have a last day to enter, or an organiser with one rule for all its races. RunThrough: "typically … on the Thursday preceding the event date". Great Run: 10:00 on
  the Friday before. Up and Running: online entries two days before.
- The others don't give one. Edinburgh Marathon Festival and its sister races: "as soon as the event reaches capacity".
- 14 are full already, up to eleven months ahead: the marathons of London, Manchester, Barcelona and Valencia, the half marathons of Barcelona, Málaga, Valencia and Hackney.

## Decision

**The race list has the entries too.** `app/races.py` gets `closes_on`, `closes_usually` (the organiser's rule for all its races, not a day for this one) and `entries`
(`open`, `full`, `later`, or null when it isn't clear), and `GET /races` sends them. The rules of 0053 hold: only from the organiser or their entry page. No day there is
no day here, and the app says so. A day on which the price goes up is not one.

**The iPhone reminds, not the server.** Who taps "Remind me before entries close" gets a local notification at 10:00 a week before, and from then until the last day a banner on
Today. The app gets the list again each day it is opened and has a reminder, and asks iOS to wake it now and then for the same. A race that is full by then loses its
notification and its banner; a day that moved moves them. The notification says on which day Klift saw places, because it can't look at that moment.

**Which races you follow stays on the phone,** like the city (0053). It is deleted at sign-out.

## Options considered

| Option | For | Against |
|---|---|---|
| **In the race list** | One place to keep up, a review for every change, doesn't wake Aurora | A change needs a deploy |
| A table in Aurora | Changes without a deploy | Needs a way to edit it; looking at races wakes the database |
| **Local notifications** | Work offline, no cost, no new personal data | Can be days behind on "full"; gone with a new iPhone |
| Push from the server | Can check at the moment it sends | An Apple key, device tokens and reminders in the database, the privacy notice, a daily job, and internet access for a Lambda |
| Work out a day when there is none | A reminder for every race | A wrong day is worse than none |

## Consequences

- "Full" is as fresh as the last look at the list. Races that close within a month need a look every week or so; the rest keeps the rhythm of 0053.
- iOS decides when it wakes the app, and the tokens can't be read while the iPhone is locked, so the check in the background often doesn't happen. Opening Klift always does it.
- iOS keeps 64 waiting notifications for an app: Klift plans the first 50.
- An installed app ignores the new fields. An older server doesn't send them, and then there is nothing to be reminded of.
- London has 106 races now, most of them in its parks: the calendar has a flag on many days.
- We would look again at push if people keep getting reminders for races that are full.

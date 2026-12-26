# 0057. Show lists of races to complete, with your own progress only

- **Status:** Accepted
- **Date:** 2026-12-26
- **Related:** issue #160, klift-ios #86. Builds on [0053](0053-iphone-run-tab-and-a-race-list-by-hand.md) and [0054](0054-remind-of-the-last-day-to-enter-a-race-from-the-phone.md)

## Context

People collect races the way walkers collect Munros. The SuperHalfs and the European Marathon Classics are made for it. The owner asked for lists like that, with a leaderboard, and
decided that the leaderboard shows your own progress and times, not other people's. A ranking between people would need names that others can see, consent for that, and moderation.

## Decision

**Five lists, kept by hand** in `app/race_lists.py`: SuperHalfs Originals and Europa (six of six), European Marathon Classics (five of eight), and two chosen by Klift, big European marathons and
big European half marathons. `GET /races` sends them under `series`, the same for everybody, without the database.

**A run says which race it was.** `runs.race_key` has the key of the race. One run counts in every list that has it. The key is chosen by the person or comes from the plan; the server never guesses it from
a name. Progress is worked out in the app from the runs in the log.

**A list can have a first day.** SuperHalfs count from a certain race on. A run from before stays in the log and is shown with the reason, but doesn't count.

**The rules of ADR 0053 stay:** dates only from the organiser, no logos, only facts. Without a day from the organiser the app says that it has none. The app says that Klift isn't
connected to the series, and that they decide about their medals.

## Options considered

| Option | For | Against |
|---|---|---|
| **A key on the run** | One run counts in every list; a renamed race stays the same race | A new column |
| Find the race by its name | Nothing to store | Names change with sponsors and languages, and a wrong match shows a medal nobody earned |
| A table with ticked races | Works without a run | Says you ran it, but has no time or day; two places for the same thing |
| A ranking between people | More fun for some | Personal data of others, consent and moderation; not wanted now |

## Consequences

- The list of cities stays for the UK and Spain. The races abroad are only in these lists, with a link to the organiser.
- The dates have to be looked at together with the rest of the races, and every year is new.
- On 26 December 2026 Athens had no date for 2027 yet, and the site of the Great North Run could not be read. Those two have no date.
- What counts for a medal is up to the series. We could not read the full rules of the European Marathon Classics, only their site.
- The privacy notice covers it: it says that runs are stored, and this is part of a run.
- No new AWS resource and no extra cost.

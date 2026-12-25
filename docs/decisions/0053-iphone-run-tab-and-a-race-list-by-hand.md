# 0053. On the iPhone, give runs their own tab, and keep the races per city in a list by hand

- **Status:** Accepted
- **Date:** 2026-12-25
- **Related:** #145 and [klift-ios #73](https://github.com/jmmn96/klift-ios/issues/73). For the iPhone app this changes the number of tabs of
  [0037](0037-iphone-four-tabs-planned-first-one-meaning-for-red.md). Builds on [0033](0033-hybrid-training-runs-schedule-and-a-rule-planner.md) (runs and the schedule),
  [0005](0005-records-actual-rep-maxes.md) (real records only) and [0008](0008-deploy-from-main-iam-only-readyz.md) (Aurora has to be able to pause)

## Context

Runs are spread over Today, Calendar and Progress. The owner wants one place for them: km a week, statistics, planned and past runs, a calendar of races for a city you
choose, and a scoreboard of the races you ran.

The races are the hard part. What we found on 25 December 2026, for races in 2027:

| Source | Spain | UK | Can Klift use it? |
|---|---|---|---|
| [RunSignup's public API](https://runsignup.com/API/races) | 0 | 2 | Races in the US; its terms forbid competing apps |
| [Madrid's open data](https://datos.gob.es/catalogo/l01280796-proximas-carreras-urbanas1) | 2 entries, without place or distance | | CC BY 4.0, but too little |
| [Intervals.icu](https://www.intervals.icu/events/) | 120 | 58 | Written by its users. No terms on using it elsewhere, so it needs a yes |
| [42cal](https://www.42cal.com/terms-directory) | | | Not without written permission |
| Ahotu, Let's Do This, Finishers | many | many | No public API, and they block programs |

Klift's Lambda also has no internet access.

## Decision

**A Run tab, for who runs with Klift.** The iPhone app shows it between Calendar and Progress when the training profile is "Weights and runs" or "Klift plans my runs". With "Weights only",
or without an answer, there are four tabs as before. It has two parts: *Runs* (km a week, statistics, planned and past runs) and *Races* (the calendar of a city, and the scoreboard).

**The races are a list in the repo** (`app/races.py`), served by `GET /races`. The rules:

- A date comes from the organiser's own site or from the city council. A race without a date there is not in the list yet.
- Only facts, and a link to the organiser. The app says when the list was last checked, and sends people to that site before they enter.
- The route asks for a sign-in but never for the database, so looking at races doesn't wake Aurora.

It starts with 11 cities the owner chose: Barcelona, Edinburgh, Glasgow, Leeds, Liverpool, London, Madrid, Málaga, Manchester, Reading and Valencia.

**The city stays on the phone.** The server sends the whole list and never learns which city someone looks at.

**A race is a run of the kind `race`.** It gets a name (`runs.title`, migration 013). `/bootstrap` has `older_races` next to the 400 days of `runs`, because a race counts for ever.
The scoreboard shows real times only. The best time for a distance is the fastest race within 3% of it, since a watch never measures exactly 10 km. Klift never works one out from
another distance (0005).

## Options considered

| Option | For | Against |
|---|---|---|
| **A list by hand** | Right dates, no costs, no contract, works in a Lambda without internet | Only the cities in it; someone has to go through it a few times a year |
| Ask Intervals.icu | More places at once | Waits for an answer; its users type the races in, so dates can be wrong |
| A partner feed, such as Let's Do This | Almost every race | A contract, perhaps money, and internet access for the Lambda |
| Read the listing sites with a program | Many races | Their terms or their blocks say no |
| Only races you add yourself | Nothing to keep up | Doesn't help you find one |
| **A fifth tab, for runners only** | One place for runs; nothing changes for who only lifts | The bar is full; some things are also in Today and Calendar |
| Runs as a part of Progress | Keeps four tabs | Progress is about the past; a plan and a race calendar don't fit there |

## Consequences

- The list gets old. Go through it every three or four months, and in autumn, when most organisers announce the next year. `CHECKED_ON` shows how old it is.
- Málaga and Reading have two and three races: more had no date from the organiser yet.
- A feed can take the place of the list later without a new app: the answer of `GET /races` stays the same.
- An installed app that doesn't know names doesn't send one, and then the name stays.
- The privacy notice (0043) already covers it: a race is one of the runs it names.
- The web app shows none of this, as with runs. Migration 013 only adds. No new AWS resource and no extra cost.
- The iPhone's tab bar can't take a sixth tab. A new part of the app has to go into one of the five.

# 0068. Stretch towards a goal you measure yourself, with fixed rules for each session

- **Status:** Proposed
- **Date:** 2026-12-30
- **Related:** issue #181, klift-ios #122. Builds on [0046](0046-other-activities-count-as-training-days-and-for-the-planner.md) (activities), [0056](0056-gym-days-repeat-every-week.md) (days that repeat),
  [0058](0058-suggest-the-next-small-step.md) (the next small step) and [0027](0027-draw-lifts-as-a-jointed-figure.md) (drawings). Keeps [0005](0005-records-actual-rep-maxes.md): nothing is estimated

## Context

The owner asked for stretching in the app, with a goal such as touching your toes or doing the splits, and a plan that makes progress on it. Klift knew yoga and Pilates as an activity with a name and a
time, and nothing about stretching.

What we read on that day:

- [Ingram 2025](https://pubmed.ncbi.nlm.nih.gov/39614059/), 189 studies, 6654 adults: static stretching works, with no more gain beyond 4 minutes a session or 10 minutes a week. How hard and how often didn't
  matter. People who are less flexible gain more.
- [Warneke 2025](https://pubmed.ncbi.nlm.nih.gov/40513717/), 20 experts: stretching improves how far you can move. It does not improve posture or recovery, build much muscle, or prevent injuries in general. For a lasting
  gain they advise more than we do: at least 3 × 120 s per muscle in a session ([press release](https://www.eurekalert.org/news-releases/1110660)).
- [Chaabene 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6895680/), a review: more than 60 s per muscle just before lifting or jumping costs 4 to 7.5% of strength and power. Up to 60 s costs 1 to 2%.

## Decision

**Three goals:** touch your toes, front split, middle split. One at a time. What you measured stays when you choose another.

**Progress is one number that you measure:** the cm between your fingertips, or your hips, and the floor. 0 is there. For the front split left and right are apart. Klift asks every two weeks, at the end of a
session, so you are always warm. It never says when you will get there.

**What you measured decides which stretches,** in three stages. It uses the better of the last two measurements, so one stiff day doesn't put you back.

| Goal | Stage 1, more than | Stage 2, more than | Stage 3 |
|---|---|---|---|
| Touch your toes | 15 cm | 5 cm | the rest |
| Front split (the side with most to go) | 30 cm | 12 cm | the rest |
| Middle split | 40 cm | 15 cm | the rest |

**How it felt decides how long.** A stage starts with 2 × 30 s for each stretch, on each side. "Easy", or two times "good", makes a hold 10 s longer, up to 60 s. "Too much" makes it 10 s shorter, down to 20 s. After three weeks
without it: 30 s again. With 3 days a week that is 6 to 12 minutes a week for the main muscle.

**When it stands still** (under 2 cm in four weeks), Klift says one thing: that sessions were missed, or, when they weren't, that a day more can help.

**It comes after lifting and running.** On a day with both, stretching is last on Today, and Klift says why when you want to do it before lifting.

**It is not a trained day.** Eight minutes of stretching must not hide that you didn't train, or stop Klift from suggesting a session. The calendar shows it with its own mark. It counts for no muscles, records or minutes.

**Where things are.** The stretches, the stages, the rules and the drawings are in the app (`Stretching.swift`, `Scripts/stretches.js` in klift-ios). The server keeps the goal with its days (`stretch_plans`), the measurements
(`stretch_checks`), and each session as an activity of the kind `stretching`, with its goal, stage, seconds and how it felt in `activities.stretch`. A day that was moved or skipped is a planned workout with `weekly_on`, as for gym days.

**The run planner doesn't look at it,** so `other_days` doesn't know the kind.

## Options considered

| Option | For | Against |
|---|---|---|
| **Stage from a measurement, seconds from how it felt** | Follows the body, and both can be explained in one line | You need a tape measure once in two weeks |
| A plan of so many weeks | Simple, and looks like a plan | Goes on when you don't, and promises a date nobody can keep |
| Measure with the camera | No tape measure | An estimate, on photos of your body |
| Say how far you are in words ("ankles", "shins") | Nothing to measure | Too rough to see a few weeks of work. The app offers them to fill in the cm |
| Stretches as exercises in seconds (ADR 0052) | Exists already: routines, sets and records | Fills the exercise list, and counts as muscle work. Nothing says what comes next |
| Only a kind of activity with a name | Almost no work | No goal and no plan: what was asked for |
| 3 × 120 s, as the experts advise | Closest to their advice | Over 20 minutes a session. Few people keep that up, and Ingram finds no gain beyond 10 minutes a week |
| **`stretch` as JSON in `activities`** | One value, read and written as a whole; only activities of this kind have it | The database only checks that it is an object |

## Consequences

- The cm of the stages, the steps of 10 s, the two weeks, the three weeks and the 2 cm are judgements, not from a study.
- Measuring at home is rough: a few cm more or less from day to day is normal, and the app says so.
- An app from before shows these sessions as "Activity", and doesn't show the days. If it saves one, it becomes another kind and loses its goal.
- A new goal or stretch needs a new version of the app, but no migration: the API checks the goal, the database only that there is one.
- The web app doesn't show any of this yet, like runs and activities.
- Migration 019 adds two tables and a column, and makes two checks wider. No new AWS resource and no extra cost.

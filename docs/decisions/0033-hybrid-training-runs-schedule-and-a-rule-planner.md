# 0033. Log runs, keep a schedule, and plan runs around the gym by fixed rules

- **Status:** Accepted
- **Date:** 2026-12-23
- **Related:** issue #77, ADR 0004 (migrations), ADR 0016 (sessions), ADR 0021 and 0024 (a plan is not training),
  ADR 0023 (copy of the log)

## Context

Many people who lift or do CrossFit also run, and the hard part is fitting both in one week. Klift only knows the gym.
People also want different amounts of help: some only a log, some a finished plan. The runs come from a watch or are
typed in, and later a planned run should be able to go to a watch.

A planner that tells people how far to run can hurt them, so its limits need a reason. What we found:

- Frandsen et al. 2025 ([PMC12421110](https://pmc.ncbi.nlm.nih.gov/articles/PMC12421110)), 5,205 runners: a run more than
  10% longer than the longest of the last 30 days went with more overuse injuries (hazard ratio 1.64 for 10–30%, 2.28 for
  more than double). Growth from week to week showed no link.
- Nielsen et al. 2014 ([PMC4060311](https://pmc.ncbi.nlm.nih.gov/articles/PMC4060311)), 749 new runners: no clear difference
  between a first week under 3 km, of 3–6 km or over 6 km, except with a BMI over 30, where under 3 km did better.

Both only show links, not causes. Most runners in the first were experienced, and the second was small.

## Decision

**Four levels, asked by the app.** `training_profiles.level` is `lifts` (weight journal), `journal` (weights and runs, your own
schedule), `runs` (Klift fits the runs around the gym) or `coach` (AI plans too; not built, its own issue). No row means the
app has not asked yet.

**Own tables.** `runs` stand alone, not in a session. A run from a watch has the watch's id (`source`, `external_id`) and is
stored once; sending it again returns the stored one and keeps the user's changes. `planned_workouts` is the schedule, with
`planned_run_steps` for warm-up, intervals and cool-down. Nothing in the schedule counts as training.

**The planner proposes, the user accepts.** `GET /plan/runs` saves nothing. `POST /planned/batch` saves what was accepted, all or
nothing, and replaces only what Klift planned and is still to do. It never touches what the user planned or what is done.

**Fixed rules, no AI** (`app/planner.py`, a pure function). They are tested over many profiles:

- Week 1 is exactly what you run now; 5 km if you don't run or didn't say.
- No week is more than 10% above the biggest week before it, and every fourth week is 25% lighter.
- No training run is more than 10% longer than your longest run before it. A race can be.
- Every run is at least 2 km, or your longest run now if that is less. When the distance is too short for the runs you asked
  for, there are fewer until it has grown. The minimum wins over the lighter week.
- One hard run a week at most, from three runs a week and with at most three CrossFit days, and away from CrossFit when it can.
- The long run takes a free day, at the weekend if it can. The weeks before a race are shorter.
- Once the log goes back three weeks, the last four weeks of real runs count instead of the profile, also when they are empty.

## Alternatives

- **Store runs as sessions.** One list of training, but a session is made of lifts and WODs, and its records and muscle work
  have nothing to say about a run.
- **Let an AI write the whole plan.** It could adapt more, but it costs money per plan, can't be tested the same way, and Klift's
  Lambda has no internet. The rules can later be the limits an AI has to stay within.
- **Let the first week be at least 8 km.** Simpler and quicker to a goal, but nearly three times as much for someone who runs 3 km.
- **Let the long run grow by 15% a week.** Reaches a half marathon sooner, but passes the 10% in the study.
- **Use logged runs from the first one.** One run of 5 km would count as about 1 km a week.

## Consequences

- Someone who runs little grows slowly. The planner does not check that a goal is within reach: it puts the race in the plan
  even when the training is far too short for it. An app that shows a proposal should say so.
- There is no ceiling on the week's distance, only on the long run.
- Klift doesn't ask for height, so it can't warn people with a BMI over 30.
- After four weeks without logged runs the plan starts again at 5 km, also for someone who ran but didn't log it.
- `/bootstrap` gains `profile`, `runs` and `planned`. Older apps ignore them; the web app's copy of the log gets a new version.
- The web app does not show any of this yet. The iPhone app comes first, in `klift-ios`.
- Migration 007 only adds tables (ADR 0004). No new AWS resource and no extra cost.

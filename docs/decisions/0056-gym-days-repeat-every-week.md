# 0056. Gym days repeat every week, and one date can be different

- **Status:** Accepted
- **Date:** 2026-12-26
- **Related:** issue #159, klift-ios #85. Builds on [0033](0033-hybrid-training-runs-schedule-and-a-rule-planner.md), [0046](0046-other-activities-count-as-training-days-and-for-the-planner.md) and [0047](0047-routines-made-by-fixed-rules.md)

## Context

The training profile (ADR 0033) knows on which weekdays someone lifts, but only the run planner used it. Nothing showed when the next gym session is, and a day
had no routine. The owner asked for three things: gym days in the Calendar for the coming week, a routine for each day, and routines made by Klift for who
wants that. The owner chose that the days repeat every week, and that Klift's routines stay the same for four weeks.

## Decision

**One row per weekday, not one per date.** `gym_days` has the routine of each gym weekday, who chose it (`self` or `klift`) and since when. Which days are gym
days stays in `training_profiles.gym_days`. The app works out the coming weeks itself.

**A row in `planned_workouts` only for a date that is different.** `weekly_on` says which day of the weekly plan it takes the place of: another routine, moved,
skipped or done. There is one per date and kind. Deleting it brings back the usual day. Accepting a run plan leaves these rows alone.

**`PUT /gym-week` saves the whole week at once,** new routines included, or nothing. The app makes the ids of new routines, so sending it again never makes a second one.
Someone without a profile gets one with the level `lifts`.

**Klift's routines for a week are made on the phone by the rules of ADR 0047.** Full body for one to three days; upper and lower body in turn for four; upper, lower, chest and
shoulders, back and arms, and legs for five; the last three twice for six. A seventh day gets no routine. The days share one count of sets, so what had little on one day
comes first on the next, and two days have as few exercises in common as possible. Leg days keep away from the day before a long or hard run when the order allows it.
You see every routine before anything is saved. After four weeks Klift offers other exercises, and changes nothing by itself.

## Options considered

| Option | For | Against |
|---|---|---|
| **One row per weekday, and one for a date that is different** | Goes on for ever; a changed routine shows in every week at once | The app has to put two things together |
| Rows for the coming weeks | One simple list | Has to be filled again and again; a change of routine means changing many rows |
| Plan each week by hand | Nothing new to store | Work every week, which is what the owner wanted to get rid of |
| New exercises every week | More variety | Harder to see if you get stronger |

## Consequences

- An app from before doesn't show the weekly days. It shows the changed dates as normal plans.
- The past of the weekly plan is not kept: a week that is over shows what was done, and not what the plan was then.
- The web app doesn't show it yet: planning is in the iPhone app (ADR 0029 asks for the same rules only where both have it).
- Four weeks is a choice of the owner, not a result of research.
- Deleting a routine leaves its day as a gym day without a routine.
- No new AWS resource and no extra cost. The privacy notice already covers routines, plans and training days.

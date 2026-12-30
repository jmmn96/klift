# 0070. On the iPhone, read other workouts from Apple Health as activities, after a yes of their own

- **Status:** Proposed
- **Date:** 2026-12-30
- **Related:** [klift-ios #126](https://github.com/jmmn96/klift-ios/issues/126). Builds on [0046](0046-other-activities-count-as-training-days-and-for-the-planner.md) (activities),
  [0066](0066-iphone-remember-the-apple-health-choice-after-a-sign-out.md) (the choice is kept), [0043](0043-privacy-notice-and-consent-before-storing.md) (privacy notice)

## Context

The iPhone app reads only runs from Apple Health. Strength training, cycling, yoga and the rest that a watch records have to be typed in, or the calendar shows a rest day.
The permission of iOS for workouts is one for all kinds, so someone who said yes to runs has already let the app read them. They did not say yes to sending them to Klift.

## Decision

**A second switch, off until the person turns it on.** "Read other workouts from Apple Health", also for "Weights only". Who already reads runs is asked once on Today.
With "Weights only", Today asks about other workouts alone, and nothing about runs or sleep is turned on.
The app reads the last eight weeks and new ones when it is opened.

**Each workout becomes an activity** (0046) with the day, the duration and the kind: cycling, swimming, yoga, pilates, stretching, or something else with its plain name,
and the note "From Apple Health". The activity's id is the workout's id, so `PUT /activities/{id}` stores it once. The server does not change.

**Left out:** runs (they have their own way in), walks, wheelchair paces, cooldown and recovery; anything under 5 minutes or over 72 hours; a workout that overlaps another one
(a second watch); a kind that was typed in for that day; one that was deleted in Klift; and strength, HIIT, cross or core training that overlaps a Klift session with a lift
or WOD, or is on a day with such a session that has no times.

## Options considered

| Option | For | Against |
|---|---|---|
| **A switch of its own** | Nothing new is sent without a yes | One more switch and one more question |
| The same switch as runs | Simple | Turns "yes to runs" into "yes to everything" |
| Strength training as a Klift session | It would be in the training week as lifting | A session is made of lifts and WODs; Health has neither |
| A field for the source on the server | A clean way to know what came from Health | A migration, and the id already stops doubles |

## Consequences

- An activity counts as a trained day and for nothing else: no muscles, no records.
- The same session can come in twice if the watch's workout is read before the lifts are logged in Klift. The person can delete the activity, and it stays away, also when the switch is turned off and on.
- The ids of deleted ones are kept on the phone with those of deleted runs, also after a sign-out (0066).
- Two workouts of one kind on a day, such as two bike rides, both come in. An activity counts as typed in when no workout of those read has its id.
- The privacy notice names the day, duration and kind of other workouts. The app asks for no new permission of iOS.

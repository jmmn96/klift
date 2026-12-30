# 0031. On the iPhone, log one set at a time and start from the body

- **Status:** Accepted; for the iPhone app changed by [0069](0069-iphone-the-session-is-one-list-and-lifts-are-sent-later.md)
- **Date:** 2026-12-22
- **Related:** [klift-ios #11](https://github.com/jmmn96/klift-ios/issues/11), ADR 0014 (muscles), ADR 0021 (suggested
  sets), ADR 0028 (first screen), ADR 0029

## Context

The iPhone app copied the web app's screens (ADR 0029). The lift editor was a list of sets with small fields,
hard to read and hit between lifts. The first screen led with the week, while the owner looks at the muscle
map most. Four directions were drawn; the owner chose to try "one set at a time" for logging together with
"start from the body" for the first screen.

Apple's guidance for workouts asks for large, high-contrast text, controls that are easy to hit, and a look
that clearly differs while a workout runs.

## Decision

- **Logging.** One set fills a dark screen: weight, loaded bar, reps and one main button. After the tick, the
  rest fills the screen, with an optional RPE for the set just done and the next set. The main button stays in
  the same place on both. The list of all sets is one tap away and can do everything it could before. The rules
  for what is saved don't change (ADR 0021).
- **First screen.** It shows the last 7 days on the body and names up to three muscles that are due.
- **Due** means: less than half of the 15 sets a week of ADR 0014 in the last 7 days, and trained at least once in
  the last 6 weeks. The least worked come first. A muscle you never train is a choice, not a gap.
- **The suggestion** is a routine or a named session of the last six weeks: the one that works most of the due
  muscles. Klift does not invent a session, a weight or a number of sets.
- This is the iPhone app only. The web app keeps its screens and the same rules.

## Options considered

| Option | For | Against |
|---|---|---|
| **One set at a time + body first** | Biggest text and buttons; answers "what should I train?" | The rest of the lift is one tap away |
| The whole session as a scoreboard | Everything in view | Smaller numbers and buttons |
| A logbook with wheels | No keyboard | One more tap for every set |
| Keep the web's list | Same on both | Small fields at the gym |
| Suggest what to train from a programme | More complete advice | Klift would have to coach; a different product |

## Consequences

- The two apps look different while logging. The rules stay the same, and so does what is saved.
- "Due" counts sets, not soreness or load. If its advice is wrong too often, change the numbers here first.
- Revisit after some weeks of training with it, before the web app gets anything of it.

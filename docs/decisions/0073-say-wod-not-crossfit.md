# 0073. Say WOD, never CrossFit, in what people see

- **Status:** Accepted
- **Date:** 2027-01-01
- **Related:** [#187](https://github.com/jmmn96/klift/issues/187), [klift-ios #139](https://github.com/jmmn96/klift-ios/issues/139).
  Changes the name used in [0033](0033-hybrid-training-runs-schedule-and-a-rule-planner.md) and [0046](0046-other-activities-count-as-training-days-and-for-the-planner.md)

## Context

CrossFit is a registered trademark. Its owner's terms ask for written permission, and it goes to court over the name. Apple can also take down an app over a
trademark complaint. Klift has no permission. It used the name for a kind of training day, and in the description of the web app.

## Decision

**What people see says WOD**: the apps, the web app's description, the README and the App Store text. The owner chose it.

**`crossfit` stays in the code, the API and the database** (`kind`, `crossfit_days`). Nobody sees it there, and installed apps read and write it.

**Saved titles stay as they are.** A session that was called "CrossFit" keeps its title: it is the person's own log, and they can type what they like.

## Options considered

| Option | For | Against |
|---|---|---|
| WOD (chosen) | Short, and the apps already say it for the workouts | New to who has never done one |
| Functional fitness | A general name | Long for a row or a button |
| Keep CrossFit, with a line that Klift isn't connected to it | The word people know | No permission; a complaint could take the app down |
| Rename the value in the API too | One word everywhere | A migration, and installed apps would break |

## Consequences

A new screen, text or store description must not bring the name back. HYROX is a brand name too: [0075](0075-say-functional-fitness-not-a-brand-name.md) decides on that one.

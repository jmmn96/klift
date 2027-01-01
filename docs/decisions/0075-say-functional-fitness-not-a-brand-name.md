# 0075. Say functional fitness, never HYROX, and keep both brand names out of the code

- **Status:** Accepted
- **Date:** 2027-01-01
- **Related:** [#190](https://github.com/jmmn96/klift/issues/190), [klift-ios #144](https://github.com/jmmn96/klift-ios/issues/144). Extends [0073](0073-say-wod-not-crossfit.md), which left this open; [0046](0046-other-activities-count-as-training-days-and-for-the-planner.md) (activities)

## Context

HYROX is the brand of a race series. Klift showed it as a kind of training, without permission, for the same risk as in 0073. The names CrossFit and HYROX were also still in comments,
in names in the code, in older decision records and in what the iPhone tells Apple's on-device model.

## Decision

**What people see says "Functional fitness".** It counts as before: a trained day that leaves tired legs. The owner asked for "functional fitness" or "HIIT".

**The names go from the code and the records too.** The Swift names are `.functional`, `.wod` and `wodDays`. Older records have another word and the same decision.

**The stored values stay:** `hyrox`, `crossfit` and `crossfit_days` in the API, the database and its migrations. Installed apps read and write them. 0073 and this record name the brands to explain the rule.

## Options considered

| Option | For | Against |
|---|---|---|
| **Functional fitness** | A general name for this training | Longer |
| HIIT | Short | A HIIT workout from Apple Health already comes in with that name, as something else |
| Rename the stored values too | The names are gone everywhere | A migration, and installed apps would break |

## Consequences

Days and activities that were saved as HYROX show the new name by themselves. A title someone typed stays as it is. The instructions of the on-device model changed by a few words: run
`Scripts/wods.swift` on a Mac with Apple Intelligence before the next release.

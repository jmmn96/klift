# 0014. Store target muscles per exercise and show a muscle map counted in working sets

- **Status:** Accepted
- **Date:** 2026-12-21
- **Related:** branch `muscle-map`

## Context

Klift logs lifts but cannot show which muscles the training hits. We want every exercise to
list the muscles it works (primary and secondary), and a body diagram, male or female, coloured
from white (not worked) to red (worked a lot).

Until now the app knew only a user's Cognito `sub` and email. WOD results are free text with no
link to exercises. About 190 built-in exercises exist, and users can create their own.

## Decision

**Data.** `exercises` gains two `text[]` columns, `primary_muscles` and `secondary_muscles`.
They hold keys from a fixed list of 18 groups in `app/muscles.py`: chest, front_delts,
side_delts, rear_delts, traps, lats, upper_back, lower_back, biceps, triceps, forearms, abs,
obliques, glutes, quads, hamstrings, adductors, calves. The API validates the keys; the
database does not, so adding a group later needs no migration. Built-in exercises get their
muscles from `app/muscles.py` on every migrate run. Custom exercises may have muscles; they are
optional and the owner can edit them.

A new table, `user_settings`, holds one row per user. Its only setting so far is `body_type`
(`male` or `female`, or unset), which picks the diagram.

**Counting rule (a product rule).** Muscle work is counted in working sets of logged lifts:

- warm-up sets are ignored;
- each set adds 1 to every primary muscle and 0.5 to every secondary muscle;
- a set marked L or R counts as half, so a left and a right set make one set;
- WOD results do not count.

**Colour scale.** The colour is fixed, not relative: 0 sets is white and 15 sets per week or
more is full red (`#d7261e`), with a straight blend between. For a longer window the target
scales with its length: 15 × days / 7. The view offers 7, 30 and 90 days.

The browser computes the map from the entries `/bootstrap` already returns, so first load stays
one call.

## Options considered

| Option | For | Against |
|---|---|---|
| `text[]` columns on `exercises` (chosen) | Same pattern as `aliases`; one upsert statement; new groups need no migration | No foreign key; values are checked in code only |
| Join table `exercise_muscles` with a `muscles` lookup table | Database checks each value; easy to query per muscle | Two more tables; the catalogue upsert needs delete-and-insert; more than 18 groups need |
| Volume (kg × reps) instead of sets | Rewards heavier work | Bodyweight sets log 0 kg, so pull-ups, dips and pistols would never count |
| Colour relative to the user's top muscle | Always shows a full range | A light week looks as red as a hard one; it can't show whether a muscle got enough work |
| Body type as a Cognito custom attribute | No new table | Custom attributes can never be removed; users can't change it in the app; needs token changes |
| Body type stored in the browser only | No server change | Lost on a new device or browser |

## Consequences

- Every built-in exercise must have at least one primary muscle. A test checks this, so a new
  catalogue entry without muscles fails CI.
- The muscle list is now part of the API. Removing or renaming a key would break saved custom
  exercises: add keys, never rename them.
- The 15-sets target suits hypertrophy guidance (10–20 sets per muscle per week). Heavy
  weightlifting weeks will turn the legs and traps full red. That's expected, not a bug.
- WOD work is invisible on the map. Counting it would need WOD results linked to exercises and
  rep counts, which is a separate decision.
- `user_settings` is where future per-user preferences go, rather than in the browser.

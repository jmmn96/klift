# 0005. Records show real rep maxes, never estimated 1RMs

- **Status:** Accepted
- **Date:** 2026-12-15
- **Related:** `app/api.py` (records endpoint), `web/app.js` (Records view)

## Context

Most lifting apps show an estimated one-rep max (Epley, Brzycki and similar formulas).
These formulas are poor for the Olympic lifts. Snatch and clean & jerk are limited by
technique and speed, not by how many reps you can grind out, and the estimates drift further
above about 5 reps. Jose's training plan also uses RPE-based loading and never calculates
working weights from percentages of an estimate.

## Decision

- The Records view shows the heaviest working set actually logged for each rep count, with
  its date and RPE. Warm-up sets are ignored.
- The percentage table is for CrossFit class work ("5 × 2 at 75%"). Its base is the best
  single actually logged, and the user can type a different base. It also shows the plates for each side.
- No formula-based 1RM anywhere in the app or the API.

## Options considered

| Option | For | Against |
|---|---|---|
| **Actual rep maxes only** | Honest; matches how weightlifters track PRs | No headline 1RM until you test a single |
| Estimated 1RM from any set | One number to watch | Misleading for Olympic lifts and high reps |
| Both, side by side | Choice | Two numbers that disagree; the estimate gets used anyway |

## Consequences

- A lift with no logged single has an empty percentage base until you type one.
- Volume (kg × reps) and top set per session still show progress between true maxes.

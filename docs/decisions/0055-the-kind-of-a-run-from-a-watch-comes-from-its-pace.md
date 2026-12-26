# 0055. Give a run from a watch its kind from its distance and pace

- **Status:** Proposed
- **Date:** 2026-12-26
- **Related:** issue #157; adds to ADR 0033 (runs) and 0035 (paces); ADR 0004, 0051

## Context

Apple Health says that something was a run, not what kind. Klift called each one "Easy run", unless a run was planned that day. The owner's 5 km at
4:45 /km and his 16 km were both easy runs in the log.

It is more than a name. Paces can come from the runs of the last six weeks, and every easy run is read as easy (0035). A fast run that is called
easy makes someone look fitter than they are, so the next plan is too fast. A tempo run also counts as more leg work (0051).

What we found on 2026-12-26: a long run is usually described as 90 minutes or more ([Running Magazine](https://runningmagazine.ca/?p=99607)), or as 25 to 30% of
the week as a ceiling ([Outside](https://www.outsideonline.com/health/running/training-advice/running-101/mastering-the-long-run/?scope=anon)). We found no official
description of how Garmin or Strava name a run by themselves.

## Decision

The server looks at a run from a watch that comes in as `easy` (`pace.kind_of`, `app/run_kinds.py`), next to that person's six weeks before it:

1. **Long:** at least 80% of the longest run, and at least 60 minutes. A race is no measure. Without an earlier run, the longest run from the profile
   counts; without that too, 90 minutes.
2. **Tempo:** faster than halfway between the easy and the tempo pace (0035: from the goal time, else from the runs).
3. **Easy:** everything else, and every run that isn't long when there are no paces yet.

A run that the app sends as long, tempo, intervals or race was planned that way, and stays so. A run typed in by hand keeps the kind that was chosen.

**Runs that are in the log already** get their kind once, when the version with this rule is deployed. `runs.kind_checked` (migration 015) says that Klift or the user
looked at a run: after that, only the user changes its kind. A deploy also looks at runs that the version before it wrote at that moment.

The owner chose the measure for a long run, the halfway point, and that old runs change by themselves.

## Options considered

| Option | For | Against |
|---|---|---|
| **A long run next to your own longest** | Fits a beginner and a marathon runner | 80% and 60 minutes are a judgement |
| 90 minutes or more | The usual words for it | Someone training for 10 km never has a long run |
| 15 km or more | Simple | The same |
| **Halfway to the tempo pace** | An easy run on a good day stays easy | A run just under it is called easy too |
| Everything faster than the easy pace | Strict | Many easy runs would be tempo, and count as more leg work |
| A new kind between easy and tempo | More exact | A change of the database, and older apps would show it as "Run" |
| Show the old runs first, and ask | Nothing changes without a tap | One more screen, for something that can be changed by hand |
| **The rule on the server** | One place; works with the app that is installed now | The app can't show the kind before the run is saved |

## Consequences

- A watch gives one average. Intervals that were not planned look like a tempo run at best, and hills and heat make a run look easier than it was.
- A run that someone had set to easy themselves before this version can change once: there was no way to tell. They can set it back, and then it stays.
- The paces of the next plan can get slower for someone whose fast runs were read as easy. The plan that is accepted already doesn't change.
- With a goal time that is too fast, fewer runs are called tempo.
- No new AWS resource and no extra cost.

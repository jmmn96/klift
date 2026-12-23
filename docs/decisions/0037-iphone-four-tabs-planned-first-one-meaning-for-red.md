# 0037. On the iPhone, use four tabs, start from what is planned, and give red a fixed meaning

- **Status:** Proposed
- **Date:** 2026-12-23
- **Related:** [klift-ios #24](https://github.com/jmmn96/klift-ios/issues/24) (first of four steps). For the iPhone app this changes
  the tabs of [0028](0028-train-first-screen-and-exercises-tab.md) and [0029](0029-iphone-app-does-what-the-web-app-does.md) and the first screen of [0031](0031-iphone-log-one-set-at-a-time-start-from-the-body.md)

## Context

The set screen of 0031 has its own look: dark, large condensed numbers, a loaded bar. The other screens stayed plain
lists. On the first screen you scroll past the week, the schedule and the body map before you can start. Five tabs
fill the bar, while runs and a schedule (0033) still need a place.

Red marks links, buttons, selected tabs, records, errors and work done. Apple's Human Interface Guidelines say not to use one
colour for different things. Red text has a contrast of 3.4:1 on a dark card, and the minimum for normal text is 4.5:1.

A prototype of the new screens was compared with the current app on the same data. The owner decided the points below.

## Decision

For the iPhone app only:

- **Four tabs:** Today, Calendar, Progress and Library. Calendar joins History, the week and the schedule. Progress joins
  Records and Body. Library has the exercises, routines and WODs.
- **Today starts from the plan.** First comes what is planned for today, a gym session or a run. On a day with nothing
  planned, Klift's suggestion takes that place (the rules of 0031 don't change). The muscles that are due come second.
- **Red has two meanings:** what to do now (one main button on a screen, the current set, today) and work done on the body
  map. Links and other controls have the accent colour, black in light mode and white in dark mode. Plate colours
  are only for weights. The system's red stays for deleting and for problems, which also have a symbol.
- **Filled is done, outlined is planned,** for sets, days and runs, as on the set cells.
- **An open session is dark** in both modes and shows its time. Finishing it shows a summary, with real records only (0005).

It is built in four steps that each leave a working app: colours and numbers; Today, the open session and the summary; Calendar;
Progress and Library with the change to four tabs.

## Options considered

| Option | For | Against |
|---|---|---|
| **Four tabs** | Past and planned training in one place; room for the run plan | Records and Body are no longer one tap away |
| Keep five tabs | Nothing to learn again | History, week and schedule stay in three places |
| **Plan first, suggestion on an empty day** | Start is on the first screen; follows what you decided yourself | The body is no longer the first thing you see |
| Keep the body first | Answers "what should I train?" | The question is already answered on a planned day |
| **Red on the body means worked** | What it means today, also in the web app | Red keeps two meanings |
| Red on the body means due | One meaning for red | The opposite of what the owner is used to |

## Consequences

- The two apps look less alike. The rules and the data stay the same, and the web app keeps 0028.
- New screens must use the shared helpers for the main button, weights and problems, or red spreads again.
- The accent colour is white in dark mode: a filled button needs dark text there.
- Look again if finding a record or the body weight takes too many taps after some weeks of use.

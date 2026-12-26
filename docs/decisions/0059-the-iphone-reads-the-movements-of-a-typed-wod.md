# 0059. On the iPhone, read the movements of a typed WOD with Apple's model, and let rules choose the muscles

- **Status:** Accepted
- **Date:** 2026-12-26
- **Related:** #164, klift-ios #91 and #92. Builds on [0048](0048-wods-count-on-the-muscle-map.md) (WODs on the muscle map) and
  [0038](0038-check-in-rules-decide-on-device-model-reads.md) (the model reads, rules decide)

## Context

A built-in WOD counts on the muscle map by its movements (0048). One you type in counts only when you choose its muscles by hand. That is up to 12 taps after a
workout, so most typed WODs count for nothing. The owner asked on 26 December 2026 to have the iPhone read the exercises and reps from the text.

Klift has the answers to test this with: the text of 103 built-in WODs, with their movements listed by hand. On a Mac (macOS 27.3) the model found 301 of their 307
movements and added one that wasn't there. We tuned the prompt on those texts and on 25 of our own. On 16 new texts it then found 42 of 44, but only 12 of 15 totals were right:
it took weights ("100/70") for reps and "1k run" for one metre. So weights are left out and distances written in metres before the model sees the text, and
a scheme such as 21-15-9 is taken from the text itself. On 12 more new texts it found all 28 movements, and 15 of 18 totals.

## Decision

**The model only reads.** On an iPhone with Apple Intelligence, Apple's on-device model turns the text into movements, each with its reps, metres, calories or seconds.
It never names a muscle.

**Rules choose the muscles.** Names are matched to Klift's exercises and a list of WOD words ("T2B", "cal row"). Then the rule of 0048 applies, with one change: a movement counts by
its amount, not always the same. The amount is divided by a normal set of that movement (5 pull-ups, 15 air squats, 400 m of running), and stays between half and double
the average of the WOD. So 5 pull-ups and 15 squats weigh the same, and one heavy clean next to many squats still counts. When an amount is missing, all movements count the same, as in 0048.

**A WOD still counts as 3 to 6 sets** (0048). The reps say which muscles did the work, not how many sets it was.

**Your own choice wins.** The editor shows what was read and what it didn't recognise. Muscles chosen by hand, or saved before, are never replaced unless you ask for it.

**Nothing new is sent or stored.** The text goes to no other service. The server gets the muscles in the fields it has, so the web app shows them too. When reading fails or takes
longer than 8 seconds, the WOD is saved without muscles.

**Today shows the muscles you used** in the last 7 days, most first, under "Muscles used". It listed the ones with little work, under "Due", next to a body that shows the work. Those still
decide what Klift suggests.

## Options considered

| Option | For | Against |
|---|---|---|
| **The model reads, rules choose** | Understands messy text; the rules can be tested, and are the same for each WOD | Only on iPhones with Apple Intelligence, from iOS 26 |
| The model names the muscles | Less code | Can't be checked, and may differ each time; did worse in 0038 |
| Only search the text for known names | Works on every iPhone, always the same | Misses other spellings and languages, and takes "rest" or "scale to" lines for work |
| A model on a server | Better reading | The text leaves the phone, costs money for each WOD, and the Lambda has no internet |
| Weigh movements by plain reps | Simple | Light movements always win (0048) |
| Work out the number of sets from the reps | Closer for some WODs | Looks more exact than it is, needs a change in both apps and the database, and changes a rule the owner chose |

## Consequences

- Without Apple Intelligence, and in the web app, you still choose the muscles by hand.
- WODs typed in before stay as they are. For one without muscles the editor has a button that reads it.
- The model can miss a movement or a round, so the app shows what it read and says to check it. Apple can change it: `Scripts/wods.swift` in klift-ios measures it again.
- The normal sets are our own judgement, not research. They are in `WodMoves.swift`, with tests.
- A built-in WOD and the same one typed in can get different muscles, because only the second is weighed: for 34 of the 103 the primary muscles are not all the same. Weighing the
  built-in ones too would change the map of past weeks, so that is a decision of its own.
- No change to the API, the database or AWS, and no cost.

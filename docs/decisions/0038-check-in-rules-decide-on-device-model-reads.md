# 0038. On the iPhone, change today's run to how you are: rules decide, an on-device model only reads your words

- **Status:** Accepted; that only today's run changes is changed by [0077](0077-the-next-runs-follow-the-check-in.md)
- **Date:** 2026-12-23
- **Related:** issue #88, klift-ios #22; ADR 0033 to 0036 (the run plan), 0016 (the log)

## Context

The run plan (ADR 0033) knows distances, days and paces. It doesn't know that someone slept four hours or squatted heavy yesterday. The owner
wants the plan to follow sleep, HRV, soreness and the gym, and wants to try Apple's on-device model for it.

What we found on 2026-12-23:

- **What there is.** Garmin shares sleep with Apple Health, but [not HRV](https://support.garmin.com/en-IN/?faq=lK5FPB9iPF5PXFkIpFlFPA).
  How heavy the gym was is in Klift's own log. Soreness only the runner knows. In a [review of 56 studies](https://pmc.ncbi.nlm.nih.gov/articles/PMC4789708)
  what athletes said about themselves followed training load better than common measurements.
- **Two small experiments** with Apple's model on a Mac (macOS 26.5), with made-up cases and answers we chose ourselves. When the model chose what
  to do from a list of safe options, it was right on 14 of 20 mornings; a simple rule was right on 17. It gave reasons that were not true, such
  as soreness on a normal day. When it only turned a runner's words into facts, 95 of 100 facts were right, in English and Spanish. It missed
  no pain or illness; most mistakes were too careful, such as "very sore" read as pain.

## Decision

**Rules decide** (`CheckIn.swift` in klift-ios). They propose for today's run: keep it, an easy run instead of a hard one, 30% shorter, another
day later this week, or rest. The runner accepts it, picks another one, or closes it. Only today's run changes. It never gets longer, faster or harder.

- Pain or illness always means rest.
- Signs are: very sore legs, a night under 5 hours, and before a hard or long run also a leg day that was heavy, or a short night (under 6 hours,
  or 1.5 less than usual) when tired or before a hard run. One sign makes a hard run easy, or a long or easy run shorter, or moves a hard or long
  run. Two signs move it, or mean rest.
- A moved run goes to a free day this week. A hard or long one keeps a day between it and the next one, and stays off WOD days.
- When there is less time, the run becomes what fits at the easy pace.

**Heavy is measured against yourself:** a quarter more leg sets than your middle leg day of six weeks, or a set at RPE 8.5 or more. With fewer than
three leg days, 10 sets. A WOD is medium, because Klift doesn't know its muscles.

**The model only reads.** On an iPhone with Apple Intelligence it fills in the same answers one can tap. The app lists what it filled in before it
counts. It never takes away an answer that was tapped, and never writes the reason.

**It stays on the phone.** Sleep, the answers and the words are not sent, not stored and not logged. The server only gets the changed run, as with
any other change. Sleep has its own switch and permission.

## Alternatives

- **The model decides.** Did worse than the rule, and its reasons were sometimes made up.
- **The model picks from what the rules allow.** Safe, but this is what scored 14 of 20.
- **A model on a server** (Claude). Probably better, but health data would leave the phone, it costs money for each use, and Klift's Lambda has
  no internet.
- **HRV typed in by hand.** One more question every morning. It can be added later.
- **Change the coming weeks too.** Harder to predict and to test. Today first.

## Consequences

- Every number here is a judgement, not research. They are in one file, with tests.
- The experiments are small and we wrote the answers ourselves. `Scripts/feelings.swift` in klift-ios runs the second one again, for example
  after a new iOS version, because Apple can change the model.
- Without Apple Intelligence, without Apple Health or on iOS 18, everything can be tapped.
- Klift can't learn from the check-ins, because it doesn't keep them.
- It is no medical advice, and the app says so.
- No change to the API, the database or AWS, and no cost.

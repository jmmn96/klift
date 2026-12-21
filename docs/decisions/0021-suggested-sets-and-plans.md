# 0021. Fill in the sets from last time; save only the ones ticked or typed

- **Status:** Accepted
- **Date:** 2026-12-21
- **Related:** issues #25 and #27, ADR 0016 (sessions), ADR 0019 (a set's ✓ starts the rest)

## Context

Logging a lift meant typing every weight and rep, with the numbers from last time shown only as
text. Most sets repeat last time or add a little, so the app can fill them in. But a filled-in
set that was never done must not end up in the log: records are real lifts (ADR 0005).

ADR 0019 left this open: "If done ever has to mean something in the log (for example, planned
against completed sets), that is a new decision."

## Decision

**Suggestions.** Picking an exercise for a new lift fills in the sets of the last time it was
logged, without their RPE. They are shown faded. A suggested set is saved only when the user
ticks it (✓) or types in one of its fields. Changing the weight with the plates or the −/+
buttons does not count as doing it. The save button says how many sets it will save. Leaving the
editor with nothing ticked or typed saves nothing.

Changing the weight of the set in hand also changes the suggested sets after it that had the
same weight and the same warm-up mark, until they are ticked.

**Repeating a session.** Repeat starts a session with the same title and lists the lifts of the
old one as a plan. The plan is a list of exercises in `localStorage` for one session. The server
never sees it, and an exercise leaves the list when it is logged or skipped.

A tick is still not stored with the lift. It only decides what is saved.

## Options considered

| Option | For | Against |
|---|---|---|
| Suggestions saved only when ticked or typed (chosen) | One tap per set; nothing undone reaches the log | Two ways to count a set: the faded look and the button's count have to make it clear |
| Save every filled-in set | Simplest rule | Sets that were never lifted become records |
| Save only ticked sets | One clear rule | Loses sets that people type without ticking, as they did until now |
| Store plans on the server | Follows the user to another device; a base for programmes | New tables and API for a list that lives for an hour; revisit it with real programmes |

## Consequences

- A lift like last time takes one tap per set, plus Save.
- An abandoned plan leaves nothing behind. It does not follow the user to another device.
- If Klift gets training programmes, planned sets will need their own tables, and this rule
  (a plan is not training until it is done) should carry over.

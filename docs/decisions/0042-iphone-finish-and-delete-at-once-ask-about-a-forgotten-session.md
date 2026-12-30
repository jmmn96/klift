# 0042. On the iPhone, finish and delete a session at once, and ask about a forgotten one

- **Status:** Accepted; lifts are sent later too since [0069](0069-iphone-the-session-is-one-list-and-lifts-are-sent-later.md)
- **Date:** 2026-12-23
- **Related:** [klift-ios #37](https://github.com/jmmn96/klift-ios/issues/37). For the iPhone app this makes an exception to
  [0023](0023-copy-of-the-log-on-the-device.md) and [0032](0032-iphone-drawings-from-the-web-app-and-a-copy-of-the-log.md): a change waits for the fresh log. [0001](0001-hosting-lambda-aurora-serverless.md): the database sleeps

## Context

A session stayed open for 20 hours. Ending it took most of a minute, because the app waits for the fresh log before any
change and the database was asleep. The log of the server shows 23.5 s for the first answer and 0.2 s for the change itself.

Two rules caused this. The end of a session is always the moment you tap Finish, so finishing it then would have saved a
20-hour session. And a change made on an old copy can be lost under the answer that is still on its way, so all of them wait.

That risk is real for a lift, which the server gives its id. It is small for finishing and deleting a session: both name
something that exists, and doing them twice gives the same result.

## Decision

**Finish and Delete show their result at once.** The app keeps the change in a file on the phone (`Unsent`), shows the log as if it had
arrived, and sends it until the server has it: with the app open, for about half a minute after you leave it, and the next time it
opens. While it waits, the screen says that it is not saved yet. Before it sends, it looks at the session on the server:

- Finish changes only the end. Title, notes and times from another device stay, and so does an end it already has.
- Delete does nothing when the session has a lift or WOD that this phone did not show. The app says so and shows the session again.
- The end is the moment you tapped, not the moment it arrived.

Every other change still waits for the fresh log, and first for these.

**After 3 hours without a new lift or WOD, Klift asks "Still training?"**: finish at the time of the last one, carry on, or delete. Carry on
stops the question for another 3 hours. A lift saved after the quiet hours does not count as going on, because it may be yesterday's. With
nothing logged, there is no end to suggest: delete or carry on. After 24 hours a session is not open any more, as before.

## Options considered

| Option | For | Against |
|---|---|---|
| **Only Finish and Delete at once** | The two that end a visit; safe to send twice; small | Two kinds of changes: some wait, some don't |
| Every change at once, sent later | Log a whole session without a connection | New lifts have no id until the server gives one; two devices can change the same thing. Still a project of its own (0032) |
| Keep waiting, and say so better | No new rules | Up to half a minute at the end of a session, for a change of 0.2 s |
| Keep the database awake | Everything is fast | About $51 a month against $2–5 (0023) |
| **Ask after 3 quiet hours** | Longer than a session with a break; asks the same evening | One more question for a rare session of over 3 hours without anything logged |
| Finish a forgotten session by itself | No question | Klift would decide when you stopped training |

## Consequences

- A finished or deleted session can be on the phone and not yet on the server. Another device then still shows it as it was.
- Signing out before it arrives loses that change, as it does an unsaved lift.
- If the app is closed for good before it was sent, it goes out the next time the app opens, not before.
- The web app keeps its rules: it waits for the fresh log and does not ask.
- If more changes should work without a connection, `Unsent` is the place to start, and they need ids made on the phone.

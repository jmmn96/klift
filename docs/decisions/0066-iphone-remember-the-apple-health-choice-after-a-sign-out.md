# 0066. On the iPhone, remember the choice about Apple Health after a sign-out, for the same person only

- **Status:** Accepted
- **Date:** 2026-12-29
- **Related:** [klift-ios #112](https://github.com/jmmn96/klift-ios/issues/112). Makes one exception to the rule that a sign-out clears the phone
  ([0023](0023-copy-of-the-log-on-the-device.md), [0026](0026-iphone-app-in-swiftui.md)); [0038](0038-check-in-rules-decide-on-device-model-reads.md) (sleep)

## Context

Two switches decide if the iPhone app reads runs and sleep from Apple Health. They are kept on the phone, because the permission of iOS belongs to the phone too.
A sign-out turned them off, and after a fresh install they were off as well. Nothing said so: the owner found out when their sleep was missing.

## Decision

**At a sign-out the app keeps one small file:** the id of the account, the two switches, if they were ever answered, and the ids of runs from Apple Health that the person
deleted in Klift. Without those ids the deleted runs would come back with the switch.

**It is for the same person only.** When they sign in again it is put back and the file is deleted. When someone else signs in it is deleted and not used. "Delete all data" and
"Delete account" delete it. It has no runs, no sleep, no tokens and no email address in it, and is never sent or put in a backup.

**Where it was never answered, Today asks once,** after the main card and only for people who run: "Turn on" does both with one question of iOS, "Not now" closes the card.

## Options considered

| Option | For | Against |
|---|---|---|
| **A file on the phone, by account** | Works offline; nothing new on the server | An account id stays on the phone after a sign-out |
| Ask again after every sign-in | Nothing stays | The same question again, for someone who answered it |
| A setting in the account | Also there on a new iPhone | The permission of iOS is not, so the switch would say something that isn't true |

## Consequences

- The sign-out text in Settings says that this choice is remembered.
- iOS doesn't tell an app if reading was refused. A switch can be on while nothing comes in, as before.
- A new iPhone or a fresh install asks once.

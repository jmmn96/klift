# 0029. The iPhone app does everything the web app does, by the same rules

- **Status:** Accepted
- **Date:** 2026-12-22
- **Related:** issue #61, [klift-ios #3](https://github.com/jmmn96/klift-ios/issues/3) to
  [#6](https://github.com/jmmn96/klift-ios/issues/6), ADR 0026 (this replaces its first-version scope), ADR 0028

## Context

ADR 0026 kept the first version of the iPhone app small: sign in, log lifts, a rest timer and read-only
history. WODs, routines, records and the muscle map would stay on the web until that worked in the gym.
Sign-in and logging now work on the phone, and the owner wants one app there, not an app for lifts and a
website for the rest.

## Decision

- The iPhone app gets every feature of the web app. Any session can be changed on it, not only today's.
- It has the same five tabs as the web app (ADR 0028), built with the system's own bars, lists and
  charts. From iOS 26 the system draws those in Liquid Glass; on iOS 18, the oldest version, they look
  like that system. Klift draws only what is its own: the loaded bar, the muscle map and the lifts.
- It is built in four parts, each usable without the next: the tabs with records, exercises and body;
  WODs, plans and routines; the rest timer with its lock-screen alert; and then the copy for opening
  without a connection, the moving drawings, record sharing and CSV.
- The product rules are the ones in these ADRs. The Swift code is a second copy of rules that live in
  `web/*.js`. A change to a rule changes both apps, with a test in `klift-ios`.
- The rest of ADR 0026 stands: SwiftUI, its own repo, the same Cognito client, `klift://auth`.

## Options considered

| Option | For | Against |
|---|---|---|
| **Everything, in native screens** | One app at the gym; system look, accessibility and Dynamic Type for free | Two front ends to keep the same |
| Lifts only, as in ADR 0026 | Least to maintain | Two places to look on the phone |
| Show the web app inside the native app for the rest | No second copy of the screens | Two looks and two sign-ins in one app; App Review dislikes wrapped websites |
| Draw our own glass bars | The same look on iOS 18 | Work and upkeep for what the system does by itself |
| Move the rules to the API so both apps share them | One copy | A call for every tap of −/+; nothing works while the database sleeps |

## Consequences

- A new feature or rule costs work twice. A feature may come to one app first, but a rule may not differ.
- The API stays as it is. It still only gets additions (ADR 0026).
- Revisit moving a rule to the API when the two copies are found to disagree.

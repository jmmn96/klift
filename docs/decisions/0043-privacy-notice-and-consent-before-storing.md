# 0043. Ask for age, country and consent before anything is stored

- **Status:** Accepted
- **Date:** 2026-12-24
- **Related:** issue #96, #51; ADR 0009 (public repo), ADR 0026 (installed apps lag behind), ADR 0041 (export and delete)

## Context

Klift will be offered to other people, first in the United Kingdom and Spain. Training, bodyweight and heart rate can say something about
someone's health, so storing them needs explicit consent in both countries. The age at which someone can agree by themselves is 13 in the
UK and 14 in Spain, where a law to raise it to 16 is being prepared.

## Decision

- **16 or older, in the UK or Spain.** The owner decided both.
- **`web/privacy.html`** is the notice, in English and Spanish, readable without signing in. It has a version, which is also in
  `app/consent.py`. It holds the owner's name and contact address: the one place in this repo with personal data, because a notice
  must say who is responsible.
- **Two boxes, both empty at first:** one for age and country, one for storing training, bodyweight and heart rate. No date of birth and no
  country is kept, only which version someone agreed to and when (`consents`).
- **The server checks it too.** Until a new account agrees, everything that stores something answers 403. Reading, exporting and deleting
  always work. It is on whenever `AUTH_MODE=oidc` and off in dev (`REQUIRE_CONSENT`).
- **A new version asks again**, but the server doesn't refuse someone who agreed to an older one: an installed app may not have the new
  notice yet.
- **Accounts from before** get version 0: they can still save, and are asked the next time they open Klift.
- **"Delete all my data" takes the consent back.** The next start asks again.

Errors in the logs no longer carry the values of a query (`hide_parameters`), so the notice can say that logs don't contain training.

## Options considered

| Option | For | Against |
|---|---|---|
| Ask in the app, check in the API | Works with any way of signing in, and in both apps | The account exists before the question; only the id and email are stored by then |
| Ask on the Cognito sign-up page | Before the account is made | Its page can't show this without a paid plan or a page of our own, and Apple sign-in skips it |
| Ask for a date of birth | Harder to click through | One more piece of personal data, and just as easy to make up |
| Refuse everyone who has not agreed to the newest version | Strict | Every change of the notice would break installed apps |

## Consequences

- When what Klift stores changes (AI, a watch, another country), the notice changes in the same pull request, in both languages. If people
  must agree again, raise both versions.
- The iPhone app has to ask before other people can sign up there (klift-ios #42). Until then a new account must agree in the browser first.
- Age and country are what someone says. Klift can't check them; the App Store can be limited to the two countries.
- This follows the rules as read by a developer, not by a lawyer.

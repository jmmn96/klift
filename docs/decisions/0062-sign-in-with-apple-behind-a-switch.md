# 0062. Sign in with Apple through Cognito, behind a switch, with Apple's key outside Terraform

- **Status:** Proposed
- **Date:** 2026-12-29
- **Related:** #106, #51, #97. Changes [0002](0002-auth-cognito-pkce-static-jwks.md) (self sign-up is off). Builds on [0043](0043-privacy-notice-and-consent-before-storing.md) (consent) and
  [0061](0061-delete-the-sign-in-with-a-client-of-its-own.md) (delete the account)

## Context

Today an administrator adds each person by hand. People should be able to start with Sign in with Apple, without a new password. Cognito can do that on its own sign-in page, so the API, the web app and
the iPhone app keep the same tokens and the same address to return to.

Cognito needs a private key from Apple. Terraform's `aws_cognito_identity_provider` takes it as an ordinary value, so it would be readable in the state file. The provider has no write-only argument for it.

## Decision

- **Cognito offers it** next to email and password, for both app clients. The apps don't change for signing in.
- **A switch, off by default:** the repository variable `APPLE_SIGN_IN`. Turning it on opens Klift to anyone with an Apple Account, so it is a step of its own and not a side effect of a merge. #97 comes first.
- **The owner gives Cognito the key** with `infra/apple-sign-in.sh`, once and with admin credentials. The key goes from its file to Cognito. It is not in the repo, the logs, GitHub or Terraform's state.
  Terraform only knows the provider's name.
- **Self sign-up with email stays off.**
- **Klift asks Apple for the email address only,** not the name. People can hide the real one.
- **An Apple sign-in is an account of its own.** Klift never joins it to an email account by the address: whoever controls an address at one of the two could then open the other's log. The page before the first log
  says that the account is new and empty, and how to get back to the old one. That page can also delete it.
- **Deleting the account doesn't tell Apple.** Only Cognito has Apple's tokens, and it doesn't give them out. Klift says that Apple still lists it, and links to Apple's page about removing it. Apple's note TN3194
  describes this for apps without the tokens.

## Options considered

| Option | For | Against |
|---|---|---|
| **Cognito's own page, key by script** | Nothing new in the apps or the API; the key is in one place | One step by hand, and again for a new key |
| The provider in Terraform | All in one place | Apple's private key in the state file |
| Apple's own button in the iPhone app | One tap less | Cognito can't turn that answer into its tokens without functions of our own |
| Join accounts with the same email address | Nobody ends up with two | Unsafe, and useless with a hidden address |

## Consequences

- **Not known yet:** whether a new Apple user gets in while self sign-up is off. AWS doesn't say. The README has the test in a throwaway user pool; it comes before the switch. If the answer is no, this ADR
  has to change: turning self sign-up on would open it for email too.
- Turning the switch off later locks out everyone who uses Apple. Their data stays.
- Someone who removes Klift at Apple and comes back gets the same account, as long as it wasn't deleted.
- Mail to a hidden address only arrives from senders registered at Apple. Klift sends these people no mail today.
- Someone with an email account who wants to move to Apple can export the lifts and import them. Joining the two by hand is possible in Cognito only before their first sign-in with Apple.

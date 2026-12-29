# 0061. Delete a sign-in with the user's own token, from a Cognito client that is only for that

- **Status:** Proposed
- **Date:** 2026-12-29
- **Related:** #95, #51, klift-ios #31. Builds on [0002](0002-auth-cognito-pkce-static-jwks.md) (Cognito, PKCE), [0017](0017-access-tokens-only-revoke-on-sign-out.md)
  (access tokens), [0041](0041-export-everything-delete-everything.md) (delete the data) and [0043](0043-privacy-notice-and-consent-before-storing.md) (consent). Sign in with Apple is #106

## Context

"Delete all my data" leaves the sign-in: an id and an email address in Cognito. People must be able to delete that too, and the App Store asks for it. The API runs in a network without internet
(0001), so it can't call Cognito. A VPC endpoint for it costs about $8 a month for each zone, and the API would need the right to delete any sign-in.

Cognito's `DeleteUser` needs no AWS permission: only an access token of that user, with the scope `aws.cognito.signin.user.admin`. That scope can also change the user's
attributes, such as the email address.

## Decision

**A second app client, `delete`**, on the same user pool, with only that scope. Its access tokens work for 5 minutes, and it can't write the email address. The everyday client doesn't change, so a
stolen everyday token can do no more than today. The API refuses tokens of the new client.

**The app does this, in this order:**

1. The user types DELETE and signs in again through the `delete` client. Cancel, and nothing is deleted.
2. The app checks that it is the same user (`sub`). If not, it stops.
3. `DELETE /me/data` with the everyday token.
4. `DeleteUser` at Cognito with the new token. Then the phone or browser is cleared.

The rows go first. When step 4 fails, the sign-in is still there, and the same button works again.

`/api/v1/config` says how, as `delete_sign_in`. An app that doesn't find it deletes the data only. **This change is only the client and that answer. The apps follow after it is live**, first tried with a
throwaway user.

## Options considered

| Option | For | Against |
|---|---|---|
| **A client of its own** | No AWS permission, no cost; everyday tokens stay as they are; asks for the password again | One more client; the user signs in twice |
| Add the scope to the everyday client | One line | Any app or script that can start a sign-in could ask for a token that changes the account |
| The API deletes it (`AdminDeleteUser`) | One request; also for Sign in with Apple | Needs a VPC endpoint, and an API that can delete everyone |
| A queue and a second function outside the network | No endpoint | More to run and to watch, and the user can't see whether it worked |
| By email to the owner, as now | Nothing to build | Work by hand, and not enough for the App Store |

## Consequences

- An everyday token from before the delete works for up to an hour. It can't store anything: the consent is gone, so the API answers 403 (0043). Someone would have to agree to the notice again
  on another device in that hour. Those rows would belong to nobody; the apps should sign out there when the consent is gone.
- In the browser Cognito may remember the sign-in and not ask for the password. Typing DELETE is then the only check.
- The owner's own sign-in is made by Terraform. After the owner deletes it, the next deploy makes a new, empty one and sends a new password.
- Sign in with Apple (#106) must be added to this client too, and ending the link with Apple is not solved here.
- The privacy notice still says to write to the owner. It changes together with the apps, in both languages.

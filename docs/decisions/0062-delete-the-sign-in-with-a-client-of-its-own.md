# 0062. Delete a sign-in with the user's own token, from a Cognito client that is only for that

- **Status:** Proposed
- **Date:** 2026-12-29
- **Related:** #95, #51, klift-ios #31. Builds on [0002](0002-auth-cognito-pkce-static-jwks.md) (Cognito, PKCE), [0017](0017-access-tokens-only-revoke-on-sign-out.md)
  (access tokens), [0041](0041-export-everything-delete-everything.md) (delete the data) and [0043](0043-privacy-notice-and-consent-before-storing.md) (consent). Sign in with Apple is [0063](0063-sign-in-with-apple-behind-a-switch.md)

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
2. The app checks that it is the same user (`sub`), and that the password was typed less than 5 minutes before the token was made (`auth_time`). If not, it stops.
3. `DELETE /me` with the everyday token: every row, in one transaction.
4. `DeleteUser` at Cognito with the new token. Then the phone or browser is cleared.

The rows go first. When step 4 fails, the sign-in is still there, and it can be tried again.

**In the browser, the app first signs out at Cognito.** Otherwise Cognito remembers the sign-in and asks for nothing: its classic sign-in page ignores `max_age` and `prompt=login`. The iPhone app signs in without
cookies, so it always asks.

**`DELETE /me` also refuses the sign-ins there are now.** A token works for up to an hour, also on another device. A new table, `deleted_accounts`, keeps the id and the time, and the API answers 401 to
everyone who signed in before that. The apps then show their sign-in page. Without it, someone could agree to the privacy notice on that other device and store rows that belong to nobody. The first deploy after a
day removes the note. Someone who signs in later starts again, so a sign-in that could not be deleted still works.

**Terraform lets go of the owner's sign-in.** It made it, so after a delete the next deploy would have made it again and sent a new password. A `removed` block forgets it and deletes nothing. A new
installation adds its first person with one command (README).

`DELETE /me/data` stays, for who wants to start again with the same sign-in. `/api/v1/config` says how to delete the sign-in, as `delete_sign_in`. An app that doesn't find it deletes the data only. The web app does all of this now;
the iPhone app follows.

## Options considered

| Option | For | Against |
|---|---|---|
| **A client of its own** | No AWS permission, no cost; everyday tokens stay as they are; asks for the password again | One more client; the user signs in twice |
| Add the scope to the everyday client | One line | Any app or script that can start a sign-in could ask for a token that changes the account |
| The API deletes it (`AdminDeleteUser`) | One request; also for Sign in with Apple | Needs a VPC endpoint, and an API that can delete everyone |
| A queue and a second function outside the network | No endpoint | More to run and to watch, and the user can't see whether it worked |
| By email to the owner, as now | Nothing to build | Work by hand, and not enough for the App Store |
| Rely on the missing consent (403) for old tokens | Nothing to build | Anyone with the other device can agree again |

## Consequences

- One more read in each request, by primary key, to see that the account is not deleted.
- A request that is being saved in the same instant as the delete can still leave its row. Nobody can see it, and it takes two devices within milliseconds.
- The id of a deleted account stays until the first deploy after a day. The privacy notice says so, in both languages.
- Terraform no longer knows who the first user is. Building Klift again from nothing takes one more command.
- For Sign in with Apple the user has to remove Klift from Apple's list: ADR 0063.
- The scope of the `delete` client can also change the attributes the client may write. That is only `locale`, which Klift doesn't use.
- Not tried at AWS yet: do it with a throwaway user right after the first deploy (README).

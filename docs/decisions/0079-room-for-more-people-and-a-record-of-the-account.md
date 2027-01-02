# 0079. Raise the request limits for several people at once, and record the account with CloudTrail

- **Status:** Accepted
- **Date:** 2027-01-02
- **Related:** #97, #51, #111 (alarms). Builds on [0001](0001-hosting-lambda-aurora-serverless.md) (Lambda), [0010](0010-deploy-role-ids-and-boundary.md) and
  [0018](0018-pipeline-supply-chain-and-deploy-role-limits.md) (what a deploy may do), [0063](0063-sign-in-with-apple-behind-a-switch.md) (anyone can sign up)

## Context

Sign-up is about to open. The limits were made for one person:

- API Gateway lets through 10 requests a second, 20 at once. Opening the web app for the first time is about 20 requests.
- A new AWS account lets Lambda answer 10 requests at the same time. With two accounts in Klift it reached that on 2 of the last 13 days, and refused 8 requests.
- The live sign-in accepts `http://localhost:8000/` as an address to return to. Nothing uses it: a local copy has `AUTH_MODE=dev`.
- Nothing keeps a record of who changed what in the AWS account for longer than 90 days.

## Decision

- **API Gateway: 50 requests a second, 100 at once.** That is five people who open Klift for the first time in the same second.
- **Lambda: ask AWS for 1,000 at the same time**, the normal limit. By hand, once (README, "More people at once"). Terraform would show a change until AWS has answered.
- **The sign-in returns only to the live web app and to the iPhone app.**
- **One CloudTrail trail**, for all regions and management events only, in a bucket of its own, for a year. It is in `infra/bootstrap`, so the owner applies it by hand, and a
  deploy can neither stop it nor delete what it wrote.

## Options considered

| Option | For | Against |
|---|---|---|
| **Higher limits, still a ceiling** | Room for several people, and abuse still has a highest price | The ceiling is five times as high |
| No limit at API Gateway | Nobody is ever refused | Nothing stops a flood from running up the bill |
| CloudFront in front of the web files | Most requests never reach Lambda | One more service to run; not needed for this number of people |
| The trail in `infra/app` | One place for everything | A stolen deploy token could stop the trail |
| CloudTrail data events too | Shows each read of an object | Paid for each event |

## Consequences

- The highest price of a flood goes up. At the full 50 requests a second, all day, it is in the order of $10 a day. The budget mail (ADR 0001) comes at $10, some hours late.
- Until AWS has raised the Lambda limit, that one is still what refuses people. Look at it before the switch of ADR 0063.
- The database stays at 2 ACU at most. It is the next limit to look at when more people come.
- The trail costs nothing; its files are pennies a month.
- Alarms on refused and slow requests are in #111, and the rehearsal of a restore is still to do (#97).

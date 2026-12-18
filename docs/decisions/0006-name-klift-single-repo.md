# 0006. Name the product Klift; keep the app and its infrastructure in one repo

- **Status:** Accepted
- **Date:** 2026-12-18
- **Related:** ADR 0001, ADR 0004

## Context

The working name was "Lift Log" (`liftlog` in code and AWS resource names). Jose chose the
name **Klift**. The questions were what to call the GitHub repo, and whether the AWS
infrastructure should live in a separate repo (`aws-infra`).

Nothing is deployed yet. Once it is, renaming AWS resources replaces some of them. Changing
the Aurora cluster identifier, for example, creates a new, empty database.

## Decision

- The product name is **Klift**. In code and AWS resource names it is `klift`: the `klift`
  ECR repo, the `klift-api` and `klift-migrate` Lambdas, the `klift` database, the
  `klift_app` and `klift_admin` roles, and the `klift-tfstate-<account>` state bucket.
- The GitHub repo is `klift`. It holds the API, the web app, `infra/` and the pipelines.
- The app's own infrastructure (`infra/app`) stays in this repo.
- Account-level infrastructure (`infra/bootstrap`: state bucket, GitHub OIDC provider,
  deploy role) also stays here until a second app needs it. Then it moves to a separate
  repo named for its scope, such as `aws-platform`.
- A future native iOS app in its own repo will be `klift-ios`.

## Options considered

| Option | For | Against |
|---|---|---|
| **One repo `klift` with `infra/`** | One pipeline keeps the deploy order (ADR 0004); code and config change in one PR | Account-level resources live in an app repo until a second app exists |
| `klift-app` + `aws-infra` | Clean split if several apps share the account | Two pipelines must trigger each other and agree on image tags; config crosses repos; no team boundary to justify it |
| `klift-app` as the name | Signals "application" | The suffix adds nothing while there is one repo |

## Consequences

- The rename happened before the first deploy, so it cost nothing in AWS.
- `github_repo` in `infra/bootstrap` must be `<owner>/klift`. The deploy role trusts only that repo.
- Browser storage keys changed from `liftlog.*` to `klift.*`. There were no users, so nothing was lost.
- Name risk: an iOS app called "Clift Climbing" exists in Health & Fitness and sounds the same
  when spoken. Check the App Store, domains and UK trademarks before spending money on the brand.

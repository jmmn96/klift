# 0008. Deploy from main without GitHub environments; only the pipeline may call /readyz

- **Status:** Accepted
- **Date:** 2026-12-18
- **Related:** [ADR 0001](0001-hosting-lambda-aurora-serverless.md), [ADR 0004](0004-deploy-order-migrate-before-rollout.md);
  `infra/bootstrap/main.tf`, `infra/app/api.tf`, `infra/app/budget.tf`, `.github/workflows/deploy.yml`

## Context

The repo `jmmn96/klift` is private on GitHub Free. GitHub Free offers environments, environment
variables, required reviewers and branch protection only for public repos. The deploy role
trusted only `repo:…:environment:production`, so the pipeline could not sign in to AWS.

Separately, `/readyz` was public and opens a database connection. Any bot or uptime checker
calling it more often than every 5 minutes keeps Aurora at 0.5 ACU around the clock: about
$45–50/month instead of $2–5. Klift is in development and must stay as cheap as possible.

## Decision

- The deploy role trusts `repo:jmmn96/klift:ref:refs/heads/main` only (bootstrap variable
  `deploy_branch`). Pushes and manual runs on `main` can deploy; other branches and pull requests cannot.
- `deploy.yml` uses repository variables and no `environment:`.
- The arm64 image builds on a native `ubuntu-24.04-arm` runner, not QEMU.
- API Gateway has an `ANY /readyz` route with `AWS_IAM` authorization. Unsigned calls get 403
  before Lambda runs. The deploy role may invoke only `GET /readyz`, and the smoke test signs
  it with SigV4. Local runs still serve `/readyz` without auth.
- A test checks that unauthenticated API calls never check out a database connection.
- A CloudWatch alarm emails `admin_email` (SNS) when Aurora has not paused for 6 hours in a row.

## Options considered

| Option | For | Against |
|---|---|---|
| **Trust branch `main`, repository variables** | Free; anyone who can push to main can already deploy | No required reviewer or deploy pause |
| GitHub Pro ($4/month) for environments | Keeps the environment boundary | Costs money; required reviewers still need a public repo |
| Make the repo public again | All environment features free | Jose wants the code private |
| **`/readyz` behind IAM auth** | No cost; still checks the API's own DB login on deploy | Needs SigV4 in the smoke test |
| Remove `/readyz` from AWS | Simplest | Loses the check that `klift_app` can sign in with IAM |
| Rely on the $10 budget alert | Already there | Fires after the money is spent |

## Consequences

- A push to `main` deploys with no human gate. Work on branches and merge when ready.
- If the repo moves to a paid plan, environments can come back with a new ADR.
- The alarm and SNS topic fit in the free tier (10 alarms; email notifications are free). The
  email subscription needs one confirmation click.
- Anything new that touches the database without a token would undo the saving: keep the test.

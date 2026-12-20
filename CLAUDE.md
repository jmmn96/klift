# Klift: context for Claude

A training log app: Olympic weightlifting, strength work, CrossFit WODs and bodyweight.
It starts as a mobile-first website (installable on iPhone) and becomes an iPhone app later.
README.md has the full detail. This file holds the status, the decisions and the next steps.

## Status (20 Dec 2026)

- The code is complete. 21 tests pass against PostgreSQL 16 (Python 3.13 container, 18 Dec).
- The app was renamed from Lift Log to Klift before any deploy (ADR 0006).
- GitHub: `jmmn96/klift`, **public**, GitHub Free, all-rights-reserved `LICENSE` (ADR 0009).
  History uses the GitHub noreply email. Keep personal notes and emails out of the repo and logs.
- Ruleset "main: PR + CI": changes reach `main` only through a PR with `test` and `terraform`
  passing; no direct or force pushes, no bypass. Work on a branch, open a PR.
- Done 18 Dec: `.gitignore` (state, tfvars, backend.hcl), `pytest.ini`
  (`pytest -q` could not import `app`), RDS-managed master password (ADR 0007), deploy trust on
  `main` + IAM-only `/readyz` + "DB awake 6 h" alarm (ADR 0008). `terraform validate` passes for
  both stacks (AWS provider 6.75); `actionlint` is clean.
- 20 Dec: ADR 0010 merged (PR #2). The first bootstrap apply in eu-west-2 created only the IAM
  resources (OIDC provider, boundary, both roles); S3 and ECR were denied by the Free plan's
  region policy. ADR 0011 moves Klift to eu-north-1. EC2 calls there returned `AuthFailure` on
  20 Dec, just after AWS created the default VPC; check `aws ec2 describe-vpcs` before deploying.
- This Mac: Docker runs on Colima with no compose plugin (`docker compose` fails); system
  `python3` is 3.8, `python3.13` is in Homebrew.
- Not verified yet: `docker compose up`, the `Dockerfile.lambda` build, `terraform plan`, and a
  real AWS deploy.

## Next steps, in order

1. Merge the PR for ADR 0011, then re-run `terraform -chdir=infra/bootstrap apply`. It continues
   from the existing state: 9 to add, 1 to change (`klift-app-boundary`).
2. `docker compose up --build`, then open http://localhost:8000 (AUTH_MODE=dev, no sign-in).
   Needs `brew install docker-compose` (or the compose plugin) on this Mac.
3. Run the tests locally: `createdb klift_test` and
   `TEST_DATABASE_URL=postgresql://klift:klift@localhost:5432/klift_test pytest -q`.
4. `terraform -chdir=infra/bootstrap init -backend=false && terraform -chdir=infra/bootstrap validate`,
   then the same for `infra/app`. (Passed 18 Dec; repeat after Terraform changes.)
5. `docker build -f Dockerfile.lambda --platform linux/arm64 -t klift-lambda .`
   Optional: run it (the base image has the Runtime Interface Emulator) and POST an
   API Gateway v2 event to `localhost:9000/2015-03-31/functions/function/invocations`.
6. Follow README "Deploy to AWS": bootstrap stack, then the `ADMIN_EMAIL` secret and the
   repository variables (incl. `AWS_PLAN_ROLE_ARN`), merge a PR. Confirm the SNS alarm email.

## Decisions

Decision records (ADRs) live in `docs/decisions/`. The index and the rules for writing them
are in `docs/decisions/README.md`. Read the relevant ADR before you change anything it covers:

- 0001: hosting is Lambda + Aurora Serverless v2 at 0 ACU (about $2–5 a month), not EKS. The
  database waits up to ~15 s to wake after 5 idle minutes.
- 0002: Cognito with PKCE. The API checks tokens against keys passed in at deploy (`OIDC_JWKS_JSON`).
- 0003: the API signs in as data-only `klift_app` with IAM tokens.
- 0004: the deploy order is terraform → migrate → API code. Migrations only add things.
- 0005: records are real rep maxes. Never add estimated 1RMs.
- 0006: the name is Klift (`klift` in code). One repo holds the app and its infra.
- 0007: the master password lives only in an RDS-managed secret. The pipeline passes it to
  `klift-migrate` in the invoke payload. Never put it in Terraform state or a Lambda environment.
- 0008: deploys trust pushes to `main` (no GitHub environments on Free). `/readyz` is IAM-only in
  AWS; nothing unauthenticated may touch the database, or Aurora never pauses.
- 0009: the repo is public, all rights reserved; `main` changes only through PRs. Actions logs
  are public: emails go in secrets, `admin_email` is a sensitive Terraform variable.
- 0010: the AWS trust uses GitHub's ID-based subject (`github_subject_prefix`); recreating the repo
  changes it. A new AWS permission for a Lambda also goes in `klift-app-boundary` (bootstrap).
- 0011: Klift runs in eu-north-1 (Stockholm). The AWS account is on the Free plan, and an
  AWS-managed policy denies other regions. Global services (IAM, Route 53, Budgets) still work.
- 0012: Aurora keeps 1 day of backups (`db_backup_retention_days`): the Free plan refuses more.
  Raise it after upgrading to the paid plan.

After the user approves a plan in plan mode, write an ADR in the same change if the plan
makes a lasting decision: infrastructure, managed services, libraries, the data model or data
access, sign-in or security, build or deploy, or a product rule. Use `docs/decisions/template.md`
and the next free number, and add a row to the index. Set the status to Proposed while you work
and Accepted when the change is done. To reverse an accepted ADR, write a new one that supersedes it;
never rewrite the old decision. Bug fixes and small changes need no ADR; then say in your summary
that none was needed and why. A hook in `.claude/settings.json` adds this reminder each time a
plan is approved.

Other fixed rules: kg everywhere; dumbbell weight is per hand, kettlebell per bell; records
ignore warm-up sets; the front end has no build step (plain JS modules); first load is one
`/api/v1/bootstrap` call.

## Layout

`app/` FastAPI app and Lambda handlers · `migrations/` SQL, the source of truth · `web/` front end ·
`tests/` pytest against real Postgres · `docs/decisions/` ADRs · `infra/bootstrap` (state bucket, ECR, GitHub OIDC deploy
role; run once with admin credentials) · `infra/app` (VPC, Aurora, Lambda, HTTP API, Cognito,
budget) · `.github/workflows/` CI and deploy.

## Gotchas

- Lambda rejects OCI image indexes. Build with `provenance: false` and `sbom: false` (deploy.yml does).
- ECR tags are immutable (git SHAs). The pipeline skips the build when the tag already exists.
- The AWS provider must be `~> 6.0`: `min_capacity = 0` needs at least 5.81, and `user_pool_tier` is recent.
- Lambda environment variables are limited to 4 KB in total. The JWKS uses about 1 KB.
- Mangum logs an asyncio DeprecationWarning on Python 3.13. It is harmless now; check it before Python 3.14.
- AWS owns this account's organization policies (Free plan, ADR 0011). "Explicit deny in a service
  control policy" means a region or service the plan blocks, not a bug in our IAM.
- The Free plan also limits services: RDS answers `FreeTierRestrictionError` (e.g. more than 1 day
  of backups). Aurora Serverless is capped at 4 ACU and 1 GiB of storage per cluster.
- Tests drop and recreate the `public` schema of the test database. Never point `TEST_DATABASE_URL` at real data.

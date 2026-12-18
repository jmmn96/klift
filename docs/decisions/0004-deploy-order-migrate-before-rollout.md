# 0004. Deploy order: infra, then migrations, then code; migrations only add

- **Status:** Accepted
- **Date:** 2026-12-16
- **Related:** `.github/workflows/deploy.yml`, `infra/app/lambda.tf`, `app/migrate.py`

## Context

Code and schema change together. If new code goes live before its migration, requests fail.
If a migration fails halfway, the live API must keep working. A rollback must be quick.

## Decision

- Terraform owns the infrastructure and configuration. It sets each function's image only
  when it creates the function (`ignore_changes = [image_uri]`).
- On every push to `main`, the pipeline does these steps in order:
  1. Run the tests.
  2. Build an arm64 image tagged with the git SHA. ECR tags are immutable; the build is skipped if the tag already exists.
  3. Run `terraform apply`.
  4. Update the migrate function and invoke it. If it fails, stop.
  5. Update the API function.
  6. Run the smoke tests.
- Migrations run under a Postgres advisory lock and are recorded in `schema_migrations`.
- Migrations must only add things (expand/contract): add columns and tables, never rename
  or drop in the same release as the code that stops using them.

## Options considered

| Option | For | Against |
|---|---|---|
| **Pipeline orders migrate → code; Terraform ignores images** | New code never meets an old schema; a failed migration leaves the old API running | Two tools change the functions, so the live image is not visible in Terraform |
| Terraform updates both functions from `image_tag` | One tool, one place | New code goes live before migrations run |
| Run migrations on app start-up | No separate step | Failures hide in cold starts; every cold start gets slower |

## Consequences

- Rollback: redeploy an older image to `klift-api`. This works because the schema only ever grows.
- To remove a column: release 1 stops using it, release 2 drops it.
- `terraform plan` does not show which image is live. Check with `aws lambda get-function`.

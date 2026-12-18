# 0007. Keep the master password in an RDS-managed secret; the pipeline hands it to migrate

- **Status:** Accepted
- **Date:** 2026-12-18
- **Related:** supersedes the master-password part of [ADR 0003](0003-database-access-iam-app-role.md);
  `infra/app/database.tf`, `infra/app/lambda.tf`, `app/lambda_handler.py`, `.github/workflows/deploy.yml`

## Context

ADR 0003 keeps the API free of database passwords, but it put the master password in two
places that are easier to read than the API: the Terraform state (from `random_password`) and
the `klift-migrate` environment, which anyone with `lambda:GetFunctionConfiguration` can see.
The password can drop the database. The migrate function has no internet route (ADR 0001), so
it cannot read Secrets Manager at runtime without a VPC endpoint.

Prices, eu-west-2, December 2026, approximate: a Secrets Manager secret is $0.40/month; an
interface VPC endpoint is about $7.50/month per AZ, so about $15/month for two AZs.

## Decision

- Aurora uses `manage_master_user_password = true`. RDS generates the master password, stores it
  in a Secrets Manager secret (`rds!cluster-…`) and rotates it itself. Terraform state holds only
  the secret ARN (output `db_master_secret_arn`).
- `klift-migrate` has no `DB_PASSWORD`. On each deploy the pipeline, which runs outside the VPC,
  reads the secret and invokes `klift-migrate` with `{"db_password": "…"}` from a 0600 temp
  file, masked in the logs. The handler builds the URL from it and never logs the event.
- The deploy role may create, read and delete only `rds!cluster-*` secrets in the region.
- Everything else in ADR 0003 stands: the API signs in as `klift_app` with IAM tokens.

## Options considered

| Option | For | Against |
|---|---|---|
| **RDS-managed secret, passed in the invoke payload** | Not in state or Lambda config; RDS rotates it; $0.40/month | The pipeline handles the password briefly; invoke payloads must never be logged |
| `random_password` in state and Lambda env (ADR 0003) | Simplest | Two easy places to read a password that can drop the database |
| Secrets Manager VPC endpoint, migrate reads the secret | Password never leaves AWS services | About $15/month, more than the whole app |
| Write-only `master_password_wo` with an ephemeral password | Not in state | Nobody knows the password, yet migrate still needs one |
| IAM-only admin (grant `rds_iam` to the master user) | No usable password anywhere | Needs a password login once to set up; no way back in if IAM auth breaks |

## Consequences

- Reading the password needs `secretsmanager:GetSecretValue` on that secret: the deploy role and
  account admins. It is a break-glass login too (`aws secretsmanager get-secret-value`).
- Running migrate by hand needs the same payload: `aws lambda invoke --payload fileb://p.json`.
- If the secret rotates during a deploy, the next deploy simply reads the new value.
- Revisit if the app ever gets a VPC endpoint for another reason: then migrate can read the secret itself.

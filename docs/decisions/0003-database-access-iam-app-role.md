# 0003. The API signs in to Postgres as a data-only role with IAM tokens

- **Status:** Accepted; master password part superseded by [0007](0007-master-password-rds-managed-secret.md)
- **Date:** 2026-12-16
- **Related:** `app/db.py`, `app/migrate.py`, `infra/app/lambda.tf`, ADR 0001

## Context

The API Lambda needs database credentials. It has no internet route, so reading Secrets
Manager at runtime would need a VPC endpoint (about $7/month per AZ). We also want a bug in
the API to be unable to drop or change tables.

## Decision

- The migrate function creates a login role `klift_app` with `rds_iam`, and grants it
  SELECT, INSERT, UPDATE and DELETE on the app tables and USAGE on the sequences. It gets no DDL
  rights and no access to `schema_migrations`.
- The API connects as `klift_app` with an RDS IAM token. boto3 signs the token locally with
  the function's role, which has `rds-db:connect` for that user only. No password exists for this role.
- Only `klift-migrate` holds the master password (from Terraform `random_password`, in its
  Lambda environment, encrypted at rest).
- Connections use TLS (`sslmode=require`).

## Options considered

| Option | For | Against |
|---|---|---|
| **IAM token for the app, master password for migrations only** | No secret in the API; least privilege; no extra cost | Two roles to manage; boto3 needed (included in the Lambda base image) |
| Master password in the API's environment | Simplest | One leaked config shows a password that can drop the database |
| Secrets Manager read at runtime | Central rotation | Needs a VPC endpoint or NAT (cost) |
| RDS Proxy | Connection pooling, IAM auth | Hourly cost; holds connections open, which would stop Aurora pausing |

## Consequences

- The master password is in the Terraform state. The state bucket must stay private and
  encrypted (bootstrap does this).
- Any new table needs grants. `migrate.py` grants on ALL TABLES after every run, so a new
  migration is covered automatically.
- Tests check that the app role can read and write data but cannot run DDL or read `schema_migrations`.

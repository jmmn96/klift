# 0012. Keep 1 day of Aurora backups while on the Free plan

- **Status:** Superseded by [0013](0013-aws-paid-plan-seven-day-backups.md)
- **Date:** 2026-12-20
- **Related:** [ADR 0001](0001-hosting-lambda-aurora-serverless.md), [ADR 0011](0011-region-eu-north-1-free-plan.md);
  `infra/app/database.tf`, `infra/app/variables.tf`

## Context

The first deploy (run 50680725196, 20 December 2026) created 24 of the app stack's resources, then
RDS refused the Aurora cluster:

> FreeTierRestrictionError: The specified backup retention period exceeds the maximum available to
> free tier customers. To remove all limitations, upgrade your account plan.

The cluster asked for 7 days. AWS does not publish the Free plan's maximum. Other projects that hit
the same error report that 1 day is accepted. AWS's Aurora page also limits Aurora PostgreSQL
Serverless on the Free plan to 4 ACU and 1 GiB of storage per cluster
(https://aws.amazon.com/rds/free/, read 20 December 2026). Klift uses at most 2 ACU and far less
than 1 GiB.

## Decision

Aurora keeps automated backups for `db_backup_retention_days`, which defaults to 1. A validation
rule allows 1 to 35, Aurora's range. Raise it to 7 or more when the account moves to the paid plan.

## Options considered

| Option | For | Against |
|---|---|---|
| **1 day, as a variable** | Works on the Free plan; free; one setting to raise later | Point-in-time restore reaches back only 24 hours |
| Upgrade to the paid plan, keep 7 days | Longer restore window | Irreversible; needs a payment method; Klift's cost does not need it yet |
| 0 days (no automated backups) | None | Aurora does not allow it, and it would leave no restore at all |
| Daily manual snapshots by a scheduled job | Longer history | More moving parts; snapshot limits on the Free plan unknown |

## Consequences

- A mistake noticed more than a day later cannot be undone from automated backups. Until the paid
  plan, the CSV export (`/api/v1/export/lifts.csv`) is the long-term copy of lift data.
- Destroying the stack still takes a final snapshot (`skip_final_snapshot = false`).
- If a later apply fails with another `FreeTierRestrictionError`, look for the same pattern: a
  setting above a Free plan limit. Record the limit here or in a new ADR.

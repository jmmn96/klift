# 0013. Move the AWS account to the paid plan; keep 7 days of Aurora backups

- **Status:** Accepted
- **Date:** 2026-12-21
- **Related:** supersedes [ADR 0012](0012-aurora-backups-one-day-free-plan.md);
  [ADR 0001](0001-hosting-lambda-aurora-serverless.md), [ADR 0011](0011-region-eu-north-1-free-plan.md)

## Context

With 1 day of backups (ADR 0012), the next deploy (run 50682624912, 20 December 2026) was refused
again by RDS:

> FreeTierRestrictionError: To use Aurora clusters with free plan accounts you need to set
> WithExpressConfiguration. To remove all limitations, upgrade your account plan.

Express configuration creates the cluster and its instance in one call with AWS-chosen settings:
IAM-only admin login (no master password or secret, against ADR 0007) and the default engine
version (PostgreSQL 17 in eu-north-1, while Klift is tested on 16). The Terraform AWS provider has
no argument for it (hashicorp/terraform-provider-aws#47117, open since March 2026), so the
pipeline could not create or recreate the database.

AWS's upgrade page says a paid-plan account keeps its credits and pays only for charges beyond
them. Klift costs about $2–5 a month, and the account had about $120 of credit. The Free plan ends
on 7 June 2027 anyway, after which an upgrade is required.

## Decision

The AWS account moved to the paid plan on 21 December 2026. The deploy then created Aurora with
the existing Terraform. Aurora keeps 7 days of backups again (`db_backup_retention_days = 7`).

Advanced features stay off: the AWS-managed region policy remains, so Klift stays in eu-north-1
(ADR 0011).

## Options considered

| Option | For | Against |
|---|---|---|
| **Paid plan** | Terraform unchanged; credits still apply; a spend limit is still possible | Irreversible; needs a payment method |
| Free plan + express configuration, created by hand and imported | No payment method | Terraform cannot recreate it; replaces ADR 0007; PostgreSQL 17 |
| RDS PostgreSQL db.t4g.micro | Fully supported by Terraform | Always on, about $12/month; Free plan limits unknown |
| Paid plan + advanced features (London) | Any region | Second irreversible step; no spend limit; Klift does not need it |

## Consequences

- Charges beyond the credit are billed to the card. The $10 budget alert still applies; a spend
  limit in AWS Settings is the hard cap.
- Point-in-time restore reaches back 7 days. Aurora's backup storage up to the cluster's size is
  free, so the longer window costs nothing extra at Klift's size.
- Revisit if the region policy or the need for London changes: that needs advanced features.

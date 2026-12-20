# 0011. Run Klift in eu-north-1 (Stockholm), the only region the AWS Free plan allows

- **Status:** Accepted
- **Date:** 2026-12-20
- **Related:** [ADR 0001](0001-hosting-lambda-aurora-serverless.md), [ADR 0010](0010-deploy-role-ids-and-boundary.md);
  `infra/*/variables.tf`, `.github/workflows/`

## Context

The first `terraform apply` of `infra/bootstrap` in eu-west-2 (London) failed on 20 December
2026. S3 `CreateBucket` and ECR `CreateRepository` were refused by "an explicit deny in a
service control policy". The IAM resources, which are global, were created.

The AWS account was opened with "Sign up for AWS (new)" and is on the Free plan ($100 credit,
until 7 June 2027). AWS owns the organization above it and its service control policies:

- `RegionRestrictionSecurityControlPolicy` denies almost every action outside the account's
  assigned region. It allows only global services (IAM, STS, Route 53, Budgets, ACM, CloudFront)
  in us-east-1. The assigned region is **eu-north-1**. Checked on 20 December: Lambda calls were
  allowed only in eu-north-1 of the 24 regions tried, and a dry-run `CreateVpc` succeeded there.
- The account cannot change these policies. It can only after "Activate advanced AWS features",
  which needs the paid plan first. Both steps are irreversible, and advanced features remove the
  spend limit.
- Every service Klift uses is on AWS's list for the Free plan: Lambda, API Gateway, Aurora/RDS,
  VPC/EC2, Cognito, ECR, S3, Secrets Manager, SNS, CloudWatch, Budgets, KMS, IAM.

Prices, December 2026 (AWS price list): Aurora Serverless v2 is $0.14 per ACU-hour in both
eu-north-1 and eu-west-2; storage is $0.11 per GB-month in eu-north-1 against $0.10; an RDS
db.t4g.micro is $0.016 an hour against $0.018.

## Decision

Klift runs in eu-north-1. The default `region` of both Terraform stacks, `AWS_REGION` in both
workflows, the `backend.hcl` example and the app's fallback in `app/config.py` are eu-north-1.
Global services stay global: IAM, Route 53, and Budgets (which AWS serves from us-east-1).

## Options considered

| Option | For | Against |
|---|---|---|
| **eu-north-1, inside the Free plan** | Works today; no payment method; keeps the spend limit; same price | ~30 ms further from the UK than London; the AWS-managed policies can still change |
| Paid plan + advanced features, then allow eu-west-2 | London; full control of the organization | Irreversible; no spend limit; Klift's cost does not need it yet |
| A new account through "Sign up for AWS (advanced)" | Any region; normal account | A second account to secure and pay for; loses the Free plan credit |
| us-east-1 | Allowed for some actions | The policy allows only global services there; Lambda, RDS and S3 are denied |

## Consequences

- Latency from the UK rises by about 30 ms a request. One `/api/v1/bootstrap` call per load keeps
  this small next to a Lambda cold start or a database wake.
- Data stays in the EU.
- The IAM resources already created by the first apply are global and stay. `klift-app-boundary`
  names the region in its `rds-db` ARN, so the next bootstrap apply updates it in place.
- The Free plan ends on 7 June 2027, or earlier if the credit runs out. Upgrading to the paid plan
  keeps the region and the policies.
- If a spend limit is set, AWS adds policies near the limit that deny Lambda invokes and the
  creation of functions, databases, topics and secrets. The app stops working until the next month.
- Revisit if the account moves to advanced features or a new account, or if a needed service
  is not on the Free plan's list.

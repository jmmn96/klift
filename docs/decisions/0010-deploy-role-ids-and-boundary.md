# 0010. Trust GitHub by immutable repo ID; cap the roles the pipeline creates

- **Status:** Accepted
- **Date:** 2026-12-20
- **Related:** [ADR 0008](0008-deploy-from-main-iam-only-readyz.md), [ADR 0009](0009-public-repo-all-rights-reserved.md);
  `infra/bootstrap/main.tf`, `infra/app/lambda.tf`

## Context

Two problems were found before the first bootstrap apply.

1. GitHub repos created after 15 July 2026 put the owner and repo IDs in the OIDC subject:
   `repo:jmmn96@93673551/klift@1502315339:…`. The repo was recreated on 18 December 2026, so it
   uses that format. Both roles expected `repo:jmmn96/klift:…`, and AWS would have refused them.
2. The deploy role could create roles and attach any policy to any role named `klift-*`. Its own
   name is `klift-github-deploy`, so a workflow run on `main` could make itself an account admin.

## Decision

- Both trust policies use `github_subject_prefix`, read from GitHub's API. A validation rule
  refuses the old format and wildcards. ADR 0008's rule stays: only runs on `main` can deploy.
- The deploy role manages only `klift-api` and `klift-migrate`, never itself or the plan role.
- Bootstrap creates the policy `klift-app-boundary`: logs, VPC networking and database login as
  `klift_app`. The deploy role can create those two roles, or change their policies, only while
  they carry this boundary. It has no permission to change or remove the boundary.
- It may pass those roles only to Lambda, and may change only functions named `klift-*`.

## Options considered

| Option | For | Against |
|---|---|---|
| **ID-based subject** | GitHub's default for new repos; a reused repo name gets no access | Recreating the repo means updating one variable |
| Ask GitHub for the old name-based subject | Shorter | Someone who takes over the name could match the trust |
| **Two named roles plus a permissions boundary** | Closes self-escalation; free | A new AWS permission needs a bootstrap apply first |
| Two named roles, no boundary | Simpler | The pipeline could still give `klift-api` admin rights and run code as it |
| Create the Lambda roles in bootstrap | The pipeline needs no IAM writes | App permissions move away from the app's Terraform |

## Consequences

- A function that needs a new AWS permission needs it in the boundary too. Apply bootstrap first.
- A bad run on `main` can still damage Klift: the role keeps `rds:*`, `ec2:*`, `cognito-idp:*` and
  others across eu-west-2, and can read the database master password. Keep other projects out of
  this AWS account, or narrow these before adding any.

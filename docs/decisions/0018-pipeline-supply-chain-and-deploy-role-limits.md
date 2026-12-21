# 0018. Pin what the pipeline runs; let only deploy.yml deploy, and never delete

- **Status:** Accepted
- **Date:** 2026-12-21
- **Related:** ADR 0008, 0009, 0010 (this extends them), `.github/`, `requirements*.in`, `.checkov.yaml`, `infra/bootstrap/main.tf`

## Context

Whoever runs code in a workflow on `main` can assume the deploy role, and the deploy role can
change everything Klift runs on. In 2026 attackers stole CI credentials through hijacked GitHub
Actions (Trivy, KICS, Checkmarx) and a backdoored PyPI release (LiteLLM). Klift was exposed the
same way:

- Actions were pinned by tag (`@v7`), which the action's owner, or a thief, can move.
- Only direct Python dependencies were pinned. The other ~25 packages in the image, and the base
  images, were whatever was newest at build time.
- Every job in `deploy.yml` could request an OIDC token, and the deploy build reused a GitHub
  Actions cache that any workflow on `main` could write.
- The deploy role trusted any workflow file on `main`, and its broad allows (`rds:*`,
  `cognito-idp:*`, `ec2:*`) included deleting the database and its backups, setting the user's
  password, and adding an internet gateway.

## Decision

**What the pipeline runs is pinned, and updates wait 7 days.**
- Every action is pinned to a full commit SHA, with the version in a comment.
- Python packages are locked with hashes by pip-tools: edit `requirements*.in`, regenerate the
  `.txt` locks on Linux, and install with `--require-hashes`.
- Base images are pinned by digest.
- Dependabot proposes updates weekly, one PR per ecosystem, once a version is 7 days old.
- The first lock followed the same rule: newer packages were held back. The exception is the
  `fastapi` pin, which was already in production.

**CI scans every change** (the `scan` job, also run before each deploy):
- zizmor checks the workflows.
- pip-audit checks the locks. The scanners' own lock has listed exceptions with reasons.
- Checkov checks the Terraform. Its skips, each with a reason, are in `.checkov.yaml`.

**Only the jobs that call AWS get a token.**
- `id-token: write` is set on the `build`, `infra` and `release` jobs only.
- The PR plan moves to its own `plan.yml`, so `ci.yml`, which the deploy reuses, never asks for a token.
- Checkouts don't keep the token in `.git`.
- The deploy build uses no cache.

**The deploy role trusts only `deploy.yml` on the deploy branch**, through the
`job_workflow_ref` condition key, on top of the ID-based subject (ADR 0010). The plan role
trusts only `plan.yml`.

**The deploy role explicitly denies what a deploy never does:**
- deleting the Aurora cluster, its instances, snapshots or backups, and sharing snapshots;
- deleting the user pool or the user, and setting, resetting or using the user's credentials,
  attributes or MFA;
- Lambda function URLs, and `lambda:AddPermission` for any principal but API Gateway;
- internet, egress-only and NAT gateways.

It also loses `iam:UpdateAssumeRolePolicy` on the app roles.

## Options considered

| Option | For | Against |
|---|---|---|
| **SHA pins + Dependabot with a 7-day cooldown** | A moved tag or a fresh malicious release can't reach the pipeline unseen | Weekly update PRs to merge |
| Tag pins (before) | No upkeep | The 2026 attacks worked exactly this way |
| **pip-tools locks with hashes** | Dependabot regenerates them; the hashes stop tampered files | Locks must be compiled on Linux; ~1,000 lines per file |
| uv with `--exclude-newer` | Faster; the cooldown is built into the lock | Dependabot support for uv-compiled requirement files is unclear |
| Trivy or KICS for scanning | Popular | Both were compromised in 2026; Checkov and zizmor install from the hashed lock instead |
| **`job_workflow_ref` in the trust** | No GitHub-side setting; AWS supports the key | Uses the repo's name, so a rename needs a bootstrap apply |
| Custom OIDC subject template | Puts the workflow in `sub` | Changes the subject for every workflow and both roles at once |
| **Explicit denies** | One statement; survives future broad allows | Replacing these resources needs the bootstrap admin |
| Scope every allow by resource tag | Tighter | Many services lack tag conditions on create; large rewrite |

## Consequences

- Destroying or replacing the database, its backups, the user pool or the user is now a
  bootstrap-admin job (break-glass), not a deploy. So is any internet route in the VPC.
- Renaming the repo or `deploy.yml` breaks deploys until `infra/bootstrap` is re-applied.
- Dependabot PRs skip the `plan` job: GitHub gives Dependabot no OIDC token.
- When a scanner flags something new, CI fails. Fix it, or add a dated, reasoned exception.
- `scan` runs before every deploy but is not yet a required check in the `main` ruleset.

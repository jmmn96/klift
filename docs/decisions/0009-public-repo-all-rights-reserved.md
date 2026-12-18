# 0009. Make the repo public, all rights reserved; protect main with a ruleset

- **Status:** Accepted
- **Date:** 2026-12-18
- **Related:** [ADR 0008](0008-deploy-from-main-iam-only-readyz.md), [ADR 0006](0006-name-klift-single-repo.md); `LICENSE`

## Context

Jose wants two things from Klift: a portfolio piece that prospective employers can read, and
possibly a paid app later. On GitHub Free, a private repo gets no branch protection, rulesets,
required status checks or environments (the API answers 403 "Upgrade to GitHub Pro"). Jose wants
every change to reach `main` through a pull request with passing checks.

## Decision

- The repo `jmmn96/klift` is public.
- `LICENSE` reserves all rights: people may read the code, not reuse, host or sell it.
- Commits use the GitHub noreply address. History was rewritten once, before going public, to
  remove a personal email. Personal notes live outside the repo.
- A ruleset on `main` requires a pull request and the CI checks to pass, and blocks direct and
  force pushes.
- Each same-repo pull request runs `terraform plan` with a separate read-only AWS role. Fork
  pull requests never get AWS credentials.
- The deploy trust on `main` (ADR 0008) stays.
- Actions logs are public. `ADMIN_EMAIL` is a repository secret (masked), not a variable, and
  the Terraform variable `admin_email` is `sensitive`. Fork pull requests need approval to run.

## Options considered

| Option | For | Against |
|---|---|---|
| **Public, all rights reserved** | Free protection and checks; employers can read it; reuse still needs permission | Anyone can read the code and the infra design; cannot be un-published |
| Private + GitHub Pro ($4/month) | Code stays private; rulesets work | Costs money; employers cannot see it |
| Private on Free, soft enforcement | $0, private | Direct pushes still land; only the deploy refuses them |
| Public, MIT or another open licence | Contributions, goodwill | Anyone may legally build a competing app from it |
| Public, Functional Source License | Source available, no competing use; Apache 2.0 after 2 years | Becomes open after 2 years; more to explain |

## Consequences

- Never commit secrets, personal data or account IDs; history is public and may be cloned.
- The copy in this repo is not the moat. Brand, App Store presence and users' data are.
- If a company or co-founder joins, revisit the licence (and the copyright holder).
- Public repos run fork pull requests only after approval; keep that setting on.

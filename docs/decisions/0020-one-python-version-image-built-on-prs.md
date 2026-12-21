# 0020. Use one Python version everywhere; build the Lambda image on every pull request

- **Status:** Accepted
- **Date:** 2026-12-21
- **Related:** ADR 0018 (pinned images, Dependabot), PR #18, PR #19, `.github/workflows/image.yml`

## Context

On 21 Dec 2026 Dependabot moved the Lambda base image from Python 3.13 to 3.15 (PR #18). Its
checks were green, but the deploy failed: the locked `pydantic-core` 2.46.5 had no arm64 wheel for
3.15, and the Lambda image has no compiler to build one. PR #19, merged a minute later, happened to
bring a version with the wheel. Two gaps let this through:

- `Dockerfile.lambda` was only built by the deploy, after the merge.
- The tests, the local image and the locks stayed on 3.13, so the tests did not run on the Python
  that production uses.

## Decision

**One Python minor version, now 3.15**, in `Dockerfile.lambda`, `Dockerfile`, the CI jobs and the
pip-compile locks. A change of version changes all of them in the same pull request.

**Every pull request builds `Dockerfile.lambda` on arm64** (`image.yml`) and sends the handler one
`/healthz` request through the Lambda emulator in the base image. It pushes nothing and has no AWS
access. The deploy still builds its own image, without a cache (ADR 0018).

## Options considered

| Option | For | Against |
|---|---|---|
| **3.15 everywhere** | Production already runs it; Lambda supports it until 2029 | New: some packages may lack wheels for a while |
| Back to 3.13 everywhere | Longest tested | A step back from what is live, for the same move later |
| **Image build in its own PR workflow** | Catches this failure before the merge; free on a public repo | One more job per PR |
| Image build as a job in `ci.yml` | One file less | `deploy.yml` reuses `ci.yml`, so each deploy would build twice |
| Push the PR's image and deploy that one | Ships exactly what was checked | PRs would need write access to ECR |

## Consequences

- A Dependabot pull request that changes the Python version of one Dockerfile is not complete: add
  the other places to it, or close it. Nothing checks this automatically.
- `image` blocks a merge only once it is a required check in the `main` ruleset.
- The local `python3` must be 3.15 to match, or use Docker.

# 0002. Cognito with PKCE; the API checks tokens against keys passed in at deploy

- **Status:** Accepted
- **Date:** 2026-12-16
- **Related:** `infra/app/auth.tf`, `app/auth.py`, `web/auth.js`, ADR 0001

## Context

The app is on the public internet and holds personal training data, so it needs sign-in.
The same sign-in must work for the website now and for an iPhone app later. The API
functions have no internet access (ADR 0001), so they cannot download signing keys when they run.

## Decision

- An Amazon Cognito user pool on the Lite plan (free up to 10,000 monthly active users).
- Self sign-up is off. Terraform creates the one user, and Cognito emails a temporary password.
  TOTP MFA is optional.
- A public app client (no secret) with the Authorization Code flow and PKCE. The browser
  stores the tokens and sends the access token as `Authorization: Bearer`.
- The API checks the RS256 signature, `iss`, expiry, and `client_id`/`aud`. The keys come
  from `OIDC_JWKS_JSON`, which Terraform reads from the user pool at deploy time and passes to Lambda.
- Local development uses `AUTH_MODE=dev` (one fixed user, no sign-in).

## Options considered

| Option | For | Against |
|---|---|---|
| **Cognito + PKCE + static keys** | Free; standard OIDC; works for web and native; no internet needed at runtime | Keys must be refreshed by a redeploy if they ever change |
| Cognito + fetch keys at runtime | Picks up key changes on its own | Needs a NAT gateway or VPC endpoint (ADR 0001) |
| ALB with built-in Cognito auth | No auth code in the app | Needs an ALB (cost); cookie-based, so a native app can't use it |
| A shared API key | Simplest | No real user identity; the key ends up in the browser |
| Auth0 / Clerk | Nicer hosted UI | Another vendor and account; costs at scale |

## Consequences

- Cognito does not rotate user pool keys. If an unknown key id appears, the API rejects the token (401)
  and logs that a redeploy is needed. `terraform apply` refreshes the keys.
- Tokens live in `localStorage`, which XSS could reach. A strict Content Security Policy
  (no inline scripts, `connect-src` limited to the API and Cognito) reduces that risk.
- An iOS app can reuse the same client, using `ASWebAuthenticationSession` with PKCE.
- `/api/v1/config` is public and tells any client how to sign in.

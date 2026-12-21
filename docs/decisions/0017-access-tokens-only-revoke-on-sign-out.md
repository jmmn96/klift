# 0017. Accept only access tokens; revoke the refresh token on sign-out; API docs only in dev

- **Status:** Accepted
- **Date:** 2026-12-21
- **Related:** ADR 0002 (this extends it), `app/auth.py`, `app/main.py`, `web/auth.js`, `infra/app/lambda.tf`

## Context

ADR 0002 has the API check the signature, `iss`, expiry and `client_id`/`aud`. A Cognito ID
token passes those checks too, because its `aud` is the app client id. An ID token tells the
client who signed in. It is not meant to authorize API calls, and the future iOS app should not
learn to send one.

Sign-out cleared the tokens in the browser and sent the user to Cognito's `/logout`. Cognito's
docs say `/logout` ends the managed-login session but does not revoke tokens already issued. A
refresh token copied before sign-out stayed valid for its full 30 days.

FastAPI served Swagger UI at `/api/docs` in AWS too. It loads its scripts from a public CDN, and
the Content Security Policy skips `/api/` paths. Those scripts would run on the same origin as
the tokens in `localStorage`.

## Decision

- The API accepts only access tokens: a token whose `token_use` is not `access` gets 401.
  Cognito puts `token_use` in every token it issues.
- Sign-out revokes the refresh token at Cognito's `/oauth2/revoke` (RFC 7009) before it clears
  the browser and calls `/logout`. `/api/v1/config` returns `revoke_url` (from
  `OIDC_REVOKE_URL`, else the issuer's `revocation_endpoint`), and the CSP's `connect-src` allows
  its origin.
- `/api/docs` and `/api/openapi.json` exist only with `AUTH_MODE=dev`.

## Options considered

| Option | For | Against |
|---|---|---|
| **Reject `token_use` other than `access`** | Blocks Cognito ID tokens; other IdPs, which have no `token_use`, still work | Doesn't tell ID tokens from access tokens for an IdP without `token_use` |
| Require `token_use == "access"` | Strictest for Cognito | Ties the API to Cognito's claim names for no gain today |
| Keep accepting ID tokens | No change | API access rests on a token not meant for it |
| **Revoke at `/oauth2/revoke` from the browser** | Standard; a simple form POST, no CORS preflight; the CSP already allows the Cognito domain | Best effort: offline sign-out leaves the token valid until it expires |
| `RevokeToken` / `GlobalSignOut` API | Same effect; `GlobalSignOut` also ends other devices | Extra CSP origin and preflight; `GlobalSignOut` needs the `aws.cognito.signin.user.admin` scope |
| **Docs only in dev** | Nothing third-party runs on the app's origin in AWS | No live API docs; the code and the README document the API |
| Self-host the Swagger assets | Keeps docs in AWS | More files to keep current, for a one-person API |

## Consequences

- Clients must send the access token. The web app already does. The iOS app must do the same.
- The API checks tokens locally, so an access token still works until it expires (60 minutes)
  after sign-out or revocation. A shorter access-token lifetime would narrow that window.
- If Klift moves to an IdP without `token_use`, revisit the check (for example, require
  `typ: at+jwt` from RFC 9068).
- The same change adds browser headers that need no decision of their own: HSTS,
  `Cross-Origin-Opener-Policy: same-origin`, a `Permissions-Policy`, `object-src 'none'` in the
  CSP, and `Cache-Control: no-store` on `/api/` responses.

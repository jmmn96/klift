"""Who is calling.

AUTH_MODE=dev  -> everyone is DEV_USER_ID. Local development only.
AUTH_MODE=oidc -> `Authorization: Bearer <JWT>` signed by OIDC_ISSUER (e.g. a Cognito
                  user pool). The same token works for the web app and a future iOS app.
"""
from __future__ import annotations

import json
import logging
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache

import jwt
from fastapi import HTTPException, Request, status

from .config import settings

log = logging.getLogger("klift.auth")


@dataclass(frozen=True)
class User:
    id: str
    email: str | None = None
    signed_in_at: datetime | None = None   # when they typed the password, not when the token was made. None in dev


@lru_cache(maxsize=1)
def discovery() -> dict:
    """OIDC discovery document (cached for the life of the process)."""
    url = settings.oidc_issuer + "/.well-known/openid-configuration"
    with urllib.request.urlopen(url, timeout=5) as resp:  # noqa: S310 - issuer is operator-configured https URL
        return json.load(resp)


class _StaticJwks:
    """Same interface as PyJWKClient, backed by OIDC_JWKS_JSON (no network)."""

    def __init__(self, raw: str):
        self._keys = {k.key_id: k for k in jwt.PyJWKSet.from_json(raw).keys}

    def get_signing_key_from_jwt(self, token: str):
        kid = jwt.get_unverified_header(token).get("kid")
        if kid not in self._keys:
            raise jwt.PyJWKClientError(f"Unknown signing key {kid!r}: redeploy to refresh OIDC_JWKS_JSON")
        return self._keys[kid]


@lru_cache(maxsize=1)
def _jwks():
    if settings.oidc_jwks_json:
        return _StaticJwks(settings.oidc_jwks_json)
    url = settings.oidc_jwks_url or discovery().get("jwks_uri") or settings.oidc_issuer + "/.well-known/jwks.json"
    return jwt.PyJWKClient(url, cache_keys=True, lifespan=3600)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, detail, headers={"WWW-Authenticate": "Bearer"})


def verify_token(token: str) -> User:
    try:
        key = _jwks().get_signing_key_from_jwt(token).key
        claims = jwt.decode(
            token, key, algorithms=["RS256"], issuer=settings.oidc_issuer, leeway=30,
            options={"verify_aud": False, "require": ["exp", "iat", "sub", "iss"]},
        )
    except (jwt.PyJWTError, OSError) as exc:
        log.info("token rejected: %s", exc)
        raise _unauthorized("Invalid or expired token") from exc

    # Access tokens only (ADR 0017). Cognito marks every token with token_use; an ID token says who
    # signed in to the client, not that the client may call the API.
    if claims.get("token_use", "access") != "access":
        raise _unauthorized("Send an access token")

    # Cognito access tokens carry client_id; ID tokens and most other IdPs carry aud.
    aud = claims.get("aud")
    auds = aud if isinstance(aud, list) else [aud]
    if settings.oidc_client_id not in auds and claims.get("client_id") != settings.oidc_client_id:
        raise _unauthorized("Token was issued for another client")
    return User(id=str(claims["sub"]), email=claims.get("email"),
                signed_in_at=datetime.fromtimestamp(int(claims.get("auth_time", claims["iat"])), timezone.utc))


def current_user(request: Request) -> User:
    if settings.auth_mode == "dev":
        return User(id=settings.dev_user_id)
    header = request.headers.get("authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise _unauthorized("Sign in required")
    return verify_token(token.strip())


def public_config() -> dict:
    """What the browser needs to start a PKCE sign-in. No secrets."""
    if settings.auth_mode != "oidc":
        return {"auth_mode": "dev"}
    authorize, token, revoke = settings.oidc_authorize_url, settings.oidc_token_url, settings.oidc_revoke_url
    if not (authorize and token):
        doc = discovery()
        authorize = authorize or doc["authorization_endpoint"]
        token = token or doc["token_endpoint"]
        revoke = revoke or doc.get("revocation_endpoint", "")
    return {
        "auth_mode": "oidc",
        "client_id": settings.oidc_client_id,
        "authorize_url": authorize,
        "token_url": token,
        "revoke_url": revoke or None,  # sign-out revokes the refresh token here (ADR 0017)
        "logout_url": settings.oidc_logout_url or None,
        "scope": settings.oidc_scope,
        # Sign in again with this client and scope, then call DeleteUser at `url` with that access token (ADR 0061)
        "delete_sign_in": {"client_id": settings.delete_client_id, "scope": "aws.cognito.signin.user.admin", "url": settings.delete_user_url}
        if settings.delete_client_id and settings.delete_user_url else None,
    }

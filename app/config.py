"""Settings from environment variables. See README for the full list."""
from __future__ import annotations

import os
from dataclasses import dataclass, field


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def build_db_url(password: str | None = None) -> str:
    """Build the URL from DB_HOST/DB_USER/DB_PASSWORD/... without hand-escaping the password.
    `password` overrides DB_PASSWORD: the migrate Lambda gets the RDS-managed master password
    in its invoke payload, never in its environment (ADR 0007)."""
    from sqlalchemy.engine import URL
    return URL.create(
        "postgresql+psycopg", username=_env("DB_USER", "klift"),
        password=password or _env("DB_PASSWORD") or None,
        host=_env("DB_HOST"), port=int(_env("DB_PORT", "5432")), database=_env("DB_NAME", "klift"),
        query={"sslmode": _env("DB_SSLMODE", "require")},
    ).render_as_string(hide_password=False)


def _db_url() -> str:
    """DATABASE_URL wins. Otherwise build it from DB_HOST/DB_USER/DB_PASSWORD/..."""
    raw = _env("DATABASE_URL")
    if raw:
        for prefix in ("postgres://", "postgresql://"):
            if raw.startswith(prefix):
                return "postgresql+psycopg://" + raw[len(prefix):]
        return raw
    if _env("DB_HOST"):
        return build_db_url()
    return "postgresql+psycopg://klift:klift@localhost:5432/klift"


@dataclass(frozen=True)
class Settings:
    database_url: str = field(default_factory=_db_url)
    # "dev": every request is DEV_USER_ID (local only). "oidc": Bearer JWT from OIDC_ISSUER.
    auth_mode: str = field(default_factory=lambda: _env("AUTH_MODE", "dev"))
    dev_user_id: str = field(default_factory=lambda: _env("DEV_USER_ID", "dev-user"))
    # Nothing is stored for a user who has not agreed to the privacy notice (ADR 0043). Off in dev, where there is one user.
    require_consent: bool = field(default_factory=lambda: _env(
        "REQUIRE_CONSENT", "true" if _env("AUTH_MODE", "dev") == "oidc" else "false").lower() in ("1", "true", "yes"))
    oidc_issuer: str = field(default_factory=lambda: _env("OIDC_ISSUER").rstrip("/"))
    oidc_client_id: str = field(default_factory=lambda: _env("OIDC_CLIENT_ID"))
    oidc_jwks_url: str = field(default_factory=lambda: _env("OIDC_JWKS_URL"))
    oidc_authorize_url: str = field(default_factory=lambda: _env("OIDC_AUTHORIZE_URL"))
    oidc_token_url: str = field(default_factory=lambda: _env("OIDC_TOKEN_URL"))
    oidc_logout_url: str = field(default_factory=lambda: _env("OIDC_LOGOUT_URL"))
    oidc_revoke_url: str = field(default_factory=lambda: _env("OIDC_REVOKE_URL"))
    oidc_scope: str = field(default_factory=lambda: _env("OIDC_SCOPE", "openid email"))
    # Deleting your own sign-in at Cognito (ADR 0062). Both empty: the apps offer to delete the data only.
    delete_client_id: str = field(default_factory=lambda: _env("DELETE_CLIENT_ID"))
    delete_user_url: str = field(default_factory=lambda: _env("DELETE_USER_URL"))
    # Static JSON Web Key Set. Set it when the app has no route to the internet
    # (Lambda in private subnets): the keys are then never fetched at runtime.
    oidc_jwks_json: str = field(default_factory=lambda: _env("OIDC_JWKS_JSON"))
    # Database connection behaviour.
    #   DB_POOL=null     open and close a connection per request (Lambda; lets Aurora auto-pause)
    #   DB_IAM_AUTH=true connect with a 15-minute RDS IAM token instead of a password
    db_pool: str = field(default_factory=lambda: _env("DB_POOL", "queue"))
    db_iam_auth: bool = field(default_factory=lambda: _env("DB_IAM_AUTH").lower() in ("1", "true", "yes"))
    #   DB_WAKE_S        how long one request waits for a paused Aurora. Below Lambda's 29 s, so the answer still gets out
    db_wake_s: float = field(default_factory=lambda: float(_env("DB_WAKE_S", "22")))
    aws_region: str = field(default_factory=lambda: _env("AWS_REGION", "eu-north-1"))
    # Extra browser origins allowed to call the API (e.g. a Capacitor iOS shell).
    cors_origins: tuple[str, ...] = field(default_factory=lambda: tuple(
        o.strip() for o in _env("CORS_ORIGINS").split(",") if o.strip()))

    def check(self) -> None:
        if self.auth_mode not in ("dev", "oidc"):
            raise RuntimeError("AUTH_MODE must be 'dev' or 'oidc'")
        if self.auth_mode == "oidc" and not (self.oidc_issuer and self.oidc_client_id):
            raise RuntimeError("AUTH_MODE=oidc needs OIDC_ISSUER and OIDC_CLIENT_ID")


settings = Settings()

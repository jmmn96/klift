"""AWS Lambda entry points. One container image, two functions:

    klift-api      CMD app.lambda_handler.http     (API Gateway HTTP API -> FastAPI via Mangum)
    klift-migrate  CMD app.lambda_handler.migrate  (invoked by the deploy pipeline)
"""
from __future__ import annotations

import logging

from mangum import Mangum

logging.getLogger().setLevel(logging.INFO)


def _api():
    from .main import app
    return Mangum(app, lifespan="auto")


_handler = None


def http(event, context):
    global _handler
    if _handler is None:
        _handler = _api()
    return _handler(event, context)


def migrate(event, context):
    """The deploy pipeline sends {"db_password": ...}: the RDS-managed master password, read
    from Secrets Manager by the runner (ADR 0007). Never log the event or the URL."""
    from . import migrate as m
    from .catalogue import EXERCISES, WODS
    from .config import _env, build_db_url
    password = (event or {}).get("db_password") if isinstance(event, dict) else None
    url = None
    if password:
        if not _env("DB_HOST"):
            raise RuntimeError("db_password given but DB_HOST is not set")
        url = build_db_url(password)
    applied = m.run(database_url=url)
    return {"applied": applied, "exercises": len(EXERCISES), "wods": len(WODS)}

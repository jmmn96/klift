from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import DataError

from . import api
from .auth import public_config
from .config import settings
from .db import DatabaseAsleep, engine
from .request_log import RequestLog

WEB_DIR = Path(__file__).resolve().parent.parent / "web"
log = logging.getLogger("klift")


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.check()
    log.debug("starting; auth_mode=%s", settings.auth_mode)  # in Lambda this runs around every request
    yield
    engine.dispose()


# API docs only in local dev (ADR 0017): Swagger UI loads its scripts from a CDN, and in AWS the
# page would run them on the origin that holds the sign-in tokens.
_DEV = settings.auth_mode == "dev"
app = FastAPI(title="Klift API", version="1.0.0", lifespan=lifespan, redoc_url=None,
              docs_url="/api/docs" if _DEV else None, openapi_url="/api/openapi.json" if _DEV else None)

if settings.cors_origins:
    app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins),
                       allow_methods=["GET", "POST", "PUT", "DELETE"], allow_headers=["Authorization", "Content-Type"])


@lru_cache(maxsize=1)
def _csp() -> str:
    connect = ["'self'"]
    try:
        cfg = public_config()
        for url in (cfg.get("token_url"), cfg.get("revoke_url"), (cfg.get("delete_sign_in") or {}).get("url")):
            if url:
                parts = urlsplit(url)
                origin = f"{parts.scheme}://{parts.netloc}"
                if origin not in connect:
                    connect.append(origin)
    except Exception:  # noqa: BLE001 - IdP unreachable at first request; page still loads
        log.warning("could not read OIDC config for CSP")
        _csp.cache_clear()
    return ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; object-src 'none'; "
            f"connect-src {' '.join(connect)}; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")


SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Strict-Transport-Security": "max-age=63072000; includeSubDomains",  # browsers ignore it over http
    "Cross-Origin-Opener-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
}


@app.middleware("http")
async def headers(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    for name, value in SECURITY_HEADERS.items():
        response.headers.setdefault(name, value)
    if path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")  # personal data: keep it out of caches
    else:
        response.headers.setdefault("Content-Security-Policy", _csp())
        response.headers.setdefault("Cache-Control", "no-cache")  # revalidate after each deploy
    return response


app.add_middleware(RequestLog)  # added last, so it is around the others


@app.exception_handler(DataError)
def cannot_store(_: Request, exc: DataError):
    """Postgres refused a value: an id or a number out of range, or a zero byte in a text."""
    log.warning("value refused: %s", type(exc.orig).__name__)  # never the value itself; the request log has the route
    return JSONResponse({"detail": "Klift can't store or look up one of these values"}, status_code=422)


@app.exception_handler(DatabaseAsleep)
def still_waking(_: Request, __: DatabaseAsleep):
    return JSONResponse({"detail": "The database is waking up. Try again in a few seconds."}, status_code=503, headers={"Retry-After": "3"})


@app.get("/healthz", include_in_schema=False)
def healthz():
    return {"ok": True}


@app.get("/readyz", include_in_schema=False)
def readyz():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001
        log.exception("database not ready")
        return JSONResponse({"ok": False}, status_code=503)
    return {"ok": True}


@app.get("/api/v1/config", tags=["config"])
def config():
    """Public: tells the web or iOS client how to sign in."""
    return public_config()


app.include_router(api.router)
app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")

from __future__ import annotations

import itertools
import logging
import time
from collections.abc import Iterator

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from . import request_log
from .config import settings

log = logging.getLogger("klift.db")


class DatabaseAsleep(Exception):
    """No connection within DB_WAKE_S. Nothing was read or saved: the request can be sent again."""


def build_engine(url: str | None = None):
    url = url or settings.database_url
    kwargs: dict = {"hide_parameters": True}  # an error in the logs must not carry someone's training (ADR 0043)
    if settings.db_pool == "null":
        kwargs["poolclass"] = NullPool  # no idle connections, so a paused Aurora can stay paused
    else:
        kwargs.update(pool_pre_ping=True, pool_size=5, max_overflow=5, pool_recycle=1800)
    engine = create_engine(url, **kwargs)

    @event.listens_for(engine, "do_connect")
    def _connect(dialect, _conn_rec, cargs, cparams):
        if settings.db_iam_auth:
            # Signed locally with the function's role: no network call, works with no internet route.
            import boto3
            u = make_url(url)
            cparams["password"] = boto3.client("rds", region_name=settings.aws_region).generate_db_auth_token(
                DBHostname=u.host, Port=u.port or 5432, DBUsername=u.username, Region=settings.aws_region)
        # Aurora Serverless v2 at 0 ACU takes about 15 s to resume, and longer after a day or more. Trying to connect
        # is what wakes it, so keep trying for as long as this request can wait.
        start = time.monotonic()
        until = start + settings.db_wake_s
        for attempt in itertools.count(1):
            cparams["connect_timeout"] = max(2, int(until - time.monotonic()))
            try:
                conn = dialect.connect(*cargs, **cparams)
                request_log.add("db_connects", 1)
                request_log.add("db_connect_ms", (time.monotonic() - start) * 1000)
                return conn
            except dialect.loaded_dbapi.OperationalError as exc:
                wait = min(1.5 * attempt, 4)
                if time.monotonic() + wait + 2 > until:
                    request_log.add("db_connect_ms", (time.monotonic() - start) * 1000)   # no db_connects: it never answered
                    log.error("database not reachable in %.0f s: %s", settings.db_wake_s, exc)
                    raise DatabaseAsleep from exc
                log.warning("database not reachable yet (attempt %d), retrying in %.1fs", attempt, wait)
                time.sleep(wait)

    return engine


engine = build_engine()
SessionLocal = sessionmaker(engine, expire_on_commit=False)


@event.listens_for(Session, "after_begin")
def _say_who(session: Session, _transaction, connection) -> None:
    """Tell Postgres who is asking, for this transaction only (ADR 0039). A commit ends it and the next
    transaction says it again, so a pooled connection never carries one user into another's request."""
    if user_id := session.info.get("user_id"):
        connection.execute(text("SELECT set_config('app.user_id', :id, true)"), {"id": user_id})


def get_session() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session

"""Apply SQL migrations in order, then upsert the built-in catalogue.

Safe to run from every pod's init container: a Postgres advisory lock serialises
concurrent runs, and each file is applied once (recorded in schema_migrations).

    python -m app.migrate
"""
from __future__ import annotations

import json
import logging
import os
import re
import sys
import time
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

from . import run_kinds
from .catalogue import EXERCISES, WODS
from .config import settings

MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"
LOCK_KEY = 724_501  # arbitrary, constant for this app
WAKE_S = 120  # how long to keep trying; the Lambda stops at 300 s
log = logging.getLogger("klift.migrate")

_UPSERT_EXERCISES = text("""
    INSERT INTO exercises (slug, name, category, equipment, unilateral, timed, aliases,
                           primary_muscles, secondary_muscles)
    SELECT e.slug, e.name, e.category, e.equipment, e.unilateral, e.timed,
           ARRAY(SELECT jsonb_array_elements_text(e.aliases)),
           ARRAY(SELECT jsonb_array_elements_text(e.primary_muscles)),
           ARRAY(SELECT jsonb_array_elements_text(e.secondary_muscles))
    FROM jsonb_to_recordset(CAST(:rows AS jsonb))
         AS e(slug text, name text, category text, equipment text, unilateral boolean, timed boolean, aliases jsonb,
              primary_muscles jsonb, secondary_muscles jsonb)
    ON CONFLICT (slug) WHERE owner_id IS NULL DO UPDATE
       SET name = EXCLUDED.name, category = EXCLUDED.category, equipment = EXCLUDED.equipment,
           unilateral = EXCLUDED.unilateral, timed = EXCLUDED.timed, aliases = EXCLUDED.aliases,
           primary_muscles = EXCLUDED.primary_muscles, secondary_muscles = EXCLUDED.secondary_muscles
""")

_UPSERT_WODS = text("""
    INSERT INTO wods (slug, name, category, score_type, description, time_cap_s, primary_muscles, secondary_muscles)
    SELECT w.slug, w.name, w.category, w.score_type, w.description, w.time_cap_s,
           ARRAY(SELECT jsonb_array_elements_text(w.primary_muscles)),
           ARRAY(SELECT jsonb_array_elements_text(w.secondary_muscles))
    FROM jsonb_to_recordset(CAST(:rows AS jsonb))
         AS w(slug text, name text, category text, score_type text, description text, time_cap_s integer,
              primary_muscles jsonb, secondary_muscles jsonb)
    ON CONFLICT (slug) WHERE owner_id IS NULL DO UPDATE
       SET name = EXCLUDED.name, category = EXCLUDED.category, score_type = EXCLUDED.score_type,
           description = EXCLUDED.description, time_cap_s = EXCLUDED.time_cap_s,
           primary_muscles = EXCLUDED.primary_muscles, secondary_muscles = EXCLUDED.secondary_muscles
""")

# Every lift and WOD result belongs to a session (ADR 0016). Idempotent: backfills existing rows
# on the first run and attaches rows the previous app version wrote during a deploy.
_ATTACH_ORPHANS = """
    INSERT INTO sessions (user_id, performed_on)
    SELECT DISTINCT o.user_id, o.performed_on
    FROM (SELECT user_id, performed_on FROM lift_entries WHERE session_id IS NULL
          UNION SELECT user_id, performed_on FROM wod_results WHERE session_id IS NULL) o
    WHERE NOT EXISTS (SELECT 1 FROM sessions s WHERE s.user_id = o.user_id AND s.performed_on = o.performed_on);

    UPDATE lift_entries e SET session_id = (
        SELECT s.id FROM sessions s WHERE s.user_id = e.user_id AND s.performed_on = e.performed_on
        ORDER BY s.created_at DESC LIMIT 1)
    WHERE e.session_id IS NULL;

    UPDATE wod_results r SET session_id = (
        SELECT s.id FROM sessions s WHERE s.user_id = r.user_id AND s.performed_on = r.performed_on
        ORDER BY s.created_at DESC LIMIT 1)
    WHERE r.session_id IS NULL;
"""


_ROLE_RE = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")


def _grant_app_role(conn, role: str) -> None:
    """Least-privilege login role for the running app: data access only, no DDL.
    On RDS/Aurora it also gets rds_iam, so it signs in with IAM tokens and has no password."""
    if not _ROLE_RE.match(role):
        raise ValueError(f"invalid APP_DB_ROLE {role!r}")
    db = conn.execute(text("SELECT current_database()")).scalar_one()
    conn.connection.driver_connection.execute(f"""
        DO $$ BEGIN
          IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '{role}') THEN CREATE ROLE {role} LOGIN; END IF;
          IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'rds_iam') THEN GRANT rds_iam TO {role}; END IF;
        END $$;
        GRANT CONNECT ON DATABASE "{db}" TO {role};
        GRANT USAGE ON SCHEMA public TO {role};
        GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {role};
        GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {role};
        REVOKE ALL ON schema_migrations FROM {role};
    """)


def _wait_until_awake(engine) -> None:
    """A paused Aurora can need longer than one try, most of all after a long pause. Trying to connect is what wakes it."""
    until = time.monotonic() + WAKE_S
    while True:
        try:
            with engine.connect():
                return
        except OperationalError as exc:
            if "password authentication failed" in str(exc.orig) or time.monotonic() + 3 >= until:
                raise
            log.warning("database not reachable yet (%s), trying again", type(exc.orig).__name__)
            time.sleep(3)


def run(database_url: str | None = None, app_role: str | None = None) -> list[str]:
    app_role = app_role if app_role is not None else os.environ.get("APP_DB_ROLE", "")
    engine = create_engine(database_url or settings.database_url, connect_args={"connect_timeout": 20})
    applied_now: list[str] = []
    try:
        _wait_until_awake(engine)
        with engine.begin() as conn:
            conn.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": LOCK_KEY})
            conn.execute(text(
                "CREATE TABLE IF NOT EXISTS schema_migrations ("
                " version text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())"))
            done = {r[0] for r in conn.execute(text("SELECT version FROM schema_migrations"))}
            raw = conn.connection.driver_connection  # psycopg connection, same transaction
            for path in sorted(MIGRATIONS.glob("*.sql")):
                if path.stem in done:
                    continue
                log.info("applying %s", path.name)
                raw.execute(path.read_text())  # no params: multi-statement files are allowed
                conn.execute(text("INSERT INTO schema_migrations (version) VALUES (:v)"), {"v": path.stem})
                applied_now.append(path.stem)
            raw.execute(_ATTACH_ORPHANS)  # several statements, no params
            log.info("runs with a new kind: %d", run_kinds.judge_unchecked(conn))
            conn.execute(text("DELETE FROM deleted_accounts WHERE deleted_at < now() - interval '1 day'"))  # no token is left (ADR 0061)
            conn.execute(_UPSERT_EXERCISES, {"rows": json.dumps(EXERCISES)})
            conn.execute(_UPSERT_WODS, {"rows": json.dumps(WODS)})
            if app_role:
                _grant_app_role(conn, app_role)
    finally:
        engine.dispose()
    return applied_now


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    try:
        applied = run()
    except Exception:  # noqa: BLE001 - log and exit non-zero so the init container fails visibly
        log.exception("migration failed")
        sys.exit(1)
    log.info("migrations applied: %s; catalogue: %d exercises, %d WODs",
             applied or "none", len(EXERCISES), len(WODS))

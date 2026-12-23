"""Tests run against a real PostgreSQL database (TEST_DATABASE_URL).

    createdb klift_test
    TEST_DATABASE_URL=postgresql://klift:klift@localhost:5432/klift_test pytest
"""
import os

os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql://klift:klift@localhost:5432/klift_test")
os.environ["AUTH_MODE"] = "dev"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, event, text  # noqa: E402

from app import migrate  # noqa: E402
from app.auth import User, current_user  # noqa: E402
from app.config import settings  # noqa: E402
from app.db import engine  # noqa: E402
from app.main import app  # noqa: E402


APP_ROLE = "klift_app_tests"


@event.listens_for(engine, "connect")
def _limited_role(dbapi_conn, _record):
    """The API runs with the same limited role as in AWS, not as the owner of the tables (ADR 0003, 0039)."""
    dbapi_conn.execute(f"SET ROLE {APP_ROLE}")
    dbapi_conn.commit()


@pytest.fixture(scope="session", autouse=True)
def fresh_schema():
    eng = create_engine(settings.database_url)
    with eng.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    eng.dispose()
    migrate.run(app_role=APP_ROLE)
    yield


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def as_user():
    """Switch the calling user: as_user('bob')."""
    def _set(uid: str):
        app.dependency_overrides[current_user] = lambda: User(id=uid)
    yield _set
    app.dependency_overrides.pop(current_user, None)

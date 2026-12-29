"""A deleted account stays deleted: a device that is still signed in can't put anything back (ADR 0061)."""
import re
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine, text
from test_api import oidc  # noqa: F401 - a fixture
from test_consent import IDS as SOME_IDS
from test_isolation import AGREE, CSV, P, cases, fill, ok, routes, rows_of

from app import api, auth, migrate
from app.auth import User, current_user
from app.config import settings
from app.main import app

NOW = datetime.now(timezone.utc)
IDS = {**SOME_IDS, "import_id": "00000000-0000-4000-8000-000000000000"}


@pytest.fixture()
def signed_in(client):
    """Someone who typed the password at `at`."""
    def _set(uid: str, at: datetime):
        app.dependency_overrides[current_user] = lambda: User(id=uid, signed_in_at=at)
    yield _set
    app.dependency_overrides.pop(current_user, None)


def notes() -> set[str]:
    eng = create_engine(settings.database_url)
    with eng.connect() as c:
        found = set(c.execute(text("SELECT sub FROM deleted_accounts")).scalars())
    eng.dispose()
    return found


def test_no_route_works_for_a_sign_in_from_before(client, signed_in):
    signed_in("gone_other", NOW - timedelta(hours=1))
    fill(client)
    other = rows_of("gone_other")
    signed_in("gone_me", NOW - timedelta(minutes=50))
    fill(client)
    assert client.delete(f"{P}/me").status_code == 204
    assert not any(rows_of("gone_me").values()) and rows_of("gone_other") == other

    known, tried = cases(IDS, 1), 0
    no_database = {("GET", "/config"), ("GET", "/me")}
    for method, path in routes():
        if (method, path) == ("DELETE", "/me"):
            continue
        for body in known.get((method, path), [None]):
            url = P + re.sub(r"\{(\w+)\}", lambda m: str(IDS[m[1]]), path)
            r = client.request(method, url, params={"start": "2026-12-28"} if path.startswith("/plan/") else None,
                               **({"content": body, "headers": CSV} if isinstance(body, str) else {"json": body}))
            if r.status_code == 200 and method == "GET":      # the same for everybody: nothing of the user in it
                no_database.add((method, path))
                continue
            assert r.status_code == 401, (method, path, r.text)
            tried += 1
    assert tried > 40 and no_database <= {("GET", "/config"), ("GET", "/me"), ("GET", "/races")}
    assert client.put(f"{P}/consent", json=AGREE).status_code == 401   # so nobody can agree again and go on
    assert not any(rows_of("gone_me").values())


def test_it_can_be_sent_again_and_someone_who_signs_in_later_starts_again(client, signed_in):
    signed_in("gone_again", NOW - timedelta(minutes=5))
    ok(client.delete(f"{P}/me"))
    ok(client.delete(f"{P}/me"))                            # the sign-in could not be deleted: the same button works
    signed_in("gone_again", datetime.now(timezone.utc) + timedelta(seconds=1))
    fill(client)


def test_deleting_only_the_data_keeps_the_sign_in(client, signed_in):
    signed_in("stays", NOW - timedelta(minutes=5))
    ok(client.delete(f"{P}/me/data"))
    fill(client)
    assert "stays" not in notes()


def test_the_note_is_gone_after_a_day(client):
    eng = create_engine(settings.database_url)
    with eng.begin() as c:
        c.execute(text("INSERT INTO deleted_accounts VALUES ('old_note', now() - interval '25 hours'), ('new_note', now() - interval '2 hours')"))
    eng.dispose()
    migrate.run(app_role="")
    assert "new_note" in notes() and "old_note" not in notes()


def test_the_time_is_when_they_signed_in_not_when_the_token_was_renewed(oidc):  # noqa: F811
    at = int((NOW - timedelta(days=3)).timestamp())
    assert auth.verify_token(oidc(auth_time=at)).signed_in_at.timestamp() == at
    assert auth.verify_token(oidc()).signed_in_at is not None      # an identity provider without auth_time: the token's own time


def test_only_one_route_skips_the_check():
    skips = [(sorted(r.methods), r.path) for r in api.router.routes
             if any(d.call is api.closing_session for d in r.dependant.dependencies)]
    assert skips == [(["DELETE"], "/me")] or skips == [(["DELETE"], f"{P}/me")]

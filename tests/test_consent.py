"""Nothing is stored before someone agrees to the privacy notice (ADR 0043)."""
import re
from dataclasses import replace
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from test_isolation import AGREE, P, cases, fill, ok, routes, rows_of

from app import api, consent
from app.config import Settings, settings

ROOT = Path(__file__).parent.parent
IDS = {"exercise_id": 1, "wod_id": 1, "measured_on": "2026-12-01", "goal": "toe_touch",
       **{k: "00000000-0000-4000-8000-000000000000" for k in ("session_id", "entry_id", "result_id", "routine_id", "run_id", "activity_id", "planned_id")}}


@pytest.fixture()
def asks(monkeypatch):
    """As in AWS. The tests run in dev, where nobody is asked."""
    monkeypatch.setattr(api, "settings", replace(settings, require_consent=True))


def test_on_in_aws_and_off_in_dev(monkeypatch):
    monkeypatch.delenv("REQUIRE_CONSENT", raising=False)
    monkeypatch.setenv("AUTH_MODE", "oidc")
    assert Settings().require_consent is True
    monkeypatch.setenv("AUTH_MODE", "dev")
    assert Settings().require_consent is False


def test_a_new_account_can_store_nothing_until_it_agrees(client, as_user, asks):
    as_user("new_here")
    known, tried = cases(IDS, 1), 0
    for method, path in routes():
        if method not in ("POST", "PUT", "PATCH") or path == "/consent":
            continue
        for body in known[(method, path)]:
            url = P + re.sub(r"\{(\w+)\}", lambda m: str(IDS[m[1]]), path)
            r = client.request(method, url, **({"content": body, "headers": {"content-type": "text/csv"}} if isinstance(body, str) else {"json": body}))
            assert (r.status_code, r.json()["detail"]) == (403, consent.FIRST), (method, path)
            tried += 1
    assert tried > 20 and not any(rows_of("new_here").values())
    assert client.get(f"{P}/bootstrap").json()["consent"] == {"version": 2, "agreed": None, "needed": True}
    assert client.get(f"{P}/export/all.json").status_code == 200 and client.delete(f"{P}/me/data").status_code == 204
    assert ok(client.put(f"{P}/consent", json=AGREE)) == {"version": 2, "agreed": 2, "needed": False}
    assert ok(client.put(f"{P}/consent", json=AGREE))["agreed"] == 2        # twice is fine
    fill(client)                                                             # everything can be stored now


@pytest.mark.parametrize("change,code", [({"old_enough": False}, 422), ({"in_offered_country": False}, 422), ({"health_data": False}, 422),
                                         ({"old_enough": None}, 422), ({"health_data": "no"}, 422), ({"version": 1}, 409), ({"version": 3}, 409)])
def test_half_an_agreement_is_none(client, as_user, asks, change, code):
    as_user("half")
    assert client.put(f"{P}/consent", json={**AGREE, **change}).status_code == code
    assert client.put(f"{P}/consent", json={k: v for k, v in AGREE.items() if k not in change}).status_code == 422
    assert client.get(f"{P}/bootstrap").json()["consent"]["agreed"] is None


def test_a_new_version_asks_again_but_an_old_app_keeps_saving(client, as_user, asks, monkeypatch):
    as_user("reader")
    monkeypatch.setattr(consent, "VERSION", 1)
    ok(client.put(f"{P}/consent", json={**AGREE, "version": 1}))
    monkeypatch.setattr(consent, "VERSION", 2)
    assert client.get(f"{P}/bootstrap").json()["consent"] == {"version": 2, "agreed": 1, "needed": True}
    assert client.post(f"{P}/sessions", json={"performed_on": "2026-12-01"}).status_code == 201
    assert ok(client.put(f"{P}/consent", json={**AGREE, "version": 2})) == {"version": 2, "agreed": 2, "needed": False}
    assert [c["version"] for c in client.get(f"{P}/export/all.json").json()["consents"]] == [1, 2]      # when to which


def test_deleting_everything_takes_the_agreement_back(client, as_user, asks):
    as_user("leaver")
    ok(client.put(f"{P}/consent", json=AGREE))
    ok(client.post(f"{P}/sessions", json={"performed_on": "2026-12-01"}))
    ok(client.delete(f"{P}/me/data"))
    assert client.post(f"{P}/sessions", json={"performed_on": "2026-12-01"}).status_code == 403


def test_accounts_from_before_keep_saving_and_are_asked(client, as_user, asks):
    """What migration 010 does with the accounts it finds, whatever they stored."""
    as_user("old_timer")
    eng = create_engine(settings.database_url)
    with eng.begin() as c:
        c.execute(text("INSERT INTO bodyweight (user_id, measured_on, weight_kg) VALUES ('old_timer', '2026-12-01', 80)"))
        c.execute(text("INSERT INTO wods (slug, name, score_type, description, owner_id) VALUES ('w', 'W', 'reps', '', 'old_owner')"))
        c.execute(text((ROOT / "migrations/010_consents.sql").read_text().split("-- Version 0")[1].split("\n", 1)[1]))
        assert c.scalar(text("SELECT count(*) FROM consents WHERE version = 0 AND user_id IN ('old_timer', 'old_owner')")) == 2
        assert c.scalar(text("SELECT count(*) FROM consents WHERE user_id IS NULL")) == 0
    eng.dispose()
    assert client.post(f"{P}/sessions", json={"performed_on": "2026-12-01"}).status_code == 201
    assert client.get(f"{P}/bootstrap").json()["consent"] == {"version": 2, "agreed": 0, "needed": True}


def test_the_notice_is_public_and_has_this_version(client):
    r = client.get("/privacy.html")
    assert r.status_code == 200 and "script-src 'self'" in r.headers["content-security-policy"]
    assert f"Version {consent.VERSION}," in r.text and f"Versión {consent.VERSION}," in r.text


def test_an_error_in_the_logs_carries_no_values():
    from app.db import engine
    assert engine.hide_parameters is True

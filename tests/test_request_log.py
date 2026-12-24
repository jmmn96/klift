"""One line per request, and nothing in it about a person (ADR 0045)."""
import json
import logging
import re

import pytest
from fastapi.testclient import TestClient
from test_api import _http_event
from test_isolation import AGREE, CSV, MARK, P, cases, fill, routes

from app import db, request_log
from app.main import app

ALWAYS = {"event", "method", "route", "status", "ms", "bytes", "cold"}
SOMETIMES = {"db_connects", "db_connect_ms", "error", "request_id"}


@pytest.fixture()
def lines(monkeypatch):
    """What the request log writes, as text."""
    found: list[str] = []

    class Keep(logging.Handler):
        def emit(self, record):
            found.append(record.getMessage())
    monkeypatch.setattr(request_log.line, "handlers", [Keep()])
    monkeypatch.setattr(request_log.line, "level", logging.INFO)
    return found


def test_no_route_writes_ids_dates_or_texts(client, as_user, lines):
    as_user("log_alice")
    a = fill(client)
    lines.clear()
    sent = 0
    for method, path in routes():
        for body in cases(a, a["exercise_id"]).get((method, path), [None]):
            url = P + re.sub(r"\{(\w+)\}", lambda m: str(a[m[1]]), path) + f"?from=2026-12-01&note={MARK}"
            client.request(method, url, **({"content": body, "headers": CSV} if isinstance(body, str) else {"json": body}))
            sent += 1
            entry = json.loads(lines[-1])
            assert len(lines) == sent and entry["route"] == P + path and entry["method"] == method
            assert ALWAYS <= set(entry) <= ALWAYS | SOMETIMES
    text = "\n".join(lines)
    for secret in ("log_alice", MARK, "2026", *(str(a[k]) for k in a if k.endswith("_id") and k not in ("exercise_id", "wod_id"))):
        assert secret not in text, secret


def test_files_and_unknown_addresses(client, lines):
    for path in ("/", "/app.js", "/wp-admin/setup.php?user=me", "/api/v1/nothing/here", "/healthz"):
        client.get(path)
    assert [(json.loads(x)["route"], json.loads(x)["status"]) for x in lines] == [
        ("static", 200), ("static", 200), ("unknown", 404), ("unknown", 404), ("/healthz", 200)]
    assert "wp-admin" not in "".join(lines) and json.loads(lines[1])["bytes"] > 50_000


def test_a_fault_says_what_kind_and_no_more(as_user, lines, monkeypatch):
    from app import api
    as_user("faulty")

    def broken(*_):
        raise RuntimeError(f"cannot read {MARK}")
    monkeypatch.setattr(api.consent, "agreed", broken)
    r = TestClient(app, raise_server_exceptions=False).put(f"{P}/consent", json=AGREE)
    entry = json.loads(lines[-1])
    assert r.status_code == entry["status"] == 500 and entry["error"] == "RuntimeError" and MARK not in lines[-1]


def test_the_wait_for_the_database(client, as_user, lines, monkeypatch):
    as_user("waiter")
    db.engine.dispose()
    client.get(f"{P}/settings")
    entry = json.loads(lines[-1])
    assert entry["db_connects"] == 1 and 0 < entry["db_connect_ms"] <= entry["ms"]
    client.get("/healthz")
    assert "db_connects" not in json.loads(lines[-1]) and "db_connect_ms" not in json.loads(lines[-1])

    class Clock:
        now = 0.0
        monotonic = lambda self: self.now  # noqa: E731

        def sleep(self, s):
            self.now += s
    monkeypatch.setattr(db, "time", Clock())

    def asleep(*_, **__):
        raise db.engine.dialect.loaded_dbapi.OperationalError("starting up")
    monkeypatch.setattr(db.engine.dialect, "connect", asleep)
    db.engine.dispose()
    client.get(f"{P}/settings")
    entry = json.loads(lines[-1])
    assert entry["status"] == 503 and "db_connects" not in entry and 15_000 < entry["db_connect_ms"] <= 22_000


def test_lambda_prints_the_bare_line_and_nothing_else(capsys):
    from app import lambda_handler
    ctx = type("Ctx", (), {"aws_request_id": "7a41544b"})()
    capsys.readouterr()
    assert lambda_handler.http(_http_event("GET", f"{P}/bodyweight", "from=2026-12-01"), ctx)["statusCode"] == 200
    printed = capsys.readouterr().out.strip().split("\n")
    assert len(printed) == 1
    entry = json.loads(printed[0])
    assert (entry["event"], entry["route"], entry["request_id"]) == ("request", f"{P}/bodyweight", "7a41544b")
    assert not logging.getLogger("mangum.http").isEnabledFor(logging.INFO)      # it would write the full address

"""The route of a run and of a planned run (ADR 0078)."""
import json
import logging
import uuid
from dataclasses import replace

import pytest
from sqlalchemy import event
from test_isolation import AGREE, P, fill, ok, rows_of

from app import api, consent, db, request_log
from app.config import settings

DAY = "2026-12-01"
HOME = [40.4153, -3.6845]      # Retiro park
NORTH = [40.4201, -3.6830]
CORNERS = {"by": "corners", "source": "klift", "points": [HOME, NORTH, HOME]}
DRAWN = {"by": "corners", "source": "drawn", "points": [HOME, NORTH]}
GPX = {"by": "line", "source": "gpx", "points": [HOME, [40.4160, -3.6840], NORTH]}
OFF = {"by": "corners", "source": "klift", "points": []}
RUN = {"performed_on": DAY, "distance_m": 5000, "duration_s": 1500}
PLAN = {"planned_on": "2026-12-28", "kind": "run", "run_kind": "easy", "distance_m": 5000}


def run(client, **more) -> dict:
    return ok(client.post(f"{P}/runs", json={**RUN, **more}))


def plan(client, **more) -> dict:
    return ok(client.post(f"{P}/planned", json={**PLAN, **more}))


def kept(client, what: str, row: dict):
    r = client.get(f"{P}/{what}/{row['id']}/route")
    assert r.status_code in (200, 404), r.text
    return r.json() if r.status_code == 200 else None


def listed(client, what: str, row: dict) -> bool:
    return next(x for x in ok(client.get(f"{P}/{what}")) if x["id"] == row["id"])["has_route"]


@pytest.mark.parametrize("what,body", [("runs", RUN), ("planned", PLAN)])
def test_saved_changed_and_taken_off(client, as_user, what, body):
    as_user(f"route_{what}")
    bare = ok(client.post(f"{P}/{what}", json=body))
    assert bare["has_route"] is False and "route" not in bare and kept(client, what, bare) is None
    r = ok(client.post(f"{P}/{what}", json={**body, "route": CORNERS}))
    assert r["has_route"] is True and "route" not in r
    assert kept(client, what, r) == CORNERS and listed(client, what, r) is True
    for older in (body, {**body, "route": None}):                       # an app that doesn't know routes
        assert ok(client.put(f"{P}/{what}/{r['id']}", json=older))["has_route"] is True
    assert kept(client, what, r) == CORNERS
    assert ok(client.put(f"{P}/{what}/{r['id']}", json={**body, "route": GPX}))["has_route"] is True
    assert kept(client, what, r) == GPX
    off = ok(client.put(f"{P}/{what}/{r['id']}", json={**body, "route": OFF}))
    assert off["has_route"] is False and kept(client, what, r) is None and listed(client, what, r) is False
    assert ok(client.put(f"{P}/{what}/{bare['id']}", json={**body, "route": DRAWN}))["has_route"] is True
    health = {"by": "line", "source": "health", "points": [HOME, NORTH]}
    assert ok(client.put(f"{P}/{what}/{bare['id']}", json={**body, "route": health}))["has_route"] is True
    # by and source say nothing when there are no points
    assert ok(client.put(f"{P}/{what}/{bare['id']}", json={**body, "route": {"by": "", "source": "", "points": []}}))["has_route"] is False


def test_a_run_from_a_watch_comes_back_with_its_route(client, as_user):
    as_user("route_watch")
    watch = {**RUN, "source": "health", "external_id": "w-1", "route": GPX}
    first = ok(client.post(f"{P}/runs", json=watch))
    assert first["has_route"] is True
    for again in ({**watch, "route": CORNERS}, {**watch, "route": OFF}, {**watch, "route": None}):
        r = client.post(f"{P}/runs", json=again)
        assert r.status_code == 200 and r.json()["has_route"] is True
    assert kept(client, "runs", first) == GPX
    assert ok(client.put(f"{P}/runs/{first['id']}", json={**RUN, "distance_m": 9000}))["has_route"] is True   # a run keeps it


def test_points_are_rounded_to_five_decimals(client, as_user):
    as_user("route_round")
    r = run(client, route={**GPX, "points": [[40.415312345678, -3.684500004], [90, 180], [-90, -180]]})
    assert kept(client, "runs", r)["points"] == [[40.41531, -3.6845], [90, 180], [-90, -180]]


def test_the_most_points(client, as_user):
    as_user("route_most")
    long = [[round(-89.12345 + i / 100_000, 5), -179.12345] for i in range(500)]   # as long as 500 points can be written
    assert kept(client, "runs", run(client, route={**GPX, "points": long}))["points"] == long
    assert run(client, route={**CORNERS, "points": [HOME] * 50})["has_route"] is True
    assert plan(client, route={**GPX, "points": long})["has_route"] is True


@pytest.mark.parametrize("route", [
    {**GPX, "points": [HOME]}, {**GPX, "points": [HOME] * 501}, {**CORNERS, "points": [HOME] * 51}, {**DRAWN, "points": [HOME] * 51},
    {**GPX, "points": [HOME, [90.1, 0]]}, {**GPX, "points": [HOME, [-91, 0]]}, {**GPX, "points": [HOME, [0, 180.1]]}, {**GPX, "points": [HOME, [0, -181]]},
    {**GPX, "points": [HOME, [1]]}, {**GPX, "points": [HOME, [1, 2, 3]]}, {**GPX, "points": [HOME, None]},
    {**GPX, "by": "corners"}, {**CORNERS, "by": "line"}, {**DRAWN, "by": "line"}, {**GPX, "source": "health", "by": "corners"},
    {**GPX, "source": "garmin"}, {**GPX, "by": "polyline"}, {"points": [HOME, NORTH]}, {"by": "line", "source": "gpx"},
])
def test_what_is_refused(client, as_user, route):
    as_user("route_refused")
    for what, body in (("runs", RUN), ("planned", PLAN)):
        assert client.post(f"{P}/{what}", json={**body, "route": route}).status_code == 422
    assert not rows_of("route_refused")["runs"] and not rows_of("route_refused")["planned_workouts"]


@pytest.mark.parametrize("number", ["NaN", "Infinity", "-Infinity", "1e999"])
def test_only_finite_numbers(client, as_user, number):
    as_user("route_infinite")
    body = json.dumps({**RUN, "route": {**GPX, "points": [HOME, [12345, 0]]}}).replace("12345", number)
    assert client.post(f"{P}/runs", content=body, headers={"content-type": "application/json"}).status_code == 422
    assert not rows_of("route_infinite")["runs"]


def test_only_a_run_has_a_route(client, as_user):
    as_user("route_gym")
    for kind in ("gym", "crossfit", "other"):
        assert client.post(f"{P}/planned", json={"planned_on": DAY, "kind": kind, "route": CORNERS}).status_code == 422
        assert ok(client.post(f"{P}/planned", json={"planned_on": DAY, "kind": kind, "route": OFF}))["has_route"] is False


@pytest.mark.parametrize("change,stays", [
    ({"planned_on": "2026-12-30"}, True), ({"status": "done"}, True), ({"status": "skipped"}, True), ({"title": "x", "notes": "y"}, True),
    ({"duration_s": 1800}, True), ({"distance_m": 6000}, False), ({"distance_m": None}, False), ({"run_kind": "long"}, False),
    ({"run_kind": None}, False), ({"kind": "other", "distance_m": None, "run_kind": None}, False),
])
def test_a_planned_route_goes_when_it_no_longer_fits(client, as_user, change, stays):
    as_user("route_fits")
    p = plan(client, route=CORNERS)
    after = ok(client.put(f"{P}/planned/{p['id']}", json={**PLAN, **change}))
    assert after["has_route"] is stays and (kept(client, "planned", p) is not None) is stays


def test_a_new_route_comes_with_the_new_distance(client, as_user):
    as_user("route_longer")
    p = plan(client, route=CORNERS)
    assert ok(client.put(f"{P}/planned/{p['id']}", json={**PLAN, "distance_m": 7000, "route": DRAWN}))["has_route"] is True
    assert kept(client, "planned", p) == DRAWN


def test_a_batch_says_who_has_a_route(client, as_user):
    as_user("route_batch")
    made = ok(client.post(f"{P}/planned/batch", json={"workouts": [{**PLAN, "route": CORNERS}, {**PLAN, "planned_on": "2026-12-29"}]}))
    assert [p["has_route"] for p in made] == [True, False] and all("route" not in p for p in made)
    assert kept(client, "planned", made[0]) == CORNERS


def test_the_proposal_of_klift_has_no_route(client, as_user):
    as_user("route_proposal")
    ok(client.put(f"{P}/profile", json={"level": "runs", "runs_per_week": 3}))
    ask = {"start": __import__("datetime").date.today().isoformat()}
    proposal = ok(client.get(f"{P}/plan/runs", params=ask))
    assert proposal and all(p["route"] is None for p in proposal)
    assert not any(p["has_route"] for p in ok(client.post(f"{P}/planned/batch", json={"workouts": proposal})))   # sent back as it came


def test_lists_never_read_the_points(client, as_user):
    as_user("route_lists")
    for _ in range(3):
        run(client, route=CORNERS)
        run(client, kind="race", performed_on="2020-01-01", route=CORNERS)
        plan(client, route=CORNERS)
    asked: list[str] = []

    def note(_conn, _cursor, statement, *_):
        asked.append(statement)
    event.listen(db.engine, "before_cursor_execute", note)
    try:
        for path in ("/runs", "/planned", "/bootstrap"):
            r = client.get(f"{P}{path}")
            assert r.status_code == 200 and str(HOME[0]) not in r.text and '"has_route":true' in r.text
    finally:
        event.remove(db.engine, "before_cursor_execute", note)
    reading = [s for s in asked if ".route" in s]
    assert reading and all(s.count(".route") == s.count(".route IS NOT NULL") for s in reading), reading
    boot = ok(client.get(f"{P}/bootstrap"))
    assert all(x["has_route"] for x in boot["runs"] + boot["older_races"] + boot["planned"]) and boot["older_races"]


def test_someone_else_has_no_route_to_read(client, as_user):
    as_user("route_owner")
    r, p = run(client, route=CORNERS), plan(client, route=CORNERS)
    as_user("route_other")
    assert kept(client, "runs", r) is None and kept(client, "planned", p) is None
    assert client.get(f"{P}/runs/{uuid.uuid4()}/route").status_code == 404


# --- the privacy notice -----------------------------------------------------------------------
@pytest.fixture()
def asks(monkeypatch):
    monkeypatch.setattr(api, "settings", replace(settings, require_consent=True))


@pytest.mark.parametrize("user,version", [("route_v1", 1), ("route_v0", 0)])
def test_no_route_is_kept_before_the_notice_that_names_routes(client, as_user, asks, monkeypatch, user, version):
    as_user(user)
    monkeypatch.setattr(consent, "VERSION", version)
    ok(client.put(f"{P}/consent", json={**AGREE, "version": version}))
    monkeypatch.setattr(consent, "VERSION", 2)
    r, p = run(client), plan(client)                                                       # everything else works as before
    watch = {**RUN, "source": "health", "external_id": "w-1", "route": GPX}
    before = rows_of(user)
    for method, url, body in [("POST", "/runs", {**RUN, "route": CORNERS}), ("POST", "/runs", watch),
                              ("PUT", f"/runs/{r['id']}", {**RUN, "distance_m": 9, "route": GPX}),
                              ("POST", "/planned", {**PLAN, "route": DRAWN}), ("PUT", f"/planned/{p['id']}", {**PLAN, "title": "x", "route": CORNERS}),
                              ("POST", "/planned/batch", {"replace_from": "2020-01-01", "workouts": [PLAN, {**PLAN, "route": CORNERS}]})]:
        got = client.request(method, P + url, json=body)
        assert (got.status_code, got.json()["detail"]) == (403, consent.ROUTES), (method, url)
        assert rows_of(user) == before, (method, url)                                      # nothing is saved, and nothing replaced
    assert run(client, route=OFF)["has_route"] is False and client.get(f"{P}/runs/{r['id']}/route").status_code == 404
    ok(client.put(f"{P}/consent", json=AGREE))
    assert run(client, route=CORNERS)["has_route"] is True and plan(client, route=CORNERS)["has_route"] is True


def test_export_has_the_routes_and_delete_removes_them(client, as_user):
    as_user("route_export")
    fill(client)
    r, p = run(client, route=GPX), plan(client, route=CORNERS)
    doc = ok(client.get(f"{P}/export/all.json"))
    assert GPX in [x.get("route") for x in doc["runs"]] and CORNERS in [x.get("route") for x in doc["planned_workouts"]]
    assert client.delete(f"{P}/me/data").status_code == 204
    assert not any(rows_of("route_export").values()) and kept(client, "runs", r) is None and kept(client, "planned", p) is None


def test_the_request_log_has_no_coordinates(client, as_user, monkeypatch):
    found: list[str] = []

    class Keep(logging.Handler):
        def emit(self, record):
            found.append(record.getMessage())
    monkeypatch.setattr(request_log.line, "handlers", [Keep()])
    monkeypatch.setattr(request_log.line, "level", logging.INFO)
    as_user("route_log")
    r, p = run(client, route=CORNERS), plan(client, route=CORNERS)
    kept(client, "runs", r), kept(client, "planned", p)
    client.post(f"{P}/runs", json={**RUN, "route": {**GPX, "points": [HOME, [99, 0]]}})
    text = "\n".join(found)
    assert len(found) == 5 and f'"{P}/runs/{{run_id}}/route"' in text
    assert not [s for s in ("40.4", "3.68", r["id"], p["id"]) if s in text]

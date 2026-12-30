from __future__ import annotations

import json
import time
from dataclasses import replace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException

from app import auth, migrate


def ex_id(client, name):
    return next(e["id"] for e in client.get("/api/v1/exercises").json() if e["name"] == name)


def test_health_and_static(client):
    assert client.get("/healthz").json() == {"ok": True}
    assert client.get("/readyz").status_code == 200
    page = client.get("/")
    assert page.status_code == 200 and "Klift" in page.text
    assert "default-src 'self'" in page.headers["content-security-policy"]


def test_catalogue_has_weightlifting_library(client):
    names = {e["name"] for e in client.get("/api/v1/exercises").json()}
    for must in ["Snatch", "Hang power snatch", "Snatch balance", "Clean & jerk", "Jerk balance",
                 "Split jerk", "Squat jerk", "Block clean (below knee)", "Front squat", "Overhead squat",
                 "Snatch pull", "Halting clean deadlift", "Wall ball", "DB curl", "Single-arm lat pulldown",
                 "Single-arm triceps pushdown", "DB preacher curl", "Machine chest press", "DB shrug"]:
        assert must in names
    assert len(names) >= 150


def test_catalogue_names_and_aliases_point_at_one_exercise():
    """CSV import (ADR 0015) matches names and aliases: each must lead to exactly one exercise."""
    from collections import defaultdict
    from app.catalogue import EXERCISES, slugify
    owners = defaultdict(set)
    for e in EXERCISES:
        for n in [e["name"], *e["aliases"]]:
            owners[slugify(n)].add(e["name"])
    assert {k: v for k, v in owners.items() if len(v) > 1} == {}


def test_migrate_is_idempotent():
    assert migrate.run() == []


def test_entry_crud_and_records(client):
    snatch = ex_id(client, "Snatch")
    body = {"performed_on": "2026-12-14", "exercise_id": snatch, "notes": "felt fast",
            "sets": [{"weight_kg": 40, "reps": 3, "is_warmup": True},
                     {"weight_kg": 60, "reps": 2, "rpe": 7},
                     {"weight_kg": 70, "reps": 1, "rpe": 9}]}
    r = client.post("/api/v1/entries", json=body)
    assert r.status_code == 201, r.text
    entry = r.json()
    assert [s["position"] for s in entry["sets"]] == [1, 2, 3]
    assert entry["exercise"]["name"] == "Snatch"

    rec = client.get(f"/api/v1/exercises/{snatch}/records").json()
    assert {(m["reps"], m["weight_kg"]) for m in rec["rep_maxes"]} == {(1, 70.0), (2, 60.0)}  # warm-up excluded
    assert rec["sessions"][0]["top_weight_kg"] == 70.0

    body["sets"] = [{"weight_kg": 72.5, "reps": 1, "rpe": 9.5}]
    r = client.put(f"/api/v1/entries/{entry['id']}", json=body)
    assert r.status_code == 200 and len(r.json()["sets"]) == 1
    rec = client.get(f"/api/v1/exercises/{snatch}/records").json()
    assert rec["rep_maxes"] == [{"reps": 1, "weight_kg": 72.5, "performed_on": "2026-12-14", "rpe": 9.5}]

    assert client.delete(f"/api/v1/entries/{entry['id']}").status_code == 204
    assert client.get(f"/api/v1/entries/{entry['id']}").status_code == 404


def test_entry_validation(client):
    r = client.post("/api/v1/entries", json={"performed_on": "2026-12-14", "exercise_id": 1, "sets": []})
    assert r.status_code == 422
    r = client.post("/api/v1/entries", json={"performed_on": "2026-12-14", "exercise_id": 999999,
                                             "sets": [{"weight_kg": 10, "reps": 5}]})
    assert r.status_code == 404


def test_custom_exercise(client):
    r = client.post("/api/v1/exercises", json={"name": "Snatch + 2 overhead squats", "equipment": "barbell"})
    assert r.status_code == 201 and r.json()["custom"] is True
    assert client.post("/api/v1/exercises", json={"name": "snatch  +  2 overhead squats"}).status_code == 409
    assert client.post("/api/v1/exercises", json={"name": "Clean and jerk"}).status_code == 409  # built-in clash
    assert client.delete(f"/api/v1/exercises/{r.json()['id']}").status_code == 204


def test_every_builtin_exercise_has_valid_muscles(client):
    from app.muscles import MUSCLE_KEYS
    exs = [e for e in client.get("/api/v1/exercises").json() if not e["custom"]]
    assert len(exs) >= 150
    for e in exs:
        p, s = e["primary_muscles"], e["secondary_muscles"]
        assert p, f"{e['name']} has no primary muscle"
        assert set(p) | set(s) <= set(MUSCLE_KEYS), e["name"]
        assert not set(p) & set(s), e["name"]
        assert len(set(p)) == len(p) and len(set(s)) == len(s), e["name"]
    bench = next(e for e in exs if e["name"] == "Bench press")
    assert bench["primary_muscles"] == ["chest", "triceps"] and bench["secondary_muscles"] == ["front_delts"]
    by = {e["name"]: e for e in exs}
    assert "quads" in by["Power clean"]["primary_muscles"] and "quads" in by["Hang power snatch"]["primary_muscles"]
    assert "forearms" in by["Clean & jerk"]["secondary_muscles"]
    assert "quads" in by["Toes-to-bar"]["secondary_muscles"]  # rectus femoris stands in for hip flexors


def test_migrate_keeps_muscles(client):
    migrate.run()
    snatch = next(e for e in client.get("/api/v1/exercises").json() if e["name"] == "Snatch")
    assert "quads" in snatch["primary_muscles"]


def test_custom_exercise_muscles(client, as_user):
    as_user("muscly")
    r = client.post("/api/v1/exercises", json={"name": "Landmine press", "equipment": "barbell",
                                               "primary_muscles": ["front_delts", "chest"],
                                               "secondary_muscles": ["triceps"]})
    assert r.status_code == 201, r.text
    ex = r.json()
    assert ex["primary_muscles"] == ["front_delts", "chest"] and ex["secondary_muscles"] == ["triceps"]
    plain = client.post("/api/v1/exercises", json={"name": "Sled push"}).json()
    assert plain["primary_muscles"] == [] and plain["secondary_muscles"] == []  # muscles are optional

    r = client.put(f"/api/v1/exercises/{plain['id']}/muscles",
                   json={"primary_muscles": ["quads", "glutes"], "secondary_muscles": ["calves"]})
    assert r.status_code == 200 and r.json()["primary_muscles"] == ["quads", "glutes"]

    for bad in ({"primary_muscles": ["wings"]},
                {"primary_muscles": ["quads"], "secondary_muscles": ["quads"]},
                {"primary_muscles": ["quads", "quads"]},
                {"primary_muscles": ["quads", "glutes", "calves", "abs", "chest", "lats", "traps"]}):
        assert client.put(f"/api/v1/exercises/{plain['id']}/muscles", json=bad).status_code == 422, bad

    assert client.put(f"/api/v1/exercises/{ex_id(client, 'Snatch')}/muscles",
                      json={"primary_muscles": ["biceps"]}).status_code == 404  # built-ins are fixed
    as_user("someone_else")
    assert client.put(f"/api/v1/exercises/{plain['id']}/muscles",
                      json={"primary_muscles": ["biceps"]}).status_code == 404


def test_settings_per_user(client, as_user):
    as_user("setter")
    fresh = {"body_type": None, "rest_s": 120, "exercise_rest": {}}
    assert client.get("/api/v1/settings").json() == fresh
    assert client.put("/api/v1/settings", json={"body_type": "female"}).json()["body_type"] == "female"
    assert client.put("/api/v1/settings", json={"body_type": "male"}).json()["body_type"] == "male"
    assert client.put("/api/v1/settings", json={"body_type": "other"}).status_code == 422
    assert client.get("/api/v1/bootstrap").json()["settings"] == {**fresh, "body_type": "male"}
    as_user("other_setter")
    assert client.get("/api/v1/settings").json() == fresh


def test_rest_timer_settings(client, as_user):
    """ADR 0019: a default rest, and your own rest per exercise; PUT /settings changes only what it is sent."""
    as_user("rester")
    assert client.put("/api/v1/settings", json={"body_type": "female"}).status_code == 200
    s = client.put("/api/v1/settings", json={"rest_s": 150}).json()
    assert s["rest_s"] == 150 and s["body_type"] == "female"          # one field does not reset the other
    assert client.put("/api/v1/settings", json={"body_type": "male"}).json()["rest_s"] == 150
    assert client.put("/api/v1/settings", json={"rest_s": 0}).json()["rest_s"] == 0   # 0 = no auto timer
    for bad in (-1, 901, None):
        assert client.put("/api/v1/settings", json={"rest_s": bad}).status_code == 422

    sn = ex_id(client, "Snatch")
    assert client.put(f"/api/v1/exercises/{sn}/rest", json={"rest_s": 180}).json() == {"exercise_id": sn, "rest_s": 180}
    assert client.put(f"/api/v1/exercises/{sn}/rest", json={"rest_s": 240}).json()["rest_s"] == 240
    assert client.get("/api/v1/settings").json()["exercise_rest"] == {str(sn): 240}
    assert client.get("/api/v1/bootstrap").json()["settings"]["exercise_rest"] == {str(sn): 240}
    assert client.put(f"/api/v1/exercises/{sn}/rest", json={"rest_s": 901}).status_code == 422
    assert client.put("/api/v1/exercises/999999/rest", json={"rest_s": 60}).status_code == 404

    mine = client.post("/api/v1/exercises", json={"name": "Rest test press", "category": "Custom",
                                                  "equipment": "barbell"}).json()
    assert client.put(f"/api/v1/exercises/{mine['id']}/rest", json={"rest_s": 90}).status_code == 200
    as_user("other_rester")    # someone else's custom exercise is not there; their rest times are theirs
    assert client.put(f"/api/v1/exercises/{mine['id']}/rest", json={"rest_s": 30}).status_code == 404
    assert client.get("/api/v1/settings").json()["exercise_rest"] == {}
    as_user("rester")
    assert client.delete(f"/api/v1/exercises/{mine['id']}").status_code == 204   # takes its rest time with it
    assert client.get("/api/v1/settings").json()["exercise_rest"] == {str(sn): 240}
    assert client.put(f"/api/v1/exercises/{sn}/rest", json={"rest_s": None}).json()["rest_s"] is None
    assert client.get("/api/v1/settings").json()["exercise_rest"] == {}


def test_users_are_isolated(client, as_user):
    as_user("alice")
    curl = ex_id(client, "DB curl")
    e = client.post("/api/v1/entries", json={"performed_on": "2026-12-14", "exercise_id": curl,
                                             "sets": [{"weight_kg": 12, "reps": 12, "side": "L"}]}).json()
    as_user("bob")
    assert client.get(f"/api/v1/entries/{e['id']}").status_code == 404
    assert client.get("/api/v1/entries").json() == []
    assert client.delete(f"/api/v1/entries/{e['id']}").status_code == 404


def test_wod_results_and_best(client, as_user):
    as_user("wodder")
    wods = {w["name"]: w for w in client.get("/api/v1/wods").json()}
    assert {"Fran", "Grace", "Isabel", "Murph", "DT", "Cindy"} <= set(wods)
    fran = wods["Fran"]["id"]

    def post(**kw):
        return client.post("/api/v1/wod-results", json={"performed_on": "2026-12-10", **kw})

    assert post(wod_id=fran, time_s=301).json()["score"] == "5:01"
    assert post(wod_id=fran, time_s=287, scale="rx").json()["title"] == "Fran"
    assert post(wod_id=fran, capped=True, reps=80).json()["score"] == "Capped, 80 reps"
    assert post(wod_id=fran, time_s=240, scale="scaled").status_code == 201
    assert post(wod_id=fran).status_code == 422  # no score

    best = client.get(f"/api/v1/wods/{fran}/best").json()
    assert best["results"] == 4
    assert best["best"]["rx"]["time_s"] == 287
    assert best["best"]["scaled"]["time_s"] == 240

    cindy = wods["Cindy"]["id"]
    post(wod_id=cindy, rounds=18, reps=7)
    post(wod_id=cindy, rounds=19, reps=2)
    assert client.get(f"/api/v1/wods/{cindy}/best").json()["best"]["rx"]["score"] == "19 + 2"


def test_class_wod_needs_title_and_score_type(client, as_user):
    as_user("wodder2")
    base = {"performed_on": "2026-12-16", "reps": 120}
    assert client.post("/api/v1/wod-results", json=base).status_code == 422
    assert client.post("/api/v1/wod-results", json={**base, "title": "Wed class"}).status_code == 422
    r = client.post("/api/v1/wod-results", json={**base, "title": "Wed class", "score_type": "reps",
                                                 "description": "EMOM 12: 3 power cleans + 6 burpees"})
    assert r.status_code == 201 and r.json()["score"] == "120 reps"
    custom = client.post("/api/v1/wods", json={"name": "Heavy C&J", "score_type": "load"}).json()
    r = client.post("/api/v1/wod-results", json={"performed_on": "2026-12-16", "wod_id": custom["id"],
                                                 "load_kg": 95})
    assert r.json()["score"] == "95 kg"


def test_bodyweight_upsert(client, as_user):
    as_user("weigher")
    assert client.put("/api/v1/bodyweight/2026-12-14", json={"weight_kg": 87.2}).status_code == 200
    assert client.put("/api/v1/bodyweight/2026-12-14", json={"weight_kg": 86.9}).json()["weight_kg"] == 86.9
    rows = client.get("/api/v1/bodyweight", params={"from": "2026-01-01"}).json()
    assert rows == [{"measured_on": "2026-12-14", "weight_kg": 86.9}]
    assert client.put("/api/v1/bodyweight/2026-12-15", json={"weight_kg": 5}).status_code == 422


def test_export_csv(client, as_user):
    as_user("exporter")
    pc = ex_id(client, "Power clean")
    client.post("/api/v1/entries", json={"performed_on": "2026-12-01", "exercise_id": pc,
                                         "sets": [{"weight_kg": 80, "reps": 2}]})
    csv_text = client.get("/api/v1/export/lifts.csv").text
    assert csv_text.splitlines()[1].startswith("2026-12-01,Power clean,1,80.0,2")


# --- OIDC ---------------------------------------------------------------------------
@pytest.fixture()
def oidc(monkeypatch):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    class FakeJwks:
        def get_signing_key_from_jwt(self, _token):
            return type("K", (), {"key": key.public_key()})()

    monkeypatch.setattr(auth, "settings", replace(auth.settings, auth_mode="oidc",
                                                  oidc_issuer="https://idp.example", oidc_client_id="web"))
    monkeypatch.setattr(auth, "_jwks", lambda: FakeJwks())

    def make(**claims):
        now = int(time.time())
        base = {"iss": "https://idp.example", "sub": "user-1", "iat": now, "exp": now + 300, "client_id": "web"}
        return jwt.encode({**base, **claims}, key, algorithm="RS256")
    return make


def test_oidc_accepts_cognito_access_token(oidc):
    assert auth.verify_token(oidc()).id == "user-1"
    assert auth.verify_token(oidc(token_use="access")).id == "user-1"
    assert auth.verify_token(oidc(client_id=None, aud="web")).id == "user-1"


@pytest.mark.parametrize("claims", [
    {"client_id": "other"}, {"iss": "https://evil"}, {"exp": 1},
    {"token_use": "id", "client_id": None, "aud": "web"},  # a Cognito ID token (ADR 0017)
])
def test_oidc_rejects_bad_tokens(oidc, claims):
    with pytest.raises(HTTPException) as exc:
        auth.verify_token(oidc(**claims))
    assert exc.value.status_code == 401


def test_config_says_how_to_delete_the_sign_in(monkeypatch):
    """Only when both are set (ADR 0062): an app that finds nothing here offers to delete the data only."""
    known = replace(auth.settings, auth_mode="oidc", oidc_client_id="web", oidc_authorize_url="https://login.example/a", oidc_token_url="https://login.example/t")
    monkeypatch.setattr(auth, "settings", replace(known, delete_client_id="del"))
    assert auth.public_config()["delete_sign_in"] is None
    monkeypatch.setattr(auth, "settings", replace(known, delete_client_id="del", delete_user_url="https://cognito.example/"))
    config = auth.public_config()
    assert config["delete_sign_in"] == {"client_id": "del", "scope": "aws.cognito.signin.user.admin", "url": "https://cognito.example/"}
    assert "admin" not in config["scope"]                        # everyday tokens never get it


def test_the_api_refuses_the_token_that_deletes_a_sign_in(oidc, monkeypatch):
    monkeypatch.setattr(auth, "settings", replace(auth.settings, delete_client_id="del"))
    with pytest.raises(HTTPException) as exc:
        auth.verify_token(oidc(client_id="del", token_use="access", scope="aws.cognito.signin.user.admin"))
    assert exc.value.status_code == 401


def test_sign_out_can_revoke_and_csp_allows_it(monkeypatch):
    """The web app revokes the refresh token on sign-out (ADR 0017): it needs the URL and the CSP."""
    from app import main
    monkeypatch.setattr(auth, "settings", replace(
        auth.settings, auth_mode="oidc", oidc_issuer="https://idp.example", oidc_client_id="web",
        oidc_authorize_url="https://login.example/oauth2/authorize", oidc_token_url="https://login.example/oauth2/token",
        oidc_revoke_url="https://revoke.example/oauth2/revoke"))
    main._csp.cache_clear()
    try:
        assert auth.public_config()["revoke_url"] == "https://revoke.example/oauth2/revoke"
        connect = next(d for d in main._csp().split("; ") if d.startswith("connect-src"))
        assert connect == "connect-src 'self' https://login.example https://revoke.example"
    finally:
        main._csp.cache_clear()


def test_security_headers(client):
    page, api = client.get("/"), client.get("/api/v1/me")
    for r in (page, api):
        assert r.headers["strict-transport-security"].startswith("max-age=")
        assert r.headers["cross-origin-opener-policy"] == "same-origin"
        assert "camera=()" in r.headers["permissions-policy"]
        assert r.headers["x-content-type-options"] == "nosniff"
    assert "object-src 'none'" in page.headers["content-security-policy"]
    assert page.headers["cache-control"] == "no-cache"
    assert api.headers["cache-control"] == "no-store"  # personal data stays out of browser caches


def test_api_docs_only_in_dev(client):
    """In AWS (AUTH_MODE=oidc) there is no Swagger UI and no OpenAPI document (ADR 0017)."""
    import subprocess
    import sys
    assert client.get("/api/openapi.json").status_code == 200  # tests run in dev mode
    env = {"PATH": "/usr/bin:/bin", "AUTH_MODE": "oidc", "OIDC_ISSUER": "https://idp.example",
           "OIDC_CLIENT_ID": "web", "DATABASE_URL": "postgresql://x:y@localhost:1/none"}
    code = "from app.main import app; print(app.docs_url, app.openapi_url)"
    out = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "None None"


# --- Lambda / AWS-specific paths ---------------------------------------------------------
def test_bootstrap_returns_everything_in_one_call(client, as_user):
    as_user("booter")
    client.put("/api/v1/bodyweight/2026-12-15", json={"weight_kg": 86.2})
    b = client.get("/api/v1/bootstrap").json()
    assert b["consent"] == {"version": 1, "agreed": None, "needed": False}     # not asked in dev (ADR 0043)
    assert set(b) == {"me", "consent", "settings", "exercises", "wods", "sessions", "entries", "results", "bodyweight", "bests",
                      "routines", "routine_groups", "profile", "runs", "older_races", "activities", "planned", "gym_week", "stretching"}
    assert b["bests"] == {} and b["routines"] == []
    assert b["profile"] is None and b["runs"] == b["older_races"] == b["activities"] == b["planned"] == b["gym_week"] == []
    assert b["stretching"] == {"plan": None, "checks": []}
    assert b["settings"] == {"body_type": None, "rest_s": 120, "exercise_rest": {}}
    assert b["me"]["id"] == "booter" and len(b["exercises"]) >= 150 and len(b["wods"]) >= 18
    assert b["bodyweight"] == [{"measured_on": "2026-12-15", "weight_kg": 86.2}]


def test_bootstrap_bests_match_the_records_of_each_exercise(client, as_user):
    as_user("bests_other")
    ids = {e["name"]: e["id"] for e in client.get("/api/v1/exercises").json()}
    sn, pu = ids["Snatch"], ids["Pull-up"]

    def log(day, ex, *sets):
        body = {"performed_on": day, "exercise_id": ex, "sets": [dict(zip(("weight_kg", "reps", "is_warmup", "rpe"), s)) for s in sets]}
        assert client.post("/api/v1/entries", json=body).status_code == 201

    log("2026-12-01", sn, (150, 1))                       # another user's lift must not leak in
    as_user("bests")
    log("2026-12-03", sn, (80, 1, False, 9), (70, 3))     # the same 80 kg again: the earlier date must win
    log("2026-12-01", sn, (80, 1), (90, 1, True), (75, 2))  # a warm-up never counts
    log("2026-12-02", pu, (0, 9), (0, 12), (0, 20, True), (15, 5))  # bodyweight warm-ups never count
    bests = client.get("/api/v1/bootstrap").json()["bests"]
    assert set(bests) == {str(sn), str(pu)}
    assert [(m["reps"], m["weight_kg"], m["performed_on"]) for m in bests[str(sn)]["rep_maxes"]] == [
        (1, 80, "2026-12-01"), (2, 75, "2026-12-01"), (3, 70, "2026-12-03")]
    assert bests[str(pu)]["best_reps_bodyweight"] == 12
    for ex in (sn, pu):
        rec = client.get(f"/api/v1/exercises/{ex}/records").json()
        assert bests[str(ex)] == {k: rec[k] for k in ("rep_maxes", "best_reps_bodyweight")}


def test_static_jwks_needs_no_network(monkeypatch):
    from jwt.algorithms import RSAAlgorithm
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = json.loads(RSAAlgorithm.to_jwk(key.public_key()))
    jwk.update(kid="k1", alg="RS256", use="sig")
    monkeypatch.setattr(auth, "settings", replace(auth.settings, auth_mode="oidc", oidc_issuer="https://idp.example",
                                                  oidc_client_id="web", oidc_jwks_json=json.dumps({"keys": [jwk]})))
    auth._jwks.cache_clear()
    try:
        now = int(time.time())
        claims = {"iss": "https://idp.example", "sub": "u9", "iat": now, "exp": now + 60, "client_id": "web"}
        good = jwt.encode(claims, key, algorithm="RS256", headers={"kid": "k1"})
        assert auth.verify_token(good).id == "u9"
        unknown = jwt.encode(claims, key, algorithm="RS256", headers={"kid": "rotated"})
        with pytest.raises(HTTPException):
            auth.verify_token(unknown)
    finally:
        auth._jwks.cache_clear()


def test_app_role_can_use_data_but_not_change_schema():
    from sqlalchemy import create_engine, text
    from sqlalchemy.engine import make_url
    from sqlalchemy.exc import ProgrammingError
    from app.config import settings

    migrate.run(app_role="klift_app_test")
    admin = create_engine(settings.database_url)
    with admin.begin() as c:
        c.execute(text("ALTER ROLE klift_app_test PASSWORD 'test-only'"))
    admin.dispose()
    url = make_url(settings.database_url).set(username="klift_app_test", password="test-only")
    eng = create_engine(url)
    try:
        with eng.begin() as c:
            assert c.execute(text("SELECT count(*) FROM exercises")).scalar_one() >= 150
            c.execute(text("SELECT set_config('app.user_id', 'r', true)"))  # row-level security (ADR 0039)
            c.execute(text("INSERT INTO bodyweight (user_id, measured_on, weight_kg) VALUES ('r', '2026-01-01', 80)"))
            c.execute(text("DELETE FROM bodyweight WHERE user_id = 'r'"))
            c.execute(text("INSERT INTO user_settings (user_id, body_type) VALUES ('r', 'female')"))
            c.execute(text("DELETE FROM user_settings WHERE user_id = 'r'"))
            c.execute(text("INSERT INTO sessions (user_id, performed_on) VALUES ('r', '2026-01-01')"))
            c.execute(text("DELETE FROM sessions WHERE user_id = 'r'"))
            c.execute(text("INSERT INTO exercises (slug, name, category, equipment, owner_id) "
                           "VALUES ('x-test', 'X', 'Custom', 'barbell', 'r')"))  # identity sequence usable
            c.execute(text("DELETE FROM exercises WHERE slug = 'x-test'"))
        for ddl in ("DROP TABLE bodyweight", "CREATE TABLE evil (id int)", "SELECT * FROM schema_migrations"):
            with pytest.raises(ProgrammingError), eng.begin() as c:
                c.execute(text(ddl))
    finally:
        eng.dispose()


def _http_event(method, path, query=""):
    return {
        "version": "2.0", "routeKey": "$default", "rawPath": path, "rawQueryString": query,
        "headers": {"host": "abc.execute-api.eu-north-1.amazonaws.com", "accept": "*/*"},
        "requestContext": {"accountId": "1", "apiId": "abc", "domainName": "abc.execute-api.eu-north-1.amazonaws.com",
                           "http": {"method": method, "path": path, "protocol": "HTTP/1.1", "sourceIp": "1.2.3.4",
                                    "userAgent": "pytest"},
                           "requestId": "r1", "routeKey": "$default", "stage": "$default"},
        "isBase64Encoded": False,
    }


def test_lambda_handler_serves_api_and_static_files():
    from app import lambda_handler
    ctx = type("Ctx", (), {"aws_request_id": "r1"})()
    r = lambda_handler.http(_http_event("GET", "/api/v1/wods"), ctx)
    assert r["statusCode"] == 200 and "Fran" in r["body"]
    r = lambda_handler.http(_http_event("GET", "/"), ctx)
    assert r["statusCode"] == 200 and "Klift" in r["body"]
    r = lambda_handler.http(_http_event("GET", "/icon-192.png"), ctx)
    assert r["statusCode"] == 200 and r["isBase64Encoded"] is True
    assert lambda_handler.migrate({}, ctx)["applied"] == []


def test_migrate_handler_uses_password_from_payload_not_env(monkeypatch):
    """ADR 0007: the master password arrives in the invoke payload, never in the environment."""
    from sqlalchemy.engine import make_url
    from app import lambda_handler
    seen = {}

    def fake_run(database_url=None, app_role=None):
        seen["url"] = database_url
        return []
    monkeypatch.setattr(migrate, "run", fake_run)
    monkeypatch.setenv("DB_HOST", "db.example.internal")
    monkeypatch.setenv("DB_USER", "klift_admin")
    monkeypatch.setenv("DB_NAME", "klift")
    monkeypatch.delenv("DB_PASSWORD", raising=False)
    secret = "p@ss/w:rd%from-secrets-manager"
    out = lambda_handler.migrate({"db_password": secret}, None)
    url = make_url(seen["url"])
    assert (url.host, url.username, url.password, url.database) == ("db.example.internal", "klift_admin", secret, "klift")
    assert url.query["sslmode"] == "require"
    assert secret not in json.dumps(out)
    seen.clear()
    lambda_handler.migrate({}, None)  # no payload: falls back to settings (local runs, tests)
    assert seen["url"] is None


def test_unauthenticated_api_call_does_not_touch_the_database(monkeypatch):
    """A bot calling the API without a token must not wake a paused Aurora (F4)."""
    from fastapi.testclient import TestClient
    from sqlalchemy import event
    from app.db import engine
    from app.main import app
    from jwt.algorithms import RSAAlgorithm
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = json.loads(RSAAlgorithm.to_jwk(key.public_key()))
    jwk["kid"] = "k1"
    monkeypatch.setattr(auth, "settings", replace(auth.settings, auth_mode="oidc", oidc_issuer="https://idp.example",
                                                  oidc_client_id="web", oidc_jwks_json=json.dumps({"keys": [jwk]})))
    auth._jwks.cache_clear()
    connects = []

    def listener(*_):
        connects.append(1)
    event.listen(engine, "checkout", listener)
    try:
        with TestClient(app) as c:
            for path in ("/api/v1/me", "/api/v1/bootstrap", "/api/v1/entries"):
                assert c.get(path).status_code == 401, path
                assert c.get(path, headers={"Authorization": "Bearer not-a-jwt"}).status_code == 401, path
    finally:
        event.remove(engine, "checkout", listener)
        auth._jwks.cache_clear()
    assert connects == []

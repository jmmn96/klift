"""Take everything away, delete everything (ADR 0041). Both must know every table."""
import gzip
import json
import time

from sqlalchemy import create_engine, text
from test_isolation import MARK, P, fill, ok, rows_of

from app import mydata
from app.config import settings


def tables() -> set[str]:
    eng = create_engine(settings.database_url)
    with eng.connect() as c:
        found = set(c.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'")).scalars())
    eng.dispose()
    return found - {"schema_migrations"}


def test_no_table_is_forgotten():
    assert {t.name for t, _ in mydata.owned()} | set(mydata.UNDER) | mydata.NOBODYS == tables()


def test_export_has_everything(client, as_user):
    as_user("exp_other")
    fill(client)
    as_user("exp_me")
    fill(client)
    r = client.get(f"{P}/export/all.json")
    doc = r.json()
    assert r.headers["cache-control"] == "no-store" and doc["klift_export"] == 1
    for t, _ in mydata.owned():
        assert len(doc[t.name]) == len(rows_of("exp_me")[t.name]) > 0, t.name
    assert "exp_" not in r.text                                  # no user ids, and nobody else's
    lift = next(e for e in doc["lift_entries"] if e.get("notes") == MARK)
    assert lift["exercise"] == f"{MARK} lift" and lift["sets"] == [{"position": 1, "weight_kg": 77.25, "reps": 3, "is_warmup": False}]
    assert doc["routines"][0]["items"][0]["exercise"] == f"{MARK} lift" and doc["routines"][0]["items"][0]["sets"][0]["reps"] == 2
    assert [p["steps"][0]["distance_m"] for p in doc["planned_workouts"] if p["kind"] == "run"] == [1000]


def test_delete_removes_everything_of_one_user(client, as_user):
    as_user("del_other")
    fill(client)
    other = rows_of("del_other")
    as_user("del_me")
    fill(client)
    built_in = len([e for e in client.get(f"{P}/exercises").json() if not e["custom"]])
    assert client.delete(f"{P}/me/data").status_code == 204
    assert not any(rows_of("del_me").values())
    assert rows_of("del_other") == other
    exercises = client.get(f"{P}/exercises").json()
    assert len(exercises) == built_in and not any(e["custom"] for e in exercises)
    assert client.delete(f"{P}/me/data").status_code == 204      # nothing left is fine too
    fill(client)                                                 # and you can start again


def test_a_long_log_fits_in_one_lambda_answer(client, as_user):
    """20 years: 30,000 lifts of 6 sets. Lambda answers with 6 MB at most."""
    as_user("exp_long")
    snatch = next(e["id"] for e in client.get(f"{P}/exercises").json() if e["name"] == "Snatch")
    eng = create_engine(settings.database_url)
    with eng.begin() as c:
        c.execute(text("INSERT INTO lift_entries (user_id, performed_on, exercise_id, notes) "
                       "SELECT 'exp_long', date '2006-01-01' + n / 4, :x, 'felt ' || md5(n::text) FROM generate_series(1, 30000) n"), {"x": snatch})
        c.execute(text("INSERT INTO lift_sets (entry_id, position, weight_kg, reps, rpe) SELECT e.id, p, 40 + (random() * 200)::int / 2.0, "
                       "1 + (random() * 9)::int, 6 + (random() * 8)::int / 2.0 FROM lift_entries e, generate_series(1, 6) p WHERE user_id = 'exp_long'"))
    start = time.time()
    with client.stream("GET", f"{P}/export/all.json", headers={"accept-encoding": "gzip"}) as r:
        sent = b"".join(r.iter_raw())
    assert r.headers["content-encoding"] == "gzip" and len(json.loads(gzip.decompress(sent))["lift_entries"]) == 30000
    print("LONG", len(sent), "bytes", round(time.time() - start, 1), "s")
    assert len(sent) * 4 / 3 < 6_000_000                         # base64 on its way out of Lambda
    ok(client.delete(f"{P}/me/data"))
    with eng.begin() as c:
        assert c.scalar(text("SELECT count(*) FROM lift_entries WHERE user_id = 'exp_long'")) == 0
    eng.dispose()


def test_the_export_leaves_lambda_as_binary():
    """Mangum must send the compressed answer as base64, or the file arrives broken."""
    import base64

    from test_api import _http_event

    from app import lambda_handler
    event = _http_event("GET", f"{P}/export/all.json")
    event["headers"]["accept-encoding"] = "gzip"
    r = lambda_handler.http(event, type("Ctx", (), {"aws_request_id": "r1"})())
    assert r["statusCode"] == 200 and r["isBase64Encoded"] is True
    assert json.loads(gzip.decompress(base64.b64decode(r["body"])))["klift_export"] == 1

"""CSV import of lifts (ADR 0015)."""
from __future__ import annotations

import base64
from datetime import date

import pytest
from sqlalchemy import create_engine, text

from app import importer
from app.config import settings

URL = "/api/v1/import/lifts.csv"
HEAD = "date,exercise,set,weight_kg,reps,rpe,side,warmup,notes\n"


def ex_id(client, name):
    return next(e["id"] for e in client.get("/api/v1/exercises").json() if e["name"] == name)


def post(client, text: str | bytes, **params):
    body = text.encode() if isinstance(text, str) else text
    return client.post(URL, content=body, params=params, headers={"Content-Type": "text/csv"})


def entries(client):
    return client.get("/api/v1/entries").json()


# --- parser, no database ---------------------------------------------------------------
def test_parse_reads_the_export_format():
    rows, errors = importer.parse((HEAD + '2026-03-01,Snatch,1,"72,5",2,8.25,,y,"fast, smooth"\n').encode(),
                                  today=date(2026, 12, 21))
    assert errors == []
    r = rows[0]
    assert (r.performed_on, r.exercise, r.key, r.set_no) == (date(2026, 3, 1), "Snatch", "snatch", 1)
    assert (str(r.weight_kg), r.reps, str(r.rpe), r.side, r.is_warmup, r.notes) == ("72.50", 2, "8.3", None, True,
                                                                                    "fast, smooth")


def test_parse_semicolons_bom_any_column_order_and_case():
    text = "\ufeffReps;Weight_KG;Exercise;Date\n3;100,5;back squat;2026-01-02\n\n"
    rows, errors = importer.parse(text.encode(), today=date(2026, 12, 21))
    assert errors == [] and len(rows) == 1
    assert (rows[0].reps, str(rows[0].weight_kg), rows[0].key) == (3, "100.50", "back-squat")


@pytest.mark.parametrize("text, message", [
    (b"", "empty"),
    (b"date,exercise,weight_kg,reps\n", "no sets"),
    (b"date,exercise,weight_lb,reps\n2026-01-01,Snatch,100,1\n", "Unknown column 'weight_lb'"),
    (b"date,exercise,reps\n2026-01-01,Snatch,1\n", "Missing column 'weight_kg'"),
    (b"date,exercise,weight_kg,reps,reps\n", "appears twice"),
    ("date,exercise,weight_kg,reps\n2026-01-01,Øvelse,10,1\n".encode("latin-1"), "UTF-8"),
    (b"date,exercise,weight_kg,reps\n" + b"2026-01-01,Snatch,50,1\n" * (importer.MAX_ROWS + 1), "more than"),
])
def test_parse_refuses_unreadable_files(text, message):
    with pytest.raises(importer.CsvError, match=message):
        importer.parse(text, today=date(2026, 12, 21))


def test_parse_reports_every_bad_cell_with_row_and_column():
    text = ("date,exercise,weight_kg,reps,rpe,side,warmup,set\n"
            "14/03/2026,Snatch,60,1,,,,\n"         # row 2: date
            "2026-02-30,Snatch,60,1,,,,\n"         # row 3: not a real day
            "2027-01-05,Snatch,60,1,,,,\n"         # row 4: future
            "2026-03-01,,-5,0,11,X,maybe,0\n"      # row 5: six cells
            "2026-03-01,Snatch,60,2.5,,,,\n"       # row 6: reps
            "2026-03-01,Snatch,60,1,,,,,extra\n"   # row 7: too many values
            "2026-03-01,Snatch,60,1,,,,\n")        # row 8: fine
    rows, errors = importer.parse(text.encode(), today=date(2026, 12, 21))
    assert [r.line for r in rows] == [8]
    got = {(e.row, e.column) for e in errors}
    assert {(2, "date"), (3, "date"), (4, "date"), (6, "reps"), (7, None)} <= got
    assert {c for r, c in got if r == 5} == {"exercise", "weight_kg", "reps", "rpe", "side", "warmup", "set"}


def test_group_splits_on_date_exercise_and_set_number():
    text = (HEAD +
            "2026-03-01,Snatch,1,50,2,,,,\n"
            "2026-03-01,Snatch,2,60,2,,,,\n"
            "2026-03-01,Snatch,1,40,5,,,,\n"       # set restarts: a second Snatch entry that day
            "2026-03-01,Clean,,80,2,,,,\n"
            "2026-03-01,Clean,,90,1,,,,\n"         # no set numbers: same entry
            "2026-03-02,Clean,,90,1,,,,\n")
    rows, _ = importer.parse(text.encode(), today=date(2026, 12, 21))
    drafts, errors = importer.group(rows, lambda r: r.key)
    assert errors == []
    assert [(str(d.performed_on), d.exercise, len(d.rows)) for d in drafts] == [
        ("2026-03-01", "Snatch", 2), ("2026-03-01", "Snatch", 1), ("2026-03-01", "Clean", 2), ("2026-03-02", "Clean", 1)]


def test_group_limits_sets_per_lift():
    text = "date,exercise,weight_kg,reps\n" + "2026-03-01,Snatch,50,1\n" * (importer.MAX_SETS + 1)
    rows, _ = importer.parse(text.encode(), today=date(2026, 12, 21))
    _, errors = importer.group(rows, lambda r: r.key)
    assert len(errors) == 1 and errors[0].row == 2 and "61 sets" in errors[0].message


# --- API ---------------------------------------------------------------------------------
def test_preview_writes_nothing(client, as_user):
    as_user("imp_preview")
    text = (HEAD + "2025-06-01,Snatch,1,60,2,,,,\n2025-06-01,Snatch,2,65,1,,,,\n"
                   "2025-06-03,Back squat,1,120,5,,,,\n")
    r = post(client, text, dry_run="true")
    assert r.status_code == 200, r.text
    rep = r.json()
    assert rep["dry_run"] is True and rep["import_id"] is None
    assert (rep["entries"], rep["sets"], rep["exercises"], rep["duplicates"]) == (2, 3, 2, 0)
    assert (rep["first_date"], rep["last_date"]) == ("2025-06-01", "2025-06-03")
    assert entries(client) == []


def test_import_round_trips_an_export(client, as_user):
    as_user("imp_source")
    snatch, curl = ex_id(client, "Snatch"), ex_id(client, "DB curl")
    client.post("/api/v1/entries", json={"performed_on": "2025-05-01", "exercise_id": snatch, "notes": "fast, then slow",
                                         "sets": [{"weight_kg": 40, "reps": 3, "is_warmup": True},
                                                  {"weight_kg": 72.5, "reps": 1, "rpe": 9.5}]})
    client.post("/api/v1/entries", json={"performed_on": "2025-05-01", "exercise_id": snatch,
                                         "sets": [{"weight_kg": 60, "reps": 2}]})
    client.post("/api/v1/entries", json={"performed_on": "2025-05-02", "exercise_id": curl,
                                         "sets": [{"weight_kg": 12, "reps": 10, "side": "L"},
                                                  {"weight_kg": 12, "reps": 10, "side": "R"}]})
    csv_text = client.get("/api/v1/export/lifts.csv").text

    def shape(es):
        return sorted((e["performed_on"], e["exercise"]["name"], e["notes"],
                       [(s["weight_kg"], s["reps"], s["rpe"], s["side"], s["is_warmup"]) for s in e["sets"]])
                      for e in es)
    before = shape(entries(client))

    # Importing your own export again adds nothing.
    again = post(client, csv_text).json()
    assert (again["entries"], again["duplicates"], again["import_id"]) == (0, 3, None)
    assert len(entries(client)) == 3

    as_user("imp_target")
    r = post(client, csv_text)
    assert r.status_code == 200, r.text
    assert r.json()["entries"] == 3 and r.json()["sets"] == 5
    assert shape(entries(client)) == before
    rec = client.get(f"/api/v1/exercises/{snatch}/records").json()
    assert [(m["reps"], m["weight_kg"]) for m in rec["rep_maxes"]] == [(1, 72.5), (2, 60.0)]  # warm-up ignored


def test_names_match_case_and_aliases(client, as_user):
    as_user("imp_alias")
    text = ("date,exercise,weight_kg,reps\n"
            "2025-01-01,SNATCH,50,1\n"
            "2025-01-01,c&j,80,1\n"
            "2025-01-01,Squat clean,85,1\n"
            "2025-01-01,  hang   power clean ,60,3\n")
    assert post(client, text).status_code == 200
    assert [e["exercise"]["name"] for e in entries(client)] == ["Snatch", "Clean & jerk", "Clean", "Hang power clean"]


def test_errors_import_nothing(client, as_user):
    as_user("imp_errors")
    text = "date,exercise,weight_kg,reps\n2025-01-01,Snatch,50,1\n2025-01-02,Snatch,50,0\n"
    rep = post(client, text, dry_run="true").json()
    assert rep["errors"] == [{"row": 3, "column": "reps", "message": "Enter whole reps from 1 to 1000"}]
    r = post(client, text)
    assert r.status_code == 422 and r.json()["detail"].startswith("Row 3, reps:")
    assert entries(client) == []
    r = post(client, "date,exercise,weight_lb,reps\n2025-01-01,Snatch,100,1\n", dry_run="true")
    assert r.status_code == 422 and "weight_lb" in r.json()["detail"]


def test_unknown_exercises_need_consent_then_undo_removes_everything(client, as_user):
    as_user("imp_missing")
    text = ("date,exercise,weight_kg,reps,side\n"
            "2025-02-01,Zercher carry walk,100,1,\n"
            "2025-02-01,Snatch,60,1,\n"
            "2025-02-02,Cossack squat,20,8,L\n")
    rep = post(client, text, dry_run="true").json()
    assert rep["missing_exercises"] == ["Zercher carry walk", "Cossack squat"] and rep["errors"] == []
    r = post(client, text)
    assert r.status_code == 422 and "Zercher carry walk" in r.json()["detail"]
    assert entries(client) == []

    rep = post(client, text, create_missing="true").json()
    assert rep["created_exercises"] == ["Zercher carry walk", "Cossack squat"] and rep["entries"] == 3
    made = {e["name"]: e for e in client.get("/api/v1/exercises").json() if e["custom"]}
    assert made["Cossack squat"]["category"] == "Imported" and made["Cossack squat"]["unilateral"] is True
    assert made["Zercher carry walk"]["unilateral"] is False and made["Zercher carry walk"]["primary_muscles"] == []

    # A lift logged by hand later keeps its exercise when the import is undone.
    client.post("/api/v1/entries", json={"performed_on": "2025-03-01", "exercise_id": made["Cossack squat"]["id"],
                                         "sets": [{"weight_kg": 24, "reps": 6}]})
    assert client.delete(f"/api/v1/imports/{rep['import_id']}").status_code == 204
    assert [e["performed_on"] for e in entries(client)] == ["2025-03-01"]
    names = {e["name"] for e in client.get("/api/v1/exercises").json() if e["custom"]}
    assert "Cossack squat" in names and "Zercher carry walk" not in names
    assert client.delete(f"/api/v1/imports/{rep['import_id']}").status_code == 404

    # The name now matches the custom exercise: no second one is created.
    again = post(client, "date,exercise,weight_kg,reps\n2025-04-01,cossack SQUAT,20,8\n").json()
    assert again["entries"] == 1 and again["missing_exercises"] == []


def test_undo_is_per_user(client, as_user):
    as_user("imp_owner")
    rep = post(client, "date,exercise,weight_kg,reps\n2025-01-01,Snatch,50,1\n").json()
    as_user("imp_other")
    assert client.delete(f"/api/v1/imports/{rep['import_id']}").status_code == 404
    as_user("imp_owner")
    assert len(entries(client)) == 1
    assert client.delete(f"/api/v1/imports/{rep['import_id']}").status_code == 204
    assert entries(client) == []


def test_import_through_the_lambda_handler():
    """API Gateway may send the body base64-encoded; Mangum must hand FastAPI the bytes."""
    from app import lambda_handler
    from tests.test_api import _http_event
    ev = _http_event("POST", URL, "dry_run=true")
    ev["headers"]["content-type"] = "text/csv"
    ev["body"] = base64.b64encode(b"date,exercise,weight_kg,reps\n2025-01-01,Snatch,50,1\n").decode()
    ev["isBase64Encoded"] = True
    r = lambda_handler.http(ev, type("Ctx", (), {"aws_request_id": "r2"})())
    assert r["statusCode"] == 200, r["body"]
    assert '"entries":1' in r["body"]


# --- sessions in CSV (ADR 0016) -------------------------------------------------------------
SES_HEAD = "date,exercise,set,weight_kg,reps,session,session_start,session_end\n"


def test_import_groups_rows_into_sessions(client, as_user):
    as_user("imp_sessions")
    text = (SES_HEAD +
            "2025-09-01,Snatch,1,60,2,Upper body,2025-09-01T12:18+01:00,2025-09-01T13:34+01:00\n"
            "2025-09-01,Clean,1,80,2,Upper body,2025-09-01T12:18+01:00,2025-09-01T13:34+01:00\n"
            "2025-09-01,Snatch,1,50,3,Evening,2025-09-01T19:00+01:00,\n"
            "2025-09-02,Snatch,1,62,2,,,\n")
    rep = post(client, text, dry_run="true").json()
    assert (rep["entries"], rep["sessions"], rep["errors"]) == (4, 3, [])
    rep = post(client, text).json()
    ses = sorted(client.get("/api/v1/sessions").json(), key=lambda s: (s["performed_on"], s["title"]))
    assert [(s["performed_on"], s["title"]) for s in ses] == [("2025-09-01", "Evening"), ("2025-09-01", "Upper body"),
                                                              ("2025-09-02", "")]
    upper = ses[1]
    assert upper["started_at"].startswith("2025-09-01T11:18") and upper["ended_at"].startswith("2025-09-01T12:34")
    detail = client.get(f"/api/v1/sessions/{upper['id']}").json()
    assert [e["exercise"]["name"] for e in detail["entries"]] == ["Snatch", "Clean"]

    # Export carries the sessions; importing it into another account rebuilds them.
    csv_text = client.get("/api/v1/export/lifts.csv").text
    assert csv_text.splitlines()[0].endswith("session,session_start,session_end")
    as_user("imp_sessions_copy")
    assert post(client, csv_text).json()["sessions"] == 3
    copy = sorted(client.get("/api/v1/sessions").json(), key=lambda s: (s["performed_on"], s["title"]))
    assert [(s["title"], s["started_at"], s["ended_at"]) for s in copy] == \
           [(s["title"], s["started_at"], s["ended_at"]) for s in ses]

    as_user("imp_sessions")
    assert client.delete(f"/api/v1/imports/{rep['import_id']}").status_code == 204
    assert client.get("/api/v1/sessions").json() == []


def test_session_times_need_an_offset(client, as_user):
    as_user("imp_ses_bad")
    text = SES_HEAD + "2025-09-01,Snatch,1,60,2,Morning,2025-09-01T08:00,2025-09-01T07:00+00:00\n"
    errs = {(e["column"], e["message"][:20]) for e in post(client, text, dry_run="true").json()["errors"]}
    assert ("session_start", "Add the UTC offset t") in errs


def test_undo_removes_backfilled_sessions_it_empties(client, as_user):
    """Lifts imported before sessions existed got one session per day from the repair step;
    undoing that import must not leave those sessions behind empty."""
    as_user("imp_ses_old")
    rep = post(client, "date,exercise,weight_kg,reps\n2025-01-01,Snatch,50,1\n").json()
    eng = create_engine(settings.database_url)
    with eng.begin() as c:  # make it look like a backfilled session: no import_id
        c.execute(text("UPDATE sessions SET import_id = NULL WHERE user_id = 'imp_ses_old'"))
    eng.dispose()
    kept = client.post("/api/v1/sessions", json={"performed_on": "2025-01-01", "title": "Logged by hand"}).json()
    assert client.delete(f"/api/v1/imports/{rep['import_id']}").status_code == 204
    assert [s["id"] for s in client.get("/api/v1/sessions").json()] == [kept["id"]]


@pytest.mark.parametrize("sql", [
    "'; DROP TABLE lift_entries; --", "'); DELETE FROM lift_sets; --", "' OR '1'='1", "\" OR 1=1 --", "' UNION SELECT user_id FROM lift_entries --",
    "'; UPDATE lift_sets SET weight_kg = 500; --", "'||pg_sleep(5)||'", "%(id)s :id $1 {0} \\'; --"])
def test_sql_in_a_file_is_only_text(client, as_user, sql):
    """Values go to Postgres as parameters, never as a part of a query (ADR 0060). The iPhone refuses such a file, the web app and a direct call don't."""
    def sets():
        eng = create_engine(settings.database_url)
        with eng.connect() as c:
            found = c.execute(text("SELECT s.* FROM lift_sets s JOIN lift_entries e ON e.id = s.entry_id WHERE e.user_id = 'sql_other' ORDER BY s.id")).all()
        eng.dispose()
        return found
    as_user("sql_other")
    client.delete("/api/v1/me/data")
    assert post(client, HEAD + "2026-03-01,Snatch,1,60,2,,,,mine\n").status_code == 200
    before = sets()
    as_user("sql_me")
    client.delete("/api/v1/me/data")
    cell = '"' + sql.replace('"', '""') + '"'
    file = HEAD.strip() + f",session\n2026-03-01,{cell},1,60,2,,,,{cell},{cell}\n"
    assert post(client, file, dry_run=True).json()["missing_exercises"] == [sql]
    done = post(client, file, create_missing=True)
    assert done.status_code == 200 and done.json()["entries"] == 1
    [entry] = entries(client)                                    # its own, and nobody else's
    assert (entry["notes"], entry["exercise"]["name"]) == (sql, sql)
    assert client.get("/api/v1/sessions").json()[0]["title"] == sql
    assert len(before) == 1 and sets() == before
    bad = post(client, HEAD + f"{cell},Snatch,1,{cell},{cell},,,,\n", dry_run=True).json()
    assert {e["column"] for e in bad["errors"]} == {"date", "weight_kg", "reps"}

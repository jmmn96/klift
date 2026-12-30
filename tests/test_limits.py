"""A ceiling per account, and clear answers to values that can't be stored (ADR 0040)."""
import pytest

from app import limits
from app.catalogue import EXERCISES, WODS, slugify
from app.models import Bodyweight, Exercise, LiftEntry, PlannedWorkout, Routine, Run, StretchCheck, TrainingSession, Wod, WodResult

P = "/api/v1"
DAY = "2026-12-01"


def ex_id(client):
    return next(e["id"] for e in client.get(f"{P}/exercises").json() if e["name"] == "Snatch")


@pytest.mark.parametrize("model,method,path,body", [
    (Exercise, "POST", "/exercises", {"name": "Lift {n}"}),
    (Wod, "POST", "/wods", {"name": "Wod {n}", "score_type": "reps"}),
    (Routine, "POST", "/routines", {"name": "R", "items": [{"exercise_id": 0}]}),
    (TrainingSession, "POST", "/sessions", {"performed_on": DAY}),
    (LiftEntry, "POST", "/entries", {"performed_on": DAY, "exercise_id": 0, "sets": [{"reps": 1}]}),
    (WodResult, "POST", "/wod-results", {"performed_on": DAY, "title": "x", "score_type": "reps", "reps": 1}),
    (Run, "POST", "/runs", {"performed_on": DAY, "distance_m": 1000, "duration_s": 300}),
    (PlannedWorkout, "POST", "/planned", {"planned_on": DAY, "kind": "other"}),
    (PlannedWorkout, "POST", "/planned/batch", {"workouts": [{"planned_on": DAY, "kind": "other"}]}),
    (Bodyweight, "PUT", "/bodyweight/2026-12-0{n}", {"weight_kg": 80}),
    (StretchCheck, "PUT", "/stretching/checks/toe_touch/2026-12-0{n}", {"cm": 8}),
])
def test_an_account_has_a_ceiling(client, as_user, monkeypatch, model, method, path, body):
    column, _, name = limits.CEILING[model]
    monkeypatch.setitem(limits.CEILING, model, (column, 2, name))
    as_user(f"full_{path}")
    snatch = ex_id(client)

    def send(n):
        b = {**body, **({"name": body["name"].format(n=n)} if "name" in body else {})}
        if "exercise_id" in b:
            b["exercise_id"] = snatch
        if "items" in b:
            b["items"] = [{"exercise_id": snatch}]
        return client.request(method, P + path.format(n=n), json=b)
    assert [send(n).status_code for n in (1, 2)] == [201 if method == "POST" else 200] * 2
    r = send(3)
    assert r.status_code == 409 and r.json()["detail"] == f"Your log holds 2 {name}, and the most is 2"
    as_user(f"empty_{path}")
    assert send(1).status_code < 300          # someone else still has room


def test_an_import_counts_too_and_the_preview_says_so(client, as_user, monkeypatch):
    monkeypatch.setitem(limits.CEILING, LiftEntry, ("user_id", 2, "lifts"))
    as_user("full_import")
    text = "date,exercise,weight_kg,reps\n" + "".join(f"2026-11-0{d},Snatch,60,1\n" for d in (1, 2, 3))
    for q in ("?dry_run=true", ""):
        r = client.post(f"{P}/import/lifts.csv{q}", content=text, headers={"content-type": "text/csv"})
        assert (r.status_code, r.json()["detail"]) == (409, "Your log holds 0 lifts, and the most is 2")
    assert client.get(f"{P}/entries").json() == []


@pytest.mark.parametrize("method,path,body", [
    ("GET", f"/exercises/{10**20}/records", None),
    ("GET", f"/wods/{10**20}/best", None),
    ("GET", f"/entries?exercise_id={10**20}", None),
    ("POST", "/entries", {"performed_on": DAY, "exercise_id": 10**20, "sets": [{"reps": 1}]}),
    ("POST", "/routines", {"name": "x", "items": [{"exercise_id": 3_000_000_000}]}),
    ("POST", "/sessions", {"performed_on": DAY, "notes": "a\0b"}),
    ("POST", "/exercises", {"name": "a\0b"}),
    ("POST", "/exercises", {"name": "???"}),
    ("POST", "/wods", {"name": "   ", "score_type": "reps"}),
])
def test_what_cannot_be_stored_is_a_422(client, as_user, method, path, body):
    as_user("odd")
    r = client.request(method, P + path, json=body)
    assert r.status_code in (404, 422), r.text
    assert client.get(f"{P}/me").status_code == 200


def test_names_in_any_script(client, as_user):
    as_user("scripts")
    for name in ("Жим лёжа", "Тяга", "スナッチ", "デッドリフト", "Développé", "स्क्वाट"):
        r = client.post(f"{P}/exercises", json={"name": name})
        assert r.status_code == 201 and r.json()["name"] == name, r.text
    assert client.post(f"{P}/exercises", json={"name": "тяга"}).status_code == 409     # the same name again


def test_the_slugs_of_the_catalogue_stay(client):
    """Migrate finds built-in rows by slug: another slug would add the exercise a second time."""
    import re
    for x in [*EXERCISES, *WODS]:
        old = re.sub(r"[^a-z0-9]+", "-", x["name"].lower().replace("&", " and ")).strip("-")
        assert slugify(x["name"]) == x["slug"] == old

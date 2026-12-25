"""Exercises that are counted in seconds (ADR 0052): the number is in `reps`, and the exercise says what it is."""
P = "/api/v1"
HEAD = "date,exercise,weight_kg,reps,unit\n"


def ex(client, name):
    return next(e for e in client.get(f"{P}/exercises").json() if e["name"] == name)


def imported(client, text, **q):
    return client.post(f"{P}/import/lifts.csv", params=q, content=text, headers={"Content-Type": "text/csv"})


def test_a_plank_is_logged_in_seconds_and_the_longest_is_the_best(client, as_user):
    as_user("timed_planker")
    plank = ex(client, "Plank")
    assert plank["timed"] is True and ex(client, "Sit-up")["timed"] is False
    for day, sets in (("2026-12-01", [(0, 45), (0, 60)]), ("2026-12-08", [(0, 50), (10, 40)])):
        r = client.post(f"{P}/entries", json={"exercise_id": plank["id"], "performed_on": day, "sets": [{"weight_kg": w, "reps": s} for w, s in sets]})
        assert r.status_code == 201 and r.json()["exercise"]["timed"] is True
    rec = client.get(f"{P}/exercises/{plank['id']}/records").json()
    assert rec["best_reps_bodyweight"] == 60 and [(m["reps"], m["weight_kg"]) for m in rec["rep_maxes"]] == [(40, 10)]
    assert {s["volume_kg"] for s in rec["sessions"]} == {0}     # kg times seconds says nothing


def test_your_own_exercise_can_be_in_seconds(client, as_user):
    as_user("timed_sitter")
    made = client.post(f"{P}/exercises", json={"name": "Wall sit", "equipment": "bodyweight", "timed": True})
    assert made.status_code == 201 and made.json()["timed"] is True and ex(client, "Wall sit")["timed"] is True
    old = client.post(f"{P}/exercises", json={"name": "Sled push"})       # an app from before doesn't send it
    assert old.status_code == 201 and old.json()["timed"] is False


def test_the_csv_says_what_is_in_seconds(client, as_user):
    as_user("timed_exporter")
    client.post(f"{P}/entries", json={"exercise_id": ex(client, "Plank")["id"], "performed_on": "2026-12-01", "sets": [{"reps": 45}]})
    client.post(f"{P}/entries", json={"exercise_id": ex(client, "Sit-up")["id"], "performed_on": "2026-12-01", "sets": [{"reps": 20}]})
    text = client.get(f"{P}/export/lifts.csv").text
    rows = [line.split(",") for line in text.splitlines()]
    at = rows[0].index("unit")
    assert {r[1]: r[at] for r in rows[1:]} == {"Plank": "s", "Sit-up": ""}
    again = imported(client, text).json()                        # its own export: nothing new, nothing wrong
    assert again["errors"] == [] and again["entries"] == 0 and again["duplicates"] == 2


def test_an_import_never_mixes_seconds_and_reps(client, as_user):
    as_user("timed_importer")
    r = imported(client, HEAD + "2026-12-01,Plank,0,45,reps\n2026-12-01,Sit-up,0,20,s\n2026-12-01,Row,0,20,minutes\n", dry_run=True).json()
    assert [(e["row"], e["column"]) for e in r["errors"]] == [(2, "unit"), (3, "unit"), (4, "unit")]
    assert "seconds" in r["errors"][0]["message"] and "reps" in r["errors"][1]["message"]
    ok = imported(client, HEAD + "2026-12-01,Plank,0,45,\n2026-12-01,Dead hang test,0,30,sec\n2026-12-01,Odd lift,0,8,\n", create_missing=True)
    assert ok.status_code in (200, 201), ok.text
    assert ex(client, "Dead hang test")["timed"] is True and ex(client, "Odd lift")["timed"] is False

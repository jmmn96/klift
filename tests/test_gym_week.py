"""Gym days that repeat every week, each with a routine (ADR 0056)."""
import uuid
from datetime import date, timedelta

P = "/api/v1"
DAY = "2026-12-28"   # a Monday


def ex_id(client):
    return next(e["id"] for e in client.get(f"{P}/exercises").json() if e["name"] == "Back squat")


def new(client, name="Full body A"):
    return {"id": str(uuid.uuid4()), "name": name, "items": [{"exercise_id": ex_id(client), "sets": [{"sets": 3, "reps": 10}]}]}


def test_a_week_with_new_routines_is_saved_once(client, as_user):
    as_user("gym_a")
    old = client.post(f"{P}/routines", json={"name": "Mine", "items": [{"exercise_id": ex_id(client)}]}).json()["id"]
    body = {"days": [{"weekday": 5, "starts_on": DAY}, {"weekday": 1, "starts_on": DAY, "source": "klift", "routine": new(client)},
                     {"weekday": 3, "starts_on": DAY, "routine_id": old}]}
    r = client.put(f"{P}/gym-week", json=body)
    assert r.status_code == 200, r.text
    made = body["days"][1]["routine"]["id"]
    assert [(d["weekday"], d["routine_id"], d["source"], d["starts_on"]) for d in r.json()["gym_week"]] == [
        (1, made, "klift", DAY), (3, old, "self", DAY), (5, None, "self", DAY)]
    assert (r.json()["profile"]["gym_days"], r.json()["profile"]["level"]) == ([1, 3, 5], "lifts")
    assert [x["name"] for x in r.json()["routines"]] == ["Mine", "Full body A"]
    assert client.put(f"{P}/gym-week", json=body).json()["routines"] == r.json()["routines"]     # the same again after a lost answer
    boot = client.get(f"{P}/bootstrap").json()
    assert boot["gym_week"] == r.json()["gym_week"] and boot["profile"]["gym_days"] == [1, 3, 5]
    # deleting a routine leaves the gym day
    assert client.delete(f"{P}/routines/{old}").status_code == 204
    assert client.get(f"{P}/bootstrap").json()["gym_week"][1] == {"weekday": 3, "routine_id": None, "source": "self", "starts_on": DAY}
    # a day that isn't sent is no gym day any more. Its routine stays
    left = client.put(f"{P}/gym-week", json={"days": [{"weekday": 3, "starts_on": DAY}]}).json()
    assert [d["weekday"] for d in left["gym_week"]] == left["profile"]["gym_days"] == [3] and len(left["routines"]) == 1


def test_a_week_is_saved_all_or_nothing(client, as_user):
    as_user("gym_b")
    good = {"weekday": 1, "starts_on": DAY, "routine": new(client)}
    r = client.put(f"{P}/gym-week", json={"days": [good, {"weekday": 2, "starts_on": DAY, "routine_id": str(uuid.uuid4())}]})
    assert r.status_code == 404
    boot = client.get(f"{P}/bootstrap").json()
    assert (boot["routines"], boot["gym_week"], boot["profile"]) == ([], [], None)
    for bad in ([good, good], [{"weekday": 8, "starts_on": DAY}], [{"weekday": 1}], [{**good, "routine_id": str(uuid.uuid4())}]):
        assert client.put(f"{P}/gym-week", json={"days": bad}).status_code == 422


def test_the_rest_of_the_profile_stays_and_an_older_app_keeps_the_routines(client, as_user):
    as_user("gym_c")
    mine = {"level": "runs", "runs_per_week": 3, "crossfit_days": [2], "goal": "half", "gym_days": [1]}
    client.put(f"{P}/profile", json=mine)
    body = {"days": [{"weekday": 1, "starts_on": DAY, "routine": new(client)}, {"weekday": 4, "starts_on": DAY}]}
    saved = client.put(f"{P}/gym-week", json=body).json()
    assert [saved["profile"][k] for k in ("level", "runs_per_week", "crossfit_days", "goal", "gym_days")] == ["runs", 3, [2], "half", [1, 4]]
    client.put(f"{P}/profile", json={**mine, "gym_days": [4]})                       # from an app that doesn't know routines per day
    client.put(f"{P}/profile", json=mine)
    assert client.get(f"{P}/bootstrap").json()["gym_week"] == saved["gym_week"]


def test_the_run_plan_knows_the_leg_days(client, as_user):
    """ADR 0063: a gym day is a leg day by what its routine has."""
    as_user("gym_legs")
    ids = {e["name"]: e["id"] for e in client.get(f"{P}/exercises").json()}
    wods = {w["name"]: w["id"] for w in client.get(f"{P}/bootstrap").json()["wods"]}

    def routine(name, *items):
        return {"id": str(uuid.uuid4()), "name": name, "items": [{"wod_id": wods[n]} if n in wods else {"exercise_id": ids[n], "sets": sets} for n, sets in items]}
    work, warmup = {"sets": 3, "reps": 5}, {"sets": 5, "reps": 5, "is_warmup": True}
    week = [routine("Push", ("Bench press", [work]), ("Push press", [work])),            # the legs only help: 1.5
            routine("Squats", ("Back squat", [warmup, work]), ("Leg curl", [work])),     # 6
            routine("One lift", ("Back squat", [warmup, work])),                         # 3: warm-ups don't count
            routine("No sets", ("Back squat", []), ("Romanian deadlift", []))]           # 3 each, as nobody said how many
    days = [{"weekday": i, "starts_on": DAY, "routine": r} for i, r in enumerate(week, 1)] + [{"weekday": 5, "starts_on": DAY}]
    client.put(f"{P}/profile", json={"level": "runs", "runs_per_week": 3, "weekly_run_m": 20_000, "longest_run_m": 8_000})
    r = client.put(f"{P}/gym-week", json={"days": days})
    assert r.status_code == 200, r.text
    ask = {"start": (date.today() + timedelta(days=7 - date.today().weekday())).isoformat()}
    runs = client.get(f"{P}/plan/runs", params=ask)
    assert runs.status_code == 200, runs.text
    hard = {date.fromisoformat(p["planned_on"]).isoweekday() for p in runs.json() if p["run_kind"] in ("tempo", "intervals")}
    assert hard and not hard & {2, 3, 4, 5}                                              # legs on Tuesday and Thursday


def test_one_date_of_the_weekly_plan(client, as_user):
    as_user("gym_d")
    moved = {"planned_on": "2026-12-29", "kind": "gym", "title": "Full body A", "weekly_on": DAY}
    first = client.post(f"{P}/planned", json=moved)
    assert first.status_code == 201 and first.json()["weekly_on"] == DAY, first.text
    again = client.post(f"{P}/planned", json={**moved, "status": "skipped"})
    assert (again.status_code, again.json()["id"], again.json()["status"]) == (200, first.json()["id"], "skipped")
    assert client.post(f"{P}/planned", json={**moved, "kind": "crossfit"}).status_code == 201    # CrossFit on the same day is another one
    url = f"{P}/planned/{first.json()['id']}"
    old_app = client.put(url, json={"planned_on": "2026-12-30", "kind": "gym"})                  # doesn't know weekly_on: it stays
    assert old_app.json()["weekly_on"] == DAY
    assert client.put(url, json={"planned_on": "2026-12-30", "kind": "run"}).json()["weekly_on"] is None
    assert client.post(f"{P}/planned", json={**moved, "kind": "run"}).status_code == 422
    assert client.post(f"{P}/planned/batch", json={"workouts": [moved]}).status_code == 422
    # someone else has a Monday too
    as_user("gym_e")
    assert client.post(f"{P}/planned", json=moved).status_code == 201


def test_a_new_run_plan_leaves_the_gym_days(client, as_user):
    as_user("gym_f")
    client.post(f"{P}/planned", json={"planned_on": DAY, "kind": "gym", "weekly_on": DAY, "source": "klift"})
    client.post(f"{P}/planned", json={"planned_on": DAY, "kind": "run", "source": "klift"})
    client.put(f"{P}/gym-week", json={"days": [{"weekday": 1, "starts_on": DAY, "source": "klift", "routine": new(client)}]})
    r = client.post(f"{P}/planned/batch", json={"replace_from": "2026-12-01", "workouts": [{"planned_on": "2026-12-30", "kind": "run", "source": "klift"}]})
    assert r.status_code == 201
    assert [(p["kind"], p["planned_on"]) for p in client.get(f"{P}/planned").json()] == [("gym", DAY), ("run", "2026-12-30")]
    assert len(client.get(f"{P}/bootstrap").json()["gym_week"]) == 1

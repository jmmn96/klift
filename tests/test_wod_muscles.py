"""Muscles of WODs through the API (ADR 0048)."""
P = "/api/v1"
FRESH = {"performed_on": "2026-03-02", "title": "Class", "score_type": "reps", "reps": 90}


def test_built_in_wods_have_muscles_and_keep_them(client):
    fran = next(w for w in client.get(f"{P}/wods").json() if w["name"] == "Fran")
    assert {"quads", "lats"} <= set(fran["primary_muscles"]) and "biceps" in fran["secondary_muscles"]
    assert client.put(f"{P}/wods/{fran['id']}/muscles", json={"primary_muscles": ["biceps"]}).status_code == 404


def test_your_own_wod(client, as_user):
    as_user("wod-muscles")
    w = client.post(f"{P}/wods", json={"name": "Garage", "score_type": "time", "primary_muscles": ["chest"], "secondary_muscles": ["abs"]}).json()
    assert w["primary_muscles"] == ["chest"] and w["secondary_muscles"] == ["abs"]
    plain = client.post(f"{P}/wods", json={"name": "Garage 2", "score_type": "time"}).json()   # optional, and an older app sends none
    assert plain["primary_muscles"] == plain["secondary_muscles"] == []
    url = f"{P}/wods/{plain['id']}/muscles"
    assert client.put(url, json={"primary_muscles": ["quads"], "secondary_muscles": ["calves"]}).json()["primary_muscles"] == ["quads"]
    for bad in ({"primary_muscles": ["wings"]}, {"primary_muscles": ["quads"], "secondary_muscles": ["quads"]}, {"primary_muscles": ["quads", "quads"]}):
        assert client.put(url, json=bad).status_code == 422, bad
        assert client.post(f"{P}/wod-results", json=FRESH | bad).status_code == 422, bad
    log = client.get(f"{P}/bootstrap").json()
    assert next(x for x in log["wods"] if x["id"] == plain["id"])["secondary_muscles"] == ["calves"]
    as_user("someone-else")
    assert client.put(url, json={"primary_muscles": []}).status_code == 404


def test_a_class_wod_keeps_its_own(client, as_user):
    as_user("class-muscles")
    r = client.post(f"{P}/wod-results", json=FRESH | {"primary_muscles": ["lats"], "secondary_muscles": ["biceps"]}).json()
    url = f"{P}/wod-results/{r['id']}"
    assert r["primary_muscles"] == ["lats"]
    assert client.put(url, json=FRESH | {"reps": 91}).json()["secondary_muscles"] == ["biceps"]    # an older app doesn't wipe them
    assert client.put(url, json=FRESH | {"primary_muscles": [], "secondary_muscles": []}).json()["primary_muscles"] == []
    fran = next(w for w in client.get(f"{P}/wods").json() if w["name"] == "Fran")
    named = {"performed_on": "2026-03-02", "wod_id": fran["id"], "time_s": 300, "primary_muscles": ["lats"]}
    assert client.put(url, json=named).json()["primary_muscles"] == []                              # a named WOD has its own

"""What "Make me a routine" can choose from (ADR 0047)."""
import pytest

from app.catalogue import EXERCISES, TIMED
from app.muscles import MUSCLE_KEYS
from app.routine_groups import GROUPS, HEAVY, LAST, PICKS, pick

BY = {e["name"]: e for e in EXERCISES}
HAS = {"none": {"none"}, "dumbbells": {"none", "dumbbells"}, "gym": {"none", "dumbbells", "gym"}}


def test_every_exercise_is_real_and_works_the_group():
    assert set(PICKS) == {n for *_, names in GROUPS for n in names}
    for key, _, muscles, names in GROUPS:
        assert set(muscles) <= set(MUSCLE_KEYS) and len(set(names)) == len(names), key
        for n in names:
            assert set(BY[n]["primary_muscles"]) & {*muscles, *LAST.get(key, [])}, (key, n)
        for muscle in [*muscles, *LAST.get(key, [])]:
            assert any(muscle in BY[n]["primary_muscles"] for n in names), (key, muscle)


def test_what_goes_last_is_hidden_from_older_apps():
    """The first app with this feature chooses by `muscles` alone. It must not find the calves there, or it does them before the hamstrings."""
    for key, last in LAST.items():
        _, _, muscles, names = next(g for g in GROUPS if g[0] == key)
        assert last and not set(last) & set(muscles)
        for n in names:
            primary = set(BY[n]["primary_muscles"])
            assert bool(primary & set(last)) != bool(primary & set(muscles)), n


def test_no_olympic_lifts():
    for n in PICKS:
        assert BY[n]["category"] not in {"Snatch", "Clean", "Clean & jerk", "Pull"} and (BY[n]["category"] != "Jerk" or n == "Strict press"), n


def test_what_it_needs_fits_the_equipment():
    for n, p in PICKS.items():
        assert p.setup == "gym" or BY[n]["equipment"] == {"none": "bodyweight", "dumbbells": "dumbbell"}[p.setup], n
        assert p.reps == 30 if n in TIMED else p.reps in ((10, 12, 15) if p.setup == "none" else (10, 12)), n


@pytest.mark.parametrize("simple", [False, True])
def test_a_gym_has_enough_for_every_group(simple):
    for key, _, _, names in GROUPS:
        few = 0 if simple and key == "heavy_legs" else 2 if key == "core" else 3
        assert len({PICKS[n].pattern for n in names if pick(key, n).simple or not simple}) >= few, key


def test_heavy_legs():
    """Few reps, only in a gym, nothing for someone new, and Legs keeps its own reps (ADR 0064)."""
    heavy = [pick("heavy_legs", n) for n in HEAVY]
    assert all(p.reps == 5 and p.setup == "gym" and not p.simple for p in heavy)
    assert not any(BY[n]["unilateral"] for n in HEAVY) and pick("legs", "Back squat") == PICKS["Back squat"] and PICKS["Back squat"].reps == 10


def test_there_is_something_to_vary_with():
    """"Other exercises" needs more than one exercise for a kind of movement (ADR 0050). For the core each exercise is its own kind."""
    for key, _, _, names in GROUPS:
        alike = [sum(PICKS[n].pattern == p for n in names) for p in {PICKS[n].pattern for n in names}]
        assert sum(a > 1 for a in alike) >= 2 or len(alike) >= 5, key


def test_groups_with_too_little():
    """The app says so for these. Change this list only when the exercises change."""
    def few(setup):
        return {key for key, _, _, names in GROUPS if sum(PICKS[n].setup in HAS[setup] for n in names) < 2}
    assert few("gym") == set() and few("dumbbells") == {"heavy_legs"} and few("none") == {"heavy_legs", "back", "shoulders", "arms"}


def test_dumbbells_or_one_side_at_a_time():
    """Without a barbell every group still has enough. One-sided exercises are too few for some: the app says so."""
    for key, _, muscles, names in GROUPS:
        free = [n for n in names if BY[n]["equipment"] != "barbell"]
        assert all(any(m in BY[n]["primary_muscles"] for n in free) for m in muscles) and len(free) >= 2, key

    def few(setup, new=False):
        return {key for key, _, _, names in GROUPS
                if sum(BY[n]["unilateral"] and PICKS[n].setup in HAS[setup] and (PICKS[n].simple or not new) for n in names) < 2}
    assert few("gym") == few("gym", new=True) == {"heavy_legs", "chest", "core"}
    assert few("dumbbells") == few("dumbbells", new=True) == {"heavy_legs", "chest", "back", "shoulders", "core"}


def test_bootstrap_sends_them(client):
    b = client.get("/api/v1/bootstrap").json()
    names, got = {e["id"]: e["name"] for e in b["exercises"]}, {g["key"]: g for g in b["routine_groups"]}
    assert [g["name"] for g in b["routine_groups"]] == ["Glutes", "Legs", "Heavy legs", "Chest", "Back", "Shoulders", "Arms", "Core"]
    assert [names[p["exercise_id"]] for p in got["glutes"]["picks"]] == GROUPS[0][3]
    # exercises in seconds are apart, or an app from before would say 3 x 30 reps (ADR 0052)
    assert [names[p["exercise_id"]] for p in got["core"]["timed"]] == ["Plank"] and "Plank" not in [names[p["exercise_id"]] for p in got["core"]["picks"]]
    assert {e["name"] for e in b["exercises"] if e["timed"]} == {"Plank"} and got["arms"]["timed"] == []
    assert {(names[p["exercise_id"]], p["reps"], p["simple"]) for p in got["heavy_legs"]["picks"]} == {(n, 5, False) for n in HEAVY}
    assert got["legs"]["last"] == got["heavy_legs"]["last"] == ["calves"] and got["arms"]["last"] == []
    assert {k: v for k, v in got["glutes"]["picks"][0].items() if k != "exercise_id"} == {"pattern": "hip_thrust", "setup": "gym", "simple": True, "reps": 10}

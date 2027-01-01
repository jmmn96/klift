"""The built-in WODs: the weights in kg fit the pounds, and the clock fits the text. The movements behind their
muscles fit the text too. No database."""
import re

from app.catalogue import WODS
from app.muscles import MUSCLE_KEYS
from app.wod_muscles import WOD_MOVES, WOD_MUSCLES, muscles_of


def test_kilos_fit_the_pounds():
    checked = 0
    for w in WODS:
        for kg, lb in re.findall(r"([\d.]+) kg \(([\d.]+) lb\)", w["description"]):
            assert abs(float(kg) - float(lb) * 0.4536) <= 0.6, (w["name"], kg, lb)      # rounded to a weight people know
            checked += 1
        for cm, inch in re.findall(r"([\d.]+) cm \(([\d.]+) in\)", w["description"]):
            assert abs(float(cm) - float(inch) * 2.54) <= 0.6, (w["name"], cm, inch)
    assert checked > 70


def test_the_clock_fits_the_text():
    for w in WODS:
        minutes = re.search(r"(?:AMRAP in|minute for) (\d+) minutes", w["description"])
        if minutes:
            assert w["time_cap_s"] == int(minutes[1]) * 60, w["name"]


def test_each_once_and_all_the_girls():
    assert len({w["slug"] for w in WODS}) == len(WODS)
    girls = {w["name"] for w in WODS if w["category"] == "girl"}
    assert len(girls) == 43 and {"Chelsea", "Fran", "Barbara", "Nicole"} <= girls            # as on the official page, 24 December 2026
    assert {"Murph", "DT", "JT", "Holleyman"} <= {w["name"] for w in WODS if w["category"] == "hero"}


# What the text of a WOD calls each movement. A name inside a longer one is taken out first, so the longer ones go first.
SAYS = {
    "Burpee pull-up": "burpee pull-ups", "Chest-to-bar pull-up": "chest-to-bar pull-ups", "Pull-up": "(?:strict|L) pull-ups", "Kipping pull-up": "pull-ups",
    "Bar-facing burpee": "burpees over the bar", "Burpee": "burpees?", "Ring muscle-up": "muscle-ups",
    "Handstand push-up": "(?:ring )?handstand push-ups", "Handstand": "handstand", "Push-up": "push-ups?", "Ring dip": "ring dips",
    "Overhead walking lunge": "overhead walking lunges?", "Overhead walk": "overhead walk", "Walking lunge": "walking lunge",
    "Farmer carry": "farmers carry", "Jumping jack": "jumping jack", "Turkish get-up": "turkish get-ups", "Rope climb": "rope climbs?",
    "Knees-to-elbows": "knees-to-elbows", "Toes-to-bar": "toes-to-bars", "GHD sit-up": "GHD sit-ups", "Sit-up": "sit-ups?",
    "Back extension": "back extensions", "Double-under": "double-unders", "Box jump": "box jumps", "Wall ball": "wall-ball shots",
    "Kettlebell swing (American)": "swings", "Sumo deadlift high pull": "sumo deadlift high pulls", "Deadlift": "deadlifts",
    "DB snatch": "dumbbell snatches", "DB thruster": "dumbbell thrusters", "Thruster": "thrusters", "Hang power snatch": "hang power snatch(?:es)?",
    "Power snatch": "power snatch(?:es)?", "Snatch": "(?:squat )?snatch(?:es)?", "Clean & jerk": "clean & jerks", "Hang power clean": "hang power cleans",
    "Power clean": "power cleans?", "Split clean": "split cleans", "Clean": "(?:squat )?cleans", "Push jerk": "(?:push )?jerks", "Push press": "push presses",
    "Bench press": "bench press(?:es)?", "Overhead squat": "overhead squats", "Front squat": "front squats", "Back squat": "back squats",
    "Air squat": "(?:air )?squats", "Pistol squat": "pistols", "Run": "run|sprint", "Row": "row",
}


def test_the_movements_are_the_ones_in_the_text():
    assert {w["name"] for w in WODS} == set(WOD_MOVES)
    for w in WODS:
        text, found = w["description"], set()
        for move, words in SAYS.items():
            text, n = re.subn(rf"\b(?:{words})\b", " ", text, flags=re.I)
            if n:
                found.add(move)
        assert found == set(WOD_MOVES[w["name"]]) and len(found) == len(WOD_MOVES[w["name"]]), w["name"]


def test_every_wod_works_something():
    for w in WODS:
        p, s = w["primary_muscles"], w["secondary_muscles"]
        assert p and len({*p, *s}) == len(p + s) and {*p, *s} <= set(MUSCLE_KEYS), w["name"]


def test_what_a_wod_works_most():
    assert set(WOD_MUSCLES["Fran"][0]) == {"quads", "glutes", "front_delts", "lats"} and "biceps" in WOD_MUSCLES["Fran"][1]
    assert set(WOD_MUSCLES["JT"][0]) == {"triceps", "front_delts", "chest"}
    assert WOD_MUSCLES["Griff"] == (["quads", "calves"], ["glutes", "hamstrings"])
    assert "abs" in muscles_of(["Thruster", "Kipping pull-up"])[1]       # helps in both, drives neither
    # one of five movements: what drives it is secondary (calves), what only helps in it doesn't count (biceps)
    primary, secondary = muscles_of(["Bench press", "Pull-up", "Dip", "Strict press", "Double-under"])
    assert "calves" in secondary and "biceps" not in primary + secondary

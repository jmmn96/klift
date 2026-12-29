"""What "Make me a routine" can choose from (ADR 0047): muscle groups and, for each, the exercises that suit it, best first.

The muscles of an exercise (app/muscles.py) are not enough for this: a snatch works the glutes too, but nobody means it by
"a routine for my glutes". So this is a list made by hand. The app chooses from it by fixed rules.

Not in it, on purpose: the snatch, clean and jerk, and moves many people can't do ten times, such as pull-ups and dips.
"""
from __future__ import annotations

from typing import Literal, NamedTuple

from .catalogue import TIMED, slugify

Setup = Literal["none", "dumbbells", "gym"]  # what it needs: nothing, dumbbells and a bench or step, or a gym


class Pick(NamedTuple):
    pattern: str   # two exercises with the same one are alike: the app takes another one first
    setup: Setup
    simple: bool   # suits someone new to lifting
    reps: int      # seconds for an exercise in catalogue.TIMED


PICKS: dict[str, Pick] = {
    # --- legs and glutes
    "Hip thrust": Pick("hip_thrust", "gym", True, 10),
    "Glute bridge": Pick("hip_thrust", "none", True, 15),
    "Single-leg glute bridge": Pick("hip_thrust", "none", False, 15),
    "Back squat": Pick("squat", "gym", False, 10),
    "Leg press": Pick("squat", "gym", True, 10),
    "Goblet squat": Pick("squat", "gym", True, 10),
    "Front squat": Pick("squat", "gym", False, 10),
    "Box squat": Pick("squat", "gym", False, 10),
    "Safety bar squat": Pick("squat", "gym", False, 10),
    "Air squat": Pick("squat", "none", True, 15),
    "Romanian deadlift": Pick("hinge", "gym", False, 10),
    "DB Romanian deadlift": Pick("hinge", "dumbbells", True, 10),
    "Stiff-leg deadlift": Pick("hinge", "gym", False, 10),
    "Single-leg RDL": Pick("single_leg_hinge", "dumbbells", False, 10),
    "Bulgarian split squat": Pick("lunge", "dumbbells", False, 10),
    "Reverse lunge": Pick("lunge", "dumbbells", True, 10),
    "Walking lunge": Pick("lunge", "dumbbells", True, 10),
    "Barbell reverse lunge": Pick("lunge", "gym", False, 10),
    "Barbell split squat": Pick("lunge", "gym", False, 10),
    "Step-up": Pick("step_up", "dumbbells", True, 10),
    "Leg extension": Pick("leg_extension", "gym", True, 12),
    "Leg curl": Pick("leg_curl", "gym", True, 12),
    "Calf raise": Pick("calf_raise", "gym", True, 12),
    "Back extension": Pick("back_extension", "gym", True, 12),
    "Clamshell": Pick("abduction", "none", True, 15),
    "Fire hydrant": Pick("abduction", "none", True, 15),
    # --- chest
    "Bench press": Pick("press", "gym", False, 10),
    "DB bench press": Pick("press", "dumbbells", True, 10),
    "Floor press": Pick("press", "gym", False, 10),
    "Incline DB press": Pick("incline_press", "dumbbells", True, 10),
    "Incline bench press": Pick("incline_press", "gym", False, 10),
    "Iso-lateral incline chest press": Pick("incline_press", "gym", True, 10),
    "Machine chest press": Pick("machine_press", "gym", True, 12),
    "Iso-lateral chest press": Pick("machine_press", "gym", True, 12),
    "Push-up": Pick("push_up", "none", True, 15),
    "Close-grip push-up": Pick("push_up", "none", False, 15),
    # --- back
    "Lat pulldown": Pick("pulldown", "gym", True, 10),
    "Single-arm lat pulldown": Pick("pulldown", "gym", True, 12),
    "Barbell row": Pick("row", "gym", False, 10),
    "Seated cable row": Pick("row", "gym", True, 10),
    "Single-arm DB row": Pick("row", "dumbbells", True, 10),
    "Pendlay row": Pick("row", "gym", False, 10),
    "Ring row": Pick("row", "gym", True, 10),
    # --- shoulders
    "Strict press": Pick("overhead_press", "gym", False, 10),
    "DB shoulder press": Pick("overhead_press", "dumbbells", True, 10),
    "Arnold press": Pick("overhead_press", "dumbbells", True, 10),
    "Single-arm DB press": Pick("overhead_press", "dumbbells", True, 10),
    "DB lateral raise": Pick("lateral_raise", "dumbbells", True, 12),
    "Cable lateral raise": Pick("lateral_raise", "gym", True, 12),
    "DB front raise": Pick("front_raise", "dumbbells", True, 12),
    "Rear delt fly": Pick("rear_fly", "dumbbells", True, 12),
    "Face pull": Pick("face_pull", "gym", True, 12),
    # --- arms
    "Barbell curl": Pick("curl", "gym", True, 10),
    "DB curl": Pick("curl", "dumbbells", True, 10),
    "EZ-bar curl": Pick("curl", "gym", True, 10),
    "Cable curl": Pick("curl", "gym", True, 12),
    "Machine curl": Pick("curl", "gym", True, 12),
    "Hammer curl": Pick("hammer_curl", "dumbbells", True, 12),
    "Cross-body hammer curl": Pick("hammer_curl", "dumbbells", True, 12),
    "Reverse curl": Pick("hammer_curl", "gym", True, 12),
    "Incline DB curl": Pick("incline_curl", "dumbbells", True, 12),
    "Behind-the-back cable curl": Pick("incline_curl", "gym", True, 12),
    "Machine preacher curl": Pick("preacher_curl", "gym", True, 12),
    "DB preacher curl": Pick("preacher_curl", "gym", True, 12),
    "Concentration curl": Pick("preacher_curl", "dumbbells", True, 12),
    "Triceps pushdown": Pick("pushdown", "gym", True, 10),
    "Machine triceps extension": Pick("pushdown", "gym", True, 12),
    "Single-arm triceps pushdown": Pick("pushdown", "gym", True, 12),
    "Cable overhead triceps extension": Pick("overhead_extension", "gym", True, 12),
    "DB overhead triceps extension": Pick("overhead_extension", "dumbbells", True, 12),
    "1-arm overhead triceps extension": Pick("overhead_extension", "dumbbells", True, 12),
    "DB kickback": Pick("kickback", "dumbbells", True, 12),
    "DB skull crusher": Pick("skull_crusher", "dumbbells", True, 10),
    "EZ-bar skull crusher": Pick("skull_crusher", "gym", True, 10),
    "Close-grip DB floor press": Pick("close_press", "dumbbells", True, 10),
    # --- core
    "Sit-up": Pick("sit_up", "none", True, 15),
    "Hollow rock": Pick("hollow", "none", True, 15),
    "Plank": Pick("plank", "none", True, 30),  # seconds
    "Dead bug": Pick("dead_bug", "none", True, 15),
    "Cable crunch": Pick("cable_crunch", "gym", True, 12),
    "Hanging knee raise": Pick("knee_raise", "gym", False, 12),
}

# "Heavy legs", for people who run too (ADR 0065): 80% of a maximum or more, or what you can lift 7 times at most. 5 reps with 2 left is that.
# Lifts that are steady with much weight, on two legs.
HEAVY_REPS = 5
HEAVY = ["Back squat", "Romanian deadlift", "Hip thrust", "Leg press", "Leg curl", "Calf raise", "Front squat", "Box squat", "Safety bar squat", "Stiff-leg deadlift"]

# (key, name, the muscles it is for, exercises: best first)
GROUPS: list[tuple[str, str, list[str], list[str]]] = [
    ("glutes", "Glutes", ["glutes"],
     ["Hip thrust", "Romanian deadlift", "DB Romanian deadlift", "Bulgarian split squat", "Reverse lunge", "Back extension", "Step-up",
      "Goblet squat", "Single-leg glute bridge", "Glute bridge", "Air squat", "Clamshell", "Fire hydrant", "Single-leg RDL",
      "Stiff-leg deadlift", "Walking lunge", "Barbell reverse lunge", "Barbell split squat", "Front squat", "Box squat"]),
    ("legs", "Legs", ["quads", "hamstrings", "glutes"],
     ["Back squat", "Leg press", "Goblet squat", "Romanian deadlift", "DB Romanian deadlift", "Leg extension", "Leg curl",
      "Bulgarian split squat", "Reverse lunge", "Step-up", "Single-leg RDL", "Hip thrust", "Air squat", "Single-leg glute bridge", "Glute bridge", "Calf raise",
      "Front squat", "Box squat", "Safety bar squat", "Stiff-leg deadlift", "Walking lunge", "Barbell reverse lunge", "Barbell split squat"]),
    ("heavy_legs", "Heavy legs", ["quads", "hamstrings", "glutes"], HEAVY),
    ("chest", "Chest", ["chest"],
     ["Bench press", "DB bench press", "Incline DB press", "Machine chest press", "Push-up", "Close-grip push-up",
      "Floor press", "Incline bench press", "Iso-lateral incline chest press", "Iso-lateral chest press"]),
    ("back", "Back", ["lats", "upper_back", "rear_delts"],
     ["Lat pulldown", "Barbell row", "Seated cable row", "Single-arm DB row", "Face pull", "Rear delt fly", "Single-arm lat pulldown",
      "Pendlay row", "Ring row"]),
    ("shoulders", "Shoulders", ["front_delts", "side_delts", "rear_delts"],
     ["Strict press", "DB shoulder press", "DB lateral raise", "Rear delt fly", "Face pull", "DB front raise", "Cable lateral raise",
      "Single-arm DB press", "Arnold press"]),
    ("arms", "Arms", ["biceps", "triceps"],
     ["Barbell curl", "Triceps pushdown", "DB curl", "DB skull crusher", "Hammer curl", "Cable overhead triceps extension",
      "DB overhead triceps extension", "Incline DB curl", "Machine preacher curl", "Close-grip DB floor press",
      "Single-arm triceps pushdown", "1-arm overhead triceps extension", "DB kickback",
      "EZ-bar curl", "Cable curl", "Machine curl", "Cross-body hammer curl", "Reverse curl", "Behind-the-back cable curl", "DB preacher curl",
      "Concentration curl", "Machine triceps extension", "EZ-bar skull crusher"]),
    ("core", "Core", ["abs"], ["Sit-up", "Hollow rock", "Dead bug", "Cable crunch", "Hanging knee raise", "Plank"]),
]

# Muscles that get something once the group's own muscles had an exercise, at the end of the routine. Not in `muscles`: the app from
# before this field would put them too early. It never chooses their exercises, because it looks for the muscles of the group.
LAST: dict[str, list[str]] = {"legs": ["calves"], "heavy_legs": ["calves"]}


def pick(key: str, name: str) -> Pick:
    """An exercise as this group has it. Heavy lifting is not for someone new, also not on a machine."""
    return PICKS[name]._replace(reps=HEAVY_REPS, simple=False) if key == "heavy_legs" else PICKS[name]


def groups(ids: dict[str, int]) -> list[dict]:
    """The groups for the app, with the ids of the built-in exercises by slug. One that isn't in the database yet is left out."""
    out = []
    for key, name, muscles, names in GROUPS:
        picks, timed = ([{"exercise_id": ids[slugify(n)], **pick(key, n)._asdict()} for n in names if slugify(n) in ids and (n in TIMED) is t] for t in (False, True))
        out.append({"key": key, "name": name, "muscles": muscles, "last": LAST.get(key, []), "picks": picks, "timed": timed})  # apart: older apps would say 30 reps
    return out

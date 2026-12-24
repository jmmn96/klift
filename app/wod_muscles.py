"""The muscles each built-in WOD works most (ADR 0048).

Nobody has measured the muscles over a whole WOD, so they follow from its movements, whose muscles are in app/muscles.py.
Every movement counts the same: a WOD has few reps of what is heavy and many of what is light. A movement that comes back is
listed once. tests/test_catalogue.py checks this list against the text of each WOD.
"""
from __future__ import annotations

from .muscles import EXERCISE_MUSCLES, M, m

# Movements of WODs that are no exercise in the catalogue.
# Running: the quads carry and brake, the calves push off (Hamner, Seth and Delp 2010; Hamner and Delp 2013).
# Rowing: the legs drive, then the back pulls (EMG on the rowing machine).
MOVES: dict[str, M] = {
    **EXERCISE_MUSCLES,
    "Run": m("quads calves", "glutes hamstrings"),
    "Row": m("quads glutes lats", "hamstrings lower_back upper_back biceps forearms"),
    "Overhead walk": m("front_delts triceps traps", "side_delts upper_back abs obliques"),
    "Burpee pull-up": m("chest quads lats", "triceps glutes front_delts upper_back biceps abs forearms"),
    "Jumping jack": m("calves", "side_delts quads"),
    "Handstand": m("front_delts triceps", "side_delts traps abs"),
}

# "Pull-ups" in a WOD are kipping ones and "kettlebell swings" go overhead, unless the text says otherwise.
_KIP, _SWING, _HSPU = "Kipping pull-up", "Kettlebell swing (American)", "Handstand push-up"

WOD_MOVES: dict[str, list[str]] = {
    # --- The Girls
    "Fran": ["Thruster", _KIP],
    "Grace": ["Clean & jerk"],
    "Isabel": ["Snatch"],
    "Diane": ["Deadlift", _HSPU],
    "Elizabeth": ["Clean", "Ring dip"],
    "Amanda": ["Ring muscle-up", "Snatch"],
    "Helen": ["Run", _SWING, _KIP],
    "Karen": ["Wall ball"],
    "Jackie": ["Row", "Thruster", _KIP],
    "Annie": ["Double-under", "Sit-up"],
    "Nancy": ["Run", "Overhead squat"],
    "Kelly": ["Run", "Box jump", "Wall ball"],
    "Angie": [_KIP, "Push-up", "Sit-up", "Air squat"],
    "Cindy": [_KIP, "Push-up", "Air squat"],
    "Mary": [_HSPU, "Pistol squat", _KIP],
    "Chelsea": [_KIP, "Push-up", "Air squat"],
    "Barbara": [_KIP, "Push-up", "Sit-up", "Air squat"],
    "Barbara Ann": [_HSPU, "Deadlift", "Sit-up", "Double-under"],
    "Candy": [_KIP, "Push-up", "Air squat"],
    "Maggie": [_HSPU, _KIP, "Pistol squat"],
    "Eva": ["Run", _SWING, _KIP],
    "Linda": ["Deadlift", "Bench press", "Clean"],
    "Lynne": ["Bench press", _KIP],
    "Lane": ["Hang power snatch", _HSPU],
    "Lyla": ["Ring muscle-up", "Clean & jerk"],
    "Nicole": ["Run", _KIP],
    "Gwen": ["Clean & jerk"],
    "Hope": ["Burpee", "Power snatch", "Box jump", "Thruster", "Chest-to-bar pull-up"],
    "Marguerita": ["Burpee", "Push-up", "Jumping jack", "Sit-up", "Handstand"],
    "Andi": ["Hang power snatch", "Push press", "Sumo deadlift high pull", "Front squat"],
    "Ellen": ["Burpee", "DB snatch", "DB thruster"],
    "Grettel": ["Clean & jerk", "Bar-facing burpee"],
    "Ingrid": ["Snatch", "Bar-facing burpee"],
    "Nasty Girls": ["Air squat", "Ring muscle-up", "Hang power clean"],
    "Nasty Girls V2": ["Pistol squat", "Ring muscle-up", "Hang power clean"],
    "Heavy Grace": ["Clean & jerk"],
    "Power Amanda": ["Ring muscle-up", "Power snatch"],
    "Strict Elizabeth": ["Clean", "Ring dip"],
    "Freestyle Diane": ["Deadlift", _HSPU],
    "GHD Annie": ["Double-under", "GHD sit-up"],
    "Ladder Nancy": ["Run", "Overhead squat"],
    "Partner Kelly": ["Run", "Box jump", "Wall ball"],
    "Time Priority Angie": [_KIP, "Push-up", "Sit-up", "Air squat"],
    # --- Heroes
    "Murph": ["Run", _KIP, "Push-up", "Air squat"],
    "DT": ["Deadlift", "Hang power clean", "Push jerk"],
    "JT": [_HSPU, "Ring dip", "Push-up"],
    "Michael": ["Run", "Back extension", "Sit-up"],
    "Daniel": [_KIP, "Run", "Thruster"],
    "Josh": ["Overhead squat", _KIP],
    "Jason": ["Air squat", "Ring muscle-up"],
    "Badger": ["Clean", _KIP, "Run"],
    "Nate": ["Ring muscle-up", _HSPU, _SWING],
    "Randy": ["Power snatch"],
    "Tommy V": ["Thruster", "Rope climb"],
    "Griff": ["Run"],
    "Ryan": ["Ring muscle-up", "Burpee"],
    "Erin": ["Split clean", _KIP],
    "Danny": ["Box jump", "Push press", _KIP],
    "Hansen": [_SWING, "Burpee", "GHD sit-up"],
    "Tyler": ["Ring muscle-up", "Sumo deadlift high pull"],
    "Lumberjack 20": ["Run", "Deadlift", _SWING, "Overhead squat", "Burpee", "Chest-to-bar pull-up", "Box jump", "Clean"],
    "Garrett": ["Air squat", _HSPU, "Pull-up"],
    "McGhee": ["Deadlift", "Push-up", "Box jump"],
    "Paul": ["Double-under", "Knees-to-elbows", "Overhead walk"],
    "Jerry": ["Run", "Row"],
    "Nutts": [_HSPU, "Deadlift", "Box jump", _KIP, "Wall ball", "Double-under", "Run"],
    "Arnie": ["Turkish get-up", _SWING, "Overhead squat"],
    "The Seven": [_HSPU, "Thruster", "Knees-to-elbows", "Deadlift", "Burpee", _SWING, _KIP],
    "RJ": ["Run", "Rope climb", "Push-up"],
    "Luce": ["Run", "Ring muscle-up", "Air squat"],
    "Johnson": ["Deadlift", "Ring muscle-up", "Clean"],
    "Roy": ["Deadlift", "Box jump", _KIP],
    "Coe": ["Thruster", "Push-up"],
    "Severin": ["Pull-up", "Push-up", "Run"],
    "Helton": ["Run", "Clean", "Burpee"],
    "Jack": ["Push press", _SWING, "Box jump"],
    "Forrest": ["Pull-up", "Toes-to-bar", "Burpee", "Run"],
    "Bulger": ["Run", "Chest-to-bar pull-up", "Front squat", _HSPU],
    "Blake": ["Overhead walking lunge", "Box jump", "Wall ball", _HSPU],
    "Thompson": ["Rope climb", "Back squat", "Farmer carry"],
    "Whitten": [_SWING, "Box jump", "Run", "Burpee", "Wall ball"],
    "Bull": ["Double-under", "Overhead squat", _KIP, "Run"],
    "Rankel": ["Deadlift", "Burpee pull-up", _SWING, "Run"],
    "Holbrook": ["Thruster", _KIP, "Run"],
    "Wittman": [_SWING, "Power clean", "Box jump"],
    "Hammer": ["Power clean", "Front squat", "Push jerk", _KIP],
    "Wilmot": ["Air squat", "Ring dip"],
    "Morrison": ["Wall ball", "Box jump", _SWING],
    "Manion": ["Run", "Back squat"],
    "Bradley": ["Run", _KIP, "Burpee"],
    "Bradshaw": [_HSPU, "Deadlift", _KIP, "Double-under"],
    "White": ["Rope climb", "Toes-to-bar", "Overhead walking lunge", "Run"],
    "Brian": ["Rope climb", "Back squat"],
    "Loredo": ["Air squat", "Push-up", "Walking lunge", "Run"],
    "Holleyman": ["Wall ball", _HSPU, "Power clean"],
    "Clovis": ["Run", "Burpee pull-up"],
    "Hotshots 19": ["Air squat", "Power clean", "Pull-up", "Run"],
    "Glen": ["Clean & jerk", "Run", "Rope climb", "Burpee"],
    "Abbate": ["Run", "Clean & jerk"],
    "Zeus": ["Wall ball", "Sumo deadlift high pull", "Box jump", "Push press", "Row", "Push-up", "Back squat"],
    "Maupin": ["Run", "Push-up", "Sit-up", "Air squat"],
    "Sean": ["Chest-to-bar pull-up", "Front squat"],
    # --- Benchmarks
    "Fight Gone Bad": ["Wall ball", "Sumo deadlift high pull", "Box jump", "Push press", "Row"],
}


def muscles_of(moves: list[str]) -> M:
    """A movement gives 1 to the muscles that drive it and a half to those that help. Primary: drives a movement, and has 1 for
    every four movements. Secondary: has a half for every four. Less is not what the WOD works most. Most worked first."""
    half: dict[str, int] = {}   # in halves, so there is nothing to round
    drives: set[str] = set()
    for move in moves:
        primary, secondary = MOVES[move]
        drives.update(primary)
        for keys, points in ((primary, 2), (secondary, 1)):
            for key in keys:
                half[key] = half.get(key, 0) + points
    ranked = sorted(half, key=lambda k: -half[k])
    n = 2 * len(moves)
    first = [k for k in ranked if k in drives and 4 * half[k] >= n]
    return first, [k for k in ranked if k not in first and 8 * half[k] >= n]


WOD_MUSCLES: dict[str, M] = {name: muscles_of(moves) for name, moves in WOD_MOVES.items()}

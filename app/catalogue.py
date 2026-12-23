"""Built-in exercise catalogue and benchmark WODs.

Seeded (upserted by slug) on every `python -m app.migrate`, so edits here reach the
database on the next deploy. Never delete an entry that may have history: rename it.

Conventions: dumbbell weight is per hand, kettlebell weight is per bell.
"""
from __future__ import annotations

import unicodedata

from .muscles import EXERCISE_MUSCLES

B, D, K, BW, M, C, MB = "barbell", "dumbbell", "kettlebell", "bodyweight", "machine", "cable", "medicine_ball"


def slugify(name: str) -> str:
    """Letters and digits of any script, so that Жим and Тяга are two exercises. Empty when a name has none."""
    s = unicodedata.normalize("NFC", name).lower().replace("&", " and ")
    # L, M and N: letters, the marks that belong to them (Hindi, Thai) and digits
    return "-".join("".join(c if unicodedata.category(c)[0] in "LMN" else " " for c in s).split())


# (name, category, equipment, unilateral, aliases)
_E: list[tuple[str, str, str, bool, list[str]]] = [
    # --- Snatch ---------------------------------------------------------------
    ("Snatch", "Snatch", B, False, ["squat snatch", "full snatch"]),
    ("Power snatch", "Snatch", B, False, []),
    ("Muscle snatch", "Snatch", B, False, []),
    ("Split snatch", "Snatch", B, False, []),
    ("Hang snatch", "Snatch", B, False, ["hang squat snatch", "hang snatch above knee"]),
    ("Hang snatch (knee)", "Snatch", B, False, []),
    ("Hang snatch (below knee)", "Snatch", B, False, []),
    ("High-hang snatch", "Snatch", B, False, ["hip snatch", "pocket snatch", "power position snatch"]),
    ("Hang power snatch", "Snatch", B, False, ["HPS"]),
    ("Hang power snatch (below knee)", "Snatch", B, False, []),
    ("High-hang power snatch", "Snatch", B, False, ["hip power snatch"]),
    ("Block snatch (above knee)", "Snatch", B, False, ["snatch from blocks"]),
    ("Block snatch (below knee)", "Snatch", B, False, []),
    ("Block power snatch", "Snatch", B, False, []),
    ("Pause snatch (at knee)", "Snatch", B, False, ["paused snatch"]),
    ("Deficit snatch", "Snatch", B, False, []),
    ("No-feet snatch", "Snatch", B, False, ["no-jump snatch"]),
    ("Tall snatch", "Snatch", B, False, []),
    ("Drop snatch", "Snatch", B, False, ["snatch drop"]),
    ("Snatch balance", "Snatch", B, False, []),
    ("Heaving snatch balance", "Snatch", B, False, []),
    ("Pressing snatch balance", "Snatch", B, False, []),
    ("Sots press", "Snatch", B, False, []),
    ("Snatch-grip push press", "Snatch", B, False, ["snatch push press"]),
    ("Snatch-grip behind-the-neck press", "Snatch", B, False, ["BTN snatch press"]),
    # --- Clean ----------------------------------------------------------------
    ("Clean", "Clean", B, False, ["squat clean", "full clean"]),
    ("Power clean", "Clean", B, False, []),
    ("Muscle clean", "Clean", B, False, []),
    ("Split clean", "Clean", B, False, []),
    ("Hang clean", "Clean", B, False, ["hang squat clean", "hang clean above knee"]),
    ("Hang clean (knee)", "Clean", B, False, []),
    ("Hang clean (below knee)", "Clean", B, False, []),
    ("High-hang clean", "Clean", B, False, ["hip clean", "pocket clean", "power position clean"]),
    ("Hang power clean", "Clean", B, False, ["HPC"]),
    ("Hang power clean (below knee)", "Clean", B, False, []),
    ("High-hang power clean", "Clean", B, False, ["hip power clean"]),
    ("Block clean (above knee)", "Clean", B, False, ["clean from blocks"]),
    ("Block clean (below knee)", "Clean", B, False, []),
    ("Block power clean", "Clean", B, False, []),
    ("Pause clean (at knee)", "Clean", B, False, ["paused clean"]),
    ("Deficit clean", "Clean", B, False, []),
    ("Tall clean", "Clean", B, False, []),
    ("Cluster", "Clean", B, False, ["squat clean thruster"]),
    # --- Clean & jerk -----------------------------------------------------------
    ("Clean & jerk", "Clean & jerk", B, False, ["C&J", "clean and jerk", "clean and split jerk"]),
    ("Power clean & jerk", "Clean & jerk", B, False, ["power clean and jerk"]),
    ("Clean & push jerk", "Clean & jerk", B, False, []),
    ("Hang clean & jerk", "Clean & jerk", B, False, []),
    ("Clean + front squat + jerk", "Clean & jerk", B, False, ["clean front squat jerk complex"]),
    # --- Jerk & overhead ----------------------------------------------------------
    ("Split jerk", "Jerk", B, False, ["jerk"]),
    ("Push jerk", "Jerk", B, False, []),
    ("Power jerk", "Jerk", B, False, []),
    ("Squat jerk", "Jerk", B, False, []),
    ("Behind-the-neck split jerk", "Jerk", B, False, ["BTN jerk", "BTN split jerk"]),
    ("Behind-the-neck push jerk", "Jerk", B, False, ["BTN push jerk"]),
    ("Behind-the-neck power jerk", "Jerk", B, False, ["BTN power jerk"]),
    ("Jerk from blocks", "Jerk", B, False, ["jerk from rack", "rack jerk"]),
    ("Pause jerk (in dip)", "Jerk", B, False, ["paused jerk"]),
    ("Jerk balance", "Jerk", B, False, []),
    ("Jerk dip squat", "Jerk", B, False, ["jerk dip"]),
    ("Jerk drive", "Jerk", B, False, []),
    ("Jerk recovery", "Jerk", B, False, ["jerk support", "overhead support"]),
    ("Push press", "Jerk", B, False, []),
    ("Behind-the-neck push press", "Jerk", B, False, ["BTN push press"]),
    ("Strict press", "Jerk", B, False, ["military press", "overhead press", "OHP", "shoulder press"]),
    ("Behind-the-neck press", "Jerk", B, False, ["BTN press"]),
    # --- Pulls ------------------------------------------------------------------
    ("Snatch pull", "Pull", B, False, []),
    ("Snatch high pull", "Pull", B, False, []),
    ("Snatch deadlift", "Pull", B, False, ["snatch-grip deadlift"]),
    ("Halting snatch deadlift", "Pull", B, False, []),
    ("Deficit snatch pull", "Pull", B, False, []),
    ("Snatch-grip RDL", "Pull", B, False, ["snatch-grip romanian deadlift"]),
    ("Clean pull", "Pull", B, False, []),
    ("Clean high pull", "Pull", B, False, []),
    ("Clean deadlift", "Pull", B, False, []),
    ("Halting clean deadlift", "Pull", B, False, []),
    ("Deficit clean pull", "Pull", B, False, []),
    ("Sumo deadlift high pull", "Pull", B, False, ["SDHP"]),
    # --- Squat ------------------------------------------------------------------
    ("Back squat", "Squat", B, False, ["high-bar squat", "squat"]),
    ("Low-bar back squat", "Squat", B, False, []),
    ("Front squat", "Squat", B, False, []),
    ("Overhead squat", "Squat", B, False, ["OHS"]),
    ("Pause back squat", "Squat", B, False, []),
    ("Pause front squat", "Squat", B, False, []),
    ("Pause overhead squat", "Squat", B, False, []),
    ("Tempo back squat", "Squat", B, False, []),
    ("Tempo front squat", "Squat", B, False, []),
    ("Box squat", "Squat", B, False, []),
    ("Zercher squat", "Squat", B, False, []),
    ("Safety bar squat", "Squat", B, False, ["SSB squat"]),
    ("Thruster", "Squat", B, False, ["barbell thruster"]),
    ("Goblet squat", "Squat", K, False, []),
    ("Air squat", "Squat", BW, False, ["bodyweight squat"]),
    ("Pistol squat", "Squat", BW, True, ["pistol", "single-leg squat"]),
    ("Wall ball", "Squat", MB, False, ["wall-ball shot", "wallball"]),
    # --- Deadlift & hinge ----------------------------------------------------------
    ("Deadlift", "Deadlift & hinge", B, False, ["conventional deadlift"]),
    ("Sumo deadlift", "Deadlift & hinge", B, False, []),
    ("Romanian deadlift", "Deadlift & hinge", B, False, ["RDL"]),
    ("Stiff-leg deadlift", "Deadlift & hinge", B, False, []),
    ("Deficit deadlift", "Deadlift & hinge", B, False, []),
    ("Trap bar deadlift", "Deadlift & hinge", B, False, ["hex bar deadlift"]),
    ("Good morning", "Deadlift & hinge", B, False, []),
    ("Hip thrust", "Deadlift & hinge", B, False, []),
    ("DB Romanian deadlift", "Deadlift & hinge", D, False, ["DB RDL"]),
    ("Single-leg RDL", "Deadlift & hinge", D, True, ["single-leg romanian deadlift"]),
    ("Back extension", "Deadlift & hinge", BW, False, ["hyperextension"]),
    # --- Single leg & rehab ------------------------------------------------------
    ("Barbell reverse lunge", "Single leg", B, True, []),
    ("Front rack lunge", "Single leg", B, True, []),
    ("Barbell split squat", "Single leg", B, True, []),
    ("Bulgarian split squat", "Single leg", D, True, ["rear-foot elevated split squat", "RFESS"]),
    ("Reverse lunge", "Single leg", D, True, []),
    ("Walking lunge", "Single leg", D, True, []),
    ("Overhead walking lunge", "Single leg", B, True, []),
    ("Step-up", "Single leg", D, True, ["box step-up"]),
    ("KB reverse lunge with knee drive", "Single leg", K, True, ["reverse lunge knee drive"]),
    ("Reverse lunge with knee drive and side bend", "Single leg", K, True, []),
    ("Fire hydrant", "Single leg", BW, True, []),
    ("Clamshell", "Single leg", BW, True, []),
    ("Glute bridge", "Single leg", BW, False, []),
    ("Single-leg glute bridge", "Single leg", BW, True, []),
    # --- Press & push ------------------------------------------------------------
    ("Bench press", "Press", B, False, []),
    ("Close-grip bench press", "Press", B, False, ["CGBP"]),
    ("Incline bench press", "Press", B, False, []),
    ("Floor press", "Press", B, False, []),
    ("DB bench press", "Press", D, False, ["dumbbell bench press"]),
    ("Incline DB press", "Press", D, False, ["incline dumbbell press"]),
    ("Close-grip DB floor press", "Press", D, False, []),
    ("DB shoulder press", "Press", D, False, ["dumbbell shoulder press", "seated DB press"]),
    ("Single-arm DB press", "Press", D, True, []),
    ("Arnold press", "Press", D, False, []),
    ("Push-up", "Press", BW, False, ["press-up"]),
    ("Close-grip push-up", "Press", BW, False, ["diamond push-up"]),
    ("Handstand push-up", "Press", BW, False, ["HSPU", "kipping handstand push-up"]),
    ("Strict handstand push-up", "Press", BW, False, ["strict HSPU"]),
    ("Dip", "Press", BW, False, ["bar dip"]),
    ("Ring dip", "Press", BW, False, []),
    ("Machine chest press", "Press", M, False, ["chest press machine"]),
    ("Iso-lateral chest press", "Press", M, False, ["iso-lateral bench press"]),
    ("Iso-lateral incline chest press", "Press", M, False, ["iso-lateral incline press"]),
    # --- Pull & back -------------------------------------------------------------
    ("Pull-up", "Pull-up & back", BW, False, ["strict pull-up"]),
    ("Kipping pull-up", "Pull-up & back", BW, False, []),
    ("Butterfly pull-up", "Pull-up & back", BW, False, []),
    ("Chest-to-bar pull-up", "Pull-up & back", BW, False, ["C2B", "CTB"]),
    ("Weighted pull-up", "Pull-up & back", BW, False, []),
    ("Chin-up", "Pull-up & back", BW, False, []),
    ("Bar muscle-up", "Pull-up & back", BW, False, ["BMU"]),
    ("Ring muscle-up", "Pull-up & back", BW, False, ["muscle-up", "RMU"]),
    ("Rope climb", "Pull-up & back", BW, False, []),
    ("Ring row", "Pull-up & back", BW, False, []),
    ("Barbell row", "Pull-up & back", B, False, ["bent-over row"]),
    ("Pendlay row", "Pull-up & back", B, False, []),
    ("Single-arm DB row", "Pull-up & back", D, True, ["one-arm dumbbell row"]),
    ("Lat pulldown", "Pull-up & back", M, False, []),
    ("Single-arm lat pulldown", "Pull-up & back", C, True, ["one-arm lat pulldown"]),
    ("Seated cable row", "Pull-up & back", C, False, []),
    ("Face pull", "Pull-up & back", C, False, []),
    # --- Arms & shoulders ------------------------------------------------------
    ("DB curl", "Arms & shoulders", D, True, ["dumbbell curl", "bicep curl", "alternating curl"]),
    ("Hammer curl", "Arms & shoulders", D, True, []),
    ("Concentration curl", "Arms & shoulders", D, True, []),
    ("Incline DB curl", "Arms & shoulders", D, True, ["incline dumbbell curl"]),
    ("EZ-bar curl", "Arms & shoulders", B, False, []),
    ("Barbell curl", "Arms & shoulders", B, False, []),
    ("Reverse curl", "Arms & shoulders", B, False, []),
    ("Cable curl", "Arms & shoulders", C, True, []),
    ("DB preacher curl", "Arms & shoulders", D, True, ["dumbbell preacher curl"]),
    ("Machine preacher curl", "Arms & shoulders", M, False, []),
    ("Machine curl", "Arms & shoulders", M, False, ["machine bicep curl"]),
    ("Cross-body hammer curl", "Arms & shoulders", D, True, []),
    ("Behind-the-back cable curl", "Arms & shoulders", C, True, ["bayesian curl"]),
    ("1-arm overhead triceps extension", "Arms & shoulders", D, True,
     ["single arm tricep extension", "single-arm triceps extension", "single-arm DB overhead triceps extension",
      "one-arm overhead extension"]),
    ("DB overhead triceps extension", "Arms & shoulders", D, False, ["two-hand overhead extension"]),
    ("DB skull crusher", "Arms & shoulders", D, False, ["lying triceps extension"]),
    ("EZ-bar skull crusher", "Arms & shoulders", B, False, []),
    ("Triceps pushdown", "Arms & shoulders", C, False, ["tricep pushdown"]),
    ("Single-arm triceps pushdown", "Arms & shoulders", C, True, ["one-arm pushdown", "single arm tricep pushdown"]),
    ("Cable overhead triceps extension", "Arms & shoulders", C, False,
     ["cable triceps extension", "overhead cable extension"]),
    ("Machine triceps extension", "Arms & shoulders", M, False, []),
    ("DB kickback", "Arms & shoulders", D, True, ["triceps kickback"]),
    ("DB lateral raise", "Arms & shoulders", D, False, ["lateral raise", "side raise"]),
    ("Cable lateral raise", "Arms & shoulders", C, True, []),
    ("DB front raise", "Arms & shoulders", D, False, []),
    ("Rear delt fly", "Arms & shoulders", D, False, ["reverse fly"]),
    ("DB shrug", "Arms & shoulders", D, False, ["dumbbell shrug", "shrug"]),
    # --- Kettlebell & dumbbell (CrossFit) ---------------------------------------
    ("Kettlebell swing (Russian)", "KB & DB conditioning", K, False, ["russian swing"]),
    ("Kettlebell swing (American)", "KB & DB conditioning", K, False, ["american swing", "KBS"]),
    ("Kettlebell snatch", "KB & DB conditioning", K, True, []),
    ("Kettlebell clean", "KB & DB conditioning", K, True, []),
    ("Turkish get-up", "KB & DB conditioning", K, True, ["TGU"]),
    ("DB snatch", "KB & DB conditioning", D, True, ["dumbbell snatch"]),
    ("DB hang clean & jerk", "KB & DB conditioning", D, True, ["dumbbell clean and jerk"]),
    ("DB thruster", "KB & DB conditioning", D, False, []),
    ("Devil press", "KB & DB conditioning", D, False, []),
    ("Farmer carry", "KB & DB conditioning", D, False, ["farmers walk"]),
    # --- Gymnastics & core -------------------------------------------------------
    ("Toes-to-bar", "Gymnastics & core", BW, False, ["T2B", "TTB"]),
    ("Knees-to-elbows", "Gymnastics & core", BW, False, ["K2E"]),
    ("GHD sit-up", "Gymnastics & core", BW, False, []),
    ("Sit-up", "Gymnastics & core", BW, False, ["abmat sit-up"]),
    ("Hollow rock", "Gymnastics & core", BW, False, []),
    ("Burpee", "Gymnastics & core", BW, False, []),
    ("Bar-facing burpee", "Gymnastics & core", BW, False, []),
    ("Box jump", "Gymnastics & core", BW, False, []),
    ("Box jump-over", "Gymnastics & core", BW, False, []),
    ("Double-under", "Gymnastics & core", BW, False, ["DU"]),
    ("Wall walk", "Gymnastics & core", BW, False, []),
]

_missing = [n for n, *_ in _E if n not in EXERCISE_MUSCLES]
if _missing:  # every built-in exercise needs its muscles (ADR 0014)
    raise RuntimeError(f"no muscles in app/muscles.py for: {_missing}")

EXERCISES = [
    {"slug": slugify(n), "name": n, "category": c, "equipment": e, "unilateral": u, "aliases": a,
     "primary_muscles": EXERCISE_MUSCLES[n][0], "secondary_muscles": EXERCISE_MUSCLES[n][1]}
    for n, c, e, u, a in _E
]

# Men's Rx loads, converted to kg. Scale in the app with the "scaled" flag.
_W: list[tuple[str, str, str, str, int | None]] = [
    ("Fran", "girl", "time", "21-15-9 reps for time:\nThrusters, 43 kg (95 lb)\nPull-ups", None),
    ("Grace", "girl", "time", "30 clean & jerks for time, 61 kg (135 lb)", None),
    ("Isabel", "girl", "time", "30 snatches for time, 61 kg (135 lb)", None),
    ("Diane", "girl", "time", "21-15-9 reps for time:\nDeadlifts, 102 kg (225 lb)\nHandstand push-ups", None),
    ("Elizabeth", "girl", "time", "21-15-9 reps for time:\nSquat cleans, 61 kg (135 lb)\nRing dips", None),
    ("Amanda", "girl", "time", "9-7-5 reps for time:\nRing muscle-ups\nSquat snatches, 61 kg (135 lb)", None),
    ("Helen", "girl", "time",
     "3 rounds for time:\n400 m run\n21 kettlebell swings, 24 kg (1.5 pood)\n12 pull-ups", None),
    ("Karen", "girl", "time", "150 wall-ball shots for time\n9 kg (20 lb) ball to a 3 m (10 ft) target", None),
    ("Jackie", "girl", "time", "For time:\n1,000 m row\n50 thrusters, 20 kg (45 lb)\n30 pull-ups", None),
    ("Annie", "girl", "time", "50-40-30-20-10 reps for time:\nDouble-unders\nSit-ups", None),
    ("Nancy", "girl", "time", "5 rounds for time:\n400 m run\n15 overhead squats, 43 kg (95 lb)", None),
    ("Kelly", "girl", "time",
     "5 rounds for time:\n400 m run\n30 box jumps, 61 cm (24 in)\n30 wall-ball shots, 9 kg (20 lb)", None),
    ("Angie", "girl", "time", "For time:\n100 pull-ups\n100 push-ups\n100 sit-ups\n100 air squats", None),
    ("Cindy", "girl", "rounds_reps", "AMRAP in 20 minutes:\n5 pull-ups\n10 push-ups\n15 air squats", 1200),
    ("Mary", "girl", "rounds_reps",
     "AMRAP in 20 minutes:\n5 handstand push-ups\n10 alternating pistols\n15 pull-ups", 1200),
    ("Murph", "hero", "time",
     "For time, with a 9 kg (20 lb) vest:\n1 mile (1.6 km) run\n100 pull-ups\n200 push-ups\n300 air squats\n"
     "1 mile (1.6 km) run\nPartition the pull-ups, push-ups and squats as needed.", None),
    ("DT", "hero", "time",
     "5 rounds for time, 70 kg (155 lb):\n12 deadlifts\n9 hang power cleans\n6 push jerks", None),
    ("Fight Gone Bad", "benchmark", "reps",
     "3 rounds, 1 minute at each station, 1 minute rest between rounds:\nWall-ball shots, 9 kg (20 lb)\n"
     "Sumo deadlift high pulls, 34 kg (75 lb)\nBox jumps, 51 cm (20 in)\nPush presses, 34 kg (75 lb)\n"
     "Row (calories)\nScore: total reps and calories.", None),
]

WODS = [
    {"slug": slugify(n), "name": n, "category": cat, "score_type": st, "description": d, "time_cap_s": cap}
    for n, cat, st, d, cap in _W
]

"""Muscle groups and the muscles each built-in exercise works (ADR 0014).

Keys are part of the API: add new ones, never rename or remove one.
Primary = the muscles that limit or drive the lift. Secondary = the ones that clearly
work too (stabilise, assist, hold the bar). Muscle work is counted in working sets:
primary +1 per set, secondary +0.5.
"""
from __future__ import annotations

# (key, label, view on the diagram)
MUSCLES: list[tuple[str, str, str]] = [
    ("chest", "Chest", "front"),
    ("front_delts", "Front delts", "front"),
    ("side_delts", "Side delts", "front"),
    ("rear_delts", "Rear delts", "back"),
    ("traps", "Traps", "back"),
    ("lats", "Lats", "back"),
    ("upper_back", "Upper back", "back"),
    ("lower_back", "Lower back", "back"),
    ("biceps", "Biceps", "front"),
    ("triceps", "Triceps", "back"),
    ("forearms", "Forearms", "front"),
    ("abs", "Abs", "front"),
    ("obliques", "Obliques", "front"),
    ("glutes", "Glutes", "back"),
    ("quads", "Quads", "front"),
    ("hamstrings", "Hamstrings", "back"),
    ("adductors", "Adductors", "front"),
    ("calves", "Calves", "back"),
]
MUSCLE_KEYS: tuple[str, ...] = tuple(k for k, _, _ in MUSCLES)

LEGS = frozenset({"glutes", "quads", "hamstrings", "adductors", "calves"})

M = tuple[list[str], list[str]]  # (primary, secondary)


def m(primary: str, secondary: str = "") -> M:
    return primary.split(), secondary.split()


# --- shared patterns -------------------------------------------------------------
SNATCH = m("quads glutes traps", "hamstrings lower_back upper_back front_delts triceps abs")
POWER_SNATCH = m("quads glutes hamstrings traps", "lower_back upper_back front_delts triceps abs")
CLEAN = m("quads glutes traps", "hamstrings lower_back upper_back abs forearms")
POWER_CLEAN = m("quads glutes hamstrings traps", "lower_back upper_back abs forearms")
CLEAN_JERK = m("quads glutes traps front_delts", "hamstrings triceps lower_back upper_back abs forearms")
POWER_CLEAN_JERK = m("quads glutes hamstrings traps front_delts", "triceps lower_back upper_back abs forearms")
JERK = m("quads front_delts triceps", "glutes side_delts traps abs calves")
PUSH_PRESS = m("front_delts triceps", "side_delts quads glutes traps abs")
STRICT_PRESS = m("front_delts triceps", "side_delts traps upper_back abs")
BTN_PRESS = m("front_delts side_delts triceps", "traps upper_back rear_delts")
PULL = m("glutes hamstrings traps", "quads lower_back upper_back forearms")
HIGH_PULL = m("glutes hamstrings traps", "quads lower_back upper_back side_delts rear_delts")
LIFT_DEADLIFT = m("quads glutes hamstrings", "lower_back upper_back traps forearms")
HALTING_DEADLIFT = m("quads hamstrings lower_back", "glutes upper_back lats")
BACK_SQUAT = m("quads glutes", "adductors hamstrings lower_back abs")
FRONT_SQUAT = m("quads glutes", "upper_back abs adductors")
OVERHEAD_SQUAT = m("quads glutes", "front_delts triceps traps upper_back abs")
THRUSTER = m("quads glutes front_delts", "triceps abs traps")
DEADLIFT = m("glutes hamstrings lower_back", "quads traps lats forearms upper_back")
RDL = m("hamstrings glutes", "lower_back forearms upper_back")
LUNGE = m("quads glutes", "adductors hamstrings calves")
FRONT_RACK_LUNGE = m("quads glutes", "adductors hamstrings upper_back abs")
BENCH = m("chest triceps", "front_delts")
CLOSE_GRIP = m("triceps chest", "front_delts")
INCLINE = m("chest front_delts", "triceps")
SHOULDER_PRESS = m("front_delts triceps", "side_delts traps upper_back")
HSPU = m("front_delts triceps", "side_delts traps upper_back abs")
PULL_UP = m("lats upper_back", "biceps rear_delts forearms abs")
KIPPING = m("lats", "upper_back biceps abs forearms")
MUSCLE_UP = m("lats triceps chest", "upper_back biceps abs forearms front_delts")
ROW = m("upper_back lats", "biceps rear_delts lower_back forearms")
CURL = m("biceps", "forearms")
TRICEPS = m("triceps")
HANGING_CORE = m("abs", "quads lats forearms obliques")  # quads: rectus femoris is a hip flexor
CORE = m("abs", "obliques")
BURPEE = m("chest quads", "triceps glutes front_delts abs calves")
BOX_JUMP = m("quads glutes", "calves hamstrings")

EXERCISE_MUSCLES: dict[str, M] = {
    # --- Snatch ---------------------------------------------------------------
    "Snatch": SNATCH,
    "Power snatch": POWER_SNATCH,
    "Muscle snatch": m("traps front_delts upper_back", "glutes hamstrings side_delts rear_delts triceps lower_back"),
    "Split snatch": SNATCH,
    "Hang snatch": SNATCH,
    "Hang snatch (knee)": SNATCH,
    "Hang snatch (below knee)": SNATCH,
    "High-hang snatch": SNATCH,
    "Hang power snatch": POWER_SNATCH,
    "Hang power snatch (below knee)": POWER_SNATCH,
    "High-hang power snatch": POWER_SNATCH,
    "Block snatch (above knee)": SNATCH,
    "Block snatch (below knee)": SNATCH,
    "Block power snatch": POWER_SNATCH,
    "Pause snatch (at knee)": SNATCH,
    "Deficit snatch": SNATCH,
    "No-feet snatch": SNATCH,
    "Tall snatch": m("quads traps", "glutes front_delts triceps upper_back abs"),
    "Drop snatch": m("quads glutes", "front_delts triceps traps upper_back abs"),
    "Snatch balance": m("quads glutes", "front_delts triceps traps upper_back abs"),
    "Heaving snatch balance": m("quads glutes", "front_delts triceps traps upper_back abs"),
    "Pressing snatch balance": m("quads front_delts triceps", "glutes traps upper_back abs"),
    "Sots press": m("front_delts triceps quads", "side_delts traps upper_back abs"),
    "Snatch-grip push press": m("front_delts triceps", "side_delts traps quads glutes upper_back"),
    "Snatch-grip behind-the-neck press": BTN_PRESS,
    # --- Clean ----------------------------------------------------------------
    "Clean": CLEAN,
    "Power clean": POWER_CLEAN,
    "Muscle clean": m("traps upper_back", "glutes hamstrings biceps rear_delts lower_back"),
    "Split clean": CLEAN,
    "Hang clean": CLEAN,
    "Hang clean (knee)": CLEAN,
    "Hang clean (below knee)": CLEAN,
    "High-hang clean": CLEAN,
    "Hang power clean": POWER_CLEAN,
    "Hang power clean (below knee)": POWER_CLEAN,
    "High-hang power clean": POWER_CLEAN,
    "Block clean (above knee)": CLEAN,
    "Block clean (below knee)": CLEAN,
    "Block power clean": POWER_CLEAN,
    "Pause clean (at knee)": CLEAN,
    "Deficit clean": CLEAN,
    "Tall clean": m("quads traps", "glutes upper_back abs forearms"),
    "Cluster": m("quads glutes front_delts", "traps triceps hamstrings lower_back abs upper_back"),
    # --- Clean & jerk ---------------------------------------------------------
    "Clean & jerk": CLEAN_JERK,
    "Power clean & jerk": POWER_CLEAN_JERK,
    "Clean & push jerk": CLEAN_JERK,
    "Hang clean & jerk": CLEAN_JERK,
    "Clean + front squat + jerk": CLEAN_JERK,
    # --- Jerk & overhead ------------------------------------------------------
    "Split jerk": JERK,
    "Push jerk": JERK,
    "Power jerk": JERK,
    "Squat jerk": JERK,
    "Behind-the-neck split jerk": JERK,
    "Behind-the-neck push jerk": JERK,
    "Behind-the-neck power jerk": JERK,
    "Jerk from blocks": JERK,
    "Pause jerk (in dip)": JERK,
    "Jerk balance": m("front_delts triceps quads", "glutes traps abs"),
    "Jerk dip squat": m("quads", "glutes abs lower_back"),
    "Jerk drive": m("quads glutes", "calves traps front_delts abs"),
    "Jerk recovery": m("front_delts triceps abs", "quads traps upper_back"),
    "Push press": PUSH_PRESS,
    "Behind-the-neck push press": PUSH_PRESS,
    "Strict press": STRICT_PRESS,
    "Behind-the-neck press": BTN_PRESS,
    # --- Pulls ----------------------------------------------------------------
    "Snatch pull": PULL,
    "Snatch high pull": HIGH_PULL,
    "Snatch deadlift": LIFT_DEADLIFT,
    "Halting snatch deadlift": HALTING_DEADLIFT,
    "Deficit snatch pull": PULL,
    "Snatch-grip RDL": m("hamstrings glutes", "lower_back upper_back traps forearms"),
    "Clean pull": PULL,
    "Clean high pull": HIGH_PULL,
    "Clean deadlift": LIFT_DEADLIFT,
    "Halting clean deadlift": HALTING_DEADLIFT,
    "Deficit clean pull": PULL,
    "Sumo deadlift high pull": m("glutes traps hamstrings", "quads adductors side_delts upper_back lower_back"),
    # --- Squat ----------------------------------------------------------------
    "Back squat": BACK_SQUAT,
    "Low-bar back squat": m("glutes quads", "hamstrings adductors lower_back abs"),
    "Front squat": FRONT_SQUAT,
    "Overhead squat": OVERHEAD_SQUAT,
    "Pause back squat": BACK_SQUAT,
    "Pause front squat": FRONT_SQUAT,
    "Pause overhead squat": OVERHEAD_SQUAT,
    "Tempo back squat": BACK_SQUAT,
    "Tempo front squat": FRONT_SQUAT,
    "Box squat": m("glutes quads", "hamstrings adductors lower_back"),
    "Zercher squat": m("quads glutes", "upper_back abs biceps adductors"),
    "Safety bar squat": m("quads glutes", "upper_back adductors lower_back abs"),
    "Thruster": THRUSTER,
    "Goblet squat": m("quads glutes", "abs upper_back adductors"),
    "Air squat": m("quads glutes", "hamstrings adductors"),
    "Pistol squat": m("quads glutes", "adductors abs calves"),
    "Wall ball": m("quads glutes front_delts", "triceps abs"),
    # --- Deadlift & hinge -----------------------------------------------------
    "Deadlift": DEADLIFT,
    "Sumo deadlift": m("glutes quads adductors", "hamstrings lower_back traps forearms"),
    "Romanian deadlift": RDL,
    "Stiff-leg deadlift": RDL,
    "Deficit deadlift": DEADLIFT,
    "Trap bar deadlift": m("quads glutes", "hamstrings lower_back traps forearms"),
    "Good morning": m("hamstrings lower_back", "glutes upper_back"),
    "Hip thrust": m("glutes", "hamstrings quads"),
    "DB Romanian deadlift": RDL,
    "Single-leg RDL": m("hamstrings glutes", "lower_back abs forearms"),
    "Back extension": m("lower_back glutes", "hamstrings"),
    # --- Single leg & rehab ---------------------------------------------------
    "Barbell reverse lunge": LUNGE,
    "Front rack lunge": FRONT_RACK_LUNGE,
    "Barbell split squat": LUNGE,
    "Bulgarian split squat": m("quads glutes", "adductors hamstrings"),
    "Reverse lunge": LUNGE,
    "Walking lunge": LUNGE,
    "Overhead walking lunge": m("quads glutes", "front_delts triceps abs traps"),
    "Step-up": m("quads glutes", "hamstrings calves"),
    "KB reverse lunge with knee drive": m("quads glutes", "abs hamstrings calves"),
    "Reverse lunge with knee drive and side bend": m("quads glutes obliques", "abs hamstrings"),
    "Fire hydrant": m("glutes", "abs"),
    "Clamshell": m("glutes"),
    "Glute bridge": m("glutes", "hamstrings"),
    "Single-leg glute bridge": m("glutes", "hamstrings"),
    # --- Leg machines ---------------------------------------------------------
    "Leg press": m("quads glutes", "hamstrings adductors"),
    "Leg extension": m("quads"),
    "Leg curl": m("hamstrings", "calves"),
    "Calf raise": m("calves"),
    # --- Press & push ---------------------------------------------------------
    "Bench press": BENCH,
    "Close-grip bench press": CLOSE_GRIP,
    "Incline bench press": INCLINE,
    "Floor press": BENCH,
    "DB bench press": BENCH,
    "Incline DB press": INCLINE,
    "Close-grip DB floor press": CLOSE_GRIP,
    "DB shoulder press": SHOULDER_PRESS,
    "Single-arm DB press": m("front_delts triceps", "side_delts obliques abs"),
    "Arnold press": m("front_delts side_delts", "triceps traps"),
    "Push-up": m("chest triceps", "front_delts abs"),
    "Close-grip push-up": m("triceps chest", "front_delts abs"),
    "Handstand push-up": HSPU,
    "Strict handstand push-up": HSPU,
    "Dip": m("chest triceps", "front_delts"),
    "Ring dip": m("triceps chest", "front_delts abs"),
    "Machine chest press": BENCH,
    "Iso-lateral chest press": BENCH,
    "Iso-lateral incline chest press": INCLINE,
    # --- Pull & back ----------------------------------------------------------
    "Pull-up": PULL_UP,
    "Kipping pull-up": KIPPING,
    "Butterfly pull-up": KIPPING,
    "Chest-to-bar pull-up": PULL_UP,
    "Weighted pull-up": PULL_UP,
    "Chin-up": m("lats biceps", "upper_back forearms abs"),
    "Bar muscle-up": MUSCLE_UP,
    "Ring muscle-up": MUSCLE_UP,
    "Rope climb": m("lats biceps forearms", "upper_back abs"),
    "Ring row": m("upper_back lats", "biceps rear_delts abs"),
    "Barbell row": ROW,
    "Pendlay row": ROW,
    "Single-arm DB row": m("lats upper_back", "biceps rear_delts forearms"),
    "Lat pulldown": m("lats", "biceps upper_back rear_delts"),
    "Single-arm lat pulldown": m("lats", "biceps upper_back rear_delts"),
    "Seated cable row": m("upper_back lats", "biceps rear_delts forearms"),
    "Face pull": m("rear_delts upper_back", "traps side_delts"),
    # --- Arms & shoulders -----------------------------------------------------
    "DB curl": CURL,
    "Hammer curl": m("biceps forearms"),
    "Concentration curl": CURL,
    "Incline DB curl": CURL,
    "EZ-bar curl": CURL,
    "Barbell curl": CURL,
    "Reverse curl": m("forearms biceps"),
    "Cable curl": CURL,
    "DB preacher curl": CURL,
    "Machine preacher curl": CURL,
    "Machine curl": CURL,
    "Cross-body hammer curl": m("biceps forearms"),
    "Behind-the-back cable curl": CURL,
    "1-arm overhead triceps extension": TRICEPS,
    "DB overhead triceps extension": TRICEPS,
    "DB skull crusher": TRICEPS,
    "EZ-bar skull crusher": TRICEPS,
    "Triceps pushdown": TRICEPS,
    "Single-arm triceps pushdown": TRICEPS,
    "Cable overhead triceps extension": TRICEPS,
    "Machine triceps extension": TRICEPS,
    "DB kickback": TRICEPS,
    "DB lateral raise": m("side_delts", "traps"),
    "Cable lateral raise": m("side_delts", "traps"),
    "DB front raise": m("front_delts", "side_delts"),
    "Rear delt fly": m("rear_delts", "upper_back"),
    "DB shrug": m("traps", "forearms"),
    # --- Kettlebell & dumbbell (CrossFit) -------------------------------------
    "Kettlebell swing (Russian)": m("glutes hamstrings", "lower_back forearms abs"),
    "Kettlebell swing (American)": m("glutes hamstrings", "lower_back forearms abs front_delts"),
    "Kettlebell snatch": m("glutes hamstrings", "front_delts traps forearms abs lower_back"),
    "Kettlebell clean": m("glutes hamstrings", "forearms biceps abs lower_back"),
    "Turkish get-up": m("front_delts abs obliques", "glutes triceps quads"),
    "DB snatch": m("glutes hamstrings front_delts", "quads traps triceps obliques"),
    "DB hang clean & jerk": m("glutes quads front_delts", "hamstrings triceps traps obliques"),
    "DB thruster": THRUSTER,
    "Devil press": m("glutes hamstrings front_delts", "chest triceps traps abs quads"),
    "Farmer carry": m("forearms traps", "abs obliques glutes quads"),
    # --- Gymnastics & core ----------------------------------------------------
    "Toes-to-bar": HANGING_CORE,
    "Knees-to-elbows": HANGING_CORE,
    "GHD sit-up": m("abs", "quads obliques"),
    "Sit-up": CORE,
    "Hollow rock": CORE,
    "Plank": CORE,
    "Dead bug": CORE,
    "Hanging knee raise": m("abs", "obliques quads forearms"),
    "Cable crunch": CORE,
    "Burpee": BURPEE,
    "Bar-facing burpee": BURPEE,
    "Box jump": BOX_JUMP,
    "Box jump-over": BOX_JUMP,
    "Double-under": m("calves", "quads forearms"),
    "Wall walk": m("front_delts triceps abs", "chest upper_back traps"),
}

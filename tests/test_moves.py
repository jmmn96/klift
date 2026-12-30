"""The moving drawings of lifts (ADR 0027 and 0071): every built-in exercise has one, and every name fits."""
import re
from pathlib import Path

from app.catalogue import EXERCISES

WEB = Path(__file__).parent.parent / "web"
LIST = (WEB / "moves.js").read_text()
DRAWN, WEIGHTS, GYM = (dict(re.findall(r"'([^']+)': '([a-z]+)'", LIST.split(f"export const {part} = {{")[1].split("};")[0])) for part in ("DRAWN", "WEIGHTS", "GYM"))
OLD = {p.stem: p.read_text() for p in (WEB / "moves").glob("*.svg")}  # ADR 0025: not shown any more


def lifts_in(file):
    """The names in LIFTS at the end of a module."""
    body = (WEB / file).read_text().split("export const LIFTS = {")[1].split("\n};")[0]
    return set(re.findall(r"(\w+)(?:: [^,]+(?:\([^)]*\))?)?,", body))


def test_lifts_klift_draws_itself():
    kit = {e["name"]: e["equipment"] for e in EXERCISES}
    versions = {f"{v[0]}{lift}{v[1]}" for lift in ("snatch", "clean") for v in (
        ("Power ", ""), ("Hang ", ""), ("Hang ", " (knee)"), ("Hang ", " (below knee)"), ("High-hang ", ""),
        ("Hang power ", ""), ("Hang power ", " (below knee)"), ("High-hang power ", ""), ("Block ", " (above knee)"),
        ("Block ", " (below knee)"), ("Block power ", ""), ("Pause ", " (at knee)"))}
    versions |= {f"{lift} {v}" for lift in ("Snatch", "Clean") for v in ("pull", "high pull", "deadlift")}
    versions |= {"Front squat", "Pause front squat", "Tempo front squat"}
    versions |= {"Clean & push jerk", "Power clean & jerk", "Hang clean & jerk", "Clean + front squat + jerk"}
    versions |= {"Thruster", "Cluster", "Strict press", "Behind-the-neck press", "Behind-the-neck push press"}
    versions |= {f"Behind-the-neck {j} jerk" for j in ("push", "power", "split")}
    versions |= {f"{v} {lift}" for v in ("Muscle", "Tall") for lift in ("snatch", "clean")}
    versions |= {"Snatch balance", "Heaving snatch balance", "Pressing snatch balance", "Drop snatch", "Sots press"}
    versions |= {"Snatch-grip push press", "Snatch-grip behind-the-neck press", "Snatch-grip RDL", "No-feet snatch"}
    versions |= {"Squat jerk", "Jerk from blocks", "Pause jerk (in dip)", "Jerk dip squat", "Jerk drive", "Jerk balance", "Jerk recovery"}
    versions |= {f"Deficit {v}" for v in ("snatch", "clean", "snatch pull", "clean pull", "deadlift")}
    versions |= {"Halting snatch deadlift", "Halting clean deadlift", "Split snatch", "Split clean", "Sumo deadlift"}
    versions |= {"Sumo deadlift high pull", "Trap bar deadlift", "Pendlay row", "Reverse curl", "Safety bar squat"}
    versions |= {"Barbell split squat", "Front rack lunge", "Hip thrust", "Floor press"}
    tools = {"Single-leg RDL", "Bulgarian split squat", "Close-grip DB floor press", "Arnold press", "DB snatch",
             "DB hang clean & jerk", "DB thruster", "Devil press", "Farmer carry", "Goblet squat", "Kettlebell swing (Russian)",
             "Kettlebell swing (American)", "Kettlebell snatch", "Kettlebell clean", "Turkish get-up",
             "KB reverse lunge with knee drive", "Reverse lunge with knee drive and side bend"}
    whole = {"Snatch", "Clean", "Split jerk", "Push jerk", "Power jerk", "Push press", "Clean & jerk", "Deadlift"}
    assert set(DRAWN) == whole | versions | tools
    assert {kit[n] for n in set(DRAWN) - tools} == {"barbell"}
    assert {kit[n] for n in tools} == {"dumbbell", "kettlebell"}
    lifts = (WEB / "lifter.js").read_text().split("export const LIFTS")[1]
    starts = re.findall(r"\['([a-z]+)', '(?:floor|above|knee|below|high|pause|block[a-z]+)'", lifts)  # each one for snatch and clean
    assert "['', 'high', 'deadlift']" in lifts
    pulls = {kind + how for kind in ("snatch", "clean") for how in ("pull", "highpull", "deadlift")}
    named = {"snatch", "clean", "jerk", "pushjerk", "powerjerk", "pushpress", "deadlift", "cleanjerk", "frontsquat",
             "pausefrontsquat", "tempofrontsquat", "cleanpushjerk", "powercleanjerk", "hangcleanjerk", "cleansquatjerk",
             "thruster", "cluster", "strictpress", "neckpress", "neckpushpress", "neckpushjerk", "neckpowerjerk",
             "necksplitjerk", "snatchbalance", "heavingbalance", "pressingbalance", "dropsnatch", "sotspress",
             "snatchpushpress", "snatchneckpress", "musclesnatch", "muscleclean", "tallsnatch", "tallclean",
             "squatjerk", "blockjerk", "pausejerk", "jerkdip", "jerkdrive", "jerkbalance", "jerkrecovery", "deficitsnatch",
             "deficitclean", "deficitsnatchpull", "deficitcleanpull", "deficitdeadlift", "nofeetsnatch", "snatchrdl",
             "haltingsnatch", "haltingclean", "splitsnatch", "splitclean", "sumodeadlift", "sumohighpull", "trapdeadlift",
             "pendlayrow", "reversecurl", "safetysquat", "splitsquat", "frontlunge", "hipthrust",
             "floorpress", "singlelegrdl", "bulgariansquat", "closefloorpress", "arnoldpress", "dbsnatch", "dbhangcleanjerk",
             "dbthruster", "devilpress", "farmercarry", "gobletsquat", "russianswing", "americanswing", "kbsnatch", "kbclean",
             "getup", "kneedrive", "kneedrivebend"}
    assert set(DRAWN.values()) == named | pulls | {s + kind for s in starts for kind in ("snatch", "clean")}
    assert all(re.search(rf"\b{i}\b", lifts) for i in named)


def test_the_other_bar_and_dumbbell_lifts():
    kit = {e["name"]: e["equipment"] for e in EXERCISES}
    assert {kit.get(n) for n in WEIGHTS} == {"barbell", "dumbbell"}
    assert not set(WEIGHTS) & (set(DRAWN) | set(GYM))
    assert not set(WEIGHTS.values()) & (set(DRAWN.values()) | set(GYM.values()))
    assert len(set(WEIGHTS.values())) == len(WEIGHTS)  # each one has its own drawing
    assert lifts_in("weights.js") == set(WEIGHTS.values())


def test_exercises_without_a_bar_that_klift_draws_itself():
    kit = {e["name"]: e["equipment"] for e in EXERCISES}
    assert {kit.get(n) for n in GYM} == {"bodyweight", "machine", "cable", "medicine_ball"}
    assert not set(GYM) & set(DRAWN)
    assert not set(GYM.values()) & set(DRAWN.values())
    assert len(set(GYM.values())) == len(GYM)  # each one has its own drawing
    lifts = (WEB / "gym.js").read_text().split("export const LIFTS = {")[1].split("};")[0]
    assert set(re.findall(r"(\w+)(?:: [^,]+(?:\([^)]*\))?)?,", lifts)) == set(GYM.values())


def test_every_built_in_exercise_has_a_drawing():
    """A new exercise needs one: key positions in lifter.js, weights.js or gym.js."""
    assert {e["name"] for e in EXERCISES} - set(DRAWN) - set(WEIGHTS) - set(GYM) == set()


def test_the_old_drawings_keep_their_credit():
    """The files of ADR 0025 are still in the repo, so their licence still holds."""
    for name, svg in OLD.items():
        assert "Everkinetic" in svg and "CC BY-SA 4.0" in svg, name


def test_drawings_are_served_by_klift(client):
    for module in ("moves.js", "lifter.js", "weights.js", "gym.js"):
        r = client.get(f"/{module}")
        assert r.status_code == 200
        assert "javascript" in r.headers["content-type"]

"""The built-in WODs: the weights in kg fit the pounds, and the clock fits the text. No database."""
import re

from app.catalogue import WODS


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
    assert len(girls) == 43 and {"Chelsea", "Fran", "Barbara", "Nicole"} <= girls            # as on crossfit.com, 24 December 2026
    assert {"Murph", "DT", "JT", "Holleyman"} <= {w["name"] for w in WODS if w["category"] == "hero"}

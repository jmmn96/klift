"""WOD score display and ranking. Lower time is better; everything else, higher is better.
A capped for-time result ranks below every finished one, then by reps done."""
from __future__ import annotations

from .models import WodResult

SCALE_ORDER = ("rx_plus", "rx", "scaled")


def _num(x) -> str:
    f = float(x)
    return str(int(f)) if f.is_integer() else f"{f:g}"


def display(r: WodResult) -> str:
    st = r.score_type
    if st == "time":
        if r.capped:
            return f"Capped, {r.reps} reps"
        m, s = divmod(int(r.time_s or 0), 60)
        h, m = divmod(m, 60)
        return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"
    if st == "rounds_reps":
        return f"{r.rounds} + {r.reps or 0}"
    if st == "reps":
        return f"{r.reps} reps"
    if st == "load":
        return f"{_num(r.load_kg)} kg"
    if st == "calories":
        return f"{_num(r.amount)} cal"
    if st == "distance":
        return f"{_num(r.amount)} m"
    return ""


def sort_key(r: WodResult) -> tuple:
    """Smaller key = better result."""
    st = r.score_type
    if st == "time":
        return (1, -(r.reps or 0)) if r.capped else (0, r.time_s or 0)
    if st == "rounds_reps":
        return (-(r.rounds or 0), -(r.reps or 0))
    if st == "reps":
        return (-(r.reps or 0),)
    if st == "load":
        return (-float(r.load_kg or 0),)
    return (-float(r.amount or 0),)


def missing_score(score_type: str, d: dict) -> str | None:
    """Return an error message if the score fields don't fit the score type."""
    if score_type == "time":
        if d.get("capped"):
            return None if d.get("reps") is not None else "A capped result needs the reps you finished"
        return None if d.get("time_s") else "Enter your time"
    if score_type == "rounds_reps":
        return None if d.get("rounds") is not None else "Enter rounds (and extra reps)"
    if score_type == "reps":
        return None if d.get("reps") is not None else "Enter total reps"
    if score_type == "load":
        return None if d.get("load_kg") is not None else "Enter the load in kg"
    return None if d.get("amount") is not None else "Enter the amount"

"""core/interdictions.py — Interdictions, counted the same way everywhere.

    Incoming    Interdicted: pulled out of supercruise having fought it
                (Interdicted, Submitted false). A submission is not counted:
                submitting, then outrunning and jumping on, is a manoeuvre.
                Escaped: EscapeInterdiction.
    Performed   by target, player or NPC. Interdicted: Interdiction, Success
                true, an NPC's submission included. Escaped: Success false.
"""
from __future__ import annotations

EVENTS = ("Interdicted", "EscapeInterdiction", "Interdiction")


def blank() -> dict:
    """{"in": [interdicted, escaped], "player": [...], "npc": [...]}."""
    return {"in": [0, 0], "player": [0, 0], "npc": [0, 0]}


def count(t: dict, event: dict) -> bool:
    """Count ``event`` into ``t``; whether it was one of ours."""
    name = event.get("event")
    if name == "Interdicted":
        if event.get("Submitted"):
            return False
        t["in"][0] += 1
    elif name == "EscapeInterdiction":
        t["in"][1] += 1
    elif name == "Interdiction":
        t["player" if event.get("IsPlayer") else "npc"][0 if event.get("Success") else 1] += 1
    else:
        return False
    return True


def any_(t: dict) -> bool:
    return any(sum(v) for v in (t or {}).values())


def rows(t: dict) -> list:
    """INCOMING INTERDICTION and PERFORMED INTERDICTION, when there was any."""
    from core.windows import R
    if not any_(t):
        return []
    w = max(len("Interdicted"), *(len(f"{n:,}") for v in t.values() for n in v))
    cols = [("Interdicted", w), ("Escaped", max(len("Escaped"), w))]
    return [R.hdr("Incoming interdiction"), R.table("", cols),
            R.cells("", [f"{t['in'][0]:,}", f"{t['in'][1]:,}"]),
            R.hdr("Performed interdiction"), R.table("Target", cols),
            R.cells("Players", [f"{t['player'][0]:,}", f"{t['player'][1]:,}"]),
            R.cells("NPCs", [f"{t['npc'][0]:,}", f"{t['npc'][1]:,}"])]

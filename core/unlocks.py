"""core/unlocks.py — the engineers not yet unlocked, and what is left of each.

Progress comes from EngineerProgress (state.pilot_engineer_ranks); the costs
from data/engineer_unlocks.py. An engineer the game has not listed is not yet
discovered.
"""
from __future__ import annotations

from dataclasses import dataclass

from data.engineer_unlocks import ENGINEERS, Engineer, Need

_MET = {
    "discover": ("Known", "Invited", "Acquainted", "Unlocked"),
    "meet":     ("Invited", "Acquainted", "Unlocked"),
    "unlock":   ("Unlocked",),
}


@dataclass
class Left:
    engineer: Engineer
    progress: str                  # "" when the game has not listed them
    needs: list[Need]


def progress(state) -> dict[str, str]:
    """{engineer: Progress} as the game last gave it."""
    out: dict[str, str] = {}
    for e in getattr(state, "pilot_engineer_ranks", None) or []:
        name = e.get("name")
        if name:
            out[name] = str(e.get("progress_stage") or ("Unlocked" if e.get("unlocked") else ""))
    return out


def met(need: Need, stage: str | None) -> bool:
    return stage is not None and stage in _MET.get(need.stage, ())


def remaining(state) -> list[Left]:
    """Every engineer not yet unlocked with the requirements still open, ship
    engineers first; nothing until the game has sent EngineerProgress."""
    prog = progress(state)
    if not prog:
        return []
    out: list[Left] = []
    for e in ENGINEERS.values():
        stage = prog.get(e.name)
        if stage == "Unlocked":
            continue
        needs = [n for n in e.needs if not met(n, stage if e.name in prog else None)]
        if needs:
            out.append(Left(e, stage or "", needs))
    out.sort(key=lambda x: (x.engineer.kind != "ship", x.engineer.name))
    return out

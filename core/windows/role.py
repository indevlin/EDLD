"""core/windows/role.py — The Role slot's own line: what it shows and why.

The views themselves are the Surface, Mining, Exploration and Trade windows;
this is the bar above them, with the choices EDAM gets as buttons
(components/roles.py, role_actions).
"""
from __future__ import annotations

from core import roles as Rl
from core.windows import R, Tab


def _plugin(core):
    return (getattr(core, "_plugins", None) or {}).get("roles")


def status(core) -> dict:
    """{view, role, set, chosen, situation} for the bar; {} with no plugin."""
    p = _plugin(core)
    if p is None:
        return {}
    return {"view": p.view(), "role": p.ship_role(), "set": p.role_is_set(),
            "chosen": p.view_chosen(), "situation": p.situation()}


def why(st: dict) -> str:
    """Why the slot shows what it does, in a few words."""
    if not st:
        return ""
    if st["chosen"]:
        return "picked by you, until you change ship or get in or out"
    if st["view"] == "surface":
        return "out of the ship"
    if not st["view"]:
        return "this ship has no role: pick one"
    return "this ship's role" + ("" if st["set"] else ", guessed from its fitting")


def tab(core) -> Tab | None:
    st = status(core)
    if not st:
        return None
    role = Rl.ROLE_LABEL.get(st["role"], "none")
    rows = [R.kv("Showing", Rl.VIEW_LABEL.get(st["view"], "nothing")),
            R.text(why(st), "dim"),
            R.kv("Ship role", role + ("" if st["set"] else " (guessed)" if st["role"] else ""))]
    return Tab("view", Rl.ROLE_WORD, rows)

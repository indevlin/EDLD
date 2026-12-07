"""core/windows/role.py — The Role slot's own line: the role, and why.

The views themselves are the Surface, Mining, Exploration and Trade windows;
this is the bar above them, with the switch EDAM gets as buttons
(components/roles.py, role_actions).
"""
from __future__ import annotations

from core import roles as Rl
from core.windows import R, Tab


def _plugin(core):
    return (getattr(core, "_plugins", None) or {}).get("roles")


def status(core) -> dict:
    """{role, view, out, chosen, set, choices} for the bar; {} with no plugin."""
    p = _plugin(core)
    if p is None:
        return {}
    sit = p.situation()
    fn = getattr(p, "role_why", None)
    return {"role": p.role(), "view": p.view(), "out": p.out(), "chosen": p.role_chosen(),
            "set": p.role_is_set(), "choices": Rl.choices(sit), "situation": sit,
            "why": fn() if fn is not None else ""}


def why(st: dict) -> str:
    """Why the role is what it is, in a few words."""
    if not st:
        return ""
    if st["out"]:
        from core import surface_modes as M
        what = M.SITUATION_LABEL.get(st.get("situation", ""), "this vehicle")
        if st.get("why"):
            return st["why"]
        if st["chosen"]:
            return "for this outing"
        return f"the {what}'s role" if st.get("situation") != "foot" else "your role on foot"
    if st["role"] == Rl.SURFACE_LOOK:
        return "until you change ship or get in or out"
    if not st["role"]:
        return "this ship has no role: pick one"
    return "this ship's role" + ("" if st["set"] else ", guessed from its fitting")


def tab(core) -> Tab | None:
    st = status(core)
    if not st:
        return None
    rows = [R.kv("Role", Rl.LABEL.get(st["role"], "none")), R.text(why(st), "dim")]
    return Tab("view", Rl.ROLE_WORD, rows)

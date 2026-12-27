"""core/windows/target.py — The Target section, for the Combat and Outlaw
roles: everything the game has said about the locked target."""
from __future__ import annotations

from core.windows import R, cr as _cr


def _pct(v) -> str:
    return "—" if v is None else f"{v:.0f}%"


def rows(core) -> list:
    p = (getattr(core, "_plugins", None) or {}).get("target")
    t = getattr(p, "target", None)
    if not t:
        return [R.hdr("Target"), R.text("No target locked", "dim")]
    out = [R.hdr("Target"), R.kv("Ship", t["ship"])]
    for key, label in (("pilot", "Pilot"), ("rank", "Combat rank"), ("squadron", "Squadron"),
                       ("faction", "Faction"), ("power", "Power"), ("legal", "Legal status")):
        if t.get(key):
            out.append(R.kv(label, t[key]))
    if "bounty" in t:
        out.append(R.kv("Bounty", _cr(t["bounty"]) if t["bounty"] else "None"))
    if "shield" in t:
        out.append(R.kv("Shield", _pct(t["shield"])))
    if "hull" in t:
        out.append(R.kv("Hull", _pct(t["hull"])))
    if t.get("subsystem"):
        out.append(R.kv("Subsystem", f"{t['subsystem']}  {_pct(t.get('subsystem_health'))}"))
    if t["stage"] < 3:
        out.append(R.kv("Scan", f"stage {t['stage']} of 3", "val dim"))
    return out

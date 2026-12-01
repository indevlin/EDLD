"""core/windows/crew.py — Crew / SLF, under the Commander window's Info: the
NPC crew member, their fighter, and what they have been paid.
"""
from __future__ import annotations

from datetime import datetime, timezone

from core.windows import R, Tab, cr, health_cls

COMBAT_RANKS = [
    "Harmless", "Mostly Harmless", "Novice", "Competent", "Expert",
    "Master", "Dangerous", "Deadly", "Elite",
    "Elite I", "Elite II", "Elite III", "Elite IV", "Elite V",
]


def crew(core) -> dict:
    """{"name", "type", "rank", "slf": (value, classes) or None when there
    is no fighter bay, "hired", "active", "paid"}."""
    from core.ui_helpers import fmt_crew_active
    s = core.state
    if not (getattr(s, "crew_name", None) and getattr(s, "crew_active", False)):
        return {"name": "No NPC crew", "type": "", "rank": "", "slf": ("—", "val"),
                "hired": "—", "active": "—", "paid": "—", "none": True}

    full = (getattr(s, "slf_type", "") or "").strip()
    if "(" in full and full.endswith(")"):
        i = full.index("(")
        base, variant = full[:i].strip(), full[i + 1:-1].strip()
    else:
        base, variant = full, ""
    slf_label = f"{base} ({variant})" if base and variant else (base or variant)

    name = f"CREW: {s.crew_name or 'NPC'}" + ("  [IN FIGHTER]" if s.cmdr_in_slf else "")
    rank = ""
    if s.crew_rank is not None and 0 <= s.crew_rank < len(COMBAT_RANKS):
        rank = f"Combat Rank: {COMBAT_RANKS[s.crew_rank]}"

    slf = None
    if s.has_fighter_bay:
        spent = (s.slf_stock_total > 0 and s.slf_destroyed_count >= s.slf_stock_total
                 and not s.slf_docked and not s.slf_deployed)
        if s.cmdr_in_slf:
            hull = f"{s.slf_hull}%" if s.slf_hull is not None else "—"
            slf = (f"CMDR Aboard  |  Hull {hull}", "val health-good")
        elif s.slf_docked:
            slf = ("SLF Docked", "val health-good")
        elif s.slf_deployed:
            hull = f"Hull {s.slf_hull}%" if s.slf_hull is not None else "Hull —"
            slf = (hull, f"val {health_cls(s.slf_hull)}" if s.slf_hull is not None
                   else "val health-good")
        elif spent:
            slf = ("All Spent", "val health-crit")
        else:
            slf = ("Destroyed", "val health-crit")

    hired = s.crew_hire_time.strftime("%d %b %Y") if s.crew_hire_time else "Unknown"
    active = (fmt_crew_active(datetime.now(timezone.utc) - s.crew_hire_time)
              if s.crew_hire_time else "—")
    paid = f"≥ {cr(s.crew_total_paid)}" if s.crew_total_paid and s.crew_total_paid > 0 else "—"
    return {"name": name, "type": slf_label, "rank": rank, "slf": slf,
            "hired": hired, "active": active, "paid": paid, "none": False}


def rows(core) -> list:
    """The Commander window's Crew / SLF rows."""
    c = crew(core)
    if c["none"]:
        return [R.kv("Crew", "None", "val dim")]
    name = c["name"].removeprefix("CREW: ")
    out = [R.kv("Crew", name)]
    if c["rank"]:
        out.append(R.kv("Combat rank", c["rank"].removeprefix("Combat Rank: ")))
    if c["type"]:
        out.append(R.kv("Fighter", c["type"]))
    if c["slf"] is not None:
        out.append(R.kv("SLF", *c["slf"]))
    out += [R.kv("Hired", c["hired"]), R.kv("Active", c["active"]), R.kv("Paid", c["paid"])]
    return out


def tab(core) -> Tab:
    return Tab("crew", "Crew", rows(core))

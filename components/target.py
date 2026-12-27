"""components/target.py — The locked target, as far as the game has scanned it.

From ShipTargeted: the ship at once; pilot, rank and shields and hull as the
scan goes on; faction, legal status, bounty and power at scan stage 3; the
subsystem aimed at and its health. Unlocking clears it. For the Combat and
Outlaw roles' Target sections (core/windows/target.py).
"""
from __future__ import annotations

from core.plugin_loader import BasePlugin
from core.state import LABEL_UNKNOWN

#: target key ← ShipTargeted field, text.
_TEXT = (("pilot", "PilotName_Localised"), ("rank", "PilotRank"), ("squadron", "SquadronID"),
         ("faction", "Faction_Localised"), ("faction", "Faction"), ("legal", "LegalStatus"),
         ("power", "Power"), ("subsystem", "SubSystem_Localised"),
         ("subsystem", "Subsystem_Localised"))
#: target key ← ShipTargeted field, percent.
_PCT = (("shield", "ShieldHealth"), ("hull", "HullHealth"),
        ("subsystem_health", "SubSystemHealth"), ("subsystem_health", "SubsystemHealth"))


def read(event: dict, was: dict | None) -> dict | None:
    """The target after ``event``; None when unlocked."""
    if not event.get("TargetLocked"):
        return None
    from data.ships import normalise_ship_name
    ship = normalise_ship_name(event.get("Ship_Localised") or event.get("Ship") or "") or LABEL_UNKNOWN
    t: dict = {"ship": ship, "stage": int(event.get("ScanStage", 0) or 0)}
    for key, src in _TEXT:
        if key not in t and event.get(src) not in (None, ""):
            t[key] = str(event[src])
    if event.get("Bounty") is not None:
        t["bounty"] = int(event["Bounty"] or 0)
    for key, src in _PCT:
        if key not in t and event.get(src) is not None:
            t[key] = float(event[src])
    if was and was.get("ship") == ship and was.get("pilot", t.get("pilot")) == t.get("pilot", was.get("pilot")):
        t = {**was, **t}
    return t


class TargetPlugin(BasePlugin):
    PLUGIN_NAME = "target"
    PLUGIN_DISPLAY = "Target"
    PLUGIN_VERSION = "1.0.0"
    PLUGIN_DESCRIPTION = "The locked target, as far as scanned."
    SUBSCRIBED_EVENTS = ["ShipTargeted", "LoadGame", "Died", "Docked", "SupercruiseEntry", "FSDJump"]

    def on_load(self, core) -> None:
        self.core = core
        self.target: dict | None = None

    def on_event(self, event: dict, state) -> None:
        if event.get("event") == "ShipTargeted":
            self.target = read(event, self.target)
        else:
            self.target = None
        for name in ("combat", "outlaw"):
            gq = getattr(self.core, "gui_queue", None)
            if gq:
                gq.put(("plugin_refresh", name))

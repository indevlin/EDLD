"""components/combat_zones.py — Conflict zones played, ship and ground.

Follows the journal with core/combat_zones.py. While a ground zone lasts the
Surface panel is in Combat (components/surface_mining.py fighting()).

Owns, in plugin storage ("zones"): the zones finished, newest last, so a
later ship Combat role, or EDCMDR, has them.
"""
from __future__ import annotations

from core.combat_zones import HISTORY, Tracker
from core.plugin_loader import BasePlugin


class CombatZonesPlugin(BasePlugin):
    PLUGIN_NAME = "combat_zones"
    PLUGIN_DISPLAY = "Conflict Zones"
    PLUGIN_VERSION = "1.0.0"
    PLUGIN_DESCRIPTION = "Conflict zones played, ship and ground: the war, kills, bonds, deaths."
    SUBSCRIBED_EVENTS = ["Location", "FSDJump", "CarrierJump", "SupercruiseEntry",
                         "SupercruiseDestinationDrop", "ApproachSettlement", "Disembark",
                         "Embark", "DropshipDeploy", "FactionKillBond", "Died",
                         "ShieldState", "Backpack", "BackpackChange", "UseConsumable",
                         "SuitLoadout", "Promotion", "LaunchSRV", "LaunchVessel", "Bounty", "CommitCrime"]

    def on_load(self, core) -> None:
        self.core = core
        self.tracker = Tracker()
        saved = []
        storage = getattr(self, "storage", None)
        if storage is not None:
            try:
                saved = storage.read_json("zones") or []
            except Exception:
                saved = []
        self._saved = list(saved)[-HISTORY:] if isinstance(saved, list) else []
        self._seen = {z.get("started") for z in self._saved}

    def on_event(self, event: dict, state) -> None:
        happened = self.tracker.feed(event)
        if happened == "end":
            self._keep(self.tracker.finished[-1])
        if (happened == "start" and self.tracker.zone is not None
                and self.tracker.zone.kind == "ground"
                and not getattr(state, "in_preload", False)):
            sm = (getattr(self.core, "_plugins", None) or {}).get("surface_mining")
            if sm is not None and hasattr(sm, "_fight_changed"):
                try:
                    sm._fight_changed()
                except Exception:
                    pass
        if happened or self.tracker.zone is not None or event.get("event") in (
                "Backpack", "BackpackChange", "SuitLoadout", "ApproachSettlement") or (
                self.tracker.out and event.get("event") in ("Bounty", "CommitCrime")):
            gq = getattr(self.core, "gui_queue", None)
            if gq:
                gq.put(("plugin_refresh", "surface_live"))

    def _keep(self, zone: dict) -> None:
        if zone.get("started") in self._seen:
            return
        self._seen.add(zone.get("started"))
        self._saved.append(zone)
        del self._saved[:-HISTORY]
        storage = getattr(self, "storage", None)
        if storage is not None:
            try:
                storage.write_json(list(self._saved), "zones")
            except Exception:
                pass

    def history(self) -> list[dict]:
        """Zones finished, newest last."""
        return list(self._saved)

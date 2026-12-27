"""components/outlaw.py — The Outlaw role's figures for this session.

Only what the journal says, kept apart by where the commander was ("ship",
"srv", "foot") as components/combat.py does:

    crimes        CommitCrime, by type, with each jurisdiction's fine or
                  bounty, confirmed or not (the Jurisdictions list; older
                  journals name one Faction with a Fine or Bounty)
    murders       CommitCrime murder: the victim's name
    stolen        CollectCargo Stolen, CollectItems Stolen (on foot)
    fenced        MarketSell of stolen or illegal goods, or at a black market
    paid          PayFines, PayBounties
    interdictions Interdiction (made), Interdicted, EscapeInterdiction
    scans         Scanned: by type, and the last one
    target        ShipTargeted, the locked target as far as scanned
    hatch         LaunchDrone Hatchbreaker
    wanted        Wanted on FSDJump, Location and Docked; ActiveFine; Loadout Hot

Not kept, because the journal does not say it: which goods are illegal where,
what stolen goods are worth before they sell, bounties held in total.
"""
from __future__ import annotations

from collections import Counter

from core.plugin_loader import BasePlugin
from core.state import LABEL_UNKNOWN

#: Rows kept in each log.
KEEP = 100


def blank_bucket() -> dict:
    return {"crimes": Counter(), "liability": {}, "crime_log": [], "murders": [],
            "stolen": Counter(), "stolen_log": []}


def jurisdictions(event: dict) -> list[dict]:
    """A crime's jurisdictions: [{type, name, fine, bounty, confirmed, hostile}]."""
    out = []
    for j in event.get("Jurisdictions") or []:
        if not isinstance(j, dict):
            continue
        out.append({"type": str(j.get("Type") or "Faction"),
                    "name": str(j.get("Name_Localised") or j.get("Name") or LABEL_UNKNOWN),
                    "fine": int(j.get("Fine", 0) or 0), "bounty": int(j.get("Bounty", 0) or 0),
                    "confirmed": bool(j.get("Confirmed", True)),
                    "hostile": bool(j.get("Hostile", False))})
    if not out and (event.get("Faction") or event.get("Fine") or event.get("Bounty")):
        out.append({"type": "Faction", "name": str(event.get("Faction") or LABEL_UNKNOWN),
                    "fine": int(event.get("Fine", 0) or 0), "bounty": int(event.get("Bounty", 0) or 0),
                    "confirmed": True, "hostile": False})
    return out


def crime_name(kind: str) -> str:
    """onFoot_murder → Murder (on foot); dockingMinorTresspass → Docking minor tresspass."""
    import re
    k = str(kind or "")
    foot = k.lower().startswith("onfoot_")
    if foot:
        k = k[7:]
    words = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", k).replace("_", " ").strip().lower()
    text = words[:1].upper() + words[1:] if words else LABEL_UNKNOWN
    return f"{text} (on foot)" if foot else text


class OutlawPlugin(BasePlugin):
    PLUGIN_NAME = "outlaw"
    PLUGIN_DISPLAY = "Outlaw"
    PLUGIN_VERSION = "1.0.0"
    PLUGIN_DESCRIPTION = "Piracy, smuggling, theft and the law, this session."
    SUBSCRIBED_EVENTS = ["CommitCrime", "CollectCargo", "EjectCargo", "MarketSell", "PayFines",
                         "PayBounties", "Interdiction", "Interdicted", "EscapeInterdiction",
                         "Scanned", "ShipTargeted", "LaunchDrone", "CollectItems", "FSDJump",
                         "Location", "Docked", "Undocked", "Loadout", "LoadGame",
                         "LaunchSRV", "LaunchVessel", "DockSRV", "DockVessel", "Resurrect",
                         "SRVDestroyed", "Disembark", "Embark"]

    def on_load(self, core) -> None:
        self.core = core
        self.reset()

    def reset(self) -> None:
        self.mode = "ship"
        self.by_mode = {m: blank_bucket() for m in ("ship", "srv", "foot")}
        self.fenced: list = []        # (when, station, commodity, count, total, black market, stolen, illegal)
        self.paid: list = []          # (when, "Fines" | "Bounties", amount, faction or "All")
        self.made: list = []          # (when, success, target, faction, power, player)
        self.suffered: list = []      # (when, by, "submitted" | "fought" | "escaped", faction, power, player)
        self.scans: Counter = Counter()
        self.last_scan = None         # (when, type)
        self.target: dict | None = None
        self.hatch = 0
        self.jettisoned: Counter = Counter()
        self.wanted_here: bool | None = None
        self.wanted_system = ""
        self.active_fine: bool | None = None
        self.hot: bool | None = None
        self.station = ""

    # ── events ───────────────────────────────────────────────────────────────

    def on_event(self, event: dict, state) -> None:
        from core import career_detail as CD
        ev = event.get("event")
        when = event.get("_logtime")
        if ev in CD.MODE_EVENTS:
            self.mode = CD.mode_after(self.mode, event)
        b = self.by_mode[self.mode]
        if ev == "LoadGame":
            self.reset()
            self.mode = CD.mode_after("ship", event)
        elif ev == "CommitCrime":
            kind = str(event.get("CrimeType") or "")
            js = jurisdictions(event)
            b["crimes"][kind] += 1
            victim = str(event.get("Victim_Localised") or event.get("Victim") or "")
            b["crime_log"].append((when, kind, victim, js))
            del b["crime_log"][:-KEEP]
            for j in js:
                row = b["liability"].setdefault((j["type"], j["name"]),
                                                {"fine": 0, "bounty": 0, "unconfirmed": 0, "hostile": False})
                row["fine"] += j["fine"]
                row["bounty"] += j["bounty"]
                if not j["confirmed"]:
                    row["unconfirmed"] += j["fine"] + j["bounty"]
                row["hostile"] |= j["hostile"]
            if "murder" in kind.lower():
                b["murders"].append((when, victim or LABEL_UNKNOWN))
                del b["murders"][:-KEEP]
        elif ev in ("CollectCargo", "CollectItems") and event.get("Stolen"):
            name = str(event.get("Type_Localised") or event.get("Name_Localised")
                       or event.get("Type") or event.get("Name") or LABEL_UNKNOWN)
            if ev == "CollectCargo":
                name = name[:1].upper() + name[1:]
            n = int(event.get("Count", 1) or 1)
            b["stolen"][name] += n
            b["stolen_log"].append((when, name, n))
            del b["stolen_log"][:-KEEP]
        elif ev == "EjectCargo" and event.get("Abandoned"):
            name = str(event.get("Type_Localised") or event.get("Type") or LABEL_UNKNOWN)
            self.jettisoned[name[:1].upper() + name[1:]] += int(event.get("Count", 1) or 1)
        elif ev == "MarketSell":
            bm, stolen, illegal = (bool(event.get("BlackMarket")), bool(event.get("StolenGoods")),
                                   bool(event.get("IllegalGoods")))
            if bm or stolen or illegal:
                name = str(event.get("Type_Localised") or event.get("Type") or LABEL_UNKNOWN)
                self.fenced.append((when, self.station or LABEL_UNKNOWN, name[:1].upper() + name[1:],
                                    int(event.get("Count", 0) or 0), int(event.get("TotalSale", 0) or 0),
                                    bm, stolen, illegal))
                del self.fenced[:-KEEP]
        elif ev in ("PayFines", "PayBounties"):
            self.paid.append((when, "Fines" if ev == "PayFines" else "Bounties",
                              int(event.get("Amount", 0) or 0),
                              "All" if event.get("AllFines") else str(event.get("Faction_Localised")
                                                                      or event.get("Faction") or LABEL_UNKNOWN)))
            del self.paid[:-KEEP]
        elif ev == "Interdiction":
            self.made.append((when, bool(event.get("Success")),
                              str(event.get("Interdicted_Localised") or event.get("Interdicted") or LABEL_UNKNOWN),
                              str(event.get("Faction") or ""), str(event.get("Power") or ""),
                              bool(event.get("IsPlayer"))))
            del self.made[:-KEEP]
        elif ev in ("Interdicted", "EscapeInterdiction"):
            how = "escaped" if ev == "EscapeInterdiction" else \
                "submitted" if event.get("Submitted") else "fought"
            self.suffered.append((when, str(event.get("Interdictor_Localised") or event.get("Interdictor")
                                            or LABEL_UNKNOWN), how,
                                  str(event.get("Faction") or ""), str(event.get("Power") or ""),
                                  bool(event.get("IsPlayer"))))
            del self.suffered[:-KEEP]
        elif ev == "Scanned":
            t = str(event.get("ScanType") or LABEL_UNKNOWN)
            self.scans[t] += 1
            self.last_scan = (when, t)
        elif ev == "ShipTargeted":
            if not event.get("TargetLocked"):
                self.target = None
            else:
                from data.ships import normalise_ship_name
                t = {"ship": normalise_ship_name(event.get("Ship_Localised") or event.get("Ship") or "")
                     or LABEL_UNKNOWN,
                     "stage": int(event.get("ScanStage", 0) or 0)}
                for key, src in (("pilot", "PilotName_Localised"), ("rank", "PilotRank"),
                                 ("faction", "Faction"), ("legal", "LegalStatus"), ("power", "Power"),
                                 ("subsystem", "SubSystem_Localised"), ("subsystem", "Subsystem_Localised")):
                    if event.get(src) not in (None, ""):
                        t[key] = str(event[src])
                if event.get("Bounty") is not None:
                    t["bounty"] = int(event["Bounty"] or 0)
                for key, src in (("shield", "ShieldHealth"), ("hull", "HullHealth"),
                                 ("subsystem_health", "SubSystemHealth"),
                                 ("subsystem_health", "SubsystemHealth")):
                    if event.get(src) is not None:
                        t[key] = float(event[src])
                if self.target and self.target.get("ship") == t["ship"] and t["stage"] < 3:
                    t = {**self.target, **t}
                self.target = t
        elif ev == "LaunchDrone" and event.get("Type") == "Hatchbreaker":
            self.hatch += 1
        elif ev in ("FSDJump", "Location"):
            self.wanted_here = bool(event.get("Wanted"))
            self.wanted_system = str(event.get("StarSystem") or "")
            if ev == "Location" and event.get("Docked"):
                self.station = str(event.get("StationName") or "")
        elif ev == "Docked":
            self.station = str(event.get("StationName_Localised") or event.get("StationName") or "")
            self.active_fine = bool(event.get("ActiveFine"))
            if event.get("Wanted"):
                self.wanted_here = True
        elif ev == "Undocked":
            self.station = ""
        elif ev == "Loadout":
            self.hot = bool(event.get("Hot"))
        self._changed()

    def _changed(self) -> None:
        gq = getattr(self.core, "gui_queue", None)
        if gq:
            gq.put(("plugin_refresh", "outlaw"))

    # ── figures ──────────────────────────────────────────────────────────────

    def liability(self, modes=("ship", "srv", "foot")) -> list[tuple]:
        """(type, name, fine, bounty, unconfirmed, hostile), largest first."""
        total: dict = {}
        for m in modes:
            for k, v in self.by_mode[m]["liability"].items():
                row = total.setdefault(k, {"fine": 0, "bounty": 0, "unconfirmed": 0, "hostile": False})
                for f in ("fine", "bounty", "unconfirmed"):
                    row[f] += v[f]
                row["hostile"] |= v["hostile"]
        rows = [(t, n, v["fine"], v["bounty"], v["unconfirmed"], v["hostile"]) for (t, n), v in total.items()]
        return sorted(rows, key=lambda r: (-(r[2] + r[3]), r[0], r[1]))

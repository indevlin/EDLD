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
    place         the system or settlement, its controlling faction and your
                  standing with it (MyReputation on FSDJump and Location)
    suit          the weapons of the suit loadout worn (SuitLoadout)

Interdictions are the combat component's (core/interdictions.py); the locked
target is components/target.py's.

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
            "stolen": Counter(), "stolen_log": [], "stolen_t": Counter()}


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
    SUBSCRIBED_EVENTS = ["CommitCrime", "CollectCargo", "CollectItems", "MarketSell", "PayFines",
                         "PayBounties", "FSDJump", "Location", "Docked", "Undocked",
                         "ApproachSettlement", "SupercruiseEntry", "SuitLoadout",
                         "SwitchSuitLoadout", "LoadGame", "LaunchSRV", "LaunchVessel", "DockSRV",
                         "DockVessel", "Resurrect", "SRVDestroyed", "Disembark", "Embark"]

    def on_load(self, core) -> None:
        self.core = core
        self.reset()
        self.system = ""
        self.factions: dict = {}         # faction name → MyReputation, -100…100
        self.system_faction = ""
        self.settlement: tuple | None = None   # (name, controlling faction)
        self.station: tuple | None = None      # (name, controlling faction)
        self.suit_weapons: list = []     # (name, grade)

    def reset(self) -> None:
        self.mode = "ship"
        self.by_mode = {m: blank_bucket() for m in ("ship", "srv", "foot")}
        self.fenced: list = []        # (when, station, commodity, count, total, black market, stolen, illegal)
        self.paid: list = []          # (when, "Fines" | "Bounties", amount, faction or "All")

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
            if ev == "CollectCargo":
                # A canister is a tonne; kept by commodity symbol for pricing.
                b["stolen_t"][str(event.get("Type") or "").lower()] += n
            b["stolen_log"].append((when, name, n))
            del b["stolen_log"][:-KEEP]
        elif ev == "MarketSell":
            bm, stolen, illegal = (bool(event.get("BlackMarket")), bool(event.get("StolenGoods")),
                                   bool(event.get("IllegalGoods")))
            if bm or stolen or illegal:
                name = str(event.get("Type_Localised") or event.get("Type") or LABEL_UNKNOWN)
                where = self.station[0] if self.station else LABEL_UNKNOWN
                self.fenced.append((when, where, name[:1].upper() + name[1:],
                                    int(event.get("Count", 0) or 0), int(event.get("TotalSale", 0) or 0),
                                    bm, stolen, illegal))
                del self.fenced[:-KEEP]
        elif ev in ("PayFines", "PayBounties"):
            self.paid.append((when, "Fines" if ev == "PayFines" else "Bounties",
                              int(event.get("Amount", 0) or 0),
                              "All" if event.get("AllFines") else str(event.get("Faction_Localised")
                                                                      or event.get("Faction") or LABEL_UNKNOWN)))
            del self.paid[:-KEEP]
        elif ev in ("FSDJump", "Location"):
            self.system = str(event.get("StarSystem") or "")
            self.factions = {str(f.get("Name") or ""): float(f.get("MyReputation", 0) or 0)
                             for f in event.get("Factions") or [] if isinstance(f, dict)}
            self.system_faction = str((event.get("SystemFaction") or {}).get("Name") or "")
            self.settlement = None
            self.station = None
            if ev == "Location" and event.get("Docked"):
                self.station = (str(event.get("StationName") or ""),
                                str((event.get("StationFaction") or {}).get("Name") or ""))
        elif ev == "ApproachSettlement":
            self.settlement = (str(event.get("Name_Localised") or event.get("Name") or ""),
                               str((event.get("StationFaction") or {}).get("Name") or ""))
        elif ev == "SupercruiseEntry":
            self.settlement = None
        elif ev == "Docked":
            self.station = (str(event.get("StationName_Localised") or event.get("StationName") or ""),
                            str((event.get("StationFaction") or {}).get("Name") or ""))
        elif ev == "Undocked":
            self.station = None
        elif ev in ("SuitLoadout", "SwitchSuitLoadout"):
            self.suit_weapons = [(str(m.get("ModuleName_Localised") or m.get("ModuleName") or LABEL_UNKNOWN),
                                  int(m.get("Class", 0) or 0))
                                 for m in event.get("Modules") or [] if isinstance(m, dict)]
        self._changed()

    def _changed(self) -> None:
        gq = getattr(self.core, "gui_queue", None)
        if gq:
            gq.put(("plugin_refresh", "outlaw"))

    # ── figures ──────────────────────────────────────────────────────────────

    def place(self, on_foot: bool = False) -> tuple[str, str, float | None]:
        """(where, its controlling faction, your reputation with it or None):
        the settlement approached, else the station docked at on foot, else
        the system."""
        where, faction = self.system, self.system_faction
        if self.settlement and self.settlement[0]:
            where, faction = self.settlement[0], self.settlement[1] or faction
        elif on_foot and self.station and self.station[0]:
            where, faction = self.station[0], self.station[1] or faction
        return where, faction, self.factions.get(faction)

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


def stolen_value(core, modes=("ship", "srv")) -> tuple[int, int, int]:
    """(tonnes collected stolen, their value at galactic average, tonnes with
    no galactic average known) for ``modes``."""
    p = (getattr(core, "_plugins", None) or {}).get("outlaw")
    if p is None:
        return 0, 0, 0
    tonnes = Counter()
    for m in modes:
        tonnes.update(p.by_mode[m].get("stolen_t") or {})
    means = getattr(getattr(core, "state", None), "cargo_mean_prices", None) or {}
    cargo = (getattr(core, "_plugins", None) or {}).get("cargo")
    ledger = getattr(cargo, "_ledger", None)
    rows = {}
    if ledger is not None:
        try:
            rows = ledger.rows()
        except Exception:
            rows = {}
    value = unpriced = 0
    for sym, n in tonnes.items():
        mean = int(means.get(sym, 0) or 0) or int((rows.get(sym) or {}).get("mean_price", 0) or 0)
        if mean:
            value += mean * n
        else:
            unpriced += n
    return sum(tonnes.values()), value, unpriced


def standing(rep: float | None) -> str:
    """MyReputation as the game names it: Hostile, Unfriendly, Neutral,
    Cordial, Friendly, Allied."""
    if rep is None:
        return ""
    for floor, name in ((90, "Allied"), (35, "Friendly"), (4, "Cordial"), (-35, "Neutral"),
                        (-90, "Unfriendly")):
        if rep > floor or (floor == 90 and rep >= 90):
            return name
    return "Hostile"

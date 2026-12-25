"""core/career_detail.py — Career figures in detail, from every journal.

``CareerDetail.note(ev)`` takes events in journal order; ``result()`` gives
the figures the Statistics window's Career pages draw. The object holds only
plain dicts and numbers, so the history scan can save it in its checkpoint.

Only what the journal states is counted. Where it does not say, nothing is
guessed: a figure is left out or counted as unknown.

PowerPlay merits go to the event written just before each grant: a sale,
refining, a bounty, a delivery. Merits after a market sale are split by the
share of the sale that was refined by the commander (MinedHold).

MinedHold follows refined tons through the SRV, the ship's hold and carriers
until they leave: sold, handed to a mission, poured into carrier fuel,
ejected, lost with the vessel, or no longer aboard when the hold reports in. A sale counts as mined only up
to the tons still held, so mined tons sold can never exceed tons refined.
Tons of one commodity are alike: a sale takes from the refined tons first.
"""
from __future__ import annotations

EVENTS = frozenset((
    "ApproachSettlement", "Bounty", "BuyMicroResources", "Cargo", "CargoTransfer",
    "CarrierDepositFuel", "CarrierJump", "CodexEntry", "CollectItems", "CommitCrime",
    "Died", "Disembark", "DockSRV", "DockVessel", "Docked", "EjectCargo", "Embark",
    "EngineerCraft", "EscapeInterdiction", "FSDJump", "FactionKillBond",
    "FighterDestroyed", "Interdicted", "Interdiction", "LaunchDrone", "LaunchSRV",
    "LaunchVessel", "LoadGame", "Loadout", "Location", "MarketBuy", "MarketSell",
    "MiningRefined", "MissionAbandoned", "MissionCompleted", "MissionFailed",
    "MultiSellExplorationData", "PVPKill", "Powerplay", "PowerplayCollect",
    "PowerplayDeliver", "PowerplayMerits", "PowerplayRank", "ProspectedAsteroid",
    "Resurrect", "SAAScanComplete", "Scan", "ScanOrganic", "SearchAndRescue",
    "SellExplorationData", "SellOrganicData", "ShipyardSwap", "SRVDestroyed",
    "StartJump", "SuitLoadout", "Synthesis", "Touchdown", "Undocked",
    "SupercruiseEntry", "SupercruiseExit", "DataScanned", "DatalinkScan",
    "HoloscreenHacked", "MissionRedirected",
))

#: Activity each event stands for, when a merit grant follows it.
PP_CAUSE = {
    "MarketSell": "Trade", "MiningRefined": "Mining",
    "Bounty": "Combat", "FactionKillBond": "Combat", "PVPKill": "Combat",
    "Interdiction": "Combat", "CommitCrime": "Combat",
    "SearchAndRescue": "Search and rescue",
    "PowerplayDeliver": "PowerPlay deliveries", "PowerplayCollect": "PowerPlay deliveries",
    "MissionCompleted": "Missions", "MissionRedirected": "Missions",
    "MultiSellExplorationData": "Exploration data", "SellExplorationData": "Exploration data",
    "SellOrganicData": "Exobiology", "ScanOrganic": "Exobiology", "Scan": "Exploration data",
    "DataScanned": "Data", "DatalinkScan": "Data", "HoloscreenHacked": "Data",
}
#: Events after which a grant's cause is unknown.
PP_BREAK = frozenset((
    "FSDJump", "Location", "CarrierJump", "Docked", "LoadGame", "Died", "Disembark",
    "Embark", "LaunchSRV", "DockSRV", "Touchdown", "SupercruiseEntry", "SupercruiseExit",
    "MarketBuy", "MissionAbandoned", "MissionFailed",
))
UNKNOWN = "Unknown"

#: How a ton refined can leave the hold, in the order drawn.
OUTCOMES = ("Sold", "Handed to missions", "Carrier fuel", "Ejected", "Lost with the vessel",
            "No longer aboard", "Aboard now", "In a carrier now")


def _add(d: dict, key, n=1) -> None:
    d[key] = d.get(key, 0) + n


def _add2(d: dict, key, a, b) -> None:
    cur = d.get(key) or [0, 0]
    d[key] = [cur[0] + a, cur[1] + b]


def _int(v) -> int:
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        return 0


def commodity_key(raw) -> str:
    """``$Platinum_Name;`` and ``platinum`` alike: ``platinum``."""
    k = str(raw or "").strip().lower()
    if k.startswith("$"):
        k = k[1:]
    if k.endswith("_name;"):
        k = k[:-6]
    return k


def commodity_name(raw, localised: str = "") -> str:
    from data.commodities import COMMODITIES
    k = commodity_key(raw)
    hit = COMMODITIES.get(k)
    if hit:
        return hit[0]
    loc = str(localised or "").strip()
    return loc if loc and not loc.startswith("$") else k.title()


def foot_npc(raw, localised: str = ""):
    """(type, suit grade or None) of an on-foot person, or None for anything else."""
    from data.ships import FOOT_NPC_NAMES
    key = str(raw or "").strip().lower()
    if "suitai" not in key:
        return None
    base, _, grade = key.partition("_class")
    loc = str(localised or "").strip()
    name = (FOOT_NPC_NAMES.get(base) or FOOT_NPC_NAMES.get(key)
            or (loc if loc and not loc.startswith("$") else "")
            or base.replace("suitai", "").replace("_", " ").strip().title() or "Person")
    return name, (int(grade) if grade.isdigit() else None)


def mission_kind(name: str) -> str:
    """A mission's kind from its internal name: Mission_MassacreWing_name is
    "Massacre (wing)", Mission_OnFoot_Salvage_MB_name "On foot: Salvage"."""
    import re
    parts = [p for p in str(name or "").split("_") if p and p.lower() not in ("mission", "name")]
    if not parts:
        return UNKNOWN

    def words(tok: str) -> str:
        if tok == "AltruismCredits":
            return "Donation"
        wing = tok.endswith("Wing") and tok != "Wing"
        illegal = tok.endswith("Illegal") and tok != "Illegal"
        tok = tok[:-4] if wing else tok[:-7] if illegal else tok
        out = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", tok).capitalize()
        return out + (" (wing)" if wing else "") + (" (illegal)" if illegal else "")

    if parts[0] == "OnFoot" and len(parts) > 1:
        return f"On foot: {words(parts[1])}"
    return words(parts[0])


def mode_after(mode: str, ev: dict) -> str:
    """Where the commander is after ``ev``: "ship", "srv" or "foot"."""
    name = ev.get("event", "")
    if name == "Location":
        return "foot" if ev.get("OnFoot") else "srv" if ev.get("InSRV") else "ship"
    if name == "LoadGame":
        from data.ships import is_suit
        return "foot" if is_suit(ev.get("Ship") or "") else "ship"
    if name in ("LaunchSRV", "LaunchVessel"):
        return "srv"
    if name in ("DockSRV", "DockVessel", "Resurrect", "SRVDestroyed"):
        return "ship"
    if name == "Disembark":
        return "foot"
    if name == "Embark":
        return "srv" if ev.get("SRV") else "ship"
    return mode


#: Events that can change mode_after's answer.
MODE_EVENTS = ("Location", "LoadGame", "LaunchSRV", "LaunchVessel", "DockSRV", "DockVessel",
               "Resurrect", "SRVDestroyed", "Disembark", "Embark")


class MinedHold:
    """Refined tons, by commodity: in the ship's hold (it follows the commander
    from ship to ship, as cargo does on a swap), in the SRV, and in each
    carrier by its market id."""

    def __init__(self):
        self.ship: dict = {}
        self.srv: dict = {}
        self.carriers: dict = {}      # market id → {commodity: t}
        self.out: dict = {}           # commodity → {outcome: t}

    def _pool(self, where) -> dict:
        if where == "ship":
            return self.ship
        if where == "srv":
            return self.srv
        return self.carriers.setdefault(where, {})

    def _take(self, pool: dict, key: str, n: int) -> int:
        take = min(max(n, 0), pool.get(key, 0))
        if take:
            pool[key] -= take
            if not pool[key]:
                del pool[key]
        return take

    def leave(self, where, key: str, n: int, outcome: str) -> int:
        """Tons of ``key`` leaving ``where`` that were refined: at most what is held."""
        took = self._take(self._pool(where), key, n)
        if took:
            _add(self.out.setdefault(key, {}), outcome, took)
        return took

    def move(self, src, dst, key: str, n: int) -> int:
        took = self._take(self._pool(src), key, n)
        if took:
            _add(self._pool(dst), key, took)
        return took

    def refined(self, srv: bool, key: str) -> None:
        _add(self.srv if srv else self.ship, key)

    def srv_docked(self) -> None:
        for k in list(self.srv):
            self.move("srv", "ship", k, self.srv[k])

    def lost(self, srv_only: bool) -> None:
        for where in ("srv",) if srv_only else ("srv", "ship"):
            pool = self._pool(where)
            for k in list(pool):
                self.leave(where, k, pool[k], "Lost with the vessel")

    def aboard(self, srv: bool, inventory) -> None:
        """The hold as it reports in: refined tons beyond what is aboard have gone."""
        where = "srv" if srv else "ship"
        pool = self._pool(where)
        have: dict = {}
        for item in inventory or []:
            _add(have, commodity_key(item.get("Name")), _int(item.get("Count")))
        for k in list(pool):
            extra = pool[k] - have.get(k, 0)
            if extra > 0:
                self.leave(where, k, extra, "No longer aboard")

    def outcomes(self) -> dict:
        out: dict = {}
        for per in self.out.values():
            for k, n in per.items():
                _add(out, k, n)
        held = sum(self.ship.values()) + sum(self.srv.values())
        if held:
            out["Aboard now"] = held
        stored = sum(n for p in self.carriers.values() for n in p.values())
        if stored:
            out["In a carrier now"] = stored
        return {k: out[k] for k in OUTCOMES if out.get(k)}


class CareerDetail:
    def __init__(self):
        self.mode = "ship"             # ship | srv | foot
        self.system = ""
        self.ship = ""
        self.markets: dict = {}        # MarketID → "Station · System"
        self.docked = None             # MarketID while docked
        self.hold = MinedHold()
        self.cause = ""                # last event standing for a grant's cause
        self.sale = (0, 0)             # (tons sold, of them refined) of the last sale
        self.pp_total: dict = {}       # power → last TotalMerits
        self.pp: dict = {}             # power → {merits, activity, systems, first, last, rank}
        self.ship_kills = {"by_system": {}, "by_type": {}, "by_faction": {}}
        self.bonds = {"by_system": {}, "by_faction": {}}
        self.counts: dict = {}         # named single counts
        self.crimes = {"ship": {}, "foot": {}}
        self.srv = {"kills": {}, "launches": {}}
        self.foot = {"by_npc": {}, "by_grade": {}, "by_system": {}, "deaths": {},
                     "death_places": {}, "deployments": {}, "settlements": {},
                     "materials": {}, "suits": {}}
        self.mining = {"refined": {}, "by_system": {}, "by_vessel": {}, "sold": {},
                       "motherlodes": {}, "limpets": {}, "best_sale": None}
        self.trade = {"by_commodity": {}, "by_station": {}}
        self.explore = {"jumps": {}, "stars": {}, "bodies": {}, "codex": {}}
        self.seen_bodies: set = set()
        self.exobio = {"value": {}, "genus": {}, "systems": {}}
        self.missions = {"by_type": {}, "factions": {}, "sar": {}}
        self.engineering = {"crafts": {}, "synthesis": {}}

    # ── whereabouts ────────────────────────────────────────────────────────

    def _place(self, ev: dict, name: str) -> None:
        if name in ("FSDJump", "Location", "CarrierJump"):
            self.system = ev.get("StarSystem") or self.system
        if name in ("Docked", "Location", "CarrierJump") and ev.get("MarketID") and ev.get("StationName"):
            where = ev.get("StarSystem") or self.system
            self.markets[ev["MarketID"]] = (f"{ev['StationName']} · {where}" if where
                                            else str(ev["StationName"]))
        if name == "Docked":
            self.docked = ev.get("MarketID")
        elif name == "Undocked":
            self.docked = None
        if name == "Location":
            self.docked = ev.get("MarketID") if ev.get("Docked") else None
        elif name == "LoadGame":
            from data.ships import is_suit, target_display
            raw = ev.get("Ship") or ""
            if not is_suit(raw):
                self.ship = target_display(raw, ev.get("Ship_Localised")) or self.ship
        elif name == "Loadout":
            from data.ships import target_display
            self.ship = target_display(ev.get("Ship"), ev.get("Ship_Localised")) or self.ship
        elif name in ("DockSRV", "DockVessel"):
            self.hold.srv_docked()
        if name != "SRVDestroyed":         # _died and the SRVDestroyed branch read the mode first
            self.mode = mode_after(self.mode, ev)

    # ── events ─────────────────────────────────────────────────────────────

    def note(self, ev: dict) -> None:
        name = ev.get("event", "")
        if name not in EVENTS:
            return
        self._place(ev, name)
        if name == "PowerplayMerits":
            self._merits(ev)
        elif name in ("Powerplay", "PowerplayRank"):
            power = ev.get("Power") or ""
            if power and ev.get("Rank") is not None:
                p = self._power(power)
                p["rank"] = max(p["rank"], _int(ev.get("Rank")))
            if name == "Powerplay" and power and ev.get("Merits") is not None:
                self.pp_total[power] = _int(ev.get("Merits"))
        elif name == "MarketSell":
            self._sell(ev)
        elif name == "MiningRefined":
            self._refined(ev)
        elif name == "Bounty":
            self._bounty(ev)
        elif name == "FactionKillBond":
            cr = _int(ev.get("Reward"))
            if self.mode == "foot":
                _add2(self.counts.setdefault("foot_bonds", {}), "all", 1, cr)
            else:
                _add2(self.bonds["by_system"], self.system or UNKNOWN, 1, cr)
                fac = ev.get("AwardingFaction_Localised") or ev.get("AwardingFaction") or UNKNOWN
                _add2(self.bonds["by_faction"], fac, 1, cr)
        elif name == "CommitCrime":
            kind = str(ev.get("CrimeType") or UNKNOWN)
            _add(self.crimes["foot" if kind.startswith("onFoot") else "ship"], kind)
        elif name == "Died":
            self._died(ev)
        elif name == "SRVDestroyed":
            _add(self.counts, "srv_lost")
            self.hold.lost(True)
            self.mode = "ship"
        elif name == "FighterDestroyed":
            _add(self.counts, "fighters_lost")
        elif name == "Interdicted":
            _add(self.counts, "interdicted_submitted" if ev.get("Submitted") else "interdicted_fought")
        elif name == "EscapeInterdiction":
            _add(self.counts, "interdictions_escaped")
        elif name == "Interdiction":
            _add(self.counts, "interdicted_others" if ev.get("Success") else "interdictions_failed")
        elif name in ("LaunchSRV", "LaunchVessel"):
            from data.ships import resolve_vehicle_name
            raw = ev.get("SRVType") or ev.get("VesselType") or ""
            _add(self.srv["launches"], resolve_vehicle_name(
                raw, ev.get("SRVType_Localised") or ev.get("VesselType_Localised") or ""))
        elif name == "Disembark":
            if not ev.get("Taxi") and not ev.get("SRV"):
                _add(self.foot["deployments"], "planet" if ev.get("OnPlanet") else "station")
        elif name == "ApproachSettlement":
            _add(self.foot["settlements"], ev.get("Name_Localised") or ev.get("Name") or UNKNOWN)
        elif name == "CollectItems":
            _add(self.foot["materials"], ev.get("Name_Localised") or ev.get("Name") or UNKNOWN,
                 _int(ev.get("Count")) or 1)
        elif name == "SuitLoadout":
            from data.ships import suit_display
            _add(self.foot["suits"], suit_display(ev.get("SuitName"), ev.get("SuitName_Localised")))
        elif name == "ProspectedAsteroid":
            _add(self.counts, "prospected")
            if ev.get("MotherlodeMaterial"):
                _add(self.mining["motherlodes"], commodity_name(
                    ev["MotherlodeMaterial"], ev.get("MotherlodeMaterial_Localised", "")))
        elif name == "LaunchDrone":
            _add(self.mining["limpets"], str(ev.get("Type") or UNKNOWN))
        elif name == "CargoTransfer":
            self._transfer(ev)
        elif name == "CarrierDepositFuel":
            n = _int(ev.get("Amount"))
            n -= self.hold.leave("ship", "tritium", n, "Carrier fuel")
            if n and ev.get("CarrierID") is not None:
                self.hold.leave(ev["CarrierID"], "tritium", n, "Carrier fuel")
        elif name == "EjectCargo":
            self.hold.leave("srv" if self.mode == "srv" else "ship",
                            commodity_key(ev.get("Type")), _int(ev.get("Count")), "Ejected")
        elif name == "Cargo":
            vessel = str(ev.get("Vessel") or "Ship")
            if "Inventory" in ev:
                self.hold.aboard(vessel == "SRV", ev.get("Inventory"))
            elif _int(ev.get("Count")) == 0 and ev.get("Count") is not None:
                self.hold.aboard(vessel == "SRV", [])
        elif name == "FSDJump":
            ly = float(ev.get("JumpDist") or 0)
            cur = self.explore["jumps"].get(self.ship or UNKNOWN) or [0, 0.0]
            self.explore["jumps"][self.ship or UNKNOWN] = [cur[0] + 1, cur[1] + ly]
        elif name == "StartJump":
            if ev.get("JumpType") == "Hyperspace" and ev.get("StarClass"):
                _add(self.explore["stars"], ev["StarClass"])
        elif name == "CarrierJump":
            _add(self.counts, "carrier_jumps_aboard")
        elif name == "Scan":
            self._scan(ev)
        elif name == "SAAScanComplete":
            _add(self.counts, "dss_maps")
        elif name == "CodexEntry":
            _add(self.explore["codex"], ev.get("Category_Localised") or ev.get("Category") or UNKNOWN)
        elif name == "ScanOrganic":
            if ev.get("ScanType") == "Analyse":
                _add(self.exobio["genus"], ev.get("Genus_Localised") or ev.get("Genus") or UNKNOWN)
                _add(self.exobio["systems"], self.system or UNKNOWN)
        elif name == "SellOrganicData":
            for b in ev.get("BioData") or []:
                _add(self.exobio["value"], b.get("Species_Localised") or b.get("Species") or UNKNOWN,
                     _int(b.get("Value")) + _int(b.get("Bonus")))
        elif name == "MissionCompleted":
            self._mission_done(ev)
        elif name in ("MissionFailed", "MissionAbandoned"):
            kind = mission_kind(ev.get("Name"))
            cur = self.missions["by_type"].get(kind) or [0, 0, 0]
            cur[1 if name == "MissionFailed" else 2] += 1
            self.missions["by_type"][kind] = cur
        elif name == "SearchAndRescue":
            _add(self.missions["sar"], ev.get("Name_Localised") or commodity_name(ev.get("Name")),
                 _int(ev.get("Count")) or 1)
        elif name == "EngineerCraft":
            _add(self.engineering["crafts"], str(ev.get("BlueprintName") or UNKNOWN))
        elif name == "Synthesis":
            _add(self.engineering["synthesis"], str(ev.get("Name") or UNKNOWN))
        if name in PP_CAUSE:
            self.cause = name
        elif name in PP_BREAK:
            self.cause = ""

    def _transfer(self, ev: dict) -> None:
        """Cargo moved between the ship and the SRV beside it, or the carrier
        docked at: toship is from the SRV while in it, else from the carrier."""
        for t in ev.get("Transfers") or []:
            way = str(t.get("Direction", "")).lower()
            key, n = commodity_key(t.get("Type")), _int(t.get("Count"))
            if way == "tosrv":
                self.hold.move("ship", "srv", key, n)
            elif way == "toship" and self.mode == "srv":
                self.hold.move("srv", "ship", key, n)
            elif way == "toship" and self.docked is not None:
                self.hold.move(self.docked, "ship", key, n)
            elif way == "tocarrier":
                if self.docked is not None:
                    self.hold.move("ship", self.docked, key, n)
                else:
                    self.hold.leave("ship", key, n, "No longer aboard")

    def _power(self, power: str) -> dict:
        return self.pp.setdefault(power, {"merits": 0, "activity": {}, "systems": {},
                                          "first": "", "last": "", "rank": 0})

    def _merits(self, ev: dict) -> None:
        power = ev.get("Power") or ""
        gained = _int(ev.get("MeritsGained"))
        total = ev.get("TotalMerits")
        if not power or gained <= 0:
            return
        if total is not None:
            if self.pp_total.get(power) == _int(total):
                return                          # the same grant written again
            self.pp_total[power] = _int(total)
        p = self._power(power)
        p["merits"] += gained
        _add(p["systems"], self.system or UNKNOWN, gained)
        ts = str(ev.get("timestamp") or "")
        p["first"] = p["first"] or ts
        p["last"] = ts or p["last"]
        act = PP_CAUSE.get(self.cause, UNKNOWN)
        if self.cause == "MarketSell":
            sold, mined = self.sale
            mine = round(gained * mined / sold) if sold else 0
            if mine:
                _add(p["activity"], "Mining", mine)
            if gained - mine:
                _add(p["activity"], "Trade", gained - mine)
            return
        _add(p["activity"], act, gained)

    def _refined(self, ev: dict) -> None:
        key = commodity_key(ev.get("Type"))
        nm = commodity_name(ev.get("Type"), ev.get("Type_Localised", ""))
        srv = self.mode == "srv"
        self.hold.refined(srv, key)
        _add(self.mining["refined"], nm)
        _add(self.mining["by_system"], self.system or UNKNOWN)
        _add(self.mining["by_vessel"], "Rhino (SRV)" if srv else (self.ship or UNKNOWN))

    def _sell(self, ev: dict) -> None:
        key = commodity_key(ev.get("Type"))
        nm = commodity_name(ev.get("Type"), ev.get("Type_Localised", ""))
        cnt, total = _int(ev.get("Count")), _int(ev.get("TotalSale"))
        mined = self.hold.leave("ship", key, cnt, "Sold")
        self.sale = (cnt, mined)
        if not cnt:
            return
        mined_cr = round(total * mined / cnt)
        if mined:
            _add2(self.mining["sold"], nm, mined, mined_cr)
            best = self.mining["best_sale"]
            if best is None or mined_cr > best[0]:
                self.mining["best_sale"] = [mined_cr, nm, mined]
        bought = cnt - mined
        if bought:
            revenue = total - mined_cr
            profit = revenue - _int(ev.get("AvgPricePaid")) * cnt
            cur = self.trade["by_commodity"].get(nm) or [0, 0, 0]
            self.trade["by_commodity"][nm] = [cur[0] + bought, cur[1] + revenue, cur[2] + profit]
            where = self.markets.get(ev.get("MarketID")) or "Unknown market"
            _add(self.trade["by_station"], where, profit)

    def _bounty(self, ev: dict) -> None:
        from data.ships import target_display
        cr = _int(ev.get("TotalReward") or ev.get("Reward"))
        fac = ev.get("VictimFaction_Localised") or ev.get("VictimFaction") or UNKNOWN
        npc = foot_npc(ev.get("Target"), ev.get("Target_Localised", ""))
        if npc is not None:
            kind, grade = npc
            _add2(self.counts.setdefault("foot_kills", {}), "all", 1, cr)
            _add(self.foot["by_npc"], kind)
            _add(self.foot["by_grade"], grade if grade is not None else 0)
            _add(self.foot["by_system"], self.system or UNKNOWN)
            return
        target = target_display(ev.get("Target"), ev.get("Target_Localised")) or UNKNOWN
        if self.mode == "srv":
            _add2(self.srv["kills"], target, 1, cr)
            return
        _add2(self.ship_kills["by_system"], self.system or UNKNOWN, 1, cr)
        _add2(self.ship_kills["by_type"], target, 1, cr)
        _add(self.ship_kills["by_faction"], fac)

    def _died(self, ev: dict) -> None:
        if self.mode == "foot":
            killer = ev.get("KillerShip") or ((ev.get("Killers") or [{}])[0].get("Ship")) or ""
            npc = foot_npc(killer)
            label = (f"{npc[0]} G{npc[1]}" if npc and npc[1] is not None
                     else npc[0] if npc else (ev.get("KillerName_Localised") or UNKNOWN))
            _add(self.foot["deaths"], label)
            _add(self.foot["death_places"], self.system or UNKNOWN)
            return
        _add(self.counts, "srv_lost" if self.mode == "srv" else "ships_lost")
        self.hold.lost(self.mode == "srv")

    def _scan(self, ev: dict) -> None:
        pc = ev.get("PlanetClass")
        key = (ev.get("SystemAddress"), ev.get("BodyID"))
        if not pc or None in key or key in self.seen_bodies:
            return
        self.seen_bodies.add(key)
        cur = self.explore["bodies"].get(pc) or [0, 0]
        self.explore["bodies"][pc] = [cur[0] + 1, cur[1] + (0 if ev.get("WasDiscovered", True) else 1)]
        if str(ev.get("TerraformState") or "").lower() == "terraformable":
            _add(self.counts, "terraformable")

    def _mission_done(self, ev: dict) -> None:
        kind = mission_kind(ev.get("Name"))
        cur = self.missions["by_type"].get(kind) or [0, 0, 0]
        cur[0] += 1
        self.missions["by_type"][kind] = cur
        _add(self.missions["factions"], ev.get("Faction") or UNKNOWN)
        if ev.get("Commodity") and ev.get("Count"):
            self.hold.leave("ship", commodity_key(ev["Commodity"]), _int(ev["Count"]),
                            "Handed to missions")

    # ── figures ────────────────────────────────────────────────────────────

    def result(self) -> dict:
        def top(d: dict, key=lambda kv: kv[1]) -> dict:
            return dict(sorted(d.items(), key=lambda kv: (-_num(key(kv)), str(kv[0]))))

        first = lambda kv: kv[1][0] if isinstance(kv[1], list) else kv[1]  # noqa: E731
        pp = {}
        for power, p in self.pp.items():
            pp[power] = {**p, "activity": top(p["activity"]), "systems": top(p["systems"])}
        return {
            "powerplay": dict(sorted(pp.items(), key=lambda kv: -kv[1]["merits"])),
            "ship_combat": {
                "by_system": top(self.ship_kills["by_system"], first),
                "by_type": top(self.ship_kills["by_type"], first),
                "by_faction": top(self.ship_kills["by_faction"]),
                "bonds_by_system": top(self.bonds["by_system"], first),
                "bonds_by_faction": top(self.bonds["by_faction"], first),
                "crimes": top(self.crimes["ship"]),
            },
            "ground": {
                "by_npc": top(self.foot["by_npc"]),
                "by_grade": dict(sorted(self.foot["by_grade"].items(),
                                        key=lambda kv: (kv[0] == 0, kv[0]))),
                "by_system": top(self.foot["by_system"]),
                "deaths": top(self.foot["deaths"]),
                "death_places": top(self.foot["death_places"]),
                "crimes": top(self.crimes["foot"]),
                "deployments": dict(self.foot["deployments"]),
                "srv_kills": top(self.srv["kills"], first),
                "srv_launches": top(self.srv["launches"]),
            },
            "mining": {
                "refined": top(self.mining["refined"]),
                "by_system": top(self.mining["by_system"]),
                "by_vessel": top(self.mining["by_vessel"]),
                "sold": dict(self.mining["sold"]),
                "outcomes": self.hold.outcomes(),
                "motherlodes": top(self.mining["motherlodes"]),
                "limpets": top(self.mining["limpets"]),
                "best_sale": self.mining["best_sale"],
            },
            "trade": {
                "by_commodity": top(self.trade["by_commodity"], lambda kv: kv[1][2]),
                "by_station": top(self.trade["by_station"]),
            },
            "explore": {
                "jumps": top(self.explore["jumps"], first),
                "stars": top(self.explore["stars"]),
                "bodies": top(self.explore["bodies"], first),
                "codex": top(self.explore["codex"]),
            },
            "exobio": {k: top(v) for k, v in self.exobio.items()},
            "missions": {
                "by_type": top(self.missions["by_type"], first),
                "factions": top(self.missions["factions"]),
                "sar": top(self.missions["sar"]),
            },
            "on_foot": {k: top(self.foot[k]) for k in ("settlements", "materials", "suits")},
            "engineering": {k: top(v) for k, v in self.engineering.items()},
            "counts": {k: (v if not isinstance(v, dict) else v.get("all", [0, 0]))
                       for k, v in self.counts.items()},
        }


def _num(v) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0

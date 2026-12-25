"""core/combat_zones.py — Conflict zones from the journal: the war, the zone, the outing.

No journal event says "you entered a conflict zone" or "you won it". What
the journal does say:

    a ship zone     SupercruiseDestinationDrop to a $Warzone_PointRace_<Low|Med|High>
                    signal; FactionKillBond while there
    a ground zone   FactionKillBond on foot, DropshipDeploy (each drop into
                    the zone), ApproachSettlement at a settlement whose faction
                    is at war
    the war         Location and FSDJump list the system's Conflicts: both
                    factions, what each has at stake, days won, active or pending
    the outing      Died (and what killed you), Resurrect, ShieldState on foot,
                    UseConsumable, grenades leaving the backpack, SuitLoadout

A zone ends at the next supercruise entry or jump. The result is never
known: the game's own conflict-zone counters in Statistics stay at 0 for
both kinds of zone in every journal seen so far, so a zone is reported as
played, never as won or lost.
"""
from __future__ import annotations

import re
import time
from collections import Counter

#: $Warzone_PointRace_<x> → intensity.
INTENSITY = {"low": "Low", "med": "Medium", "high": "High"}

#: Consumables counted on foot: internal name → shown name.
CONSUMABLES = (("healthpack", "Medkits"), ("energycell", "Energy cells"),
               ("amm_grenade_frag", "Frag grenades"), ("amm_grenade_emp", "Shield disruptors"),
               ("amm_grenade_shield", "Shield projectors"), ("bypass", "E-breaches"))
GRENADES = ("amm_grenade_frag", "amm_grenade_emp", "amm_grenade_shield")

#: Factions at war in a settlement's StationFaction.FactionState.
WAR_STATES = ("war", "civilwar", "civil war")

#: How many finished zones are kept.
HISTORY = 200

#: Back at the same settlement within this long, a ground zone carries on:
#: dying and flying back in is part of the same fight.
RESUME_S = 15 * 60

#: AI suit names in Died.KillerShip → a short name.
_KILLER = re.compile(r"^(assault|ranged|close|heavy|light)?suitai(?:_class(\d))?", re.I)
_KILLER_NAME = {"assault": "Assault", "ranged": "Sniper", "close": "Close quarters",
                "heavy": "Heavy", "light": "Light"}


def intensity(signal_type: str) -> str | None:
    """Intensity of a $Warzone_PointRace_<x> signal, or None for any other."""
    m = re.search(r"Warzone_PointRace_(Low|Med|High)", str(signal_type or ""), re.I)
    return INTENSITY[m.group(1).lower()] if m else None


def killer(raw: str) -> str:
    """What killed you, from Died.KillerShip: "Assault G5"."""
    m = _KILLER.match(str(raw or ""))
    if not m:
        return str(raw or "unknown")
    name = _KILLER_NAME.get((m.group(1) or "").lower(), "Soldier")
    return f"{name} G{m.group(2)}" if m.group(2) else name


def conflicts(event: dict) -> list[dict]:
    """The system's wars, from Location or FSDJump."""
    out = []
    for c in event.get("Conflicts") or []:
        f1, f2 = c.get("Faction1") or {}, c.get("Faction2") or {}
        out.append({"type": c.get("WarType") or "war", "status": c.get("Status") or "",
                    "sides": [{"name": f1.get("Name", ""), "stake": f1.get("Stake", ""),
                               "won": int(f1.get("WonDays", 0) or 0)},
                              {"name": f2.get("Name", ""), "stake": f2.get("Stake", ""),
                               "won": int(f2.get("WonDays", 0) or 0)}]})
    return out


def war_for(wars: list[dict], faction: str) -> dict | None:
    """The war ``faction`` is in, from ``wars``."""
    for w in wars:
        if any(s["name"] == faction for s in w["sides"]):
            return w
    return None


class Zone:
    """One zone played: where, which side, and what happened."""

    def __init__(self, kind: str, system: str, place: str, level: str | None,
                 ts: float) -> None:
        self.kind = kind                  # "ship" or "ground"
        self.system = system
        self.place = place                # the settlement, or the signal's name
        self.level = level                # ship zones: Low, Medium or High
        self.started = ts
        self.ended: float | None = None
        self.kills = 0
        self.bonds = 0
        self.side = Counter()             # awarding factions
        self.enemy = Counter()            # victim factions
        self.drops = 0
        self.deaths = 0
        self.killers: list[str] = []
        self.shield_breaks = 0
        self.used = Counter()             # consumables used in the zone

    def side_name(self) -> str:
        return self.side.most_common(1)[0][0] if self.side else ""

    def enemy_name(self) -> str:
        return self.enemy.most_common(1)[0][0] if self.enemy else ""

    def minutes(self, now: float) -> float:
        return max(0.0, ((self.ended or now) - self.started) / 60.0)

    def to_dict(self) -> dict:
        return {"kind": self.kind, "system": self.system, "place": self.place,
                "level": self.level, "started": self.started, "ended": self.ended,
                "kills": self.kills, "bonds": self.bonds, "side": self.side_name(),
                "enemy": self.enemy_name(), "drops": self.drops, "deaths": self.deaths,
                "killers": list(self.killers), "shield_breaks": self.shield_breaks,
                "used": dict(self.used)}


class Tracker:
    """Follows the journal; ``zone`` is the zone being played, if any."""

    def __init__(self) -> None:
        self.system = ""
        self.wars: list[dict] = []
        self.settlement: dict | None = None    # {"name", "faction", "war"}
        self.drop: str | None = None           # the signal dropped at, in supercruise
        self.on_foot = False
        self.zone: Zone | None = None
        self.finished: list[dict] = []
        self.backpack = Counter()
        self.suit: dict | None = None
        self.soldier: int | None = None        # from Promotion
        self._last: Zone | None = None
        self.out = False                       # out of the ship: on foot or in an SRV
        self.outing = Counter()                # kills, bounty, murders since leaving the ship

    # ── the journal ─────────────────────────────────────────────────────────

    def feed(self, event: dict, ts: float | None = None) -> str | None:
        """Take one event. Returns "start" or "end" when a zone starts or ends."""
        name = event.get("event")
        ts = ts if ts is not None else _ts(event)
        out = None
        if name in ("Location", "FSDJump", "CarrierJump"):
            if name != "Location" or event.get("StarSystem") != self.system:
                out = self._end(ts)
            self.system = event.get("StarSystem", self.system)
            self.wars = conflicts(event)
            if name == "Location":
                self.on_foot = bool(event.get("OnFoot"))
                if self.on_foot and not self.out:
                    self._leave_ship()
            else:
                self.settlement = None
        elif name == "SupercruiseEntry":
            out = self._end(ts)
            self.drop = None
            self.settlement = None
        elif name == "SupercruiseDestinationDrop":
            self.drop = event.get("Type_Localised") or event.get("Type") or ""
            level = intensity(event.get("Type", ""))
            if level:
                out = self._start("ship", self.drop, level, ts)
        elif name == "ApproachSettlement":
            fac = event.get("StationFaction") or {}
            state = str(fac.get("FactionState", "")).lower()
            self.settlement = {"name": event.get("Name", ""), "faction": fac.get("Name", ""),
                               "war": state in WAR_STATES}
        elif name == "Disembark":
            self.on_foot = True
            if not event.get("SRV"):
                self._leave_ship()
        elif name == "Embark":
            self.on_foot = False
            if not event.get("SRV"):
                self.out = False
        elif name in ("LaunchSRV", "LaunchVessel"):
            self._leave_ship()
        elif name == "Bounty":
            if self.out:
                self.outing["kills"] += 1
                self.outing["bounty"] += int(event.get("TotalReward") or sum(
                    int(r.get("Reward", 0) or 0) for r in event.get("Rewards") or [])
                    or event.get("Reward") or 0)
        elif name == "CommitCrime":
            if self.out and "murder" in str(event.get("CrimeType", "")).lower():
                self.outing["murders"] += 1
        elif name == "DropshipDeploy":
            self.on_foot = True
            self._leave_ship()
            out = self._ground(ts)
            self.zone.drops += 1
        elif name == "FactionKillBond":
            if self.zone is None:
                out = self._ground(ts) if self.on_foot else self._start(
                    "ship", self.drop or "Combat bonds", intensity(self.drop or ""), ts)
            z = self.zone
            z.kills += 1
            z.bonds += int(event.get("Reward", 0) or 0)
            if event.get("AwardingFaction"):
                z.side[event["AwardingFaction"]] += 1
            if event.get("VictimFaction"):
                z.enemy[event["VictimFaction"]] += 1
        elif name == "Died":
            if self.zone is not None:
                self.zone.deaths += 1
                self.zone.killers.append(killer(event.get("KillerShip", "")))
        elif name == "ShieldState":
            if self.on_foot and self.zone is not None and not event.get("ShieldsUp"):
                self.zone.shield_breaks += 1
        elif name == "Backpack":
            self.backpack = Counter({c.get("Name", "").lower(): int(c.get("Count", 0) or 0)
                                     for c in event.get("Consumables") or []})
        elif name == "BackpackChange":
            for c in event.get("Added") or []:
                if c.get("Type") == "Consumable":
                    self.backpack[c.get("Name", "").lower()] += int(c.get("Count", 0) or 0)
            for c in event.get("Removed") or []:
                if c.get("Type") == "Consumable":
                    key = c.get("Name", "").lower()
                    n = int(c.get("Count", 0) or 0)
                    self.backpack[key] = max(0, self.backpack[key] - n)
                    # Grenades leave the backpack thrown; medkits and cells
                    # say UseConsumable as well, and are counted there.
                    if key in GRENADES and self.zone is not None:
                        self.zone.used[key] += n
        elif name == "UseConsumable":
            key = str(event.get("Name", "")).lower()
            if self.zone is not None and key not in GRENADES:
                self.zone.used[key] += 1
        elif name == "SuitLoadout":
            self.suit = {"suit": event.get("SuitName", ""),
                         "loadout": event.get("LoadoutName", ""),
                         "mods": list(event.get("SuitMods") or []),
                         "weapons": [{"name": m.get("ModuleName_Localised") or m.get("ModuleName", ""),
                                      "grade": m.get("Class"),
                                      "mods": list(m.get("WeaponMods") or [])}
                                     for m in event.get("Modules") or []]}
        elif name == "Promotion" and "Soldier" in event:
            self.soldier = int(event["Soldier"])
        return out

    def _leave_ship(self) -> None:
        self.out = True
        self.outing = Counter()

    def _start(self, kind: str, place: str, level: str | None, ts: float) -> str:
        out = "start"
        if self.zone is not None:
            self._end(ts)
        self.zone = Zone(kind, self.system, place, level, ts)
        return out

    def _ground(self, ts: float) -> str | None:
        """The ground zone being played, started if none is."""
        if self.zone is not None and self.zone.kind == "ground":
            return None
        s = self.settlement or {}
        place = s.get("name") or "Settlement"
        last = self._last
        if (last is not None and last.kind == "ground" and last.system == self.system
                and last.place == place and ts - (last.ended or ts) <= RESUME_S):
            last.ended = None
            self.finished.pop()
            self.zone, self._last = last, None
            return "start"
        return self._start("ground", place, None, ts)

    def _end(self, ts: float) -> str | None:
        if self.zone is None:
            return None
        self.zone.ended = ts
        self.finished.append(self.zone.to_dict())
        del self.finished[:-HISTORY]
        self._last, self.zone = self.zone, None
        return "end"

    # ── what the panel shows ────────────────────────────────────────────────

    def war(self) -> dict | None:
        """The war the zone is part of: the side's, else the settlement's."""
        if self.zone is not None and self.zone.side_name():
            w = war_for(self.wars, self.zone.side_name())
            if w:
                return w
        if self.settlement and self.settlement.get("faction"):
            return war_for(self.wars, self.settlement["faction"])
        return None

    def likely_ground_zone(self) -> bool:
        """At a settlement whose faction is at war, before a kill says so."""
        return bool(self.settlement and self.settlement.get("war"))


def _ts(event: dict) -> float:
    from core.surface_survey import parse_journal_ts
    return parse_journal_ts(event.get("timestamp", "")) or time.time()

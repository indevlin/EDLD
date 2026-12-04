"""core/armory.py — the commander's suits, weapons and loadouts, from the
journals, and the on-foot recipes a change to them amounts to.

Gear is keyed "suit:<SuitID>" and "weapon:<SuitModuleID>", each
{"kind", "base", "cls", "mods", "name"}: ``base`` the journal's model name
without its class, ``mods`` the journal's mod codes. A class step or a mod
seen on an item is a recipe in data/onfoot_recipes.py.
"""
from __future__ import annotations

import re

EVENTS = ("BuySuit", "SellSuit", "UpgradeSuit", "BuyWeapon", "SellWeapon",
          "UpgradeWeapon", "SuitLoadout", "SwitchSuitLoadout", "CreateSuitLoadout",
          "DeleteSuitLoadout", "RenameSuitLoadout", "LoadoutEquipModule",
          "LoadoutRemoveModule")

#: Journal mod code fragment → the mod's name, first match wins.
_MODS = (
    ("headshot", "Headshot damage"), ("accuracy", "Higher accuracy"),
    ("nightvision", "Night vision"), ("melee", "Added melee damage"),
    ("shieldregen", "Faster shield regen"), ("jump", "Improved jump assist"),
    ("movement", "Combat movement speed"),
    ("suppression_unpressurised", "Noise suppressor"),
    ("suppression_pressurised", "Audio Masking"),
    ("backpackreload", "Stowed reloading"), ("stowed", "Stowed reloading"),
    ("handling", "Faster handling"), ("stability", "Stability"),
    ("clipsize", "Magazine size"), ("magazine", "Magazine size"),
    ("reload", "Reload speed"), ("scope", "Scope"), ("range", "Greater range"),
    ("radar", "Enhanced tracking"), ("tracking", "Enhanced tracking"),
    ("toolbattery", "Reduced tool battery consumption"),
    ("reducedtool", "Reduced tool battery consumption"),
    ("batterycapacity", "Improved battery capacity"),
    ("improvedbattery", "Improved battery capacity"),
    ("backpackcapacity", "Extra backpack capacity"), ("ammo", "Extra ammo capacity"),
    ("sprint", "Increased sprint duration"), ("footsteps", "Quieter footsteps"),
    ("o2", "Increased air reserves"), ("airreserve", "Increased air reserves"),
    ("armour", "Damage resistance"),
)
_TYPED = {"Greater range": "GREATER_RANGE", "Headshot damage": "HEADSHOT_DAMAGE",
          "Higher accuracy": "HIGHER_ACCURACY"}
SUIT_FAMILY = {"explorationsuit": "ARTEMIS", "utilitysuit": "MAVERICK",
               "tacticalsuit": "DOMINATOR"}
WEAPON_NAMES = {
    "wpn_m_assaultrifle_kinetic_fauto": "Karma AR-50",
    "wpn_m_submachinegun_kinetic_fauto": "Karma C-44",
    "wpn_m_launcher_rocket_sauto": "Karma L-6",
    "wpn_s_pistol_kinetic_sauto": "Karma P-15",
    "wpn_m_assaultrifle_laser_fauto": "TK Aphelion",
    "wpn_m_submachinegun_laser_fauto": "TK Eclipse",
    "wpn_s_pistol_laser_sauto": "TK Zenith",
    "wpn_m_sniper_plasma_charged": "Manticore Executioner",
    "wpn_m_shotgun_plasma_doublebarrel": "Manticore Intimidator",
    "wpn_m_assaultrifle_plasma_fauto": "Manticore Oppressor",
    "wpn_s_pistol_plasma_charged": "Manticore Tormentor",
}


def mod_name(code: str) -> str:
    """A journal mod code's name; the code itself when it is not known."""
    c = (code or "").lower()
    for key, name in _MODS:
        if key in c:
            return name
    return code


def split_class(name: str) -> tuple[str, int | None]:
    m = re.match(r"(.*?)_class(\d)$", (name or "").lower())
    return (m.group(1), int(m.group(2))) if m else ((name or "").lower(), None)


def weapon_family(base: str) -> tuple[str, str]:
    """(upgrade family, damage type) of a weapon model."""
    if "laser" in base:
        return "TK", "LASER"
    if "plasma" in base:
        return "MANTICORE", "PLASMA"
    return "KARMA", "KINETIC"


def step_recipe(item: dict, cls: int) -> str | None:
    """The recipe that raises ``item`` to class ``cls``."""
    if item.get("kind") == "suit":
        fam = SUIT_FAMILY.get(item.get("base", ""))
        return f"{fam}_SUIT_GRADE_{cls - 1}_{cls}" if fam else None
    return f"{weapon_family(item.get('base', ''))[0]}_{cls - 1}_{cls}"


def mod_recipe(item: dict, code: str) -> str | None:
    name = mod_name(code)
    if name == code:
        return None
    if name in _TYPED:
        return f"{_TYPED[name]}_{weapon_family(item.get('base', ''))[1]}"
    return re.sub(r"[^A-Z]+", "_", name.upper()).strip("_")


def recipe_label(r: str) -> str:
    m = re.match(r"(ARTEMIS|MAVERICK|DOMINATOR)_SUIT_GRADE_(\d)_(\d)$", r)
    if m:
        return f"{m.group(1).title()} suit class {m.group(2)}→{m.group(3)}"
    m = re.match(r"(KARMA|TK|MANTICORE)_(\d)_(\d)$", r)
    if m:
        fam = {"TK": "Takada"}.get(m.group(1), m.group(1).title())
        return f"{fam} weapon class {m.group(2)}→{m.group(3)}"
    m = re.match(r"(GREATER_RANGE|HEADSHOT_DAMAGE|HIGHER_ACCURACY)_(KINETIC|LASER|PLASMA)$", r)
    if m:
        return f"{m.group(1).replace('_', ' ').capitalize()} ({m.group(2).lower()})"
    return r.replace("_", " ").capitalize()


def item_name(item: dict) -> str:
    from data.ships import suit_display
    if item.get("kind") == "suit":
        return suit_display(item.get("base", ""))
    return item.get("name") or WEAPON_NAMES.get(item.get("base", ""), item.get("base", ""))


class Gear:
    """Suits, weapons and loadouts as the journal events leave them."""

    def __init__(self) -> None:
        self.items: dict[str, dict] = {}
        self.loadouts: dict[str, dict] = {}

    def _suit(self, sid, name=None, mods=None, cls=None) -> dict | None:
        if sid is None:
            return None
        it = self.items.setdefault(f"suit:{sid}", {"kind": "suit", "base": "", "cls": 1,
                                                  "mods": []})
        if name:
            base, c = split_class(name)
            it["base"] = base
            if c:
                it["cls"] = max(it["cls"], c)
        if cls:
            it["cls"] = max(it["cls"], int(cls))
        if mods is not None:
            it["mods"] = list(mods)
        return it

    def _weapon(self, row: dict) -> dict | None:
        wid = row.get("SuitModuleID")
        name = (row.get("ModuleName") or row.get("Name") or "").lower()
        if wid is None or (name and not name.startswith("wpn_")):
            return None
        it = self.items.setdefault(f"weapon:{wid}", {"kind": "weapon", "base": name, "cls": 1,
                                                    "mods": []})
        if name:
            it["base"] = name
        local = row.get("ModuleName_Localised") or row.get("Name_Localised")
        if local and not str(local).startswith("$"):
            it["name"] = local
        if row.get("Class"):
            it["cls"] = max(it["cls"], int(row["Class"]))
        if "WeaponMods" in row:
            it["mods"] = list(row.get("WeaponMods") or [])
        return it

    def apply(self, ev: dict) -> bool:
        """Apply one event; whether it was one of EVENTS."""
        e = ev.get("event")
        if e == "BuySuit":
            self._suit(ev.get("SuitID"), ev.get("Name"), ev.get("SuitMods") or [], ev.get("Class"))
        elif e == "SellSuit":
            self.items.pop(f"suit:{ev.get('SuitID')}", None)
            sid = str(ev.get("SuitID"))
            for k in [k for k, lo in self.loadouts.items() if lo.get("suit") == sid]:
                del self.loadouts[k]
        elif e == "UpgradeSuit":
            self._suit(ev.get("SuitID"), ev.get("Name"), cls=ev.get("Class"))
        elif e == "BuyWeapon":
            self._weapon(ev)
        elif e == "SellWeapon":
            self.items.pop(f"weapon:{ev.get('SuitModuleID')}", None)
        elif e == "UpgradeWeapon":
            self._weapon(ev)
        elif e in ("SuitLoadout", "SwitchSuitLoadout", "CreateSuitLoadout"):
            self._suit(ev.get("SuitID"), ev.get("SuitName"),
                       ev.get("SuitMods") if "SuitMods" in ev else None)
            slots = {}
            for m in ev.get("Modules") or []:
                if self._weapon(m) is not None and m.get("SlotName"):
                    slots[m["SlotName"]] = f"weapon:{m.get('SuitModuleID')}"
            if ev.get("LoadoutID") is not None:
                self.loadouts[str(ev["LoadoutID"])] = {
                    "name": ev.get("LoadoutName", ""), "suit": str(ev.get("SuitID")),
                    "slots": slots}
        elif e == "DeleteSuitLoadout":
            self.loadouts.pop(str(ev.get("LoadoutID")), None)
        elif e == "RenameSuitLoadout":
            lo = self.loadouts.get(str(ev.get("LoadoutID")))
            if lo is not None:
                lo["name"] = ev.get("LoadoutName", lo["name"])
        elif e == "LoadoutEquipModule":
            self._weapon(ev)
            lo = self.loadouts.get(str(ev.get("LoadoutID")))
            if lo is not None and ev.get("SlotName"):
                lo["slots"][ev["SlotName"]] = f"weapon:{ev.get('SuitModuleID')}"
        elif e == "LoadoutRemoveModule":
            lo = self.loadouts.get(str(ev.get("LoadoutID")))
            if lo is not None:
                lo["slots"].pop(ev.get("SlotName", ""), None)
        else:
            return False
        return True

    def snapshot(self) -> dict[str, dict]:
        return {k: {"cls": v["cls"], "mods": sorted(v["mods"])} for k, v in self.items.items()}

    def work_since(self, before: dict[str, dict]) -> list[tuple[str, str]]:
        """(item key, recipe) for every class step and mod gained since
        ``before``; an item not in ``before`` is new, not work done."""
        out: list[tuple[str, str]] = []
        for key, it in self.items.items():
            was = before.get(key)
            if was is None:
                continue
            for c in range(int(was["cls"]) + 1, int(it["cls"]) + 1):
                r = step_recipe(it, c)
                if r:
                    out.append((key, r))
            for m in set(it["mods"]) - set(was.get("mods") or []):
                r = mod_recipe(it, m)
                if r:
                    out.append((key, r))
        return out

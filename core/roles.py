"""core/roles.py — The Role slot on the rail: what it shows, and each ship's role.

The slot keeps its place on the rail and its shortcut; what it holds follows
what the commander is doing:

    in an SRV or on foot    Surface (core/surface_modes.py has its modes)
    in a ship               that ship's role: Mining, Exploration or Trade
    a ship with no role     a prompt to give it one

A ship's role is guessed from its fitting until the commander sets one, and
what the commander sets stays until changed. A view picked by hand on the
panel holds until the commander changes ship or gets in or out of something.

``ROLE_WORD`` is how the slot is named on the rail and in the docs' wording:
the one place it is written.
"""
from __future__ import annotations

ROLE_WORD = "Role"

#: Roles a ship can have, and what the slot shows for each.
ROLES = (("mining", "Mining"), ("exploration", "Exploration"), ("trade", "Trade"))
ROLE_LABEL = dict(ROLES)

#: Views the slot can show: a ship role, or Surface.
VIEWS = (("surface", "Surface"),) + ROLES
VIEW_LABEL = dict(VIEWS)

#: The windows each view draws, and the wire groups EDAM shows for it.
VIEW_WINDOWS = {"surface": "surface", "mining": "mining", "exploration": "exploration",
                "trade": "trade"}
VIEW_GROUPS = {"surface": ("surface",), "mining": ("mining",),
               "exploration": ("exploration",), "trade": ("trade",)}

#: Fitting that marks a role, by the module's internal name.
_MINING = ("hpt_mininglaser", "hpt_mining_", "int_refinery", "int_dronecontrol_prospector")
_EXPLORE = ("int_detailedsurfacescanner",)
_WEAPON = ("hpt_pulselaser", "hpt_beamlaser", "hpt_pulselaserburst", "hpt_multicannon",
           "hpt_cannon", "hpt_railgun", "hpt_plasmaaccelerator", "hpt_slugshot",
           "hpt_dumbfiremissilerack", "hpt_basicmissilerack", "hpt_drunkmissilerack",
           "hpt_minelauncher", "hpt_advancedtorppylon", "hpt_atdumbfiremissile",
           "hpt_atmulticannon", "hpt_flakmortar", "hpt_guardian_", "hpt_causticmissile",
           "hpt_flechettelauncher", "hpt_plasmashockcannon")
#: Cargo, in tons, from which a ship with no mining or exploring fit trades.
TRADE_CARGO_T = 100


def _names(modules) -> list[str]:
    out = []
    for m in modules or []:
        n = m.get("name_internal") or m.get("Item") or "" if isinstance(m, dict) else ""
        out.append(str(n).lower())
    return out


def guess(modules, cargo_capacity: int = 0) -> str:
    """The role a fitting suggests, or "" for none.

    Mining tools or a refinery mean mining. A detailed surface scanner on a
    ship with no weapons means exploring. A big hold on anything else means
    trading. A guess only: the commander's own choice replaces it.
    """
    names = _names(modules)
    if any(n.startswith(p) for n in names for p in _MINING):
        return "mining"
    armed = any(n.startswith(p) for n in names for p in _WEAPON)
    if not armed and any(n.startswith(p) for n in names for p in _EXPLORE):
        return "exploration"
    if not armed and int(cargo_capacity or 0) >= TRADE_CARGO_T:
        return "trade"
    return ""


def label(view: str) -> str:
    """The rail pill: ROLE, or ROLE: MINING."""
    name = VIEW_LABEL.get(view, "")
    return f"{ROLE_WORD}: {name}".upper() if name else ROLE_WORD.upper()


def view_for(situation: str, ship_role: str) -> str:
    """Surface out of the ship; the ship's role in it ("" for none)."""
    if situation and situation != "ship":
        return "surface"
    return ship_role if ship_role in ROLE_LABEL else ""

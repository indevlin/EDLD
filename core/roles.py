"""core/roles.py — The Role slot on the rail: the role, and what it shows.

The role is the activity, and one switch sets it:

    in a ship               the ship's role — Mining, Exploration or Trade —
                            shown as that role's window. Guessed from the
                            fitting until set; what is set stays until changed.
                            Surface can be looked at from the ship as well.
    in an SRV or on foot    Mining, Exploration, Vehicle or On foot, shown as
                            the Surface panel in the matching mode
                            (core/surface_modes.py). Each vehicle's default
                            decides it on deploying; a role picked out there
                            holds until the next get in or out.

``ROLE_WORD`` is how the slot is named on the rail and in the docs' wording:
the one place it is written.
"""
from __future__ import annotations

ROLE_WORD = "Role"

#: Roles a ship can have, and what the slot shows for each.
ROLES = (("mining", "Mining"), ("exploration", "Exploration"), ("trade", "Trade"))
ROLE_LABEL = dict(ROLES)

#: Roles out of the ship, and the Surface mode each puts the panel in.
SURFACE_ROLES = (("mining", "Mining"), ("exploration", "Exploration"),
                 ("vehicle", "Vehicle"), ("foot", "On foot"))
MODE_FOR = {"mining": "mining", "exploration": "exobiology", "vehicle": "vehicle",
            "foot": "foot"}
ROLE_FOR_MODE = {m: r for r, m in MODE_FOR.items()}

#: Looking at Surface from the ship: not a role, and it holds only until the
#: ship or the situation changes.
SURFACE_LOOK = "surface"

#: Every name the pill can say.
LABEL = {**dict(SURFACE_ROLES), **ROLE_LABEL, SURFACE_LOOK: "Surface"}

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


def label(role: str) -> str:
    """The rail pill: ROLE, or ROLE: MINING."""
    name = LABEL.get(role, "")
    return f"{ROLE_WORD}: {name}".upper() if name else ROLE_WORD.upper()


def choices(situation: str) -> tuple[tuple[str, str], ...]:
    """What the switch offers: the surface roles out of the ship, the ship's
    roles and a look at Surface in it."""
    if situation and situation != "ship":
        return SURFACE_ROLES
    return ROLES + ((SURFACE_LOOK, "Surface"),)


def view_for(situation: str, ship_role: str) -> str:
    """Surface out of the ship; the ship's role in it ("" for none)."""
    if situation and situation != "ship":
        return "surface"
    return ship_role if ship_role in ROLE_LABEL else ""

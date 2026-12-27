"""core/roles.py — The Role slot on the rail: the role, and what it shows.

The role is the activity, and one switch sets it. Every ship, every SRV type
and being on foot has its own role, kept until the commander changes it:

    in a ship               Mining, Exploration (with exobiology), Trade,
                            Combat or Outlaw, shown as that role's window. A
                            ship's role is guessed from its fitting until it
                            is set. Surface can be looked at from the ship.
    in an SRV               Mining, Exobiology, Combat or Vehicle, and
    on foot                 Exobiology, Combat, Outlaw or On foot, shown as the
                            Surface panel in the matching mode
                            (core/surface_modes.py). Until set, each has the
                            default there: Mining in the Rhino, Exobiology in
                            the Nomad; on foot each suit loadout keeps its own,
                            starting from its suit's. A ground conflict zone
                            starting puts on-foot in Combat for that outing.

``ROLE_WORD`` is how the slot is named on the rail and in the docs' wording:
the one place it is written. Operations is kept for the game's own mode of
that name, which mixes ship and ground combat in stages.
"""
from __future__ import annotations

ROLE_WORD = "Role"

#: Roles a ship can have, and what the slot shows for each.
ROLES = (("mining", "Mining"), ("exploration", "Exploration"), ("trade", "Trade"),
         ("combat", "Combat"), ("outlaw", "Outlaw"))
ROLE_LABEL = dict(ROLES)

#: The ship roles as the switch names them.
ROLE_CHOICE = {"mining": "Mining", "exploration": "Exploration & Exobiology",
               "trade": "Trade", "combat": "Combat", "outlaw": "Outlaw"}

#: Roles out of the ship: each is the Surface mode of the same name.
SURFACE_ROLES = (("mining", "Mining"), ("exobiology", "Exobiology"), ("combat", "Combat"),
                 ("outlaw", "Outlaw"), ("vehicle", "Vehicle"), ("foot", "On foot"))
#: Which of them each situation offers.
_SRV_ROLES = ("mining", "exobiology", "combat", "vehicle")
_FOOT_ROLES = ("exobiology", "combat", "outlaw", "foot")
MODE_FOR = {r: r for r, _n in SURFACE_ROLES}
ROLE_FOR_MODE = dict(MODE_FOR)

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
                "trade": "trade", "combat": "combat", "outlaw": "outlaw"}
VIEW_GROUPS = {"surface": ("surface",), "mining": ("mining",),
               "exploration": ("exploration",), "trade": ("trade",), "combat": ("combat",),
               "outlaw": ("outlaw",)}

#: Fitting that marks a role, by the module's internal name.
_MINING = ("hpt_mininglaser", "hpt_mining_", "int_refinery", "int_dronecontrol_prospector")
_EXPLORE = ("int_detailedsurfacescanner",)
#: Hatch breaker limpet controller, manifest scanner, FSD interdictor.
_OUTLAW = ("int_dronecontrol_resourcesiphon", "hpt_cargoscanner", "int_fsdinterdictor")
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

    A hatch breaker controller, a manifest scanner or an FSD interdictor
    means piracy. Mining tools or a refinery mean mining. A detailed surface
    scanner on a ship with no weapons means exploring. A big hold on an unarmed ship means
    trading, and weapons with neither combat. A guess only: the
    commander's own choice replaces it.
    """
    names = _names(modules)
    if any(n.startswith(p) for n in names for p in _OUTLAW):
        return "outlaw"
    if any(n.startswith(p) for n in names for p in _MINING):
        return "mining"
    armed = any(n.startswith(p) for n in names for p in _WEAPON)
    scanner = any(n.startswith(p) for n in names for p in _EXPLORE)
    if not armed and scanner:
        return "exploration"
    if not armed and int(cargo_capacity or 0) >= TRADE_CARGO_T:
        return "trade"
    return "combat" if armed and not scanner else ""


def label(role: str) -> str:
    """The rail pill: ROLE, or ROLE: MINING."""
    name = LABEL.get(role, "")
    return f"{ROLE_WORD}: {name}".upper() if name else ROLE_WORD.upper()


def choices(situation: str) -> tuple[tuple[str, str], ...]:
    """What the switch offers: in an SRV or on foot, the surface roles for it;
    in the ship, its roles and a look at Surface."""
    if situation == "foot":
        return tuple(r for r in SURFACE_ROLES if r[0] in _FOOT_ROLES)
    if situation and situation != "ship":
        return tuple(r for r in SURFACE_ROLES if r[0] in _SRV_ROLES)
    return tuple((r, ROLE_CHOICE[r]) for r, _n in ROLES) + ((SURFACE_LOOK, "Surface"),)


def view_for(situation: str, ship_role: str) -> str:
    """Surface out of the ship; the ship's role in it ("" for none)."""
    if situation and situation != "ship":
        return "surface"
    return ship_role if ship_role in ROLE_LABEL else ""

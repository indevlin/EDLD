"""core/surface_modes.py — What the Surface panel is for, by what the commander is in.

A situation is what the commander is in right now; a mode is what the Surface
panel shows. An outing runs from leaving the ship to boarding it again; on
entering a situation its mode is, first to apply:

    picked      the mode already in use for it this outing, or picked by hand
    kept        the role the commander set for it with the Role slot's switch
                (components/roles.py), kept like a ship's
    carried     what the commander came from (carry()): the ship's role, or
                the SRV's or on-foot mode
    default     the table below

Fighting out of the ship puts it in Combat over all of these (fight()).

    suit        on foot, the loadout's suit:  Artemis exobiology, Dominator
                combat (SUIT_MODES); before carried for these two

    situation   from                          default mode
    rhino       an SRV Rhino                  mining
    nomad       an SRV Nomad                  exobiology
    scarab      an SRV Scarab                 vehicle
    scorpion    an SRV Scorpion               vehicle
    srv         an SRV of a type not known    vehicle
    foot        on foot on a body             foot
    ship        the ship                      vehicle

Settings, kept per commander:

    defaults    situation → mode
    set         situations whose mode the commander set; the rest are automatic
    loadouts    suit LoadoutID → mode, set with the Role switch on foot
    show        situation → bring up the Surface panel on entering it
                (the four SRVs and foot)
    return      the panel to hand back to on boarding the ship again, from
                Surface only: "command" or the Helm's section
"""

from __future__ import annotations

from core.helm import HELM_NAME, HELM_SECTION

MODES = (("mining", "Mining"), ("exobiology", "Exobiology"), ("combat", "Combat"),
         ("outlaw", "Outlaw"), ("vehicle", "Vehicle"), ("foot", "On foot"))
MODE_LABEL = dict(MODES)

SITUATIONS = (("rhino", "Rhino"), ("nomad", "Nomad"), ("scarab", "Scarab"),
              ("scorpion", "Scorpion"), ("srv", "SRV"), ("foot", "On foot"),
              ("ship", "Ship"))
SITUATION_LABEL = dict(SITUATIONS)

#: Situations whose settings the commander sets: the unknown SRV takes the
#: Scarab's.
SETTABLE = ("rhino", "nomad", "scarab", "scorpion", "foot", "ship")
#: Situations that can bring up the Surface panel when entered.
SHOWABLE = ("rhino", "nomad", "scarab", "scorpion", "foot")

DEFAULT_MODES = {"rhino": "mining", "nomad": "exobiology", "scarab": "vehicle",
                 "scorpion": "vehicle", "srv": "vehicle", "foot": "foot",
                 "ship": "vehicle"}

RETURN_PANELS = (("command", "Command"), (HELM_SECTION, HELM_NAME))

#: SRVType in the journal → situation.
SRV_SITUATION = {"mev_rhino": "rhino", "lander01": "nomad", "testbuggy": "scarab",
                 "combat_multicrew_srv_01": "scorpion"}


#: Modes each kind of situation offers to a role or a carry.
OFFERED = {"vehicle": ("mining", "exobiology", "combat", "vehicle"),
           "foot": ("exobiology", "combat", "outlaw", "foot")}

#: A suit's starting role on foot, by the start of its journal id. Suits not
#: here (Maverick, the flight suit) start from what carried in, else On foot.
SUIT_MODES = (("explorationsuit", "exobiology"), ("tacticalsuit", "combat"))

#: A ship role, as the mode it carries out of the ship.
SHIP_CARRY = {"exploration": "exobiology", "mining": "mining"}

#: A mode, as it carries into an SRV or on foot.
CARRY = {"vehicle": {"foot": "vehicle"}, "foot": {"vehicle": "foot"}}

#: Seconds without a sign of a fight, outside a ground conflict zone, before
#: Combat hands back.
FIGHT_QUIET_S = 120


def srv_situation(srv_type: str) -> str:
    return SRV_SITUATION.get(str(srv_type or "").lower(), "srv")


def is_vehicle(situation: str) -> bool:
    return situation in ("rhino", "nomad", "scarab", "scorpion", "srv")


def offered(situation: str) -> tuple[str, ...]:
    if situation == "foot":
        return OFFERED["foot"]
    return OFFERED["vehicle"] if is_vehicle(situation) else ()


def carry(source: str, mode: str, situation: str) -> str | None:
    """The mode ``mode`` in ``source`` ("ship" for a ship role) carries into
    ``situation`` as, or None when it does not carry."""
    if source == "ship":
        mode = SHIP_CARRY.get(mode or "")
        if mode is None:
            return None
    kind = "foot" if situation == "foot" else "vehicle"
    mode = CARRY[kind].get(mode, mode)
    return mode if mode in offered(situation) else None


def kept(p: dict, situation: str, loadout: str = "") -> str | None:
    """The mode the commander set for ``situation``, or None when automatic.
    On foot, the suit loadout's own, set with the Role switch, comes first."""
    if situation == "foot" and loadout and loadout in p.get("loadouts", {}):
        return p["loadouts"][loadout]
    key = "scarab" if situation == "srv" else situation
    return p["defaults"].get(key) if key in p["set"] else None


def suit_mode(suit_type: str) -> str | None:
    """The starting role of a suit, from its journal id; None for none."""
    s = str(suit_type or "").lower()
    return next((m for prefix, m in SUIT_MODES if s.startswith(prefix)), None)


def prefs(raw: dict | None) -> dict:
    """Saved settings, filled out and checked. The first version saved
    {"auto", "return"} for the Rhino alone; "auto" is read as show.rhino."""
    raw = dict(raw or {})
    modes = dict(MODE_LABEL)
    defaults = dict(DEFAULT_MODES)
    for k, v in (raw.get("defaults") or {}).items():
        if k in defaults and v in modes:
            defaults[k] = v
    defaults["srv"] = defaults["scarab"] if "srv" not in (raw.get("defaults") or {}) \
        else defaults["srv"]
    show = {k: False for k in SHOWABLE}
    if "auto" in raw:
        show["rhino"] = bool(raw["auto"])
    for k, v in (raw.get("show") or {}).items():
        if k in show:
            show[k] = bool(v)
    ret = raw.get("return")
    if isinstance(raw.get("set"), list):
        chosen = [k for k in raw["set"] if k in SETTABLE]
    else:
        # Saved before "set": a mode other than the table's was set by hand.
        chosen = [k for k in SETTABLE if k in (raw.get("defaults") or {})
                  and defaults[k] != DEFAULT_MODES[k]]
    loadouts = {str(k): v for k, v in (raw.get("loadouts") or {}).items()
                if v in OFFERED["foot"]}
    return {"defaults": defaults, "show": show, "set": sorted(set(chosen)),
            "loadouts": loadouts,
            "return": ret if ret in dict(RETURN_PANELS) else "command"}


def shows(p: dict, situation: str) -> bool:
    """Whether entering ``situation`` brings up the Surface panel."""
    key = "scarab" if situation == "srv" else situation
    return bool(p["show"].get(key, False))

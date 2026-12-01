"""core/surface_modes.py — What the Surface panel is for, by what the commander is in.

A situation is what the commander is in right now; a mode is what the Surface
panel shows. Each situation has its mode, the role the commander set for it
with the Role slot's switch (components/roles.py), kept like a ship's. A mode
set for the moment — a ground conflict zone starting puts the panel in Combat
— holds until the situation next changes.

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
    show        situation → bring up the Surface panel on entering it
                (the four SRVs and foot)
    return      the panel to hand back to on boarding the ship again, from
                Surface only: "command" or the Helm's section
"""

from __future__ import annotations

from core.helm import HELM_NAME, HELM_SECTION

MODES = (("mining", "Mining"), ("exobiology", "Exobiology"), ("combat", "Combat"),
         ("vehicle", "Vehicle"), ("foot", "On foot"))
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


def srv_situation(srv_type: str) -> str:
    return SRV_SITUATION.get(str(srv_type or "").lower(), "srv")


def is_vehicle(situation: str) -> bool:
    return situation in ("rhino", "nomad", "scarab", "scorpion", "srv")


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
    return {"defaults": defaults, "show": show,
            "return": ret if ret in dict(RETURN_PANELS) else "command"}


def shows(p: dict, situation: str) -> bool:
    """Whether entering ``situation`` brings up the Surface panel."""
    key = "scarab" if situation == "srv" else situation
    return bool(p["show"].get(key, False))

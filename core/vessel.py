"""core/vessel.py — what the commander is in, for every view that names it:
the EDCARS header strip, the Command panel's title and the Ship panel.

    describe(state)    → Vessel(kind, name, detail)
    strip_text(state)  → "SPECULATOR (M-SPEC) · Mandalay", "Nomad", "Artemis Suit"
    title_text(state)  → what follows "CMDR NAME - ", or "" in the ship

The journal events behind each fact are handled in components/commander.py:
LoadGame, LaunchSRV and LaunchVessel, DockSRV, Embark and Disembark set
``vessel_mode``, ``srv_type`` and ``srv_type_id``; Status.json sets
``cmdr_in_slf``.
"""
from __future__ import annotations

from dataclasses import dataclass

SHIP, FIGHTER, VEHICLE, FOOT = "ship", "fighter", "vehicle", "foot"


@dataclass(frozen=True)
class Vessel:
    kind: str           # ship | fighter | vehicle | foot
    name: str           # "Mandalay", "Taipan", "Nomad", "Artemis Suit"
    detail: str = ""    # ship: "SPECULATOR (M-SPEC)"; on foot: the loadout


def _fighter_name(state) -> str:
    raw = str(getattr(state, "slf_type", "") or "").strip()
    # "Taipan (AX1 F)": the type before the loadout
    return raw.split(" (")[0].strip() or "Fighter"


def describe(state) -> Vessel:
    mode = str(getattr(state, "vessel_mode", "ship") or "ship").lower()
    if mode == "on_foot":
        suit = str(getattr(state, "suit_name", "") or "").strip()
        return Vessel(FOOT, suit or "On foot", str(getattr(state, "suit_loadout", "") or ""))
    if mode == "srv":
        from data.ships import resolve_vehicle_name
        raw = str(getattr(state, "srv_type_id", "") or "")
        shown = str(getattr(state, "srv_type", "") or "")
        return Vessel(VEHICLE, resolve_vehicle_name(raw, shown) or shown or "SRV")
    if getattr(state, "cmdr_in_slf", False):
        return Vessel(FIGHTER, _fighter_name(state))
    name = str(getattr(state, "ship_name", "") or "").strip()
    ident = str(getattr(state, "ship_ident", "") or "").strip()
    kind = str(getattr(state, "pilot_ship", "") or "").strip()
    named = f"{name} ({ident})" if name and ident else (name or ident)
    return Vessel(SHIP, kind, named)


def strip_text(state) -> str:
    v = describe(state)
    if v.kind == SHIP:
        if v.detail and v.name:
            return f"{v.detail} · {v.name}"
        return v.detail or v.name
    return v.name


def title_text(state) -> str:
    """After "CMDR NAME - " in the Command panel: the vehicle, the suit with
    its loadout, the fighter; nothing in the ship."""
    v = describe(state)
    if v.kind == SHIP:
        return ""
    if v.kind == FOOT and v.detail:
        return f"{v.detail} ({v.name})".upper()
    return v.name.upper()

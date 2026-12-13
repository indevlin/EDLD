"""core/capi_shape.py — CAPI collections as dicts.

Frontier sends a keyed collection as a JSON array when its keys run 0, 1, 2…
(a commander whose ship ids start at 0, say), and as an object otherwise.
"""
from __future__ import annotations


def as_map(value) -> dict:
    """A CAPI collection as {key: entry}; a list is keyed by each entry's
    "id", else by its position."""
    if isinstance(value, dict):
        return value
    if isinstance(value, list):
        out = {}
        for i, v in enumerate(value):
            if v is None:
                continue
            key = v.get("id", i) if isinstance(v, dict) else i
            out[str(key)] = v
        return out
    return {}


def normalise_profile(data: dict) -> dict:
    """The profile with ``ships`` and every ``modules`` as dicts."""
    if not isinstance(data, dict):
        return data
    if "ships" in data:
        data["ships"] = as_map(data.get("ships"))
        for sv in data["ships"].values():
            if isinstance(sv, dict) and "modules" in sv:
                sv["modules"] = as_map(sv.get("modules"))
    ship = data.get("ship")
    if isinstance(ship, dict) and "modules" in ship:
        ship["modules"] = as_map(ship.get("modules"))
    if "modules" in data:
        data["modules"] = as_map(data.get("modules"))
    return data

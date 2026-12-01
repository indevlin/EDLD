"""core/surface_nav.py — Distance and bearing to a chosen surface target.

A target is a place on a body: a recorded deposit, or a point such as a
planned rig. A reading is taken from one Status.json position, which carries a
latitude, longitude, heading and altitude from orbital cruise down to the SRV
and on foot, so one reading serves the whole approach.

Great circle throughout: guidance starts tens of kilometres out, where a flat
projection is wrong.

    state        meaning
    no target    nothing chosen
    no position  no latitude yet (supercruise, docked, the game not running)
    wrong body   the position is on another body than the target's
    guiding      distance and bearings are set
    arrived      within ARRIVED_M
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from core.geo import bearing as geo_bearing, surface_distance

#: Within this many metres the target is reached. Under it a bearing follows
#: Status.json drift rather than the ground.
ARRIVED_M = 50.0

#: Relative bearings this close to the nose read as straight ahead.
AHEAD_DEG = 12.0


@dataclass(frozen=True)
class Target:
    """A place on a body to be guided to."""
    kind: str                    # "deposit" | "point"
    key: str                     # deposit id, or a caller's own key
    label: str
    latitude: float
    longitude: float
    body_name: str = ""
    system_address: Optional[int] = None
    body_id: Optional[int] = None


def relative(bearing: float, heading: Optional[float]) -> Optional[float]:
    """Signed degrees from the nose to ``bearing``, in (-180, 180]."""
    if heading is None:
        return None
    delta = (float(bearing) - float(heading) + 540.0) % 360.0 - 180.0
    return 180.0 if delta == -180.0 else delta


def arrow(rel: Optional[float]) -> str:
    """A turn cue for a relative bearing: ▲ ahead, ◀ / ▶ to turn, ▼ behind."""
    if rel is None:
        return ""
    a = abs(rel)
    if a <= AHEAD_DEG:
        return "▲"
    if a >= 150.0:
        return "▼"
    if rel < 0:
        return "◀◀" if a > 60.0 else "◀"
    return "▶▶" if a > 60.0 else "▶"


def fmt_distance(metres: Optional[float]) -> str:
    if metres is None:
        return "—"
    if metres < 1000:
        return f"{metres:.0f} m"
    if metres < 100_000:
        return f"{metres / 1000:.1f} km"
    return f"{metres / 1000:.0f} km"


def same_body(pos_body: str, target: Target) -> bool:
    """Status.json names the body; a target without a name matches any."""
    if not target.body_name or not pos_body:
        return True
    return pos_body.strip().lower() == target.body_name.strip().lower()


def reading(pos, target: Optional[Target], radius_m: Optional[float] = None) -> dict:
    """One position and a target → what a guide shows.

    ``pos`` is a :class:`core.surface_survey.Position` or None. ``radius_m``
    stands in when the position carries no planet radius.
    """
    out = {"state": "no target", "distance_m": None, "bearing": None,
           "relative": None, "arrow": "", "altitude_m": None,
           "body": getattr(pos, "body_name", "") if pos is not None else ""}
    if target is None:
        return out
    if pos is None:
        out["state"] = "no position"
        return out
    out["altitude_m"] = getattr(pos, "altitude", None)
    if not same_body(pos.body_name, target):
        out["state"] = "wrong body"
        return out
    radius = pos.radius_m or radius_m
    if not radius:
        out["state"] = "no position"
        return out
    d = surface_distance(pos.latitude, pos.longitude,
                         target.latitude, target.longitude, float(radius))
    b = geo_bearing(pos.latitude, pos.longitude, target.latitude, target.longitude)
    rel = relative(b, pos.heading)
    out.update(distance_m=d, bearing=b, relative=rel, arrow=arrow(rel),
               state="arrived" if d <= ARRIVED_M else "guiding")
    return out


def describe(r: dict, target: Optional[Target]) -> str:
    """One line for a reading: what an overlay row or a status line says."""
    state = r.get("state")
    if state == "no target" or target is None:
        return "No target"
    if state == "no position":
        return f"{target.label} — on {target.body_name or 'its body'}"
    if state == "wrong body":
        return f"{target.label} — on {target.body_name}, not {r.get('body') or 'here'}"
    rel = r.get("relative")
    turn = "" if rel is None else f"  {r['arrow']} {abs(rel):.0f}°"
    if state == "arrived":
        return f"{target.label} — here"
    return f"{target.label}  {fmt_distance(r['distance_m'])}{turn}"

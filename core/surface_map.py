"""core/surface_map.py — The Surface map: what is around the commander, as a scene.

Built from one position and what the survey holds for the body: the ground
covered from the SRV, the deposits, the one-stop groups, the guide target, the
rigs planned and placed, the lap being driven, and the sweep circles round a
chosen centre.
Centred on the commander, north up. See core/map_scene.py for the format.

Zoom steps, by how much ground is shown across:

    1x  12 km    2x  6 km    4x  3 km    10x  1.2 km    40x  300 m

40x is the rig view: 80 m between rigs is a quarter of the width.
"""

from __future__ import annotations

from typing import Optional

from core import coverage as C
from core import map_scene as M
from core import rig_plan

HALF_1X_M = 6000.0
ZOOMS = (1.0, 2.0, 4.0, 10.0, 40.0)
RIG_ZOOM = 40.0

#: Cells across the covered ground at most; finer adds bytes, not legibility.
COVER_CELLS = 120


def half_for(zoom: float) -> float:
    return HALF_1X_M / float(zoom)


def next_zoom(zoom: float) -> float:
    zs = list(ZOOMS)
    i = zs.index(zoom) if zoom in zs else 0
    return zs[(i + 1) % len(zs)]


def build(pos, *, zoom: float = 1.0, cover: Optional[C.CoverageMap] = None,
          deposits=(), target=None, run=None, trace=None, mode: str = "srv",
          body_label: str = "", groups=(), group_radius: float = 0.0) -> dict:
    """The scene around ``pos`` (a core.surface_survey.Position).

    ``mode`` is "srv", "ship" or "foot": in the ship a dashed circle shows
    what an SRV put down here would scan.
    """
    half = half_for(zoom)
    radius = float(pos.radius_m or (cover.radius if cover else 0) or 1.0)
    if cover is not None:
        to_xy = cover.xy
    else:
        to_xy, _ = rig_plan.local_frame(pos.latitude, pos.longitude, radius)
    sx, sy = to_xy(pos.latitude, pos.longitude)

    def rel(lat, lon):
        x, y = to_xy(lat, lon)
        return x - sx, y - sy

    shapes: list[dict] = []
    cov = None
    if cover is not None:
        cov = cover.crop(sx, sy, half, max(C.CELL_M, 2 * half / COVER_CELLS))

    # The centre and its circles, under everything else.
    if cover is not None and cover.centre is not None:
        cx, cy = rel(*cover.centre)
        for r in C.sweep_radii(cover.border_m):
            shapes.append(M.ring(cx, cy, r, "accent", dash=True))
        if cover.border_m:
            shapes.append(M.ring(cx, cy, cover.border_m, "warn"))
        shapes.append(M.dot(cx, cy, "accent", "C", 1))

    for i, g in enumerate(groups or []):
        gx, gy = rel(*g["centre"])
        shapes.append(M.ring(gx, gy, group_radius or g.get("spread_m") or 0, "warn"))
        shapes.append(M.dot(gx, gy, "warn", f"G{i + 1}", 1))

    if mode == "ship":
        shapes.append(M.ring(0, 0, C.SCAN_RADIUS_M, "accent", dash=True))

    if trace is not None and trace.fixes:
        pts = [rel(lat, lon) for lat, lon in trace.fixes]
        shapes.append(M.line(pts, "accent", closed=trace.closed))

    if run is not None:
        for lat, lon in run.placed:
            x, y = rel(lat, lon)
            shapes.append(M.band(x, y, rig_plan.RIG_MIN_M, rig_plan.RIG_SPACING_M, "warn"))
        for i, (lat, lon) in enumerate(run.planned):
            if i < run.index:
                continue
            x, y = rel(lat, lon)
            shapes.append(M.dot(x, y, "accent" if i == run.index else "dim", str(i + 1), 1))
        for lat, lon in run.placed:
            x, y = rel(lat, lon)
            shapes.append(M.dot(x, y, "good", "", 2))

    from core.mining_db import is_depleted
    taken: dict = {}
    for d in deposits:
        lat, lon = d.get("latitude"), d.get("longitude")
        if lat is None or lon is None:
            continue
        x, y = rel(lat, lon)
        name = d.get("commodity_display") or d.get("commodity", "")
        gone = is_depleted(d.get("depleted_on") or "")
        tone = "dim" if gone else "good"
        if target is not None and target.key == d.get("deposit_id"):
            tone = "accent"
        shapes.append(M.dot(x, y, tone, M.commodity_code(name, taken), 2))

    if target is not None and target.latitude is not None:
        tx, ty = rel(target.latitude, target.longitude)
        shapes.append(M.line([(0, 0), (tx, ty)], "accent", dash=False))

    caption = " · ".join(p for p in (body_label, f"{M.across(half)} across",
                                     M.zoom_label(zoom)) if p)
    if cover is not None:
        caption += f" · {cover.covered_m2() / 1e6:,.1f} km² driven"
    return M.scene(half, cover=cov, shapes=shapes,
                   me=M.me(0, 0, pos.heading), caption=caption)

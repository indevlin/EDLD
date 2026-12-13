"""core/surface_map.py — The Surface map: what is around the commander, as a scene.

Built from one position and what the survey holds for the body: the ground
covered from the SRV, the deposits, the one-stop groups, the guide target, the
rigs planned and placed, the lap being driven, and the sweep circles round a
chosen centre.
North up. See core/map_scene.py for the format.

Zoom: the widest view is the site — the ground driven on this map, the
deposits near you, the rigs, the lap and the sweep circles, with a margin —
centred on that. Closer views are centred on the commander, by how much ground
is shown across:

    12 km    6 km    3 km    1.2 km    300 m

Only views closer than the site's own are offered. 300 m is the rig view: 80 m
between rigs is a quarter of the width.
"""

from __future__ import annotations

import math
from typing import Optional

from core import coverage as C
from core import map_scene as M
from core import rig_plan

#: The closer views, metres from the centre to each edge, widest first.
HALVES = (6000.0, 3000.0, 1500.0, 600.0, 150.0)
RIG_HALF = 150.0
#: The zoom that shows the whole site.
SITE = None

#: The site view: this much margin round what it holds, never closer than
#: SITE_MIN_HALF, and holding deposits only within SITE_REACH_M of you.
SITE_MARGIN = 1.15
SITE_MIN_HALF = 300.0
SITE_REACH_M = C.REACH_M
#: With nothing yet to fit, the site view is this wide.
SITE_EMPTY_HALF = 6000.0

#: Cells across the covered ground at most; finer adds bytes, not legibility.
COVER_CELLS = 120


def frame(pos, cover: Optional[C.CoverageMap]):
    """Degrees → metres: the coverage map's own frame, or one at ``pos``."""
    if cover is not None:
        return cover.xy
    radius = float(pos.radius_m or 1.0)
    return rig_plan.local_frame(pos.latitude, pos.longitude, radius)[0]


def _covered_box(cover: C.CoverageMap):
    """(x0, y0, x1, y1) metres round the covered cells, or None."""
    rows = [r for r in range(C.SIZE) if 1 in cover.cells[r * C.SIZE:(r + 1) * C.SIZE]]
    if not rows:
        return None
    c0, c1 = C.SIZE, -1
    for r in rows:
        line = cover.cells[r * C.SIZE:(r + 1) * C.SIZE]
        c0 = min(c0, line.find(1))
        c1 = max(c1, line.rfind(1))
    x0 = c0 * C.CELL_M - C.REACH_M
    x1 = (c1 + 1) * C.CELL_M - C.REACH_M
    y1 = C.REACH_M - rows[0] * C.CELL_M
    y0 = C.REACH_M - (rows[-1] + 1) * C.CELL_M
    return x0, y0, x1, y1


def site_view(pos, *, cover=None, deposits=(), run=None, trace=None, points=(),
              driven: bool = True) -> tuple[float, float, float]:
    """(x, y, half) in :func:`frame` metres: the view that holds the site.
    ``driven=False`` leaves the ground driven out of it (on foot)."""
    to_xy = frame(pos, cover)
    sx, sy = to_xy(pos.latitude, pos.longitude)
    xs, ys = [sx], [sy]

    def add(x, y, r=0.0):
        xs.extend((x - r, x + r))
        ys.extend((y - r, y + r))

    if cover is not None and driven:
        box = _covered_box(cover)
        if box is not None:
            add(box[0], box[1])
            add(box[2], box[3])
        if cover.centre is not None:
            cx, cy = to_xy(*cover.centre)
            add(cx, cy, cover.border_m or 0.0)
    for d in deposits:
        if d.get("latitude") is None or d.get("longitude") is None:
            continue
        x, y = to_xy(d["latitude"], d["longitude"])
        if math.hypot(x - sx, y - sy) <= SITE_REACH_M:
            add(x, y)
    for lat, lon in list(getattr(run, "planned", []) or []) + \
            list(getattr(run, "placed", []) or []) + list(getattr(trace, "fixes", []) or []) \
            + list(points or []):
        add(*to_xy(lat, lon))
    if len(xs) <= 2:
        return sx, sy, SITE_EMPTY_HALF
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    half = max(SITE_MIN_HALF, max(x1 - x0, y1 - y0) / 2 * SITE_MARGIN)
    return (x0 + x1) / 2, (y0 + y1) / 2, half


def levels(site_half: float) -> list:
    """The zoom steps on offer, widest first: the site, then the closer views."""
    return [SITE] + [h for h in HALVES if h < site_half * 0.85]


def zoom_in(zoom, site_half: float):
    lv = levels(site_half)
    i = lv.index(zoom) if zoom in lv else 0
    return lv[min(i + 1, len(lv) - 1)]


def zoom_out(zoom, site_half: float):
    lv = levels(site_half)
    i = lv.index(zoom) if zoom in lv else 0
    return lv[max(i - 1, 0)]


def zoom_cycle(zoom, site_half: float):
    """In a step, and from the closest back to the site."""
    lv = levels(site_half)
    i = lv.index(zoom) if zoom in lv else 0
    return lv[(i + 1) % len(lv)]


def build(pos, *, zoom=SITE, cover: Optional[C.CoverageMap] = None,
          deposits=(), target=None, run=None, trace=None, mode: str = "srv",
          body_label: str = "", groups=(), group_radius: float = 0.0,
          site: Optional[tuple] = None, show: str = "mining", pin=None,
          samples: Optional[dict] = None) -> dict:
    """The scene round ``pos`` (a core.surface_survey.Position).

    ``zoom`` is SITE or one of HALVES. ``site`` is :func:`site_view`'s answer
    when the caller has it. ``mode`` is "srv", "ship" or "foot": in the ship a
    dashed circle shows what an SRV put down here would scan. ``show`` is the
    Surface panel's mode (core/surface_modes.py): rigs and one-stop groups for
    mining, deposits for mining and vehicle, samples for exobiology. ``pin``
    (a surface_nav.Target, or a list of them) is where the SRV or the ship was
    left, drawn whatever the mode, labelled with its own label.
    ``samples`` is the species being sampled: positions taken in "at", rings
    of its clonal "distance" round each.
    """
    if show not in ("mining", "vehicle"):
        deposits, groups = (), ()
    if show != "mining":
        run, trace, groups = None, None, ()
    if show != "exobiology":
        samples = None
    pins = [] if pin is None else (list(pin) if isinstance(pin, (list, tuple)) else [pin])
    extra = [(p.latitude, p.longitude) for p in pins]
    extra += list((samples or {}).get("at") or [])
    to_xy = frame(pos, cover)
    px, py = to_xy(pos.latitude, pos.longitude)
    if zoom is SITE:
        vx, vy, half = site or site_view(pos, cover=cover, deposits=deposits, run=run,
                                         trace=trace, points=extra)
    else:
        vx, vy, half = px, py, float(zoom)

    def rel(lat, lon):
        x, y = to_xy(lat, lon)
        return x - vx, y - vy

    sx, sy = px - vx, py - vy
    shapes: list[dict] = []
    cov = None
    if cover is not None:
        cov = cover.crop(vx, vy, half, max(C.CELL_M, 2 * half / COVER_CELLS))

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
        shapes.append(M.ring(sx, sy, C.SCAN_RADIUS_M, "accent", dash=True))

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

    if samples:
        for lat, lon in samples.get("at") or []:
            x, y = rel(lat, lon)
            shapes.append(M.ring(x, y, float(samples.get("distance") or 0), "warn"))
            shapes.append(M.dot(x, y, "good", "", 1))

    for p in pins:
        qx, qy = rel(p.latitude, p.longitude)
        if mode == "foot":
            shapes.append(M.line([(sx, sy), (qx, qy)], "good", dash=True))
        shapes.append(M.dot(qx, qy, "good", getattr(p, "label", "") or "SRV", 3))

    if target is not None and target.latitude is not None and show != "foot":
        tx, ty = rel(target.latitude, target.longitude)
        shapes.append(M.line([(sx, sy), (tx, ty)], "accent", dash=False))

    caption = " · ".join(p for p in (body_label, f"{M.across(half)} across",
                                     "site" if zoom is SITE else "") if p)
    if cover is not None:
        caption += f" · {cover.covered_m2() / 1e6:,.1f} km² driven"
    return M.scene(half, cover=cov, shapes=shapes,
                   me=M.me(sx, sy, pos.heading), caption=caption)

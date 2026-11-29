"""core/rig_plan.py — Measuring a deposit's outline and planning its rigs.

The commander drives once round the edge of a deposit in the SRV. Each
Status.json fix becomes a vertex of the outline; back near the start, the lap
closes. The outline gives an area, and a hexagonal lattice of rig spots laid
inside it gives a rig count and an order to drive them in.

Flat east/north metres around the first fix. An outline is a few hundred metres
across on a body hundreds of kilometres in radius, where the error of a plane is
far below the error of a lap driven by eye.

    RIG_MIN_M      closer than this, a second rig does not deploy
    RIG_SPACING_M  the spacing planned, a margin over RIG_MIN_M

What comes out is an estimate and is shown as one: the ground is not flat, a
lap is not the exact edge, and 80 m on a slope is not 80 m on the map.

No Qt, no Textual; RigRun takes positions and the time, so all of it runs in
tests.
"""

from __future__ import annotations

import math
from typing import Callable, Iterable, Optional

RIG_MIN_M = 76.0
RIG_SPACING_M = 80.0

#: Fixes closer than this to the last vertex add nothing: a parked SRV writes
#: Status.json with a metre of drift several times a second.
MIN_STEP_M = 4.0

#: Back within this of the first fix, the lap closes on its own...
CLOSE_M = 10.0
#: ...once it is at least this long, so it does not close as it leaves.
MIN_LAP_M = 120.0

#: Vertices kept for planning: the lap simplified to within this many metres.
SIMPLIFY_M = 2.0

#: Lattice search: rotations (degrees, the lattice repeats every 60) and
#: shifts per axis as fractions of a cell.
ANGLE_STEP_DEG = 4
SHIFT_STEPS = 8

#: A rig is placed when the SRV stands still this long within ARRIVE_M of the
#: planned spot. "Still" is every fix inside STILL_M of the others.
DWELL_S = 3.0
STILL_M = 2.0
ARRIVE_M = 15.0


# ── Geometry ──────────────────────────────────────────────────────────────────

def local_frame(lat0: float, lon0: float, radius_m: float
                ) -> tuple[Callable[[float, float], tuple[float, float]],
                           Callable[[float, float], tuple[float, float]]]:
    """(to_xy, to_ll): degrees ↔ east/north metres around (lat0, lon0)."""
    k = math.cos(math.radians(lat0)) or 1e-9
    r = float(radius_m)

    def to_xy(lat: float, lon: float) -> tuple[float, float]:
        dlon = (lon - lon0 + 540.0) % 360.0 - 180.0
        return math.radians(dlon) * r * k, math.radians(lat - lat0) * r

    def to_ll(x: float, y: float) -> tuple[float, float]:
        return lat0 + math.degrees(y / r), lon0 + math.degrees(x / (r * k))

    return to_xy, to_ll


def area(poly: list[tuple[float, float]]) -> float:
    """Square metres inside a closed outline (shoelace), either winding."""
    if len(poly) < 3:
        return 0.0
    s = 0.0
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        s += x1 * y2 - x2 * y1
    return abs(s) / 2.0


def perimeter(points: list[tuple[float, float]], closed: bool = False) -> float:
    if len(points) < 2:
        return 0.0
    pairs = zip(points, points[1:] + (points[:1] if closed else []))
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in pairs)


def inside(poly: list[tuple[float, float]], x: float, y: float) -> bool:
    """Even-odd crossings of a ray to +x."""
    hit = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            hit = not hit
        j = i
    return hit


def edge_distance(poly: list[tuple[float, float]], x: float, y: float) -> float:
    """Metres from (x, y) to the nearest edge of the outline."""
    best = math.inf
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        dx, dy = x2 - x1, y2 - y1
        L = dx * dx + dy * dy
        t = 0.0 if L == 0 else max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / L))
        best = min(best, math.hypot(x - x1 - t * dx, y - y1 - t * dy))
    return best


def simplify(points: list[tuple[float, float]], tol: float = SIMPLIFY_M
             ) -> list[tuple[float, float]]:
    """Ramer–Douglas–Peucker on an open polyline."""
    if len(points) < 3:
        return list(points)
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = points[a], points[b]
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy)
        far, idx = -1.0, -1
        for i in range(a + 1, b):
            px, py = points[i]
            d = (abs(dy * (px - x1) - dx * (py - y1)) / L) if L else math.hypot(px - x1, py - y1)
            if d > far:
                far, idx = d, i
        if far > tol and idx > 0:
            keep[idx] = True
            stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(points, keep) if k]


def plan(poly: list[tuple[float, float]], spacing: float = RIG_SPACING_M,
         start: Optional[tuple[float, float]] = None) -> list[tuple[float, float]]:
    """Rig spots inside ``poly`` on a hexagonal lattice ``spacing`` apart.

    Every rotation and shift of the lattice in the search is tried; the one
    holding the most spots wins, ties to the one whose spots sit furthest in
    from the edge. Returned in a nearest-next driving order from ``start``
    (the last vertex when None).
    """
    if len(poly) < 3 or spacing <= 0:
        return []
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    reach = math.hypot(x1 - x0, y1 - y0) / 2 + spacing
    row = spacing * math.sqrt(3) / 2
    ni = int(reach / spacing) + 2
    nj = int(reach / row) + 2

    best: list[tuple[float, float]] = []
    best_key = (0, -math.inf)
    for step in range(0, 60, ANGLE_STEP_DEG):
        a = math.radians(step)
        ca, sa = math.cos(a), math.sin(a)
        for si in range(SHIFT_STEPS):
            for sj in range(SHIFT_STEPS):
                ou = si / SHIFT_STEPS * spacing
                ov = sj / SHIFT_STEPS * row
                spots = []
                margin = math.inf
                for j in range(-nj, nj + 1):
                    v = j * row + ov
                    half = (j % 2) * spacing / 2
                    for i in range(-ni, ni + 1):
                        u = i * spacing + half + ou
                        x = cx + u * ca - v * sa
                        y = cy + u * sa + v * ca
                        if x < x0 or x > x1 or y < y0 or y > y1 or not inside(poly, x, y):
                            continue
                        spots.append((x, y))
                        margin = min(margin, edge_distance(poly, x, y))
                key = (len(spots), margin if spots else -math.inf)
                if key > best_key:
                    best, best_key = spots, key
    if not best:
        # A sliver no lattice point lands in still takes one rig.
        if area(poly) > 0:
            best = [(sum(xs) / len(xs), sum(ys) / len(ys))]
    return order(best, start if start is not None else poly[-1])


def order(spots: list[tuple[float, float]], start: tuple[float, float]
          ) -> list[tuple[float, float]]:
    """Nearest-next order from ``start``."""
    out, here, left = [], start, list(spots)
    while left:
        nxt = min(left, key=lambda p: math.hypot(p[0] - here[0], p[1] - here[1]))
        out.append(nxt)
        left.remove(nxt)
        here = nxt
    return out


# ── A lap round the edge ──────────────────────────────────────────────────────

class Trace:
    """A deposit's outline, driven one Status.json fix at a time."""

    def __init__(self, body: str, radius_m: float) -> None:
        self.body = body
        self.radius = float(radius_m)
        self.fixes: list[tuple[float, float]] = []
        self.closed = False
        self._to_xy = None

    def add(self, lat: float, lon: float, body: str = "") -> bool:
        """One fix. True when it moved the outline. A fix from another body
        is not a corner and is refused."""
        if self.closed or (body and self.body and body != self.body):
            return False
        if self._to_xy is None:
            self._to_xy, _ = local_frame(lat, lon, self.radius)
        if self.fixes:
            lx, ly = self._to_xy(*self.fixes[-1])
            x, y = self._to_xy(lat, lon)
            if math.hypot(x - lx, y - ly) < MIN_STEP_M:
                return False
        self.fixes.append((lat, lon))
        if self.perimeter() >= MIN_LAP_M and self.gap() <= CLOSE_M:
            self.closed = True
        return True

    def points(self) -> list[tuple[float, float]]:
        if self._to_xy is None:
            return []
        return [self._to_xy(lat, lon) for lat, lon in self.fixes]

    def perimeter(self) -> float:
        return perimeter(self.points())

    def gap(self) -> float:
        """Metres from the last fix back to the first."""
        pts = self.points()
        if len(pts) < 2:
            return 0.0
        return math.hypot(pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1])

    def area(self) -> float:
        return area(self.points())

    def polygon(self) -> list[tuple[float, float]]:
        """The outline simplified for planning."""
        return simplify(self.points())

    def finish(self) -> None:
        """Close the lap by hand, wherever it is."""
        self.closed = True

    def centre(self) -> Optional[tuple[float, float]]:
        """The outline's mean fix, in degrees."""
        if not self.fixes:
            return None
        return (sum(f[0] for f in self.fixes) / len(self.fixes),
                sum(f[1] for f in self.fixes) / len(self.fixes))

    def plan(self, spacing: float = RIG_SPACING_M) -> list[tuple[float, float]]:
        """Rig spots in degrees, in driving order from the last fix."""
        if len(self.fixes) < 3:
            return []
        _, to_ll = local_frame(*self.fixes[0], self.radius)
        poly = self.polygon()
        return [to_ll(x, y) for x, y in plan(poly, spacing, start=self.points()[-1])]

    def summary(self) -> dict:
        return {"fixes": len(self.fixes), "perimeter_m": round(self.perimeter(), 1),
                "gap_m": round(self.gap(), 1), "area_m2": round(self.area(), 1),
                "closed": self.closed}


# ── Placing the planned rigs ─────────────────────────────────────────────────

def spacing_state(d: Optional[float]) -> str:
    """'clear' at RIG_SPACING_M or more from every rig, 'tight' between the two
    figures, 'too close' under RIG_MIN_M, '' with no rig down."""
    if d is None:
        return ""
    if d >= RIG_SPACING_M:
        return "clear"
    if d >= RIG_MIN_M:
        return "tight"
    return "too close"


class RigRun:
    """Rigs planned on one body, and the ones put down so far.

    A rig is taken as placed when the SRV stands still for DWELL_S within
    ARRIVE_M of the spot being guided to; the position it stood at is kept,
    not the planned one. ``mark`` records one by hand, wherever the SRV is.
    """

    def __init__(self, body: str, radius_m: float,
                 planned: Iterable[tuple[float, float]] = ()) -> None:
        self.body = body
        self.radius = float(radius_m)
        self.planned = list(planned)
        self.index = 0
        self.placed: list[tuple[float, float]] = []
        self._still: list[tuple[float, float, float]] = []   # (t, lat, lon)
        self._held = False

    @property
    def done(self) -> bool:
        return bool(self.planned) and self.index >= len(self.planned)

    def current(self) -> Optional[tuple[float, float]]:
        if 0 <= self.index < len(self.planned):
            return self.planned[self.index]
        return None

    def skip(self) -> None:
        if self.index < len(self.planned):
            self.index += 1
        self._held = False

    def mark(self, lat: float, lon: float) -> None:
        self.placed.append((lat, lon))
        if self.current() is not None and \
                self._dist(lat, lon, *self.current()) <= ARRIVE_M:
            self.index += 1
        self._held = True

    def _dist(self, a1, o1, a2, o2) -> float:
        from core.geo import surface_distance
        return surface_distance(a1, o1, a2, o2, self.radius)

    def nearest_placed(self, lat: float, lon: float) -> Optional[float]:
        if not self.placed:
            return None
        return min(self._dist(lat, lon, a, o) for a, o in self.placed)

    def update(self, lat: float, lon: float, now: float, body: str = "") -> bool:
        """One fix. True when it placed the current rig."""
        if body and self.body and body != self.body:
            return False
        self._still.append((now, lat, lon))
        self._still = [s for s in self._still if now - s[0] <= DWELL_S + 1.0]
        if any(self._dist(lat, lon, a, o) > STILL_M for _t, a, o in self._still):
            self._still = [(now, lat, lon)]
            self._held = False
            return False
        if self._held or now - self._still[0][0] < DWELL_S:
            return False
        cur = self.current()
        if cur is None or self._dist(lat, lon, *cur) > ARRIVE_M:
            return False
        if self.nearest_placed(lat, lon) is not None and \
                self.nearest_placed(lat, lon) < RIG_MIN_M / 2:
            return False
        self.placed.append((lat, lon))
        self.index += 1
        self._held = True
        return True

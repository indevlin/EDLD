"""core/map_scene.py — A map, as data every interface can draw.

A scene is plain JSON, so the desktop, the terminal, the overlay and EDAM
draw the same one. Coordinates are metres east (x) and north (y) of the view's
centre; north is up.

    {"v": 1,
     "half": 6000,                 metres from the centre to each edge
     "grid": 1000,                 grid spacing in metres, 0 for none
     "cover": {"cell": 100,        covered ground, a bitmap of square cells
               "x0": -6000, "y0": 6000,   the top-left corner (north-west)
               "cols": 120, "rows": 120,
               "rle": [[12, 30, 78], …]}, each row from the north: runs of
                                          uncovered, covered, uncovered… cells
     "shapes": [
       {"t": "ring", "x", "y", "r", "tone", "dash"},
       {"t": "band", "x", "y", "r0", "r1", "tone"},   a filled annulus
       {"t": "line", "pts": [[x, y], …], "tone", "dash", "closed"},
       {"t": "dot",  "x", "y", "tone", "label", "size"}],   size: 1 small … 3 large
     "self": {"x", "y", "heading"},  where the commander is, or absent
     "caption": "…"}

Tones are the theme's: fg, dim, accent, good, warn, crit. Shapes are drawn in
order, so later ones sit on top; ``self`` is drawn last.

No Qt, no Textual.
"""

from __future__ import annotations

import math
from typing import Iterable, Optional

VERSION = 1
TONES = ("fg", "dim", "accent", "good", "warn", "crit")

#: Grid spacings a map picks from, metres.
_GRID_STEPS = (10, 25, 50, 100, 250, 500, 1000, 2000, 5000)


def grid_for(half_m: float) -> int:
    """The spacing that puts about three lines either side of the centre."""
    want = half_m / 3.0
    return min(_GRID_STEPS, key=lambda g: abs(math.log(g / want)))


def scene(half_m: float, *, grid: Optional[int] = None, cover: Optional[dict] = None,
          shapes: Iterable[dict] = (), me: Optional[dict] = None, caption: str = "") -> dict:
    out = {"v": VERSION, "half": float(half_m),
           "grid": int(grid_for(half_m) if grid is None else grid),
           "shapes": list(shapes), "caption": str(caption)}
    if cover:
        out["cover"] = cover
    if me is not None:
        out["self"] = me
    return out


def ring(x, y, r, tone="dim", dash=False) -> dict:
    return {"t": "ring", "x": round(float(x), 1), "y": round(float(y), 1),
            "r": round(float(r), 1), "tone": tone, "dash": bool(dash)}


def band(x, y, r0, r1, tone="warn") -> dict:
    return {"t": "band", "x": round(float(x), 1), "y": round(float(y), 1),
            "r0": round(float(r0), 1), "r1": round(float(r1), 1), "tone": tone}


def line(pts, tone="accent", dash=False, closed=False) -> dict:
    return {"t": "line", "pts": [[round(float(x), 1), round(float(y), 1)] for x, y in pts],
            "tone": tone, "dash": bool(dash), "closed": bool(closed)}


def dot(x, y, tone="fg", label="", size=2) -> dict:
    return {"t": "dot", "x": round(float(x), 1), "y": round(float(y), 1),
            "tone": tone, "label": str(label), "size": int(size)}


def me(x=0.0, y=0.0, heading=None) -> dict:
    return {"x": round(float(x), 1), "y": round(float(y), 1),
            "heading": None if heading is None else round(float(heading), 1)}


# ── Covered ground as runs ────────────────────────────────────────────────────

def rle_row(cells: Iterable[int]) -> list[int]:
    """[0,0,1,1,1,0] → [2, 3, 1]: alternating runs, uncovered first."""
    out, cur, n = [], 0, 0
    for c in cells:
        c = 1 if c else 0
        if c == cur:
            n += 1
        else:
            out.append(n)
            cur, n = c, 1
    out.append(n)
    return out


def unrle_row(runs: list[int], cols: int) -> list[int]:
    out: list[int] = []
    v = 0
    for n in runs:
        out += [v] * int(n)
        v ^= 1
    return (out + [0] * cols)[:cols]


def covered_cells(cover: dict) -> Iterable[tuple[int, int]]:
    """(col, row) of every covered cell, row 0 the northernmost."""
    for r, runs in enumerate(cover.get("rle") or []):
        c, v = 0, 0
        for n in runs:
            if v:
                for k in range(c, c + int(n)):
                    yield k, r
            c += int(n)
            v ^= 1


def zoom_label(z: float) -> str:
    return f"{z:g}x"


def across(half_m: float) -> str:
    w = 2 * half_m
    return f"{w / 1000:g} km" if w >= 1000 else f"{w:.0f} m"


def commodity_code(name: str, taken: Optional[dict] = None) -> str:
    """Two letters for a deposit's dot: the first of each word, or the first
    two of one; kept distinct per map through ``taken`` (code → name)."""
    words = [w for w in "".join(ch if ch.isalnum() else " " for ch in name or "").split() if w]
    if not words:
        return "?"
    picks = []
    if len(words) > 1:
        picks.append((words[0][0] + words[1][0]).upper())
    w = words[0]
    picks += [(w[0] + w[i]).upper() for i in range(1, len(w))]
    picks.append(w[:2].upper())
    if taken is None:
        return picks[0]
    for p in picks:
        if taken.get(p, name) == name:
            taken[p] = name
            return p
    return picks[0]

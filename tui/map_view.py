"""tui/map_view.py — A core/map_scene.py scene in the terminal, in braille.

Each character is a 2 × 4 grid of dots, so a map 48 characters wide is 96 dots
across. A character takes the colour of the most important thing drawn in it:
the commander, then a deposit or rig, then lines and circles, then covered
ground. Labels are written over the map beside their dot.
"""
from __future__ import annotations

import math

from rich.text import Text
from textual.widget import Widget

#: Dot (dx, dy) in a character → its braille bit.
_BITS = {(0, 0): 0x01, (0, 1): 0x02, (0, 2): 0x04, (1, 0): 0x08,
         (1, 1): 0x10, (1, 2): 0x20, (0, 3): 0x40, (1, 3): 0x80}

_TONE_KEY = {"fg": "fg", "dim": "dim", "accent": "accent", "good": "green",
             "warn": "amber", "crit": "red"}

_ARROWS = "↑↗→↘↓↙←↖"


def _palette(theme: str) -> dict:
    try:
        from core.palette import rgb
        return rgb(theme)
    except Exception:
        return {"fg": "#cfd6e4", "dim": "#7a8494", "accent": "#7aa2d2",
                "green": "#7ee787", "amber": "#e3b341", "red": "#f85149", "bg": "#0b0e14"}


def render_text(scene: dict, cols: int, rows: int, theme: str = "default") -> Text:
    """``scene`` drawn ``cols`` × ``rows`` characters."""
    cols, rows = max(8, int(cols)), max(4, int(rows))
    pal = _palette(theme)
    W, H = cols * 2, rows * 4
    half = float(scene.get("half") or 1.0)
    # Characters are about twice as tall as wide: the map spans the width, and
    # as much ground north and south as the rows allow at the same scale.
    k = W / (2 * half)

    bits = [[0] * cols for _ in range(rows)]
    prio = [[-1] * cols for _ in range(rows)]
    tone = [["dim"] * cols for _ in range(rows)]
    over: dict[tuple[int, int], tuple[str, str]] = {}

    def plot(px: float, py: float, t: str, p: int) -> None:
        ix, iy = int(px), int(py)
        if not (0 <= ix < W and 0 <= iy < H):
            return
        c, r = ix // 2, iy // 4
        if p < prio[r][c]:
            return
        if p > prio[r][c]:
            bits[r][c] = 0
            prio[r][c] = p
            tone[r][c] = t
        bits[r][c] |= _BITS[(ix % 2, iy % 4)]

    def to_px(x: float, y: float) -> tuple[float, float]:
        return W / 2 + x * k, H / 2 - y * k

    cover = scene.get("cover")
    if cover:
        cell = float(cover.get("cell", 1.0))
        x0, y0 = float(cover.get("x0", -half)), float(cover.get("y0", half))
        for r, runs in enumerate(cover.get("rle") or []):
            c, v = 0, 0
            for n in runs:
                n = int(n)
                if v:
                    xa, ya = to_px(x0 + c * cell, y0 - r * cell)
                    xb, yb = to_px(x0 + (c + n) * cell, y0 - (r + 1) * cell)
                    for py in range(max(0, int(ya)), min(H, int(math.ceil(yb)))):
                        for px in range(max(0, int(xa)), min(W, int(math.ceil(xb)))):
                            if (px + py) % 2 == 0:
                                plot(px, py, "dim", 0)
                c += n
                v ^= 1

    def seg(a, b, t, p, dash=False) -> None:
        (xa, ya), (xb, yb) = to_px(*a), to_px(*b)
        n = int(max(abs(xb - xa), abs(yb - ya))) + 1
        for i in range(n + 1):
            if dash and (i // 3) % 2:
                continue
            f = i / n if n else 0
            plot(xa + (xb - xa) * f, ya + (yb - ya) * f, t, p)

    for s in scene.get("shapes") or []:
        t = s.get("t")
        tn = s.get("tone", "fg")
        if t in ("ring", "band"):
            r = float(s.get("r") or s.get("r1") or 0)
            steps = max(24, int(2 * math.pi * r * k))
            for i in range(steps):
                if s.get("dash") and (i // 3) % 2:
                    continue
                a = 2 * math.pi * i / steps
                px, py = to_px(s["x"] + r * math.cos(a), s["y"] + r * math.sin(a))
                plot(px, py, tn, 1)
        elif t == "line":
            pts = s.get("pts") or []
            pairs = list(zip(pts, pts[1:])) + ([(pts[-1], pts[0])] if s.get("closed")
                                                and len(pts) > 2 else [])
            for a, b in pairs:
                seg(a, b, tn, 1, bool(s.get("dash")))
        elif t == "dot":
            px, py = to_px(s["x"], s["y"])
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    plot(px + dx, py + dy, tn, 2)
            label = str(s.get("label") or "")
            if label and 0 <= px < W and 0 <= py < H:
                c, r = int(px) // 2 + 1, int(py) // 4
                for i, ch in enumerate(label[:3]):
                    if c + i < cols:
                        over[(c + i, r)] = (ch, tn)

    me = scene.get("self")
    if me is not None:
        px, py = to_px(me.get("x", 0), me.get("y", 0))
        h = me.get("heading")
        ch = "●" if h is None else _ARROWS[int(((float(h) % 360) + 22.5) // 45) % 8]
        if 0 <= px < W and 0 <= py < H:
            over[(int(px) // 2, int(py) // 4)] = (ch, "fg")

    out = Text()
    for r in range(rows):
        for c in range(cols):
            if (c, r) in over:
                ch, tn = over[(c, r)]
                out.append(ch, style=f"bold {pal.get(_TONE_KEY.get(tn, 'fg'), '#ffffff')}")
                continue
            b = bits[r][c]
            colour = pal.get(_TONE_KEY.get(tone[r][c], "dim"), "#888888")
            out.append(chr(0x2800 + b) if b else " ", style=colour)
        if r < rows - 1:
            out.append("\n")
    cap = str(scene.get("caption") or "")
    if cap:
        out.append("\n" + cap[:cols], style=pal.get("dim", "#888888"))
    return out


class MapRow(Widget):
    """A map row: as wide as the window, half as many rows tall.

    ``side=True`` stands it beside other rows instead: as tall as it is given,
    twice as many columns wide (a character is about twice as tall as wide),
    up to SIDE_SHARE of its parent's width.
    """

    DEFAULT_CSS = """
    MapRow { width: 1fr; height: 22; }
    MapRow.side { width: 44; height: 1fr; }
    """

    SIDE_SHARE = 0.6

    def __init__(self, scene: dict, theme: str = "default", side: bool = False,
                 **kwargs) -> None:
        super().__init__(classes="side" if side else "", **kwargs)
        self.scene = scene or {}
        self._theme = theme
        self._side = side
        #: Set to take zoom (+1 in, -1 out) from the mouse wheel over the map,
        #: and from + / - while it has focus (a click gives it focus).
        self.on_zoom = None

    @property
    def can_focus(self) -> bool:            # type: ignore[override]
        return self.on_zoom is not None

    def on_mouse_scroll_up(self, event) -> None:
        if self.on_zoom is not None:
            event.stop()
            self.on_zoom(1)

    def on_mouse_scroll_down(self, event) -> None:
        if self.on_zoom is not None:
            event.stop()
            self.on_zoom(-1)

    def on_key(self, event) -> None:
        if self.on_zoom is None:
            return
        if event.character in ("+", "="):
            event.stop()
            self.on_zoom(1)
        elif event.character in ("-", "_"):
            event.stop()
            self.on_zoom(-1)

    def set_scene(self, scene: dict) -> None:
        self.scene = scene or {}
        self.refresh()

    def on_resize(self, _event) -> None:
        if self._side:
            parent = getattr(self.parent, "size", None)
            room = int(parent.width * self.SIDE_SHARE) if parent else 80
            want = max(16, min(room, (self.size.height - 1) * 2))
            if self.styles.width is None or self.styles.width.value != want:
                self.styles.width = want
            return
        want = max(10, min(36, self.size.width // 2)) + 1
        if self.styles.height is None or self.styles.height.value != want:
            self.styles.height = want

    def render(self) -> Text:
        theme = getattr(getattr(self, "app", None), "_theme", self._theme) or self._theme
        cols = max(8, self.size.width)
        rows = max(4, self.size.height - 1)
        return render_text(self.scene, cols, rows, theme)

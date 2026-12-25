"""tui/panels.py — EDCARS DISPLAY's Panels in the terminal: figure tiles,
panel boxes, declared pairs side by side where they fit, and bars of block
characters beside table rows (core/display.py)."""
from __future__ import annotations

from textual.containers import Grid, Horizontal, Vertical
from textual.widgets import Static

from core import display as D

#: Cells a bar takes beside a table row.
BAR_CELLS = 10
_EIGHTHS = " ▏▎▍▌▋▊▉█"

_ACTIVE = D.LIST


def active() -> str:
    return _ACTIVE


def set_active(display_id: str | None) -> str:
    global _ACTIVE
    _ACTIVE = display_id if display_id in D.DISPLAY_NAMES else D.LIST
    return _ACTIVE


def bar_text(frac: float, cells: int = BAR_CELLS) -> str:
    """A share as block characters, ``cells`` wide."""
    eighths = round(max(0.0, min(1.0, float(frac or 0))) * cells * 8)
    full, part = divmod(eighths, 8)
    out = "█" * full + (_EIGHTHS[part] if part and full < cells else "")
    return out.ljust(cells)


class PanelBox(Vertical):
    """One heading's rows in a box of their own."""


class PairBox(Horizontal):
    """Two panels declared a pair: side by side, or one above the other when
    too narrow for both."""

    def on_resize(self, event) -> None:
        want = "horizontal" if event.size.width >= 2 * D.PANEL_MIN_CELLS + 1 else "vertical"
        if self.styles.layout is None or self.styles.layout.name != want:
            self.styles.layout = want
            for child in self.children:
                child.styles.width = "1fr" if want == "horizontal" else "100%"


class Tile(Static):
    pass


class TilesRow(Grid):
    """Headline figures, as many to a line as fit."""

    TILE_MIN = 22

    def __init__(self, tiles, **kw) -> None:
        self._n = len(tiles)
        super().__init__(*[Tile(f"[b]{v}[/b]\n[dim]{c}[/dim]",
                                classes="tile " + ("tile-" + cl.split()[-1] if cl else ""))
                           for v, c, cl in tiles], **kw)
        self.styles.grid_size_columns = max(1, self._n)

    def on_resize(self, event) -> None:
        cols = max(1, min(self._n, event.size.width // self.TILE_MIN))
        self.styles.grid_size_columns = cols
        self.styles.height = 4 * -(-self._n // cols)

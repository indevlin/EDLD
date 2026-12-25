"""gui/panels.py — EDCARS DISPLAY's Panels on the desktop: figure tiles, panel
frames, declared pairs drawn side by side where they fit, and bars beside
table rows (core/display.py)."""
from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QBoxLayout, QFrame, QGridLayout, QLabel, QSizePolicy,
                               QVBoxLayout, QWidget)

from core import display as D

#: Width of a bar beside a table row, in pixels.
BAR_W = 84
_GAP = 10

_ACTIVE = D.LIST


def active() -> str:
    """The display the desktop windows draw in."""
    return _ACTIVE


def set_active(display_id: str | None) -> str:
    global _ACTIVE
    _ACTIVE = display_id if display_id in D.DISPLAY_NAMES else D.LIST
    return _ACTIVE


def _hold_scroll(w: QWidget) -> None:
    """The scroll area holding ``w`` measures its rows again."""
    p = w.parentWidget()
    while p is not None:
        hold = getattr(p, "_hold", None)
        if callable(hold):
            QTimer.singleShot(0, hold)
            return
        p = p.parentWidget()


class BarCell(QWidget):
    """A row's share as a bar: the track, filled to ``frac``."""

    def __init__(self, frac: float, palette: dict, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._frac = max(0.0, min(1.0, float(frac or 0)))
        self._fill = QColor(palette.get("accent", "#9b59b6"))
        self._track = QColor(palette.get("border", "#302845"))
        self.setFixedWidth(BAR_W)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Preferred)
        self.setAttribute(Qt.WA_TranslucentBackground, True)

    def paintEvent(self, _ev) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        h = 6
        y = (self.height() - h) / 2
        w = self.width() - 8
        p.setPen(Qt.NoPen)
        p.setBrush(self._track)
        p.drawRoundedRect(QRectF(4, y, w, h), 3, 3)
        if self._frac > 0:
            p.setBrush(self._fill)
            p.drawRoundedRect(QRectF(4, y, max(h, w * self._frac), h), 3, 3)
        p.end()


def bar_spacer() -> QWidget:
    """Room under a table's headings for its rows' bars."""
    w = QWidget()
    w.setFixedWidth(BAR_W)
    w.setAttribute(Qt.WA_TranslucentBackground, True)
    return w


class PanelFrame(QFrame):
    """One heading's rows in a frame of their own."""

    def __init__(self, rows: list, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setProperty("panel", True)
        self.setAttribute(Qt.WA_StyledBackground, True)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 6)
        lay.setSpacing(0)
        for w in rows:
            lay.addWidget(w)
        lay.addStretch(1)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)


class PanelBlock(QWidget):
    """A panel the full width, or a declared pair side by side; a pair too
    narrow for two panels is drawn one above the other."""

    def __init__(self, frames: list[QWidget], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._pair = len(frames) > 1
        self._lay = QBoxLayout(QBoxLayout.LeftToRight, self)
        self._lay.setContentsMargins(6, 5, 6, 5)
        self._lay.setSpacing(_GAP)
        for f in frames:
            self._lay.addWidget(f, 1)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)

    def _fits(self, width: int) -> bool:
        return width >= 2 * D.PANEL_MIN_PX + _GAP + 12

    def resizeEvent(self, ev) -> None:
        super().resizeEvent(ev)
        if not self._pair:
            return
        want = QBoxLayout.LeftToRight if self._fits(ev.size().width()) else QBoxLayout.TopToBottom
        if self._lay.direction() != want:
            self._lay.setDirection(want)
            self.updateGeometry()
            _hold_scroll(self)




class _Tile(QFrame):
    def __init__(self, value: str, caption: str, classes: str, html) -> None:
        super().__init__()
        self.setProperty("tile", True)
        self.setAttribute(Qt.WA_StyledBackground, True)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 6, 10, 7)
        lay.setSpacing(2)
        v = QLabel(html(value))
        v.setTextFormat(Qt.RichText)
        v.setProperty("role", "tile-value")
        tone = next((c for c in ("health-crit", "health-warn", "health-good", "highlight")
                     if c in (classes or "").split()), "")
        if tone:
            v.setProperty("tone", tone)
        c = QLabel(html(caption))
        c.setTextFormat(Qt.RichText)
        c.setProperty("role", "tile-caption")
        c.setWordWrap(True)
        lay.addWidget(v)
        lay.addWidget(c)
        lay.addStretch(1)


class TilesRow(QWidget):
    """Headline figures, as many to a line as fit."""

    TILE_MIN = 150

    def __init__(self, tiles, html, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._tiles = [_Tile(v, c, cl, html) for v, c, cl in tiles]
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(6, 6, 6, 5)
        self._grid.setSpacing(8)
        self._cols = 0
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self._place(len(self._tiles))

    def _place(self, cols: int) -> None:
        cols = max(1, min(cols, len(self._tiles)))
        if cols == self._cols:
            return
        self._cols = cols
        for t in self._tiles:
            self._grid.removeWidget(t)
        for i, t in enumerate(self._tiles):
            self._grid.addWidget(t, i // cols, i % cols)
        for c in range(len(self._tiles)):
            self._grid.setColumnStretch(c, 1 if c < cols else 0)
        self.updateGeometry()
        _hold_scroll(self)

    def resizeEvent(self, ev) -> None:
        super().resizeEvent(ev)
        self._place((ev.size().width() - 12) // (self.TILE_MIN + 8))

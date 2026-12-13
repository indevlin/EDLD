"""gui/consoles.py — how each console dresses the EDCARS layout.

    EDCARS    the band and the elbow, pills down the rail (Euro Caps)
    ORDER     Imperial: gray steel, indicator lights, chamfered black glass
              (Rajdhani)
    REBEL     Rebel: cream consoles, round lamps, screens in bezels
              (Saira Condensed)
    ROGUE     independent: worn plate, tape labels, toggles, amber CRTs
              (VT323, the labels in Permanent Marker)
    DRIFTER   olive plate, brass trim, hazard stripes (Saira Stencil One)
    VECTOR    blue lines on black, square corners, a grid (Orbitron)
    CIRCUIT   edge-lit glass, rounded light lines, traces (Orbitron)
    PULSE     red light lines, cut corners, chevrons (Orbitron)
    HUNTER    a red field, scan lines, brackets, figures (Share Tech Mono)
    VISOR     red lenses, a heading tape, segmented gauges (Rajdhani)

The faces are bundled in fonts/ with their licenses (THIRD-PARTY-NOTICES.md).
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor, QFont, QFontDatabase, QPainter, QPainterPath, QPen, QPolygonF,
)

from core import edcars as H

# ── Faces ─────────────────────────────────────────────────────────────────────

_FAMILIES: dict[str, str] = {}


def _family(filename: str, fallback: str) -> str:
    """Register a bundled face once and return its family, or ``fallback``.
    Looked for beside the code, or in the frozen bundle."""
    if filename in _FAMILIES:
        return _FAMILIES[filename]
    base = getattr(sys, "_MEIPASS", None)
    root = Path(base) if base else Path(__file__).resolve().parents[1]
    family = ""
    path = root / "fonts" / filename
    if path.is_file():
        fid = QFontDatabase.addApplicationFont(str(path))
        fams = QFontDatabase.applicationFontFamilies(fid) if fid >= 0 else []
        family = fams[0] if fams else ""
    _FAMILIES[filename] = family or fallback
    return _FAMILIES[filename]


# ── Consoles ──────────────────────────────────────────────────────────────────

class Console:
    """The original dress, EDCARS's own. The others override what they draw
    differently."""

    id = H.EDCARS_ID

    #: The chrome's face: file, fallback, whether it is drawn thickened (it
    #: has no bold of its own), and how its sizes compare with Euro Caps'.
    face_file = "EUROCAPS.TTF"
    face_fallback = "Arial Narrow"
    synthetic_bold = True
    scale = 1.0
    #: The face of the rail's labels, when it is not the chrome's.
    label_file = ""
    label_fallback = ""
    #: The pills are painted here rather than by the style sheet.
    painted_pills = False

    # Faces ─────────────────────────────────────────────────────────────────

    def family(self) -> str:
        return _family(self.face_file, self.face_fallback)

    def label_family(self) -> str:
        if not self.label_file:
            return self.family()
        return _family(self.label_file, self.label_fallback or self.family())

    def weight(self) -> str:
        """The style sheet's weight for the chrome."""
        return "bold"

    def pt(self, size: float) -> str:
        return f"{size * self.scale:g}pt"

    def font(self, pt: float, bold: bool = True) -> QFont:
        f = QFont(self.family())
        f.setPointSizeF(pt * self.scale)
        f.setBold(bold and self.weight() == "bold")
        if bold and self.synthetic_bold:
            # Euro Caps kerns some pairs very tight (L under O by 18 % of the
            # em), and a thickened L ran into the O — "LOGISTICS",
            # "EXPLORATION". So kerning is off, and 3 % more spacing makes
            # room for the extra weight.
            f.setKerning(False)
            f.setLetterSpacing(QFont.PercentageSpacing, 103)
        return f

    def label_font(self, pt: float) -> QFont:
        if not self.label_file:
            return self.font(pt)
        f = QFont(self.label_family())
        f.setPointSizeF(pt)
        return f

    # Header ────────────────────────────────────────────────────────────────

    def header_margins(self) -> tuple[int, int]:
        from gui.edcars import CAP_W, FILLET_R, GAP, RAIL_W
        return RAIL_W + FILLET_R + 6, CAP_W + GAP + 14

    def paint_header(self, p: QPainter, w: int, h: int, ink) -> None:
        from gui.edcars import BAND_H, CAP_W, ELBOW_R, FILLET_R, GAP, RAIL_W
        acc = QColor(ink.accent)
        # Elbow: the full height, rounded at the top left.
        elbow = QPainterPath()
        elbow.addRoundedRect(QRectF(0, 0, RAIL_W + ELBOW_R, h + ELBOW_R), ELBOW_R, ELBOW_R)
        clip = QPainterPath()
        clip.addRect(QRectF(0, 0, RAIL_W, h))
        p.fillPath(elbow.intersected(clip), acc)
        # Band, from the elbow to the cap.
        p.fillRect(QRectF(RAIL_W - 1, 0, w - RAIL_W - CAP_W - GAP + 1, BAND_H), acc)
        # The concave fillet joining them.
        fillet = QPainterPath()
        fillet.addRect(QRectF(RAIL_W - 1, BAND_H - 1, FILLET_R + 1, FILLET_R + 1))
        hole = QPainterPath()
        hole.addEllipse(QRectF(RAIL_W, BAND_H, FILLET_R * 2, FILLET_R * 2))
        p.fillPath(fillet.subtracted(hole), acc)
        # The cap.
        cap = QPainterPath()
        cap.addRoundedRect(QRectF(w - CAP_W, 0, CAP_W + BAND_H / 2, BAND_H),
                           BAND_H / 2, BAND_H / 2)
        cap_clip = QPainterPath()
        cap_clip.addRect(QRectF(w - CAP_W, 0, CAP_W, BAND_H))
        p.fillPath(cap.intersected(cap_clip), QColor(ink.cap))

    def band_text(self, ink) -> str:
        return ink.bg

    # Rail ──────────────────────────────────────────────────────────────────

    def paint_fill(self, p: QPainter, w: int, h: int, ink) -> None:
        from gui.edcars import ELBOW_R
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, -ELBOW_R, w + ELBOW_R, h + ELBOW_R), ELBOW_R, ELBOW_R)
        clip = QPainterPath()
        clip.addRect(QRectF(0, 0, w, h))
        p.fillPath(path.intersected(clip), QColor(ink.fill))

    def paint_pill(self, p: QPainter, btn, ink) -> None:
        """Drawn over the style sheet's pill: the lamps, where a console has
        them. With ``painted_pills``, the whole pill."""

    # Frames ────────────────────────────────────────────────────────────────

    #: Left, top, right, bottom of the window's body inside its frame, and
    #: the frame's own indent on the left (EDCARS's accent rule sits there).
    holder_margins = (6, 4, 4, 4)
    frame_indent = 11

    def paint_frame(self, p: QPainter, frame, ink) -> None:
        title = frame.title.geometry()
        x0 = title.right() + 4
        y = title.center().y() - 3
        if x0 < frame.width() - 8:
            bar = QPainterPath()
            bar.addRoundedRect(QRectF(x0, y, frame.width() - x0, 6), 3, 3)
            p.fillPath(bar, QColor(ink.fill))
        top = title.bottom() + 4
        rule = QPainterPath()
        rule.addRoundedRect(QRectF(0, top, 5, frame.height() - top), 2.5, 2.5)
        p.fillPath(rule, QColor(ink.accent))

    # Style sheet ───────────────────────────────────────────────────────────

    def qss(self, ink, s: str) -> str:
        """The rules for the chrome under ``s`` (a selector scope)."""
        fam = self.family()
        wt = self.weight()
        return f"""
{s} QPushButton#edcarsPill {{
    background-color: {ink.pill};
    color: {ink.bg};
    border: none;
    border-radius: 0px;
    font-family: "{fam}";
    font-size: {self.pt(12)};
    font-weight: {wt};
    text-align: right;
    padding: 14px 14px 5px 8px;
    min-height: 20px;
}}
{s} QPushButton#edcarsPill:hover {{ background-color: {ink.pill_hover}; }}
{s} QPushButton#edcarsPill:checked {{ background-color: {ink.accent}; }}
{s} QPushButton#edcarsPill[pulse="on"] {{ background-color: {ink.red}; color: {ink.bg}; }}
{s} QPushButton#edcarsPill[pulse="dim"] {{ background-color: {ink.red_dim}; color: {ink.bg}; }}
{s} QLabel#edcarsCmdr, {s} QLabel#edcarsClock {{ color: {self.band_text(ink)}; background: transparent;
    font-family: "{fam}"; font-size: {self.pt(19)}; font-weight: {wt}; }}
{s} QLabel#edcarsKey {{ color: {ink.dim}; background: transparent;
    font-family: "{fam}"; font-size: {self.pt(9)}; font-weight: {wt}; }}
{s} QLabel#edcarsFrameTitle {{ color: {ink.accent}; background: transparent;
    font-family: "{fam}"; font-size: {self.pt(12)}; padding: 0px 10px 0px 0px; }}
{s} QWidget#edcarsFrameBody {{ background-color: {ink.block_bg}; }}
{s} QWidget#edcarsRadio {{ background-color: {ink.bg}; }}
{s} QLabel#edcarsRadioState {{ color: {ink.dim}; font-family: "{fam}"; font-size: {self.pt(9)}; }}
{s} QPushButton[role="helm"] {{
    background-color: {ink.pill};
    color: {ink.bg};
    border: none;
    border-radius: 8px;
    font-family: "{fam}";
    font-size: {self.pt(11)};
    font-weight: {wt};
    text-align: right;
    padding: 12px 10px 4px 8px;
}}
{s} QPushButton[role="helm"]:hover {{ background-color: {ink.pill_hover}; }}
{s} QPushButton[role="helm"][lit="true"] {{ background-color: {ink.accent}; }}
{s} QPushButton[role="helm"]:disabled {{ background-color: {ink.fill}; color: {ink.dim}; }}
{s} QLabel#helmGroupTitle {{ color: {ink.accent}; background: transparent;
    font-family: "{fam}"; font-size: {self.pt(10)}; font-weight: {wt}; }}
"""

    def dialog_qss(self, ink, s: str) -> str:
        """Dialogs opened from the console (``s`` scopes them): headings set
        as the frames' titles, their buttons as the Helm panel's."""
        fam = self.family()
        wt = self.weight()
        return f"""
{s} {{ background-color: {ink.bg}; }}
{s} QLabel[role="section"] {{
    color: {ink.accent};
    font-family: "{fam}";
    font-size: {self.pt(12)};
    font-weight: normal;
    letter-spacing: 0px;
}}
{s} QDialogButtonBox QPushButton {{
    background-color: {ink.pill};
    color: {ink.bg};
    border: none;
    border-radius: 8px;
    font-family: "{fam}";
    font-size: {self.pt(11)};
    font-weight: {wt};
    padding: 8px 18px 3px 18px;
    min-width: 64px;
}}
{s} QDialogButtonBox QPushButton:hover {{ background-color: {ink.pill_hover}; }}
{s} QDialogButtonBox QPushButton[role="primary"],
{s} QDialogButtonBox QPushButton:default {{ background-color: {ink.accent}; }}
"""


# ── ORDER ─────────────────────────────────────────────────────────────────────

STEEL = "#2b2f34"          # panels and pills
STEEL_EDGE = "#4a4f56"     # their lit top edge, and the rules
STEEL_HI = "#353a40"       # a pill under the pointer
STEEL_TEXT = "#c9ccd1"     # a pill's label
STEEL_DARK = "#16181b"     # the rail behind the pills
STEEL_GLASS = "#5a5f66"    # the edge of a screen
LED_OFF = "#3a3e44"
PANEL_WHITE = "#e8eaed"    # the lit pill
PANEL_BLACK = "#000000"


def _glow(p: QPainter, rect: QRectF, colour: str, round_: bool) -> None:
    c = QColor(colour)
    halo = QColor(c)
    halo.setAlpha(70)
    grown = rect.adjusted(-3, -3, 3, 3)
    p.setPen(Qt.NoPen)
    p.setBrush(halo)
    if round_:
        p.drawEllipse(grown)
    else:
        p.drawRect(grown)
    p.setBrush(c)
    if round_:
        p.drawEllipse(rect)
    else:
        p.drawRect(rect)


def _lamp_colour(btn, ink, lit: str, off: str) -> tuple[str, bool]:
    pulse = btn.property("pulse") or ""
    if pulse == "on":
        return ink.red, True
    if pulse == "dim":
        return ink.red_dim, False
    if btn.isChecked():
        return lit, True
    return off, False


class Order(Console):
    id = H.ORDER_ID
    face_file = "Rajdhani-Bold.ttf"
    face_fallback = "Arial Narrow"
    synthetic_bold = False
    scale = 1.05

    def header_margins(self) -> tuple[int, int]:
        from gui.edcars import RAIL_W
        return RAIL_W + 22, 22

    def paint_header(self, p: QPainter, w: int, h: int, ink) -> None:
        from gui.edcars import BAND_H, RAIL_W
        # The block over the rail, a grid of indicator lights in it.
        p.fillRect(QRectF(0, 0, RAIL_W, h), QColor(STEEL))
        p.fillRect(QRectF(RAIL_W - 1, 0, 1, h), QColor(STEEL_EDGE))
        lit = {0: ink.accent, 2: ink.green, 4: PANEL_WHITE, 6: ink.accent,
               9: ink.green, 12: ink.accent, 13: ink.green, 15: PANEL_WHITE,
               16: PANEL_WHITE, 19: ink.accent, 22: ink.green}
        cols, rows, gap = 8, 3, 5
        cw = (RAIL_W - 32 - gap * (cols - 1)) / cols
        top = (BAND_H - rows * 8 - (rows - 1) * gap) / 2
        for i in range(cols * rows):
            r, c = divmod(i, cols)
            p.fillRect(QRectF(16 + c * (cw + gap), top + r * (8 + gap), cw, 8),
                       QColor(lit.get(i, LED_OFF)))
        # The band, black, over a rule of the accent.
        p.fillRect(QRectF(RAIL_W, 0, w - RAIL_W, BAND_H), QColor(PANEL_BLACK))
        p.fillRect(QRectF(RAIL_W, BAND_H - 2, w - RAIL_W, 2), QColor(ink.accent))
        # The strip's floor.
        p.fillRect(QRectF(RAIL_W, h - 1, w - RAIL_W, 1), QColor(STEEL))

    def band_text(self, ink) -> str:
        return ink.fg

    def paint_fill(self, p: QPainter, w: int, h: int, ink) -> None:
        # Spare tiles of the panel, one of them lit, gathered at the foot.
        p.fillRect(QRectF(0, 0, w, h), QColor(STEEL_DARK))
        cols, gap, pad, th = 4, 6, 16, 22
        cw = (w - pad * 2 - gap * (cols - 1)) / cols
        rows = max(0, min(4, int((h - pad) // (th + gap))))
        for r in range(rows):
            for c in range(cols):
                x = pad + c * (cw + gap)
                y = h - pad - (r + 1) * th - r * gap
                colour = ink.accent if (r, c) == (0, 3) else (LED_OFF if (r + c) % 3 == 0 else STEEL)
                p.fillRect(QRectF(x, y, cw, th), QColor(colour))

    def paint_pill(self, p: QPainter, btn, ink) -> None:
        colour, glow = _lamp_colour(btn, ink, ink.accent, LED_OFF)
        side = 10
        rect = QRectF(14, (btn.height() - side) / 2, side, side)
        if glow:
            _glow(p, rect, colour, round_=False)
        else:
            p.fillRect(rect, QColor(colour))

    holder_margins = (12, 10, 12, 10)
    frame_indent = 0

    def paint_frame(self, p: QPainter, frame, ink) -> None:
        title = frame.title.geometry()
        x0 = title.right() + 8
        y = title.center().y()
        if x0 < frame.width() - 8:
            p.fillRect(QRectF(x0, y, frame.width() - x0, 1), QColor(STEEL_EDGE))
        # The screen: black glass in a thin steel edge, its corners cut.
        top = title.bottom() + 5
        r = QRectF(0.5, top + 0.5, frame.width() - 1, frame.height() - top - 1)
        k = 14
        poly = QPolygonF([QPointF(r.left() + k, r.top()), QPointF(r.right(), r.top()),
                          QPointF(r.right(), r.bottom() - k),
                          QPointF(r.right() - k, r.bottom()),
                          QPointF(r.left(), r.bottom()), QPointF(r.left(), r.top() + k)])
        p.setBrush(QColor(ink.block_bg))
        p.setPen(QPen(QColor(STEEL_GLASS), 1))
        p.drawPolygon(poly)

    def qss(self, ink, s: str) -> str:
        fam = self.family()
        return super().qss(ink, s) + f"""
{s} QPushButton#edcarsPill {{
    background-color: {STEEL};
    color: {STEEL_TEXT};
    border: none;
    border-top: 1px solid {STEEL_EDGE};
    font-size: {self.pt(12)};
    letter-spacing: 2px;
    padding: 12px 14px 10px 32px;
}}
{s} QPushButton#edcarsPill:hover {{ background-color: {STEEL_HI}; }}
{s} QPushButton#edcarsPill:checked {{ background-color: {PANEL_WHITE}; color: #0a0b0d; }}
{s} QPushButton#edcarsPill[pulse="on"], {s} QPushButton#edcarsPill[pulse="dim"] {{
    background-color: {STEEL}; color: {PANEL_WHITE}; }}
{s} QLabel#edcarsFrameTitle {{ color: {STEEL_TEXT}; font-family: "{fam}";
    font-size: {self.pt(12)}; font-weight: bold; letter-spacing: 3px; padding: 0px; }}
{s} QWidget#edcarsFrameBody {{ background: transparent; }}
{s} QWidget#edcarsRadio {{ background-color: {PANEL_BLACK}; border-top: 1px solid {STEEL}; }}
{s} QPushButton[role="helm"] {{
    background-color: {STEEL};
    color: {STEEL_TEXT};
    border: none;
    border-top: 1px solid {STEEL_EDGE};
    border-radius: 0px;
    letter-spacing: 2px;
}}
{s} QPushButton[role="helm"]:hover {{ background-color: {STEEL_HI}; }}
{s} QPushButton[role="helm"][lit="true"] {{ background-color: {PANEL_WHITE}; color: #0a0b0d; }}
{s} QPushButton[role="helm"]:disabled {{ background-color: {STEEL_DARK}; color: {ink.dim}; }}
{s} QLabel#helmGroupTitle {{ color: {STEEL_TEXT}; letter-spacing: 3px; }}
"""

    def dialog_qss(self, ink, s: str) -> str:
        return super().dialog_qss(ink, s) + f"""
{s} QLabel[role="section"] {{ color: {STEEL_TEXT}; font-weight: bold; letter-spacing: 3px; }}
{s} QDialogButtonBox QPushButton {{
    background-color: {STEEL}; color: {STEEL_TEXT};
    border-top: 1px solid {STEEL_EDGE}; border-radius: 0px; letter-spacing: 2px;
}}
{s} QDialogButtonBox QPushButton:hover {{ background-color: {STEEL_HI}; }}
{s} QDialogButtonBox QPushButton[role="primary"],
{s} QDialogButtonBox QPushButton:default {{ background-color: {PANEL_WHITE}; color: #0a0b0d; }}
"""


# ── REBEL ─────────────────────────────────────────────────────────────────────

CREAM = "#e6dcc4"          # the consoles, the bezels, the band
CREAM_HI = "#f3ead6"
CREAM_INK = "#1b222c"      # text on cream
LAMP_OFF = "#8b8270"


class Rebel(Console):
    id = H.REBEL_ID
    face_file = "SairaCondensed-Bold.ttf"
    face_fallback = "Arial Narrow"
    synthetic_bold = False
    scale = 1.1

    def paint_header(self, p: QPainter, w: int, h: int, ink) -> None:
        from gui.edcars import BAND_H, CAP_W, ELBOW_R, FILLET_R, GAP, RAIL_W
        acc = QColor(ink.accent)
        # The elbow in the accent, the band in cream, the cap in amber.
        elbow = QPainterPath()
        elbow.addRoundedRect(QRectF(0, 0, RAIL_W + ELBOW_R, h + ELBOW_R), ELBOW_R, ELBOW_R)
        clip = QPainterPath()
        clip.addRect(QRectF(0, 0, RAIL_W, h))
        p.fillPath(elbow.intersected(clip), acc)
        fillet = QPainterPath()
        fillet.addRect(QRectF(RAIL_W - 1, BAND_H - 1, FILLET_R + 1, FILLET_R + 1))
        hole = QPainterPath()
        hole.addEllipse(QRectF(RAIL_W, BAND_H, FILLET_R * 2, FILLET_R * 2))
        p.fillPath(fillet.subtracted(hole), acc)
        p.fillRect(QRectF(RAIL_W - 1, 0, 8, BAND_H), acc)
        p.fillRect(QRectF(RAIL_W + 8 + GAP, 0, w - RAIL_W - 8 - GAP - CAP_W - GAP, BAND_H),
                   QColor(CREAM))
        cap = QPainterPath()
        cap.addRoundedRect(QRectF(w - CAP_W, 0, CAP_W + BAND_H / 2, BAND_H),
                           BAND_H / 2, BAND_H / 2)
        cap_clip = QPainterPath()
        cap_clip.addRect(QRectF(w - CAP_W, 0, CAP_W, BAND_H))
        p.fillPath(cap.intersected(cap_clip), QColor(ink.amber))

    def band_text(self, ink) -> str:
        return CREAM_INK

    def paint_fill(self, p: QPainter, w: int, h: int, ink) -> None:
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, -40, w, h + 40), 40, 40)
        clip = QPainterPath()
        clip.addRect(QRectF(0, 4, w, h - 4))
        p.fillPath(path.intersected(clip), QColor(ink.accent))
        dark = QColor(CREAM_INK)
        dark.setAlpha(90)
        for i, frac in enumerate((0.7, 0.45, 0.85)):
            y = h - 20 - (2 - i) * 12
            if y > 10:
                p.fillRect(QRectF(16, y, (w - 32) * frac, 6), dark)

    def paint_pill(self, p: QPainter, btn, ink) -> None:
        colour, glow = _lamp_colour(btn, ink, ink.amber, LAMP_OFF)
        side = 14
        rect = QRectF(16, (btn.height() - side) / 2, side, side)
        p.setRenderHint(QPainter.Antialiasing)
        if glow:
            _glow(p, rect, colour, round_=True)
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(colour))
            p.drawEllipse(rect)

    holder_margins = (14, 12, 14, 12)
    frame_indent = 0

    def paint_frame(self, p: QPainter, frame, ink) -> None:
        pass                      # the bezel is the body's own border

    def qss(self, ink, s: str) -> str:
        fam = self.family()
        return super().qss(ink, s) + f"""
{s} QPushButton#edcarsPill {{
    background-color: {CREAM};
    color: {CREAM_INK};
    border: none;
    border-top-left-radius: 22px;
    border-bottom-left-radius: 22px;
    border-top-right-radius: 6px;
    border-bottom-right-radius: 6px;
    font-size: {self.pt(12)};
    letter-spacing: 2px;
    padding: 11px 16px 9px 40px;
}}
{s} QPushButton#edcarsPill:hover {{ background-color: {CREAM_HI}; }}
{s} QPushButton#edcarsPill:checked {{ background-color: {ink.accent}; color: {CREAM_INK}; }}
{s} QPushButton#edcarsPill[pulse="on"] {{ background-color: {ink.red}; color: {CREAM_INK}; }}
{s} QPushButton#edcarsPill[pulse="dim"] {{ background-color: {CREAM}; color: {CREAM_INK}; }}
{s} QLabel#edcarsFrameTitle {{ background-color: {CREAM}; color: {CREAM_INK};
    font-family: "{fam}"; font-size: {self.pt(10)}; font-weight: bold;
    letter-spacing: 3px; padding: 1px 12px; border-radius: 4px; }}
{s} QWidget#edcarsFrameBody {{ background-color: {ink.block_bg};
    border: 6px solid {CREAM}; border-radius: 16px; }}
{s} QWidget#edcarsRadio {{ background-color: {ink.title_bg}; }}
{s} QPushButton[role="helm"] {{
    background-color: {CREAM};
    color: {CREAM_INK};
    border-radius: 14px;
    letter-spacing: 2px;
}}
{s} QPushButton[role="helm"]:hover {{ background-color: {CREAM_HI}; }}
{s} QPushButton[role="helm"][lit="true"] {{ background-color: {ink.accent}; color: {CREAM_INK}; }}
{s} QPushButton[role="helm"]:disabled {{ background-color: {ink.title_bg}; color: {ink.dim}; }}
{s} QLabel#helmGroupTitle {{ color: {ink.amber}; letter-spacing: 2px; }}
"""

    def dialog_qss(self, ink, s: str) -> str:
        return super().dialog_qss(ink, s) + f"""
{s} QLabel[role="section"] {{ color: {ink.amber}; font-weight: bold; letter-spacing: 2px; }}
{s} QDialogButtonBox QPushButton {{
    background-color: {CREAM}; color: {CREAM_INK}; border-radius: 14px; letter-spacing: 2px;
}}
{s} QDialogButtonBox QPushButton:hover {{ background-color: {CREAM_HI}; }}
{s} QDialogButtonBox QPushButton[role="primary"],
{s} QDialogButtonBox QPushButton:default {{ background-color: {ink.accent}; color: {CREAM_INK}; }}
"""


# ── ROGUE ─────────────────────────────────────────────────────────────────────

PLATE = "#23262a"          # the panels
PLATE_EDGE = "#34383d"
RIVET = "#4a4f55"
BEZEL = "#2e3236"          # round a screen
TAPE = "#e8dcb5"           # masking tape
TAPE_HI = "#f4ead0"
MARKER = "#1a1a1a"
RUST = "#7a4526"
RUST_EDGE = "#8f5532"
RUST_RIVET = "#4a2a16"
TOGGLE_ON = "#c9ccd1"
TOGGLE_OFF = "#6b7077"
LAMP_DARK = "#3a2a18"


def _rivets(p: QPainter, r: QRectF, colour: str) -> None:
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(colour))
    for x, y in ((r.left() + 6, r.top() + 6), (r.right() - 12, r.top() + 6),
                 (r.left() + 6, r.bottom() - 12), (r.right() - 12, r.bottom() - 12)):
        p.drawEllipse(QRectF(x, y, 6, 6))


class Rogue(Console):
    id = H.ROGUE_ID
    face_file = "VT323-Regular.ttf"
    face_fallback = "Monospace"
    synthetic_bold = False
    scale = 1.45
    label_file = "PermanentMarker-Regular.ttf"
    label_fallback = "Comic Sans MS"
    painted_pills = True

    def weight(self) -> str:
        return "normal"           # a CRT has no bold

    def header_margins(self) -> tuple[int, int]:
        from gui.edcars import RAIL_W
        return RAIL_W + 28, 34

    def paint_header(self, p: QPainter, w: int, h: int, ink) -> None:
        from gui.edcars import BAND_H, RAIL_W
        p.setRenderHint(QPainter.Antialiasing)
        plate = QRectF(1, 1, w - 2, BAND_H + 4)
        path = QPainterPath()
        path.addRoundedRect(plate, 8, 8)
        p.fillPath(path, QColor(PLATE))
        p.setPen(QPen(QColor(PLATE_EDGE), 2))
        p.drawPath(path)
        _rivets(p, plate, RIVET)
        # The CRT the title and clock glow in.
        crt = QRectF(RAIL_W + 14, 6, w - RAIL_W - 14 - 20, BAND_H - 8)
        screen = QPainterPath()
        screen.addRoundedRect(crt, 10, 10)
        p.fillPath(screen, QColor(ink.block_bg))
        line = QColor(ink.fg)
        line.setAlpha(14)
        y = crt.top() + 1
        while y < crt.bottom():
            p.fillRect(QRectF(crt.left() + 4, y, crt.width() - 8, 1), line)
            y += 3
        # A strip of tape over the rail's head, with the ship's papers on it.
        p.save()
        p.translate(24, BAND_H / 2 + 2)
        p.rotate(-3)
        p.fillRect(QRectF(0, -13, RAIL_W - 48, 26), QColor(TAPE))
        p.setPen(QColor(MARKER))
        p.setFont(self.label_font(13))
        p.drawText(QRectF(0, -13, RAIL_W - 48, 26), Qt.AlignCenter, "FLIGHT DECK")
        p.restore()

    def band_text(self, ink) -> str:
        return ink.fg

    def fitting_label_font(self, text: str, width: float, pt: float) -> QFont:
        """The marker as large as ``pt`` and no larger than fits ``width``:
        "EXPLORATION" written on tape is wider than "HELM"."""
        from PySide6.QtGui import QFontMetricsF
        f = self.label_font(pt)
        while pt > 8 and QFontMetricsF(f).horizontalAdvance(text) > width:
            pt -= 0.5
            f = self.label_font(pt)
        return f

    def paint_fill(self, p: QPainter, w: int, h: int, ink) -> None:
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(8, 8, w - 16, h - 12)
        if r.height() < 24:
            return
        path = QPainterPath()
        path.addRoundedRect(r, 6, 6)
        p.fillPath(path, QColor(RUST))
        p.setPen(QPen(QColor(RUST_EDGE), 2))
        p.drawPath(path)
        _rivets(p, r, RUST_RIVET)

    def paint_pill(self, p: QPainter, btn, ink) -> None:
        p.setRenderHint(QPainter.Antialiasing)
        w, h = btn.width(), btn.height()
        lamp, glow = _lamp_colour(btn, ink, ink.fg, LAMP_DARK)
        # The toggle on the right, thrown up when its section is showing.
        tw, th = 22, min(36, h - 8)
        tr = QRectF(w - tw - 8, (h - th) / 2, tw, th)
        p.setPen(QPen(QColor(RIVET), 2))
        p.setBrush(QColor("#121416"))
        p.drawRoundedRect(tr, 6, 6)
        knob_h = th / 2 - 4
        ky = tr.top() + 3 if btn.isChecked() else tr.bottom() - 3 - knob_h
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(TOGGLE_ON if btn.isChecked() else TOGGLE_OFF))
        p.drawRoundedRect(QRectF(tr.left() + 4, ky, tw - 8, knob_h), 3, 3)
        # The lamp beside it.
        lr = QRectF(tr.left() - 20, (h - 12) / 2, 12, 12)
        if glow:
            _glow(p, lr, lamp, round_=True)
        else:
            p.setBrush(QColor(lamp))
            p.drawEllipse(lr)
        # The tape, a little askew, with the section on it in marker.
        tape = QRectF(8, h / 2 - 15, lr.left() - 18, 30)
        tilt = (-1.0, 0.6, -0.5, 1.0, -0.8, 0.4, -0.4)[sum(map(ord, btn.text())) % 7]
        p.save()
        p.translate(tape.center())
        p.rotate(tilt)
        local = QRectF(-tape.width() / 2, -tape.height() / 2, tape.width(), tape.height())
        p.fillRect(local, QColor(TAPE_HI if btn.underMouse() else TAPE))
        p.setPen(QColor(MARKER))
        room = local.adjusted(8, 0, -4, 0)
        p.setFont(self.fitting_label_font(btn.text(), room.width(), 13))
        p.drawText(room, Qt.AlignLeft | Qt.AlignVCenter, btn.text())
        p.restore()
        if btn.hasFocus():
            p.setPen(QPen(QColor(ink.fg), 1, Qt.DotLine))
            p.setBrush(Qt.NoBrush)
            p.drawRect(QRectF(2, 2, w - 4, h - 4))

    holder_margins = (12, 22, 12, 12)
    frame_indent = 0

    def paint_frame(self, p: QPainter, frame, ink) -> None:
        p.setRenderHint(QPainter.Antialiasing)
        top = frame.title.geometry().center().y()
        bezel = QPainterPath()
        bezel.addRoundedRect(QRectF(0, top, frame.width(), frame.height() - top), 22, 22)
        p.fillPath(bezel, QColor(BEZEL))

    def qss(self, ink, s: str) -> str:
        lab = self.label_family()
        return super().qss(ink, s) + f"""
{s} QPushButton#edcarsPill {{
    background: transparent;
    color: transparent;
    border: none;
    padding: 0px;
    min-height: 46px;
}}
{s} QPushButton#edcarsPill:hover, {s} QPushButton#edcarsPill:checked,
{s} QPushButton#edcarsPill[pulse="on"], {s} QPushButton#edcarsPill[pulse="dim"] {{
    background: transparent; color: transparent; }}
{s} QLabel#edcarsCmdr, {s} QLabel#edcarsClock {{ font-size: {self.pt(19)}; }}
{s} QLabel#edcarsFrameTitle {{ background-color: {TAPE}; color: {MARKER};
    font-family: "{lab}"; font-size: 11pt; font-weight: normal; padding: 0px 10px; }}
{s} QWidget#edcarsFrameBody {{ background-color: {ink.block_bg}; border-radius: 16px; }}
{s} QWidget#edcarsRadio {{ background-color: {PLATE}; border-top: 2px solid {PLATE_EDGE}; }}
{s} QPushButton[role="helm"] {{
    background-color: {PLATE_EDGE};
    color: {ink.fg};
    border: 1px solid {RIVET};
    border-radius: 6px;
    text-align: center;
    padding: 8px 10px 6px 10px;
}}
{s} QPushButton[role="helm"]:hover {{ background-color: #40454b; }}
{s} QPushButton[role="helm"][lit="true"] {{ background-color: {ink.fg}; color: {MARKER}; }}
{s} QPushButton[role="helm"]:disabled {{ background-color: {PLATE}; color: {ink.dim}; }}
{s} QLabel#helmGroupTitle {{ color: {MARKER}; background-color: {TAPE}; font-family: "{lab}";
    font-size: 10pt; font-weight: normal; padding: 0px 8px; }}
"""

    def dialog_qss(self, ink, s: str) -> str:
        lab = self.label_family()
        return super().dialog_qss(ink, s) + f"""
{s} QLabel[role="section"] {{ color: {MARKER}; background-color: {TAPE};
    font-family: "{lab}"; font-size: 11pt; padding: 0px 8px; }}
{s} QDialogButtonBox QPushButton {{
    background-color: {PLATE_EDGE}; color: {ink.fg}; border: 1px solid {RIVET};
    border-radius: 6px;
}}
{s} QDialogButtonBox QPushButton:hover {{ background-color: #40454b; }}
{s} QDialogButtonBox QPushButton[role="primary"],
{s} QDialogButtonBox QPushButton:default {{ background-color: {ink.fg}; color: {MARKER}; }}
"""


# ── Shared light ──────────────────────────────────────────────────────────────

def _alpha(colour: str, a: int) -> QColor:
    c = QColor(colour)
    c.setAlpha(a)
    return c


def _light(p: QPainter, path: QPainterPath, colour: str, width: float = 1.5,
           halo: int = 60) -> None:
    """A line of light: a wide faint halo under the line itself."""
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(Qt.NoBrush)
    if halo:
        p.setPen(QPen(_alpha(colour, halo), width + 4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(path)
    p.setPen(QPen(QColor(colour), width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPath(path)


def _cut(r: QRectF, k: float) -> QPainterPath:
    """A rectangle with its top-left and bottom-right corners cut ``k`` in."""
    path = QPainterPath()
    path.addPolygon(QPolygonF([QPointF(r.left() + k, r.top()), QPointF(r.right(), r.top()),
                               QPointF(r.right(), r.bottom() - k),
                               QPointF(r.right() - k, r.bottom()),
                               QPointF(r.left(), r.bottom()), QPointF(r.left(), r.top() + k)]))
    path.closeSubpath()
    return path


def _outline(r: QRectF, radius: float, cut: float) -> QPainterPath:
    if cut:
        return _cut(r, cut)
    path = QPainterPath()
    if radius:
        path.addRoundedRect(r, radius, radius)
    else:
        path.addRect(r)
    return path


def _brackets(p: QPainter, r: QRectF, colour: str, arm: float = 12, width: float = 2) -> None:
    """Four corner brackets round ``r``."""
    p.setRenderHint(QPainter.Antialiasing, False)
    p.setPen(QPen(QColor(colour), width, Qt.SolidLine, Qt.SquareCap))
    l, t, rt, b = r.left(), r.top(), r.right(), r.bottom()
    for (x, y, dx, dy) in ((l, t, 1, 1), (rt, t, -1, 1), (l, b, 1, -1), (rt, b, -1, -1)):
        p.drawLine(QPointF(x, y), QPointF(x + dx * arm, y))
        p.drawLine(QPointF(x, y), QPointF(x, y + dy * arm))


def _scanlines(p: QPainter, r: QRectF, colour: str, a: int = 18, step: int = 3) -> None:
    line = _alpha(colour, a)
    y = r.top()
    while y < r.bottom():
        p.fillRect(QRectF(r.left(), y, r.width(), 1), line)
        y += step


# ── DRIFTER ───────────────────────────────────────────────────────────────────

OLIVE = "#3b3a29"          # painted plate
OLIVE_HI = "#4a4834"
OLIVE_EDGE = "#2a291d"
OLIVE_TEXT = "#e9dfbf"
BRASS = "#c98a2c"
BRASS_HI = "#e0a445"
BRASS_INK = "#1a160e"
HAZARD = "#e2b230"
HAZARD_INK = "#16130c"


def _hazard(p: QPainter, r: QRectF, step: float = 14) -> None:
    """Diagonal yellow and black stripes filling ``r``."""
    p.save()
    p.setClipRect(r)
    p.fillRect(r, QColor(HAZARD))
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(HAZARD_INK))
    x = r.left() - r.height()
    while x < r.right() + r.height():
        p.drawPolygon(QPolygonF([QPointF(x, r.bottom()), QPointF(x + step / 2, r.bottom()),
                                 QPointF(x + step / 2 + r.height(), r.top()),
                                 QPointF(x + r.height(), r.top())]))
        x += step
    p.restore()


def _screws(p: QPainter, r: QRectF, colour: str, inset: float = 5, size: float = 5) -> None:
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor(OLIVE_EDGE), 1))
    p.setBrush(QColor(colour))
    for x, y in ((r.left() + inset, r.top() + inset), (r.right() - inset - size, r.top() + inset),
                 (r.left() + inset, r.bottom() - inset - size),
                 (r.right() - inset - size, r.bottom() - inset - size)):
        p.drawEllipse(QRectF(x, y, size, size))


class Drifter(Console):
    id = H.DRIFTER_ID
    face_file = "SairaStencilOne-Regular.ttf"
    face_fallback = "Arial Narrow"
    synthetic_bold = False
    scale = 1.0

    def weight(self) -> str:
        return "normal"

    def header_margins(self) -> tuple[int, int]:
        from gui.edcars import RAIL_W
        return RAIL_W + 22, 24

    def paint_header(self, p: QPainter, w: int, h: int, ink) -> None:
        from gui.edcars import BAND_H, RAIL_W
        p.fillRect(QRectF(0, 0, w, BAND_H), QColor(OLIVE))
        p.fillRect(QRectF(0, BAND_H - 3, w, 3), QColor(BRASS))
        p.fillRect(QRectF(0, BAND_H, w, 1), QColor(OLIVE_EDGE))
        _hazard(p, QRectF(10, 10, RAIL_W - 20, BAND_H - 22))
        _screws(p, QRectF(0, 0, w, BAND_H - 3), BRASS)
        p.fillRect(QRectF(0, BAND_H, RAIL_W, h - BAND_H), QColor(OLIVE_EDGE))

    def band_text(self, ink) -> str:
        return OLIVE_TEXT

    def paint_fill(self, p: QPainter, w: int, h: int, ink) -> None:
        p.fillRect(QRectF(0, 0, w, h), QColor(OLIVE_EDGE))
        if h > 40:
            _hazard(p, QRectF(10, h - 26, w - 20, 16))
        if h > 90:
            p.setPen(_alpha(OLIVE_TEXT, 40))
            p.setFont(self.font(22, bold=False))
            p.drawText(QRectF(0, h - 80, w, 44), Qt.AlignCenter, "03")

    def paint_pill(self, p: QPainter, btn, ink) -> None:
        colour, glow = _lamp_colour(btn, ink, ink.amber, "#4b4530")
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(btn.width() - 22, (btn.height() - 10) / 2, 10, 10)
        if glow:
            _glow(p, rect, colour, round_=True)
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(colour))
            p.drawEllipse(rect)

    holder_margins = (12, 10, 12, 10)
    frame_indent = 0

    def paint_frame(self, p: QPainter, frame, ink) -> None:
        title = frame.title.geometry()
        top = title.bottom() + 4
        r = QRectF(1, top + 1, frame.width() - 2, frame.height() - top - 2)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(BRASS), 2))
        p.setBrush(QColor(ink.block_bg))
        p.drawRoundedRect(r, 4, 4)
        _screws(p, r, BRASS_HI, inset=4, size=4)
        x0 = title.right() + 8
        if x0 < frame.width() - 8:
            p.fillRect(QRectF(x0, title.center().y() - 1, frame.width() - x0, 3), QColor(OLIVE))

    def qss(self, ink, s: str) -> str:
        fam = self.family()
        return super().qss(ink, s) + f"""
{s} QPushButton#edcarsPill {{
    background-color: {OLIVE};
    color: {OLIVE_TEXT};
    border: none;
    border-left: 6px solid {BRASS};
    border-bottom: 1px solid {OLIVE_EDGE};
    font-size: {self.pt(13)};
    letter-spacing: 1px;
    text-align: left;
    padding: 11px 30px 9px 12px;
}}
{s} QPushButton#edcarsPill:hover {{ background-color: {OLIVE_HI}; }}
{s} QPushButton#edcarsPill:checked {{ background-color: {BRASS}; color: {BRASS_INK}; border-left-color: {BRASS_HI}; }}
{s} QPushButton#edcarsPill[pulse="on"] {{ background-color: {ink.red}; color: {BRASS_INK}; }}
{s} QPushButton#edcarsPill[pulse="dim"] {{ background-color: {OLIVE}; color: {OLIVE_TEXT}; }}
{s} QLabel#edcarsFrameTitle {{ color: {BRASS_HI}; font-family: "{fam}";
    font-size: {self.pt(13)}; font-weight: normal; letter-spacing: 1px; padding: 0px; }}
{s} QWidget#edcarsFrameBody {{ background: transparent; }}
{s} QWidget#edcarsRadio {{ background-color: {OLIVE}; border-top: 3px solid {BRASS}; }}
{s} QPushButton[role="helm"] {{
    background-color: {OLIVE};
    color: {OLIVE_TEXT};
    border: 1px solid {OLIVE_EDGE};
    border-left: 4px solid {BRASS};
    border-radius: 2px;
    font-weight: normal;
    text-align: left;
    padding: 9px 10px 6px 10px;
}}
{s} QPushButton[role="helm"]:hover {{ background-color: {OLIVE_HI}; }}
{s} QPushButton[role="helm"][lit="true"] {{ background-color: {BRASS}; color: {BRASS_INK}; }}
{s} QPushButton[role="helm"]:disabled {{ background-color: {OLIVE_EDGE}; color: {ink.dim}; }}
{s} QLabel#helmGroupTitle {{ color: {BRASS_HI}; font-weight: normal; letter-spacing: 1px; }}
"""

    def dialog_qss(self, ink, s: str) -> str:
        return super().dialog_qss(ink, s) + f"""
{s} QLabel[role="section"] {{ color: {BRASS_HI}; letter-spacing: 1px; }}
{s} QDialogButtonBox QPushButton {{
    background-color: {OLIVE}; color: {OLIVE_TEXT}; border-left: 4px solid {BRASS};
    border-radius: 2px; font-weight: normal;
}}
{s} QDialogButtonBox QPushButton:hover {{ background-color: {OLIVE_HI}; }}
{s} QDialogButtonBox QPushButton[role="primary"],
{s} QDialogButtonBox QPushButton:default {{ background-color: {BRASS}; color: {BRASS_INK}; }}
"""


# ── VECTOR, CIRCUIT, PULSE: lines of light ────────────────────────────────────

class _Lines(Console):
    """Black panels outlined in light. The three differ in their corners,
    their halo and what runs down the rail."""

    face_file = "Orbitron-Bold.ttf"
    face_fallback = "Arial"
    synthetic_bold = False
    scale = 0.88
    radius = 0.0                # corners rounded this far
    cut = 0.0                   # corners cut this far (top left, bottom right)
    halo = 0                    # the light's halo, 0–255
    double = False              # a second, fainter line inside the first
    spacing = 3

    def header_margins(self) -> tuple[int, int]:
        from gui.edcars import RAIL_W
        return RAIL_W + 24, 26

    def line_colour(self, ink) -> str:
        return ink.accent

    def paint_header(self, p: QPainter, w: int, h: int, ink) -> None:
        from gui.edcars import BAND_H, RAIL_W
        light = self.line_colour(ink)
        p.fillRect(QRectF(0, 0, w, h), QColor(ink.bg))
        head = _outline(QRectF(6.5, 3.5, RAIL_W - 13, BAND_H - 5), self.radius, self.cut)
        _light(p, head, light, 1.5, self.halo)
        band = _outline(QRectF(RAIL_W + 6.5, 3.5, w - RAIL_W - 13, BAND_H - 5),
                        self.radius, self.cut)
        _light(p, band, light, 1.5, self.halo)
        if self.double:
            under = QPainterPath()
            under.moveTo(RAIL_W + 6.5, BAND_H + 2.5)
            under.lineTo(w - 6.5, BAND_H + 2.5)
            _light(p, under, ink.dim, 1, 0)
        self.paint_head(p, QRectF(6, 3, RAIL_W - 12, BAND_H - 4), ink)

    def paint_head(self, p: QPainter, r: QRectF, ink) -> None:
        """What sits in the block over the rail."""

    def band_text(self, ink) -> str:
        return ink.fg

    def paint_fill(self, p: QPainter, w: int, h: int, ink) -> None:
        p.fillRect(QRectF(0, 0, w, h), QColor(ink.bg))

    def paint_pill(self, p: QPainter, btn, ink) -> None:
        colour, glow = _lamp_colour(btn, ink, self.line_colour(ink), ink.border)
        r = QRectF(0.5, 2.5, btn.width() - 1, btn.height() - 5)
        _light(p, _outline(r, self.radius, self.cut), colour, 1.2, self.halo if glow else 0)
        if btn.isChecked() or btn.property("pulse") in ("on", "dim"):
            mark = QRectF(8, (btn.height() - 12) / 2, 4, 12)
            p.fillRect(mark, QColor(colour))

    holder_margins = (12, 10, 12, 10)
    frame_indent = 0

    def paint_frame(self, p: QPainter, frame, ink) -> None:
        title = frame.title.geometry()
        top = title.bottom() + 5
        r = QRectF(1.5, top + 0.5, frame.width() - 3, frame.height() - top - 2)
        path = _outline(r, self.radius, self.cut)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillPath(path, QColor(ink.block_bg))
        _light(p, path, self.line_colour(ink), 1.2, self.halo)
        x0 = title.right() + 10
        if x0 < frame.width() - 8:
            rule = QPainterPath()
            rule.moveTo(x0, title.center().y())
            rule.lineTo(frame.width() - 2, title.center().y())
            _light(p, rule, ink.dim, 1, 0)

    def qss(self, ink, s: str) -> str:
        fam = self.family()
        light = self.line_colour(ink)
        return super().qss(ink, s) + f"""
{s} QPushButton#edcarsPill {{
    background: transparent;
    color: {ink.fg};
    border: none;
    font-size: {self.pt(11)};
    letter-spacing: {self.spacing}px;
    text-align: right;
    padding: 12px 16px 10px 22px;
    min-height: 22px;
}}
{s} QPushButton#edcarsPill:hover {{ color: {light}; background: transparent; }}
{s} QPushButton#edcarsPill:checked {{ color: {light}; background: transparent; }}
{s} QPushButton#edcarsPill[pulse="on"] {{ color: {ink.red}; background: transparent; }}
{s} QPushButton#edcarsPill[pulse="dim"] {{ color: {ink.red_dim}; background: transparent; }}
{s} QLabel#edcarsFrameTitle {{ color: {light}; font-family: "{fam}";
    font-size: {self.pt(11)}; font-weight: bold; letter-spacing: {self.spacing}px; padding: 0px; }}
{s} QWidget#edcarsFrameBody {{ background: transparent; }}
{s} QWidget#edcarsRadio {{ background-color: {ink.bg}; border-top: 1px solid {light}; }}
{s} QPushButton[role="helm"] {{
    background-color: {ink.bg};
    color: {ink.fg};
    border: 1px solid {ink.border};
    border-radius: {int(self.radius)}px;
    letter-spacing: {max(1, self.spacing - 1)}px;
    text-align: center;
    padding: 10px 8px 8px 8px;
}}
{s} QPushButton[role="helm"]:hover {{ border-color: {light}; color: {light}; }}
{s} QPushButton[role="helm"][lit="true"] {{ background-color: {light}; color: {ink.bg}; border-color: {light}; }}
{s} QPushButton[role="helm"]:disabled {{ background-color: {ink.bg}; color: {ink.dim}; border-color: {ink.title_bg}; }}
{s} QLabel#helmGroupTitle {{ color: {light}; letter-spacing: {self.spacing}px; }}
"""

    def dialog_qss(self, ink, s: str) -> str:
        light = self.line_colour(ink)
        return super().dialog_qss(ink, s) + f"""
{s} QLabel[role="section"] {{ color: {light}; font-weight: bold; letter-spacing: {self.spacing}px; }}
{s} QDialogButtonBox QPushButton {{
    background-color: {ink.bg}; color: {ink.fg}; border: 1px solid {light};
    border-radius: {int(self.radius)}px; letter-spacing: {self.spacing}px;
}}
{s} QDialogButtonBox QPushButton:hover {{ color: {light}; }}
{s} QDialogButtonBox QPushButton[role="primary"],
{s} QDialogButtonBox QPushButton:default {{ background-color: {light}; color: {ink.bg}; }}
"""


class Vector(_Lines):
    id = H.VECTOR_ID
    double = True

    def paint_head(self, p: QPainter, r: QRectF, ink) -> None:
        # A small wire square in perspective: the terminal's mark.
        light = self.line_colour(ink)
        c = r.center()
        path = QPainterPath()
        for k in (16, 10, 4):
            path.addRect(QRectF(c.x() - k, c.y() - k * 0.55, 2 * k, 2 * k * 0.55))
        _light(p, path, light, 1, 0)

    def paint_fill(self, p: QPainter, w: int, h: int, ink) -> None:
        super().paint_fill(p, w, h, ink)
        grid = _alpha(self.line_colour(ink), 40)
        step = 16
        x = 8
        while x < w - 4:
            p.fillRect(QRectF(x, 8, 1, h - 16), grid)
            x += step
        y = 8
        while y < h - 4:
            p.fillRect(QRectF(8, y, w - 16, 1), grid)
            y += step


class Circuit(_Lines):
    id = H.CIRCUIT_ID
    radius = 10.0
    halo = 70
    spacing = 2

    def line_colour(self, ink) -> str:
        return ink.accent

    def paint_head(self, p: QPainter, r: QRectF, ink) -> None:
        light = self.line_colour(ink)
        c = r.center()
        ring = QPainterPath()
        ring.addEllipse(c, 11, 11)
        _light(p, ring, light, 2, self.halo)
        dot = QPainterPath()
        dot.addEllipse(c, 3, 3)
        p.fillPath(dot, QColor(ink.fg))

    def paint_fill(self, p: QPainter, w: int, h: int, ink) -> None:
        super().paint_fill(p, w, h, ink)
        light = self.line_colour(ink)
        # Traces down the rail, each turning once and ending in a pad.
        for i, x in enumerate((22, 46, 70, 94, 118, 142)):
            if x > w - 10:
                break
            turn = h * (0.35 + 0.1 * (i % 3))
            end = h - 18 - (i % 2) * 22
            if end <= turn + 10:
                continue
            path = QPainterPath()
            path.moveTo(x, 6)
            path.lineTo(x, turn)
            path.lineTo(x + 10, turn + 10)
            path.lineTo(x + 10, end)
            _light(p, path, light if i % 2 == 0 else ink.dim, 1, 40 if i % 2 == 0 else 0)
            pad = QPainterPath()
            pad.addEllipse(QPointF(x + 10, end + 4), 3, 3)
            _light(p, pad, light, 1, 0)


class Pulse(_Lines):
    id = H.PULSE_ID
    cut = 9.0
    halo = 55

    def paint_head(self, p: QPainter, r: QRectF, ink) -> None:
        light = self.line_colour(ink)
        c = r.center()
        tri = QPainterPath()
        tri.moveTo(c.x() - 12, c.y() + 8)
        tri.lineTo(c.x(), c.y() - 10)
        tri.lineTo(c.x() + 12, c.y() + 8)
        tri.closeSubpath()
        _light(p, tri, light, 2, self.halo)

    def paint_fill(self, p: QPainter, w: int, h: int, ink) -> None:
        super().paint_fill(p, w, h, ink)
        light = self.line_colour(ink)
        # Chevrons stacked at the foot, fading upward.
        n = max(0, min(8, int((h - 20) // 18)))
        for i in range(n):
            y = h - 16 - i * 18
            path = QPainterPath()
            path.moveTo(w * 0.25, y - 8)
            path.lineTo(w * 0.5, y)
            path.lineTo(w * 0.75, y - 8)
            _light(p, path, _alpha(light, max(40, 255 - i * 30)).name(QColor.HexArgb), 2, 0)


# ── HUNTER, VISOR: a view through glass ───────────────────────────────────────

class _Hud(Console):
    """No panels: readouts over a tinted view, framed by brackets."""

    face_file = "ShareTechMono-Regular.ttf"
    face_fallback = "Monospace"
    synthetic_bold = False
    scale = 1.08
    spacing = 2

    def weight(self) -> str:
        return "normal"

    def header_margins(self) -> tuple[int, int]:
        from gui.edcars import RAIL_W
        return RAIL_W + 24, 28

    def band_text(self, ink) -> str:
        return ink.fg

    def paint_header(self, p: QPainter, w: int, h: int, ink) -> None:
        from gui.edcars import BAND_H, RAIL_W
        p.fillRect(QRectF(0, 0, w, h), QColor(ink.bg))
        self.paint_view(p, QRectF(0, 0, w, BAND_H), ink)
        _brackets(p, QRectF(RAIL_W + 8, 6, w - RAIL_W - 16, BAND_H - 12), ink.accent, 14, 2)
        self.paint_head(p, QRectF(8, 6, RAIL_W - 16, BAND_H - 12), ink)

    def paint_view(self, p: QPainter, r: QRectF, ink) -> None:
        _scanlines(p, r, ink.accent, 22, 3)

    def paint_head(self, p: QPainter, r: QRectF, ink) -> None:
        pass

    def paint_pill(self, p: QPainter, btn, ink) -> None:
        colour, glow = _lamp_colour(btn, ink, ink.accent, ink.border)
        if glow or btn.underMouse():
            _brackets(p, QRectF(4, 4, btn.width() - 8, btn.height() - 8),
                      colour if glow else ink.dim, 8, 2)

    holder_margins = (14, 12, 14, 12)
    frame_indent = 0

    def paint_frame(self, p: QPainter, frame, ink) -> None:
        title = frame.title.geometry()
        top = title.bottom() + 4
        r = QRectF(1, top + 1, frame.width() - 2, frame.height() - top - 2)
        p.fillRect(r, QColor(ink.block_bg))
        _scanlines(p, r, ink.accent, 8, 4)
        _brackets(p, r, ink.accent, 16, 2)

    def qss(self, ink, s: str) -> str:
        fam = self.family()
        return super().qss(ink, s) + f"""
{s} QPushButton#edcarsPill {{
    background: transparent;
    color: {ink.fg};
    border: none;
    font-size: {self.pt(12)};
    letter-spacing: {self.spacing}px;
    text-align: left;
    padding: 12px 10px 10px 20px;
    min-height: 22px;
}}
{s} QPushButton#edcarsPill:hover {{ background: transparent; color: {ink.fg}; }}
{s} QPushButton#edcarsPill:checked {{ background: transparent; color: {ink.accent}; }}
{s} QPushButton#edcarsPill[pulse="on"] {{ background: transparent; color: {ink.red}; }}
{s} QPushButton#edcarsPill[pulse="dim"] {{ background: transparent; color: {ink.red_dim}; }}
{s} QLabel#edcarsFrameTitle {{ color: {ink.accent}; font-family: "{fam}";
    font-size: {self.pt(11)}; font-weight: normal; letter-spacing: {self.spacing}px; padding: 0px; }}
{s} QWidget#edcarsFrameBody {{ background: transparent; }}
{s} QWidget#edcarsRadio {{ background-color: {ink.bg}; border-top: 1px solid {ink.border}; }}
{s} QPushButton[role="helm"] {{
    background-color: {ink.title_bg};
    color: {ink.fg};
    border: 1px solid {ink.border};
    border-radius: 0px;
    font-weight: normal;
    letter-spacing: {self.spacing}px;
    text-align: left;
    padding: 10px 8px 8px 10px;
}}
{s} QPushButton[role="helm"]:hover {{ border-color: {ink.accent}; }}
{s} QPushButton[role="helm"][lit="true"] {{ background-color: {ink.accent}; color: {ink.bg}; }}
{s} QPushButton[role="helm"]:disabled {{ background-color: {ink.bg}; color: {ink.dim}; }}
{s} QLabel#helmGroupTitle {{ color: {ink.accent}; font-weight: normal; letter-spacing: {self.spacing}px; }}
"""

    def dialog_qss(self, ink, s: str) -> str:
        return super().dialog_qss(ink, s) + f"""
{s} QLabel[role="section"] {{ color: {ink.accent}; letter-spacing: {self.spacing}px; }}
{s} QDialogButtonBox QPushButton {{
    background-color: {ink.title_bg}; color: {ink.fg}; border: 1px solid {ink.border};
    border-radius: 0px; font-weight: normal;
}}
{s} QDialogButtonBox QPushButton:hover {{ border-color: {ink.accent}; }}
{s} QDialogButtonBox QPushButton[role="primary"],
{s} QDialogButtonBox QPushButton:default {{ background-color: {ink.accent}; color: {ink.bg}; }}
"""


#: HUNTER's columns of figures, fixed so a redraw is the same.
_FIGURES = ("0F3A 9921", "11C7 004E", "7B2D A1F0", "3E9C 52B8", "D406 7E1A",
            "92AF 0C3D", "5E71 B8C4", "A03B 6F29", "0C58 E7D2", "6D19 4A0B")


class Hunter(_Hud):
    id = H.HUNTER_ID

    def paint_view(self, p: QPainter, r: QRectF, ink) -> None:
        p.fillRect(r, _alpha(ink.accent, 30))
        _scanlines(p, r, ink.fg, 14, 3)

    def paint_head(self, p: QPainter, r: QRectF, ink) -> None:
        p.setPen(QColor(ink.fg))
        p.setFont(self.font(8, bold=False))
        p.drawText(r.adjusted(4, 2, -4, -2), Qt.AlignLeft | Qt.AlignTop, "ANALYSIS")
        p.setPen(QColor(ink.dim))
        p.drawText(r.adjusted(4, 2, -4, -2), Qt.AlignLeft | Qt.AlignBottom, _FIGURES[0])

    def paint_fill(self, p: QPainter, w: int, h: int, ink) -> None:
        p.fillRect(QRectF(0, 0, w, h), QColor(ink.bg))
        p.setFont(self.font(8, bold=False))
        lh = 14
        n = max(0, int((h - 16) // lh))
        for i in range(n):
            p.setPen(QColor(ink.fg if i % 5 == 0 else ink.dim))
            p.drawText(QRectF(14, 8 + i * lh, w - 28, lh), Qt.AlignLeft | Qt.AlignVCenter,
                       _FIGURES[(i * 3) % len(_FIGURES)])


class Visor(_Hud):
    id = H.VISOR_ID
    face_file = "Rajdhani-Bold.ttf"
    face_fallback = "Arial Narrow"
    scale = 1.05
    spacing = 3

    def weight(self) -> str:
        return "bold"

    def paint_view(self, p: QPainter, r: QRectF, ink) -> None:
        # Darker toward the lens's rim.
        from PySide6.QtGui import QLinearGradient
        g = QLinearGradient(r.topLeft(), r.bottomLeft())
        g.setColorAt(0.0, _alpha("#000000", 150))
        g.setColorAt(0.5, _alpha(ink.accent, 26))
        g.setColorAt(1.0, _alpha("#000000", 150))
        p.fillRect(r, g)

    def paint_header(self, p: QPainter, w: int, h: int, ink) -> None:
        from gui.edcars import BAND_H, RAIL_W
        super().paint_header(p, w, h, ink)
        # A heading tape along the band's foot.
        y = BAND_H - 10
        p.setPen(QPen(_alpha(ink.fg, 120), 1))
        x = RAIL_W + 30
        i = 0
        while x < w - 30:
            p.drawLine(QPointF(x, y), QPointF(x, y - (6 if i % 5 == 0 else 3)))
            x += 9
            i += 1

    def paint_head(self, p: QPainter, r: QRectF, ink) -> None:
        # Two lenses' rims.
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(ink.accent), 2))
        p.setBrush(Qt.NoBrush)
        c = r.center()
        p.drawEllipse(QPointF(c.x() - 18, c.y()), 13, 11)
        p.drawEllipse(QPointF(c.x() + 18, c.y()), 13, 11)

    def paint_fill(self, p: QPainter, w: int, h: int, ink) -> None:
        p.fillRect(QRectF(0, 0, w, h), QColor(ink.bg))
        # Segmented gauges, rising from the foot.
        bars = 6
        gap = 8
        bw = (w - 32 - gap * (bars - 1)) / bars
        segs = max(0, min(10, int((h - 24) // 10)))
        for b in range(bars):
            lit = (3, 6, 8, 5, 9, 4)[b]
            for k in range(segs):
                y = h - 14 - (k + 1) * 10
                colour = ink.accent if k < lit else ink.border
                p.fillRect(QRectF(16 + b * (bw + gap), y, bw, 6), QColor(colour))


CONSOLES: dict[str, Console] = {c.id: c for c in (Console(), Order(), Rebel(), Rogue(), Drifter(),
                                                  Vector(), Circuit(), Pulse(), Hunter(),
                                                  Visor())}

# ── Which one is worn ─────────────────────────────────────────────────────────

_ACTIVE: Optional[Console] = None


def set_active(console_id: Optional[str]) -> Optional[Console]:
    """The console the window is wearing, or None for none.
    Set once, when the window is built; dialogs opened from it follow it."""
    global _ACTIVE
    _ACTIVE = CONSOLES.get(str(console_id or "")) if console_id is not None else None
    return _ACTIVE


def active() -> Optional[Console]:
    return _ACTIVE


def worn() -> Console:
    """The console in use, or EDCARS's own when none is."""
    return _ACTIVE or CONSOLES[H.EDCARS_ID]

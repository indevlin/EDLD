"""gui/map_paint.py — Drawing a core/map_scene.py scene with QPainter.

Shared by the desktop's map rows and the overlay renderer, so both draw the
same map. ``ink`` maps the scene's tones to colours, plus "bg" (behind the
map) and "cover" (the covered ground).
"""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainterPath, QPen, QPolygonF


def ink_from_palette(c: dict) -> dict:
    """The theme palette (core.palette.rgb) as map ink."""
    from core.palette import _blend
    return {"bg": _blend(c["bg"], c.get("block-bg", c["bg"]), 0.5),
            "cover": _blend(c["bg"], c["accent"], 0.22),
            "gridline": _blend(c["bg"], c["dim"], 0.35),
            "fg": c["fg"], "dim": c["dim"], "accent": c["accent"],
            "good": c["green"], "warn": c["amber"], "crit": c["red"]}


def _colour(ink: dict, tone: str, alpha: float = 1.0) -> QColor:
    q = QColor(ink.get(tone) or ink.get("fg") or "#cfd6e4")
    q.setAlphaF(max(0.0, min(1.0, q.alphaF() * alpha)))
    return q


def paint_scene(p, rect: QRectF, scene: dict, ink: dict, *, font: QFont | None = None,
                alpha: float = 1.0, caption: bool = True, focused: bool = False) -> None:
    """Draw ``scene`` into ``rect`` (made square, centred)."""
    side = min(rect.width(), rect.height())
    box = QRectF(rect.x() + (rect.width() - side) / 2, rect.y() + (rect.height() - side) / 2,
                 side, side)
    half = float(scene.get("half") or 1.0)
    k = side / (2 * half)
    cx, cy = box.center().x(), box.center().y()

    def pt(x, y) -> QPointF:
        return QPointF(cx + float(x) * k, cy - float(y) * k)

    p.save()
    p.setRenderHint(p.RenderHint.Antialiasing, True)
    p.setClipRect(box)
    p.fillRect(box, _colour(ink, "bg", alpha * 0.85))

    cover = scene.get("cover")
    if cover:
        cell = float(cover.get("cell", 1.0)) * k
        x0 = cx + float(cover.get("x0", -half)) * k
        y0 = cy - float(cover.get("y0", half)) * k
        brush = _colour(ink, "cover", alpha)
        p.setPen(Qt.NoPen)
        for r, runs in enumerate(cover.get("rle") or []):
            c, v = 0, 0
            for n in runs:
                n = int(n)
                if v and n:
                    p.fillRect(QRectF(x0 + c * cell, y0 + r * cell, n * cell + 0.6, cell + 0.6),
                               brush)
                c += n
                v ^= 1

    grid = float(scene.get("grid") or 0)
    if grid > 0:
        p.setPen(QPen(_colour(ink, "gridline", alpha), 1))
        n = int(half // grid) + 1
        for i in range(-n, n + 1):
            p.drawLine(pt(i * grid, -half), pt(i * grid, half))
            p.drawLine(pt(-half, i * grid), pt(half, i * grid))

    f = QFont(font) if font is not None else QFont()
    f.setPointSizeF(max(6.0, min(10.0, side / 32)))
    p.setFont(f)
    for s in scene.get("shapes") or []:
        t = s.get("t")
        col = _colour(ink, s.get("tone", "fg"), alpha)
        pen = QPen(col, 1.6)
        if s.get("dash"):
            pen.setStyle(Qt.DashLine)
        if t == "ring":
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            r = float(s["r"]) * k
            p.drawEllipse(pt(s["x"], s["y"]), r, r)
        elif t == "band":
            path = QPainterPath()
            c = pt(s["x"], s["y"])
            r1, r0 = float(s["r1"]) * k, float(s["r0"]) * k
            path.addEllipse(c, r1, r1)
            path.addEllipse(c, r0, r0)
            path.setFillRule(Qt.OddEvenFill)
            fill = QColor(col)
            fill.setAlphaF(fill.alphaF() * 0.55)
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(fill))
            p.drawPath(path)
        elif t == "line":
            pts = [pt(x, y) for x, y in s.get("pts") or []]
            if len(pts) < 2:
                continue
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            if s.get("closed"):
                p.drawPolygon(QPolygonF(pts))
            else:
                p.drawPolyline(QPolygonF(pts))
        elif t == "dot":
            size = {1: 3.0, 2: 4.5, 3: 6.0}.get(int(s.get("size", 2)), 4.5)
            c = pt(s["x"], s["y"])
            p.setPen(QPen(_colour(ink, "bg", alpha), 1))
            p.setBrush(QBrush(col))
            p.drawEllipse(c, size, size)
            label = str(s.get("label") or "")
            if label:
                p.setPen(col)
                p.drawText(QPointF(c.x() + size + 2, c.y() + size), label)

    me = scene.get("self")
    if me is not None:
        c = pt(me.get("x", 0), me.get("y", 0))
        h = me.get("heading")
        p.setPen(QPen(_colour(ink, "bg", alpha), 1))
        p.setBrush(QBrush(_colour(ink, "fg", alpha)))
        if h is None:
            p.drawEllipse(c, 4.0, 4.0)
        else:
            a = math.radians(float(h))
            size = max(6.0, side / 36)

            def corner(da, r):
                return QPointF(c.x() + r * math.sin(a + da), c.y() - r * math.cos(a + da))
            p.drawPolygon(QPolygonF([corner(0, size), corner(2.5, size * 0.7),
                                     corner(math.pi, size * 0.25), corner(-2.5, size * 0.7)]))

    p.setClipping(False)
    p.setPen(QPen(_colour(ink, "accent" if focused else "dim", alpha), 2 if focused else 1))
    p.setBrush(Qt.NoBrush)
    p.drawRect(box)
    text = str(scene.get("caption") or "") if caption else ""
    if text:
        p.setPen(_colour(ink, "dim", alpha))
        p.drawText(QRectF(box.x() + 4, box.bottom() - 18, box.width() - 8, 16),
                   int(Qt.AlignLeft | Qt.AlignVCenter), text)
    p.drawText(QRectF(box.x(), box.y() + 2, box.width() - 4, 14),
               int(Qt.AlignRight | Qt.AlignTop), "N")
    p.restore()

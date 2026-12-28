"""gui/edcars.py — the desktop window in the EDCARS style.

The windows themselves are the dashboard's own blocks, unchanged, framed.

Shapes are painted, colors come from the theme's palette — custom themes
included.
"""
from __future__ import annotations

import time
from typing import Callable, Optional

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QFont, QKeySequence, QPainter, QShortcut
from PySide6.QtWidgets import (
    QComboBox, QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QSizePolicy,
    QStackedWidget, QVBoxLayout, QWidget,
)

from core import edcars as H
from core.palette import _blend, rgb
from gui import consoles as C
from gui.blocks.status import RadioPanel

# ── Geometry ──────────────────────────────────────────────────────────────────

RAIL_BASE_W = 176     # the elbow and the rail
RAIL_W = RAIL_BASE_W  # wider only when the pills' words need it (EdcarsRail.fit)
#: The smallest share of the console's size the pills' caps step down to before
#: the rail widens instead.
RAIL_MIN_SCALE = 0.75
BAND_H = 54           # the header band
STRIP_H = 30          # the strip of facts under the band
ELBOW_R = 44          # outer radius of the elbow
FILLET_R = 22         # the concave curve where band and elbow meet
CAP_W = 44            # the rounded cap closing the band on the right
GAP = 5               # between pills, and between band and cap


# ── Font ──────────────────────────────────────────────────────────────────────

def caps_family() -> str:
    """The face the worn console sets its chrome in: Euro Caps for EDCARS,
    bundled beside the code or in the frozen bundle. A build without it draws
    the headings in a fallback face rather than failing."""
    return C.worn().family()


def caps_font(pt: float, bold: bool = True) -> QFont:
    """The worn console's chrome face — the band's title and clock, the strip's
    labels and the rail's pills.
    """
    return C.worn().font(pt, bold)


# ── Colors ───────────────────────────────────────────────────────────────────

class Ink:
    """The theme's palette, plus the mixes EDCARS draws with."""

    def __init__(self, theme: str) -> None:
        c = rgb(theme)
        self.c = c
        self.bg = c["bg"]
        self.fg = c["fg"]
        self.dim = c["dim"]
        self.accent = c["accent"]
        self.block_bg = c["block-bg"]
        self.border = c["border"]
        self.pill = _blend(c["bg"], c["accent"], 0.58)
        self.pill_hover = _blend(c["bg"], c["accent"], 0.82)
        self.fill = _blend(c["bg"], c["accent"], 0.35)
        self.cap = _blend(c["bg"], c["accent"], 0.60)
        self.title_bg = c["title-bg"]
        self.green = c["green"]
        self.amber = c["amber"]
        self.red = c["red"]
        self.red_dim = _blend(c["bg"], c["red"], 0.45)
        self.tone = {"good": c["green"], "warn": c["amber"], "crit": c["red"]}


def _qss(ink: Ink) -> str:
    # The scrollbars are EDCARS's own thin ones, a 3 px thumb in the cap color
    # with no track, as EDAM draws them (ui/Scrollbars.kt); the Dashboard
    # layout keeps the theme's. The pills, the band's text, the frames' titles
    # and the Helm panel's buttons are the worn console's.
    return f"""
#edcars {{ background-color: {ink.bg}; }}
#edcars QWidget#edcarsBand, #edcars QWidget#edcarsStrip {{ background: transparent; }}
#edcars QScrollArea#edcarsPage, #edcars QScrollArea#edcarsPage > QWidget,
#edcars QWidget#edcarsPageBody {{ background: transparent; border: none; }}
#edcars QLabel#edcarsVal {{ color: {ink.fg}; background: transparent; }}
#edcars QLabel#edcarsVal[tone="good"] {{ color: {ink.tone['good']}; }}
#edcars QLabel#edcarsVal[tone="warn"] {{ color: {ink.tone['warn']}; }}
#edcars QLabel#edcarsVal[tone="crit"] {{ color: {ink.tone['crit']}; }}
#edcars QLabel#edcarsAlert {{ color: {ink.red}; background: transparent; font-weight: 600; }}
#edcars QWidget#edcarsRadio QLabel {{ background: transparent; }}
#edcars QLabel#edcarsRadioNow {{ color: {ink.fg}; }}
#edcars QLabel#helmStatus {{ color: {ink.dim}; background: transparent; }}
""" + C.worn().qss(ink, "#edcars") + thin_scrollbars(ink, "#edcars")


def dialog_qss(theme: str) -> str:
    """The worn console's dress for dialogs, scoped to every QDialog (message
    boxes included), or "" when the window is the Dashboard. Appended to the
    window's style sheet, which dialogs inherit, and to those dialogs that set
    a style sheet of their own."""
    console = C.active()
    if console is None:
        return ""
    ink = Ink(theme)
    return console.dialog_qss(ink, "QDialog") + thin_scrollbars(ink, "QDialog")


def thin_scrollbars(ink: Ink, scope: str) -> str:
    """The thin scrollbars for everything under ``scope``: a 3 px thumb in the
    cap color with no track. Shared with the Options window when it is opened
    from EDCARS (gui/preferences.py)."""
    s = scope
    return f"""
{s} QScrollBar:vertical {{ width: 5px; background: transparent; border: none; }}
{s} QScrollBar:horizontal {{ height: 5px; background: transparent; border: none; }}
{s} QScrollBar::handle {{ background: {ink.cap}; border-radius: 1px; margin: 1px; }}
{s} QScrollBar::handle:vertical {{ min-height: 18px; }}
{s} QScrollBar::handle:horizontal {{ min-width: 18px; }}
{s} QScrollBar::add-line, {s} QScrollBar::sub-line {{ width: 0; height: 0; }}
{s} QScrollBar::add-page, {s} QScrollBar::sub-page {{ background: none; }}
"""


# ── Header ────────────────────────────────────────────────────────────────────

class _ElidedLabel(QLabel):
    """A label that ends in "…" when it does not fit."""

    def minimumSizeHint(self):
        hint = super().minimumSizeHint()
        hint.setWidth(0)
        return hint

    #: Shorter forms of the text, tried in turn before ending in "…"
    #: (core.edcars.title_forms).
    forms: tuple[str, ...] = ()

    def set_forms(self, forms) -> None:
        forms = tuple(forms) or ("",)
        if forms != self.forms:
            self.forms = forms
            self.setText(forms[0])
            self.update()

    def shown_text(self) -> str:
        """What fits: the first form that does, else the last one cut short."""
        width = self.contentsRect().width()
        fm = self.fontMetrics()
        text = self.text()
        for form in self.forms[1:]:
            if fm.horizontalAdvance(text) <= width:
                break
            text = form
        return fm.elidedText(text, Qt.ElideRight, width)

    def paintEvent(self, event):
        from PySide6.QtGui import QPainter
        p = QPainter(self)
        r = self.contentsRect()
        text = self.shown_text()
        self.style().drawItemText(p, r, int(self.alignment()), self.palette(), self.isEnabled(),
                                  text, self.foregroundRole())


def _steady(label: QLabel) -> None:
    """Width for the label's text with every digit at the face's widest, so a
    changing figure does not move what follows it."""
    fm = label.fontMetrics()
    wide = max("0123456789", key=fm.horizontalAdvance)
    text = "".join(wide if ch.isdigit() else ch for ch in label.text())
    m = label.contentsMargins()
    label.setMinimumWidth(fm.horizontalAdvance(text) + m.left() + m.right() + 1)


class _PageStack(QStackedWidget):
    """The section pages; each scrolls, so none sets the window's minimum."""

    def minimumSizeHint(self):
        return QSize(0, 0)


def _page_scroll(page: QWidget) -> QScrollArea:
    """A section page that scrolls when the window is smaller than it."""
    area = QScrollArea()
    area.setObjectName("edcarsPage")
    area.setWidgetResizable(True)
    area.setFrameShape(QFrame.NoFrame)
    page.setObjectName("edcarsPageBody")
    area.setWidget(page)
    return area


class EdcarsHeader(QWidget):
    """The band, the elbow, and the strip of facts."""

    def __init__(self, ink: Ink, parent=None) -> None:
        super().__init__(parent)
        self.ink = ink
        self.setFixedHeight(BAND_H + STRIP_H)
        outer = QVBoxLayout(self)
        self._outer = outer
        outer.setSpacing(0)

        band = QWidget()
        band.setObjectName("edcarsBand")
        band.setFixedHeight(BAND_H)
        bl = QHBoxLayout(band)
        bl.setContentsMargins(4, 0, 0, 7)
        bl.setSpacing(16)
        self.cmdr = _ElidedLabel("")
        self.cmdr.setObjectName("edcarsCmdr")
        self.cmdr.setAlignment(Qt.AlignLeft | Qt.AlignBottom)
        self.clock = QLabel("")
        self.clock.setObjectName("edcarsClock")
        self.clock.setAlignment(Qt.AlignRight | Qt.AlignBottom)
        bl.addWidget(self.cmdr, 1)
        bl.addWidget(self.clock, 0)
        outer.addWidget(band)

        strip = QWidget()
        strip.setObjectName("edcarsStrip")
        self._strip_w = strip
        rows = QVBoxLayout(strip)
        rows.setContentsMargins(0, 0, 0, 0)
        rows.setSpacing(0)
        self._row_w: list[QWidget] = []
        self._rows: list[QHBoxLayout] = []
        for _ in range(2):
            w = QWidget()
            w.setFixedHeight(STRIP_H)
            hl = QHBoxLayout(w)
            hl.setContentsMargins(4, 4, 0, 0)
            hl.setSpacing(6)
            hl.addStretch(1)
            rows.addWidget(w)
            self._row_w.append(w)
            self._rows.append(hl)
        self._fields: dict[str, tuple[QLabel, QLabel]] = {}
        self._order: tuple = ()
        self._last: list[H.Field] = []
        self._header = H.HEADER_TWO
        self.alert = QLabel("")
        self.alert.setObjectName("edcarsAlert")
        self.alert.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.alert.setVisible(False)
        self._rows[0].addWidget(self.alert, 0)
        outer.addWidget(strip)
        self._size_rows()
        self.redress()

    def rows(self) -> int:
        return 1 if self._header == H.HEADER_ONE else 2

    def _size_rows(self) -> None:
        n = self.rows()
        self._row_w[1].setVisible(n == 2)
        self._strip_w.setFixedHeight(STRIP_H * n)
        self.setFixedHeight(BAND_H + STRIP_H * n)

    def set_header(self, header: str) -> None:
        """EDCARS HEADER: the strip on two rows or one (core.edcars.header_of)."""
        if header == self._header:
            return
        self._header = header
        self._size_rows()
        self._order = ()
        self.set_strip(self._last)
        self.update()

    def redress(self) -> None:
        """The worn console's margins and faces."""
        left, right = C.worn().header_margins()
        self._outer.setContentsMargins(left, 0, right, 0)
        self.cmdr.setFont(caps_font(19))
        self.clock.setFont(caps_font(19))
        for k, _v in self._fields.values():
            k.setFont(caps_font(9))

    # Labels are made once per key and reused, so the strip does not flicker
    # being torn down and rebuilt on every tick.
    def _pair(self, key: str, label: str) -> tuple[QLabel, QLabel]:
        pair = self._fields.get(key)
        if pair is None:
            k = QLabel(label.upper())
            k.setObjectName("edcarsKey")
            k.setFont(caps_font(9))
            # The long facts end in "…" on a narrow window, rather than hold
            # it wider than the screen with fuel and hull off the end.
            v = _ElidedLabel("") if key in H.GIVES_WAY else QLabel("")
            v.setObjectName("edcarsVal")
            v.setTextFormat(Qt.PlainText)
            pair = (k, v)
            self._fields[key] = pair
        return pair

    def set_strip(self, fields: list[H.Field]) -> None:
        self._last = list(fields)
        shown = [f for f in fields if f.key != "cmdr"]
        by_row = H.strip_rows(shown, self._header)
        order = tuple(tuple(f.key for f in row) for row in by_row)
        if order != self._order:
            # Reorder only when the set of facts changes — entering an SRV
            # adds none and removes none, so this is rare.
            for k, v in self._fields.values():
                for hl in self._rows:
                    hl.removeWidget(k)
                    hl.removeWidget(v)
                k.setParent(None)
                v.setParent(None)
            for hl, row in zip(self._rows, by_row):
                at = 0
                for f in row:
                    k, v = self._pair(f.key, f.label)
                    k.setContentsMargins(14 if at else 0, 0, 0, 0)
                    hl.insertWidget(at, k, 0)
                    hl.insertWidget(at + 1, v, 0)
                    at += 2
            self._order = order
        for f in shown:
            k, v = self._pair(f.key, f.label)
            text = self._runs(f) if f.parts else f.value
            fmt = Qt.RichText if f.parts else Qt.PlainText
            if v.textFormat() != fmt:
                v.setTextFormat(fmt)
            if v.text() != text:
                v.setText(text)
                if not isinstance(v, _ElidedLabel):
                    _steady(v)
            if (v.property("tone") or "") != f.tone:
                v.setProperty("tone", f.tone)
                v.style().unpolish(v)
                v.style().polish(v)

    def _runs(self, f: H.Field) -> str:
        """A fact's (text, tone) runs as rich text in the strip's tone colors."""
        from html import escape
        out = []
        for text, tone in f.parts:
            col = self.ink.tone.get(tone)
            out.append(f'<span style="color:{col}">{escape(text)}</span>' if col else escape(text))
        return "".join(out)

    def set_title(self, forms) -> None:
        """The title, longest form first (core.edcars.title_forms); a bare
        string is the one form."""
        self.cmdr.set_forms([forms] if isinstance(forms, str) else forms)

    def set_alert(self, text: str) -> None:
        self.alert.setText(text)
        self.alert.setVisible(bool(text))

    def set_clock(self, text: str) -> None:
        if self.clock.text() != text:
            self.clock.setText(text)
            _steady(self.clock)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        C.worn().paint_header(p, self.width(), self.height(), self.ink)
        p.end()


# ── Rail ──────────────────────────────────────────────────────────────────────

class _RailFill(QWidget):
    """The rail below the pills, ending in a rounded foot."""

    def __init__(self, ink: Ink) -> None:
        super().__init__()
        self.ink = ink
        self.setMinimumHeight(40)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        C.worn().paint_fill(p, self.width(), self.height(), self.ink)
        p.end()


class RailPill(QPushButton):
    """A pill on the rail, or a page selector in a dialog dressed as one.

    ``ink`` is None for a plain button.
    """

    def __init__(self, text: str, ink: Optional["Ink"] = None) -> None:
        super().__init__(text)
        self.ink = ink

    def paintEvent(self, event) -> None:
        console = C.worn()
        if self.ink is not None and console.painted_pills:
            p = QPainter(self)
            console.paint_pill(p, self, self.ink)
            p.end()
            return
        super().paintEvent(event)
        if self.ink is not None:
            p = QPainter(self)
            console.paint_pill(p, self, self.ink)
            p.end()


def _pill_need(b) -> int:
    """The width a pill needs for its words, its padding included."""
    from PySide6.QtWidgets import QStyle, QStyleOptionButton
    opt = QStyleOptionButton()
    b.initStyleOption(opt)
    text = b.fontMetrics().horizontalAdvance(b.text())
    # Where the style sheet's padding is, the size from contents adds it to the text.
    size = b.style().sizeFromContents(QStyle.CT_PushButton, opt,
                                      QSize(text, b.fontMetrics().height()), b)
    return size.width() + 2


class EdcarsRail(QWidget):
    """The section pills, then Settings — the last pill, as on EDAM's rail —
    then the rail running on down to its foot.
    """

    def __init__(self, ink: Ink, on_pick: Callable[[str], None],
                 on_settings: Optional[Callable[[], None]] = None) -> None:
        super().__init__()
        self.setFixedWidth(RAIL_W)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, GAP, 0, 0)
        lay.setSpacing(GAP)
        self.pills: dict[str, QPushButton] = {}
        keys = {s.id: H.shortcut_digit(i) for i, s in enumerate(H.numbered())}
        for sec in H.SECTIONS:
            b = RailPill(sec.label.upper(), ink)
            b.setObjectName("edcarsPill")
            b.setFont(caps_font(12))
            b.setCheckable(True)
            b.setAutoExclusive(True)
            b.setToolTip(f"{sec.label}  (Ctrl+{keys[sec.id]})" if sec.id in keys
                         else f"{sec.label} (beta)  (Ctrl+U)" if sec.id == H.SQUAD_SECTION else sec.label)
            b.setVisible(not sec.when)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _c=False, sid=sec.id: on_pick(sid))
            lay.addWidget(b)
            self.pills[sec.id] = b
        self.settings: Optional[RailPill] = None
        if on_settings is not None:
            b = RailPill("SETTINGS", ink)
            b.setObjectName("edcarsPill")
            b.setFont(caps_font(12))
            b.setToolTip("Options  (Ctrl+O)")
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _c=False: on_settings())
            lay.addWidget(b)
            self.settings = b
        self.fill = _RailFill(ink)
        lay.addWidget(self.fill, 1)

    def redress(self) -> None:
        """The worn console's face on every pill."""
        for b in self._all():
            b.setFont(caps_font(12))

    def _all(self) -> list:
        """Every pill, shown or not, so the size holds when one appears."""
        return list(self.pills.values()) + ([self.settings] if self.settings else [])

    def fit(self) -> int:
        """Step every pill's caps down together, from the console's own size,
        until the widest pill's words fit the rail; if they still do not at
        RAIL_MIN_SCALE, widen the rail to them. Returns the rail's width.

        The console's style sheet sets the pills' size, so the step is a style
        sheet on each pill, which outranks it."""
        global RAIL_W
        pills = self._all()
        if not pills:
            return RAIL_W
        if C.worn().painted_pills:
            # The console draws each label itself, fitted to its own room.
            for b in pills:
                b.setStyleSheet("")
            need = 0
        else:
            for b in pills:
                b.setStyleSheet("")
                b.style().unpolish(b)
                b.style().polish(b)
            natural = pills[0].font().pointSizeF()
            scale, need = 1.0, 0
            while True:
                rule = (f"QPushButton#edcarsPill {{ font-size: {natural * scale:.2f}pt; }}"
                        if scale < 1.0 else "")
                for b in pills:
                    b.setStyleSheet(rule)
                need = max(_pill_need(b) for b in pills)
                if need <= RAIL_BASE_W or scale - 0.025 < RAIL_MIN_SCALE - 1e-9 or natural <= 0:
                    break
                scale -= 0.025
        width = max(RAIL_BASE_W, need)
        if width != RAIL_W or self.width() != width:
            RAIL_W = width
            self.setFixedWidth(width)
        return width

    def select(self, sid: str) -> None:
        pill = self.pills.get(sid)
        if pill is not None and not pill.isChecked():
            pill.setChecked(True)

    def set_pulse(self, sid: str, state: str) -> None:
        pill = self.pills.get(sid)
        if pill is None or (pill.property("pulse") or "") == state:
            return
        pill.setProperty("pulse", state)
        pill.style().unpolish(pill)
        pill.style().polish(pill)
        pill.update()


# ── Frames ────────────────────────────────────────────────────────────────────

class RolePage(QWidget):
    """The Role slot's page: the role switch and why it is what it is, over the
    view it shows (core/roles.py)."""

    def __init__(self, core, views: dict) -> None:
        super().__init__()
        self.core = core
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        bar = QHBoxLayout()
        bar.setContentsMargins(0, 0, 0, 0)
        bar.setSpacing(8)
        bar.addWidget(QLabel("Role"))
        self.role_box = QComboBox()
        self.role_box.setToolTip(
            "In the ship: this ship's role, guessed from its fitting until you pick "
            "one, or a look at Surface. In an SRV or on foot: what you are doing out "
            "there, carried from the ship or the SRV until you set one, and Combat "
            "while fighting.")
        self.role_box.activated.connect(self._on_role)
        bar.addWidget(self.role_box)
        self.why = QLabel()
        self.why.setProperty("role", "dim")
        bar.addWidget(self.why, 1)
        lay.addLayout(bar)
        self._choices: tuple = ()
        self.stack = QStackedWidget()
        self._index: dict[str, int] = {}
        for v, w in views.items():
            old_title = getattr(w, "_title", None)
            if isinstance(old_title, QLabel):
                old_title.setVisible(False)
            self._index[v] = self.stack.addWidget(w)
        empty = QLabel("This ship has no role yet. Pick one above.")
        empty.setProperty("role", "dim")
        empty.setAlignment(Qt.AlignCenter)
        self._index[""] = self.stack.addWidget(empty)
        lay.addWidget(self.stack, 1)
        #: The frame around the page, whose heading names the role.
        self.frame: Optional["EdcarsFrame"] = None

    def _plugin(self):
        return (getattr(self.core, "_plugins", None) or {}).get("roles")

    def _on_role(self, i: int) -> None:
        p = self._plugin()
        if p is not None:
            p.set_role(self.role_box.itemData(i))
            self.refresh()

    def refresh(self) -> str:
        """Bring the bar and the page up to date; returns the view shown."""
        from core import roles as Rl
        from core.windows import role as RW
        st = RW.status(self.core)
        choices = tuple(st.get("choices", ()))
        if not st.get("out") and not st.get("role"):
            choices += (("", "None"),)
        self.role_box.blockSignals(True)
        if choices != self._choices:
            self._choices = choices
            self.role_box.clear()
            for r, n in choices:
                self.role_box.addItem(n, r)
        i = self.role_box.findData(st.get("role", ""))
        if i >= 0 and self.role_box.currentIndex() != i:
            self.role_box.setCurrentIndex(i)
        self.role_box.blockSignals(False)
        self.why.setText(RW.why(st))
        if self.frame is not None:
            self.frame.title.setText((Rl.LABEL.get(st.get("role", "")) or Rl.ROLE_WORD).upper())
        view = st.get("view", "")
        idx = self._index.get(view, self._index[""])
        if self.stack.currentIndex() != idx:
            self.stack.setCurrentIndex(idx)
        return view


class EdcarsFrame(QWidget):
    """A window in a section: a heading with a bar to its right, and the
    window's body beside a thin accent rule.

    The block's own title row is hidden — the heading replaces it.
    """

    def __init__(self, ink: Ink, title: str, body: QWidget) -> None:
        super().__init__()
        self.ink = ink
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        self.title = QLabel(title.upper())
        self._body_lay = lay
        self.title.setObjectName("edcarsFrameTitle")
        self.title.setFixedHeight(22)
        self.title.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        head = QHBoxLayout()
        head.setContentsMargins(0, 0, 0, 0)
        head.addWidget(self.title, 0)
        head.addStretch(1)
        lay.addLayout(head)
        holder = QWidget()
        holder.setObjectName("edcarsFrameBody")
        hl = QVBoxLayout(holder)
        hl.setSpacing(0)
        hl.addWidget(body, 1)
        row = QHBoxLayout()
        row.setSpacing(0)
        self._holder_lay, self._row = hl, row
        self.redress()
        row.addWidget(holder, 1)
        lay.addLayout(row, 1)
        old_title = getattr(body, "_title", None)
        if isinstance(old_title, QLabel):
            old_title.setVisible(False)

    def redress(self) -> None:
        """The worn console's margins around the body."""
        self._holder_lay.setContentsMargins(*C.worn().holder_margins)
        self._row.setContentsMargins(C.worn().frame_indent, 0, 0, 0)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        C.worn().paint_frame(p, self, self.ink)
        p.end()


# ── Alerts ────────────────────────────────────────────────────────────────────

class EdcarsAlerts(QWidget):
    """Every alert the alerts component holds, newest first, urgent ones in
    the alert color. The dashboard's Crew / Alerts window shows five; with a
    section to itself there is room for all of them."""

    def __init__(self, core, ink: Ink, on_clear: Callable[[], None]) -> None:
        super().__init__()
        self.core = core
        self.ink = ink
        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 4, 4, 4)
        lay.setSpacing(2)
        top = QHBoxLayout()
        self.count = QLabel("")
        self.count.setObjectName("edcarsKey")
        self.count.setFont(caps_font(9))
        clear = QPushButton("Clear alerts")
        clear.setProperty("role", "link")
        clear.setToolTip("Clear all alerts  (Ctrl+L)")
        clear.clicked.connect(on_clear)
        top.addWidget(self.count, 1)
        top.addWidget(clear, 0)
        lay.addLayout(top)
        self._rows_host = QVBoxLayout()
        self._rows_host.setSpacing(3)
        lay.addLayout(self._rows_host)
        lay.addStretch(1)
        self._labels: list[QLabel] = []

    def redress(self) -> None:
        self.count.setFont(caps_font(9))

    def refresh_data(self) -> None:
        alerts = self.core.plugin_call("alerts", "get_alerts") or []
        while len(self._labels) < len(alerts):
            lbl = QLabel("")
            lbl.setTextFormat(Qt.PlainText)
            lbl.setWordWrap(True)
            self._rows_host.addWidget(lbl)
            self._labels.append(lbl)
        now = time.monotonic()
        for i, lbl in enumerate(self._labels):
            if i >= len(alerts):
                lbl.setVisible(False)
                continue
            a = alerts[i]
            age = ""
            if a.get("mono_time") is not None:
                secs = int(now - float(a["mono_time"]))
                age = (f"{secs}s" if secs < 60 else f"{secs // 60}m" if secs < 3600
                       else f"{secs // 3600}h")
                age = f"   {age} ago"
            lbl.setText(f"{a.get('emoji', '')}  {a.get('text', '')}{age}")
            urgent = H.is_urgent(a)
            opacity = self.core.plugin_call("alerts", "opacity_for", a) or 1.0
            colour = (self.ink.red if urgent and opacity >= 0.7
                      else self.ink.dim if opacity < 0.7 else self.ink.fg)
            lbl.setStyleSheet(f"color: {colour}; background: transparent;"
                              + (" font-weight: 600;" if urgent else ""))
            lbl.setVisible(True)
        n = len(alerts)
        self.count.setText("NO ALERTS" if not n else f"{n} ALERT{'S' if n != 1 else ''}")


# ── Radio strip ───────────────────────────────────────────────────────────────

class EdcarsRadio(RadioPanel):
    """The radio as a strip along the foot of the window."""

    def __init__(self, core) -> None:  # noqa: D401 — not RadioPanel.__init__
        QWidget.__init__(self)
        from core.radio import RadioController
        self.setObjectName("edcarsRadio")
        # A QWidget subclass paints a style sheet's background only when asked.
        self.setAttribute(Qt.WA_StyledBackground, True)
        self._block = None
        self._ctl = RadioController(core)
        self._shown_options = []
        self._shown_problems = None

        row = QHBoxLayout(self)
        row.setContentsMargins(RAIL_W + 10, 4, 12, 4)
        row.setSpacing(8)
        label = QLabel("RADIO")
        label.setObjectName("edcarsRadioState")
        row.addWidget(label, 0)
        from PySide6.QtWidgets import QComboBox
        self._combo = QComboBox()
        self._combo.setMinimumWidth(200)
        self._combo.currentIndexChanged.connect(self._on_station_changed)
        row.addWidget(self._combo, 0)
        self._add_btn = self._button("+", self._open_add)
        self._edit_btn = self._button("✎", self._open_edit)
        self._del_btn = self._button("−", self._open_delete)
        self._add_btn.setToolTip("Add a station")
        self._edit_btn.setToolTip("Edit the selected station")
        self._del_btn.setToolTip("Delete the selected station")
        for b in (self._add_btn, self._edit_btn, self._del_btn):
            row.addWidget(b, 0)
        self._play_btn = self._button("▶ Play", self._ctl.toggle_play)
        self._down_btn = self._button("Vol −", self._ctl.volume_down)
        self._up_btn = self._button("Vol +", self._ctl.volume_up)
        self._mute_btn = self._button("Mute", self._ctl.toggle_mute)
        for b in (self._play_btn, self._down_btn, self._up_btn, self._mute_btn):
            row.addWidget(b, 0)
        self._state = QLabel("")
        self._state.setObjectName("edcarsRadioState")
        self._state.setMinimumWidth(1)          # gives way before the window does
        row.addWidget(self._state, 0)
        self._now = QLabel("")
        self._now.setObjectName("edcarsRadioNow")
        self._now.setTextFormat(Qt.PlainText)
        self._now.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        row.addWidget(self._now, 1)

        self._sync_options()
        self._redraw()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._poll)
        self._timer.start(self.POLL_MS)

    def _redraw(self) -> None:
        v = self._ctl.view()
        self._del_btn.setEnabled(v["can_delete"])
        self._edit_btn.setEnabled(v["can_edit"])
        self._play_btn.setText(v["play_label"])
        self._play_btn.setEnabled(v["can_play"])
        self._mute_btn.setText(v["mute_label"])
        self._state.setText(f"{v['status']}   {v['volume']}".upper())
        now = v["now"] if v["now"] not in ("", "—") else ""
        on_air = v["on_air"] if v["on_air"] not in ("", "—") else ""
        self._now.setText("  ·  ".join(x for x in (on_air, now) if x))
        tip = "\n".join(v["problems"]) if v["problems"] else ""
        self._combo.setToolTip(tip)


# ── The shell ─────────────────────────────────────────────────────────────────

class _Group:
    """Several widgets refreshed under one dashboard block id."""

    def __init__(self, *members) -> None:
        self.members = [m for m in members if m is not None]

    def refresh_data(self) -> None:
        for m in self.members:
            m.refresh_data()


class EdcarsShell(QWidget):
    """Header, rail, sections and radio strip."""

    #: Pulse half-period, and how long a pulse runs before it settles to a
    #: steady red: long enough to be noticed from the other side of a room,
    #: not so long it nags.
    PULSE_MS = 550

    def __init__(self, core, theme: str, block_classes: dict, block_ids: dict,
                 on_clear_alerts: Callable[[], None], console: str = H.EDCARS_ID,
                 on_options: Optional[Callable[[], None]] = None) -> None:
        super().__init__()
        self.setObjectName("edcars")
        # Worn before anything is built: sizes, margins and faces come from it.
        self.console = C.set_active(console if console in C.CONSOLES else H.EDCARS_ID)
        self.core = core
        self.theme = theme
        self.ink = Ink(theme)
        self.setStyleSheet(_qss(self.ink))
        self.blocks: dict[str, object] = {}
        self._helms: list = []
        self._pages: dict[str, int] = {}
        self._current = H.DEFAULT_SECTION if H.section(H.DEFAULT_SECTION) else H.SECTIONS[0].id
        self._seen_urgent: set = set()
        self._unacked: Optional[dict] = None
        self._pulse_on = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.header = EdcarsHeader(self.ink)
        self.header.set_header(H.header_of(
            getattr(getattr(core, "cfg", None), "ui_cfg", None) or {}))
        outer.addWidget(self.header)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        self.rail = EdcarsRail(self.ink, self.show_section, on_settings=on_options)
        body.addWidget(self.rail, 0)
        self.stack = _PageStack()
        content = QWidget()
        cl = QVBoxLayout(content)
        cl.setContentsMargins(16, 10, 12, 8)
        cl.addWidget(self.stack, 1)
        body.addWidget(content, 1)
        outer.addLayout(body, 1)

        self.radio = EdcarsRadio(core)
        outer.addWidget(self.radio, 0)
        self.fit_rail()

        self._build_sections(block_classes, block_ids, on_clear_alerts)

        for i, sec in enumerate(H.numbered()):
            sc = QShortcut(QKeySequence(f"Ctrl+{H.shortcut_digit(i)}"), self)
            sc.activated.connect(lambda sid=sec.id: self.show_section(sid))

        self._pulse = QTimer(self)
        self._pulse.timeout.connect(self._tick_pulse)
        self._clock = QTimer(self)
        self._clock.timeout.connect(self._tick_clock)
        self._clock.start(1000)
        self._tick_clock()
        self.refresh_header()
        self.refresh_role()
        self.show_section(self._current)

    # ── Construction ──────────────────────────────────────────────────────────

    def _make(self, window: str, part: str, classes: dict, ids: dict, clear):
        """The widget for one part, registering whatever must be refreshed."""
        if window == "alerts":
            w = EdcarsAlerts(self.core, self.ink, clear)
            self._alerts_view = w
            self._register("block-status", w)
            return w
        if window == "squad_goals":
            from gui.squad_goals import SquadGoalsPanel
            panel = SquadGoalsPanel(self.core, theme=self.theme)
            self.squad_panel = panel
            return panel
        cls = classes.get(window)
        if cls is None:
            return None
        bid = ids[window]
        if window == "commander":
            block = self.blocks.get(bid)
            if block is None:
                block = cls(self.core, theme=self.theme, split_fleet=True)
                self.blocks[bid] = block
            elif isinstance(block, _Group):
                block = block.members[0]
            return block.fleet_tabs if part == "fleet" else block
        if window == "ship_info":
            block = self.blocks.get(bid)
            if block is None:
                block = cls(self.core, theme=self.theme)
                self.blocks[bid] = block
            elif isinstance(block, _Group):
                block = block.members[0]
            return {"modules": block.modules_view, "cargo": block.cargo_view}.get(part, block)
        if window == "helm":
            # The Helm panel, at EDCARS's size, in its caps.
            block = cls(self.core, theme=self.theme)
            block.set_fonts(caps_font(11), caps_font(10))
            self._helms.append(block)
            self._register(bid, block)
            return block
        block = cls(self.core, theme=self.theme)
        self._register(bid, block)
        return block

    def _make_role(self, classes: dict, ids: dict, clear) -> "RolePage":
        from core import roles as Rl
        views = {}
        for v, _n in Rl.VIEWS:
            w = self._make(Rl.VIEW_WINDOWS[v], "", classes, ids, clear)
            if w is not None:
                views[v] = w
        self.role_page = RolePage(self.core, views)
        return self.role_page

    def refresh_role(self) -> None:
        """The Role slot's page and its pill, after anything that may change
        what it shows."""
        page = getattr(self, "role_page", None)
        if page is None:
            return
        try:
            page.refresh()
            pill = self.rail.pills.get(H.ROLE_SECTION)
            sec = H.section(H.ROLE_SECTION)
            if pill is not None and sec is not None:
                text = H.section_label(sec, self.core)
                if pill.text() != text:
                    pill.setText(text)
                    self.fit_rail()
        except Exception as exc:
            from core.ui_helpers import report_block_fault
            faults = self.__dict__.setdefault("_faults", set())
            report_block_fault(self.core, "edcars-role", exc, faults)

    def _register(self, bid: str, widget) -> None:
        have = self.blocks.get(bid)
        if have is None:
            self.blocks[bid] = widget
        elif isinstance(have, _Group):
            have.members.append(widget)
        else:
            self.blocks[bid] = _Group(have, widget)

    def _build_sections(self, classes: dict, ids: dict, clear) -> None:
        for sec in H.SECTIONS:
            page = QWidget()
            row = QHBoxLayout(page)
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(18)
            widths = H.section_columns(sec)
            ncols = len(widths)
            for c in range(ncols):
                col = QVBoxLayout()
                col.setSpacing(14)
                for part in (p for p in sec.parts if p.column == c):
                    if part.window == "role":
                        w = self._make_role(classes, ids, clear)
                    else:
                        w = self._make(part.window, part.part, classes, ids, clear)
                    if w is None:
                        continue
                    frame = EdcarsFrame(self.ink, part.title or part.window, w)
                    if isinstance(w, RolePage):
                        w.frame = frame
                    col.addWidget(frame, part.weight * 100)
                row.addLayout(col, widths[c] * 100)
            self._pages[sec.id] = self.stack.addWidget(_page_scroll(page))

    # ── Sections ──────────────────────────────────────────────────────────────

    def set_shown(self, sid: str, show: bool) -> None:
        """Show or hide a section that comes and goes (Squad Goals); leaving it if it goes."""
        pill = self.rail.pills.get(sid)
        if pill is None or (not pill.isHidden()) == show:
            return
        pill.setVisible(show)
        if not show and self._current == sid:
            self.show_section(H.DEFAULT_SECTION)

    def section_shown(self, sid: str) -> bool:
        pill = self.rail.pills.get(sid)
        sec = H.section(sid)
        return pill is not None and sec is not None and (not sec.when or not pill.isHidden())

    def show_section(self, sid: str) -> None:
        if sid not in self._pages or not self.section_shown(sid):
            return
        self._current = sid
        self.stack.setCurrentIndex(self._pages[sid])
        self.rail.select(sid)
        if sid == H.ROLE_SECTION:
            self.refresh_role()
        if sid == H.ALERTS_SECTION:
            self.acknowledge()

    def current_section(self) -> str:
        return self._current

    # ── Header ────────────────────────────────────────────────────────────────

    def refresh_header(self) -> None:
        state = getattr(self.core, "state", None)
        try:
            self.header.set_strip(H.strip(state))
            self.header.set_title(H.title_forms(state))
        except Exception as exc:
            from core.ui_helpers import report_block_fault
            faults = self.__dict__.setdefault("_faults", set())
            report_block_fault(self.core, "edcars-header", exc, faults)

    def _tick_clock(self) -> None:
        self.header.set_clock(H.clock_text())

    # ── Alerts ────────────────────────────────────────────────────────────────

    def note_alerts(self) -> None:
        """Look for urgent alerts not seen before; pulse, and maybe switch.

        Called whenever the alerts may have changed.
        """
        alerts = self.core.plugin_call("alerts", "get_alerts") or []
        fresh = []
        for a in alerts:
            if not H.is_urgent(a):
                continue
            key = (a.get("mono_time"), a.get("text"))
            if key not in self._seen_urgent:
                self._seen_urgent.add(key)
                fresh.append(a)
        if len(self._seen_urgent) > 256:
            live = {(a.get("mono_time"), a.get("text")) for a in alerts}
            self._seen_urgent &= live
        if not fresh:
            if not alerts:
                self.acknowledge()
            return
        newest = fresh[0]
        cfg = getattr(getattr(self.core, "cfg", None), "ui_cfg", None) or {}
        if H.alert_mode_of(cfg) == H.ALERTS_SWITCH:
            self._unacked = newest
            self.show_section(H.ALERTS_SECTION)
            self._set_unacked(newest)          # the pulse still marks it
            return
        if self._current == H.ALERTS_SECTION:
            return
        self._set_unacked(newest)

    def _set_unacked(self, alert: dict) -> None:
        self._unacked = alert
        self.header.set_alert(f"{alert.get('emoji', '')}  {alert.get('text', '')}".strip())
        if not self._pulse.isActive():
            self._pulse_started = time.monotonic()
            self._pulse.start(self.PULSE_MS)
        self._pulse_started = time.monotonic()

    def acknowledge(self) -> None:
        """The alerts have been seen: stop pulsing and clear the header."""
        self._unacked = None
        self._pulse.stop()
        self._pulse_on = False
        self.rail.set_pulse(H.ALERTS_SECTION, "")
        self.header.set_alert("")

    def _tick_pulse(self) -> None:
        if self._unacked is None:
            self.acknowledge()
            return
        # After ten seconds the pill stops flashing and stays red until the
        # section is opened: noticed by then, or not looking.
        if time.monotonic() - getattr(self, "_pulse_started", 0) > 10:
            self._pulse.stop()
            self.rail.set_pulse(H.ALERTS_SECTION, "on")
            return
        self._pulse_on = not self._pulse_on
        self.rail.set_pulse(H.ALERTS_SECTION, "on" if self._pulse_on else "dim")
        if self._current == H.ALERTS_SECTION and self._pulse_on is False:
            # Switched there by the setting: one flash is enough.
            self.acknowledge()

    # ── Theme and console, live ───────────────────────────────────────────────

    def set_theme(self, theme: str) -> None:
        """Redraw in ``theme``: the chrome, and every window's rows, which
        carry their colors in their text."""
        from gui.block_base import GuiBlock
        self.theme = theme
        ink = Ink(theme)
        self.ink = ink
        for w in [self.header, self.rail.fill] + self.findChildren(EdcarsFrame) \
                + self.findChildren(EdcarsAlerts) + list(self.rail.pills.values()) \
                + ([self.rail.settings] if self.rail.settings is not None else []):
            w.ink = ink
        self.setStyleSheet(_qss(ink))
        palette = rgb(theme)
        for block in self.findChildren(GuiBlock):
            block.theme = theme
            block.palette_map = palette
            if hasattr(block, "_sig"):
                block._sig = ()
        self._refresh_all()
        self._repaint()

    def set_console(self, console: str) -> None:
        """Wear ``console``: its margins, faces, dress and drawing."""
        self.console = C.set_active(console if console in C.CONSOLES else H.EDCARS_ID)
        self.header.redress()
        self.rail.redress()
        for w in self.findChildren(EdcarsFrame) + self.findChildren(EdcarsAlerts):
            w.redress()
        for helm in self._helms:
            helm.set_fonts(caps_font(11), caps_font(10))
        self.setStyleSheet(_qss(self.ink))
        self.refresh_header()
        self.refresh_role()
        self.fit_rail()
        self._repaint()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        # The faces are final once shown: fit again with them.
        QTimer.singleShot(0, self.fit_rail)

    def fit_rail(self) -> None:
        """Fit the rail's pills (EdcarsRail.fit); when the rail's width moves,
        the band, the elbow and the radio strip move with it."""
        before = RAIL_W
        width = self.rail.fit()
        if width != before:
            row = self.radio.layout()
            if row is not None:
                m = row.contentsMargins()
                row.setContentsMargins(width + 10, m.top(), m.right(), m.bottom())
            self.header.redress()
            self._repaint()

    def _refresh_all(self) -> None:
        for block in list(self.blocks.values()):
            try:
                block.refresh_data()
            except Exception as exc:
                from core.ui_helpers import report_block_fault
                faults = self.__dict__.setdefault("_faults", set())
                report_block_fault(self.core, "edcars-restyle", exc, faults)
        panel = getattr(self, "squad_panel", None)
        if panel is not None:
            try:
                panel.block.refresh_data()
            except Exception as exc:
                from core.ui_helpers import report_block_fault
                faults = self.__dict__.setdefault("_faults", set())
                report_block_fault(self.core, "edcars-restyle", exc, faults)
        self.refresh_header()
        self.refresh_role()

    def _repaint(self) -> None:
        self.update()
        for w in self.findChildren(QWidget):
            w.update()

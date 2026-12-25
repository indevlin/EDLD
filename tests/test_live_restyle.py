"""tests/test_live_restyle.py — theme and console changed without a restart."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import edcars as H  # noqa: E402


@pytest.fixture
def qt():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app
    from gui import consoles as C
    C.set_active(None)


def test_theme_needs_no_restart():
    from gui import preferences as G
    from tui import preferences as T
    assert "Theme" not in G._RESTART_KEYS.get("UI", set())
    assert "Theme" not in T._RESTART_KEYS.get("UI", set())


@pytest.mark.parametrize("cid", [H.ROGUE_ID, H.VECTOR_ID, H.VISOR_ID])
def test_the_window_changes_console_in_place(qt, cid):
    from PySide6.QtWidgets import QApplication
    import test_edcars
    from gui import consoles as C
    from gui.edcars import EdcarsFrame
    w, _stub = test_edcars._window()
    shell = w._edcars
    frames = shell.findChildren(EdcarsFrame)
    before = (len(frames), len(shell.blocks))
    w.apply_console(cid)
    c = C.CONSOLES[cid]
    assert C.active() is c and shell.console is c
    m = shell.header._outer.contentsMargins()
    assert (m.left(), m.right()) == tuple(c.header_margins())
    f = frames[0]
    hm = f._holder_lay.contentsMargins()
    assert (hm.left(), hm.top(), hm.right(), hm.bottom()) == tuple(c.holder_margins)
    assert f._row.contentsMargins().left() == c.frame_indent
    assert shell.header.cmdr.font().family() == c.family()
    assert all(p.font().family() == c.family() for p in shell.rail.pills.values())
    assert c.family() in shell.styleSheet()
    # Nothing rebuilt: the same frames and windows.
    assert (len(shell.findChildren(EdcarsFrame)), len(shell.blocks)) == before
    w.grab()
    QApplication.processEvents()
    w.apply_console(H.EDCARS_ID)
    assert C.active() is C.CONSOLES[H.EDCARS_ID]
    assert shell.header.cmdr.font().family() == C.CONSOLES[H.EDCARS_ID].family()
    w.close()


def test_the_window_changes_theme_in_place(qt):
    from core.palette import rgb
    import test_edcars
    from gui.block_base import GuiBlock
    w, _stub = test_edcars._window()
    w.apply_theme("hunter")
    assert w._theme == "hunter" and w._edcars.theme == "hunter"
    blocks = w._edcars.findChildren(GuiBlock)
    assert blocks and all(b.theme == "hunter" and b.palette_map == rgb("hunter") for b in blocks)
    assert w._edcars.ink.bg == rgb("hunter")["bg"]
    w.close()


def test_options_wear_a_console_and_cancel_puts_it_back(qt, tmp_path):
    from gui import consoles as C
    from gui.edcars import RailPill
    from test_options_pages import _dialog
    C.set_active(H.EDCARS_ID)
    dlg = _dialog(tmp_path, edcars=True)
    opened = dlg._opened
    dlg._wear("rogue", H.ROGUE_ID)
    rogue = C.CONSOLES[H.ROGUE_ID]
    assert C.active() is rogue
    pills = [b for b in dlg.findChildren(RailPill) if b.objectName() == "edcarsPill"]
    assert pills and all(p.font().family() == rogue.family() for p in pills)
    assert rogue.family() in dlg.styleSheet() or rogue.label_family() in dlg.styleSheet()
    dlg.reject()
    assert C.active() is C.CONSOLES[opened[1]]
    assert dlg._theme == opened[0]


def test_options_console_picker_wears_it(qt, tmp_path):
    from PySide6.QtWidgets import QComboBox
    from gui import consoles as C
    from test_options_pages import _dialog
    C.set_active(H.EDCARS_ID)
    dlg = _dialog(tmp_path, edcars=True)
    ids = {c.id for c in H.CONSOLES}
    box = next(b for b in dlg.findChildren(QComboBox)
               if {b.itemData(i) for i in range(b.count())} == ids)
    box.setCurrentIndex(box.findData(H.PULSE_ID))
    assert C.active() is C.CONSOLES[H.PULSE_ID]
    assert dlg._pending[("UI", H.CONSOLE_KEY)] == H.PULSE_ID
    dlg.reject()
    assert C.active() is C.CONSOLES[H.EDCARS_ID]


def test_terminal_cancel_puts_the_theme_back(monkeypatch):
    pytest.importorskip("textual")
    from types import SimpleNamespace
    from tui import preferences as T
    import tui.theme as TT
    monkeypatch.setattr(TT, "build_css", lambda t: f"/* {t} */")
    app = SimpleNamespace(CSS="", _theme="default", refreshed=0)
    app.refresh_css = lambda: setattr(app, "refreshed", app.refreshed + 1)
    scr = T.PreferencesScreen.__new__(T.PreferencesScreen)
    scr._opened_theme = scr._shown_theme = "default"
    gone = []
    monkeypatch.setattr(T.PreferencesScreen, "app", property(lambda self: app))
    monkeypatch.setattr(T.PreferencesScreen, "dismiss", lambda self, r=None: gone.append(r))
    scr._show_theme("vector")
    assert app._theme == "vector" and app.CSS == "/* vector */"
    scr.action_cancel()
    assert app._theme == "default" and app.CSS == "/* default */" and gone == [None]


def test_options_display_picker_redraws_and_cancel_puts_it_back(qt, tmp_path):
    from PySide6.QtWidgets import QComboBox, QLabel
    from core import display as D
    from gui import panels as P
    from test_options_pages import _dialog
    P.set_active(D.LIST)
    dlg = _dialog(tmp_path, edcars=True)
    titles = [w.text() for w in dlg.findChildren(QLabel)]
    assert titles.index(f"{H.EDCARS_NAME} CONSOLE") + 1 == titles.index(f"{H.EDCARS_NAME} DISPLAY")
    box = next(b for b in dlg.findChildren(QComboBox)
               if {b.itemData(i) for i in range(b.count())} == {D.LIST, D.PANELS})
    box.setCurrentIndex(box.findData(D.PANELS))
    assert P.active() == D.PANELS
    assert dlg._pending[("UI", D.DISPLAY_KEY)] == D.PANELS
    dlg.reject()
    assert P.active() == D.LIST


def test_options_header_picker_relays_the_strip_and_cancel_puts_it_back(qt, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QComboBox, QLabel
    from gui import preferences as GP
    from test_options_pages import _dialog
    dlg = _dialog(tmp_path, edcars=True)
    applied = []
    from types import SimpleNamespace
    main = SimpleNamespace(apply_header=applied.append)
    monkeypatch.setattr(GP, "parent_window", lambda w: main)
    titles = [w.text() for w in dlg.findChildren(QLabel)]
    assert titles.index(f"{H.EDCARS_NAME} DISPLAY") + 1 == titles.index(f"{H.EDCARS_NAME} HEADER")
    box = next(b for b in dlg.findChildren(QComboBox)
               if {b.itemData(i) for i in range(b.count())} == {H.HEADER_TWO, H.HEADER_ONE})
    assert box.currentData() == H.HEADER_TWO
    box.setCurrentIndex(box.findData(H.HEADER_ONE))
    assert applied == [H.HEADER_ONE]
    assert dlg._pending[("UI", H.HEADER_KEY)] == H.HEADER_ONE
    dlg.reject()
    assert applied == [H.HEADER_ONE, H.HEADER_TWO]

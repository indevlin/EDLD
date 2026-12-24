"""
Force Update and Reset Player Data are offered in both front ends: the
desktop's menus and the terminal's command palette. A reset asked for from
a running EDLD is left for the next start, which the restart begins.
"""
from __future__ import annotations

import asyncio
import os

import pytest


def test_tui_palette_offers_both(monkeypatch):
    pytest.importorskip("textual")
    from tests.test_tui_edcars import _core
    from tui.app import EdldTui
    from tui.confirm_modal import ConfirmModal
    from tui.update_modal import UpdateModal
    from core import player_reset, selfupdate
    asked, restarted = [], []
    monkeypatch.setattr(player_reset, "request", lambda root=None: asked.append(1))
    monkeypatch.setattr(selfupdate, "restart_on_exit", lambda *a, **k: restarted.append(1))
    monkeypatch.setattr(selfupdate, "release_info",
                        lambda repo: {"version": "1", "notes": ""})
    seen = {}

    async def go():
        app = EdldTui(_core(), "EDLD", "test")
        async with app.run_test(size=(170, 46)) as pilot:
            await pilot.pause(0.3)
            seen["titles"] = [c.title for c in app.get_system_commands(app.screen)]
            app.action_force_update()
            await pilot.pause(0.3)
            seen["force"] = isinstance(app.screen, UpdateModal)
            seen["skip"] = len(app.screen.query("#update-skip"))
            app.screen.dismiss()
            await pilot.pause(0.1)
            app.action_reset_player_data()
            await pilot.pause(0.2)
            seen["confirm"] = isinstance(app.screen, ConfirmModal)
            await pilot.press("y")
            await pilot.pause(0.2)

    asyncio.run(go())
    assert {"Force Update", "Reset Player Data"} <= set(seen["titles"])
    assert seen["force"] and seen["skip"] == 0
    assert seen["confirm"]
    assert asked == [1] and restarted == [1]


def test_gui_forced_update_dialog_has_nothing_to_skip(monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    from core import selfupdate
    from gui.update_dialog import UpdateDialog
    QApplication.instance() or QApplication([])
    monkeypatch.setattr(selfupdate, "release_info", lambda repo: {"version": "1", "notes": ""})
    monkeypatch.setattr(selfupdate, "blocked", lambda: "")
    dlg = UpdateDialog(None, "r", "1", None, force=True)
    dlg._finish(("notes", {"version": "1", "notes": ""}), None)
    assert dlg._skip.isHidden()
    assert dlg._go.isEnabled() and dlg._go.text() == "Reinstall and restart"
    assert "v1" in dlg._head.text()


def test_gui_forced_update_says_why_it_cannot(monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    from core import selfupdate
    from gui.update_dialog import UpdateDialog
    QApplication.instance() or QApplication([])
    monkeypatch.setattr(selfupdate, "release_info", lambda repo: {"version": "1", "notes": ""})
    monkeypatch.setattr(selfupdate, "blocked", lambda: "EDLD is running from source: update it with git.")
    dlg = UpdateDialog(None, "r", "1", None, force=True)
    dlg._finish(("notes", {"version": "1", "notes": ""}), None)
    assert not dlg._go.isEnabled()
    assert "source" in dlg._status.text()


def test_gui_menus_offer_both(monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QMessageBox
    from tests.test_edcars import _window
    from core import player_reset, selfupdate
    w, _ = _window()
    menus = {m.title().replace("&", ""): [a.text().replace("&", "") for a in m.actions()]
             for m in (a.menu() for a in w.menuBar().actions()) if m is not None}
    assert "Reset Player Data…" in menus["File"]
    assert "Force Update…" in menus["Help"]
    asked, restarted, closed = [], [], []
    monkeypatch.setattr(player_reset, "request", lambda root=None: asked.append(1))
    monkeypatch.setattr(selfupdate, "restart_on_exit", lambda *a, **k: restarted.append(1))
    monkeypatch.setattr(w, "close", lambda: closed.append(1))
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.Cancel)
    w.action_reset_player_data()
    assert asked == restarted == closed == []
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.Yes)
    w.action_reset_player_data()
    assert asked == restarted == closed == [1]

"""Settings → Updates: Force Update… opens over Options, as Help → Force
Update… does, in the desktop window and the terminal."""
from __future__ import annotations

import os
import types

import pytest

from components.updater import UpdaterPlugin
from core import selfupdate as S


def _plugin():
    p = UpdaterPlugin()
    p.core = types.SimpleNamespace(gui_queue=None, cfg=types.SimpleNamespace(config={}))
    return p


def test_the_updates_tab_has_force_update_between_check_and_rollback():
    from core.settings_spec import Action
    ids = [s.id for s in UpdaterPlugin.SETTINGS if isinstance(s, Action)]
    assert ids == ["check-now", "force-update", "rollback"]


def test_the_terminal_opens_force_update_over_options():
    pytest.importorskip("textual")
    from tui.update_modal import UpdateModal
    pushed = []
    host = types.SimpleNamespace(app=types.SimpleNamespace(push_screen=pushed.append))
    p = _plugin()
    assert p.preferences_action(p._wid("force-update"), {}, host=host) == ""
    assert len(pushed) == 1 and isinstance(pushed[0], UpdateModal) and pushed[0]._force


def test_without_a_window_it_says_where_force_update_is():
    p = _plugin()
    assert "Force Update" in p.preferences_action(p._wid("force-update"), {})


def test_the_desktop_opens_force_update_over_options(monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication, QDialog, QPushButton
    from gui.update_dialog import UpdateDialog
    QApplication.instance() or QApplication([])
    monkeypatch.setattr(S, "release_info", lambda repo: {"version": "20261225", "notes": "",
                                                         "assets": {}})
    class Options(QDialog):
        def _bool_combo(self, *a):
            return QPushButton()

        def _choice_pairs(self, *a):
            return QPushButton()

    host = Options()
    p = _plugin()
    page = p.gui_preferences_tab()[2](host)
    page.setParent(host)
    btn = next(b for b in page.findChildren(QPushButton) if b.text() == "Force Update…")
    btn.click()
    dlgs = [d for d in host.findChildren(UpdateDialog)]
    assert len(dlgs) == 1 and dlgs[0]._force and dlgs[0].parent() is host

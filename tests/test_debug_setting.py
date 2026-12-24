"""
The diagnostic log can be turned on from Options: Settings.DebugLog is
off, debug or trace, read at start; the -d and --debug flags still work.
"""
from __future__ import annotations

from core.config import CFG_DEFAULTS_SETTINGS, saved_log_level


def test_the_default_is_off():
    assert CFG_DEFAULTS_SETTINGS["DebugLog"] == "off"
    assert saved_log_level({}) == "off"


def test_debug_and_trace_are_read_in_any_case():
    assert saved_log_level({"Settings": {"DebugLog": "Debug"}}) == "debug"
    assert saved_log_level({"Settings": {"DebugLog": " TRACE "}}) == "trace"


def test_anything_else_is_off():
    assert saved_log_level({"Settings": {"DebugLog": "loud"}}) == "off"
    assert saved_log_level({"Settings": {"DebugLog": True}}) == "off"
    assert saved_log_level(None) == "off"


def test_a_profile_overrides_the_global_setting():
    cfg = {"Settings": {"DebugLog": "off"}, "alt": {"Settings": {"DebugLog": "trace"}}}
    assert saved_log_level(cfg, "alt") == "trace"
    assert saved_log_level(cfg) == "off"


def test_both_options_screens_ask_for_a_restart():
    from gui.preferences import _RESTART_KEYS as GUI
    from tui.preferences import _RESTART_KEYS as TUI
    assert "DebugLog" in GUI["Settings"] and "DebugLog" in TUI["Settings"]


# ── Options ───────────────────────────────────────────────────────────────────

def test_gui_general_page_sets_the_diagnostic_log(tmp_path):
    import os
    import pytest
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication, QComboBox
    from tests.test_options_pages import _dialog
    QApplication.instance() or QApplication([])
    dlg = _dialog(tmp_path)
    boxes = [b for b in dlg.findChildren(QComboBox)
             if [b.itemData(i) for i in range(b.count())] == ["off", "debug", "trace"]]
    assert len(boxes) == 1
    box = boxes[0]
    assert box.currentData() == "off"
    box.setCurrentIndex(2)
    assert dlg._pending.get(("Settings", "DebugLog")) == "trace"
    assert dlg._restart_required


def test_tui_general_page_sets_the_diagnostic_log(tmp_path):
    import pytest
    pytest.importorskip("textual")
    from textual.widgets import Select
    from tests.test_options_pages import _core, _run_tui

    async def steps(app, pilot, seen):
        sel = app.screen.query_one("#g-debuglog", Select)
        seen["first"] = sel.value
        sel.value = "debug"
        await pilot.pause(0.2)
        seen["pending"] = dict(app.screen._pending).get(("Settings", "DebugLog"))

    seen = _run_tui(_core(tmp_path), steps)
    assert seen["first"] == "off"
    assert seen["pending"] == "debug"

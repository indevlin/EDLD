"""
Commander profiles: listed from config.toml, created empty, as a copy of a
profile or of the global settings, deleted, and switched to by remembering
the choice and restarting. EDLD starts in -p, else the last switched to, else
the commander's own, else Default.
"""
from __future__ import annotations

import tomllib
import types

import pytest

from core import profiles as P

CONFIG = '''
[Settings]
JournalFolder = "C:/Journals"
UseUTC = false

[Inara]
ApiKey = "global-key"

[Navigation]
AutoReplot = true

[EDP1]
Settings.JournalFolder = "D:/EDP1"
Inara.ApiKey = "edp1-key"

[Merrick]
Discord.UserID = 5
'''


@pytest.fixture
def cfg(tmp_path):
    p = tmp_path / "config.toml"
    p.write_text(CONFIG, encoding="utf-8")
    return p


def _load(p):
    with open(p, "rb") as fh:
        return tomllib.load(fh)


def test_profiles_are_the_tables_of_sections(cfg):
    assert P.names(_load(cfg)) == ["EDP1", "Merrick"]


def test_new_copy_and_from_global(cfg):
    assert P.create(cfg, "Alt", None)[0]
    assert P.create(cfg, "Twin", "EDP1")[0]
    assert P.create(cfg, "Snap", P.GLOBAL)[0]
    c = _load(cfg)
    assert P.names(c) == ["EDP1", "Merrick", "Alt", "Twin", "Snap"]
    assert c["Twin"] == c["EDP1"]
    assert c["Snap"]["Settings"]["JournalFolder"] == "C:/Journals"
    assert c["Snap"]["Navigation"] == {"AutoReplot": True}
    assert "EDP1" not in c["Snap"] and "Profiles" not in c["Snap"]
    assert c["Settings"]["JournalFolder"] == "C:/Journals"        # the globals stay


def test_names_must_be_new_and_plain(cfg):
    assert not P.create(cfg, "EDP1", None)[0]
    assert not P.create(cfg, "Settings", None)[0]
    assert not P.create(cfg, "Default", None)[0]
    assert not P.create(cfg, "a/b", None)[0]
    assert not P.create(cfg, "", None)[0]


def test_delete_but_not_the_running_one(cfg):
    assert not P.delete(cfg, "EDP1", active="EDP1")[0]
    P.set_last(cfg, "EDP1")
    assert P.delete(cfg, "EDP1", active="Merrick")[0]
    c = _load(cfg)
    assert P.names(c) == ["Merrick"] and c["Profiles"]["Last"] == "Default"


def test_where_edld_starts(cfg):
    c = _load(cfg)
    assert P.choose(c, "EDP1") == ("EDP1", "")
    assert P.choose(c, None, "Merrick") == ("Merrick", " (auto)")
    assert P.choose(c, None, "Nobody") == (None, "")
    P.set_last(cfg, "EDP1")
    c = _load(cfg)
    assert P.choose(c, None, "Merrick") == ("EDP1", " (last used)")
    P.set_last(cfg, "Default")
    assert P.choose(_load(cfg), None, "Merrick") == (None, " (last used)")
    assert P.names(_load(cfg)) == ["EDP1", "Merrick"]               # Profiles is not one


def test_switching_restarts_without_the_old_profile_argument(cfg, monkeypatch):
    from core import selfupdate
    monkeypatch.setattr(selfupdate, "frozen", lambda: True)
    monkeypatch.setattr(selfupdate.sys, "argv", ["edld", "-p", "EDP1", "--mode", "gui",
                                                 "--config_profile=EDP1"])
    try:
        P.switch(cfg, "Merrick")
        assert selfupdate._restart[1:] == ["--mode", "gui"]
    finally:
        selfupdate._restart.clear()
    assert _load(cfg)["Profiles"]["Last"] == "Merrick"


def _core(cfg, profile=None):
    return types.SimpleNamespace(cfg=types.SimpleNamespace(config_path=cfg, config_profile=profile))


def test_gui_dialog(cfg, monkeypatch):
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication, QInputDialog
    from gui.profiles_dialog import ProfilesDialog
    QApplication.instance() or QApplication([])
    dlg = ProfilesDialog(_core(cfg, "EDP1"))
    items = [dlg._list.item(i).text() for i in range(dlg._list.count())]
    assert items == ["Default", "EDP1  — running", "Merrick"]
    assert not dlg._go.isEnabled() and not dlg._buttons["delete"].isEnabled()
    monkeypatch.setattr(QInputDialog, "getText", lambda *a, **k: ("Alt", True))
    dlg._copy()
    assert _load(cfg)["Alt"] == _load(cfg)["EDP1"]
    assert dlg._chosen() == "Alt" and dlg._go.isEnabled()


def test_tui_modal(cfg):
    import asyncio
    pytest.importorskip("textual")
    from textual.app import App
    from textual.widgets import Button, Input
    from tui.profiles_modal import ProfilesModal
    switched = []

    class Host(App):
        def on_mount(self):
            self.push_screen(ProfilesModal(_core(cfg), on_switch=lambda: switched.append(1)))

    async def go():
        app = Host()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.2)
            app.screen.query_one("#profiles-name", Input).value = "Fresh"
            app.screen.query_one("#profiles-new", Button).press()
            await pilot.pause(0.2)

    asyncio.run(go())
    assert "Fresh" in P.names(_load(cfg))

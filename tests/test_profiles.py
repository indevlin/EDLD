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


# ── names with spaces, one profile however spaced, rename ───────────────────

def test_a_name_with_spaces_reads_back(cfg):
    assert P.create(cfg, "  Merrick   Calbruin ", "EDP1")[0]
    c = _load(cfg)                       # was unreadable: [Merrick Calbruin] unquoted
    assert "Merrick Calbruin" in P.names(c)
    assert c["Merrick Calbruin"]["Settings"]["JournalFolder"] == "D:/EDP1"
    assert '["Merrick Calbruin"]' in cfg.read_text(encoding="utf-8")


def test_spacing_and_case_name_one_profile(cfg):
    assert P.create(cfg, "Merrick Calbruin", None)[0]
    for twin in ("MerrickCalbruin", "merrick calbruin", "MERRICK  CALBRUIN"):
        ok, why = P.create(cfg, twin, None)
        assert not ok and "Merrick Calbruin" in why
    assert not P.create(cfg, "edp 1", None)[0]
    assert not P.create(cfg, "default", None)[0] and not P.create(cfg, "set tings", None)[0]
    c = _load(cfg)
    assert P.find(c, "merrickcalbruin") == "Merrick Calbruin"
    assert P.choose(c, "MerrickCalbruin") == ("Merrick Calbruin", "")
    assert P.choose(c, "default") == (None, "")
    assert P.choose(c, None, "Merrick Calbruin") == ("Merrick Calbruin", " (auto)")
    P.set_last(cfg, "merrick calbruin")
    assert P.last(_load(cfg)) == "Merrick Calbruin"


def test_folders_drop_spaces(tmp_path):
    assert P.folder("Merrick Calbruin") == "MerrickCalbruin" == P.folder("MerrickCalbruin")
    assert P.folder(None) == P.folder("Default") == "default"
    assert P.server_dir(tmp_path, "EDP1") == tmp_path / "server" / "EDP1"


def _paired(data, name):
    d = P.server_dir(data, name)
    d.mkdir(parents=True)
    (d / "devices.json").write_text("{}", encoding="utf-8")
    return d


def test_rename_moves_the_table_and_the_paired_devices(cfg, tmp_path):
    data = tmp_path / "data"
    _paired(data, "EDP1")
    P.set_last(cfg, "EDP1")
    ok, msg = P.rename(cfg, "edp1", "Merrick Calbruin", data, active="Merrick")
    assert ok, msg
    c = _load(cfg)
    assert P.names(c) == ["Merrick Calbruin", "Merrick"]          # in its place
    assert c["Merrick Calbruin"]["Inara"]["ApiKey"] == "edp1-key"
    assert c["Profiles"]["Last"] == "Merrick Calbruin"
    assert (data / "server" / "MerrickCalbruin" / "devices.json").exists()
    assert not (data / "server" / "EDP1").exists()


def test_rename_refuses_a_taken_name_and_default(cfg, tmp_path):
    assert not P.rename(cfg, "EDP1", "merrick", tmp_path)[0]
    assert not P.rename(cfg, "Default", "Alt", tmp_path)[0]
    assert not P.rename(cfg, "Nobody", "Alt", tmp_path)[0]
    assert P.rename(cfg, "Merrick", "merrick", tmp_path)[0]       # its own name, recased
    assert P.names(_load(cfg)) == ["EDP1", "merrick"]


def test_rename_the_running_profile_at_the_next_start(cfg, tmp_path):
    data = tmp_path / "data"
    _paired(data, "EDP1")
    ok, msg = P.rename(cfg, "EDP1", "Main Account", data, active="EDP1")
    assert ok and "restarts" in msg
    c = _load(cfg)
    assert "EDP1" in P.names(c) and (data / "server" / "EDP1").exists()   # untouched yet
    assert P.apply_pending(cfg, data) == "profile EDP1 renamed Main Account"
    c = _load(cfg)
    assert P.names(c) == ["Main Account", "Merrick"]
    assert "RenameFrom" not in c["Profiles"] and c["Profiles"]["Last"] == "Main Account"
    assert P.choose(c, None) == ("Main Account", " (last used)")
    assert (data / "server" / "MainAccount" / "devices.json").exists()
    assert P.apply_pending(cfg, data) == ""


def test_delete_takes_the_paired_devices(cfg, tmp_path):
    data = tmp_path / "data"
    d = _paired(data, "EDP1")
    keep = _paired(data, None)
    assert P.delete(cfg, "edp 1", active=None, data_dir=data)[0]
    assert not d.exists() and keep.exists()


def test_settings_editors_find_a_quoted_profile(cfg):
    from core.config import edit_config_keys, load_setting
    assert P.create(cfg, "Merrick Calbruin", None)[0]
    edit_config_keys(cfg, {("Merrick Calbruin", "UI"): {"Theme": "x"}})
    edit_config_keys(cfg, {("Merrick Calbruin", "UI"): {"Theme": "y"}})
    c = _load(cfg)
    assert c["Merrick Calbruin"]["UI"] == {"Theme": "y"}
    assert load_setting(c, "Merrick Calbruin", "UI", {"Theme": "d"})["Theme"] == "y"


def test_gui_rename(cfg, monkeypatch, tmp_path):
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication, QInputDialog
    from gui.profiles_dialog import ProfilesDialog
    QApplication.instance() or QApplication([])
    dlg = ProfilesDialog(_core(cfg, "EDP1"))
    monkeypatch.setattr(dlg, "_data_dir", lambda: tmp_path)
    dlg._list.setCurrentRow(2)
    assert dlg._chosen() == "Merrick" and dlg._buttons["rename"].isEnabled()
    monkeypatch.setattr(QInputDialog, "getText", lambda *a, **k: ("Merrick  Calbruin", True))
    dlg._rename()
    assert P.names(_load(cfg)) == ["EDP1", "Merrick Calbruin"]
    assert dlg._chosen() == "Merrick Calbruin"
    dlg._list.setCurrentRow(0)
    assert not dlg._buttons["rename"].isEnabled()


def test_tui_rename(cfg, tmp_path):
    import asyncio
    pytest.importorskip("textual")
    from textual.app import App
    from textual.widgets import Button, Input
    from tui.profiles_modal import ProfilesModal
    from tui.select import Select

    class Host(App):
        def on_mount(self):
            m = ProfilesModal(_core(cfg, "EDP1"))
            m._data_dir = lambda: tmp_path
            self.push_screen(m)

    async def go():
        app = Host()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.2)
            app.screen.query_one("#profiles-pick", Select).value = "Merrick"
            app.screen.query_one("#profiles-name", Input).value = "Alt Commander"
            app.screen.query_one("#profiles-rename", Button).press()
            await pilot.pause(0.2)

    asyncio.run(go())
    assert P.names(_load(cfg)) == ["EDP1", "Alt Commander"]


def test_global_sections_are_never_profiles_even_empty():
    import re
    from pathlib import Path
    root = Path(P.__file__).resolve().parents[1]
    read = set()
    for f in list((root / "core").rglob("*.py")) + list((root / "components").rglob("*.py")):
        src = f.read_text(encoding="utf-8")
        read |= set(re.findall(r'load_setting\(\s*"([A-Za-z]+)"', src))
        read |= set(re.findall(r'SETTINGS_SECTION\s*(?::\s*str)?\s*=\s*"([A-Za-z]+)"', src))
    assert read <= P._globals(), read - P._globals()
    c = {"Colonisation": {}, "Navigation": {}, "EDP1": {}}
    assert P.names(c) == ["EDP1"]

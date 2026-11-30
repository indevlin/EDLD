"""tests/test_rhino_panels.py — Mining when the Rhino deploys, back when it docks."""
from __future__ import annotations

import os
import queue
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

import pytest  # noqa: E402

from components.surface_mining import SurfaceMiningPlugin  # noqa: E402


class _Store:
    def __init__(self):
        self.files = {}

    def read_json(self, purpose=None):
        return dict(self.files.get(purpose, {}))

    def write_json(self, data, purpose=None):
        self.files[purpose] = dict(data)


def _plugin(store=None):
    p = SurfaceMiningPlugin.__new__(SurfaceMiningPlugin)
    p.storage = store or _Store()
    p._log = lambda *_: None
    p._core = SimpleNamespace(gui_queue=queue.Queue())
    return p


def _drain(p):
    out = []
    while not p._core.gui_queue.empty():
        out.append(p._core.gui_queue.get_nowait())
    return out


LIVE = SimpleNamespace(in_preload=False)


def test_prefs_default_off_and_persist():
    store = _Store()
    p = _plugin(store)
    assert p.panel_prefs() == {"auto": False, "return": "command"}
    p.set_panel_prefs(auto=True, ret="helm")
    p.set_panel_prefs(ret="bogus")
    assert store.files["panels"] == {"auto": True, "return": "helm"}
    assert _plugin(store).panel_prefs() == {"auto": True, "return": "helm"}


def test_rhino_out_and_back_when_on():
    p = _plugin()
    p.set_panel_prefs(auto=True, ret="helm")
    p.on_event({"event": "LaunchSRV", "SRVType": "MEV_Rhino"}, LIVE)
    p.on_event({"event": "DockSRV", "SRVType": "mev_rhino"}, LIVE)
    assert _drain(p) == [("panel_switch", ("srv-out", "mining")),
                         ("panel_switch", ("srv-in", "helm"))]


def test_nothing_when_off_another_srv_or_history():
    p = _plugin()
    p.on_event({"event": "LaunchSRV", "SRVType": "mev_rhino"}, LIVE)
    p.on_event({"event": "DockSRV", "SRVType": "mev_rhino"}, LIVE)
    p.set_panel_prefs(auto=True)
    p.on_event({"event": "LaunchSRV", "SRVType": "testbuggy"}, LIVE)
    p.on_event({"event": "DockSRV", "SRVType": "testbuggy"}, LIVE)
    pre = SimpleNamespace(in_preload=True)
    p.on_event({"event": "LaunchSRV", "SRVType": "mev_rhino"}, pre)
    p.on_event({"event": "DockSRV", "SRVType": "mev_rhino"}, pre)
    assert _drain(p) == []


def test_edcars_switches_and_hands_back_only_from_mining():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from test_edcars import _window
    w, _ = _window()
    ed = w._edcars
    ed.show_section("command")
    w._on_panel_switch(("srv-out", "mining"))
    assert ed.current_section() == "mining"
    w._on_panel_switch(("srv-in", "helm"))
    assert ed.current_section() == "helm"
    w._on_panel_switch(("srv-out", "mining"))
    ed.show_section("exploration")                 # looked elsewhere on purpose
    w._on_panel_switch(("srv-in", "command"))
    assert ed.current_section() == "exploration"


def test_mining_panel_controls_save_the_choice(tmp_path):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    from gui.blocks.mining import MiningBlock
    QApplication.instance() or QApplication([])
    p = _plugin()
    core = SimpleNamespace(_plugins={"surface_mining": p}, state=SimpleNamespace(),
                           load_setting=lambda s, d, warn=True: dict(d), gui_queue=None)
    b = MiningBlock(core)
    assert not b._auto_panel.isChecked() and not b._return_panel.isEnabled()
    b._auto_panel.setChecked(True)
    b._return_panel.setCurrentIndex(b._return_panel.findData("helm"))
    assert p.panel_prefs() == {"auto": True, "return": "helm"}
    assert b._return_panel.isEnabled()

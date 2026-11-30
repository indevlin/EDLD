"""tests/test_surface_guide.py — guiding to a surface target, from orbit down."""
from __future__ import annotations

import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import core.mining_db as mdb  # noqa: E402
from components.surface_mining import SurfaceMiningPlugin  # noqa: E402
from core import panel_actions, surface_nav as nav  # noqa: E402
from core.overlay_panels import PanelContext  # noqa: E402
from core.surface_survey import POSITIONS, Position  # noqa: E402
from core.windows import mining as W  # noqa: E402
from core.windows import surface as SW  # noqa: E402


import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _no_positions_left_behind():
    yield
    POSITIONS.clear()

SYS, BODY, R = 1234, 7, 1_500_000.0


def _pos(lat=10.0, lon=20.0, heading=0.0, in_srv=False, altitude=1500.0, body="Col 1 A"):
    return Position(ts=time.time(), latitude=lat, longitude=lon, heading=heading,
                    body_name=body, radius_m=R, in_srv=in_srv, altitude=altitude)


def _plugin(tmp_path):
    p = SurfaceMiningPlugin.__new__(SurfaceMiningPlugin)
    p._db = mdb.MiningDB(tmp_path / "mining.db")
    p._db.upsert_body(SYS, BODY, radius_m=R, body_name="Col 1 A", system_name="Col 1")
    p._log = lambda *_: None
    p._core = SimpleNamespace(load_setting=lambda s, d, warn=True: dict(d), gui_queue=None,
                              _plugins={})
    p._core._plugins["surface_mining"] = p
    p._situation = "rhino"
    from core.coverage import CoverageStore
    p._covers = CoverageStore(tmp_path / "coverage.db")
    p._system_address, p._body_id = SYS, BODY
    p._system_name, p._body_name = "Col 1", "Col 1 A"
    return p


def test_relative_bearing_and_cue():
    assert nav.relative(90, 0) == 90
    assert nav.relative(10, 350) == 20
    assert nav.relative(350, 10) == -20
    assert nav.arrow(5) == "▲"
    assert nav.arrow(-30) == "◀" and nav.arrow(100) == "▶▶" and nav.arrow(170) == "▼"
    assert nav.arrow(None) == ""


def test_reading_states():
    t = nav.Target("deposit", "x", "Monazite", 10.01, 20.0, body_name="Col 1 A")
    assert nav.reading(None, None)["state"] == "no target"
    assert nav.reading(None, t)["state"] == "no position"
    assert nav.reading(_pos(body="Col 1 B"), t)["state"] == "wrong body"
    r = nav.reading(_pos(heading=90.0), t)
    assert r["state"] == "guiding"
    assert 250 < r["distance_m"] < 270          # 0.01° on a 1500 km body
    assert abs(r["bearing"]) < 0.5 and abs(r["relative"] + 90) < 0.5
    assert r["arrow"] == "◀◀" and r["altitude_m"] == 1500.0
    assert nav.reading(_pos(lat=10.0001), t)["state"] == "guiding"
    assert nav.reading(_pos(lat=10.0098), t)["state"] == "arrived"


def test_target_cycle_and_clear(tmp_path):
    p = _plugin(tmp_path)
    POSITIONS.add(_pos())
    near, _ = p._db.record_deposit(SYS, BODY, "monazite", 10.001, 20.0)
    far, _ = p._db.record_deposit(SYS, BODY, "platinum", 10.05, 20.0)
    gone, _ = p._db.record_deposit(SYS, BODY, "tritium", 10.0005, 20.0)
    p._db.mark_depleted(gone)
    assert "monazite" in p.guide_nearest()
    assert p.guide_target().key == near
    p.next_target()
    assert p.guide_target().key == far
    p.next_target()
    assert p.guide_target().key == near
    assert p.clear_target() == "guide cleared" and p.guide_target() is None


def test_compass_guides_from_the_ship(tmp_path):
    p = _plugin(tmp_path)
    dep, _ = p._db.record_deposit(SYS, BODY, "monazite", 10.01, 20.0)
    p._db.record_deposit(SYS, BODY, "platinum", 10.02, 20.0)
    p.set_target(dep)
    ctx = PanelContext(in_ship=True, has_latlong=True, latitude=10.0, longitude=20.0,
                       heading=0.0, body_radius=R, body_name="Col 1 A", altitude=3000.0)
    panel = p.overlay_panel("survey_compass", ctx)
    assert panel.title == "GUIDE"
    assert panel.rows[0][0] == "→ monazite" and "▲" in panel.rows[0][1]
    assert [r[0] for r in panel.rows[1:]] == ["platinum"]


def test_compass_names_the_body_before_there_is_a_position(tmp_path):
    p = _plugin(tmp_path)
    dep, _ = p._db.record_deposit(SYS, BODY, "monazite", 10.01, 20.0)
    p.set_target(dep)
    panel = p.overlay_panel("survey_compass", PanelContext(supercruise=True))
    assert panel.rows == [("→ monazite", "on Col 1 A")]


def test_surface_tab_rows_guide_to_their_deposit(tmp_path):
    p = _plugin(tmp_path)
    POSITIONS.add(_pos(in_srv=True))
    dep, _ = p._db.record_deposit(SYS, BODY, "monazite", 10.001, 20.0)
    tab = SW.surface(p._core)
    cells = [r for r in tab.rows if r[0] == "cells"]
    assert cells and cells[0][4] == f"guide:{dep}"
    acts = {a["id"] for a in panel_actions.actions(p._core, "surface.surface")}
    assert {"guide-nearest", "guide-next", f"guide:{dep}"} <= acts
    res = panel_actions.run(p._core, "surface.surface", f"guide:{dep}")
    assert res["ok"] and p.guide_target().key == dep
    tab = SW.surface(p._core)
    assert any(r[0] == "kv" and r[1] == "Target" for r in tab.rows)
    assert "monazite" in panel_actions.footer(p._core, "surface.surface")


def test_surface_tab_without_the_component():
    tab = SW.surface(SimpleNamespace(_plugins={}))
    assert tab.id == "surface" and tab.rows


def _ui_core(tmp_path):
    p = _plugin(tmp_path)
    POSITIONS.add(_pos(in_srv=True))
    p._db.record_deposit(SYS, BODY, "monazite", 10.001, 20.0)
    p._db.record_deposit(SYS, BODY, "platinum", 10.003, 20.0)
    core = p._core
    core.state = SimpleNamespace()
    return core, p


def test_tui_surface_window_draws_and_guides(tmp_path):
    import asyncio
    import pytest
    pytest.importorskip("textual")
    from textual.app import App
    from tui.blocks.surface import SurfaceBlock
    core, p = _ui_core(tmp_path)

    class Host(App):
        def compose(self):
            yield SurfaceBlock(core)

    async def run():
        app = Host()
        async with app.run_test() as pilot:
            block = app.query_one(SurfaceBlock)
            block.refresh_data()
            await pilot.pause()
            assert len(block.query_one("#surface-scroll").children) > 3
            bar = block.query_one("#surface-bar")
            presses = [w for w in bar.children if getattr(w, "surface_action", None)]
            assert [w.surface_action for w in presses][:3] == ["mode-next", "guide-nearest",
                                                               "guide-next"]
            block.row_action("guide-nearest")
            await pilot.pause()
            assert p.guide_target() is not None

    asyncio.run(run())


def test_gui_surface_window_draws_and_guides(tmp_path):
    import os
    import pytest
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    from gui.blocks.surface import SurfaceBlock
    QApplication.instance() or QApplication([])
    core, p = _ui_core(tmp_path)
    block = SurfaceBlock(core)
    block.show()
    block.refresh_data()
    assert [b.text() for b in block._buttons][:2] == ["Guide nearest", "Next target"]
    assert block._mode.currentData() == "mining"
    block._buttons[0].click()
    assert p.guide_target() is not None
    assert "guiding" in block._msg.text()

"""tests/test_surface_map.py — the map primitive, covered ground, and the Surface map."""
from __future__ import annotations

import math
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import core.mining_db as mdb  # noqa: E402
from components.surface_mining import SurfaceMiningPlugin  # noqa: E402
from core import coverage as C, map_scene as M, overlay_panels as op, surface_map as SM  # noqa: E402
from core.surface_survey import POSITIONS, Position  # noqa: E402
from core.windows import R, wire_rows  # noqa: E402
from core.windows import mining as W  # noqa: E402


import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _no_positions_left_behind():
    yield
    POSITIONS.clear()

RADIUS = 900_000.0
LAT0, LON0 = -12.0, 101.0
SYS, BODY = 77, 4


def _pos(lat=LAT0, lon=LON0, in_srv=True, heading=45.0, altitude=0.0):
    return Position(ts=time.time(), latitude=lat, longitude=lon, heading=heading,
                    body_name="Body Q", radius_m=RADIUS, in_srv=in_srv, altitude=altitude)


def _north(m):
    return LAT0 + math.degrees(m / RADIUS)


# ── Scene format ──────────────────────────────────────────────────────────────

def test_rle_round_trip():
    row = [0, 0, 1, 1, 1, 0, 1]
    assert M.rle_row(row) == [2, 3, 1, 1]
    assert M.unrle_row(M.rle_row(row), 7) == row
    assert M.rle_row([1, 1]) == [0, 2]
    cover = {"rle": [[1, 2], [0, 1, 2]], "cols": 3}
    assert sorted(M.covered_cells(cover)) == [(0, 1), (1, 0), (2, 0)]


def test_grid_and_codes():
    assert M.grid_for(6000) == 2000 and M.grid_for(150) == 50
    taken = {}
    assert M.commodity_code("Monazite", taken) == "MO"
    assert M.commodity_code("Musgravite", taken) == "MU"
    assert M.commodity_code("Low Temp. Diamonds", taken) == "LT"
    assert M.commodity_code("Monazite", taken) == "MO"


def test_map_row_reaches_the_wire():
    sc = M.scene(1000, shapes=[M.dot(10, 20, "good", "MO")], caption="cap")
    rows = wire_rows([R.map(sc)])
    assert rows == [{"label": "cap", "value": "", "kind": "map", "scene": sc}]


# ── Coverage ──────────────────────────────────────────────────────────────────

def test_stamp_paints_a_disc_of_scanner_range():
    m = C.CoverageMap(SYS, BODY, "Body Q", RADIUS, (LAT0, LON0))
    assert m.stamp(LAT0, LON0)
    area = m.covered_m2()
    assert abs(area - math.pi * C.SCAN_RADIUS_M ** 2) / area < 0.03
    assert m.covered(_north(1900), LON0) and not m.covered(_north(2200), LON0)
    assert not m.stamp(_north(100), LON0)                  # under STAMP_M
    assert m.stamp(_north(300), LON0)


def test_crop_is_centred_and_north_up():
    m = C.CoverageMap(SYS, BODY, "Body Q", RADIUS, (LAT0, LON0))
    m.stamp(_north(4000), LON0)
    cov = m.crop(0, 0, 6000, 500)
    assert cov["cols"] == cov["rows"] == 24
    cells = set(M.covered_cells(cov))
    assert (12, 2) in cells and (12, 21) not in cells        # north is row 0


def test_store_round_trip_and_reach(tmp_path):
    store = C.CoverageStore(tmp_path / "coverage.db")
    m = C.CoverageMap(SYS, BODY, "Body Q", RADIUS, (LAT0, LON0))
    m.stamp(LAT0, LON0)
    m.centre = (LAT0, LON0)
    m.border_m = 7000.0
    store.save(m)
    back = store.near(SYS, BODY, _north(3000), LON0)
    assert back is not None and back.id == m.id
    assert back.cells == m.cells and back.centre == (LAT0, LON0) and back.border_m == 7000.0
    assert store.near(SYS, BODY, _north(20_000), LON0) is None
    assert store.counts() == {"maps": 1, "bodies": 1}


def test_sweep_radii():
    assert C.sweep_radii() == [2000.0, 5500.0]
    radii = C.sweep_radii(12_000)
    assert radii[0] == 2000.0 and radii[-1] + C.SCAN_RADIUS_M >= 12_000
    assert radii[-2] + C.SCAN_RADIUS_M < 12_000


# ── The Surface map ───────────────────────────────────────────────────────────

def test_build_draws_what_is_there():
    from core import rig_plan, surface_nav as nav
    cov = C.CoverageMap(SYS, BODY, "Body Q", RADIUS, (LAT0, LON0))
    cov.stamp(LAT0, LON0)
    cov.centre = (LAT0, LON0)
    run = rig_plan.RigRun("Body Q", RADIUS, [(_north(40), LON0), (_north(120), LON0)])
    run.mark(_north(40), LON0)
    t = nav.Target("deposit", "d1", "Monazite", _north(500), LON0, body_name="Body Q")
    deps = [{"deposit_id": "d1", "latitude": _north(500), "longitude": LON0,
             "commodity_display": "Monazite"}]
    sc = SM.build(_pos(), zoom=4.0, cover=cov, deposits=deps, target=t, run=run)
    kinds = [s["t"] for s in sc["shapes"]]
    assert "band" in kinds and "dot" in kinds and "line" in kinds and "ring" in kinds
    mo = [s for s in sc["shapes"] if s["t"] == "dot" and s["label"] == "MO"][0]
    assert mo["tone"] == "accent" and abs(mo["y"] - 500) < 1 and abs(mo["x"]) < 1
    assert sc["half"] == 1500 and sc["self"]["heading"] == 45.0 and "cover" in sc
    ship = SM.build(_pos(in_srv=False), mode="ship")
    assert any(s["t"] == "ring" and s["r"] == C.SCAN_RADIUS_M and s["dash"]
               for s in ship["shapes"])


def _plugin(tmp_path):
    p = SurfaceMiningPlugin.__new__(SurfaceMiningPlugin)
    p._db = mdb.MiningDB(tmp_path / "mining.db")
    p._db.upsert_body(SYS, BODY, radius_m=RADIUS, body_name="Body Q", system_name="Sys")
    p._log = lambda *_: None
    p._core = SimpleNamespace(load_setting=lambda s, d, warn=True: dict(d), gui_queue=None,
                              _plugins={}, state=SimpleNamespace(on_foot=False))
    p._core._plugins["surface_mining"] = p
    p._system_address, p._body_id = SYS, BODY
    p._system_name, p._body_name = "Sys", "Body Q"
    p._covers = C.CoverageStore(tmp_path / "coverage.db")
    return p


def test_driving_paints_and_saves(tmp_path):
    p = _plugin(tmp_path)
    for k in range(6):
        POSITIONS.add(_pos(lat=_north(k * 250)))
        p._cover_tick()
    assert p._cover.covered(_north(1000), LON0)
    POSITIONS.add(_pos(lat=_north(1250), in_srv=False))
    p._cover_tick()                                        # leaving the SRV saves
    assert p._covers.near(SYS, BODY, LAT0, LON0) is not None
    assert "centre set" in p.set_map_centre()
    POSITIONS.add(_pos(lat=_north(6000), in_srv=False))
    assert "border 4.8 km" in p.set_map_border()
    assert "Set border" in [a["label"] for a in p.surface_actions()]
    assert p.map_zoom() == "map 6 km across"
    tab = W.surface(p._core)
    maps = [r for r in tab.rows if r[0] == "map"]
    assert len(maps) == 1 and maps[0][1]["half"] == 3000


def test_overlay_map_panel_and_layout(tmp_path):
    p = _plugin(tmp_path)
    POSITIONS.add(_pos())
    p._cover_tick()
    ctx = op.PanelContext(in_srv=True, has_latlong=True, latitude=LAT0, longitude=LON0,
                          heading=45.0, body_radius=RADIUS, body_name="Body Q")
    panel = p.overlay_panel("survey_map", ctx)
    assert panel.scene and panel.scene_px == 240 and panel.height > 240
    els, heights = op.layout([op.PanelPlacement("survey_map", "dock-right", "on", 1)],
                             {"survey_map": panel}, width=260, window="dock-right")
    mp = [e for e in els if e["type"] == "map"]
    assert len(mp) == 1 and mp[0]["size"] == 240 and heights["survey_map"] == panel.height
    # High in the ship over unmapped ground: nothing.
    POSITIONS.add(Position(ts=time.time(), latitude=_north(40_000), longitude=LON0,
                           heading=0.0, body_name="Body Q", radius_m=RADIUS, in_srv=False,
                           altitude=500.0))
    assert p.overlay_panel("survey_map", ctx) is None


# ── Renderers ─────────────────────────────────────────────────────────────────

def _sample_scene():
    cov = C.CoverageMap(SYS, BODY, "Body Q", RADIUS, (LAT0, LON0))
    cov.stamp(LAT0, LON0)
    return SM.build(_pos(), cover=cov, deposits=[
        {"deposit_id": "d", "latitude": _north(1000), "longitude": LON0,
         "commodity_display": "Platinum"}])


def test_terminal_braille():
    from tui.map_view import render_text
    text = render_text(_sample_scene(), 40, 20)
    lines = text.plain.split("\n")
    assert len(lines) == 21 and all(len(x) == 40 for x in lines[:20])
    assert "PL" in text.plain and "↗" in text.plain
    assert any(0x2800 < ord(ch) <= 0x28FF for ch in text.plain)


def test_desktop_and_overlay_paint():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    import pytest
    pytest.importorskip("PySide6")
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtWidgets import QApplication
    from core.palette import rgb
    from gui.map_paint import ink_from_palette, paint_scene
    QApplication.instance() or QApplication([])
    img = QImage(200, 200, QImage.Format_ARGB32)
    img.fill(0)
    p = QPainter(img)
    paint_scene(p, QRectF(0, 0, 200, 200), _sample_scene(), ink_from_palette(rgb("default")))
    p.end()
    assert img.pixel(100, 100) != 0 and img.pixel(5, 5) != 0

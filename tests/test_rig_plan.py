"""tests/test_rig_plan.py — tracing a deposit's edge, planning and placing rigs."""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import core.mining_db as mdb  # noqa: E402
from components.surface_mining import SurfaceMiningPlugin  # noqa: E402
from core import panel_actions, rig_plan as rp  # noqa: E402
from core.geo import surface_distance  # noqa: E402
from core.overlay_panels import PanelContext  # noqa: E402
from core.surface_survey import POSITIONS, Position  # noqa: E402
from core.windows import mining as W  # noqa: E402
from core.windows import surface as SW  # noqa: E402


import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _no_positions_left_behind():
    yield
    POSITIONS.clear()

R = 800_000.0
LAT0, LON0 = 5.0, 40.0
SYS, BODY = 99, 3


def _circle(radius_m, n=72, cx=0.0, cy=0.0):
    return [(cx + radius_m * math.cos(2 * math.pi * k / n),
             cy + radius_m * math.sin(2 * math.pi * k / n)) for k in range(n)]


def _lap_ll(radius_m, n=90):
    _, to_ll = rp.local_frame(LAT0, LON0, R)
    pts = _circle(radius_m, n) + [_circle(radius_m, n)[0]]
    return [to_ll(x, y) for x, y in pts]


def test_area_and_inside():
    sq = [(0, 0), (100, 0), (100, 50), (0, 50)]
    assert rp.area(sq) == 5000
    assert rp.area(list(reversed(sq))) == 5000
    assert rp.inside(sq, 50, 25) and not rp.inside(sq, 150, 25)
    assert abs(rp.edge_distance(sq, 50, 25) - 25) < 1e-9


def test_frame_round_trip():
    to_xy, to_ll = rp.local_frame(LAT0, LON0, R)
    lat, lon = to_ll(*to_xy(5.01, 40.02))
    assert abs(lat - 5.01) < 1e-9 and abs(lon - 40.02) < 1e-9
    x, y = to_xy(5.0, 40.0 + math.degrees(100 / (R * math.cos(math.radians(LAT0)))))
    assert abs(x - 100) < 1e-6 and abs(y) < 1e-9


def test_plan_keeps_rigs_apart_and_inside():
    poly = _circle(150)
    t0 = time.monotonic()
    spots = rp.plan(poly)
    assert time.monotonic() - t0 < 5.0
    # Discs of 40 m round each spot inside one of 190 m: at most 19 fit.
    assert 10 <= len(spots) <= 19
    for i, a in enumerate(spots):
        assert rp.inside(poly, *a)
        for b in spots[i + 1:]:
            assert math.hypot(a[0] - b[0], a[1] - b[1]) >= rp.RIG_SPACING_M - 1e-6


def test_plan_orders_by_driving_distance():
    spots = rp.order([(0, 0), (500, 0), (100, 0), (300, 0)], (-10, 0))
    assert spots == [(0, 0), (100, 0), (300, 0), (500, 0)]


def test_a_sliver_still_takes_one_rig():
    assert len(rp.plan([(0, 0), (60, 0), (60, 4), (0, 4)])) == 1


def test_simplify_drops_points_on_a_line():
    pts = [(float(x), 0.0) for x in range(0, 101, 5)]
    assert rp.simplify(pts) == [(0.0, 0.0), (100.0, 0.0)]


def test_trace_closes_itself_back_at_the_start():
    tr = rp.Trace("Body A", R)
    lap = _lap_ll(120)
    for lat, lon in lap[:-10]:
        tr.add(lat, lon, "Body A")
    assert not tr.closed
    for lat, lon in lap[-10:]:
        tr.add(lat, lon, "Body A")
    assert tr.closed
    assert abs(tr.area() - math.pi * 120 ** 2) / (math.pi * 120 ** 2) < 0.02
    assert not tr.add(5.1, 40.1, "Body A")                 # closed laps stay closed
    spots = tr.plan()
    assert len(spots) >= 4
    for lat, lon in spots:
        assert surface_distance(lat, lon, LAT0, LON0, R) < 120


def test_trace_refuses_another_body_and_drift():
    tr = rp.Trace("Body A", R)
    assert tr.add(LAT0, LON0, "Body A")
    assert not tr.add(LAT0 + 1e-6, LON0, "Body A")           # 1.4 cm
    assert not tr.add(LAT0 + 0.01, LON0, "Body B")


def test_spacing_state():
    assert rp.spacing_state(None) == ""
    assert rp.spacing_state(81) == "clear"
    assert rp.spacing_state(77) == "tight"
    assert rp.spacing_state(40) == "too close"


def test_run_places_a_rig_on_a_still_stop_near_the_spot():
    run = rp.RigRun("Body A", R, [(LAT0, LON0), (LAT0 + 0.0002, LON0)])
    t = 1000.0
    # Driving past does not place it.
    for k in range(10):
        assert not run.update(LAT0 - 0.0005 + k * 0.0001, LON0, t + k * 0.5)
    t += 10
    # Stopped 5 m from the spot for three seconds does.
    near = LAT0 + 5 / R * 180 / math.pi
    placed = [run.update(near, LON0, t + k * 0.5) for k in range(8)]
    assert placed.count(True) == 1 and run.index == 1 and len(run.placed) == 1
    # Staying put does not place the next one too.
    assert not any(run.update(near, LON0, t + 5 + k * 0.5) for k in range(8))
    assert run.nearest_placed(near, LON0) < 1


def _plugin(tmp_path):
    p = SurfaceMiningPlugin.__new__(SurfaceMiningPlugin)
    p._db = mdb.MiningDB(tmp_path / "mining.db")
    p._db.upsert_body(SYS, BODY, radius_m=R, body_name="Body A", system_name="Sys")
    p._log = lambda *_: None
    p._core = SimpleNamespace(load_setting=lambda s, d, warn=True: dict(d), gui_queue=None,
                              _plugins={})
    p._core._plugins["surface_mining"] = p
    p._situation = "rhino"
    from core.coverage import CoverageStore
    p._covers = CoverageStore(tmp_path / "coverage.db")
    p._system_address, p._body_id = SYS, BODY
    p._system_name, p._body_name = "Sys", "Body A"
    return p


def _drive(lat, lon, heading=0.0):
    POSITIONS.add(Position(ts=time.time(), latitude=lat, longitude=lon, heading=heading,
                           body_name="Body A", radius_m=R, in_srv=True, altitude=0.0))


def test_plugin_trace_plan_fill_and_guide(tmp_path):
    p = _plugin(tmp_path)
    dep, _ = p._db.record_deposit(SYS, BODY, "monazite", LAT0, LON0)
    lap = _lap_ll(110)
    _drive(*lap[0])
    assert "tracing" in panel_actions.run(p._core, "surface.surface", "rig-trace")["message"]
    ids = [a["id"] for a in panel_actions.actions(p._core, "surface.surface")]
    assert "rig-finish" in ids and "rig-trace" not in ids
    for lat, lon in lap[1:]:
        _drive(lat, lon)
        p._rig_tick()
    v = p.rig_view()
    assert v["state"] == "placing" and v["planned"] >= 4
    assert p._db.deposit(dep)["rigs"] == v["planned"]          # filled, it was blank
    t = p.guide_target()
    assert t.key == "rig:0" and t.label == f"Rig 1 of {v['planned']}"
    assert "room for about" in p._rig_msg
    tab = SW.surface(p._core)
    labels = [r[1] for r in tab.rows if r[0] == "kv"]
    assert "Planned" in labels and "Placed" in labels
    # Next rig moves the guide on.
    panel_actions.run(p._core, "surface.surface", "rig-skip")
    assert p.guide_target().key == "rig:1"


def test_fill_leaves_a_recorded_rig_count(tmp_path):
    p = _plugin(tmp_path)
    dep, _ = p._db.record_deposit(SYS, BODY, "monazite", LAT0, LON0, rigs=3)
    _drive(*_lap_ll(110)[0])
    p.start_trace()
    for lat, lon in _lap_ll(110)[1:]:
        _drive(lat, lon)
        p._rig_tick()
    assert p._db.deposit(dep)["rigs"] == 3


def test_manual_rig_and_spacing_panel(tmp_path):
    p = _plugin(tmp_path)
    _drive(LAT0, LON0)
    assert "rig 1 placed" in p.mark_rig()
    off = LAT0 + 60 / R * 180 / math.pi
    _drive(off, LON0)
    ctx = PanelContext(in_srv=True, has_latlong=True, latitude=off, longitude=LON0,
                       heading=0.0, body_radius=R, body_name="Body A")
    panel = p.overlay_panel("rig_guide", ctx)
    assert panel.rows[-1][0] == "SPACING" and "too close" in panel.rows[-1][1]
    assert p.overlay_panel("rig_guide", PanelContext()) is None
    assert p.clear_rigs() == "rigs cleared" and p.rig_view()["state"] == ""

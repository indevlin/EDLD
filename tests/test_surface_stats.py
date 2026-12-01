"""tests/test_surface_stats.py — one-stop groups, refill, tons and grounds."""
from __future__ import annotations

import math
import sys
import time
from datetime import date
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pytest  # noqa: E402

import core.mining_db as mdb  # noqa: E402
from components.surface_mining import SurfaceMiningPlugin  # noqa: E402
from core import panel_actions, surface_stats as S  # noqa: E402
from core.surface_survey import POSITIONS, Position  # noqa: E402
from core.windows import mining as W  # noqa: E402
from core.windows import surface as SW  # noqa: E402
from core.windows import wire  # noqa: E402

R = 1_000_000.0
LAT0, LON0 = 3.0, 3.0
SYS, BODY = 55, 9


@pytest.fixture(autouse=True)
def _no_positions_left_behind():
    yield
    POSITIONS.clear()


def _north(m):
    return LAT0 + math.degrees(m / R)


def _dep(i, m, rigs=None, depleted=False):
    return {"deposit_id": f"d{i}", "latitude": _north(m), "longitude": LON0,
            "rigs": rigs, "depleted": depleted}


def test_groups_take_the_richest_first():
    deps = [_dep(1, 0, 3), _dep(2, 600, 2), _dep(3, 900, 1),        # 6 within 1250
            _dep(4, 8000, 4), _dep(5, 8400, 2),                      # 6 more, far off
            _dep(6, 20000, 1)]
    gs = S.groups(deps, R)
    assert [g["rigs"] for g in gs] == [6, 6]
    assert set(gs[0]["members"]) in ({"d1", "d2", "d3"}, {"d4", "d5"})
    assert all(g["spread_m"] <= S.GROUP_RADIUS_M for g in gs)


def test_groups_fall_back_to_four_and_skip_the_worked_out():
    deps = [_dep(1, 0, 2), _dep(2, 500, 2), _dep(3, 700, 5, depleted=True)]
    gs = S.groups(deps, R)
    assert len(gs) == 1 and gs[0]["rigs"] == 4
    assert S.groups([_dep(1, 0, 1), _dep(2, 400, 1)], R) == []


def test_refill_states():
    d = date(2026, 11, 1)
    assert S.refill_state("", d) == ""
    assert S.refill_state("2026-10-25", d) == "empty"
    assert S.refill_state("2026-10-10", d) == "may be back"
    assert S.refill_state("2026-09-01", d) == ""
    assert S.may_be_back_on("2026-10-25T08:00:00Z") == "2026-11-08"


def test_tons_left_from_field_figures_and_own_ones():
    assert S.tons_left(4, "High", 100) == (340, 600, "field")
    assert S.tons_left(None, "High", 0) is None and S.tons_left(4, "", 0) is None
    measured = S.measured_per_rig([
        {"complete": True, "rigs": 4, "density": "High", "tons": 560},
        {"complete": True, "rigs": 2, "density": "High", "tons": 300},
        {"complete": False, "rigs": 4, "density": "High", "tons": 10}])
    assert measured == {"High": {"per_rig": 145.0, "cycles": 2}}
    lo, hi, src = S.tons_left(4, "High", 0, measured)
    assert src == "measured" and lo == round(4 * 145 * 0.85) and hi == round(4 * 145 * 1.15)


def test_ground_classes():
    assert S.ground("Metal rich body") == "metal-rich"
    assert S.ground("High metal content body", "minor metallic magma volcanism") == "high-metal"
    assert S.ground("Rocky body", "") == "rocky"
    assert S.ground("Rocky body", "major silicate vapour geysers volcanism") == \
        "rocky:silicate geysers"
    assert S.ground("Rocky body", "minor metallic magma volcanism") == "rocky:metallic magma"
    assert S.ground("Rocky body", "water geysers volcanism") == "rocky:other"
    assert S.ground("Rocky ice body") == "rocky-ice" and S.ground("Icy body") == "icy"
    assert S.ground("Gas giant with water based life") == ""


def test_ground_odds_share_of_bodies():
    rows = [{"planet_class": "Rocky body", "volcanism": "", "system_address": 1, "body_id": b,
             "commodity": c, "commodity_display": c.title()}
            for b, c in ((1, "monazite"), (1, "monazite"), (2, "monazite"), (2, "bauxite"),
                         (3, "bauxite"), (4, "platinum"))]
    odds = S.ground_odds(rows)["rocky"]
    assert odds["bodies"] == 4 and odds["sites"] == 6
    assert odds["commodities"][0][:3] == ("monazite", "Monazite", 3)
    assert odds["commodities"][0][3] == 0.5


# ── The store and the component ───────────────────────────────────────────────

def test_cycles_split_at_each_depletion(tmp_path):
    db = mdb.MiningDB(tmp_path / "m.db")
    db.upsert_body(SYS, BODY, radius_m=R)
    did, _ = db.record_deposit(SYS, BODY, "monazite", LAT0, LON0, amount="High",
                               density_observed="High", rigs=4)
    db.record_refines(did, 300, "2026-10-01T10:00:00Z")
    db.record_refines(did, 260, "2026-10-01T11:00:00Z")
    db.annotate_deposit(did, depleted_on="2026-10-02")
    db.record_refines(did, 40, "2026-11-20T10:00:00Z")
    cyc = db.cycles(did)
    assert [(c["tons"], c["complete"]) for c in cyc] == [(560, True), (40, False)]
    assert db.tons_since(did, "2026-10-02T00:00:00Z") == 40
    assert S.measured_per_rig(cyc) == {"High": {"per_rig": 140.0, "cycles": 1}}
    db.delete_deposit(did)
    assert db.cycles() == []


def _plugin(tmp_path):
    p = SurfaceMiningPlugin.__new__(SurfaceMiningPlugin)
    p._db = mdb.MiningDB(tmp_path / "mining.db")
    p._db.upsert_body(SYS, BODY, radius_m=R, body_name="Body Z", system_name="Sys",
                      planet_class="Rocky body", volcanism="minor metallic magma volcanism")
    p._log = lambda *_: None
    p._core = SimpleNamespace(load_setting=lambda s, d, warn=True: dict(d), gui_queue=None,
                              _plugins={}, state=SimpleNamespace(on_foot=False))
    p._core._plugins["surface_mining"] = p
    p._situation = "rhino"
    p._system_address, p._body_id = SYS, BODY
    p._system_name, p._body_name = "Sys", "Body Z"
    from core.coverage import CoverageStore
    p._covers = CoverageStore(tmp_path / "coverage.db")
    return p


def test_surface_tab_shows_tons_groups_and_ground(tmp_path):
    p = _plugin(tmp_path)
    POSITIONS.add(Position(ts=time.time(), latitude=LAT0, longitude=LON0, heading=0.0,
                           body_name="Body Z", radius_m=R, in_srv=True, altitude=0.0))
    a, _ = p._db.record_deposit(SYS, BODY, "monazite", _north(200), LON0, rigs=3,
                                density_observed="Medium", amount="High")
    p._db.record_deposit(SYS, BODY, "alexandrite", _north(700), LON0, rigs=2)
    p._db.record_refines(a, 120)
    tab = SW.surface(p._core)
    cells = {r[1]: r[2] for r in tab.rows if r[0] == "cells"}
    mined, left = cells["monazite"][5], cells["monazite"][6]
    assert mined == "120 t" and left == f"{3 * 220 - 120:,}–{3 * 350 - 120:,} t"
    groups = [r for r in tab.rows if r[0] == "kv" and r[1] == "Group 1"]
    assert groups and groups[0][2].startswith("5 rigs, 2 deposits") and groups[0][4] == "group:0"
    assert any(r[0] == "text" and r[1].startswith("Rocky body, metallic magma") for r in tab.rows)
    res = panel_actions.run(p._core, "surface.surface", "group:0")
    assert res["ok"] and p.guide_target().key == "group:0"
    sc = p.map_scene()
    assert any(s["t"] == "dot" and s["label"] == "G1" for s in sc["shapes"])


def test_grounds_tab_and_wire(tmp_path):
    p = _plugin(tmp_path)
    p._db.record_deposit(SYS, BODY, "monazite", _north(200), LON0)
    tab = W.grounds(p._core)
    labels = [r[1] for r in tab.rows]
    assert "This body" in labels and "Rocky body, metallic magma" in labels
    assert "High density" in labels
    ids = [x["id"] for x in wire.panels(p._core) if x["group"] in ("mining", "surface")]
    assert ids == ["surface.surface", "mining.hotspots", "mining.sites", "mining.grounds"]


def test_refines_are_logged_on_flush(tmp_path):
    p = _plugin(tmp_path)
    p._lock = __import__("threading").RLock()
    p._pending = {"k": {"system_address": SYS, "body_id": BODY, "commodity": "monazite",
                        "display": "Monazite", "lat": LAT0, "lon": LON0, "radius_m": R,
                        "count": 7, "first": 0.0, "last": 0.0}}
    p._reporter, p._mark_as_test = "", False
    p._new_this_session = p._confirmed_this_session = 0
    p._flush_pending(force=True)
    dep = p._db.deposits_on(SYS, BODY)[0]
    assert p._db.tons_since(dep["deposit_id"]) == 7


def test_grounds_tab_draws_on_desktop_and_terminal(tmp_path):
    import asyncio
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    pytest.importorskip("textual")
    from PySide6.QtWidgets import QApplication
    from textual.app import App
    from textual.widgets import TabbedContent
    from gui.blocks.mining import MiningBlock as GuiMining
    from tui.blocks.mining import MiningBlock as TuiMining
    p = _plugin(tmp_path)
    p._db.record_deposit(SYS, BODY, "monazite", _north(200), LON0)
    QApplication.instance() or QApplication([])
    g = GuiMining(p._core)
    g.show()
    g._tabs.setCurrentWidget(g.grounds)
    g.refresh_data()
    assert g._grounds_rows and g._tabs.tabText(2) == "Grounds"

    class Host(App):
        def compose(self):
            yield TuiMining(p._core)

    async def run():
        app = Host()
        async with app.run_test(size=(140, 40)) as pilot:
            b = app.query_one(TuiMining)
            app.query_one("#mining-tabs", TabbedContent).active = "mining-tab-grounds"
            await pilot.pause()
            b.refresh_data()
            await pilot.pause()
            assert len(b.query_one("#grounds-scroll").children) > 3

    asyncio.run(run())


def test_tables_hold_their_widths_and_alignment():
    from core.windows import R, cells_text, iter_render, table_text, wire_rows
    rows = [R.table("X", (("A", 4), ("B", 6, "l"))), R.cells("x", ["1", "ab"])]
    kinds = list(iter_render(rows))
    assert kinds[1][2] == [4, -6]
    assert cells_text([4, -6], ["1", "ab"]) == "   1 | ab    "
    assert table_text([("A", 4), ("B", 6, "l")]) == "   A   B     "
    wired = wire_rows(rows)
    assert wired[0]["align"] == ["r", "l"] and wired[1]["align"] == ["r", "l"]
    assert "align" not in wire_rows([R.table("X", (("A", 4),)), R.cells("x", ["1"])])[1]
    assert SW._turn(-5) == "▲    5°" and SW._turn(100) == "▶▶ 100°" and SW._turn(-40) == "◀   40°"


def test_surface_columns_do_not_move_as_values_change(tmp_path):
    p = _plugin(tmp_path)
    p._db.record_deposit(SYS, BODY, "monazite", _north(200), LON0)

    def head(at):
        POSITIONS.add(Position(ts=time.time(), latitude=at, longitude=LON0, heading=0.0,
                               body_name="Body Z", radius_m=R, in_srv=True, altitude=0.0))
        return [r for r in SW.surface(p._core).rows if r[0] == "table"][0][2]

    near, far = head(LAT0), head(_north(-9000))
    assert near == far
    assert [c[1] for c in near] == [c[1] for c in SW.SURFACE_COLUMNS]

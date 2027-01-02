"""
Carrier routes are each carrier's own, kept apart from the route the
commander flies: stored until cleared, replaced, or the carrier arrives at the
end. The squadron carrier's tab is offered only once its CarrierStats has
been read. The Route tab plots to where a carrier is or is going, trying
every way Spansh plots and keeping the quickest.
"""
from __future__ import annotations

import time
import types

import pytest

from core import best_route as BR
from core import carrier_routes as CR
from core import plot_tools, tooltab
from tests.test_route_follower import FakeCore, FakeState, FakeStorage, plugin  # noqa: F401

JUMPS = [{"name": "Sol", "distance": 0, "fuel_used": 0, "fuel_in_tank": 900,
          "distance_to_destination": 990},
         {"name": "Mid", "distance": 495, "fuel_used": 60, "fuel_in_tank": 840},
         {"name": "Far", "distance": 495, "fuel_used": 60, "fuel_in_tank": 780}]
FLEET = {"carrier_id": 111, "name": "VECTURA", "callsign": "V1C-T2A", "system": "Sol",
         "cargo_used": 100, "cargo_total": 25000, "fuel": 900}
SQUAD = {"carrier_id": 222, "name": "TRITIUM", "callsign": "TRI-001", "system": "Achenar",
         "cargo_used": 0, "cargo_total": 60000, "fuel": 500}


class FakeSpansh:
    def __init__(self, answers=None):
        self.calls = []
        self.answers = answers or {}

    def plot_carrier_route(self, src, dst, used, total, fuel):
        self.calls.append(("carrier", src, dst, used, total, fuel))
        return {"jumps": [dict(j) for j in JUMPS]}

    def plot_fsd_route(self, src, dst, rng, neutrons):
        self.calls.append(("fsd", src, dst, neutrons))
        return self.answers.get(("fsd", neutrons), {"_error": "no route"})


def _route(n, dist):
    rows = [{"system": f"S{i}", "x": i, "y": 0, "z": 0, "jumps": 0 if i == 0 else 1}
            for i in range(n + 1)]
    rows[-1]["system"] = "Achenar"
    return {"system_jumps": rows, "total_jumps": n, "distance": dist}


@pytest.fixture
def nav(plugin):  # noqa: F811
    st = plugin.core.state
    st.assets_carrier = dict(FLEET)
    st.assets_squadron_carrier = None
    st.pilot_star_pos = [0, 0, 0]
    sp = FakeSpansh()
    plugin.core._plugins = {"navigation": plugin, "spansh": sp, "assets": types.SimpleNamespace(_pending_jumps={})}
    plugin.core.plugin_call = lambda name, method, *a: getattr(plugin.core._plugins[name], method)(*a)
    return plugin


def _tab(which):
    return next(t for t in plot_tools.tabs() if t.id == f"{which}-carrier")


def test_a_carrier_plot_is_kept_as_the_carriers_not_flown(nav):
    res = tooltab.run(_tab("fleet"), nav.core, {"to": "Far"})
    assert "kept until cleared" in res.status
    assert res.route is None
    assert nav.active_route() == ([], "")                      # the Route tab is untouched
    rec = nav.carrier_routes.get("fleet")
    assert rec["to"] == "Far" and rec["name"] == "VECTURA (V1C-T2A)"
    assert nav.core._plugins["spansh"].calls[0] == ("carrier", "Sol", "Far", 100, 25000, 900)


def test_it_survives_a_restart(nav):
    tooltab.run(_tab("fleet"), nav.core, {"to": "Far"})
    again = CR.CarrierRoutes(nav.storage)
    assert again.get("fleet")["to"] == "Far"


def test_the_tab_shows_where_the_carrier_is_on_it(nav):
    tooltab.run(_tab("fleet"), nav.core, {"to": "Far"})
    nav.core.state.assets_carrier["system"] = "Mid"
    rows = tooltab.standing_rows(_tab("fleet"), nav.core)
    kv = {r[1]: r[2] for r in rows if r[0] == "kv"}
    assert kv["Carrier at"] == "Mid (1 of 2)" and kv["Next jump"] == "Far"
    assert any(r[0] == "kv" and r[1].startswith("► ") and "Mid" in r[1] for r in rows)


def test_arriving_at_the_end_retires_it(nav):
    tooltab.run(_tab("fleet"), nav.core, {"to": "Far"})
    plotted = nav.carrier_routes.get("fleet")["plotted"]
    # an arrival from before the plot does not count
    nav.on_event({"event": "CarrierLocation", "CarrierID": 111, "StarSystem": "Far",
                  "timestamp": "2020-01-01T00:00:00Z"}, nav.core.state)
    assert nav.carrier_routes.get("fleet")
    nav.on_event({"event": "CarrierLocation", "CarrierID": 111, "StarSystem": "Mid",
                  "timestamp": plotted}, nav.core.state)
    assert nav.carrier_routes.get("fleet")
    nav.on_event({"event": "CarrierLocation", "CarrierID": 111, "StarSystem": "Far",
                  "timestamp": plotted}, nav.core.state)
    assert nav.carrier_routes.get("fleet") is None


def test_clear_and_copy_next_are_buttons_while_there_is_a_route(nav):
    tab = _tab("fleet")
    assert tooltab.shown_actions(tab, nav.core) == []
    tooltab.run(tab, nav.core, {"to": "Far"})
    assert [a.id for a in tooltab.buttons(tab, nav.core)] == ["copy-next", "clear"]
    assert tooltab.run(tab, nav.core, {tooltab.ACTION_KEY: "copy-next"}).status == "Copied Mid"
    assert nav.copies[-1] == "Mid"
    assert "cleared" in tooltab.run(tab, nav.core, {tooltab.ACTION_KEY: "clear"}).status
    assert nav.carrier_routes.get("fleet") is None


def test_each_waypoint_copies_its_own_system_wherever_the_carrier_is(nav):
    tab = _tab("fleet")
    tooltab.run(tab, nav.core, {"to": "Far"})
    rows = [r for r in tooltab.standing_rows(tab, nav.core) if len(r) > 4 and r[4]]
    assert [r[4] for r in rows] == ["copy:Sol", "copy:Mid", "copy:Far"]
    assert tooltab.run(tab, nav.core, {tooltab.ACTION_KEY: "copy:Far"}).status == "Copied Far"
    assert nav.copies[-1] == "Far", "two stops ahead of the carrier, at Sol"
    assert tooltab.run(tab, nav.core, {tooltab.ACTION_KEY: "copy:far"}).status == "Copied Far"
    res = tooltab.run(tab, nav.core, {tooltab.ACTION_KEY: "copy:Achenar"})
    assert "not on this route" in res.status and nav.copies[-1] == "Far"
    assert "Not available" in tooltab.run(tab, nav.core, {tooltab.ACTION_KEY: "copy"}).status
    wire = tooltab.describe(tab, nav.core)
    assert ["copy", "Copy"] not in wire["actions"], "not a button"
    acts = [r.get("action") for r in wire["rows"] if r.get("action")]
    assert acts == ["copy:Sol", "copy:Mid", "copy:Far"]
    tooltab.run(tab, nav.core, {tooltab.ACTION_KEY: "clear"})
    assert "Not available" in tooltab.run(tab, nav.core, {tooltab.ACTION_KEY: "copy:Far"}).status


def test_the_squadron_carrier_tab_needs_the_squadron_carrier(nav):
    tab = _tab("squadron")
    assert not tooltab.offered(tab, nav.core)
    nav.core.state.assets_squadron_carrier = dict(SQUAD)
    assert tooltab.offered(tab, nav.core)
    tooltab.run(tab, nav.core, {"to": "Far"})
    assert nav.core._plugins["spansh"].calls[-1][4] == 60000
    assert nav.carrier_routes.get("squadron") and nav.carrier_routes.get("fleet") is None


def test_an_old_carrier_route_leaves_the_route_tab(tmp_path):
    from components.navigation import NavigationPlugin
    p = NavigationPlugin()
    p.storage = FakeStorage()
    p.storage.write_json({"timestamp": "x", "EDLDSource": "carrier",
                          "Route": [{"StarSystem": "Sol"}, {"StarSystem": "Far"}]}, "route")
    p.on_load(FakeCore(tmp_path, FakeState()))
    assert p.active_route() == ([], "")


def test_plot_targets_name_where_each_carrier_is_and_goes(nav):
    st = nav.core.state
    st.pilot_system = "Lave"
    st.assets_squadron_carrier = dict(SQUAD)
    nav.core._plugins["assets"]._pending_jumps["222"] = {"system": "Colonia", "departure": "x"}
    tooltab.run(_tab("fleet"), nav.core, {"to": "Far"})
    got = {t["id"]: t["system"] for t in nav.plot_targets()}
    assert got == {"fleet:at": "Sol", "fleet:end": "Far", "squadron:at": "Achenar",
                   "squadron:jump": "Colonia"}
    st.pilot_system = "Sol"
    assert "fleet:at" not in {t["id"] for t in nav.plot_targets()}    # already there


def test_plotting_to_a_carrier_keeps_the_quickest_route(nav, monkeypatch):
    from core import route_view as RV
    monkeypatch.setattr(RV, "plan_range", lambda state: 50.0)
    st = nav.core.state
    st.pilot_system = "Lave"
    st.assets_squadron_carrier = dict(SQUAD)
    sp = nav.core._plugins["spansh"]
    sp.answers = {("fsd", False): _route(40, 2000), ("fsd", True): _route(28, 2100)}
    nav.set_plot_boosts(True)
    ok, msg = nav.plot_to("squadron:at")
    assert ok and "Achenar" in msg
    for _ in range(100):
        if nav.plotting() is None:
            break
        time.sleep(0.02)
    route, source = nav.active_route()
    assert source == "edld" and route[-1]["StarSystem"] == "Achenar"
    assert nav.plotted_route()["EDLDPlot"]["kind"] == "fsd"
    assert nav.plotted_route()["EDLDPlot"]["neutrons"] is True
    assert "by exact+boosts: 28 jumps" in nav.plot_outcome()


def test_the_route_tab_says_it_is_calculating(nav):
    from core import route_view as RV
    nav._plotting = {"target": "fleet:at", "to": "Sol", "label": "Plot to Carrier"}
    rows = RV.route_rows(RV.route_view(nav.core))
    assert any("Calculating the quickest route to Sol" in r[1] for r in rows if r[0] == "text")


def test_no_way_plots_says_why():
    core = types.SimpleNamespace(_plugins={"spansh": FakeSpansh()})
    out = BR.best(core, "Lave", "Achenar", 50.0, True)
    assert "exact: no route" in out["_error"] and len(out["tried"]) == 2


def test_boosts_off_plots_only_the_exact_route(nav, monkeypatch):
    from core import route_view as RV
    monkeypatch.setattr(RV, "plan_range", lambda state: 50.0)
    nav.core.state.pilot_system = "Lave"
    nav.core.state.assets_squadron_carrier = dict(SQUAD)
    sp = nav.core._plugins["spansh"]
    sp.answers = {("fsd", False): _route(40, 2000), ("fsd", True): _route(28, 2100)}
    assert nav.plot_boosts() is False
    ok, _msg = nav.plot_to("squadron:at")
    assert ok
    for _ in range(100):
        if nav.plotting() is None:
            break
        time.sleep(0.02)
    assert [c[3] for c in sp.calls if c[0] == "fsd"] == [False]
    assert nav.plotted_route()["EDLDPlot"]["neutrons"] is False


# ── Both front ends ───────────────────────────────────────────────────────────

def _ui_core(tmp_path):
    from components.navigation import NavigationPlugin
    from core.state import MonitorState
    st = MonitorState()
    st.in_preload = False
    st.pilot_system, st.pilot_star_pos = "Lave", [0.0, 0.0, 0.0]
    st.assets_carrier = dict(FLEET)
    core = types.SimpleNamespace(state=st, gui_queue=None, journal_dir=tmp_path,
                                 notify_levels={}, load_setting=lambda s, d, warn=False: dict(d))
    nav = NavigationPlugin()
    nav.storage = FakeStorage()
    nav.on_load(core)
    core._plugins = {"navigation": nav, "spansh": FakeSpansh(),
                     "assets": types.SimpleNamespace(_pending_jumps={})}
    core.plugin_call = lambda name, method, *a: getattr(core._plugins[name], method)(*a)
    tooltab.run(_tab("fleet"), core, {"to": "Far"})
    return core


def test_gui_carrier_tabs_and_plot_buttons(tmp_path):
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication, QPushButton
    from gui.blocks.navigation import NavigationBlock
    QApplication.instance() or QApplication([])
    core = _ui_core(tmp_path)
    block = NavigationBlock(core)
    block.refresh_data()
    tabs = block._tabs
    titles = {tabs.tabText(i): tabs.isTabVisible(i) for i in range(tabs.count())}
    assert titles["Fleet Carrier"] is True and titles["Squadron Carrier"] is False
    labels = [b.text() for b in block._plot_btns]
    assert labels == ["Plot to Carrier", "Plot to Carrier's route end"]
    w = block._tool_widgets["fleet-carrier"]
    assert not w["actions"]["clear"].isHidden()
    assert "copy" not in w["actions"], "a row action is not a button"
    from gui.block_base import KVRow
    linked = [r for r in w["results"].findChildren(KVRow) if getattr(r, "_link", None)]
    assert len(linked) == 3 and "[copy]" in linked[2]._link.text()
    ran = []
    block._launch_tool = lambda tid, act="": ran.append((tid, act))
    block.refresh_data()
    linked = [r for r in w["results"].findChildren(KVRow) if getattr(r, "_link", None)]
    linked[2]._link.linkActivated.emit("#")
    assert ran == [("fleet-carrier", "copy:Far")]
    core.state.assets_squadron_carrier = dict(SQUAD)
    block.refresh_data()
    titles = {tabs.tabText(i): tabs.isTabVisible(i) for i in range(tabs.count())}
    assert titles["Squadron Carrier"] is True
    assert "Plot to Squadron Carrier" in [b.text() for b in block._plot_btns]


def test_tui_carrier_tabs_and_plot_buttons(tmp_path):
    import asyncio
    pytest.importorskip("textual")
    from textual.app import App
    from textual.widgets import Button, TabbedContent
    from tui.blocks.navigation import NavigationBlock
    core = _ui_core(tmp_path)

    class Host(App):
        def compose(self):
            yield NavigationBlock(core, id="nav")

    seen = {}

    async def go():
        app = Host()
        async with app.run_test(size=(140, 50)) as pilot:
            block = app.query_one(NavigationBlock)
            block.refresh_data()
            await pilot.pause(0.2)
            seen["plots"] = [str(b.label) for b in app.query("#nav-plot-bar Button")]
            tabs = app.query_one("#nav-tabs", TabbedContent)
            seen["squad"] = tabs.get_tab("nav-tab-tool-squadron-carrier").display
            seen["clear"] = app.query_one("#nav-tool-fleet-carrier-a-clear", Button).display
            seen["copy-button"] = len(app.query("#nav-tool-fleet-carrier-a-copy"))
            from tui.blocks.navigation import ActionKV
            rows = list(app.query(ActionKV))
            seen["rows"] = len(rows)
            ran = []
            block._launch_tool = lambda tid, act="": ran.append((tid, act))
            if rows:
                rows[-1]._run()
            seen["ran"] = ran
            block.refresh_data()                    # unchanged targets: no remount
            await pilot.pause(0.1)
            seen["again"] = len(app.query("#nav-plot-bar Button"))

    asyncio.run(go())
    assert seen["plots"] == ["Plot to Carrier", "Plot to Carrier's route end"]
    assert seen["squad"] is False and seen["clear"] is True and seen["again"] == 2
    assert seen["copy-button"] == 0 and seen["rows"] == 3
    assert seen["ran"] == [("fleet-carrier", "copy:Far")]


def _core_with(answers):
    return types.SimpleNamespace(_plugins={"spansh": FakeSpansh(answers)})


def test_a_boost_that_saves_no_jump_is_not_taken():
    exact = {"system_jumps": [{"system": "Lodhary"}, {"system": "HIP 111473"},
                              {"system": "HIP 110205"}], "distance": 19.2}
    boosted = {"system_jumps": [{"system": "Lodhary", "jumps": 0},
                                {"system": "Pegasi Sector YU-O b6-2", "jumps": 1,
                                 "neutron_star": True},
                                {"system": "HIP 110205", "jumps": 1}],
               "total_jumps": 1, "distance": 18.4}
    got = BR.best(_core_with({("fsd", False): exact, ("fsd", True): boosted}),
                  "Lodhary", "HIP 110205", 15.7, True)
    assert got["chosen"] == "exact"
    assert dict((n, j) for n, j, _w in got["tried"]) == {"exact": 2, "exact+boosts": 2}


def test_a_boosted_route_that_saves_jumps_wins():
    got = BR.best(_core_with({("fsd", False): _route(9, 300.0), ("fsd", True): _route(5, 320.0)}),
                  "Sol", "Achenar", 30.0, True)
    assert got["chosen"] == "exact+boosts"


# ── Copy on every route line ─────────────────────────────────────────────────

def _plot_fsd(nav):
    nav.core._plugins["spansh"].answers[("fsd", False)] = _route(3, 300)
    nav.core.state.pilot_system = "S0"
    tab = next(t for t in plot_tools.tabs() if t.id == "fsd")
    res = tooltab.run(tab, nav.core, {"from": "S0", "to": "Achenar", "range": "40"})
    nav.store_route(*res.route)
    return tab, res


def test_plot_results_copy_their_own_systems(nav):
    tab, res = _plot_fsd(nav)
    acts = [r[4] for r in res.rows if len(r) > 4 and r[4]]
    assert acts == ["copy:S0", "copy:S1", "copy:S2", "copy:Achenar"]
    assert tooltab.run(tab, nav.core, {tooltab.ACTION_KEY: "copy:S2"}).status == "Copied S2"
    assert nav.copies[-1] == "S2"
    assert "not on this route" in tooltab.run(tab, nav.core, {tooltab.ACTION_KEY: "copy:Sol"}).status
    assert ["copy", "Copy"] not in tooltab.describe(tab, nav.core)["actions"]


def test_route_tab_lines_copy_their_system_from_the_desktop_and_a_device(nav):
    from core import panel_actions as PA
    from core import route_view as RV
    _plot_fsd(nav)
    rows = RV.route_rows(RV.route_view(nav.core))
    acts = [r[4] for r in rows if r[0] == "kv" and len(r) > 4 and r[4]]
    assert acts and all(a.startswith("copy:") for a in acts) and "copy:Achenar" in acts
    ids = [a["id"] for a in PA.actions(nav.core, "navigation.route") if a.get("row")]
    assert "copy:Achenar" in ids
    assert PA.run(nav.core, "navigation.route", "copy:Achenar") == {"ok": True, "message": "Copied Achenar"}
    assert nav.copies[-1] == "Achenar"
    assert PA.run(nav.core, "navigation.route", "copy:Sol")["ok"] is False
    from core.windows import _wire_plain
    wired = [r.get("action") for r in _wire_plain(rows) if r.get("action")]
    assert wired == acts


def test_gui_route_tab_lines_have_a_copy_link(tmp_path, monkeypatch):
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    from gui.block_base import KVRow
    from gui.blocks.navigation import NavigationBlock
    QApplication.instance() or QApplication([])
    core = _ui_core(tmp_path)
    nav = core._plugins["navigation"]
    _plot_fsd(nav)
    block = NavigationBlock(core)
    block.refresh_data()
    rows = [r for r in block._route_widgets() if isinstance(r, KVRow) and getattr(r, "_link", None)]
    assert rows and "[copy]" in rows[-1]._link.text()
    from core import clipboard
    copied = []
    monkeypatch.setattr(clipboard, "copy", lambda text: (copied.append(text), (True, ""))[1])
    rows[-1]._link.linkActivated.emit("#")
    assert copied == ["Achenar"]

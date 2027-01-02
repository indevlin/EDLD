"""tests/test_plot_route.py — the Plot tab: the boosts tick remembered, Spansh's
own reasons for a failed plot, and a ship's loadout read from earlier journals.
"""
from __future__ import annotations

import io
import json
import sys
import urllib.error
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import plot_tools, tooltab  # noqa: E402
from tests.test_route_follower import FakeCore, FakeState, FakeStorage  # noqa: E402


def _http(code, body):
    return urllib.error.HTTPError("https://spansh.co.uk/api/results/1", code, "Error", {},
                                  io.BytesIO(body.encode("utf-8")))


# ── Spansh's reasons ─────────────────────────────────────────────────────────

def test_spansh_json_reason_is_the_answer():
    from components.spansh import _http_reason
    reason, failed = _http_reason(_http(500, json.dumps(
        {"error": "Could not find a route within the jump range", "status": "error"})))
    assert reason == "Could not find a route within the jump range" and failed


def test_a_gateway_page_gives_its_title_and_is_tried_again():
    from components.spansh import _http_reason
    reason, failed = _http_reason(_http(502, "<html><head><title>502 Bad Gateway</title>"
                                             "</head><body>nginx</body></html>"))
    assert reason == "502 Bad Gateway" and not failed


def _polling_plugin(monkeypatch, answers):
    import components.spansh as S
    p = S.SpanshPlugin.__new__(S.SpanshPlugin)
    p.core = SimpleNamespace(state=SimpleNamespace(), cfg=SimpleNamespace(config={}))
    p._ROUTE_POLL_INTERVAL_S = 0
    queue = list(answers)

    class Resp(io.BytesIO):
        status = 202

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def urlopen(req, timeout=0):
        url = req if isinstance(req, str) else req.full_url
        if "/api/results/" not in url:
            return Resp(json.dumps({"job": "J1"}).encode())
        nxt = queue.pop(0) if queue else _http(502, "<title>502 Bad Gateway</title>")
        if isinstance(nxt, Exception):
            raise nxt
        return Resp(json.dumps(nxt).encode())
    monkeypatch.setattr(S.urllib.request, "urlopen", urlopen)
    return p


def test_a_failed_job_reports_spansh_reason(monkeypatch):
    p = _polling_plugin(monkeypatch, [
        {"status": "queued"},
        _http(500, json.dumps({"error": "Destination system not found", "status": "error"})),
    ])
    out = p._plot_route("exact", {"source": 1, "destination": 2}, "x", method="GET")
    assert out == {"_error": "Spansh: Destination system not found"}


def test_a_server_failing_without_a_reason_says_so(monkeypatch):
    p = _polling_plugin(monkeypatch, [])
    out = p._plot_route("exact", {"source": 1, "destination": 2}, "x", method="GET")
    assert "Spansh's server kept failing" in out["_error"]
    assert "HTTP 502 (502 Bad Gateway)" in out["_error"]


# ── The boosts tick ──────────────────────────────────────────────────────────

class _Spansh:
    def __init__(self):
        self.calls = []

    def plot_fsd_route(self, src, dst, rng, neutrons):
        self.calls.append(neutrons)
        return {"system_jumps": [{"system": src, "jumps": 0},
                                 {"system": dst, "jumps": 1, "neutron_star": False}],
                "neutrons": neutrons}


def _nav(tmp_path, storage=None):
    from components.navigation import NavigationPlugin
    nav = NavigationPlugin()
    nav.storage = storage or FakeStorage()
    core = FakeCore(tmp_path, FakeState())
    nav.on_load(core)
    sp = _Spansh()
    core._plugins = {"navigation": nav, "spansh": sp}
    core.plugin_call = lambda name, method, *a: getattr(core._plugins[name], method)(*a)
    return nav, sp


def _boosts_default(nav):
    tab = next(t for t in nav.navigation_tool_tabs() if t.id == "fsd")
    return next(f for f in tab.fields if f.key == "neutrons").default


def test_boosts_start_off_and_the_choice_is_kept(tmp_path):
    nav, sp = _nav(tmp_path)
    assert _boosts_default(nav) is False
    tab = next(t for t in nav.navigation_tool_tabs() if t.id == "fsd")
    tooltab.run(tab, nav.core, {"from": "Sol", "to": "Lave", "range": "40", "neutrons": True})
    assert sp.calls == [True] and _boosts_default(nav) is True
    again, _ = _nav(tmp_path, nav.storage)
    assert _boosts_default(again) is True
    tooltab.run(tab, nav.core, {"from": "Sol", "to": "Lave", "range": "40", "neutrons": False})
    assert _boosts_default(nav) is False


def test_there_is_no_neutron_tab():
    assert [t.id for t in plot_tools.tabs()][:1] == ["fsd"]
    assert "neutron" not in {t.id for t in plot_tools.tabs()}


def test_a_stored_neutron_route_is_replotted_with_boosts(tmp_path, monkeypatch):
    from core import route_view as RV
    nav, sp = _nav(tmp_path)
    monkeypatch.setattr(RV, "plan_range", lambda state: 40.0)
    nav.core.state.pilot_system = "Here"
    nav.core.state.pilot_star_pos = [0, 0, 0]
    nav._replot_worker({"kind": "neutron", "to": "Colonia", "efficiency": 60}, "Here", "left it")
    assert sp.calls == [True]
    assert nav.plotted_route()["EDLDPlot"]["kind"] == "fsd"


# ── The loadout from earlier journals ────────────────────────────────────────

def test_the_newest_loadout_on_disk_is_read(tmp_path):
    from core import journal_index
    from core.journal import bootstrap_loadout
    from core.state import MonitorState
    lo = {"timestamp": "2026-12-30T10:00:00Z", "event": "Loadout", "Ship": "explorer_nx",
          "ShipID": 7, "MaxJumpRange": 73.2, "UnladenMass": 600.0,
          "FuelCapacity": {"Main": 128.0, "Reserve": 1.13}, "Modules": []}
    (tmp_path / "Journal.2026-12-30T095900.01.log").write_text(
        json.dumps({"timestamp": "2026-12-30T09:59:00Z", "event": "Fileheader", "part": 1})
        + "\n" + json.dumps(lo) + "\n", encoding="utf-8")
    (tmp_path / "Journal.2026-12-31T095900.02.log").write_text(
        json.dumps({"timestamp": "2026-12-31T09:59:00Z", "event": "Fileheader", "part": 2})
        + "\n", encoding="utf-8")
    journal_index.forget()
    seen = []
    plugin = SimpleNamespace(PLUGIN_NAME="x", on_event=lambda ev, st: seen.append(
        (ev["ShipID"], st.in_preload)))
    st = MonitorState()
    st.in_preload = False
    bootstrap_loadout(st, tmp_path, {"Loadout": [plugin]})
    journal_index.forget()
    assert seen == [(7, True)] and st.in_preload is False


def test_a_loadout_already_read_is_left_alone(tmp_path):
    from core.journal import bootstrap_loadout
    from core.state import MonitorState
    st = MonitorState()
    st.ship_id = 3
    seen = []
    bootstrap_loadout(st, tmp_path, {"Loadout": [SimpleNamespace(
        on_event=lambda ev, s: seen.append(ev))]})
    assert seen == []

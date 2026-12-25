"""tests/test_surface_modes.py — the Surface panel's modes, the SRV pin, samples."""
from __future__ import annotations

import math
import os
import queue
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "tests"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import pytest  # noqa: E402

import core.mining_db as mdb  # noqa: E402
from components.surface_mining import SurfaceMiningPlugin  # noqa: E402
from core import surface_modes as M  # noqa: E402
from core.overlay_panels import PanelContext  # noqa: E402
from core.surface_survey import POSITIONS, Position  # noqa: E402
from core.windows import surface as SW  # noqa: E402

R = 2_000_000.0
LAT0, LON0 = 10.0, 20.0
SYS, BODY = 31, 5
LIVE = SimpleNamespace(in_preload=False)


@pytest.fixture(autouse=True)
def _no_positions_left_behind():
    yield
    POSITIONS.clear()


class _Store:
    def __init__(self, files=None):
        self.files = dict(files or {})

    def read_json(self, purpose=None):
        return dict(self.files.get(purpose, {}))

    def write_json(self, data, purpose=None):
        self.files[purpose] = dict(data)


def _north(m):
    return LAT0 + math.degrees(m / R)


def _plugin(tmp_path, store=None):
    p = SurfaceMiningPlugin.__new__(SurfaceMiningPlugin)
    p.storage = store or _Store()
    p._log = lambda *_: None
    p._db = mdb.MiningDB(tmp_path / "mining.db")
    p._db.upsert_body(SYS, BODY, radius_m=R, body_name="Body P", system_name="Sys")
    p._core = SimpleNamespace(gui_queue=queue.Queue(), _plugins={},
                              load_setting=lambda s, d, warn=True: dict(d),
                              state=SimpleNamespace(vessel_mode="ship", on_foot=False))
    p._core._plugins["surface_mining"] = p
    p._system_address, p._body_id = SYS, BODY
    p._system_name, p._body_name = "Sys", "Body P"
    from core.coverage import CoverageStore
    p._covers = CoverageStore(tmp_path / "coverage.db")
    import threading
    p._lock, p._pending, p._publisher = threading.RLock(), {}, None
    return p


def _at(lat, lon=LON0, in_srv=False, heading=0.0):
    POSITIONS.add(Position(ts=time.time(), latitude=lat, longitude=lon, heading=heading,
                           body_name="Body P", radius_m=R, in_srv=in_srv, altitude=0.0))


def _switches(p):
    out = []
    while not p._core.gui_queue.empty():
        m = p._core.gui_queue.get_nowait()
        if m[0] == "panel_switch":
            out.append(m[1])
    return out


# ── Settings ──────────────────────────────────────────────────────────────────

def test_prefs_fill_out_and_read_the_first_version():
    p = M.prefs({"auto": True, "return": "helm"})
    assert p["show"]["rhino"] is True and p["show"]["nomad"] is False
    assert p["return"] == "helm" and p["defaults"]["nomad"] == "exobiology"
    p = M.prefs({"defaults": {"scarab": "foot", "rhino": "bogus"}, "return": "x"})
    assert p["defaults"]["srv"] == "foot" and p["defaults"]["rhino"] == "mining"
    assert p["return"] == "command"


def test_situation_follows_the_journal_and_modes_follow_it(tmp_path):
    p = _plugin(tmp_path)
    assert p.situation() == "ship" and p.surface_mode() == "vehicle"
    p.on_event({"event": "LaunchSRV", "SRVType": "lander01"}, LIVE)
    assert p.situation() == "nomad" and p.surface_mode() == "exobiology"
    p.set_mode("mining")
    assert p.surface_mode() == "mining" and p.mode_chosen()
    p.on_event({"event": "Disembark", "SRV": True, "OnPlanet": True}, LIVE)
    assert p.situation() == "foot" and p.surface_mode() == "foot"   # the choice lapsed
    p.on_event({"event": "Embark", "SRV": True}, LIVE)
    assert p.situation() == "nomad"
    p.on_event({"event": "DockSRV", "SRVType": "lander01"}, LIVE)
    assert p.situation() == "ship"
    p.on_event({"event": "LoadGame", "Ship": "MEV_Rhino"}, LIVE)
    assert p.situation() == "rhino" and p.surface_mode() == "mining"


def test_bring_up_surface_and_hand_back(tmp_path):
    p = _plugin(tmp_path)
    p.set_surface_prefs(show={"rhino": True, "foot": True}, ret="helm")
    p.on_event({"event": "LaunchSRV", "SRVType": "mev_rhino"}, LIVE)
    p.on_event({"event": "Disembark", "SRV": True, "OnPlanet": True}, LIVE)
    p.on_event({"event": "Embark", "SRV": True}, LIVE)
    p.on_event({"event": "DockSRV", "SRVType": "mev_rhino"}, LIVE)
    assert _switches(p) == [("srv-out", "role"), ("srv-out", "role"),
                            ("srv-in", "helm")]
    p.on_event({"event": "LaunchSRV", "SRVType": "testbuggy"}, LIVE)       # Scarab: off
    p.on_event({"event": "DockSRV", "SRVType": "testbuggy"}, LIVE)
    pre = SimpleNamespace(in_preload=True)
    p.on_event({"event": "LaunchSRV", "SRVType": "mev_rhino"}, pre)
    p.on_event({"event": "DockSRV", "SRVType": "mev_rhino"}, pre)
    assert _switches(p) == []


# ── The SRV pin ───────────────────────────────────────────────────────────────

def test_pin_is_where_the_srv_was_left_and_goes_on_return(tmp_path):
    p = _plugin(tmp_path)
    p.on_event({"event": "LaunchSRV", "SRVType": "testbuggy"}, LIVE)
    _at(_north(0), in_srv=True)
    _at(_north(3))                                          # stepped out, walked 3 m
    p.on_event({"event": "Disembark", "SRV": True, "OnPlanet": True}, LIVE)
    pin = p.pin()
    assert pin is not None and abs(pin.latitude - LAT0) < 1e-9
    _at(_north(400), heading=180.0)
    view = p.live_view()
    assert view["mode"] == "foot" and abs(view["pin_reading"]["distance_m"] - 400) < 1
    assert view["pin_reading"]["arrow"] == "▲"
    tab = SW.surface(p._core)
    assert any(r[0] == "hdr" and r[1] == "SRV" for r in tab.rows)
    assert "SRV" in p.surface_footer()
    p._cover_tick()
    sc = p.map_scene()
    assert any(s["t"] == "dot" and s["label"] == "SRV" for s in sc["shapes"])
    # On foot the widest view is you and the SRV, not the ground driven.
    assert sc["half"] <= 400 and abs(sc["self"]["y"]) < sc["half"]
    ctx = PanelContext(has_latlong=True, latitude=_north(400), longitude=LON0, heading=180.0,
                       body_radius=R, body_name="Body P")
    rows = p.overlay_panel("survey_compass", ctx).rows
    assert rows[0][0] == "→ SRV" and rows[0][1].startswith("400 m")
    assert p.overlay_panel("survey_map", ctx) is not None
    p.on_event({"event": "Embark", "SRV": True}, LIVE)
    assert p.pin() is None


@pytest.mark.parametrize("event", [{"event": "Died"}, {"event": "LeaveBody"},
                                   {"event": "Embark", "SRV": False}])
def test_pin_goes_on_death_leaving_or_boarding(tmp_path, event):
    p = _plugin(tmp_path)
    _at(LAT0, in_srv=True)
    p.on_event({"event": "Disembark", "SRV": True, "OnPlanet": True}, LIVE)
    assert p.pin() is not None
    p.on_event(event, LIVE)
    assert p.pin() is None


def test_stepping_out_of_the_ship_sets_no_pin(tmp_path):
    p = _plugin(tmp_path)
    _at(LAT0)
    p.on_event({"event": "Disembark", "SRV": False, "OnPlanet": True}, LIVE)
    assert p.pin() is None and p.situation() == "foot"


def _touch(lat, player=True):
    return {"event": "Touchdown", "PlayerControlled": player, "Taxi": False, "OnPlanet": True,
            "SystemAddress": SYS, "BodyID": BODY, "Body": "Body P", "Latitude": lat,
            "Longitude": LON0}


def test_the_ship_is_pinned_where_it_touched_down(tmp_path):
    p = _plugin(tmp_path)
    p.on_event(_touch(LAT0), LIVE)
    _at(LAT0)
    p.on_event({"event": "Disembark", "SRV": False, "OnPlanet": True}, LIVE)
    assert p.pin() is None and p.ship_pin() is not None
    _at(_north(250), heading=0.0)
    view = p.live_view()
    assert abs(view["ship_reading"]["distance_m"] - 250) < 1
    tab = SW.surface(p._core)
    assert any(r[0] == "hdr" and r[1] == "SHIP" for r in tab.rows)
    assert p.surface_footer().startswith("Ship")
    p._cover_tick()
    assert any(s["t"] == "dot" and s["label"] == "Ship" for s in p.map_scene()["shapes"])
    # Dismissed, then called back to land somewhere else.
    p.on_event({"event": "Liftoff", "PlayerControlled": False}, LIVE)
    assert p.ship_pin() is None
    p.on_event(_touch(_north(100), player=False), LIVE)
    assert abs(p.ship_pin().latitude - _north(100)) < 1e-9
    p.on_event({"event": "Embark", "SRV": False}, LIVE)
    assert p.ship_pin() is None


def test_the_srv_keeps_the_ship_pin_and_boarding_it_does_not_clear_it(tmp_path):
    p = _plugin(tmp_path)
    p.on_event(_touch(LAT0), LIVE)
    p.on_event({"event": "LaunchSRV", "SRVType": "testbuggy"}, LIVE)
    assert p.ship_pin() is not None
    _at(_north(50), in_srv=True)
    p.on_event({"event": "Disembark", "SRV": True, "OnPlanet": True}, LIVE)
    p.on_event({"event": "Embark", "SRV": True}, LIVE)
    assert p.ship_pin() is not None and p.pin() is None
    p.on_event({"event": "DockSRV", "SRVType": "testbuggy"}, LIVE)
    assert p.ship_pin() is None


# ── Exobiology samples ────────────────────────────────────────────────────────

def _scan(p, kind, species="$Codex_Ent_Bacterial_Genus_01_Name;"):
    p.on_event({"event": "ScanOrganic", "ScanType": kind, "Species": species,
                "Species_Localised": "Bacterium Aurasus", "Genus_Localised": "Bacterium",
                "SystemAddress": SYS, "Body": BODY}, LIVE)


def test_samples_are_spaced_by_clonal_distance(tmp_path):
    p = _plugin(tmp_path)
    p.on_event({"event": "LaunchSRV", "SRVType": "lander01"}, LIVE)
    _at(LAT0)
    _scan(p, "Log")
    _at(_north(200))
    sv = p.sample_view(p._live_position())
    assert sv["distance"] == 500 and abs(sv["nearest_m"] - 200) < 1 and sv["clear"] is False
    tab = SW.surface(p._core)
    spacing = [r for r in tab.rows if r[0] == "kv" and r[1] == "Spacing"][0]
    assert "too close" in spacing[2] and "crit" in spacing[3]
    _at(_north(600))
    assert p.sample_view(p._live_position())["clear"] is True
    _scan(p, "Sample")
    assert len(p.samples()["at"]) == 2
    sc = p.map_scene()
    assert sum(1 for s in sc["shapes"] if s["t"] == "ring" and s["r"] == 500) == 2
    ctx = PanelContext(has_latlong=True, latitude=_north(600), longitude=LON0, heading=0.0,
                       body_radius=R, body_name="Body P")
    assert p.overlay_panel("sample_guide", ctx).rows[0][1].startswith("2 of 3")
    _scan(p, "Log", species="$Codex_Ent_Stratum_01_Name;")
    assert len(p.samples()["at"]) == 1 and p.samples()["distance"] == 500


# ── The window, the rail, the switch ─────────────────────────────────────────

def test_modes_show_their_own_sections(tmp_path):
    p = _plugin(tmp_path)
    _at(LAT0, in_srv=True)
    p.on_event({"event": "LaunchSRV", "SRVType": "mev_rhino"}, LIVE)
    heads = lambda: [r[1] for r in SW.surface(p._core).rows if r[0] == "hdr"]  # noqa: E731
    assert "RIGS" in heads() and "EXOBIOLOGY" not in heads()
    p.set_mode("exobiology")
    assert "EXOBIOLOGY" in heads() and "RIGS" not in heads()
    p.set_mode("vehicle")
    assert "GUIDE" in heads() and "RIGS" not in heads()
    ids = [a["id"] for a in p.surface_actions() if not a.get("row")]
    assert "mode-next" not in ids, "the mode is the Role slot's switch"
    assert ids[0] == "guide-nearest" and "rig-trace" not in ids
    p.next_mode()
    assert p.surface_mode() == "foot"


def test_the_role_slot_sits_after_helm_on_the_rail():
    from core import edcars as H
    from core.helm import HELM_SECTION
    ids = [s.id for s in H.SECTIONS]
    assert ids[ids.index(HELM_SECTION) + 1] == H.ROLE_SECTION
    assert H.section(H.ROLE_SECTION).when == ""


def test_edcars_shows_the_role_slot_and_hands_back_only_from_it():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from test_edcars import _window
    w, _ = _window()
    ed = w._edcars
    ed.show_section("command")
    w._on_panel_switch(("srv-out", "role"))
    assert ed.current_section() == "role"
    w._on_panel_switch(("srv-in", "helm"))
    assert ed.current_section() == "helm"
    w._on_panel_switch(("srv-out", "role"))
    ed.show_section("navigation")
    w._on_panel_switch(("srv-in", "command"))
    assert ed.current_section() == "navigation"


def test_settings_dialog_and_mode_selector(tmp_path):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    from gui.blocks.surface import SurfaceBlock, SurfaceSettings
    QApplication.instance() or QApplication([])
    store = _Store()
    p = _plugin(tmp_path, store)
    dlg = SurfaceSettings(p)
    dlg._modes["scarab"].setCurrentIndex(dlg._modes["scarab"].findData("mining"))
    dlg._shows["nomad"].setChecked(True)
    dlg._return.setCurrentIndex(dlg._return.findData("helm"))
    dlg.save()
    saved = store.files["panels"]
    assert saved["defaults"]["scarab"] == "mining" and saved["show"]["nomad"] is True
    assert saved["return"] == "helm"
    b = SurfaceBlock(p._core)
    b.show()
    b.refresh_data()
    assert not hasattr(b, "_mode"), "the mode is the Role slot's switch"


# ── The role through an outing ────────────────────────────────────────────────

def _ship(p, role):
    p._core._plugins["roles"] = SimpleNamespace(ship_role=lambda: role, _changed=lambda: None)


def test_prefs_say_which_modes_were_set():
    assert M.prefs({})["set"] == []
    old = M.prefs({"defaults": {**M.DEFAULT_MODES, "nomad": "combat"}})
    assert old["set"] == ["nomad"], "saved before 'set': only what differs was set by hand"
    assert M.kept(old, "nomad") == "combat" and M.kept(old, "rhino") is None
    assert M.carry("ship", "exploration", "rhino") == "exobiology"
    assert M.carry("ship", "mining", "foot") is None and M.carry("ship", "trade", "nomad") is None
    assert M.carry("nomad", "vehicle", "foot") == "foot"
    assert M.carry("foot", "foot", "rhino") == "vehicle"
    assert M.carry("rhino", "mining", "foot") is None


def test_the_ship_role_carries_out_until_a_vehicle_has_its_own(tmp_path):
    p = _plugin(tmp_path)
    _ship(p, "exploration")
    p.on_event({"event": "LaunchSRV", "SRVType": "mev_rhino"}, LIVE)
    assert p.surface_mode() == "exobiology" and p.mode_chosen()
    assert p.mode_why() == "carried in from the Ship"
    p.on_event({"event": "Disembark", "SRV": True, "OnPlanet": True}, LIVE)
    assert p.surface_mode() == "exobiology", "the SRV's mode carries on foot"
    p.on_event({"event": "Embark", "SRV": True}, LIVE)
    assert p.surface_mode() == "exobiology"
    p.on_event({"event": "DockSRV", "SRVType": "mev_rhino"}, LIVE)
    p.set_surface_prefs(defaults={"rhino": "mining"})
    p.on_event({"event": "LaunchSRV", "SRVType": "mev_rhino"}, LIVE)
    assert p.surface_mode() == "mining" and not p.mode_chosen(), "the Rhino's own role"
    p.on_event({"event": "Disembark", "SRV": True, "OnPlanet": True}, LIVE)
    assert p.surface_mode() == "foot", "mining does not carry on foot"
    p.on_event({"event": "Embark", "SRV": True}, LIVE)
    p.on_event({"event": "DockSRV", "SRVType": "mev_rhino"}, LIVE)
    p.set_surface_prefs(defaults={"rhino": ""})
    _ship(p, "trade")
    p.on_event({"event": "LaunchSRV", "SRVType": "mev_rhino"}, LIVE)
    assert p.surface_mode() == "mining", "nothing to carry: the table's mode"


def test_a_vehicle_mode_carries_on_foot_unless_on_foot_has_its_own(tmp_path):
    p = _plugin(tmp_path)
    _ship(p, "exploration")
    p.on_event({"event": "LaunchSRV", "SRVType": "lander01"}, LIVE)
    p.set_mode("vehicle")
    p.on_event({"event": "Disembark", "SRV": True, "OnPlanet": True}, LIVE)
    assert p.surface_mode() == "foot", "Vehicle carries as On foot"
    p.set_mode("exobiology")
    p.on_event({"event": "Embark", "SRV": True}, LIVE)
    assert p.surface_mode() == "vehicle", "the SRV keeps its mode for the outing"
    p.on_event({"event": "Disembark", "SRV": True, "OnPlanet": True}, LIVE)
    assert p.surface_mode() == "exobiology", "and so does on foot"
    p.on_event({"event": "Embark", "SRV": True}, LIVE)
    p.on_event({"event": "DockSRV", "SRVType": "lander01"}, LIVE)
    assert p.situation() == "ship"
    p.set_surface_prefs(defaults={"foot": "foot"})
    p.on_event({"event": "Disembark", "SRV": False, "OnPlanet": True}, LIVE)
    assert p.surface_mode() == "foot", "on foot's own role beats the ship's"
    p.on_event({"event": "Embark", "SRV": False, "OnPlanet": True}, LIVE)
    p.set_surface_prefs(defaults={"foot": ""})
    p.on_event({"event": "Disembark", "SRV": False, "Taxi": True, "OnPlanet": True}, LIVE)
    assert p.surface_mode() == "foot", "a drop-off carries nothing"


def test_combat_while_fighting_and_back_after_a_quiet_spell(tmp_path):
    p = _plugin(tmp_path)
    _ship(p, "exploration")
    st = SimpleNamespace(in_preload=False, suit_health=1.0, suit_hazard=False,
                         suit_armed=False, srv_turret=False)
    p.on_event({"event": "Disembark", "SRV": False, "OnPlanet": True}, LIVE)
    p.tick(st)
    assert p.surface_mode() == "exobiology"
    st.suit_health = 0.8
    p.tick(st)
    assert p.surface_mode() == "combat" and p.mode_why() == "while fighting"
    st.suit_health, st.suit_hazard = 0.7, True
    p._fight_at = time.time() - M.FIGHT_QUIET_S - 1
    p.tick(st)
    assert p.surface_mode() == "exobiology", "the cold, not a fight"
    p.on_event({"event": "Bounty", "Reward": 100}, LIVE)
    assert p.surface_mode() == "combat"
    p.set_mode("exobiology")
    assert p.surface_mode() == "exobiology", "a pick by hand wins during the fight"
    p._fight_at = time.time() - M.FIGHT_QUIET_S - 1
    p.tick(st)
    st.suit_armed = True
    p.tick(st)
    assert p.surface_mode() == "combat", "a weapon in hand starts the next one"
    p.on_event({"event": "Embark", "SRV": False, "OnPlanet": True}, LIVE)
    assert p.surface_mode() == "vehicle" and not p.fighting(), "never in the ship"


def test_a_ground_zone_is_combat_while_it_lasts(tmp_path):
    p = _plugin(tmp_path)
    zone = SimpleNamespace(kind="ground")
    cz = SimpleNamespace(tracker=SimpleNamespace(zone=zone))
    p._core._plugins["combat_zones"] = cz
    p.on_event({"event": "Disembark", "SRV": False, "Taxi": True, "OnPlanet": True}, LIVE)
    assert p.surface_mode() == "combat" and p.mode_why() == "for this conflict zone"
    cz.tracker.zone = None
    p.tick(SimpleNamespace(in_preload=False))
    assert p.surface_mode() == "foot"


def test_analyse_completes_samples_without_adding_one(tmp_path):
    p = _plugin(tmp_path)
    p.on_event({"event": "LaunchSRV", "SRVType": "lander01"}, LIVE)
    ctx = lambda lat: PanelContext(has_latlong=True, latitude=lat, longitude=LON0,  # noqa: E731
                                   heading=0.0, body_radius=R, body_name="Body P")
    for n, (kind, lat) in enumerate((("Log", LAT0), ("Sample", _north(600)),
                                     ("Sample", _north(1200))), 1):
        _at(lat)
        _scan(p, kind)
        assert p.samples()["taken"] == n
        assert p.overlay_panel("sample_guide", ctx(lat)).rows[0][1].startswith(f"{n} of 3")
    rows = p.overlay_panel("sample_guide", ctx(_north(1200))).rows
    assert [r[0] for r in rows] == ["SAMPLES"]
    _scan(p, "Analyse")
    assert p.samples()["taken"] == 3 and len(p.samples()["at"]) == 3
    assert p.overlay_panel("sample_guide", ctx(_north(1200))).rows[0][1].startswith("3 of 3")
    tab = SW.surface(p._core)
    samples = [r for r in tab.rows if r[0] == "kv" and r[1] == "Samples"][0]
    assert samples[2] == "3 of 3" and "good" in samples[3]


def test_sample_without_log_is_unknown(tmp_path):
    p = _plugin(tmp_path)
    p.on_event({"event": "LaunchSRV", "SRVType": "lander01"}, LIVE)
    _at(LAT0)
    _scan(p, "Sample")
    assert p.samples()["taken"] is None
    tab = SW.surface(p._core)
    assert [r for r in tab.rows if r[0] == "kv" and r[1] == "Samples"][0][2] == "? of 3"
    _scan(p, "Sample")
    assert p.samples()["taken"] is None
    _scan(p, "Analyse")
    assert p.samples()["taken"] == 3

"""tests/test_crew_paid.py — when NPC crew were hired, and what they have been paid."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.state import MonitorState  # noqa: E402


def _journal(path: Path, events: list[dict]) -> None:
    path.write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")


def _ev(ts, event, **kw):
    return {"timestamp": ts, "event": event, **kw}


def _boot(tmp_path):
    from core.journal import bootstrap_crew
    state = MonitorState()
    state.has_fighter_bay = True
    state.crew_name = "Camdyn Levy"
    bootstrap_crew(state, tmp_path)
    return state


def test_hired_is_the_crewhire_not_the_first_assignment(tmp_path):
    _journal(tmp_path / "Journal.2026-05-19T003353.01.log", [
        _ev("2026-05-19T01:00:00Z", "Fileheader")])
    _journal(tmp_path / "Journal.2026-05-28T132258.01.log", [
        _ev("2026-05-28T20:36:18Z", "CrewHire", Name="Camdyn Levy", CombatRank=0),
        _ev("2026-05-28T20:45:31Z", "NpcCrewPaidWage", NpcCrewName="Camdyn Levy", Amount=1000)])
    _journal(tmp_path / "Journal.2026-06-03T060000.01.log", [
        _ev("2026-06-03T06:31:14Z", "CrewAssign", Name="Camdyn Levy", Role="Active"),
        _ev("2026-06-03T07:00:00Z", "NpcCrewPaidWage", NpcCrewName="Camdyn Levy", Amount=500)])
    s = _boot(tmp_path)
    assert s.crew_hire_time == datetime(2026, 5, 28, 20, 36, 18, tzinfo=timezone.utc)
    assert s.crew_total_paid == 1500
    assert s.crew_paid_complete is True


def test_hired_before_the_journals_falls_back_to_first_assignment(tmp_path):
    _journal(tmp_path / "Journal.2026-06-03T060000.01.log", [
        _ev("2026-06-03T06:31:14Z", "CrewAssign", Name="Camdyn Levy", Role="Active"),
        _ev("2026-06-03T07:00:00Z", "NpcCrewPaidWage", NpcCrewName="Camdyn Levy", Amount=500)])
    s = _boot(tmp_path)
    assert s.crew_hire_time.day == 3 and s.crew_total_paid == 500
    assert s.crew_paid_complete is False


def test_paid_is_always_a_floor():
    from core.windows.crew import tab
    state = MonitorState()
    state.has_fighter_bay = True
    state.crew_name, state.crew_active = "Camdyn Levy", True
    state.crew_total_paid, state.crew_paid_complete = 749_678_540, True
    rows = {r[1]: r[2] for r in tab(SimpleNamespace(state=state, _plugins={})).rows
            if r[0] == "kv"}
    assert rows["Paid"].startswith("≥ ")


def test_a_crew_change_brings_its_own_hire_date():
    from components.crew_slf import CrewSlfPlugin
    p = CrewSlfPlugin.__new__(CrewSlfPlugin)
    state = MonitorState()
    p.core = SimpleNamespace(gui_queue=None, state=state, notify_levels={}, cfg=None)
    state.crew_name = "Old Hand"
    state.crew_hire_time = datetime(2026, 1, 1, tzinfo=timezone.utc)
    p.on_event({"timestamp": "2026-10-25T10:00:00Z", "event": "CrewHire",
                "Name": "New Face", "CombatRank": 0}, state)
    p.on_event({"timestamp": "2026-10-25T10:05:00Z", "event": "CrewAssign",
                "Name": "New Face", "Role": "Active"}, state)
    assert state.crew_name == "New Face"
    assert state.crew_hire_time == datetime(2026, 10, 25, 10, 0, tzinfo=timezone.utc)


def test_the_replay_does_not_count_the_bootstraps_wages_again(tmp_path):
    """The bootstrap counts every journal's wages, the current one's too, and
    the start-up replay of the current journal then counted that journal's
    again — in whichever interface replayed after the bootstrap, so the
    desktop window and the terminal dashboard disagreed. A wage after the
    bootstrap's newest still counts."""
    _journal(tmp_path / "Journal.2026-05-28T100000.01.log", [
        _ev("2026-05-28T10:00:00Z", "CrewHire", Name="Camdyn Levy", Cost=0, CombatRank=0),
        _ev("2026-05-29T10:00:00Z", "NpcCrewPaidWage", NpcCrewName="Camdyn Levy", Amount=1000),
    ])
    _journal(tmp_path / "Journal.2026-10-25T204906.01.log", [
        _ev("2026-10-26T02:00:00Z", "NpcCrewPaidWage", NpcCrewName="Camdyn Levy", Amount=500),
    ])
    state = _boot(tmp_path)
    assert state.crew_total_paid == 1500
    import importlib.util
    spec = importlib.util.spec_from_file_location("crew_slf_w", ROOT / "components" / "crew_slf.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    p = mod.CrewSlfPlugin.__new__(mod.CrewSlfPlugin)
    p.core = SimpleNamespace(state=state, gui_queue=None, notify_levels={}, cfg=None,
                             emitter=SimpleNamespace(emit=lambda **k: None))
    replayed = _ev("2026-10-26T02:00:00Z", "NpcCrewPaidWage", NpcCrewName="Camdyn Levy", Amount=500)
    p.on_event(dict(replayed), state)
    assert state.crew_total_paid == 1500
    p.on_event(_ev("2026-10-26T03:00:00Z", "NpcCrewPaidWage", NpcCrewName="Camdyn Levy",
                   Amount=250), state)
    assert state.crew_total_paid == 1750


def test_the_fighter_is_not_the_srv(tmp_path):
    """An SRV restock is not the fighter, and a LaunchFighter whose Type key
    the game wrote empty still names it."""
    from core.journal import bootstrap_slf
    _journal(tmp_path / "Journal.2026-11-30T182134.01.log", [
        _ev("2026-11-30T18:30:00Z", "RestockVehicle", Type="testbuggy",
            Type_Localised="SRV Scarab", Loadout="starter", Count=1),
        {"timestamp": "2026-11-30T19:17:20Z", "event": "LaunchFighter",
         "": "empire_fighter", "_Localised": "Gu-97", "Loadout": "zero",
         "ID": 22, "PlayerControlled": False},
        _ev("2026-11-30T19:20:40Z", "DockFighter", ID=22)])
    state = MonitorState()
    state.has_fighter_bay = True
    bootstrap_slf(state, tmp_path)
    assert state.slf_type and "SRV" not in state.slf_type
    assert state.slf_docked


def test_an_srv_restock_leaves_the_fighter_alone():
    from components.crew_slf import CrewSlfPlugin
    from data.ships import is_srv_type, event_vehicle_type
    assert is_srv_type("testbuggy") and not is_srv_type("empire_fighter")
    assert event_vehicle_type({"": "empire_fighter"}) == "empire_fighter"
    state = MonitorState()
    state.slf_type = "Gu-97 (Aegis)"
    core = SimpleNamespace(state=state, gui_queue=None, journal_dir=None,
                           emitter=SimpleNamespace(emit=lambda **k: None),
                           app_settings={}, cfg={}, notify_levels={})
    plugin = CrewSlfPlugin.__new__(CrewSlfPlugin)
    plugin.core = core
    plugin.on_event({"timestamp": "2026-11-07T22:16:43Z", "event": "RestockVehicle",
                     "Type": "testbuggy", "Loadout": "starter", "Count": 1}, state)
    assert state.slf_type == "Gu-97 (Aegis)"


def test_a_variantless_fighter_is_looked_up_once_per_ship():
    from components.crew_slf import CrewSlfPlugin
    plugin = CrewSlfPlugin.__new__(CrewSlfPlugin)
    state = MonitorState()
    state.slf_ship_id = 12
    state.slf_type = "GU-97"
    assert plugin._needs_type_scan(state)
    assert not plugin._needs_type_scan(state), "again for the same ship"
    state.slf_type = None
    assert not plugin._needs_type_scan(state), "nothing new to find for this ship"
    state.slf_ship_id = 7
    assert plugin._needs_type_scan(state)
    state.slf_type = "GU-97 (Aegis F)"
    assert not plugin._needs_type_scan(state)

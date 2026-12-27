"""tests/test_outlaw.py — the Outlaw role, in a ship and on foot, and each
suit loadout's own role on foot."""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "tests"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from components.outlaw import OutlawPlugin, crime_name, jurisdictions  # noqa: E402
from core import roles as R  # noqa: E402
from core.windows import outlaw as W  # noqa: E402


def _mod(name):
    return {"name_internal": name}


def test_piracy_kit_makes_an_outlaw():
    for m in ("int_dronecontrol_resourcesiphon_size1_class1", "hpt_cargoscanner_size0_class3",
              "int_fsdinterdictor_size2_class5"):
        assert R.guess([_mod(m), _mod("hpt_multicannon_gimbal_medium")]) == "outlaw", m
    assert R.guess([_mod("hpt_multicannon_gimbal_medium")]) == "combat"
    assert ("outlaw", "Outlaw") in R.choices("ship") and ("outlaw", "Outlaw") in R.choices("foot")
    assert ("outlaw", "Outlaw") not in R.choices("rhino")
    assert R.VIEW_WINDOWS["outlaw"] == "outlaw"


# ── the component ────────────────────────────────────────────────────────────

def _feed(*events, state=None):
    p = OutlawPlugin()
    p.on_load(SimpleNamespace(gui_queue=None))
    st = state or SimpleNamespace()
    for i, e in enumerate(events):
        t = datetime(2026, 12, 23, 7, 51, i, tzinfo=timezone.utc)
        p.on_event(dict(e, timestamp=t.isoformat(), _logtime=t), st)
    return p


CRIME = {"event": "CommitCrime", "CrimeType": "murder", "Victim": "Larsen",
         "Jurisdictions": [{"Type": "Faction", "Name": "New Sadhen Worker's Party", "Bounty": 100000,
                            "Confirmed": True, "Hostile": False},
                           {"Type": "Power", "Name": "Yuri Grom", "Bounty": 20000, "Confirmed": False,
                            "Hostile": True}]}


def test_jurisdictions_new_and_old():
    js = jurisdictions(CRIME)
    assert [(j["type"], j["bounty"], j["confirmed"]) for j in js] == [("Faction", 100000, True),
                                                                      ("Power", 20000, False)]
    old = jurisdictions({"CrimeType": "assault", "Faction": "Gang", "Fine": 400})
    assert old == [{"type": "Faction", "name": "Gang", "fine": 400, "bounty": 0, "confirmed": True,
                    "hostile": False}]
    assert crime_name("onFoot_damagingDefences") == "Damaging defences (on foot)"
    assert crime_name("dockingMinorTresspass") == "Docking minor tresspass"


def test_a_piracy_run_from_hatch_breaker_to_black_market():
    p = _feed({"event": "Location", "StarSystem": "New Sadhen", "Wanted": False},
              {"event": "ShipTargeted", "TargetLocked": True, "Ship": "type7", "ScanStage": 3,
               "PilotName_Localised": "Larsen", "Faction": "New Sadhen Worker's Party",
               "LegalStatus": "Clean", "Bounty": 0, "ShieldHealth": 0.0, "HullHealth": 61.5,
               "SubSystem_Localised": "Cargo Hatch", "SubSystemHealth": 12.0},
              {"event": "LaunchDrone", "Type": "Hatchbreaker"},
              {"event": "CommitCrime", "CrimeType": "assault", "Victim": "Larsen",
               "Jurisdictions": [{"Type": "Faction", "Name": "New Sadhen Worker's Party", "Bounty": 5000,
                                  "Confirmed": True}]},
              CRIME,
              {"event": "CollectCargo", "Type": "coffee", "Stolen": True},
              {"event": "CollectCargo", "Type": "foodcartridges", "Type_Localised": "Food Cartridges",
               "Stolen": True},
              {"event": "CollectCargo", "Type": "gold", "Stolen": False},
              {"event": "Scanned", "ScanType": "Cargo"},
              {"event": "Docked", "StationName": "Hutton Orbital", "ActiveFine": True},
              {"event": "MarketSell", "Type": "coffee", "Count": 2, "TotalSale": 3864, "StolenGoods": True,
               "BlackMarket": True},
              {"event": "MarketSell", "Type": "gold", "Count": 1, "TotalSale": 9000},
              {"event": "PayBounties", "Amount": 5000, "Faction": "New Sadhen Worker's Party"},
              {"event": "Interdicted", "Submitted": False, "Interdictor": "Sec", "Faction": "Police",
               "IsPlayer": False})
    b = p.by_mode["ship"]
    assert dict(b["stolen"]) == {"Coffee": 1, "Food Cartridges": 1}
    assert p.hatch == 1 and p.scans["Cargo"] == 1 and p.active_fine
    assert [s[2:6] for s in p.fenced] == [("Coffee", 2, 3864, True)], "only stolen, illegal or black market"
    assert p.liability(("ship",))[0][:4] == ("Faction", "New Sadhen Worker's Party", 0, 105000)
    assert p.liability(("ship",))[1][4] == 20000, "the power's bounty is not yet confirmed"
    assert b["murders"][0][1] == "Larsen"
    assert p.target["subsystem"] == "Cargo Hatch" and p.target["legal"] == "Clean"
    core = SimpleNamespace(_plugins={"outlaw": p}, state=SimpleNamespace(
        legal_state="Wanted", all_missions={}, cargo_items={
            "coffee": {"count": 4, "stolen_count": 3, "name_local": "Coffee"},
            "gold": {"count": 10, "stolen_count": 0, "name_local": "Gold"}}))
    now = {r[1]: r[2] for r in W.now(core).rows if r[0] == "kv"}
    assert now["Status"] == "Wanted" and now["Stolen"] == "3 t of 14 t"
    assert now["Subsystem"] == "Cargo Hatch  12%" and now["Hatch breakers launched"] == "1"
    heat = W.heat(core).rows
    assert any(r[0] == "cells" and r[1].startswith("Yuri Grom (power) · hostile") for r in heat)
    assert any(r[0] == "cells" and r[2] == ["Larsen"] for r in heat)
    assert any(r[0] == "cells" and r[2][:2] == ["Sec", "fought"] for r in heat)
    haul = W.haul(core).rows
    assert any(r[0] == "cells" and r[2][:2] == ["Hutton Orbital", "Coffee"] for r in haul)
    sess = W.session(core).rows
    assert sess[0][0] == "tiles"


def test_on_foot_is_kept_apart_and_drawn_on_the_surface():
    p = _feed({"event": "Disembark", "OnPlanet": True},
              {"event": "CollectItems", "Name": "largecapacitypowerregulator",
               "Name_Localised": "Power Regulator", "Count": 1, "Stolen": True},
              {"event": "CollectItems", "Name": "healthpack", "Count": 1, "Stolen": False},
              {"event": "CommitCrime", "CrimeType": "onFoot_murder", "Victim": "Guard",
               "Jurisdictions": [{"Type": "Faction", "Name": "Gang", "Bounty": 7000, "Confirmed": True}]})
    assert not p.by_mode["ship"]["crimes"] and p.by_mode["foot"]["crimes"]["onFoot_murder"] == 1
    core = SimpleNamespace(_plugins={"outlaw": p}, state=SimpleNamespace(
        legal_state="Wanted", all_missions={1: {"name": "Kill the guards", "category": "On foot",
                                                "illegal": True, "status": "Active", "reward": 50000,
                                                "dest_system": "X", "dest_settlement": "Y"}}))
    rows = W.surface_rows(core)
    kv = {r[1]: r[2] for r in rows if r[0] == "kv"}
    assert kv["Stolen this session"] == "1 items"
    cells = [r for r in rows if r[0] == "cells"]
    assert any(c[2][0] == "Power Regulator" for c in cells)
    assert any(c[1] == "Murder (on foot)" for c in cells)
    assert any(c[1] == "Kill the guards" for c in cells)
    assert not W.heat(core).rows[0][0] == "cells"


def test_the_window_is_registered_everywhere():
    from core.window_names import BLOCK_DISPLAY
    from tui.theme import BLOCK_DOM_ID
    assert BLOCK_DISPLAY["outlaw"] == "Outlaw" and BLOCK_DOM_ID["outlaw"] == "block-outlaw"
    import components.outlaw as C
    assert "CommitCrime" in C.OutlawPlugin.SUBSCRIBED_EVENTS


# ── each suit loadout's role on foot ─────────────────────────────────────────

def _surface(tmp_path, suit=""):
    from test_surface_modes import LIVE, _plugin
    p = _plugin(tmp_path)
    p._core.state.suit_type = suit
    p._core.state.suit_loadout_id = ""
    return p, LIVE


def _wear(p, live, lid, suit, name):
    p.on_event({"event": "SuitLoadout", "LoadoutID": lid, "SuitName": suit, "LoadoutName": name}, live)


def test_each_suit_starts_in_its_own_role(tmp_path):
    from core import surface_modes as M
    assert M.suit_mode("explorationsuit_class3") == "exobiology"
    assert M.suit_mode("tacticalsuit_class1") == "combat"
    assert M.suit_mode("utilitysuit_class3") is None and M.suit_mode("flightsuit") is None
    p, live = _surface(tmp_path)
    _wear(p, live, 4293000001, "tacticalsuit_class3", "TOPPER")
    p.on_event({"event": "Disembark", "SRV": False, "OnPlanet": True}, live)
    assert p.surface_mode() == "combat" and "starting role" in p.mode_why()
    p.on_event({"event": "Embark", "SRV": False, "OnPlanet": True}, live)
    _wear(p, live, 4293000002, "utilitysuit_class3", "MAV1")
    p.on_event({"event": "Disembark", "SRV": False, "OnPlanet": True}, live)
    assert p.surface_mode() == "foot", "the Maverick has no starting role of its own"


def test_the_role_switch_on_foot_sets_the_loadouts_own(tmp_path):
    from components.roles import RolesPlugin
    p, live = _surface(tmp_path)
    roles = RolesPlugin()
    roles.storage = None
    roles.on_load(p._core)
    _wear(p, live, 4293000002, "utilitysuit_class3", "MAV1")
    p.on_event({"event": "Disembark", "SRV": False, "OnPlanet": True}, live)
    assert roles.set_role("outlaw") == "MAV1: Outlaw, until you change it"
    assert p.surface_mode() == "outlaw" and p.mode_why() == "the MAV1's role"
    assert p.surface_prefs()["loadouts"] == {"4293000002": "outlaw"}
    assert "foot" not in p.surface_prefs()["set"], "on foot as a whole is untouched"
    p.on_event({"event": "Embark", "SRV": False, "OnPlanet": True}, live)
    _wear(p, live, 4293000003, "explorationsuit_class3", "ARTEMIS")
    p.on_event({"event": "Disembark", "SRV": False, "OnPlanet": True}, live)
    assert p.surface_mode() == "exobiology", "another loadout, its suit's start"
    _wear(p, live, 4293000002, "utilitysuit_class3", "MAV1")
    assert p.surface_mode() == "outlaw", "changing loadout changes the role"
    from core.windows import surface as SW
    rows = SW.surface(p._core).rows
    assert ("text", "Outlaw not loaded", "dim") in [tuple(r[:3]) for r in rows], "the Outlaw mode's rows"


def test_saved_loadout_roles_are_checked():
    from core import surface_modes as M
    p = M.prefs({"loadouts": {"1": "outlaw", "2": "mining", "3": "bogus"}})
    assert p["loadouts"] == {"1": "outlaw"}, "only what on foot offers"
    assert M.kept(p, "foot", "1") == "outlaw" and M.kept(p, "foot", "9") is None

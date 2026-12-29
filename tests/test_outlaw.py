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


def _core(p, **state):
    from components.target import TargetPlugin
    t = TargetPlugin()
    t.on_load(SimpleNamespace(gui_queue=None))
    base = dict(legal_state="Wanted", vessel_mode="ship", all_missions={}, cargo_items={},
                ship_modules=[], status_flags=0, status_flags2=0, ship_name="Percussor",
                ship_ident="PY-TOR", pilot_ship="Python Mk II", loadout_at=None)
    base.update(state)
    return SimpleNamespace(_plugins={"outlaw": p, "target": t}, state=SimpleNamespace(**base)), t


def _kv(rows):
    return {r[1]: r[2] for r in rows if r[0] == "kv"}


def test_a_piracy_run_from_hatch_breaker_to_black_market():
    p = _feed({"event": "Location", "StarSystem": "New Sadhen",
               "SystemFaction": {"Name": "New Sadhen Worker's Party"},
               "Factions": [{"Name": "New Sadhen Worker's Party", "MyReputation": -95.0},
                            {"Name": "Others", "MyReputation": 50.0}]},
              {"event": "CommitCrime", "CrimeType": "assault", "Victim": "Larsen",
               "Jurisdictions": [{"Type": "Faction", "Name": "New Sadhen Worker's Party", "Bounty": 5000,
                                  "Confirmed": True}]},
              CRIME,
              {"event": "CollectCargo", "Type": "coffee", "Stolen": True},
              {"event": "CollectCargo", "Type": "foodcartridges", "Type_Localised": "Food Cartridges",
               "Stolen": True},
              {"event": "CollectCargo", "Type": "gold", "Stolen": False},
              {"event": "Docked", "StationName": "Hutton Orbital", "StationFaction": {"Name": "Others"}},
              {"event": "MarketSell", "Type": "coffee", "Count": 2, "TotalSale": 3864, "StolenGoods": True,
               "BlackMarket": True},
              {"event": "MarketSell", "Type": "gold", "Count": 1, "TotalSale": 9000},
              {"event": "PayBounties", "Amount": 5000, "Faction": "New Sadhen Worker's Party"})
    b = p.by_mode["ship"]
    assert dict(b["stolen"]) == {"Coffee": 1, "Food Cartridges": 1}
    assert [s[1:6] for s in p.fenced] == [("Hutton Orbital", "Coffee", 2, 3864, True)]
    assert p.liability(("ship",))[0][:4] == ("Faction", "New Sadhen Worker's Party", 0, 105000)
    assert p.place() == ("New Sadhen", "New Sadhen Worker's Party", -95.0)
    assert p.place(on_foot=True)[0] == "Hutton Orbital", "on foot in a station, the station"
    core, t = _core(p, status_flags=0x100000 | 0x400, cargo_items={
        "coffee": {"count": 4, "stolen": True, "stolen_count": 3, "name_local": "Coffee"},
        "gold": {"count": 10, "stolen": False, "stolen_count": 0, "name_local": "Gold"}})
    t.on_event({"event": "ShipTargeted", "TargetLocked": True, "Ship": "type7", "ScanStage": 3,
                "PilotName_Localised": "Larsen", "Faction": "New Sadhen Worker's Party",
                "LegalStatus": "Clean", "Bounty": 0, "ShieldHealth": 0.0, "HullHealth": 61.5,
                "SubSystem_Localised": "Cargo Hatch", "SubSystemHealth": 12.0}, None)
    tab = W.status(core)
    assert [t.id for t in W.tabs(core)] == ["status", "session"]
    kv = _kv(tab.rows)
    assert kv["New Sadhen"] == "Hostile | Wanted"
    vessel = [k for k, v in kv.items() if v.startswith("Heat:")]
    assert vessel == ["Percussor (PY-TOR) · Python Mk II"], vessel
    assert kv[vessel[0]] == "Heat: Overheating · silent running"
    hdrs = [r[1] for r in tab.rows if r[0] == "hdr"]
    assert hdrs == ["Legal status", "Cargo", "Target"], "no ammunition fitted: no Armament"
    cells = [r[1] for r in tab.rows if r[0] == "cells"]
    assert "⚠ Coffee (3 stolen)" in cells
    assert kv["Subsystem"] == "Cargo Hatch  12%" and kv["Legal status"] == "Clean"
    core.state.cargo_mean_prices = {"coffee": 1500}
    sess = W.session(core).rows
    assert sess[0][0] == "tiles" and ("hdr", "Heat") in [tuple(r[:2]) for r in sess]
    tiles = {cap: val for val, cap, _c in sess[0][1]}
    assert tiles["Stolen"] == "2 t"
    assert tiles["Stolen value, galactic average (1 t unpriced)"] == W._cr(1500)
    assert not [r for r in sess if r[0] == "hdr" and r[1] == "Target"], "the target is on Status"
    assert any(r[0] == "cells" and r[1].startswith("Yuri Grom (power) · hostile") for r in sess)
    assert any(r[0] == "cells" and r[1] == "Larsen" for r in sess)


def test_ship_armament_is_ammunition_only():
    p = _feed()
    when = datetime(2026, 12, 27, 3, 4, 5, tzinfo=timezone.utc)
    core, _t = _core(p, loadout_at=when, cargo_items={"drones": {"count": 12, "name_local": "Limpet"}},
                     ship_modules=[{"name_internal": "hpt_dumbfiremissilerack_fixed_medium",
                                    "name_display": "Missile Rack", "ammo_clip": 8, "ammo_hopper": 48},
                                   {"name_internal": "hpt_beamlaser_gimbal_medium", "name_display": "Beam Laser"},
                                   {"name_internal": "int_dronecontrol_resourcesiphon_size1_class1",
                                    "name_display": "Hatch Breaker Limpet Controller"}])
    rows = W.armament_rows(core)
    cells = {r[1]: r[2] for r in rows if r[0] == "cells"}
    assert cells == {"Missile Rack": ["8", "48"]}, "only what runs out"
    kv = _kv(rows)
    assert "Limpets" not in kv and "Hatch Breaker Limpet Controller" not in kv
    assert kv["Ammunition as of"] == "03:04:05"
    core.state.ship_modules = core.state.ship_modules[1:]
    assert W.armament_rows(core) == [], "lasers and a limpet controller: no Armament"


def test_on_foot_is_kept_apart_and_drawn_on_the_surface():
    p = _feed({"event": "Disembark", "OnPlanet": True},
              {"event": "SuitLoadout", "SuitName": "utilitysuit_class3", "LoadoutID": 1, "LoadoutName": "MAV1",
               "Modules": [{"ModuleName_Localised": "Karma AR-50", "Class": 3},
                           {"ModuleName_Localised": "Manticore Executioner", "Class": 2}]},
              {"event": "ApproachSettlement", "Name": "Nxasana", "StationFaction": {"Name": "Gang"}},
              {"event": "CollectItems", "Name": "largecapacitypowerregulator",
               "Name_Localised": "Power Regulator", "Count": 1, "Stolen": True},
              {"event": "CollectItems", "Name": "healthpack", "Count": 1, "Stolen": False},
              {"event": "CommitCrime", "CrimeType": "onFoot_murder", "Victim": "Guard",
               "Jurisdictions": [{"Type": "Faction", "Name": "Gang", "Bounty": 7000, "Confirmed": True}]})
    assert not p.by_mode["ship"]["crimes"] and p.by_mode["foot"]["crimes"]["onFoot_murder"] == 1
    core, _t = _core(p, vessel_mode="on_foot", suit_name="Maverick Suit G3", suit_loadout="MAV1",
                     status_flags2=0x200, engineering_backpack={
                         "items": [{"name_local": "Power Regulator", "count": 2}],
                         "consumables": [{"name_local": "Medkit", "count": 1},
                                         {"name_local": "Frag Grenade", "count": 2}]})
    p.factions = {"Gang": 10.0}
    rows = W.surface_rows(core)
    kv = _kv(rows)
    assert kv["Nxasana"] == "Cordial | Wanted" and kv["Maverick Suit G3"] == "Heat: Hot"
    assert kv["Karma AR-50"] == "G3"
    cells = {r[1]: r[2] for r in rows if r[0] == "cells"}
    assert cells["Medkit"] == ["1"] and cells["Power Regulator"] == ["2", "1"]
    assert cells["Murder (on foot)"] == ["1"]
    assert not [r for r in rows if r[0] == "hdr" and r[1] == "Target"]


def test_interdictions_count_as_the_cmdr_does():
    from core import interdictions as I
    t = I.blank()
    for e in ({"event": "Interdicted", "Submitted": True}, {"event": "Interdicted", "Submitted": False},
              {"event": "EscapeInterdiction"}, {"event": "Interdiction", "Success": True, "IsPlayer": False},
              {"event": "Interdiction", "Success": False, "IsPlayer": False},
              {"event": "Interdiction", "Success": True, "IsPlayer": True}):
        I.count(t, e)
    assert t == {"in": [1, 1], "player": [1, 0], "npc": [1, 1]}, "a submission is not counted"
    rows = I.rows(t)
    assert [r[1] for r in rows if r[0] == "hdr"] == ["Incoming interdiction", "Performed interdiction"]
    assert [(r[1], r[2]) for r in rows if r[0] == "cells"] == [("", ["1", "1"]), ("Players", ["1", "0"]),
                                                               ("NPCs", ["1", "1"])]
    assert I.rows(I.blank()) == []


def test_combat_shows_the_target_and_the_new_interdictions():
    from test_combat_bonds import _feed as feed_combat, _plugin
    from core.windows import combat
    cp, st = _plugin()
    feed_combat(cp, st, {"event": "Interdicted", "Submitted": True, "Interdictor": "X"},
                {"event": "EscapeInterdiction", "Interdictor": "Y"})
    core, t = _core(_feed())
    core._plugins["combat"] = cp
    t.on_event({"event": "ShipTargeted", "TargetLocked": True, "Ship": "anaconda", "ScanStage": 1,
                "PilotName_Localised": "Bob", "ShieldHealth": 80.0}, None)
    rows = combat.session(core).rows
    hdrs = [r[1] for r in rows if r[0] == "hdr"]
    assert "Target" in hdrs and "Incoming interdiction" in hdrs
    assert _kv(rows)["Scan"] == "stage 1 of 3"
    t.on_event({"event": "ShipTargeted", "TargetLocked": False}, None)
    assert ("text", "No target locked", "dim") in [tuple(r[:3]) for r in combat.session(core).rows]


def test_standing_is_the_games_bands():
    from components.outlaw import standing
    assert [standing(v) for v in (100, 90, 50, 10, 0, -50, -95)] == \
        ["Allied", "Allied", "Friendly", "Cordial", "Neutral", "Unfriendly", "Hostile"]
    assert standing(None) == ""


def test_career_crime_page():
    from core.windows.career import _crime_page
    stats = {"Crime": {"Notoriety": 2, "Fines": 8, "Total_Fines": 313238, "Bounties_Received": 3,
                       "Total_Bounties": 1700, "Highest_Bounty": 1000, "Total_Murders": 106,
                       "Citizens_Murdered": 59, "Guards_Murdered": 47, "Total_Stolen": 498,
                       "Goods_Stolen": 434, "Data_Stolen": 64, "Turrets_Destroyed": 0},
             "Smuggling": {"Black_Markets_Traded_With": 1, "Black_Markets_Profits": 3908}}
    rows = _crime_page(None, stats, {"ship_combat": {"crimes": {"murder": 4, "assault": 5}},
                                     "ground": {"crimes": {"onFoot_murder": 48, "onFoot_assault": 9}},
                                     "counts": {"foot_kills": [145, 900000]}})
    assert rows[0][0] == "tiles"
    tiles = {t[1]: t[0] for t in rows[0][1]}
    assert tiles["People killed on foot"] == "106", "Frontier's murders are every person killed"
    assert tiles["Murders recorded"] == "52"
    kv = _kv(rows)
    assert (kv["Murders on foot"], kv["Murders in a ship"],
            kv["Wanted people killed on foot, for a bounty"]) == ("48", "4", "145")
    assert kv["Guards killed"] == "47" and kv["Items stolen"] == "498"
    assert "Turrets destroyed" not in kv, "no zero lines"
    assert kv["Black markets traded with"] == "1"
    assert [r[1] for r in rows if r[0] == "hdr"] == ["Recorded in the journals", "Frontier's figures", "Smuggling",
                                                     "Crimes recorded in a ship", "Crimes recorded on foot"]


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


def test_loadout_keeps_ammunition():
    from components.ship_health import ShipHealthPlugin
    p = ShipHealthPlugin.__new__(ShipHealthPlugin)
    p.core = SimpleNamespace(state=SimpleNamespace(ship_modules=[]), gui_queue=None)
    p._changed = lambda: None
    when = datetime(2026, 12, 27, 3, 4, 5, tzinfo=timezone.utc)
    p._apply_loadout({"_logtime": when, "Modules": [
        {"Slot": "MediumHardpoint1", "Item": "hpt_dumbfiremissilerack_fixed_medium", "On": True,
         "Priority": 0, "Health": 1.0, "AmmoInClip": 8, "AmmoInHopper": 48},
        {"Slot": "MediumHardpoint2", "Item": "hpt_beamlaser_gimbal_medium", "On": True, "Priority": 0,
         "Health": 1.0}]})
    mods = {m["slot"]: m for m in p.core.state.ship_modules}
    assert (mods["MediumHardpoint1"]["ammo_clip"], mods["MediumHardpoint1"]["ammo_hopper"]) == (8, 48)
    assert "ammo_clip" not in mods["MediumHardpoint2"]
    assert p.core.state.loadout_at == when

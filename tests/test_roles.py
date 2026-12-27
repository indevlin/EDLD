"""The Role slot: what it shows, each ship's role, and how a pick lasts."""
from __future__ import annotations

from types import SimpleNamespace

from core import roles as R
from core.windows import role as RW, trade as TW


def _mod(name):
    return {"name_internal": name}


def test_the_fitting_suggests_a_role():
    assert R.guess([_mod("hpt_mining_abrblstr_fixed_small"), _mod("hpt_pulselaser_fixed_small")]) == "mining"
    assert R.guess([_mod("int_refinery_size4_class5")]) == "mining"
    assert R.guess([_mod("int_detailedsurfacescanner_tiny")]) == "exploration"
    assert R.guess([_mod("int_detailedsurfacescanner_tiny"), _mod("hpt_multicannon_gimbal_medium")]) == ""
    assert R.guess([_mod("hpt_multicannon_gimbal_medium")]) == "combat"
    assert R.guess([_mod("hpt_beamlaser_turret_large")], cargo_capacity=400) == "combat"
    assert R.guess([_mod("int_cargorack_size6_class1")], cargo_capacity=256) == "trade"
    assert R.guess([], cargo_capacity=32) == ""


def test_the_pill_says_the_role():
    assert R.label("") == "ROLE"
    assert R.label("mining") == "ROLE: MINING"
    assert R.label("surface") == "ROLE: SURFACE"
    assert R.label("foot") == "ROLE: ON FOOT"
    assert R.view_for("rhino", "trade") == "surface"
    assert R.view_for("foot", "") == "surface"
    assert R.view_for("ship", "exploration") == "exploration"
    assert R.view_for("ship", "") == ""


class _Store:
    def __init__(self):
        self.data = {}

    def read_json(self, purpose=""):
        return self.data.get(purpose)

    def write_json(self, d, purpose=""):
        self.data[purpose] = dict(d)


def _plugin(store=None, **state):
    from components.roles import RolesPlugin
    class SM:
        sit, over = "ship", None
        defaults = {"ship": "vehicle", "rhino": "mining", "nomad": "exobiology", "foot": "foot"}

        def situation(self):
            return self.sit

        def surface_mode(self):
            if self.over and self.over[0] == self.sit:
                return self.over[1]
            return self.defaults[self.sit]

        def mode_chosen(self):
            return bool(self.over and self.over[0] == self.sit)

        def set_mode(self, mode):
            self.over = (self.sit, mode)

        def clear_mode(self):
            self.over = None

        def set_surface_prefs(self, defaults=None, show=None, ret=None):
            self.defaults = {**self.defaults, **(defaults or {})}
    sm = SM()
    base = dict(ship_id=7, ship_modules=[_mod("int_refinery_size4_class5")], cargo_capacity=64)
    base.update(state)
    core = SimpleNamespace(state=SimpleNamespace(**base), gui_queue=None,
                           _plugins={"surface_mining": sm})
    p = RolesPlugin()
    p.storage = store or _Store()
    p.on_load(core)
    core._plugins["roles"] = p
    return p, core, sm


def test_guessed_until_set_and_set_sticks():
    store = _Store()
    p, core, _sm = _plugin(store)
    assert p.ship_role() == "mining" and not p.role_is_set()
    p.set_ship_role("trade")
    assert p.ship_role() == "trade" and p.role_is_set()
    core.state.ship_modules = [_mod("int_detailedsurfacescanner_tiny")]
    assert p.ship_role() == "trade", "refitting does not undo the commander's choice"
    again, _c, _s = _plugin(store)
    assert again.ship_role() == "trade", "kept across starts"
    core.state.ship_id = 8
    assert p.ship_role() == "exploration", "another ship has its own"


def test_one_switch_in_the_ship_sets_its_role():
    p, core, sm = _plugin()
    assert (p.role(), p.view()) == ("mining", "mining")
    assert [r for r, _n in R.choices("ship")] == ["mining", "exploration", "trade", "combat",
                                                  "outlaw", "surface"]
    p.set_role("trade")
    assert (p.role(), p.view()) == ("trade", "trade") and p.role_is_set()
    p.set_role("surface")
    assert (p.role(), p.view()) == ("surface", "surface"), "a look at Surface from the ship"
    assert p.ship_role() == "trade", "a look is not a role"
    core.state.ship_id = 9
    assert p.role() == "mining" and p.view() == "mining", "the look lapses with the ship"


def test_out_of_the_ship_each_vehicle_keeps_its_role():
    p, core, sm = _plugin()
    p.set_ship_role("trade")
    sm.sit = "nomad"
    assert (p.role(), p.view()) == ("exobiology", "surface"), "the Nomad starts on exobiology"
    assert [r for r, _n in R.choices("nomad")] == ["mining", "exobiology", "combat", "vehicle"]
    assert [r for r, _n in R.choices("foot")] == ["exobiology", "combat", "outlaw", "foot"]
    assert p.set_role("trade").startswith("no "), "no trading from an SRV"
    p.set_role("mining")
    assert sm.defaults["nomad"] == "mining" and p.role() == "mining"
    assert not p.role_chosen(), "kept, like a ship's role"
    assert p.label() == "ROLE: MINING"
    sm.sit = "foot"
    assert p.role() == "foot"
    sm.set_mode("combat")                    # a ground conflict zone started
    assert p.role() == "combat" and p.role_chosen()
    sm.sit = "nomad"
    assert p.role() == "mining", "the Nomad still has the role it was given"
    sm.sit = "ship"
    assert p.role() == "trade", "back aboard, the ship's role"


def test_edam_buttons_and_the_bar():
    from core import panel_actions
    p, core, sm = _plugin()
    ids = [a["id"] for a in panel_actions.actions(core, "role.view")]
    assert ids == ["role-next", "role:mining", "role:exploration", "role:trade", "role:combat",
                   "role:outlaw", "role:surface"]
    labels = {a["id"]: a["label"] for a in panel_actions.actions(core, "role.view")}
    assert labels["role:exploration"] == "Exploration & Exobiology"
    assert panel_actions.run(core, "role.view", "role:exploration")["ok"]
    assert p.ship_role() == "exploration"
    rows = RW.tab(core).rows
    assert rows[0][2] == "Exploration" and "this ship's role" == rows[1][1]
    sm.sit = "rhino"
    ids = [a["id"] for a in panel_actions.actions(core, "role.view")]
    assert "role:vehicle" in ids and "role:trade" not in ids
    assert panel_actions.run(core, "role.view", "role-next")["ok"]
    assert p.role() == "exobiology", "steps on from Mining"
    assert RW.tab(core).rows[1][1] == "the Rhino's role"


def test_the_wire_names_the_slot_and_its_view():
    from core import edcars as H
    p, core, sm = _plugin()
    role = next(s for s in H.wire_sections(core) if s["id"] == H.ROLE_SECTION)
    assert role["label"] == "ROLE: MINING" and role["view_groups"] == ["role", "mining"]
    assert {"surface", "mining", "exploration", "trade", "role"} <= set(role["groups"])
    sm.sit = "nomad"
    role = next(s for s in H.wire_sections(core) if s["id"] == H.ROLE_SECTION)
    assert role["label"] == "ROLE: EXOBIOLOGY" and role["view_groups"] == ["role", "surface"]


def _trade_core(**state):
    base = dict(cargo_items={"gold": {"count": 10, "name_local": "Gold"}}, cargo_capacity=64,
                cargo_market_info={}, colonisation_sites=[], cg_joined={})
    base.update(state)
    return SimpleNamespace(state=SimpleNamespace(**base), _plugins={})


def test_this_market_against_the_average():
    core = _trade_core(cargo_market_info={"station_name": "Jameson Memorial", "commodities": {
        "gold": {"name_local": "Gold", "sell_price": 60000, "mean_price": 50000, "demand": 400,
                 "buy_price": 0, "stock": 0},
        "tea": {"name_local": "Tea", "sell_price": 1000, "mean_price": 1500, "demand": 0,
                "buy_price": 1100, "stock": 900}}})
    rows = TW.market(core).rows
    cells = [r for r in rows if r[0] == "cells"]
    assert [c[1] for c in cells] == ["Gold", "Tea"]
    assert cells[0][2][3] == "+20%" and cells[1][2][3] == "-27%"
    empty = TW.market(_trade_core()).rows
    assert "market" in empty[0][1]


def test_hauling_adds_up_every_site():
    site = lambda need: {"resources": {"steel": {"name": "Steel", "required": need, "provided": 0}}}
    core = _trade_core(colonisation_sites=[site(100), site(50)],
                       cargo_items={"steel": {"count": 20}})
    rows = TW.hauling(core).rows
    steel = next(r for r in rows if r[0] == "cells")
    assert steel[2][:3] == ["Steel", "150", "20"]
    assert ("kv", "Total needed", "150 t", "val") in rows


# ── conflict zones ────────────────────────────────────────────────────────────

def _feed(t, *events):
    out = []
    for i, e in enumerate(events):
        e = dict(e, timestamp=f"2026-12-01T02:{30 + i:02d}:00Z")
        out.append(t.feed(e))
    return out


def test_a_ship_zone_from_its_signal_to_supercruise():
    from core.combat_zones import Tracker
    t = Tracker()
    got = _feed(t, {"event": "FSDJump", "StarSystem": "Sorbago", "Conflicts": [
                    {"WarType": "civilwar", "Status": "active",
                     "Faction1": {"Name": "Mastopolos", "Stake": "", "WonDays": 2},
                     "Faction2": {"Name": "Fire Lotus", "Stake": "Port", "WonDays": 1}}]},
                {"event": "SupercruiseDestinationDrop", "Type": "$Warzone_PointRace_Med:#index=1;",
                 "Type_Localised": "Conflict Zone [Medium Intensity]"},
                {"event": "FactionKillBond", "Reward": 40000, "AwardingFaction": "Mastopolos",
                 "VictimFaction": "Fire Lotus"},
                {"event": "SupercruiseEntry"})
    assert got == [None, "start", None, "end"]
    z = t.finished[-1]
    assert (z["kind"], z["level"], z["kills"], z["bonds"], z["side"]) == \
        ("ship", "Medium", 1, 40000, "Mastopolos")


def test_a_ground_zone_counts_the_outing_and_carries_on_after_a_death():
    from core.combat_zones import Tracker
    t = Tracker()
    war = {"WarType": "war", "Status": "active",
           "Faction1": {"Name": "The Nameless", "Stake": "Robardin Rock", "WonDays": 0},
           "Faction2": {"Name": "Likedeeler", "Stake": "Oliveira", "WonDays": 0}}
    _feed(t, {"event": "Location", "StarSystem": "Carcosa", "Conflicts": [war]},
          {"event": "ApproachSettlement", "Name": "Nxasana",
           "StationFaction": {"Name": "The Nameless", "FactionState": "War"}},
          {"event": "Disembark"},
          {"event": "Backpack", "Consumables": [{"Name": "healthpack", "Count": 1},
                                                {"Name": "amm_grenade_frag", "Count": 2}]})
    assert t.likely_ground_zone() and t.zone is None
    _feed(t, {"event": "FactionKillBond", "Reward": 65000, "AwardingFaction": "The Nameless",
              "VictimFaction": "Likedeeler"},
          {"event": "BackpackChange", "Removed": [{"Name": "amm_grenade_frag", "Count": 1,
                                                   "Type": "Consumable"}]},
          {"event": "UseConsumable", "Name": "healthpack"},
          {"event": "BackpackChange", "Removed": [{"Name": "healthpack", "Count": 1,
                                                   "Type": "Consumable"}]},
          {"event": "Died", "KillerShip": "assaultsuitai_class5"},
          {"event": "Location", "StarSystem": "Carcosa", "Conflicts": [war]},
          {"event": "SupercruiseEntry"},
          {"event": "ApproachSettlement", "Name": "Nxasana",
           "StationFaction": {"Name": "The Nameless", "FactionState": "War"}},
          {"event": "DropshipDeploy"},
          {"event": "FactionKillBond", "Reward": 40000, "AwardingFaction": "The Nameless",
           "VictimFaction": "Likedeeler"})
    z = t.zone
    assert z is not None and z.kind == "ground" and len(t.finished) == 0, "one zone, carried on"
    assert (z.kills, z.bonds, z.deaths, z.drops) == (2, 105000, 1, 1)
    assert z.killers == ["Assault G5"]
    assert dict(z.used) == {"amm_grenade_frag": 1, "healthpack": 1}
    assert t.backpack["amm_grenade_frag"] == 1 and t.backpack["healthpack"] == 0
    assert t.war()["sides"][0]["stake"] == "Robardin Rock"


def test_the_surface_panel_draws_the_ground_zone():
    from types import SimpleNamespace as NS
    from components.combat_zones import CombatZonesPlugin
    from core.windows.surface import _combat_rows
    p = CombatZonesPlugin()
    p.storage = _Store()
    core = NS(_plugins={}, gui_queue=None,
              state=NS(suit_health=0.3, suit_oxygen=1.0, suit_weapon="Executioner",
                       journal_ranks={"soldier": 0}, journal_rank_progress={"soldier": 58}))
    p.on_load(core)
    core._plugins["combat_zones"] = p
    for e in ({"event": "Location", "StarSystem": "Carcosa", "OnFoot": True},
              {"event": "FactionKillBond", "Reward": 65000, "AwardingFaction": "A",
               "VictimFaction": "B"},
              {"event": "Promotion", "Soldier": 1}):
        p.on_event(dict(e, timestamp="2026-12-01T02:30:00Z"), NS(in_preload=True))
    rows = _combat_rows(core)
    kv = {r[1]: r[2] for r in rows if r[0] == "kv"}
    assert kv["Kills"].startswith("1   65,000 cr") and kv["Health"] == "30%"
    assert kv["Mercenary rank"] == "Mostly Defenceless"
    assert next(r for r in rows if r[0] == "kv" and r[1] == "Health")[3] == "val health-crit"


def test_a_fight_outside_a_conflict_zone_is_not_called_one():
    from types import SimpleNamespace as NS
    from components.combat_zones import CombatZonesPlugin
    from core.windows.surface import _combat_rows
    p = CombatZonesPlugin()
    p.storage = _Store()
    core = NS(_plugins={}, gui_queue=None, state=NS(journal_ranks={}, journal_rank_progress={}))
    p.on_load(core)
    core._plugins["combat_zones"] = p
    for e in ({"event": "Location", "StarSystem": "Col 285", "OnFoot": False},
              {"event": "ApproachSettlement", "Name": "Mia Khalifa's Twin Peaks",
               "StationFaction": {"Name": "Broke Gear Gang", "FactionState": "Boom"}},
              {"event": "Disembark", "SRV": False},
              {"event": "Bounty", "Target": "closesuitai_class1", "TotalReward": 700,
               "VictimFaction": "Broke Gear Gang", "Rewards": [{"Faction": "X", "Reward": 700}]},
              {"event": "CommitCrime", "CrimeType": "onFoot_murder", "Victim": "Someone"}):
        p.on_event(dict(e, timestamp="2026-12-01T02:30:00Z"), NS(in_preload=True))
    rows = _combat_rows(core)
    hdrs = [r[1] for r in rows if r[0] == "hdr"]
    texts = [r[1] for r in rows if r[0] == "text"]
    kv = {r[1]: r[2] for r in rows if r[0] == "kv"}
    assert "CONFLICT ZONE" not in hdrs and "COMBAT" in hdrs
    assert "Not a conflict zone" in texts
    assert kv["Kills"].startswith("1   700 cr") and kv["Murders"] == "1"
    p.on_event({"event": "Embark", "SRV": False, "timestamp": "2026-12-01T02:40:00Z"}, NS(in_preload=True))
    p.on_event({"event": "Disembark", "SRV": False, "timestamp": "2026-12-01T02:50:00Z"}, NS(in_preload=True))
    assert not any(r[0] == "kv" and r[1] == "Kills" for r in _combat_rows(core))

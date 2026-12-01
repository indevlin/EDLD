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
    assert R.guess([_mod("int_cargorack_size6_class1")], cargo_capacity=256) == "trade"
    assert R.guess([], cargo_capacity=32) == ""


def test_the_pill_says_what_the_slot_shows():
    assert R.label("") == "ROLE"
    assert R.label("mining") == "ROLE: MINING"
    assert R.label("surface") == "ROLE: SURFACE"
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
    sm = SimpleNamespace(situation=lambda: sm.sit, sit="ship")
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


def test_a_view_picked_by_hand_lasts_until_ship_or_situation_changes():
    p, core, sm = _plugin()
    assert p.view() == "mining"
    p.set_view("trade")
    assert p.view() == "trade" and p.view_chosen()
    sm.sit = "rhino"
    assert p.view() == "surface", "getting out lets the pick lapse"
    sm.sit = "ship"
    assert p.view() == "mining"
    p.set_view("exploration")
    core.state.ship_id = 9
    assert p.view() == "mining" and not p.view_chosen()


def test_edam_buttons_and_the_bar():
    from core import panel_actions
    p, core, _sm = _plugin()
    ids = [a["id"] for a in panel_actions.actions(core, "role.view")]
    assert ids[:2] == ["view-next", "role-next"] and "role:trade" in ids and "view:surface" in ids
    assert panel_actions.run(core, "role.view", "role:exploration")["ok"]
    assert p.ship_role() == "exploration"
    rows = RW.tab(core).rows
    assert rows[0][2] == "Exploration" and "this ship's role" == rows[1][1]


def test_the_wire_names_the_slot_and_its_view():
    from core import edcars as H
    p, core, _sm = _plugin()
    role = next(s for s in H.wire_sections(core) if s["id"] == H.ROLE_SECTION)
    assert role["label"] == "ROLE: MINING" and role["view_groups"] == ["role", "mining"]
    assert {"surface", "mining", "exploration", "trade", "role"} <= set(role["groups"])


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
    assert "commodity market" in empty[0][1]


def test_hauling_adds_up_every_site():
    site = lambda need: {"resources": {"steel": {"name": "Steel", "required": need, "provided": 0}}}
    core = _trade_core(colonisation_sites=[site(100), site(50)],
                       cargo_items={"steel": {"count": 20}})
    rows = TW.hauling(core).rows
    steel = next(r for r in rows if r[0] == "cells")
    assert steel[2][:3] == ["Steel", "150", "20"]
    assert ("kv", "Total needed", "150 t", "val") in rows

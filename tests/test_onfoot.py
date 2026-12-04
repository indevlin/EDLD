"""
On-foot engineering and the Assets section: suits, weapons and loadouts kept
from the journal; EDOMH wishlists and loadouts read into plans; work counted
off as class steps and mods appear; the engineers still to unlock; and the
Materials table's Required, Short and Surplus.
"""
from __future__ import annotations

import base64
import json
import zlib
from types import SimpleNamespace

import pytest

from core import armory, mat_need, onfoot_import, unlocks
from core.windows import commander as CW
from core.windows import engineering as EW
from data.engineer_unlocks import ENGINEERS
from data.onfoot_recipes import KINDS, RECIPES


def _link(kind: str, obj: dict) -> str:
    raw = base64.urlsafe_b64encode(zlib.compress(json.dumps(obj).encode())).decode()
    return f"edomh://{kind}/?{raw.rstrip('=')}"


BUY_SUIT = {"event": "BuySuit", "Name": "UtilitySuit_Class2", "SuitID": 11, "Class": 2,
            "SuitMods": []}
BUY_GUN = {"event": "BuyWeapon", "Name": "Wpn_M_AssaultRifle_Laser_FAuto",
           "Name_Localised": "TK Aphelion", "SuitModuleID": 21, "Class": 1, "WeaponMods": []}


# ── Gear ──────────────────────────────────────────────────────────────────────

def test_gear_follows_buying_upgrading_and_selling():
    g = armory.Gear()
    g.apply(BUY_SUIT)
    g.apply(BUY_GUN)
    g.apply({"event": "UpgradeSuit", "Name": "utilitysuit_class3", "SuitID": 11, "Class": 3})
    assert g.items["suit:11"]["cls"] == 3
    assert armory.item_name(g.items["suit:11"]) == "Maverick Suit"
    assert armory.item_name(g.items["weapon:21"]) == "TK Aphelion"
    g.apply({"event": "SellWeapon", "SuitModuleID": 21})
    assert "weapon:21" not in g.items


def test_a_loadout_names_its_suit_and_weapons():
    g = armory.Gear()
    g.apply({"event": "SuitLoadout", "SuitID": 11, "SuitName": "utilitysuit_class3",
             "SuitMods": ["suit_quieterfootsteps"], "LoadoutID": 4293000001,
             "LoadoutName": "MAV1",
             "Modules": [{"SlotName": "PrimaryWeapon1", "SuitModuleID": 21,
                          "ModuleName": "wpn_m_assaultrifle_laser_fauto", "Class": 2,
                          "WeaponMods": ["weapon_handling"]}]})
    lo = g.loadouts["4293000001"]
    assert lo["suit"] == "11" and lo["slots"] == {"PrimaryWeapon1": "weapon:21"}
    assert g.items["weapon:21"]["mods"] == ["weapon_handling"]
    g.apply({"event": "DeleteSuitLoadout", "LoadoutID": 4293000001})
    assert not g.loadouts


def test_work_since_counts_steps_and_new_mods_only():
    g = armory.Gear()
    g.apply(BUY_SUIT)
    g.apply(BUY_GUN)
    before = g.snapshot()
    g.apply({"event": "UpgradeSuit", "Name": "utilitysuit_class4", "SuitID": 11, "Class": 4})
    g.apply({"event": "SuitLoadout", "SuitID": 11, "SuitName": "utilitysuit_class4",
             "SuitMods": ["suit_backpackcapacity"], "LoadoutID": 1, "LoadoutName": "x",
             "Modules": [{"SlotName": "PrimaryWeapon1", "SuitModuleID": 21,
                          "ModuleName": "wpn_m_assaultrifle_laser_fauto",
                          "WeaponMods": ["weapon_range"]}]})
    g.apply({"event": "BuySuit", "Name": "TacticalSuit_Class3", "SuitID": 12, "SuitMods": []})
    assert sorted(g.work_since(before)) == sorted([
        ("suit:11", "MAVERICK_SUIT_GRADE_2_3"), ("suit:11", "MAVERICK_SUIT_GRADE_3_4"),
        ("suit:11", "EXTRA_BACKPACK_CAPACITY"), ("weapon:21", "GREATER_RANGE_LASER")])


@pytest.mark.parametrize("code", [
    "suit_backpackcapacity", "suit_improvedarmourrating", "suit_increasedo2capacity",
    "suit_quieterfootsteps", "suit_improvedbatterycapacity", "suit_reducedtoolbatteryconsumption",
    "suit_improvedradar", "suit_increasedsprintduration", "suit_increasedammoreserves",
    "suit_nightvision", "suit_improvedjumpassist", "suit_increasedmeleedamage",
    "suit_increasedshieldregen", "suit_adsmovementspeed",
    "weapon_handling", "weapon_headshotdamage", "weapon_suppression_pressurised",
    "weapon_suppression_unpressurised", "weapon_stability", "weapon_clipsize",
    "weapon_reloadspeed", "weapon_scope", "weapon_range", "weapon_accuracy",
    "weapon_backpackreloading",
])
def test_every_mod_code_is_a_known_recipe(code):
    kind = "suit" if code.startswith("suit_") else "weapon"
    item = {"kind": kind, "base": "utilitysuit" if kind == "suit"
            else "wpn_m_assaultrifle_plasma_fauto"}
    assert armory.mod_recipe(item, code) in RECIPES


def test_every_class_step_is_a_known_recipe():
    for base in ("explorationsuit", "utilitysuit", "tacticalsuit"):
        for c in range(2, 6):
            assert armory.step_recipe({"kind": "suit", "base": base}, c) in RECIPES
    for base in armory.WEAPON_NAMES:
        for c in range(2, 6):
            assert armory.step_recipe({"kind": "weapon", "base": base}, c) in RECIPES


def test_every_recipe_material_has_a_kind():
    for r in RECIPES.values():
        for m in r["mats"]:
            assert KINDS.get(m) in ("goods", "data", "component"), m


# ── EDOMH ─────────────────────────────────────────────────────────────────────

def test_a_wishlist_is_one_plan_and_ship_work_is_left_out():
    obj = {"wishlist": {"name": "Mine", "items": [
        {"recipeName": "ENHANCED_TRACKING", "quantity": 2},
        {"recipeName": ["KARMA_3_4"]},
        {"recipeName": "FSD_LONG_RANGE", "type": "module"},
        {"recipeName": "SOMETHING_ELSE"}]}}
    (d,) = onfoot_import.drafts(_link("wishlist", obj))
    assert d["name"] == "Mine" and d["item"] is None
    assert d["recipes"] == {"ENHANCED_TRACKING": 2, "KARMA_3_4": 1}
    assert "SOMETHING_ELSE" in d["summary"]


def test_a_loadout_is_a_plan_per_item_with_its_steps_and_missing_mods():
    obj = {"loadoutSet": {"name": "Kit", "loadouts": [
        {"equipment": "ARTEMIS", "currentLevel": 3, "targetLevel": 5,
         "modifications": [{"modification": "ENHANCED_TRACKING", "present": False},
                           {"modification": "INCREASED_AIR_RESERVES", "present": True}]},
        {"equipment": {"name": "TAKADA_ZENITH"}, "currentLevel": "4", "targetLevel": 5,
         "modifications": [{"modification": "GREATER_RANGE_LASER"}]},
        {"equipment": "KINEMATIC_P15", "currentLevel": 5, "targetLevel": 5,
         "modifications": []}]}}
    a, z = onfoot_import.drafts(_link("loadout", obj))
    assert a["recipes"] == {"ARTEMIS_SUIT_GRADE_3_4": 1, "ARTEMIS_SUIT_GRADE_4_5": 1,
                            "ENHANCED_TRACKING": 1}
    assert a["item"]["base"] == "explorationsuit"
    assert z["recipes"] == {"TK_4_5": 1, "GREATER_RANGE_LASER": 1}
    assert z["name"] == "Kit: TK Zenith"


def test_a_short_link_is_followed_and_a_ship_link_refused():
    target = _link("wishlist", {"items": [{"recipeName": "SCOPE"}]})
    (d,) = onfoot_import.drafts("https://link.edomh.nl/abc", fetch=lambda url: target)
    assert d["recipes"] == {"SCOPE": 1}
    with pytest.raises(onfoot_import.ImportError_, match="ship"):
        onfoot_import.drafts("edomh://ship/?eJwDAAAAAAE")
    with pytest.raises(onfoot_import.ImportError_):
        onfoot_import.drafts("https://link.edomh.nl/abc")


def test_a_text_export_sets_fixed_totals():
    (d,) = onfoot_import.drafts("Name Have A B C Need D\nWeapon Schematic 1 2 3 4 10 5\n")
    assert d["source"] == "export" and d["materials"] == {"Weapon Schematic": 10}


# ── The plugin ────────────────────────────────────────────────────────────────

class _Store:
    def __init__(self):
        self.data = {}

    def read_json(self, purpose=None):
        return json.loads(json.dumps(self.data.get(purpose, {})))

    def write_json(self, data, purpose=None):
        self.data[purpose] = json.loads(json.dumps(data))


def _plugin(events=()):
    from components.onfoot import OnFootPlugin
    p = OnFootPlugin.__new__(OnFootPlugin)
    import threading
    p._lock = threading.Lock()
    p.gear = armory.Gear()
    p._data = None
    p._last = []
    p._ready = False
    p.storage = _Store()
    p.core = SimpleNamespace(gui_queue=None, state=SimpleNamespace(), _plugins={})
    p.core._plugins["onfoot"] = p
    for ev in events:
        p.gear.apply(ev)
    p._ready = True
    p._count_work()
    return p


def test_work_is_credited_to_the_items_plan_before_the_overall_one():
    p = _plugin([BUY_SUIT])
    overall = p.add({"name": "All", "recipes": {"MAVERICK_SUIT_GRADE_2_3": 1}})
    mine = p.add({"name": "Mav", "recipes": {"MAVERICK_SUIT_GRADE_2_3": 1}}, "suit:11")
    p.on_event({"event": "UpgradeSuit", "Name": "utilitysuit_class3", "SuitID": 11,
                "Class": 3}, p.core.state)
    assert p.left(p.plan(mine), "MAVERICK_SUIT_GRADE_2_3") == 0
    assert p.left(p.plan(overall), "MAVERICK_SUIT_GRADE_2_3") == 1


def test_work_seen_in_preload_is_not_credited_twice_and_new_items_are_not_work():
    p = _plugin([BUY_SUIT])
    pid = p.add({"name": "All", "recipes": {"MAVERICK_SUIT_GRADE_2_3": 2}})
    p.core.state.in_preload = True
    p.on_event({"event": "UpgradeSuit", "Name": "utilitysuit_class3", "SuitID": 11,
                "Class": 3}, p.core.state)
    assert p.left(p.plan(pid), "MAVERICK_SUIT_GRADE_2_3") == 2
    p.core.state.in_preload = False
    p.on_event({"event": "BuySuit", "Name": "UtilitySuit_Class3", "SuitID": 12,
                "SuitMods": []}, p.core.state)
    assert p.left(p.plan(pid), "MAVERICK_SUIT_GRADE_2_3") == 1


def test_marking_by_hand_and_undo():
    p = _plugin()
    pid = p.add({"name": "W", "recipes": {"SCOPE": 1}})
    assert p.mark(pid, "SCOPE") and not p.mark(pid, "SCOPE")
    assert p.left(p.plan(pid), "SCOPE") == 0
    assert p.undo() == "Scope"
    assert p.left(p.plan(pid), "SCOPE") == 1 and p.undo() == ""


def test_plans_survive_a_restart():
    p = _plugin()
    pid = p.add({"name": "W", "recipes": {"SCOPE": 1}})
    p.mark(pid, "SCOPE")
    q = _plugin()
    q.storage = p.storage
    q._data = None
    assert q.left(q.plan(pid), "SCOPE") == 0


def test_a_loadout_entry_is_filed_against_the_one_item_of_its_model():
    p = _plugin([BUY_GUN])
    assert p.guess_scope({"base": "wpn_m_assaultrifle_laser_fauto"}) == "weapon:21"
    p.gear.apply(dict(BUY_GUN, SuitModuleID=22))
    model = "model:wpn_m_assaultrifle_laser_fauto"
    assert p.guess_scope({"base": "wpn_m_assaultrifle_laser_fauto"}) == model
    scopes = [s for s, _l in p.candidates({"base": "wpn_m_assaultrifle_laser_fauto"})]
    assert scopes[:2] == ["all", model] and set(scopes[2:4]) == {"weapon:21", "weapon:22"}


def test_demands_price_the_rolls_left():
    p = _plugin()
    pid = p.add({"name": "W", "recipes": {"SCOPE": 2}})
    p.mark(pid, "SCOPE")
    (d,) = p.demands()
    assert d.foot == RECIPES["SCOPE"]["mats"]


# ── Unlocks ───────────────────────────────────────────────────────────────────

def _state(**progress):
    return SimpleNamespace(pilot_engineer_ranks=[
        {"name": n, "progress_stage": s} for n, s in progress.items()])


def test_nothing_is_owed_until_the_game_sends_progress():
    assert unlocks.remaining(SimpleNamespace(pilot_engineer_ranks=[])) == []


def test_stages_close_the_requirements_they_meet():
    left = {x.engineer.name: x for x in unlocks.remaining(
        _state(**{"The Sarge": "Invited", "Kit Fowler": "Known",
                  "Felicity Farseer": "Unlocked"}))}
    assert "Felicity Farseer" not in left
    assert [n.stage for n in left["The Sarge"].needs] == ["unlock"]
    assert [n.stage for n in left["Kit Fowler"].needs] == ["unlock"]
    assert left["Yarden Bond"].progress == ""
    assert {n.stage for n in left["Yarden Bond"].needs} == {"discover", "unlock"}


def test_every_unlock_material_is_one_the_tables_name():
    for e in ENGINEERS.values():
        for n in e.needs:
            if n.kind == "onfoot":
                assert all(i in KINDS for i in n.items), (e.name, n.items)
            assert n.stage in ("discover", "meet", "unlock")


# ── Required, Short, Surplus ──────────────────────────────────────────────────

def _core(**state):
    s = SimpleNamespace(materials_raw={}, materials_manufactured={}, materials_encoded={},
                        engineering_locker={"components": {}, "items": {}, "consumables": {},
                                            "data": {}},
                        pilot_engineer_ranks=[], cargo_items={})
    for k, v in state.items():
        setattr(s, k, v)
    return SimpleNamespace(state=s, _plugins={})


def test_unlock_materials_are_required_and_the_rest_is_surplus():
    names = {n: "Unlocked" for n in ENGINEERS if n != "The Sarge"}
    core = _core(materials_encoded={"shieldpatternanalysis": {"count": 60,
                                                              "name_local": "Aberrant"}},
                 pilot_engineer_ranks=[{"name": n, "progress_stage": s}
                                       for n, s in dict(names, **{"The Sarge": "Invited"}).items()])
    rows = {r.key: r for r in mat_need.table(core)["encoded"]}
    r = rows["shieldpatternanalysis"]
    assert (r.have, r.required, r.short, r.surplus) == (60, 50, 0, 10)


def test_a_group_takes_from_what_is_held_first():
    d = mat_need.Demand("x", groups=[(("Culinary Recipes", "Cocktail Recipes"), 10)])
    held = {"cocktailrecipes": {"count": 7, "name_local": "Cocktail Recipes"}}
    core = _core(engineering_locker={"components": {}, "consumables": {}, "items": {},
                                     "data": held})
    import core.mat_need as M
    orig = M.demands
    M.demands = lambda c: [d]
    try:
        rows = {r.name: r for r in M.table(core)["data"]}
    finally:
        M.demands = orig
    assert rows["Cocktail Recipes"].required == 7
    assert rows["Culinary Recipes"].required == 3 and rows["Culinary Recipes"].short == 3


# ── The windows ───────────────────────────────────────────────────────────────

def test_the_windows_draw_plans_unlocks_and_the_armory():
    p = _plugin([BUY_SUIT, BUY_GUN])
    pid = p.add({"name": "Mav", "recipes": {"MAVERICK_SUIT_GRADE_2_3": 1}}, "suit:11")
    core = _core(pilot_engineer_ranks=[{"name": "Domino Green", "progress_stage": "Known"}])
    core._plugins["onfoot"] = p
    foot = EW.onfoot_tab(core)
    assert ("hdr", "Mav · Maverick Suit G2") in foot.rows
    assert any(r[0] == "cells" and len(r) > 4 and r[4] == f"roll:{pid}:MAVERICK_SUIT_GRADE_2_3"
               for r in foot.rows)
    un = EW.unlocks_tab(core)
    assert any(r[0] == "kv" and r[1] == "Domino Green" for r in un.rows)
    arm = CW.armory(core)
    assert ("hdr", "Suits · 1") in arm.rows and ("hdr", "Weapons · 1") in arm.rows


def test_edam_can_import_and_mark_rolls():
    from core import panel_actions
    p = _plugin()
    core = _core()
    core._plugins["onfoot"] = p
    msg = panel_actions.run(core, "engineering.onfoot", "import",
                            text=_link("wishlist", {"items": [{"recipeName": "SCOPE"}]}))
    assert msg["ok"]
    (pid, _plan), = p.plans()
    assert panel_actions.run(core, "engineering.onfoot", f"roll:{pid}:SCOPE")["ok"]
    assert panel_actions.run(core, "engineering.onfoot", "undo")["ok"]


# ── one plan at a time, and plans for models ──────────────────────────────────

def test_a_plan_for_a_model_not_owned_is_credited_once_one_is():
    p = _plugin()
    pid = p.new_plan("", "tacticalsuit", 3, 5, ["EXTRA_AMMO_CAPACITY"])
    assert p.plan(pid)["scope"] == "model:tacticalsuit"
    assert p.plan(pid)["recipes"] == {"DOMINATOR_SUIT_GRADE_3_4": 1,
                                      "DOMINATOR_SUIT_GRADE_4_5": 1, "EXTRA_AMMO_CAPACITY": 1}
    assert p.scope_label("model:tacticalsuit") == "any Dominator Suit (not owned)"
    assert p.new_plan("", "tacticalsuit", 5, 5) == ""
    p.on_event({"event": "BuySuit", "Name": "TacticalSuit_Class3", "SuitID": 31,
                "SuitMods": []}, p.core.state)
    p.on_event({"event": "UpgradeSuit", "Name": "tacticalsuit_class4", "SuitID": 31,
                "Class": 4}, p.core.state)
    assert p.left(p.plan(pid), "DOMINATOR_SUIT_GRADE_3_4") == 0
    assert p.scope_label("model:tacticalsuit") == "any Dominator Suit"


def test_mods_offered_fit_the_model():
    p = _plugin()
    gun = dict(p.mod_choices("wpn_m_assaultrifle_laser_fauto"))
    assert "GREATER_RANGE_LASER" in gun and "GREATER_RANGE_KINETIC" not in gun
    assert "EXTRA_AMMO_CAPACITY" in dict(p.mod_choices("tacticalsuit"))
    assert "GREATER_RANGE_LASER" not in dict(p.mod_choices("tacticalsuit"))


def test_the_tab_shows_one_plan_or_every_plans_materials():
    p = _plugin([BUY_SUIT])
    a = p.add({"name": "Mav", "recipes": {"MAVERICK_SUIT_GRADE_2_3": 1}}, "suit:11")
    b = p.add({"name": "Scope", "recipes": {"SCOPE": 1}})
    core = _core()
    core._plugins["onfoot"] = p
    assert [k for k, _l in EW.foot_choices(core)] == ["all", a, b]
    assert p.selected() == b
    tab = EW.onfoot_tab(core)
    assert tab.rows[0][1].startswith("Scope")
    named = {r[1] for r in tab.rows if r[0] == "cells"}
    assert named >= set(RECIPES["SCOPE"]["mats"])
    assert not named & (set(RECIPES["MAVERICK_SUIT_GRADE_2_3"]["mats"])
                        - set(RECIPES["SCOPE"]["mats"]))
    p.select("all")
    rows = EW.onfoot_tab(core).rows
    assert rows[0] == ("hdr", "All Plan Materials · 2 plans")
    cells = {r[1]: r[2] for r in rows if r[0] == "cells"}
    want = dict(RECIPES["SCOPE"]["mats"])
    for m, c in RECIPES["MAVERICK_SUIT_GRADE_2_3"]["mats"].items():
        want[m] = want.get(m, 0) + c
    assert set(cells) == set(want)
    some = next(iter(want))
    assert cells[some][:3] == ["0", str(want[some]), str(want[some])]

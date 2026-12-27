"""
Planning without leaving EDLD: technology broker unlocks and syntheses,
counted off as the journal shows them and counted in Required; on-foot
recipes picked by hand; a slot's blueprint set on a ship's target; and what
a bartender last paid for an on-foot item.
"""
from __future__ import annotations

import json
import threading
from types import SimpleNamespace

from core import mat_need
from core.windows import engineering as EW
from data.crafting import BROKER, SYNTHESIS


class _Store:
    def __init__(self):
        self.data = {}

    def read_json(self, purpose=None):
        return json.loads(json.dumps(self.data.get(purpose, {})))

    def write_json(self, data, purpose=None):
        self.data[purpose] = json.loads(json.dumps(data))


def _crafting():
    from components.crafting import CraftingPlugin
    p = CraftingPlugin.__new__(CraftingPlugin)
    p._lock = threading.Lock()
    p._data = None
    p._last = []
    p.storage = _Store()
    p.core = SimpleNamespace(gui_queue=None)
    return p


def _mats(d):
    return [{"Name": k, "Count": v} for k, v in d.items()]


LIVE = SimpleNamespace(in_preload=False)


def test_the_tables_name_journal_materials():
    from core import shipdata
    db = shipdata.load()
    for b in BROKER.values():
        assert all(db.material(k) for k in b["mats"])
    for grades in SYNTHESIS.values():
        for g in grades.values():
            assert all(db.material(k) for k in g["mats"])


def test_tables_match_what_the_journal_recorded():
    assert BROKER["Engineered Detailed Surface Scanner V1"]["mats"] == {
        "mechanicalscrap": 26, "germanium": 22, "mechanicalcomponents": 28, "niobium": 24}
    assert SYNTHESIS["FSD Injection"]["Premium"]["mats"] == {
        "carbon": 1, "germanium": 1, "arsenic": 1, "niobium": 1, "yttrium": 1, "polonium": 1}
    assert SYNTHESIS["Limpets"]["Basic"]["mats"] == {"iron": 10, "nickel": 10}


def test_a_synthesis_is_counted_off_by_its_materials():
    p = _crafting()
    pid = p.add("synthesis", "FSD Injection", "Basic", 3)
    assert p.add("synthesis", "FSD Injection", "Basic", 2) == pid
    p.on_event({"event": "Synthesis", "Name": "FSD Basic",
                "Materials": _mats({"carbon": 1, "vanadium": 1, "germanium": 1})}, LIVE)
    p.on_event({"event": "Synthesis", "Name": "FSD Premium",
                "Materials": _mats(SYNTHESIS["FSD Injection"]["Premium"]["mats"])}, LIVE)
    (_pid, plan), = p.plans()
    assert plan["count"] == 5 and p.left(plan) == 4


def test_a_broker_unlock_is_counted_off_and_takes_commodities():
    p = _crafting()
    p.add("broker", "Guardian FSD Booster")
    mats, comms = p.needs()
    assert mats["guardian_powercell"] == 21 and comms == {"HN Shock Mount": 8}
    p.on_event({"event": "TechnologyBroker",
                "Materials": _mats(BROKER["Guardian FSD Booster"]["mats"]),
                "Commodities": [{"Name": "hnshockmount", "Count": 8}]}, LIVE)
    assert p.needs() == ({}, {})


def test_a_synthesis_the_journal_records_differently_is_learned():
    p = _crafting()
    p._learn("Limpet Basic", {"iron": 8, "nickel": 8})
    assert p.cost("synthesis", "Limpets", "Basic")[0] == {"iron": 8, "nickel": 8}
    p._learn("Limpet Basic", {"iron": 10, "nickel": 10})
    assert p._store()["learned"]["Limpets"]["Basic"] == {"iron": 8, "nickel": 8}


def test_marking_by_hand_and_undo():
    p = _crafting()
    pid = p.add("synthesis", "Limpets", "Basic", 1)
    assert p.mark(pid) and not p.mark(pid)
    assert p.undo() == "Limpets (Basic)" and p.undo() == ""


def _core(**state):
    s = SimpleNamespace(materials_raw={"iron": {"count": 5}}, materials_manufactured={},
                        materials_encoded={}, engineering_locker={}, pilot_engineer_ranks=[],
                        cargo_items={})
    for k, v in state.items():
        setattr(s, k, v)
    return SimpleNamespace(state=s, _plugins={})


def test_crafting_counts_in_required_and_draws_its_tab():
    p = _crafting()
    pid = p.add("synthesis", "Limpets", "Basic", 2)
    core = _core()
    core._plugins["crafting"] = p
    iron = next(r for r in mat_need.table(core)["raw"] if r.key == "iron")
    assert (iron.required, iron.short) == (20, 15)
    tab = EW.crafting_tab(core)
    assert ("hdr", "Synthesis") in tab.rows
    assert any(r[0] == "cells" and len(r) > 4 and r[4] == f"craft:{pid}" for r in tab.rows)
    assert any(r[0] == "note" and "15× Iron" in r[1] for r in tab.rows)


def test_edam_can_mark_and_undo_crafting():
    from core import panel_actions
    p = _crafting()
    pid = p.add("synthesis", "Limpets", "Basic", 1)
    core = _core()
    core._plugins["crafting"] = p
    assert panel_actions.run(core, "engineering.crafting", f"craft:{pid}")["ok"]
    assert panel_actions.run(core, "engineering.crafting", "undo")["ok"]


# ── on foot ───────────────────────────────────────────────────────────────────

def _onfoot():
    from components.onfoot import OnFootPlugin
    from core import armory
    p = OnFootPlugin.__new__(OnFootPlugin)
    p._lock = threading.Lock()
    p.gear = armory.Gear()
    p._data = None
    p._last = []
    p._ready = True
    p.storage = _Store()
    p.core = SimpleNamespace(gui_queue=None)
    return p


def test_recipes_picked_by_hand_make_or_extend_a_plan():
    p = _onfoot()
    pid = p.add_recipe(None, "SCOPE", 2, "Snipers")
    assert p.add_recipe(pid, "SCOPE", 1) == pid
    assert p.add_recipe(pid, "NOT_A_RECIPE") == ""
    assert p.plan(pid)["recipes"] == {"SCOPE": 3} and p.plan(pid)["name"] == "Snipers"


def test_what_a_bartender_paid_is_kept_from_single_item_sales():
    p = _onfoot()
    assert p._price({"event": "SellMicroResources", "Price": 6000, "MicroResources": [
        {"Name": "opinionpolls", "Name_Localised": "Opinion Polls", "Count": 3}]})
    assert not p._price({"event": "SellMicroResources", "Price": 9000, "MicroResources": [
        {"Name": "a", "Count": 1}, {"Name": "b", "Count": 1}]})
    assert p.price("Opinion Polls") == 2000 and p.price("Push") is None


# ── a blueprint on a ship's target ────────────────────────────────────────────

class _Eng:
    def __init__(self):
        self.targets = {}

    def target(self, key):
        return self.targets.get(key)

    def set_target(self, key, build):
        self.targets[key] = build


def test_a_blueprint_makes_a_target_from_the_fitting(monkeypatch):
    fit = [{"slot": "FrameShiftDrive", "name_internal": "int_hyperdrive_size5_class5",
            "engineering": {}},
           {"slot": "PowerPlant", "name_internal": "int_powerplant_size5_class5",
            "engineering": {"BlueprintName": "PowerPlant_Boosted", "Level": 3, "Quality": 0.5}}]
    monkeypatch.setattr(EW, "current_fit", lambda core, sid: fit)
    monkeypatch.setattr(EW, "owned_ships", lambda core: [{"ship_id": 7, "type": "Python"}])
    eng = _Eng()
    core = SimpleNamespace(state=SimpleNamespace(), _plugins={"engineering": eng})
    slots = dict(EW.blueprint_slots(core, "ship:7"))
    assert "FrameShiftDrive" in slots and "PowerPlant" in slots
    bps, effs, now = EW.blueprint_options(core, "ship:7", "FrameShiftDrive")
    key = next(k for k, name, _top in bps if name == "Increased Range")
    eff = next(k for k, name in effs if name == "Mass Manager")
    assert EW.set_blueprint(core, "ship:7", "FrameShiftDrive", key, 5, eff)
    t = eng.targets["ship:7"]
    fsd = next(m for m in t["modules"] if m["slot"] == "FrameShiftDrive")
    assert fsd["engineering"] == {"BlueprintName": "FSD_LongRange", "Level": 5, "Quality": 1.0,
                                  "ExperimentalEffect": "special_fsd_heavy"}
    pp = next(m for m in t["modules"] if m["slot"] == "PowerPlant")
    assert pp["engineering"]["Level"] == 3


# ── export ────────────────────────────────────────────────────────────────────

BUILD = {"ship": "python", "name": "Fossor", "ident": "FS-01", "modules": [
    {"slot": "FrameShiftDrive", "item": "int_hyperdrive_size5_class5", "on": True,
     "priority": 0, "engineering": {"BlueprintName": "FSD_LongRange", "Level": 5,
                                    "Quality": 1.0, "ExperimentalEffect": "special_fsd_heavy"}},
    {"slot": "Slot01_Size6", "item": "int_cargorack_size6_class1", "on": True, "priority": 1}]}


def test_edsy_and_coriolis_links_read_back_as_the_same_build():
    from core import builds as B
    for url in (B.edsy_url(BUILD), B.coriolis_url(BUILD)):
        got, _warn = B.parse(url)
        assert got["ship"] == "python" and got["ident"] == "FS-01"
        assert [m["slot"] for m in got["modules"]] == ["FrameShiftDrive", "Slot01_Size6"]
        assert got["modules"][0]["engineering"]["ExperimentalEffect"] == "special_fsd_heavy"
    assert B.edsy_url(BUILD).startswith("https://edsy.org/#/I=")
    assert B.coriolis_url(BUILD).startswith("https://coriolis.io/import?data=")


def test_slef_carries_a_loadout_under_edlds_header():
    from core import builds as B
    (entry,) = json.loads(B.slef(BUILD))
    assert entry["header"]["appName"] == "EDLD"
    assert entry["data"]["event"] == "Loadout" and entry["data"]["Ship"] == "python"
    assert B.parse(B.slef(BUILD))[0]["modules"][1]["item"] == "int_cargorack_size6_class1"


def test_export_offers_the_fitting_and_the_target(monkeypatch):
    fit = [{"slot": "PowerPlant", "name_internal": "int_powerplant_size5_class5",
            "engineering": {"BlueprintName": "PowerPlant_Boosted", "Level": 3, "Quality": 0.5,
                            "Modifiers": [{"Label": "PowerCapacity", "Value": 30.1}]}}]
    monkeypatch.setattr(EW, "current_fit", lambda core, sid: fit)
    monkeypatch.setattr(EW, "owned_ships",
                        lambda core: [{"ship_id": 7, "type": "Python", "name": "Fossor"}])
    eng = _Eng()
    core = SimpleNamespace(state=SimpleNamespace(), _plugins={"engineering": eng})
    assert EW.export_choices(core, "ship:7") == [("current", "Current fitting")]
    eng.targets["ship:7"] = BUILD
    assert [w for w, _l in EW.export_choices(core, "ship:7")] == ["current", "target"]
    from core.builds import to_loadout
    lo = to_loadout(EW.export_build(core, "ship:7", "current"))
    assert lo["Ship"] == "python" and lo["Modules"][0]["Engineering"]["Modifiers"]


# ── consumables ───────────────────────────────────────────────────────────────

def test_consumables_are_an_assets_tab_not_a_material_page():
    from core.windows import commander as CW
    s = SimpleNamespace(
        engineering_locker={"consumables": {"healthpack": {"count": 4, "name_local": "Medkit"}}},
        engineering_backpack={"consumables": [{"name": "energycell", "count": 2}]})
    tab = CW.consumables(SimpleNamespace(state=s, _plugins={}))
    rows = {r[1]: r[2] for r in tab.rows if r[0] == "cells"}
    assert rows["Medkit"] == ["4", "—", "4"] and rows["Energy Cell"] == ["—", "2", "2"]
    assert rows["E-Breach"] == ["—", "—", "—"]
    assert "consumables" not in dict(EW.GRADES)
    assert any(t.id == "consumables" for t in CW.fleet_tabs(SimpleNamespace(
        state=SimpleNamespace(**vars(s)), _plugins={})))

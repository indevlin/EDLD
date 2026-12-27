"""Black markets for hazardous cargo, stolen or illegal somewhere: the ledger's flag,
what counts as aboard, the two Spansh lookups, and the Cargo tab."""
from __future__ import annotations

import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from components.black_market import STATE_FIELD, BlackMarketPlugin  # noqa: E402
from core.commodity_ledger import CommodityLedger  # noqa: E402


def _item(sym, illegal=None, mean=1000):
    it = {"id": 1, "Name": f"${sym}_name;", "Name_Localised": sym.title(), "Category": "$MARKET_category_legal_drugs;",
          "Category_Localised": "Legal drugs", "MeanPrice": mean}
    if illegal is not None:
        it["IllegalElsewhere"] = illegal
    return it


def test_ledger_records_illegal_somewhere(tmp_path):
    led = CommodityLedger(tmp_path / "c.csv")
    led.apply([_item("onionheadc", True), _item("gold", False), _item("coffee")])
    assert led.illegal_somewhere() == {"onionheadc"}
    again = CommodityLedger(tmp_path / "c.csv")
    again.load()
    assert again.illegal_somewhere() == {"onionheadc"}
    assert again.rows()["coffee"]["illegal_somewhere"] == ""
    assert again.rows()["gold"]["illegal_somewhere"] == "0", "listed and legal elsewhere: legal everywhere"
    # An older Market.json without the field leaves what is known alone.
    again.apply([_item("onionheadc")])
    assert again.illegal_somewhere() == {"onionheadc"}


def test_illegal_here_counts_and_unknown_goods_get_a_row(tmp_path):
    led = CommodityLedger(tmp_path / "c.csv")
    assert led.note_illegal(["BattleWeapons", "$slaves_name;"], when="2026-12-20T00:00:00Z") == 2
    assert led.illegal_somewhere() == {"battleweapons", "slaves"}
    assert led.rows()["slaves"]["illegal_seen"] == "2026-12-20T00:00:00Z"


def test_the_newest_word_wins_and_a_replay_cannot_undo_it(tmp_path):
    led = CommodityLedger(tmp_path / "c.csv")
    led.note_illegal(["tobacco"], when="2026-12-20T00:00:00Z")
    led.note_illegal(["tobacco"], illegal=False, when="2026-12-22T00:00:00Z")
    assert "tobacco" not in led.illegal_somewhere()
    led.note_illegal(["tobacco"], when="2026-12-21T00:00:00Z")
    assert "tobacco" not in led.illegal_somewhere(), "an older sale replayed later"
    led.note_illegal(["tobacco"], when="2026-12-23T00:00:00Z")
    assert "tobacco" in led.illegal_somewhere()


def test_an_illegal_sale_and_a_capi_market_are_sources(tmp_path):
    from components.cargo import CargoPlugin
    p = CargoPlugin.__new__(CargoPlugin)
    p._ledger = CommodityLedger(tmp_path / "c.csv")
    p._sell_mem = {"black_market": {}, "bartender": {}, "sort": {}}
    p._save_sell_memory = lambda: None
    p._note_paid({"event": "MarketSell", "timestamp": "2026-12-23T07:00:00Z", "Type": "tobacco",
                  "SellPrice": 4000, "IllegalGoods": True, "BlackMarket": True})
    p._note_paid({"event": "MarketSell", "timestamp": "2026-12-23T07:01:00Z", "Type": "gold", "SellPrice": 9})
    assert p._ledger.illegal_somewhere() == {"tobacco"}
    p.note_capi_market({"prohibited": ["Slaves", "BattleWeapons"],
                        "illegal_elsewhere": {"onionheadc": True, "tobacco": False}})
    assert p._ledger.illegal_somewhere() == {"slaves", "battleweapons", "onionheadc"}


def test_a_capi_station_market_reaches_the_ledger_and_a_carrier_does_not():
    from core.data import DataProvider
    calls = []
    dp = DataProvider.__new__(DataProvider)
    dp._plugin_call = lambda *a: calls.append(a)
    ext = _extractor(dp)
    state = types.SimpleNamespace(cargo_mean_prices={})
    commodity = {"name": "Tobacco", "displayName": "Tobacco", "sellPrice": 1, "buyPrice": 1, "meanPrice": 5000,
                 "illegalElsewhere": 1}
    ext._extract_market({"name": "Gabriel Enterprise", "id": 1, "outpostType": "starport",
                         "prohibited": {"128049213": "Slaves"}, "commodities": [commodity]}, state)
    ext._extract_market({"name": "X7Z-12T", "id": 2, "outpostType": "fleetcarrier", "prohibited": [],
                         "commodities": [commodity]}, state)
    notes = [a for a in calls if a[:2] == ("cargo", "note_capi_market")]
    assert notes == [("cargo", "note_capi_market", {"prohibited": ["Slaves"], "illegal_elsewhere": {"tobacco": True}})]


def _extractor(dp):
    from core.data import CAPISource
    ext = CAPISource.__new__(CAPISource)
    ext._dp = dp
    return ext


class _Spansh:
    def __init__(self, near, boom):
        self.near, self.boom, self.calls = near, boom, []

    def stations_near(self, coords, service="", size=30, max_ly=10000, filters=None):
        self.calls.append((service, filters))
        return self.boom if filters else self.near


def _core(tmp_path, cargo=None, srv=None, spansh=None):
    led = CommodityLedger(tmp_path / "c.csv")
    led.apply([_item("onionheadc", True), _item("harmasilversearum", True), _item("gold", False)])
    state = types.SimpleNamespace(
        cargo_items=cargo or {}, srv_cargo_items=srv or {}, pilot_system="Harma",
        pilot_star_pos=(1.0, 2.0, 3.0), in_preload=False, cargo_capacity=64,
        cargo_market_info={}, cargo_target_market={}, cargo_target_market_name="",
        cargo_mean_prices={}, srv_type="", vessel_mode="ship")
    core = types.SimpleNamespace(state=state, gui_queue=None,
                                 _plugins={"cargo": types.SimpleNamespace(_ledger=led), "spansh": spansh})
    bm = BlackMarketPlugin()
    bm.on_load(core)
    core._plugins["black_market"] = bm
    return core, bm


HOLD = {"onionheadc": {"count": 4, "stolen": False, "name_local": "Onionhead Gamma Strain"},
        "coffee": {"count": 2, "stolen": True, "name_local": "Coffee"},
        "gold": {"count": 10, "stolen": False, "name_local": "Gold"}}


def test_flagged_goods(tmp_path):
    _core_, bm = _core(tmp_path, cargo=HOLD, srv={"coffee": {"count": 1, "stolen": True, "name_local": "Coffee"}})
    got = {g["key"]: g for g in bm.flagged()}
    assert set(got) == {"onionheadc", "coffee"}
    assert got["coffee"]["tons"] == 3 and got["coffee"]["stolen"]
    assert got["onionheadc"]["illegal"] and not got["onionheadc"]["stolen"]


def test_nothing_to_hide_asks_nothing(tmp_path):
    sp = _Spansh([], [])
    _c, bm = _core(tmp_path, cargo={"gold": HOLD["gold"]}, spansh=sp)
    bm.tick(_c.state)
    assert sp.calls == [] and bm.result is None


def test_lookups(tmp_path):
    near = [{"name": "X7Z-12T", "type": "Drake-Class Carrier", "system_name": "Harma", "distance": 0},
            {"name": "Gabriel Enterprise", "type": "Coriolis Starport", "system_name": "Harma", "distance": 0,
             "distance_to_arrival": 1234.4, "has_large_pad": True, STATE_FIELD: "None"}]
    boom = [{"name": "Wrong One", "type": "Outpost", "system_name": "A", "distance": 3, STATE_FIELD: "War"},
            {"name": "Boom Town", "type": "Outpost", "system_name": "B", "distance": 9.25,
             "has_large_pad": False, STATE_FIELD: "Boom"}]
    sp = _Spansh(near, boom)
    core, bm = _core(tmp_path, cargo=HOLD, spansh=sp)
    bm._look("Harma")
    assert sp.calls == [("Black Market", None), ("Black Market", {STATE_FIELD: {"value": ["Boom"]}})]
    r = bm.result
    assert r["nearest"]["station"] == "Gabriel Enterprise", "carriers are left out"
    assert r["boom"]["station"] == "Boom Town", "a state Spansh was asked for is checked"
    assert r["state_known"] and not r.get("error")

    from core.windows.ship import cargo
    rows = cargo(core).rows
    i = next(n for n, row in enumerate(rows) if row[:2] == ("hdr", "Black markets"))
    assert rows[i + 1:] == [("kv", "Nearest", "here · Gabriel Enterprise · Harma · 1,234 ls", "val"),
                            ("kv", "Nearest (Boom)", "9.2 ly · Boom Town · B · no large pad", "val")], \
        "two lines and nothing else: no goods list, notes or footer"
    warn = {row[1]: row[3] for row in rows if row[0] == "cells"}
    assert warn["⚠ Coffee (stolen)"] == "val health-warn"
    assert warn["⚠ Onionhead Gamma Strain (illegal somewhere)"] == "val health-warn", \
        "illegal somewhere carries the mark too"
    assert warn["Gold"] == "val"


def test_no_state_field(tmp_path):
    near = [{"name": "Gabriel Enterprise", "type": "Coriolis Starport", "system_name": "Harma", "distance": 0}]
    sp = _Spansh(near, near)
    core, bm = _core(tmp_path, cargo=HOLD, spansh=sp)
    bm._look("Harma")
    assert bm.result["boom"] is None and not bm.result["state_known"]
    from core.windows.ship import cargo
    rows = cargo(core).rows
    assert ("kv", "Nearest (Boom)", "Spansh did not report faction states", "val") in rows


def test_tick_once_per_system(tmp_path):
    sp = _Spansh([], [])
    core, bm = _core(tmp_path, cargo=HOLD, spansh=sp)
    bm._look("Harma")
    n = len(sp.calls)
    bm.tick(core.state)
    assert len(sp.calls) == n, "the same system is not asked again"


def test_pending_reads_on_both_lines(tmp_path):
    core, bm = _core(tmp_path, cargo=HOLD)
    bm.result = {"system": "Harma", "pending": True}
    from core.windows.ship import cargo
    rows = cargo(core).rows
    assert ("kv", "Nearest", "looking up…", "val") in rows
    assert ("kv", "Nearest (Boom)", "looking up…", "val") in rows

"""
Career detail (core/career_detail.py): PowerPlay merits by power and what
earned them, refined tons followed until they leave, and the Career pages and
ship Combat role drawn from it.
"""
from __future__ import annotations

import types
from datetime import datetime, timedelta, timezone
from pathlib import Path

from core import career_detail as CD

ROOT = Path(__file__).resolve().parent.parent
T0 = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)


def _run(*events) -> dict:
    c = CD.CareerDetail()
    for i, ev in enumerate(events):
        ev = dict(ev)
        ev.setdefault("timestamp", (T0 + timedelta(seconds=i)).strftime("%Y-%m-%dT%H:%M:%SZ"))
        c.note(ev)
    return c.result()


def _e(name, **kw):
    return {"event": name, **kw}


def _refine(kind, n):
    return [_e("MiningRefined", Type=f"${kind}_name;")] * n


def _sell(kind, n, total, market=1, avg=0):
    return _e("MarketSell", MarketID=market, Type=kind, Count=n, TotalSale=total,
              AvgPricePaid=avg)


def _merits(power, gained, total):
    return _e("PowerplayMerits", Power=power, MeritsGained=gained, TotalMerits=total)


# ── PowerPlay ────────────────────────────────────────────────────────────────

def test_merits_after_a_sale_of_refined_goods_are_mining():
    r = _run(_e("FSDJump", StarSystem="Muri"), *_refine("platinum", 10),
             _e("Docked", MarketID=1, StationName="Port", StarSystem="Muri"),
             _sell("platinum", 10, 2_000_000), _merits("Archon Delaine", 500, 500))
    p = r["powerplay"]["Archon Delaine"]
    assert p["activity"] == {"Mining": 500} and p["systems"] == {"Muri": 500}


def test_a_sale_part_refined_part_bought_splits_its_merits():
    r = _run(*_refine("gold", 3), _e("MarketBuy", Type="gold", Count=7),
             _sell("gold", 10, 1_000_000, avg=50_000), _merits("Archon Delaine", 100, 100))
    assert r["powerplay"]["Archon Delaine"]["activity"] == {"Mining": 30, "Trade": 70}
    assert r["mining"]["sold"] == {"Gold": [3, 300_000]}
    assert r["trade"]["by_commodity"]["Gold"][0] == 7


def test_merits_after_refining_are_mining_and_after_a_jump_unknown():
    r = _run(*_refine("tritium", 1), _merits("Nakato Kaine", 10, 10),
             _e("FSDJump", StarSystem="Ega"), _merits("Nakato Kaine", 5, 15),
             _e("Bounty", Target="eagle", TotalReward=1000, VictimFaction="X"),
             _merits("Nakato Kaine", 20, 35))
    assert r["powerplay"]["Nakato Kaine"]["activity"] == {"Combat": 20, "Mining": 10,
                                                           "Unknown": 5}


def test_every_power_is_kept_with_its_rank_and_dates():
    r = _run(_e("PowerplayRank", Power="Li Yong-Rui", Rank=10),
             _e("Bounty", Target="eagle", TotalReward=1, VictimFaction="X"),
             _merits("Li Yong-Rui", 40, 40), _merits("Li Yong-Rui", 40, 40),
             _e("Powerplay", Power="Archon Delaine", Rank=103, Merits=0),
             _e("SearchAndRescue", Name="damagedescapepod", Count=1, Reward=1),
             _merits("Archon Delaine", 400, 400))
    pp = r["powerplay"]
    assert list(pp) == ["Archon Delaine", "Li Yong-Rui"]      # most merits first
    assert pp["Li Yong-Rui"]["merits"] == 40                  # the repeat is not counted
    assert pp["Li Yong-Rui"]["rank"] == 10 and pp["Archon Delaine"]["rank"] == 103
    assert pp["Archon Delaine"]["activity"] == {"Search and rescue": 400}
    assert pp["Li Yong-Rui"]["first"] <= pp["Li Yong-Rui"]["last"]


# ── refined tons ─────────────────────────────────────────────────────────────

def test_mined_tons_sold_never_exceed_tons_refined():
    r = _run(*_refine("silver", 5), _e("MarketBuy", Type="silver", Count=500),
             _sell("silver", 505, 25_250_000, avg=40_000))
    assert r["mining"]["sold"]["Silver"][0] == 5
    assert r["trade"]["by_commodity"]["Silver"][0] == 500
    assert r["mining"]["outcomes"] == {"Sold": 5}


def test_tons_through_a_carrier_and_back_are_still_mined():
    r = _run(*_refine("platinum", 20),
             _e("Docked", MarketID=99, StationName="VECTURA", StationType="FleetCarrier"),
             _e("CargoTransfer", Transfers=[{"Type": "platinum", "Count": 20,
                                             "Direction": "tocarrier"}]),
             _e("Undocked"), _e("Docked", MarketID=99, StationName="VECTURA"),
             _e("CargoTransfer", Transfers=[{"Type": "platinum", "Count": 12,
                                             "Direction": "toship"}]),
             _e("Docked", MarketID=5, StationName="Port"), _sell("platinum", 12, 2_400_000))
    m = r["mining"]
    assert m["sold"]["Platinum"] == [12, 2_400_000]
    assert m["outcomes"] == {"Sold": 12, "In a carrier now": 8}


def test_rhino_tons_reach_the_ship_and_cargo_follows_a_ship_swap():
    r = _run(_e("LaunchSRV", SRVType="testbuggy"), *_refine("bastnasite", 4),
             _e("CargoTransfer", Transfers=[{"Type": "bastnasite", "Count": 4,
                                             "Direction": "toship"}]),
             _e("Cargo", Vessel="SRV", Count=0), _e("DockSRV", SRVType="testbuggy"),
             _e("ShipyardSwap", ShipType="panthermkii", ShipID=36),
             _e("Loadout", Ship="panthermkii", ShipID=36), _sell("bastnasite", 4, 600_000))
    m = r["mining"]
    assert m["by_vessel"] == {"Rhino (SRV)": 4}
    assert m["outcomes"] == {"Sold": 4}


def test_tons_that_leave_otherwise_are_counted_where_they_went():
    r = _run(*_refine("tritium", 30), *_refine("painite", 5), *_refine("osmium", 2),
             _e("CarrierDepositFuel", CarrierID=99, Amount=25, Total=500),
             _e("EjectCargo", Type="painite", Count=1),
             _e("MissionCompleted", Name="Mission_Mining_name", Commodity="$Tritium_Name;",
                Count=5, Faction="F", Reward=1),
             _e("Cargo", Vessel="Ship", Count=4, Inventory=[{"Name": "painite", "Count": 3}]))
    assert r["mining"]["outcomes"] == {"Handed to missions": 5, "Carrier fuel": 25,
                                       "Ejected": 1, "No longer aboard": 3, "Aboard now": 3}
    assert sum(r["mining"]["outcomes"].values()) == sum(r["mining"]["refined"].values())


def test_tons_aboard_a_ship_lost_are_lost():
    r = _run(*_refine("gold", 6), _e("Died", KillerShip="python"), _sell("gold", 6, 1))
    assert r["mining"]["outcomes"] == {"Lost with the vessel": 6}
    assert r["counts"]["ships_lost"] == 1


# ── combat and the rest ──────────────────────────────────────────────────────

def test_kills_are_kept_apart_by_where_the_commander_was():
    r = _run(_e("FSDJump", StarSystem="Bhutatani"),
             _e("Bounty", Target="eagle", TotalReward=40_000, VictimFaction="Gang"),
             _e("FactionKillBond", Reward=100, AwardingFaction="Side", VictimFaction="Other"),
             _e("Disembark", OnPlanet=True),
             _e("Bounty", Target="rangedsuitai_class3",
                Target_Localised="$RangedSuitAI_Class1_Name;", TotalReward=5_000,
                VictimFaction="Gang"),
             _e("Bounty", Target="citizensuitai_scientific", Target_Localised="Researcher",
                TotalReward=500, VictimFaction="Gang"),
             _e("Died", KillerShip="assaultsuitai_class2"),
             _e("Resurrect"), _e("LaunchSRV", SRVType="combat_multicrew_srv_01"),
             _e("Bounty", Target="skimmer", TotalReward=100, VictimFaction="Gang"))
    sc, g = r["ship_combat"], r["ground"]
    assert sc["by_system"] == {"Bhutatani": [1, 40_000]} and list(sc["by_type"]) == ["Eagle"]
    assert sc["bonds_by_system"] == {"Bhutatani": [1, 100]}
    assert g["by_npc"] == {"Researcher": 1, "Sharpshooter": 1}
    assert g["by_grade"] == {3: 1, 0: 1}
    assert g["deaths"] == {"Commando G2": 1}
    assert sum(v[0] for v in g["srv_kills"].values()) == 1
    assert r["counts"].get("ships_lost") is None


def test_mission_kinds_read_as_words():
    assert CD.mission_kind("Mission_MassacreWing_name") == "Massacre (wing)"
    assert CD.mission_kind("Mission_AltruismCredits_Bust_name") == "Donation"
    assert CD.mission_kind("Mission_OnFoot_AssassinationIllegal_MB_name") == \
        "On foot: Assassination (illegal)"


def test_trade_goes_to_the_market_it_was_sold_at():
    r = _run(_e("Docked", MarketID=7, StationName="Zero Squared", StarSystem="HIP 74116"),
             _e("MarketBuy", Type="superconductors", Count=10),
             _sell("superconductors", 10, 100_000, market=7, avg=6_000))
    assert r["trade"]["by_station"] == {"Zero Squared · HIP 74116": 40_000}


def test_the_detail_reads_only_the_events_it_names():
    import ast
    import re
    src = (ROOT / "core" / "career_detail.py").read_text(encoding="utf-8")
    names = set(re.findall(r'\bname\s*==\s*"([A-Za-z]+)"', src))
    for m in re.finditer(r'\bname\s+in\s*\(([^)]*)\)', src, re.S):
        names |= set(re.findall(r'"([A-Za-z]+)"', m.group(1)))
    names |= set(CD.PP_CAUSE) | set(CD.PP_BREAK) | set(CD.MODE_EVENTS)
    assert names <= set(CD.EVENTS), sorted(names - set(CD.EVENTS))
    from components.journal_history import HISTORY_EVENTS
    assert set(CD.EVENTS) <= set(HISTORY_EVENTS)
    ast.parse(src)


def test_the_scan_keeps_the_detail(tmp_path, monkeypatch):
    from tests.test_career_carrier import _ev, _scan
    monkeypatch.setenv("EDLD_JOURNAL_INDEX", "memory")
    r = _scan(tmp_path, [
        _ev("MiningRefined", "2026-11-20T10:00:00Z", Type="$gold_name;"),
        _ev("MarketSell", "2026-11-20T10:05:00Z", MarketID=1, Type="gold", Count=1,
            TotalSale=50_000, AvgPricePaid=0),
        _ev("PowerplayMerits", "2026-11-20T10:05:01Z", Power="Archon Delaine",
            MeritsGained=30, TotalMerits=30),
    ])
    assert r["detail"]["powerplay"]["Archon Delaine"]["activity"] == {"Mining": 30}


# ── the windows ──────────────────────────────────────────────────────────────

def _core_with(results):
    import threading
    from core.state import MonitorState
    hist = types.SimpleNamespace(scan_done=threading.Event(), results=results)
    hist.scan_done.set()
    st = MonitorState()
    st.pp_power = "Archon Delaine"
    return types.SimpleNamespace(state=st, _plugins={"journal_history": hist},
                                 active_session=None)


def test_powerplay_page_puts_the_current_power_first():
    from core.windows import career
    detail = _run(*_refine("platinum", 1), _sell("platinum", 1, 1),
                  _merits("Archon Delaine", 10, 10),
                  _e("Bounty", Target="eagle", TotalReward=1, VictimFaction="X"),
                  _merits("Nakato Kaine", 900, 900))
    pages = {p.id: p for p in career.tabs(_core_with({"detail": detail}))[1].pages}
    heads = [r[1] for r in pages["powerplay"].rows if r[0] == "hdr"]
    assert heads.index("Archon Delaine · current") < heads.index("Nakato Kaine")
    tiles = {c: v for v, c, _cl in pages["mining"].rows[0][1]}
    assert tiles["Refined"] == "1 t"


def test_ship_combat_role_draws_the_session():
    from components.combat import CombatPlugin
    from core.windows import combat
    p = CombatPlugin.__new__(CombatPlugin)
    p._reset_counters()
    p.mode = "ship"
    st = types.SimpleNamespace(pilot_system="LTT 2963")
    for i, (target, cr) in enumerate((("eagle", 40_000), ("eagle", 30_000), ("python", 90_000))):
        p._tally({"event": "Bounty", "Target": target, "TotalReward": cr,
                  "VictimFaction": "Brotherhood", "_logtime": T0 + timedelta(minutes=2 * i)}, st)
    p._tally({"event": "Disembark", "_logtime": T0}, st)
    p.mode = "foot"
    p._tally({"event": "Bounty", "Target": "assaultsuitai_class1", "TotalReward": 500,
              "VictimFaction": "Brotherhood", "_logtime": T0}, st)
    p._duration_seconds = lambda: 3600.0
    core = types.SimpleNamespace(_plugins={"combat": p})
    rows = combat.session(core, now=T0 + timedelta(minutes=5)).rows
    tiles = {c: v for v, c, _cl in rows[0][1]}
    assert tiles["Kills"] == "3 · 3.0 /hr"
    assert tiles["Average between kills"] == "2 m 00 s"
    kv = {r[1]: r[2] for r in rows if r[0] == "kv"}
    assert kv["Last 15 minutes"].startswith("3 ")
    cells = {r[1]: r[2] for r in rows if r[0] == "cells"}
    assert cells["Eagle"][0] == "2" and cells["Brotherhood"] == ["3"]
    foot = combat.surface_rows(core, "foot", now=T0)
    assert any(r[0] == "cells" and r[1] == "Commando" for r in foot)
    from core.windows import wire
    assert {"combat.session", "combat.recent"} <= {x["id"] for x in wire.panels(core)}

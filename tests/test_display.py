"""
EDCARS DISPLAY (core/display.py): List or Panels, the grouping every front
end draws from, the rows' tiles, pairs and bars on the wire, and the switch in
Options.
"""
from __future__ import annotations

import pytest

from core import display as D
from core.windows import R, table_rows, wire_rows


def test_the_setting_reads_list_or_panels():
    assert D.display_of({}) == D.LIST
    assert D.display_of({"Display": "Panels"}) == D.PANELS
    assert D.display_of({"Display": "grid"}) == D.LIST
    from core.config import CFG_DEFAULTS_UI
    assert CFG_DEFAULTS_UI[D.DISPLAY_KEY] == D.LIST


def test_only_declared_pairs_sit_side_by_side():
    rows = [R.tiles([("1", "a")]), R.kv("loose", 1),
            R.hdr("A"), R.kv("x", 1), R.hdr("B", beside=True), R.kv("y", 2),
            R.hdr("C", beside=True), R.kv("z", 3),
            R.hdr("D"), R.kv("w", 4), R.hdr("E"), R.kv("v", 5)]
    kinds = [b[0] for b in D.blocks(rows)]
    assert kinds == ["tiles", "rows", "pair", "panel", "panel", "panel"]
    pair = D.blocks(rows)[2]
    assert [r[1] for r in pair[1]] == ["A", "x"] and [r[1] for r in pair[2]] == ["B", "y"]
    # C is marked beside, but its neighbour is already paired: it stands alone.
    assert D.blocks(rows)[3][1][0][1] == "C"


def test_a_heading_with_nothing_under_it_before_tiles_is_a_line():
    assert [b[0] for b in D.blocks([R.hdr("Page"), R.tiles([("1", "a")])])] == ["rows", "tiles"]


def test_list_draws_tiles_as_rows():
    assert D.list_rows([R.tiles([("39,204 t", "Refined")])]) == [("kv", "Refined", "39,204 t", "val")]


def test_bars_are_shares_of_the_largest_and_go_on_the_wire():
    rows = table_rows("Top", "System", ("t",), [("A", ["40"], 40), ("B", ["10"], 10)], beside=True)
    assert rows[0] == ("hdr", "Top", "beside")
    wire = wire_rows(rows + [R.tiles([("1 t", "Refined", "val highlight")])])
    assert wire[0]["beside"] is True
    assert [w.get("bar") for w in wire if w["kind"] == "cells"] == [1.0, 0.25]
    assert wire[-1]["kind"] == "tiles" and wire[-1]["tiles"][0] == \
        {"value": "1 t", "label": "Refined", "tone": "accent"}


def test_every_career_pair_is_declared_beside_a_panel():
    """A page's beside headings each follow a panel, so each makes a pair."""
    import threading
    import types
    from core.state import MonitorState
    from core.windows import career
    hist = types.SimpleNamespace(scan_done=threading.Event(), results={
        "detail": {"ship_combat": {"by_system": {"A": [2, 10]}, "by_type": {"Eagle": [2, 10]},
                                   "by_faction": {"F": 2}}}})
    hist.scan_done.set()
    core = types.SimpleNamespace(state=MonitorState(), _plugins={"journal_history": hist},
                                 active_session=None)
    for page in career.tabs(core)[1].pages:
        for blk in D.blocks(page.rows):
            if blk[0] == "panel":
                assert len(blk[1][0]) < 3, f"{page.id}: {blk[1][0][1]} is marked beside but alone"


def test_the_header_says_the_display():
    import types
    from core.server.protocol import SnapshotBuilder as Snapshotter
    snap = Snapshotter.__new__(Snapshotter)
    snap.core = types.SimpleNamespace(cfg=types.SimpleNamespace(ui_cfg={"Display": "panels"}))
    assert snap.display() == {"id": "panels", "name": "Panels",
                              "displays": [{"id": "list", "name": "List"},
                                           {"id": "panels", "name": "Panels"}]}


def test_tui_offers_it_under_the_console():
    from pathlib import Path
    src = (Path(__file__).resolve().parent.parent / "tui" / "preferences.py").read_text()
    assert src.index("CONSOLE") < src.index("app-edcars-display") < src.index("app-theme\"")


def test_gui_draws_panels_and_switches_back():
    import os
    import threading
    import types
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    from core.state import MonitorState
    from gui import panels as P
    from gui.blocks.career import CareerBlock
    QApplication.instance() or QApplication([])
    hist = types.SimpleNamespace(scan_done=threading.Event(), results={
        "detail": {"mining": {"refined": {"Gold": 4}, "by_system": {"A": 3, "B": 1},
                              "by_vessel": {"Rhino (SRV)": 4}}}})
    hist.scan_done.set()
    core = types.SimpleNamespace(state=MonitorState(), _plugins={"journal_history": hist},
                                 active_session=None)
    try:
        P.set_active(D.PANELS)
        block = CareerBlock(core)
        block.refresh_data()
        pane = block._panes["mining"]
        kinds = [type(pane._lay.itemAt(i).widget()).__name__ for i in range(pane._lay.count() - 1)]
        assert kinds[0] == "TilesRow" and "PanelBlock" in kinds
        pair = next(pane._lay.itemAt(i).widget() for i in range(pane._lay.count() - 1)
                    if type(pane._lay.itemAt(i).widget()).__name__ == "PanelBlock"
                    and pane._lay.itemAt(i).widget()._pair)
        assert pair._lay.count() == 2
        P.set_active(D.LIST)
        block.redisplay()
        kinds = [type(pane._lay.itemAt(i).widget()).__name__ for i in range(pane._lay.count() - 1)]
        assert "PanelBlock" not in kinds and "TilesRow" not in kinds
    finally:
        P.set_active(D.LIST)


def test_tui_bars_are_block_characters():
    from tui.panels import bar_text
    assert bar_text(1.0, 4) == "████"
    assert bar_text(0.5, 4) == "██  "
    assert bar_text(0.0, 4) == "    "


#: Every pair the Career pages and the ship Combat role declare, by page: a
#: new pair is added here only once it is agreed that the two belong together.
PAIRS = {
    "summary": [("Earnings by activity (Frontier)", "Ranks")],
    "combat": [("Bounty kills by system", "Bounty kills by ship type"),
               ("Combat bonds by system", "Combat bonds by awarding faction")],
    "ground": [("Bounty kills on foot by type", "Bounty kills on foot by suit grade"),
               ("Deaths on foot", "Where deaths on foot happened"),
               ("SRV launches", "Bounty kills from an SRV")],
    "mining": [("Top 10 systems by volume", "Ship or Rhino"),
               ("Motherlodes found", "Limpets launched")],
    "explore": [("Jumps and distance by ship", "Stars jumped to"),
                ("Exobiology", "Systems sampled"),
                ("Species by value sold", "Genus analysed")],
    "trade": [("Trade profit by commodity", "Trade profit by market"),
              ("Lifetime earnings", "Lifetime spending")],
    "missions": [("Settlements approached", "Items collected on foot"),
                 ("Blueprints rolled", "Synthesis")],
    "powerplay": [("Archon Delaine: merits by activity", "Archon Delaine: merits by system")],
    "combat-role": [("Kills by ship type", "Victim factions")],
}


def _pairs(rows) -> list:
    return [(b[1][0][1], b[2][0][1]) for b in D.blocks(rows) if b[0] == "pair"]


def test_the_declared_pairs_are_the_agreed_ones():
    import threading
    import types
    from core.career_detail import CareerDetail
    from core.state import MonitorState
    from core.windows import career, combat
    from components.combat import CombatPlugin
    c = CareerDetail()
    evs = [{"event": "FSDJump", "StarSystem": "A", "JumpDist": 5},
           {"event": "StartJump", "JumpType": "Hyperspace", "StarClass": "K"},
           {"event": "Bounty", "Target": "eagle", "TotalReward": 5, "VictimFaction": "F"},
           {"event": "FactionKillBond", "Reward": 5, "AwardingFaction": "G"},
           {"event": "Disembark", "OnPlanet": True},
           {"event": "Bounty", "Target": "assaultsuitai_class1", "TotalReward": 5, "VictimFaction": "F"},
           {"event": "Died", "KillerShip": "rangedsuitai_class2"},
           {"event": "CollectItems", "Name": "x", "Count": 1},
           {"event": "ApproachSettlement", "Name": "S"},
           {"event": "Resurrect"}, {"event": "LaunchSRV", "SRVType": "testbuggy"},
           {"event": "Bounty", "Target": "skimmer", "TotalReward": 5, "VictimFaction": "F"},
           {"event": "DockSRV"},
           {"event": "MiningRefined", "Type": "$gold_name;"},
           {"event": "ProspectedAsteroid", "MotherlodeMaterial": "gold"},
           {"event": "LaunchDrone", "Type": "Prospector"},
           {"event": "ScanOrganic", "ScanType": "Analyse", "Genus": "g"},
           {"event": "SellOrganicData", "BioData": [{"Species": "s", "Value": 5}]},
           {"event": "Docked", "MarketID": 1, "StationName": "P"},
           {"event": "MarketBuy", "Type": "beer", "Count": 1},
           {"event": "MarketSell", "MarketID": 1, "Type": "beer", "Count": 1, "TotalSale": 9,
            "AvgPricePaid": 1},
           {"event": "EngineerCraft", "BlueprintName": "b"}, {"event": "Synthesis", "Name": "s"},
           {"event": "PowerplayMerits", "Power": "Archon Delaine", "MeritsGained": 5,
            "TotalMerits": 5}]
    for e in evs:
        c.note({**e, "timestamp": "2026-12-20T10:00:00Z"})
    hist = types.SimpleNamespace(scan_done=threading.Event(), results={
        "detail": c.result(),
        "finance": {"in": {"Trade": 9}, "out": {"Ships": 1}},
        "statistics": {"Trading": {"Market_Profits": 8}}})
    hist.scan_done.set()
    st = MonitorState()
    st.pp_power = "Archon Delaine"
    st.journal_ranks = {"combat": 1}
    core = types.SimpleNamespace(state=st, _plugins={"journal_history": hist},
                                 active_session=None)
    got = {p.id: _pairs(p.rows) for p in career.tabs(core)[1].pages}
    p = CombatPlugin.__new__(CombatPlugin)
    p._reset_counters()
    p.mode = "ship"
    p._tally({"event": "Bounty", "Target": "eagle", "TotalReward": 5, "VictimFaction": "F",
              "_logtime": None}, types.SimpleNamespace(pilot_system="A"))
    p._duration_seconds = lambda: 60.0
    got["combat-role"] = _pairs(combat.session(types.SimpleNamespace(_plugins={"combat": p})).rows)
    assert {k: v for k, v in got.items() if v} == PAIRS


def test_a_nested_heading_holds_only_its_indented_rows():
    from core.display import blocks
    from core.windows import R, wire_rows
    rows = [R.kv("ABC 1 e  Rocky  ◆5", "5.2K cr"),
            R.hdr("  5 bio · ✓", nested=True),
            R.text("    est. 7.7M–9.0M"),
            R.kv("    Bacterium Aurasus  ✓", "1.0M"),
            R.kv("ABC 1 f  Rocky  ◆4", "5.2K cr"),
            R.hdr("  4 bio · 0/4", nested=True),
            R.kv("    Recepta  (cond.)", "12.9M–16.2M"),
            R.kv("ABC 1 g  Icy", "6.1K cr"),
            R.kv("ABC 2 a  Rocky", "5.7K cr")]
    got = [(b[0], [r[1].strip() for r in b[1]]) for b in blocks(rows)]
    assert got == [
        ("rows", ["ABC 1 e  Rocky  ◆5"]),
        ("panel", ["5 bio · ✓", "est. 7.7M–9.0M", "Bacterium Aurasus  ✓"]),
        ("rows", ["ABC 1 f  Rocky  ◆4"]),
        ("panel", ["4 bio · 0/4", "Recepta  (cond.)"]),
        ("rows", ["ABC 1 g  Icy", "ABC 2 a  Rocky"])]
    wire = wire_rows(rows)
    assert wire[1] == {"label": "5 bio · ✓", "value": "", "kind": "sub", "nested": True}
    plain = [R.hdr("Ranks"), R.kv("Combat", "Elite")]
    assert blocks(plain) == [("panel", plain)] and "nested" not in wire_rows(plain)[0]


def test_an_ordinary_heading_still_takes_every_row():
    from core.display import blocks
    from core.windows import R
    rows = [R.hdr("Ranks"), R.kv("Combat", "Elite"), R.kv("Trade", "Elite")]
    assert blocks(rows) == [("panel", rows)]


def test_exploration_biology_is_a_nested_panel():
    from core.windows import is_nested
    from core.windows.exploration import bio_rows
    b = {"complete": True, "analysed": 1, "bio_signals": 1, "current": False, "value_min": 1,
         "value_max": 2, "value_max_possible": 0, "first_footfall": False, "first_footfall_mult": 1,
         "flora": [], "predicted_genera": [], "genera": [], "predicting": False}
    assert is_nested(bio_rows(b)[0])

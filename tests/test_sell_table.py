"""tests/test_sell_table.py — the sell table must quote the market it names.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.sell_table import (  # noqa: E402
    GALACTIC_LABEL,
    mineable_rows,
    is_carrier,
    render_columns,
    render_html,
    render_markdown,
    sell_table,
)


# ── Fixtures ──────────────────────────────────────────────────────────────────

class FakeState:
    """Only the fields cargo_price_context() and sell_table() actually read."""

    def __init__(self, **kw):
        self.cargo_market_info = kw.get("market", {}) or {}
        self.cargo_target_market = kw.get("target", {}) or {}
        self.cargo_target_market_name = kw.get("target_name", "")
        self.cargo_mean_prices = kw.get("mean_prices", {}) or {}
        self.cargo_price_galactic = kw.get("pinned", False)
        self.cargo_items = kw.get("cargo", {}) or {}
        self.srv_cargo_items = {}


def market(station, system, comms, station_type=""):
    return {
        "station_name": station,
        "star_system": system,
        "station_type": station_type,
        "commodities": comms,
    }


def comm(local, sell):
    return {"name_local": local, "sell_price": sell, "mean_price": 0}


LEDGER = {
    "gold":     {"name_localised": "Gold",     "mean_price": 47113},
    "platinum": {"name_localised": "Platinum", "mean_price": 55505},
    "silver":   {"name_localised": "Silver",   "mean_price": 36553},
    # No galactic average anywhere — carrier-only, as the real Titan Maw
    # samples are.
    "thargoidtissuesampletype10a": {
        "name_localised": "Titan Maw Deep Tissue Sample", "mean_price": 0},
}


# ── Carrier detection ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("station_type", [
    "FleetCarrier",          # Frontier, Market.json
    "fleetcarrier",
    "SquadronCarrier",       # the spelling this has to survive unverified
    "Drake-Class Carrier",   # Spansh
])
def test_every_spelling_of_carrier_is_a_carrier(station_type):
    assert is_carrier(station_type)


@pytest.mark.parametrize("station_type", [
    "Coriolis", "Outpost", "Orbis", "Ocellus", "AsteroidBase",
    "MegaShip", "SurfaceStation", "CraterPort", "OnFootSettlement", "", None,
])
def test_ordinary_stations_are_not_carriers(station_type):
    assert not is_carrier(station_type)


# ── Which market gets quoted ──────────────────────────────────────────────────

def test_nothing_docked_quotes_the_galactic_average():
    t = sell_table(FakeState(), LEDGER)
    assert t["mode"] == "galactic"
    assert t["source_label"] == GALACTIC_LABEL
    assert [r["name"] for r in t["rows"]] == ["Platinum", "Gold", "Silver"]


def test_a_docked_station_quotes_its_own_prices():
    st = FakeState(market=market("Al Saud Ring", "Borfor", {
        "gold": comm("Gold", 67390),
        "silver": comm("Silver", 4000),
    }))
    t = sell_table(st, LEDGER)
    assert t["mode"] == "station"
    assert "Al Saud Ring" in t["source_label"]
    assert [(r["name"], r["price"]) for r in t["rows"]] == [
        ("Gold", 67390), ("Silver", 4000)]


def test_a_target_market_outranks_the_station_underfoot():
    st = FakeState(
        market=market("Al Saud Ring", "Borfor", {"gold": comm("Gold", 67390)}),
        target=market("Jameson Memorial", "Shinrarta Dezhra",
                      {"gold": comm("Gold", 99999)}, station_type="Orbis"),
        target_name="Jameson Memorial | Shinrarta Dezhra",
    )
    t = sell_table(st, LEDGER)
    assert t["mode"] == "target"
    assert "Jameson Memorial" in t["source_label"]
    assert t["rows"][0]["price"] == 99999


def test_pinning_to_galactic_overrides_a_loaded_station():
    st = FakeState(market=market("Al Saud Ring", "Borfor",
                                 {"gold": comm("Gold", 67390)}),
                   pinned=True)
    t = sell_table(st, LEDGER)
    assert t["mode"] == "galactic"
    assert t["source_label"] == GALACTIC_LABEL


# ── Carriers are ignored ──────────────────────────────────────────────────────

def test_a_carrier_target_is_never_quoted():
    """Carrier markets are player-run and mobile; the table declines them and
    falls back.
    """
    st = FakeState(target=market("VECTURA", "Borfor",
                                 {"gold": comm("Gold", 1)},
                                 station_type="Drake-Class Carrier"),
                   target_name="VECTURA | Borfor")
    t = sell_table(st, LEDGER)
    assert t["mode"] == "galactic"
    assert t["rows"][0]["price"] == 55505


def test_an_empty_market_falls_through_to_galactic():
    """Docking at a carrier leaves cargo_market_info empty — the Market.json
    reader declines to record one — and an empty market is not a quote."""
    t = sell_table(FakeState(market=market("", "", {})), LEDGER)
    assert t["mode"] == "galactic"


# ── Ordering and content ──────────────────────────────────────────────────────

def test_rows_run_from_the_most_valuable_down():
    st = FakeState(market=market("X", "Y", {
        "a": comm("Alpha", 100), "b": comm("Bravo", 900),
        "c": comm("Charlie", 500),
    }))
    prices = [r["price"] for r in sell_table(st, LEDGER)["rows"]]
    assert prices == sorted(prices, reverse=True)


def test_ties_are_broken_by_name_so_the_file_does_not_churn():
    st = FakeState(market=market("X", "Y", {
        "b": comm("Bravo", 500), "a": comm("Alpha", 500),
    }))
    assert [r["name"] for r in sell_table(st, LEDGER)["rows"]] == ["Alpha", "Bravo"]


def test_a_commodity_with_no_price_is_left_out():
    """A zero answers no question this table is asked."""
    t = sell_table(FakeState(), LEDGER)
    assert "Titan Maw Deep Tissue Sample" not in [r["name"] for r in t["rows"]]


# ── NPC prices only ───────────────────────────────────────────────────────────

def test_a_station_price_no_npc_will_pay_is_left_out():
    """Stations quote a sell price for carrier-only goods and no NPC will
    honor it.  The real Titan Maw Deep Tissue Sample lists at 476,614 cr and
    would otherwise head the table at almost every station in the bubble."""
    st = FakeState(market=market("Al Saud Ring", "Borfor", {
        "thargoidtissuesampletype10a": comm("Titan Maw Deep Tissue Sample",
                                            476614),
        "gold": comm("Gold", 67390),
    }))
    rows = sell_table(st, LEDGER)["rows"]
    assert [r["name"] for r in rows] == ["Gold"]


def test_the_exclusion_matches_on_display_name_not_internal_symbol():
    """Frontier calls it thargoidtissuesampletype10a and Spansh does not;
    the display name is the only thing both sources agree on."""
    st = FakeState(target=market("Jameson Memorial", "Shinrarta Dezhra", {
        # Spansh's own key shape: display name, lowercased, spaces removed.
        "titanmawdeeptissuesample": comm("Titan Maw Deep Tissue Sample",
                                         476614),
        "gold": comm("Gold", 99999),
    }, station_type="Orbis"), target_name="Jameson Memorial | Shinrarta")
    assert [r["name"] for r in sell_table(st, LEDGER)["rows"]] == ["Gold"]


def test_a_commodity_with_a_real_average_is_kept_however_odd():
    """Only the absence of an average excludes.  Titan Deep Tissue Sample has
    one and sells to NPCs, and no rule here may confuse the two."""
    ledger = dict(LEDGER)
    ledger["titandeep"] = {"name_localised": "Titan Deep Tissue Sample",
                           "mean_price": 498523}
    st = FakeState(market=market("X", "Y", {
        "titandeep": comm("Titan Deep Tissue Sample", 391203),
    }))
    assert [r["name"] for r in sell_table(st, ledger)["rows"]] == \
        ["Titan Deep Tissue Sample"]


def test_demand_is_not_what_decides():
    """A station with no current demand still pays; only the absence of an
    NPC price at all excludes.
    """
    st = FakeState(market=market("X", "Y", {"gold": comm("Gold", 67390)}))
    assert len(sell_table(st, LEDGER)["rows"]) == 1


def test_an_empty_catalogue_excludes_nothing():
    """The exclusions are learned, so before anything is cataloged the table
    guesses at nothing and shows what the market says."""
    st = FakeState(market=market("X", "Y", {
        "thargoidtissuesampletype10a": comm("Titan Maw Deep Tissue Sample",
                                            476614),
    }))
    assert len(sell_table(st, {})["rows"]) == 1


def test_rows_carry_only_what_the_table_shows():
    t = sell_table(FakeState(), LEDGER)
    assert all(set(r) == {"name", "price", "mineable"} for r in t["rows"])


# ── Renderers ─────────────────────────────────────────────────────────────────

def test_markdown_heads_with_the_market_and_tables_the_rest():
    md = render_markdown(sell_table(FakeState(), LEDGER))
    assert md.startswith(f"# {GALACTIC_LABEL}\n")
    assert "| Commodity | Sell |" in md
    assert "| Platinum | 55,505 cr |" in md
    # Two columns and no more, on every row.
    for line in md.splitlines():
        if line.startswith("|"):
            assert line.count("|") == 3


def test_markdown_names_the_station_when_one_is_quoted():
    st = FakeState(market=market("Al Saud Ring", "Borfor",
                                 {"gold": comm("Gold", 67390)}))
    assert render_markdown(sell_table(st, LEDGER)).startswith("# Al Saud Ring")


def test_markdown_escapes_a_name_that_would_break_the_table():
    t = {"source_label": "X", "rows": [{"name": "Odd | Name", "price": 5}]}
    row = [l for l in render_markdown(t).splitlines() if "Odd" in l][0]
    assert "\\|" in row, "the name's own pipe is not escaped"
    # Three unescaped pipes: the two edges and the one column separator.
    assert len(re.findall(r"(?<!\\)\|", row)) == 3


def test_html_is_a_standalone_document_carrying_the_same_rows():
    html = render_html(sell_table(FakeState(), LEDGER))
    assert html.startswith("<!doctype html>")
    assert "</html>" in html
    assert f"<h1>{GALACTIC_LABEL}</h1>" in html
    assert "<td>Platinum</td>" in html
    assert "55,505 cr" in html
    assert len(re.findall(r"<tr><td>", html)) == 3


def test_html_escapes_markup_in_a_commodity_name():
    t = {"source_label": "<b>x</b>", "rows": [{"name": "<script>", "price": 1}]}
    html = render_html(t)
    assert "<script>" not in html
    assert "&lt;script&gt;" in html
    assert "<b>x</b>" not in html


def test_an_empty_table_still_renders_both_formats():
    empty = {"source_label": GALACTIC_LABEL, "rows": []}
    assert GALACTIC_LABEL in render_markdown(empty)
    assert "No prices available." in render_html(empty)
    assert render_columns(empty) == []


def test_all_three_surfaces_agree_on_the_same_table():
    """The popups and the files are rendered from one dict; a divergence here
    means a commander comparing them sees two different answers."""
    st = FakeState(market=market("Al Saud Ring", "Borfor", {
        "gold": comm("Gold", 67390), "silver": comm("Silver", 4000),
    }))
    t = sell_table(st, LEDGER)
    md, html, cols = render_markdown(t), render_html(t), render_columns(t)
    assert [c[0] for c in cols] == [r["name"] for r in t["rows"]]
    for name, price in cols:
        assert f"| {name} | {price} |" in md
        assert f"<td>{name}</td>" in html
        assert price in html


# ── The popups render it ──────────────────────────────────────────────────────

def _station_table(cargo=None):
    st = FakeState(market=market("Al Saud Ring", "Borfor", {
        "iridium": {"name_local": "Iridium", "sell_price": 542736, "mean_price": 1},
        "rhodplumsite": {"name_local": "Rhodplumsite", "sell_price": 444758, "mean_price": 1},
        "lowtemperaturediamond": {"name_local": "Low Temp. Diamonds", "sell_price": 350291, "mean_price": 1},
    }), cargo=cargo)
    return sell_table(st, LEDGER)


TABLE = _station_table({"rhodplumsite": {"count": 12, "name_local": "Rhodplumsite"},
                        "coffee": {"count": 2, "stolen": True, "name_local": "Coffee"}})
TAB_TITLES = ["Current Cargo", "Mining", "Rhining", "Commodities", "Bartender", "Black Market"]


def _render_modal(table, size=(110, 30), press=(), pane="cargo", sorts=None, saved=None):
    """Boot the modal inside a real Textual app against the real stylesheet.
    """
    import asyncio

    from textual.app import App

    from tui.sell_modal import SellModal
    from tui.theme import build_css

    out = {}

    class _Host(App):
        CSS = build_css("default")

    async def _run():
        app = _Host()
        async with app.run_test(size=size) as pilot:
            await app.push_screen(SellModal(table, sorts=sorts,
                                            on_sort=(lambda *a: saved.append(a)) if saved is not None else None))
            await pilot.pause()
            for key in press:
                await pilot.press(key)
                await pilot.pause()
            out["lines"] = ["".join(seg.text for seg in strip).rstrip()
                            for strip in app.screen._compositor.render_strips()]
            out["stack"] = list(app.screen_stack)
            # Scoped to one pane: every tab is composed, so an app-wide query
            # would compare cells across panes.
            box = app.screen.query_one(f"#sell-rows-{pane}")
            out["regions"] = {cls: [w.region for w in box.query(f".{cls}")] for cls in ("sell-name", "sell-price")}
            out["names"] = [str(w.render()) for w in box.query(".sell-name")]
            out["tabs"] = [str(t.label) for t in app.screen.query("Tab")]
            out["active"] = app.screen.query_one("#sell-tabs").active
            out["width"] = app.screen.size.width
    asyncio.run(_run())
    return out


def test_the_tui_popup_draws_the_heading_and_opens_on_current_cargo():
    out = _render_modal(TABLE)
    screen = "\n".join(out["lines"])
    assert "Al Saud Ring" in screen
    assert out["active"] == "sell-tab-cargo"
    assert "Rhodplumsite" in screen and "444,758 cr" in screen
    assert "⚠ Coffee" in screen, "stolen cargo stays marked"


def test_the_tui_tabs_are_named_ordered_and_counted():
    tabs = _render_modal(TABLE)["tabs"]
    assert [t.rsplit(" (", 1)[0] for t in tabs] == TAB_TITLES
    assert tabs[0] == "Current Cargo (2)"
    assert tabs[1] == "Mining (42)" and tabs[2] == "Rhining (37)"


def test_every_tab_opens_a_to_z():
    for tab in TABLE["tabs"]:
        names = [str(r.get("name") or r.get("item")).lstrip("⚠ ").lower() for r in tab["rows"]]
        assert names == sorted(names), tab["id"]


def test_mining_lists_what_the_market_does_not_buy_too():
    out = _render_modal(TABLE, press=["right"], pane="mining")
    assert out["active"] == "sell-tab-mining"
    assert "Painite" in out["names"], "a complete list, priced or not"
    screen = "\n".join(out["lines"])
    assert "Alexandrite" in screen and "—" in screen


def test_a_number_key_sorts_and_the_choice_is_reported():
    saved = []
    out = _render_modal(TABLE, press=["right", "2"], pane="mining", saved=saved)
    assert saved == [("mining", "price", True)], "a price heading sorts highest first"
    assert out["names"][:2] == ["Rhodplumsite", "Low Temp. Diamonds"]
    out = _render_modal(TABLE, press=["right", "2", "2"], pane="mining", saved=(saved := []))
    assert saved[-1] == ("mining", "price", False)


def test_a_remembered_sort_is_where_the_tab_opens():
    out = _render_modal(TABLE, press=["right"], pane="mining", sorts={"mining": ["price", True]})
    assert out["names"][:2] == ["Rhodplumsite", "Low Temp. Diamonds"]
    assert "Sell ▼" in "\n".join(out["lines"])


def test_no_tui_price_is_laid_out_off_screen():
    """Every price cell has to land inside the modal, not past its edge."""
    out = _render_modal(TABLE, press=["right"], pane="mining")
    assert out["regions"]["sell-price"], "no price cells were laid out at all"
    for region in out["regions"]["sell-price"]:
        assert region.right <= out["width"], (
            f"price cell ends at x={region.right}, screen is {out['width']}")
        assert region.width > 0


def test_the_tui_price_column_is_aligned():
    """All prices share one right edge."""
    rights = {r.right for r in _render_modal(TABLE, press=["right"], pane="mining")["regions"]["sell-price"]}
    assert len(rights) == 1, f"price column is ragged: {sorted(rights)}"


def test_the_tui_popup_says_how_to_close_and_sort():
    screen = "\n".join(_render_modal(TABLE)["lines"])
    assert "Ctrl+S" in screen and "1–4" in screen


def test_an_empty_hold_explains_itself_rather_than_showing_nothing():
    out = _render_modal(sell_table(FakeState(), {}))
    screen = "\n".join(out["lines"])
    assert GALACTIC_LABEL in screen
    assert "The hold is empty." in screen


def test_the_tui_modal_closes_on_both_of_its_keys():
    import asyncio

    from textual.app import App

    from tui.sell_modal import SellModal
    from tui.theme import build_css

    depths = {}

    class _Host(App):
        CSS = build_css("default")

    async def _run():
        for key in ("escape", "ctrl+s"):
            app = _Host()
            async with app.run_test(size=(70, 24)) as pilot:
                await app.push_screen(SellModal(TABLE))
                await pilot.pause()
                opened = len(app.screen_stack)
                await pilot.press(key)
                await pilot.pause()
                depths[key] = (opened, len(app.screen_stack))
    asyncio.run(_run())

    for key, (opened, closed) in depths.items():
        assert closed == opened - 1, f"{key} did not close the popup"


# ── The front ends are wired to it ────────────────────────────────────────────

def test_both_front_ends_bind_the_same_key_to_the_same_table():
    """The hotkey, the menu entry, and the action all have to agree, and both
    front ends have to reach the table through the same plugin call."""
    tui_src = (ROOT / "tui" / "app.py").read_text(encoding="utf-8")
    gui_src = (ROOT / "gui" / "app.py").read_text(encoding="utf-8")

    assert 'Binding("ctrl+s", "sell_table"' in tui_src
    assert "def action_sell_table" in tui_src
    assert 'QKeySequence("Ctrl+S")' in gui_src
    assert "def action_sell_table" in gui_src
    assert "view_menu.addAction(sell_act)" in gui_src, "no GUI menu entry"

    for src in (tui_src, gui_src):
        assert 'plugin_call("cargo", "sell_table")' in src, \
            "the front end builds its own table instead of asking for one"


def test_ctrl_s_is_not_already_spoken_for():
    """Ctrl+S is free in both front ends — EDLD saves nothing on demand — but
    a future binding could quietly shadow it."""
    tui_src = (ROOT / "tui" / "app.py").read_text(encoding="utf-8")
    assert tui_src.count('Binding("ctrl+s"') == 1
    gui_src = (ROOT / "gui" / "app.py").read_text(encoding="utf-8")
    assert gui_src.count('QKeySequence("Ctrl+S")') == 1


# ── The GUI popup ─────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def qapp():
    """One offscreen Qt application for the GUI tests in this module."""
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    QtWidgets = pytest.importorskip("PySide6.QtWidgets")
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    yield app


def test_the_gui_popup_draws_the_heading_and_six_tabs(qapp):
    from gui.sell_dialog import SellDialog
    dlg = SellDialog(None, TABLE, theme="default")
    assert dlg._heading.text() == TABLE["source_label"]
    assert [dlg._tabs.tabText(i).rsplit(" (", 1)[0] for i in range(dlg._tabs.count())] == TAB_TITLES
    assert dlg._tabs.currentIndex() == 0
    grid = dlg.grid("mining")
    assert [grid.horizontalHeaderItem(i).text() for i in range(grid.columnCount())] == ["Commodity ▲", "Sell"]
    cargo = dlg.grid("cargo")
    assert [cargo.horizontalHeaderItem(i).text() for i in range(3)] == ["Commodity ▲", "Tons", "Sell"]
    assert [cargo.item(r, 0).text() for r in range(cargo.rowCount())] == ["⚠ Coffee (stolen)", "Rhodplumsite"]
    bar = dlg.grid("bartender")
    assert [bar.horizontalHeaderItem(i).text() for i in range(4)] == ["Item ▲", "Kind", "Held", "Last paid"]


def test_the_gui_number_columns_are_right_aligned(qapp):
    from PySide6.QtCore import Qt as _Qt

    from gui.sell_dialog import SellDialog
    # Bound to a name: dropping the last reference deletes the C++ object.
    dlg = SellDialog(None, TABLE, theme="default")
    grid = dlg.grid("cargo")
    for r in range(grid.rowCount()):
        assert not grid.item(r, 0).textAlignment() & _Qt.AlignRight
        assert grid.item(r, 1).textAlignment() & _Qt.AlignRight
        assert grid.item(r, 2).textAlignment() & _Qt.AlignRight


def test_the_gui_popup_binds_its_own_close_key(qapp):
    from PySide6.QtGui import QShortcut

    from gui.sell_dialog import SellDialog
    dlg = SellDialog(None, TABLE, theme="default")
    keys = [s.key().toString() for s in dlg.findChildren(QShortcut)]
    assert "Ctrl+S" in keys, "the key that opens it does not close it"


def test_a_gui_heading_click_sorts_and_reverses(qapp):
    from gui.sell_dialog import SellDialog
    saved = []
    dlg = SellDialog(None, TABLE, theme="default", on_sort=lambda *a: saved.append(a))
    grid = dlg.grid("mining")
    assert grid.item(0, 0).text() == "Alexandrite", "opens A to Z"
    grid.horizontalHeader().sectionClicked.emit(1)
    assert [grid.item(r, 0).text() for r in range(2)] == ["Rhodplumsite", "Low Temp. Diamonds"]
    assert grid.horizontalHeaderItem(1).text() == "Sell ▼"
    assert grid.item(grid.rowCount() - 1, 1).text() == "—", "unpriced rows last"
    grid.horizontalHeader().sectionClicked.emit(1)
    assert grid.item(0, 0).text() == "Low Temp. Diamonds"
    grid.horizontalHeader().sectionClicked.emit(0)
    assert grid.item(0, 0).text() == "Alexandrite"
    assert saved == [("mining", "price", True), ("mining", "price", False), ("mining", "name", False)]


def test_a_remembered_gui_sort_survives_a_refill(qapp):
    from gui.sell_dialog import SellDialog
    dlg = SellDialog(None, TABLE, theme="default", sorts={"mining": ["price", True]})
    assert dlg.grid("mining").item(0, 0).text() == "Rhodplumsite"
    dlg.set_table(_station_table())
    assert dlg.grid("mining").item(0, 0).text() == "Rhodplumsite"
    assert dlg._tabs.tabText(0) == "Current Cargo (0)", "every tab refilled, not just the visible one"


def test_the_gui_toggle_opens_then_closes_one_window(qapp):
    """Two stacked copies of the same table would be a puzzle to get out of."""
    from gui.app import EdldWindow

    class _Core:
        _plugins = {"cargo": object()}
        def plugin_call(self, *a, **k):
            return TABLE

    from PySide6.QtWidgets import QWidget

    class _Stub(QWidget):
        _core = _Core()
        _theme = "default"
        _sell_dialog = None
        action_sell_table = EdldWindow.action_sell_table

    win = _Stub()

    win.action_sell_table()
    dlg = win._sell_dialog
    assert dlg is not None and dlg.isVisible()

    win.action_sell_table()
    assert not dlg.isVisible()
    assert win._sell_dialog is dlg, "a second window was created"

    win.action_sell_table()
    assert win._sell_dialog is dlg and dlg.isVisible()


def test_the_real_gui_menu_carries_the_entry(qapp):
    """Built from the real window rather than grepped for, because a menu
    entry that fails to attach is invisible in exactly the same way as one
    that was never written."""
    import queue

    from core.state import MonitorState
    from gui.app import EdldWindow

    class _Core:
        gui_queue = queue.Queue()
        _plugins: dict = {}
        journal_dir = "/tmp"
        state = MonitorState()
        def plugin_call(self, *a, **k):
            return None
        def register_block(self, *a, **k):
            pass

    win = EdldWindow(_Core(), "EDLD", "test", "D", "indevlin/EDLD")
    entries = [
        (top.text(), act.text(), act.shortcut().toString())
        for top in win.menuBar().actions() if top.menu()
        for act in top.menu().actions()
    ]
    assert ("&View", "&Sell Table", "Ctrl+S") in entries, \
        f"no Sell Table entry under View: {entries}"

    # And nothing else claims the key.
    assert [e for e in entries if e[2] == "Ctrl+S"] == \
        [("&View", "&Sell Table", "Ctrl+S")]


# ── What counts as mineable ───────────────────────────────────────────────────

@pytest.mark.parametrize("name,category", [
    # Minerals, by category — the whole category is mined, so a mineral added
    # in a future update needs no edit to data/mining.py.
    ("Low Temp. Diamonds", "$MARKET_category_minerals;"),
    ("Painite",            "$MARKET_category_minerals;"),
    ("Void Opal",          "$MARKET_category_minerals;"),
    ("Bastnasite",         "$MARKET_category_minerals;"),
    ("Quartz Pyroxenite",  "$MARKET_category_minerals;"),
    ("Periclase Dunite",   "$MARKET_category_minerals;"),
    # Metals, by name — the refinery outputs, and only those.
    ("Platinum",     "$MARKET_category_metals;"),
    ("Osmium",       "$MARKET_category_metals;"),
    ("Praseodymium", "$MARKET_category_metals;"),
    ("Thorium",      "$MARKET_category_metals;"),
    # Chemicals, by name — ice-ring yields and carrier fuel.
    ("Tritium",           "$MARKET_category_chemicals;"),
    ("Water",             "$MARKET_category_chemicals;"),
    ("Liquid oxygen",     "$MARKET_category_chemicals;"),
    ("Hydrogen Peroxide", "$MARKET_category_chemicals;"),
    # Rhino surface yields outside Minerals.
    ("Iridium",  "$MARKET_category_metals;"),
    ("Titanium", "$MARKET_category_metals;"),
    ("Uranium",  "$MARKET_category_metals;"),
    ("Lithium",  "$MARKET_category_metals;"),
    ("Helium-3", "$MARKET_category_chemicals;"),
    ("Copper",   "$MARKET_category_metals;"),
])
def test_these_can_be_mined(name, category):
    from data.mining import is_mineable
    assert is_mineable(name, category)


@pytest.mark.parametrize("name,category", [
    ("Steel",          "$MARKET_category_metals;"),
    ("Aluminium",      "$MARKET_category_metals;"),
    ("Hydrogen Fuel",  "$MARKET_category_chemicals;"),
    ("Thargoid Probe", "$MARKET_category_salvage;"),
    ("Beer",           "$MARKET_category_drugs;"),
])
def test_these_cannot_be_mined(name, category):
    from data.mining import is_mineable
    assert not is_mineable(name, category)


@pytest.mark.parametrize("spelling", [
    "Liquid oxygen", "liquid_oxygen", "LiquidOxygen", "liquidoxygen",
])
def test_the_name_match_survives_every_spelling(spelling):
    """Market.json, the journals and Spansh each punctuate differently."""
    from data.mining import is_mineable
    assert is_mineable(spelling)


def test_a_category_alone_is_enough_and_so_is_a_name_alone():
    """Sources differ in what they report: Spansh gives a plain category
    string, the catalog gives a canonical one, and some rows give neither."""
    from data.mining import is_mineable
    assert is_mineable(category="Minerals")
    assert is_mineable(category="minerals")
    assert is_mineable(name="Tritium")
    assert not is_mineable()


def test_the_sell_table_marks_each_row():
    """Mineability rides on the row, so all four surfaces split the same way.
    """
    st = FakeState(market=market("X", "Y", {
        "painite": {"name_local": "Painite", "sell_price": 247663,
                    "category": "$MARKET_category_minerals;",
                    "category_local": "Minerals", "mean_price": 1},
        "steel": {"name_local": "Steel", "sell_price": 5000,
                  "category": "$MARKET_category_metals;",
                  "category_local": "Metals", "mean_price": 1},
    }))
    t = sell_table(st, LEDGER)
    by_name = {r["name"]: r["mineable"] for r in t["rows"]}
    assert by_name == {"Painite": True, "Steel": False}
    assert [r["name"] for r in mineable_rows(t)] == ["Painite"]


def test_the_catalogue_rows_are_marked_too():
    """Galactic mode reads the catalog, which carries its own category."""
    ledger = {
        "painite": {"name_localised": "Painite", "category": "minerals",
                    "mean_price": 247663},
        "steel": {"name_localised": "Steel", "category": "metals",
                  "mean_price": 5000},
        "tritium": {"name_localised": "Tritium", "category": "chemicals",
                    "mean_price": 40000},
    }
    t = sell_table(FakeState(), ledger)
    assert sorted(r["name"] for r in mineable_rows(t)) == ["Painite", "Tritium"]


@pytest.mark.parametrize("category", [
    "$MARKET_category_minerals;",   # Frontier, Market.json
    "$market_category_minerals;",
    "minerals",                     # the catalog's canonical form
    "Minerals",                     # Spansh, and Category_Localised
])
def test_the_category_match_survives_frontiers_wrapper(category):
    """Squashing alone leaves 'marketcategoryminerals', which matches nothing
    — every mineral would have landed in All Items only."""
    from data.mining import is_mineable
    assert is_mineable("Painite", category)


# ── Zebra striping ────────────────────────────────────────────────────────────
#
# Asserted on rendered color, not on class names or stylesheet text.  A class
# that is applied but paints nothing, a stripe that stops short of the row's
# full width, or two panels that stripe out of phase all look exactly like
# working code from the source.

STRIPE_TABLE = sell_table(FakeState(cargo={f"commodity{i}": {"count": 1, "name_local": f"Commodity {i}"}
                                           for i in range(6)}), {})

THEMES = ["default", "default-green", "default-light"]


def _tui_row_colours(theme: str, rows: int = 4):
    """Background colors actually painted across each row's full width."""
    import asyncio

    from textual.app import App

    from tui.sell_modal import SellModal
    from tui.theme import build_css

    out = []

    class _Host(App):
        CSS = build_css(theme)

    def _hex(colour):
        if colour is None:
            return None
        t = colour.get_truecolor()
        return "#%02x%02x%02x" % (t.red, t.green, t.blue)

    async def _run():
        app = _Host()
        async with app.run_test(size=(70, 24)) as pilot:
            await app.push_screen(SellModal(STRIPE_TABLE))
            await pilot.pause()
            strips = app.screen._compositor.render_strips()
            pane = app.screen.query_one("#sell-rows-cargo")
            for widget in list(pane.query(".sell-row"))[:rows]:
                region = widget.region
                seen, x = [], 0
                for seg in strips[region.y]:
                    for _ in range(len(seg.text)):
                        if region.x <= x < region.right:
                            seen.append(_hex(seg.style.bgcolor)
                                        if seg.style else None)
                        x += 1
                out.append(seen)
    asyncio.run(_run())
    return out


@pytest.mark.parametrize("theme", THEMES)
def test_the_tui_rows_alternate(theme):
    from core.palette import palette_for
    pal = palette_for(theme)
    colours = [set(row) for row in _tui_row_colours(theme)]
    assert colours[0] == colours[2] == {pal["$block-bg"]}
    assert colours[1] == colours[3] == {pal["$row-alt"]}


@pytest.mark.parametrize("theme", THEMES)
def test_the_tui_stripe_covers_the_whole_row(theme):
    """The two labels sit on top of the row's fill.  If they paint their own
    background the stripe comes out with a hole punched through it."""
    for n, row in enumerate(_tui_row_colours(theme)):
        assert len(set(row)) == 1, \
            f"row {n} is painted in {len(set(row))} colors: {sorted(set(row))}"
        assert len(row) > 20, f"row {n} is only {len(row)} columns wide"


@pytest.mark.parametrize("theme", sorted(__import__(
    "core.palette", fromlist=["PALETTES"]).PALETTES))
def test_the_stripe_survives_a_256_colour_terminal(theme):
    """The bug this replaced.  $title-bg is six points per channel above the
    block fill, and a 256-colour terminal quantizes both onto entry 16 — so
    the stripe showed in the Qt window, which is always truecolor, and was
    invisible in the terminal.  Every palette must clear that threshold."""
    from rich.color import Color, ColorSystem

    from core.palette import palette_for

    pal = palette_for(theme)

    def quantised(value):
        return Color.parse(value).downgrade(ColorSystem.EIGHT_BIT).number

    assert quantised(pal["$block-bg"]) != quantised(pal["$row-alt"]), (
        f"{theme}: {pal['$block-bg']} and {pal['$row-alt']} both quantize to "
        f"{quantised(pal['$row-alt'])} on a 256-colour terminal")


@pytest.mark.parametrize("theme", sorted(__import__(
    "core.palette", fromlist=["PALETTES"]).PALETTES))
def test_the_stripe_is_subtle_not_loud(theme):
    """Just enough to separate the rows.  A stripe that reads as a highlight
    would fight the accent color the panel titles already use."""
    from core.palette import palette_for
    pal = palette_for(theme)
    base = pal["$block-bg"].lstrip("#")
    alt = pal["$row-alt"].lstrip("#")
    steps = [abs(int(alt[i:i + 2], 16) - int(base[i:i + 2], 16))
             for i in (0, 2, 4)]
    assert max(steps) <= 32, f"{theme}: stripe differs by {steps}, too strong"
    assert max(steps) >= 8, f"{theme}: stripe differs by {steps}, too weak"


def test_a_custom_theme_gets_a_stripe_without_declaring_one(tmp_path):
    """Theme files state seven colors and know nothing about striping."""
    from core.palette import load_custom_palette
    css = tmp_path / "x.css"
    css.write_text(":root {\n  --bg-deep: #000010;\n  --bg-mid: #101020;\n"
                   "  --bg-panel: #181828;\n  --fg: #e0e0f0;\n"
                   "  --fg-dim: #707080;\n  --accent: #8080ff;\n"
                   "  --border: #303048;\n}\n", encoding="utf-8")
    pal = load_custom_palette(css)
    assert pal is not None
    assert pal["$row-alt"] not in ("", pal["$block-bg"])


@pytest.mark.parametrize("theme", THEMES)
def test_the_gui_rows_alternate(qapp, theme):
    """Sampled from the rendered viewport."""
    from PySide6.QtGui import QPixmap

    from core.palette import rgb
    from gui.sell_dialog import SellDialog

    c = rgb(theme)
    dlg = SellDialog(None, STRIPE_TABLE, theme=theme)
    dlg.resize(440, 560)
    dlg.show()
    qapp.processEvents()

    grid = dlg.grid("cargo")
    assert grid.alternatingRowColors()
    # The viewport alone, so the header height does not shift the sampling
    # down by one row and invert the apparent phase.
    viewport = grid.viewport()
    pixmap = QPixmap(viewport.size())
    viewport.render(pixmap)
    image = pixmap.toImage()

    seen = []
    for r in range(4):
        rect = grid.visualItemRect(grid.item(r, 0))
        seen.append(image.pixelColor(rect.x() + rect.width() // 2,
                                     rect.y() + rect.height() // 2).name())
    assert seen[0] == seen[2] == c["block-bg"]
    assert seen[1] == seen[3] == c["row-alt"]


def test_both_front_ends_stripe_in_phase(qapp):
    """Same table, same theme, same row: the same color in both.  Out of
    phase they would be two different-looking windows."""
    from PySide6.QtGui import QPixmap

    from gui.sell_dialog import SellDialog

    tui_first = _tui_row_colours("default", rows=2)
    dlg = SellDialog(None, STRIPE_TABLE, theme="default")
    dlg.resize(440, 560)
    dlg.show()
    qapp.processEvents()
    grid = dlg.grid("cargo")
    viewport = grid.viewport()
    pixmap = QPixmap(viewport.size())
    viewport.render(pixmap)
    image = pixmap.toImage()

    for r in range(2):
        rect = grid.visualItemRect(grid.item(r, 0))
        gui_colour = image.pixelColor(rect.x() + rect.width() // 2,
                                      rect.y() + rect.height() // 2).name()
        assert {gui_colour} == set(tui_first[r]), \
            f"row {r}: TUI {set(tui_first[r])} vs GUI {gui_colour}"


# ── The six tabs' contents ────────────────────────────────────────────────────

def _tab(table, tab_id):
    return next(t for t in table["tabs"] if t["id"] == tab_id)


def test_mining_and_rhining_are_complete_and_overlap():
    t = sell_table(FakeState(), {})
    ship = {r["key"] for r in _tab(t, "mining")["rows"]}
    rhino = {r["key"] for r in _tab(t, "rhining")["rows"]}
    assert {"painite", "opal", "lowtemperaturediamond", "tritium", "cobalt", "bertrandite"} <= ship
    assert {"iridium", "helium3", "quartzpyroxenite", "periclasedunite", "thortveitite", "ruby"} <= rhino
    assert "platinum" in ship and "platinum" in rhino, "some are mined both ways"
    assert "ruby" not in ship and "painite" not in rhino


def test_every_commodity_refined_in_the_journals_is_listed():
    """What MiningRefined has reported across years of journals."""
    refined = {"platinum", "tritium", "lowtemperaturediamond", "osmium", "bastnasite", "gold", "palladium",
               "bromellite", "thortveitite", "samarium", "cobalt", "painite", "ruby", "silver", "indite",
               "gallite", "monazite", "helium3", "magnesite", "rhodplumsite", "quartzpyroxenite", "deuterium",
               "copper", "coltan", "uraninite", "thorium", "periclasedunite", "methanolmonohydratecrystals",
               "haematite", "lithiumhydroxide", "rutile", "praseodymium", "methaneclathrate", "lepidolite",
               "bertrandite"}
    t = sell_table(FakeState(), {})
    listed = {r["key"] for tab in ("mining", "rhining") for r in _tab(t, tab)["rows"]}
    assert refined <= listed, sorted(refined - listed)


def test_commodities_leave_out_salvage_and_limpets_unless_a_market_trades_it():
    ledger = {"personaleffects": {"name_localised": "Personal Effects", "mean_price": 0},
              "aiRelics".lower(): {"name_localised": "AI Relics", "mean_price": 138613}}
    t = sell_table(FakeState(), ledger)
    keys = {r["key"] for r in _tab(t, "commodities")["rows"]}
    assert {"gold", "beer", "onionheadc", "harmasilversearum"} <= keys, "rares and ordinary goods"
    assert "drones" not in keys and "personaleffects" not in keys
    assert "airelics" in keys, "salvage a market has been seen pricing"
    black = {r["key"] for r in _tab(t, "blackmarket")["rows"]}
    assert "personaleffects" in black and "airelics" not in black
    assert "thargoidheart" not in black and "occupiedcryopod" not in black, "rescue and xeno salvage"


def test_black_market_carries_illegal_goods_and_what_was_paid():
    ledger = {"onionheadc": {"name_localised": "Onionhead Gamma Strain", "mean_price": 9000}}
    t = sell_table(FakeState(), ledger, {"illegal": {"onionheadc"},
                                         "black_market": {"coffee": {"price": 880, "when": "x"}}})
    rows = {r["key"]: r for r in _tab(t, "blackmarket")["rows"]}
    assert rows["onionheadc"]["average"] == 9000 and rows["onionheadc"]["last"] is None
    assert rows["coffee"]["last"] == 880


def test_bartender_lists_goods_and_data_with_what_is_held_and_paid():
    st = FakeState()
    st.engineering_locker = {"items": {"gmeds": {"count": 3}}, "data": {"internalcorrespondence": {"count": 2}},
                             "components": {"graphene": {"count": 9}}}
    st.engineering_backpack = {"items": [{"name": "GMeds", "count": 1}]}
    t = sell_table(st, {}, {"bartender": {"gmeds": {"price": 5000}}})
    rows = {r["key"]: r for r in _tab(t, "bartender")["rows"]}
    assert rows["gmeds"]["held"] == 4 and rows["gmeds"]["last"] == 5000 and rows["gmeds"]["kind"] == "Goods"
    assert rows["internalcorrespondence"]["kind"] == "Data"
    assert "graphene" not in rows, "components are bartered, not sold"


def test_sorting_keeps_empty_cells_last_both_ways():
    from core.sell_table import sort_rows
    rows = [{"name": "B", "price": None}, {"name": "a", "price": 5}, {"name": "C", "price": 9}]
    assert [r["name"] for r in sort_rows(rows, "price", True)] == ["C", "a", "B"]
    assert [r["name"] for r in sort_rows(rows, "price", False)] == ["a", "C", "B"]
    assert [r["name"] for r in sort_rows(rows, "name", False)] == ["a", "B", "C"]
    assert [r["name"] for r in sort_rows(rows, "name", True)] == ["C", "B", "a"]


# ── What the cargo component remembers ────────────────────────────────────────

def _cargo_plugin(tmp_path, monkeypatch):
    import core.state as cs
    from components.cargo import CargoPlugin
    monkeypatch.setattr(cs, "cmdr_data_dir", lambda: tmp_path)
    plugin = CargoPlugin.__new__(CargoPlugin)
    from core.plugin_loader import PluginStorage
    plugin.storage = PluginStorage("cargo")
    plugin._ledger_log = lambda *_a: None
    return plugin


def test_prices_paid_are_remembered_newest_first(tmp_path, monkeypatch):
    p = _cargo_plugin(tmp_path, monkeypatch)
    p._note_paid({"event": "MarketSell", "timestamp": "2026-12-23T07:00:00Z", "Type": "coffee",
                  "SellPrice": 880, "BlackMarket": True})
    p._note_paid({"event": "MarketSell", "timestamp": "2026-12-22T07:00:00Z", "Type": "coffee",
                  "SellPrice": 500, "BlackMarket": True})
    p._note_paid({"event": "MarketSell", "timestamp": "2026-12-23T08:00:00Z", "Type": "gold", "SellPrice": 9})
    p._note_paid({"event": "SellMicroResources", "timestamp": "2026-12-11T22:08:47Z", "Price": 70000,
                  "MicroResources": [{"Name": "inorganiccontaminant", "Category": "Item", "Count": 2}]})
    p._note_paid({"event": "SellMicroResources", "timestamp": "2026-12-11T22:09:00Z", "Price": 99,
                  "MicroResources": [{"Name": "gmeds", "Count": 1}, {"Name": "insightdatabank", "Count": 1}]})
    again = _cargo_plugin(tmp_path, monkeypatch)
    mem = again._sell_memory()
    assert mem["black_market"] == {"coffee": {"price": 880, "when": "2026-12-23T07:00:00Z"}}
    assert mem["bartender"] == {"inorganiccontaminant": {"price": 35000, "when": "2026-12-11T22:08:47Z"}}


def test_a_chosen_sort_is_kept(tmp_path, monkeypatch):
    p = _cargo_plugin(tmp_path, monkeypatch)
    p.set_sell_sort("mining", "price", True)
    assert _cargo_plugin(tmp_path, monkeypatch).sell_sort() == {"mining": ["price", True]}


def test_current_cargo_marks_illegal_goods_like_stolen():
    st = FakeState(cargo={"onionheadc": {"count": 4, "name_local": "Onionhead Gamma Strain"},
                          "gold": {"count": 1, "name_local": "Gold"}})
    rows = {r["key"]: r["name"] for r in _tab(sell_table(st, {}, {"illegal": {"onionheadc"}}), "cargo")["rows"]}
    assert rows == {"onionheadc": "⚠ Onionhead Gamma Strain (illegal somewhere)", "gold": "Gold"}

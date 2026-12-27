"""
The Statistics window (formerly Session): a Session tab, and a Career tab
whose pages are the lifetime figures. Furthest from and closest to Sol come
from the journal history scan.
"""
from __future__ import annotations

import threading
import types

import pytest

from core.windows import career
from tests.test_career_carrier import _ev, _scan


def _core(results=None):
    hist = types.SimpleNamespace(scan_done=threading.Event(), results=results or {})
    hist.scan_done.set()
    from core.state import MonitorState
    return types.SimpleNamespace(state=MonitorState(), _plugins={"journal_history": hist},
                                 active_session=None)


def test_the_scan_keeps_the_sol_figures(tmp_path, monkeypatch):
    pytest.importorskip("edcmdr_core.sol")
    monkeypatch.setenv("EDLD_JOURNAL_INDEX", "memory")
    r = _scan(tmp_path, [
        _ev("FSDJump", "2026-11-20T10:00:00Z", StarSystem="Lave", StarPos=[75.75, 48.75, 70.75]),
        _ev("Docked", "2026-11-20T10:02:00Z", StarSystem="Lave", StationName="Lave Station"),
        _ev("FSDJump", "2026-11-20T10:05:00Z", StarSystem="Sol", StarPos=[0, 0, 0]),
        _ev("SupercruiseExit", "2026-11-20T10:15:00Z", StarSystem="Sol", Body="Mercury",
            DistFromStarLS=193.6),
        _ev("Docked", "2026-11-20T10:17:00Z", StarSystem="Sol", StationName="Galileo",
            DistFromStarLS=503.1),
        _ev("Died", "2026-11-20T10:19:00Z"),
        _ev("Location", "2026-11-20T10:30:00Z", StarSystem="Sol", StarPos=[0, 0, 0],
            DistFromStarLS=0.3),
    ])
    assert round(r["sol"]["furthest"], 1) == 114.5
    # Mercury and Galileo were lost to a ship destroyed within five minutes; a
    # respawn's Location is no close point: only Lave, docked at, counts.
    assert round(r["sol"]["closest"], 1) == 114.5


def test_session_and_career_with_its_pages():
    tabs = career.tabs(_core({"sol": {"furthest": 22000.5, "closest": 1.6e-5}}))
    assert [(t.id, t.title) for t in tabs] == [("session", "Session"), ("career", "Career")]
    pages = tabs[1].pages
    assert [p.title for p in pages] == ["Summary", "Ship combat", "Ground & SRV", "Crime", "Mining",
                                        "Explore & Exobio", "Trade & Credits",
                                        "Missions & On foot", "PowerPlay"]
    explore = {r[1]: r[2] for r in next(p for p in pages if p.id == "explore").rows
               if isinstance(r, tuple) and r[0] == "kv"}
    assert explore["Furthest from Sol"] == "22,000 ly"
    if "Closest to Sol" in explore and pytest.importorskip("edcmdr_core.sol"):
        assert explore["Closest to Sol"] == "504.9 ls"


def test_the_section_is_statistics_on_every_screen():
    from core import edcars
    sec = next(s for s in edcars.SECTIONS if s.id == "session")
    assert sec.label == "Statistics" and set(sec.groups) == {"session", "career"}
    from core.window_names import block_display
    assert block_display("career") == "Statistics"


def test_edam_gets_career_with_its_pages():
    from core.windows import wire
    panels = {p["id"]: p for p in wire.panels(_core())}
    assert "session.session" in panels
    assert [pg["title"] for pg in panels["career.career"]["pages"]][:2] == ["Summary",
                                                                         "Ship combat"]


def test_gui_draws_both_tab_rows():
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    from gui.blocks.career import CareerBlock
    QApplication.instance() or QApplication([])
    block = CareerBlock(_core({"sol": {"furthest": 120.0, "closest": None}}))
    block.refresh_data()
    assert [block._tabs.tabText(i) for i in range(block._tabs.count())] == ["Session", "Career"]
    assert block._pages.tabText(5).replace("&&", "&") == "Explore & Exobio"
    assert block.BLOCK_TITLE == "STATISTICS"


def test_tui_draws_both_tab_rows():
    import asyncio
    pytest.importorskip("textual")
    from textual.app import App
    from textual.widgets import TabbedContent
    from tui.blocks.tabs import TabsBlock
    core = _core()

    class Host(App):
        def compose(self):
            yield TabsBlock(core, career.tabs, "STATISTICS", id="block-career")

    seen = {}

    async def go():
        app = Host()
        async with app.run_test(size=(120, 40)) as pilot:
            app.query_one(TabsBlock).refresh_data()
            await pilot.pause(0.3)
            app.query_one(TabsBlock).refresh_data()
            await pilot.pause(0.2)
            seen["tabbed"] = len(app.query(TabbedContent))
            seen["explore"] = len(app.query("#block-career-explore"))

    asyncio.run(go())
    assert seen == {"tabbed": 2, "explore": 1}

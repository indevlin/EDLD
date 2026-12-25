"""The terminal draws EDCARS: the rail, the strip, the sections, the Role slot."""
from __future__ import annotations

import asyncio
import queue

import pytest

pytest.importorskip("textual")

from core import edcars as H  # noqa: E402
from core.state import MonitorState  # noqa: E402


class _Alerts:
    def get_alerts(self):
        return []

    def clear_alerts(self):
        pass

    def opacity_for(self, _a):
        return 1.0


class _Cfg:
    config: dict = {}
    ui_cfg: dict = {}

    def save(self):
        pass


class _Store:
    def read_json(self, purpose=""):
        return {}

    def write_json(self, d, purpose=""):
        pass


def _core():
    from components.roles import RolesPlugin

    class Core:
        ui_mode = "textual"

        def __init__(self):
            self.state = MonitorState()
            self.state.in_preload = False
            self.cfg = _Cfg()
            self.gui_queue = queue.Queue()
            self.journal_dir = "/tmp"
            self._plugins = {"alerts": _Alerts()}
            self.session_providers = []
            self.app_settings = {}

        def plugin_call(self, name, method, *a, **k):
            p = self._plugins.get(name)
            fn = getattr(p, method, None) if p is not None else None
            return fn(*a, **k) if fn else None

        def register_session_provider(self, p):
            pass

    core = Core()
    st = core.state
    st.pilot_name, st.ship_id, st.vessel_mode = "Merrick Calbruin", 3, "ship"
    st.ship_name, st.pilot_ship = "Fossor", "Type-11 Prospector"
    st.ship_modules = [{"name_internal": "int_refinery_size4_class5"}]
    st.cargo_capacity = 256
    p = RolesPlugin()
    p.storage = _Store()
    p.on_load(core)
    core._plugins["roles"] = p
    return core


def _run(steps):
    from tui.app import EdldTui
    core = _core()
    out = {}

    async def go():
        app = EdldTui(core, "EDLD", "test")
        async with app.run_test(size=(170, 46)) as pilot:
            await pilot.pause()
            await steps(app, pilot, core, out)
    asyncio.run(go())
    return out


def _text(app) -> str:
    return "\n".join("".join(seg.text for seg in strip)
                     for strip in app.screen._compositor.render_strips())


def test_the_rail_and_the_strip():
    async def steps(app, pilot, core, out):
        app._refresh_all()
        await pilot.pause()
        out["pills"] = [b.id for b in app.query(".edcars-pill") if b.display]
        out["text"] = _text(app)
        out["current"] = app.current_section()
    out = _run(steps)
    assert out["pills"] == [f"pill-{s.id}" for s in H.SECTIONS if not s.when] + ["pill-settings"]
    assert out["current"] == H.DEFAULT_SECTION
    assert "ROLE: MINING" in out["text"], "the Role pill says what it shows"
    assert "VESSEL Fossor" in out["text"] and "CMDR Merrick Calbruin" in out["text"]


def test_sections_switch_by_key_and_by_pill():
    async def steps(app, pilot, core, out):
        await pilot.press("f6")
        await pilot.pause()
        out["f6"] = app.current_section()
        await pilot.click("#pill-fleet")
        await pilot.pause()
        out["click"] = app.current_section()
        app.action_section(H.SQUAD_SECTION)
        out["squad"] = app.current_section()
    out = _run(steps)
    assert out["f6"] == H.numbered()[5].id == "navigation"
    assert out["click"] == "fleet"
    assert out["squad"] == "fleet", "Squad Goals only while it applies"


def test_the_role_slot_follows_the_view_and_the_switch_hands_back():
    async def steps(app, pilot, core, out):
        app.action_section(H.ROLE_SECTION)
        core._plugins["roles"].set_role("trade")
        app.refresh_role()
        for _ in range(4):
            await pilot.pause()
        from textual.widgets import ContentSwitcher
        out["view"] = app.query_one("#role-views", ContentSwitcher).current
        out["text"] = _text(app)
        app._on_panel_switch(("srv-in", "helm"))
        out["back"] = app.current_section()
        app.action_section("navigation")
        app._on_panel_switch(("srv-in", "command"))
        out["stay"] = app.current_section()
    out = _run(steps)
    assert out["view"] == "block-trade"
    assert "ROLE: TRADE" in out["text"] and "This Market" in out["text"]
    assert out["back"] == "helm" and out["stay"] == "navigation"


def test_the_strip_is_two_rows_or_one():
    async def steps(app, pilot, core, out):
        core.state.fuel_current, core.state.fuel_tank_size = 24.0, 32.0
        core.state.pilot_system, core.state.pilot_mode = "Shinrarta Dezhra", "Solo"
        app.refresh_strip()
        await pilot.pause()
        label = app.query_one("#edcars-strip")
        out["two"] = (_text(app), label.size.height)
        app.apply_header(H.HEADER_ONE)
        await pilot.pause()
        out["one"] = (_text(app), label.size.height)
    out = _run(steps)
    text, height = out["two"]
    lines = text.splitlines()
    first = next(i for i, ln in enumerate(lines) if "VESSEL Fossor" in ln)
    assert height == 2
    assert "LOCATION Shinrarta Dezhra" in lines[first] and "MODE Solo" in lines[first]
    assert "FUEL 75%" in lines[first + 1] and "CARGO" in lines[first + 1]
    assert "FUEL" not in lines[first]
    text, height = out["one"]
    assert height == 1
    assert any("VESSEL Fossor" in ln and "FUEL 75%" in ln and "MODE Solo" in ln
               for ln in text.splitlines())

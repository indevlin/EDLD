"""tui/blocks/mining.py — Mining window (Textual).

    Ring Hotspots   hotspots with a filter; Edit › (or the row) opens
                    HotspotScreen; Add hotspot opens it blank
    Surface Sites   surface survey deposits with a filter; Edit › opens
                    DepositScreen for that deposit
    Grounds         how often each commodity is found on each kind of body,
                    and tons per rig measured
"""
from __future__ import annotations

from textual            import on
from textual.app        import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.widgets    import Input, Static, TabbedContent, TabPane

from tui.block_base     import TuiBlock


class MiningBlock(TuiBlock):
    BLOCK_TITLE = "MINING"

    def _compose_body(self) -> ComposeResult:
        with TabbedContent(id="mining-tabs"):
            with TabPane("Ring Hotspots", id="mining-tab-hotspots"):
                yield Input(placeholder="Filter", id="hotspots-filter")
                yield VerticalScroll(id="hotspots-scroll")
                with Horizontal(classes="mining-footer"):
                    yield Static(">> Add hotspot", id="hotspot-add-btn", classes="footer-lbl")
            with TabPane("Surface Sites", id="mining-tab-sites"):
                yield Input(placeholder="Filter", id="sites-filter")
                yield VerticalScroll(id="sites-scroll")
            with TabPane("Grounds", id="mining-tab-grounds"):
                yield VerticalScroll(id="grounds-scroll")

    def on_mount(self) -> None:
        self._shown: dict[str, list] = {}

    def _plugin(self, name: str):
        return (getattr(self.core, "_plugins", None) or {}).get(name)

    def row_action(self, action: str) -> None:
        """edit:<id> → HotspotScreen or DepositScreen, by the active tab."""
        if not action.startswith("edit:"):
            return
        rid = action.split(":", 1)[1]
        if self._active() == "mining-tab-hotspots":
            self._open_hotspot(rid)
            return
        plugin = self._plugin("surface_mining")
        if plugin is not None and hasattr(plugin, "form_for"):
            from tui.deposit_screen import DepositScreen
            self.app.push_screen(DepositScreen(self.core, plugin, dep_id=rid),
                                 lambda _r=None: self._reload())

    def _open_hotspot(self, hid: str | None) -> None:
        plugin = self._plugin("ring_hotspots")
        if plugin is None:
            return
        from tui.hotspot_screen import HotspotScreen
        self.app.push_screen(HotspotScreen(self.core, plugin, hid=hid),
                             lambda _r=None: self._reload())

    def on_click(self, event) -> None:
        wid = str(getattr(event.widget, "id", ""))
        if wid == "hotspot-add-btn":
            self._open_hotspot(None)

    def _active(self) -> str:
        try:
            return self.query_one("#mining-tabs", TabbedContent).active
        except Exception:
            return ""

    def _reload(self) -> None:
        self._shown = {}
        self.refresh_data()

    def refresh_data(self) -> None:
        """Fills the active tab only; unchanged rows are not remounted."""
        from core.windows import mining as W
        tab = self._active()
        if tab == "mining-tab-hotspots":
            self._fill("hotspots", W.hotspots)
        elif tab == "mining-tab-sites":
            self._fill("sites", W.surface_sites)
        elif tab == "mining-tab-grounds":
            rows = W.grounds(self.core).rows
            if rows != self._shown.get("grounds"):
                self._shown["grounds"] = rows
                try:
                    scroll = self.query_one("#grounds-scroll", VerticalScroll)
                except Exception:
                    return
                scroll.remove_children()
                widgets = self.render_rows(rows)
                if widgets:
                    scroll.mount(*widgets)

    def _fill(self, name: str, fn) -> None:
        try:
            query = self.query_one(f"#{name}-filter", Input).value
            scroll = self.query_one(f"#{name}-scroll", VerticalScroll)
        except Exception:
            return
        rows = fn(self.core, query).rows
        if rows == self._shown.get(name):
            return
        self._shown[name] = rows
        scroll.remove_children()
        # Labels padded to one width (NBSP) so columns line up when the rows
        # are wider than the window and scroll sideways.
        n = max((len(r[1]) for r in rows if r[0] in ("table", "cells")), default=0) + 2
        padded = [(r[0], r[1].ljust(n).replace(" ", "\u00a0")) + tuple(r[2:])
                  if r[0] in ("table", "cells") else r for r in rows]
        widgets = self.render_rows(padded)
        for w in widgets:
            w.add_class("mining-row")
        if widgets:
            scroll.mount(*widgets)

    @on(Input.Changed)
    def _filter_changed(self, _event) -> None:
        self.refresh_data()

    @on(TabbedContent.TabActivated, "#mining-tabs")
    def _tab_changed(self, _event) -> None:
        self.refresh_data()

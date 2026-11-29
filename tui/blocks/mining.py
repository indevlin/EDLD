"""tui/blocks/mining.py — Mining window (Textual).

    Surface         the guide and this body's deposits, live; a row guides
                    to its deposit, the buttons under it are the panel's
                    actions (core/panel_actions.py)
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
            with TabPane("Surface", id="mining-tab-surface"):
                yield VerticalScroll(id="surface-scroll")
                yield Horizontal(classes="mining-footer", id="surface-bar")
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
        self._surface_labels: list | None = None
        self._surface_msg = ""
        self._surface_hold = 0.0

    def _plugin(self, name: str):
        return (getattr(self.core, "_plugins", None) or {}).get(name)

    def row_action(self, action: str) -> None:
        """edit:<id> → HotspotScreen or DepositScreen, by the active tab; on
        Surface, the panel's own actions."""
        if self._active() == "mining-tab-surface":
            self._surface_press(action)
            return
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
        elif isinstance(getattr(event.widget, "surface_action", None), str):
            self._surface_press(event.widget.surface_action)

    def _surface_press(self, action: str) -> None:
        import time
        from core import panel_actions
        res = panel_actions.run(self.core, "mining.surface", action)
        self._surface_msg = res.get("message") or ""
        self._surface_hold = time.monotonic() + 4.0
        self._shown.pop("surface", None)
        self._surface_labels = None
        self.refresh_data()

    def _fill_surface(self) -> None:
        import time
        from core import panel_actions
        from core.windows import mining as W
        try:
            scroll = self.query_one("#surface-scroll", VerticalScroll)
            bar = self.query_one("#surface-bar", Horizontal)
        except Exception:
            return
        rows = W.surface(self.core).rows
        old = self._shown.get("surface")
        if rows != old and self._map_only_change(old, rows, scroll):
            self._shown["surface"] = rows
        elif rows != old:
            self._shown["surface"] = rows
            scroll.remove_children()
            widgets = self.render_rows(rows)
            for w in widgets:
                w.add_class("mining-row")
            if widgets:
                scroll.mount(*widgets)
        acts = [(a["id"], a["label"]) for a in
                panel_actions.actions(self.core, "mining.surface") if not a.get("row")]
        msg = (self._surface_msg if time.monotonic() < self._surface_hold
               else panel_actions.footer(self.core, "mining.surface"))
        key = (acts, msg)
        if key != self._surface_labels_key():
            self._surface_labels = acts
            self._surface_key = key
            bar.remove_children()
            buttons = []
            for aid, label in acts:
                b = Static(f">> {label}", classes="footer-lbl")
                b.surface_action = aid  # type: ignore[attr-defined]
                buttons.append(b)
            bar.mount(*buttons, Static(msg, classes="footer-lbl dim"))

    @staticmethod
    def _map_only_change(old, rows, scroll) -> bool:
        """Only the map moved: redraw it in place rather than every row."""
        from tui.map_view import MapRow
        if old is None or len(old) != len(rows):
            return False
        maps = [w for w in scroll.children if isinstance(w, MapRow)]
        changed = []
        for a, b in zip(old, rows):
            if a == b:
                continue
            if a[0] == b[0] == "map":
                changed.append(b[1])
                continue
            return False
        if len(changed) != len(maps):
            return False
        for w, scene in zip(maps, changed):
            w.set_scene(scene)
        return True

    def _surface_labels_key(self):
        return getattr(self, "_surface_key", None)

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
        if tab == "mining-tab-surface":
            self._fill_surface()
        elif tab == "mining-tab-hotspots":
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

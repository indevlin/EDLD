"""tui/blocks/role.py — The Role slot's page (Textual): a bar saying what it
shows and why, with the view and the ship's role to pick, over the view
(core/roles.py)."""
from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.widget import Widget
from textual.widgets import ContentSwitcher, Label, Select

from core import roles as Rl


class RolePane(Widget):

    def __init__(self, core, views: dict, **kw) -> None:
        super().__init__(**kw)
        self.core = core
        self._views = views
        self._quiet = False

    def compose(self) -> ComposeResult:
        with Horizontal(id="role-bar"):
            yield Label("Show ", classes="key-inline")
            yield Select([(n, v) for v, n in Rl.VIEWS], id="role-view",
                         allow_blank=True, prompt="—", classes="role-select")
            yield Label("  Ship role ", classes="key-inline")
            yield Select([(n, r) for r, n in Rl.ROLES] + [("None", "none")], id="role-role",
                         allow_blank=True, prompt="—", classes="role-select")
            yield Label("", id="role-why", classes="dim")
        with ContentSwitcher(id="role-views", initial="role-none"):
            for w in self._views.values():
                yield w
            yield Label("This ship has no role yet. Pick one above, or pick what to show.",
                        id="role-none", classes="dim")

    def _plugin(self):
        return (getattr(self.core, "_plugins", None) or {}).get("roles")

    def on_select_changed(self, event: Select.Changed) -> None:
        if self._quiet or event.value is Select.BLANK:
            return
        p = self._plugin()
        if p is None:
            return
        if event.select.id == "role-view":
            p.set_view(str(event.value))
        elif event.select.id == "role-role":
            p.set_ship_role("" if event.value == "none" else str(event.value))
        event.stop()
        self.refresh_data()

    def refresh_data(self) -> str:
        from core.windows import role as RW
        st = RW.status(self.core)
        view = st.get("view", "")
        self._quiet = True
        try:
            for sid, val in (("#role-view", view or Select.BLANK),
                             ("#role-role", st.get("role") or "none")):
                try:
                    sel = self.query_one(sid, Select)
                    if sel.value != val:
                        sel.value = val
                except Exception:
                    pass
        finally:
            self.call_after_refresh(self._unquiet)
        try:
            self.query_one("#role-why", Label).update("  " + RW.why(st))
            sw = self.query_one("#role-views", ContentSwitcher)
            want = self._views[view].id if view in self._views else "role-none"
            if sw.current != want:
                sw.current = want
        except Exception:
            pass
        return view

    def _unquiet(self) -> None:
        self._quiet = False

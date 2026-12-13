"""tui/blocks/role.py — The Role slot's page (Textual): the role switch and why
it is what it is, over the view it shows (core/roles.py)."""
from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.widget import Widget
from textual.widgets import ContentSwitcher, Label
from tui.select import Select

#: The Select's value for "no role", which a Select cannot hold as "".
_NONE = "none"


class RolePane(Widget):

    def __init__(self, core, views: dict, **kw) -> None:
        super().__init__(**kw)
        self.core = core
        self._views = views
        self._quiet = False
        self._choices: tuple = ()

    def compose(self) -> ComposeResult:
        with Horizontal(id="role-bar"):
            yield Label("Role ", classes="key-inline")
            yield Select([], id="role-role", allow_blank=True, prompt="—",
                         classes="role-select")
            yield Label("", id="role-why", classes="dim")
        with ContentSwitcher(id="role-views", initial="role-none"):
            for w in self._views.values():
                yield w
            yield Label("This ship has no role yet. Pick one above.",
                        id="role-none", classes="dim")

    def _plugin(self):
        return (getattr(self.core, "_plugins", None) or {}).get("roles")

    def on_select_changed(self, event: Select.Changed) -> None:
        if self._quiet or event.value is Select.BLANK or event.select.id != "role-role":
            return
        p = self._plugin()
        if p is not None:
            p.set_role("" if event.value == _NONE else str(event.value))
        event.stop()
        self.refresh_data()

    def refresh_data(self) -> str:
        from core.windows import role as RW
        st = RW.status(self.core)
        choices = tuple(st.get("choices", ()))
        if not st.get("out") and not st.get("role"):
            choices += ((_NONE, "None"),)
        self._quiet = True
        try:
            sel = self.query_one("#role-role", Select)
            if choices != self._choices:
                self._choices = choices
                sel.set_options([(n, r) for r, n in choices])
            val = st.get("role") or _NONE
            if sel.value != val and any(r == val for r, _n in choices):
                sel.value = val
        except Exception:
            pass
        finally:
            self.call_after_refresh(self._unquiet)
        view = st.get("view", "")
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

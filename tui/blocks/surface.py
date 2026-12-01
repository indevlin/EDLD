"""tui/blocks/surface.py — Surface window (Textual): what is round you on a body, live.

The rows beside the map; under them the mode's buttons (core/panel_actions.py)
— Mode steps through the modes — and the line beside them. The map takes the
mouse wheel, and + / - once clicked. Settings are set in the desktop window.
"""
from __future__ import annotations

from textual.app        import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.widgets    import Static

from tui.block_base     import TuiBlock
from tui.map_view       import MapRow


class SurfaceBlock(TuiBlock):
    BLOCK_TITLE = "SURFACE"

    def _compose_body(self) -> ComposeResult:
        with Horizontal(id="surface-split"):
            yield VerticalScroll(id="surface-scroll")
            yield MapRow({}, side=True, id="surface-map")
        yield Horizontal(classes="mining-footer", id="surface-bar")

    def on_mount(self) -> None:
        try:
            self.query_one("#surface-map", MapRow).on_zoom = lambda step: self._surface_press(
                "map-zoom-in" if step > 0 else "map-zoom-out")
        except Exception:
            pass
        self._shown: list | None = None
        self._surface_labels: list | None = None
        self._surface_msg = ""
        self._surface_hold = 0.0

    def row_action(self, action: str) -> None:
        self._surface_press(action)

    def on_click(self, event) -> None:
        if isinstance(getattr(event.widget, "surface_action", None), str):
            self._surface_press(event.widget.surface_action)

    def _surface_press(self, action: str) -> None:
        import time
        from core import panel_actions
        res = panel_actions.run(self.core, "surface.surface", action)
        self._surface_msg = res.get("message") or ""
        self._surface_hold = time.monotonic() + 4.0
        self._shown = None
        self._surface_labels = None
        self.refresh_data()

    def _fill_surface(self) -> None:
        import time
        from core import panel_actions
        from core.windows import surface as W
        try:
            scroll = self.query_one("#surface-scroll", VerticalScroll)
            bar = self.query_one("#surface-bar", Horizontal)
        except Exception:
            return
        rows, scene = W.split_map(W.surface(self.core).rows)
        try:
            side = self.query_one("#surface-map", MapRow)
            side.display = scene is not None
            if scene is not None:
                side.set_scene(scene)
        except Exception:
            pass
        if rows != self._shown:
            self._shown = rows
            scroll.remove_children()
            widgets = self.render_rows(rows)
            if widgets:
                scroll.mount(*widgets)
        acts = [(a["id"], a["label"]) for a in
                panel_actions.actions(self.core, "surface.surface") if not a.get("row")]
        msg = (self._surface_msg if time.monotonic() < self._surface_hold
               else panel_actions.footer(self.core, "surface.surface"))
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

    def _surface_labels_key(self):
        return getattr(self, "_surface_key", None)

    def refresh_data(self) -> None:
        self._fill_surface()

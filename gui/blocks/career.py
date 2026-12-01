"""gui/blocks/career.py — Session window (Qt): this session's running totals."""

from __future__ import annotations

from gui.block_base import GuiBlock

# Moved to core/windows/career.py; kept importable from here.
from core.windows.career import _fmt_distance, _fmt_pledged  # noqa: E402,F401


class CareerBlock(GuiBlock):
    BLOCK_TITLE = "SESSION"

    def _build_body(self, layout) -> None:
        self._pane = self.scroll()
        self._panes = {"session": self._pane}
        layout.addWidget(self._pane, 1)

    # What it shows is core/windows/career.py, drawn the same way in the
    # terminal and on EDAM.

    def refresh_data(self) -> None:
        from core.windows import career as W
        for tab in W.tabs(self.core):
            self._repopulate(tab.id, self.render_rows(tab.rows))

    def _repopulate(self, key: str, rows: list) -> None:
        scroll = self._panes.get(key)
        if scroll is None:
            return
        scroll.set_rows(rows or [self.text("—", "dim")])

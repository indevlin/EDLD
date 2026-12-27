"""gui/blocks/outlaw.py — Outlaw window (Qt): the ship Outlaw role's Status
and Session."""
from __future__ import annotations

from PySide6.QtWidgets import QTabWidget

from gui.block_base import GuiBlock


class OutlawBlock(GuiBlock):
    BLOCK_TITLE = "OUTLAW"

    def _build_body(self, layout) -> None:
        from core import extras
        from core.windows import outlaw as W
        top = extras.qt_row(self.core, "outlaw")
        if top is not None:
            layout.addWidget(top)
        self._tabs = QTabWidget()
        self._tabs.setDocumentMode(True)
        self._panes = {}
        self._shown: dict[str, list] = {}
        for t in W.tabs(self.core):
            pane = self.scroll()
            self._panes[t.id] = pane
            self._tabs.addTab(pane, t.title)
        self._tabs.currentChanged.connect(lambda _i: self.refresh_data())
        layout.addWidget(self._tabs, 1)

    def refresh_data(self) -> None:
        """Redraws the visible tab, when its rows changed."""
        from core.windows import outlaw as W
        if not self.isVisible():
            return
        pane = self._tabs.currentWidget()
        tid = next((k for k, v in self._panes.items() if v is pane), None)
        fn = {"status": W.status, "session": W.session}.get(tid)
        if fn is None:
            return
        rows = fn(self.core).rows
        if rows != self._shown.get(tid):
            self._shown[tid] = rows
            pane.set_rows(self.render_rows(rows))

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh_data()

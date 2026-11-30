"""gui/blocks/mining.py — Mining window (Qt): Surface, Ring Hotspots, Surface Sites,
Grounds."""
from __future__ import annotations

import time

from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QTabWidget, QVBoxLayout, QWidget

from gui.block_base import GuiBlock, MapRow

SURFACE_PANEL = "mining.surface"
#: How long a button's answer stays beside the buttons before the footer returns.
MESSAGE_S = 4.0


class MiningBlock(GuiBlock):
    BLOCK_TITLE = "MINING"

    def _build_body(self, layout) -> None:
        from gui.deposits_table import DepositsTable
        from gui.hotspots_table import HotspotsTable
        self._tabs = QTabWidget()
        self._tabs.setDocumentMode(True)
        self.surface = self._surface_page()
        self.hotspots = HotspotsTable(self.core)
        self.sites = DepositsTable(self.core)
        self._tabs.addTab(self.surface, "Surface")
        self._tabs.addTab(self.hotspots, "Ring Hotspots")
        self._tabs.addTab(self.sites, "Surface Sites")
        self.grounds = self.scroll()
        self._grounds_rows: list | None = None
        self._tabs.addTab(self.grounds, "Grounds")
        self._tabs.currentChanged.connect(lambda _i: self.refresh_data())
        layout.addWidget(self._tabs, 1)

    # ── Surface ──────────────────────────────────────────────────────────────

    def _surface_page(self) -> QWidget:
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)
        split = QHBoxLayout()
        split.setContentsMargins(0, 0, 0, 0)
        split.setSpacing(6)
        self._surface_scroll = self.scroll()
        split.addWidget(self._surface_scroll, 1)
        self._surface_map = MapRow({}, palette=self.palette_map, side=True)
        self._surface_map.on_zoom = lambda step: self.row_action(
            "map-zoom-in" if step > 0 else "map-zoom-out")
        self._surface_map.hide()
        split.addWidget(self._surface_map, 0)
        v.addLayout(split, 1)
        bar = QHBoxLayout()
        bar.setContentsMargins(4, 2, 4, 2)
        self._surface_bar = bar
        self._surface_buttons: list[QPushButton] = []
        self._surface_msg = QLabel("")
        self._surface_msg.setProperty("role", "dim")
        bar.addStretch(1)
        bar.addWidget(self._surface_msg)
        v.addLayout(bar)
        self._surface_rows: list | None = None
        self._surface_labels: list | None = None
        self._surface_hold = 0.0
        return page

    def _refresh_surface(self) -> None:
        from core import panel_actions
        from core.windows import mining as W
        rows, scene = W.split_map(W.surface(self.core).rows)
        self._surface_map.setVisible(scene is not None)
        if scene is not None:
            self._surface_map.set_scene(scene)
        if rows != self._surface_rows:
            self._surface_rows = rows
            self._surface_scroll.set_rows(self.render_rows(rows))
        acts = [a for a in panel_actions.actions(self.core, SURFACE_PANEL) if not a.get("row")]
        labels = [(a["id"], a["label"]) for a in acts]
        if labels != self._surface_labels:
            self._surface_labels = labels
            for b in self._surface_buttons:
                self._surface_bar.removeWidget(b)
                b.setParent(None)
                b.deleteLater()
            self._surface_buttons = []
            for i, (aid, label) in enumerate(labels):
                b = QPushButton(label)
                b.clicked.connect(lambda _c=False, a=aid: self.row_action(a))
                self._surface_bar.insertWidget(i, b)
                self._surface_buttons.append(b)
        if time.monotonic() >= self._surface_hold:
            self._surface_msg.setText(panel_actions.footer(self.core, SURFACE_PANEL))

    def row_action(self, action: str) -> None:
        """A Surface row or button: core/panel_actions.py runs it."""
        from core import panel_actions
        res = panel_actions.run(self.core, SURFACE_PANEL, action)
        self._surface_msg.setText(res.get("message") or "")
        self._surface_hold = time.monotonic() + MESSAGE_S
        self._refresh_surface()

    def refresh_data(self) -> None:
        """Reloads the visible tab only."""
        w = self._tabs.currentWidget()
        if w is None or not self.isVisible():
            return
        if w is self.surface:
            self._refresh_surface()
        elif w is self.grounds:
            from core.windows import mining as W
            rows = W.grounds(self.core).rows
            if rows != self._grounds_rows:
                self._grounds_rows = rows
                self.grounds.set_rows(self.render_rows(rows))
        else:
            w.refresh()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh_data()

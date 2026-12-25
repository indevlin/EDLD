"""gui/blocks/career.py — Statistics window (Qt): Session, and Career with its
pages (Summary, Combat, Explore, …) as a second row of tabs."""

from __future__ import annotations

from PySide6.QtWidgets import QTabWidget, QVBoxLayout, QWidget

from gui.block_base import GuiBlock

# Moved to core/windows/career.py; kept importable from here.
from core.windows.career import _fmt_distance, _fmt_pledged  # noqa: E402,F401


class CareerBlock(GuiBlock):
    BLOCK_TITLE = "STATISTICS"

    def _build_body(self, layout) -> None:
        from core.windows import career as W
        self._tabs = QTabWidget()
        self._tabs.setDocumentMode(True)
        self._tabs.setObjectName("statistics-tabs")
        self._panes: dict = {}
        session = self.scroll()
        self._panes["session"] = session
        self._tabs.addTab(session, "Session")
        page = QWidget()
        pl = QVBoxLayout(page)
        pl.setContentsMargins(0, 0, 0, 0)
        self._pages = QTabWidget()
        self._pages.setDocumentMode(True)
        self._pages.setObjectName("career-pages")
        for title, key in W.CAREER_PAGES:
            pane = self.scroll()
            self._panes[key] = pane
            self._pages.addTab(pane, title.replace("&", "&&"))   # & marks a shortcut in Qt
        pl.addWidget(self._pages, 1)
        self._tabs.addTab(page, "Career")
        layout.addWidget(self._tabs, 1)

    # What it shows is core/windows/career.py, drawn the same way in the
    # terminal and on EDAM.

    def refresh_data(self) -> None:
        from core.windows import career as W
        for tab in W.tabs(self.core):
            if tab.pages:
                for page in tab.pages:
                    self._repopulate(page.id, self.render_rows(page.rows))
            else:
                self._repopulate(tab.id, self.render_rows(tab.rows))

    def _repopulate(self, key: str, rows: list) -> None:
        scroll = self._panes.get(key)
        if scroll is None:
            return
        scroll.set_rows(rows or [self.text("—", "dim")])

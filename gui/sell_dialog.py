"""gui/sell_dialog.py — the sell table as a popup window.

The GUI counterpart of tui/sell_modal.py. Six tabs, each opening A to Z;
clicking a heading sorts by it (again to reverse), and the choice is kept.
"""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
)

from core.sell_table import is_numeric, sort_rows, tab_cells, tab_headings
from gui.theme import row_stripes, stylesheet


def _grid(tab: dict) -> QTableWidget:
    grid = QTableWidget(0, len(tab["columns"]))
    grid.setHorizontalHeaderLabels(tab_headings(tab))
    grid.verticalHeader().setVisible(False)
    grid.setSelectionMode(QAbstractItemView.NoSelection)
    grid.setEditTriggers(QAbstractItemView.NoEditTriggers)
    grid.setShowGrid(False)
    grid.setAlternatingRowColors(row_stripes())
    header = grid.horizontalHeader()
    header.setSectionsClickable(True)
    header.setSortIndicatorShown(False)
    for i in range(len(tab["columns"])):
        header.setSectionResizeMode(i, QHeaderView.Stretch if i == 0 else QHeaderView.ResizeToContents)
    return grid


def _fill(grid: QTableWidget, tab: dict, rows: list[dict]) -> None:
    cells = tab_cells(tab, rows)
    grid.setRowCount(len(cells))
    for i, row in enumerate(cells):
        for j, text in enumerate(row):
            item = QTableWidgetItem(text)
            if is_numeric(tab["columns"][j]):
                item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            grid.setItem(i, j, item)


class SellDialog(QDialog):
    """Six tabs of sortable price tables."""

    def __init__(self, parent, table: dict, theme: str = "default", sorts: dict | None = None,
                 on_sort: Callable[[str, str, bool], None] | None = None) -> None:
        super().__init__(parent)
        self._theme = theme
        self._sorts: dict = {k: tuple(v) for k, v in (sorts or {}).items()}
        self._on_sort = on_sort
        self._grids: dict[str, QTableWidget] = {}
        self._table: dict = {}

        self.setWindowTitle("Sell Table")
        self.setMinimumSize(720, 560)
        from gui.edcars import dialog_qss
        self.setStyleSheet(stylesheet(theme) + dialog_qss(theme))
        self.setWindowFlag(Qt.WindowCloseButtonHint, True)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(8)
        self._heading = QLabel()
        self._heading.setObjectName("sellHeading")
        lay.addWidget(self._heading)
        self._tabs = QTabWidget(self)
        lay.addWidget(self._tabs, 1)

        # Escape closes by Qt's own dialog convention; Ctrl+S is bound here so
        # the same key that opened the window also shuts it, matching the TUI.
        QShortcut(QKeySequence("Ctrl+S"), self, activated=self.close)
        self.set_table(table)

    def grid(self, tab_id: str) -> QTableWidget:
        return self._grids[tab_id]

    def _tab(self, tab_id: str) -> dict:
        return next(t for t in self._table.get("tabs", []) if t["id"] == tab_id)

    def sort_of(self, tab_id: str) -> tuple[str, bool]:
        tab = self._tab(tab_id)
        col, desc = self._sorts.get(tab_id, (tab["columns"][0], False))
        return (col, bool(desc)) if col in tab["columns"] else (tab["columns"][0], False)

    def _show(self, tab_id: str) -> None:
        tab, grid = self._tab(tab_id), self._grids[tab_id]
        col, desc = self.sort_of(tab_id)
        _fill(grid, tab, sort_rows(tab["rows"], col, desc))
        # The same marks as the TUI: Qt's own arrow points either way by style.
        grid.setHorizontalHeaderLabels([text + ((" ▼" if desc else " ▲") if key == col else "")
                                        for key, text in zip(tab["columns"], tab_headings(tab))])

    def sort_by(self, tab_id: str, index: int) -> None:
        """A heading clicked: sort by it, or reverse it if it already leads."""
        col = self._tab(tab_id)["columns"][index]
        cur, desc = self.sort_of(tab_id)
        desc = not desc if col == cur else is_numeric(col)
        self._sorts[tab_id] = (col, desc)
        self._show(tab_id)
        if self._on_sort is not None:
            self._on_sort(tab_id, col, desc)

    def set_table(self, table: dict) -> None:
        """Replace the contents, so the window can be refreshed in place."""
        self._table = table or {}
        self._heading.setText(self._table.get("source_label") or "Galactic Average")
        current = self._tabs.currentIndex()
        for i, tab in enumerate(self._table.get("tabs", [])):
            if tab["id"] not in self._grids:
                grid = _grid(tab)
                grid.horizontalHeader().sectionClicked.connect(
                    lambda index, t=tab["id"]: self.sort_by(t, index))
                self._grids[tab["id"]] = grid
                self._tabs.addTab(grid, tab["title"])
            self._show(tab["id"])
            # Counts live in the tab text, so each tab says how much is behind it.
            self._tabs.setTabText(i, f"{tab['title']} ({len(tab['rows'])})")
        self._tabs.setCurrentIndex(max(0, current))

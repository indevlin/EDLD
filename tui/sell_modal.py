"""tui/sell_modal.py — the sell table as a modal popup.

Six tabs: Current Cargo, Mining, Rhining, Commodities, Bartender, Black
Market, under a heading naming the market quoted. Each opens A to Z;
clicking a heading, or pressing its number (1–4), sorts by that column, and
again reverses it. The choice is kept for next time.

Opened and closed with Ctrl+S, and closed with Escape.
"""

from __future__ import annotations

from typing import Callable

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Label, TabbedContent, TabPane

from core.sell_table import is_numeric, sort_rows, tab_cells, tab_headings

#: Widths of the columns after the first, by column key.
WIDTHS = {"tons": 9, "price": 14, "last": 14, "average": 14, "kind": 7, "held": 8}


def tab_dom_id(tab_id: str) -> str:
    return f"sell-tab-{tab_id}"


class SortHeading(Label):
    """A column heading that sorts its tab when clicked."""

    def __init__(self, text: str, tab_id: str, index: int, **kw) -> None:
        super().__init__(text, **kw)
        self.tab_id, self.index = tab_id, index

    def on_click(self) -> None:
        self.screen.sort_by(self.tab_id, self.index)


class SellModal(ModalScreen):
    """Six sortable tables.  Dismiss with Ctrl+S or Escape."""

    BINDINGS = [
        Binding("escape", "dismiss", "Close"),
        Binding("ctrl+s", "dismiss", "Close"),
    ] + [Binding(str(n), f"sort_column({n - 1})", show=False) for n in range(1, 5)]

    def __init__(self, table: dict, sorts: dict | None = None,
                 on_sort: Callable[[str, str, bool], None] | None = None, **kw) -> None:
        super().__init__(**kw)
        self._table = table or {}
        self._sorts: dict = {k: tuple(v) for k, v in (sorts or {}).items()}
        self._on_sort = on_sort

    def _tab(self, tab_id: str) -> dict:
        return next(t for t in self._table.get("tabs", []) if t["id"] == tab_id)

    def sort_of(self, tab_id: str) -> tuple[str, bool]:
        tab = self._tab(tab_id)
        col, desc = self._sorts.get(tab_id, (tab["columns"][0], False))
        return (col, bool(desc)) if col in tab["columns"] else (tab["columns"][0], False)

    def compose(self) -> ComposeResult:
        label = self._table.get("source_label") or "Galactic Average"
        tabs = self._table.get("tabs", [])
        with Vertical(id="sell-outer"):
            yield Label(f" {label} ", id="sell-title", classes="block-title")
            yield Label("Sort: click a heading or press 1–4 · Close: Ctrl+S or Esc",
                        id="sell-hint", classes="dim")
            with TabbedContent(initial=tab_dom_id(tabs[0]["id"]) if tabs else "", id="sell-tabs"):
                for tab in tabs:
                    with TabPane(f"{tab['title']} ({len(tab['rows'])})", id=tab_dom_id(tab["id"])):
                        yield Horizontal(*self._headings(tab), classes="sell-row sell-head",
                                         id=f"sell-head-{tab['id']}")
                        yield VerticalScroll(*self._rows(tab), id=f"sell-rows-{tab['id']}", classes="sell-rows")

    def _headings(self, tab: dict) -> list:
        col, desc = self.sort_of(tab["id"])
        out = []
        for i, (key, text) in enumerate(zip(tab["columns"], tab_headings(tab))):
            mark = (" ▼" if desc else " ▲") if key == col else ""
            out.append(SortHeading(f"{i + 1} {text}{mark}", tab["id"], i, classes=self._cls(key, "sell-heading")))
        return out

    @staticmethod
    def _cls(key: str, base: str) -> str:
        return f"{base} sell-col-{key}" + (" sell-num" if is_numeric(key) else "")

    def _rows(self, tab: dict) -> list:
        col, desc = self.sort_of(tab["id"])
        cells = tab_cells(tab, sort_rows(tab["rows"], col, desc))
        if not cells:
            return [Label(self._empty_text(tab["id"]), classes="dim")]
        # Textual CSS has no :nth-child, so the stripe is a class applied
        # here rather than a selector in the stylesheet.
        return [Horizontal(*(Label(text, classes=self._cls(tab["columns"][j], "sell-name" if j == 0 else "sell-price"))
                             for j, text in enumerate(row)),
                           classes="sell-row" + (" sell-row-alt" if i % 2 else ""))
                for i, row in enumerate(cells)]

    def sort_by(self, tab_id: str, index: int) -> None:
        tab = self._tab(tab_id)
        if index >= len(tab["columns"]):
            return
        key = tab["columns"][index]
        cur, desc = self.sort_of(tab_id)
        desc = not desc if key == cur else is_numeric(key)
        self._sorts[tab_id] = (key, desc)
        for box, make in ((f"#sell-head-{tab_id}", self._headings), (f"#sell-rows-{tab_id}", self._rows)):
            node = self.query_one(box)
            node.remove_children()
            node.mount_all(make(tab))
        if self._on_sort is not None:
            self._on_sort(tab_id, key, desc)

    def action_sort_column(self, index: int) -> None:
        active = self.query_one("#sell-tabs", TabbedContent).active
        self.sort_by(active.removeprefix("sell-tab-"), index)

    @staticmethod
    def _empty_text(tab_id: str) -> str:
        return {"cargo": "The hold is empty."}.get(tab_id, "Nothing to list yet.")

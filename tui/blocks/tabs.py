"""tui/blocks/tabs.py — A window drawn straight from core/windows tabs (Textual).

``tabs(core)`` gives the window's tabs; one tab is drawn without a tab bar.
A tab with pages draws them as a second row of tabs inside it.
The tab set may change (a carrier owned or not): the window is rebuilt then.
"""
from __future__ import annotations

from typing import Callable

from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Label, TabbedContent, TabPane

from tui.block_base import TuiBlock


class TabsBlock(TuiBlock):
    BLOCK_TITLE = ""

    def __init__(self, core, tabs: Callable, title: str = "", **kw) -> None:
        super().__init__(core, **kw)
        self._tabs_fn = tabs
        self.BLOCK_TITLE = title
        self._shape: list[tuple] | None = None
        self._shown: dict[str, list] = {}

    def compose(self) -> ComposeResult:
        if self.BLOCK_TITLE:
            yield Label(self.BLOCK_TITLE, classes="block-title")
        from core import extras
        top = extras.tui_row(self.core, self.id or "")
        if top is not None:
            yield top
        shape = self._shape or []
        if len(shape) == 1 and not shape[0][2]:
            yield VerticalScroll(id=self._pane_id(shape[0][0]))
        elif shape:
            with TabbedContent():
                for tid, title, pages in shape:
                    with TabPane(title, id=f"{self._pane_id(tid)}-tab"):
                        if pages:
                            with TabbedContent(classes="sub-tabs"):
                                for pid, ptitle in pages:
                                    with TabPane(ptitle, id=f"{self._pane_id(pid)}-tab"):
                                        yield VerticalScroll(id=self._pane_id(pid))
                        else:
                            yield VerticalScroll(id=self._pane_id(tid))

    def _tabs(self) -> list:
        try:
            return list(self._tabs_fn(self.core) or [])
        except TypeError:
            return []

    def _pane_id(self, tid: str) -> str:
        return f"{self.id or 'tabs'}-{tid}"

    async def _rebuild(self) -> None:
        await self.recompose()
        self.refresh_data()

    def refresh_data(self) -> None:
        tabs = self._tabs()
        shape = [(t.id, t.title, tuple((p.id, p.title) for p in t.pages)) for t in tabs]
        if shape != self._shape:
            self._shape = shape
            self._shown = {}
            self.call_later(self._rebuild)
            return
        for t in [p for t in tabs for p in (t.pages or [t])]:
            if self._shown.get(t.id) == t.rows:
                continue
            try:
                scroll = self.query_one(f"#{self._pane_id(t.id)}", VerticalScroll)
            except Exception:
                continue
            self._shown[t.id] = t.rows
            scroll.remove_children()
            widgets = self.render_rows(t.rows) or [Label("—", classes="dim")]
            scroll.mount(*widgets)

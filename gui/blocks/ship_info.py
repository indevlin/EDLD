"""gui/blocks/ship_info.py — Ship window (Qt).

The vessel's name; Stats and Modules side by side, Cargo along the foot
(core.edcars.SHIP_LAYOUT).
"""

from __future__ import annotations

from core.ui_helpers import cargo_cols, fmt_cargo_cr, is_limpet
from core.windows.ship import fmt_health as _fmt_health  # noqa: F401
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)
from gui.markup import to_html
from gui.block_base import GuiBlock, RowScroll


# Re-exported from core.ui_helpers; imported from here by tests.
_fmt_cr     = fmt_cargo_cr
_cargo_cols = cargo_cols
_is_limpet  = is_limpet


class ShipInfoBlock(GuiBlock):
    BLOCK_TITLE = "SHIP"

    def _build_body(self, layout) -> None:
        from core.edcars import SHIP_LAYOUT
        top, foot = SHIP_LAYOUT
        self._hdr1 = self.text("", "section-hdr", wrap=False)
        layout.addWidget(self._hdr1)

        # Stats and Modules side by side.
        body = QWidget()
        cols = QHBoxLayout(body)
        cols.setContentsMargins(0, 0, 0, 0)
        cols.setSpacing(12)
        self._stats = self.scroll()
        cols.addWidget(self._stats, top.widths[0])
        mods = QWidget()
        ml = QVBoxLayout(mods)
        ml.setContentsMargins(0, 0, 0, 0)
        ml.setSpacing(2)
        self._mods_hdr = self.text("", "section-hdr", wrap=False)
        ml.addWidget(self._mods_hdr)
        self._mods = self.scroll()
        ml.addWidget(self._mods, 1)
        cols.addWidget(mods, top.widths[1])
        layout.addWidget(body, top.weight)

        # Cargo along the foot: the market it is priced at, the manifest,
        # then the target controls.
        cargo_page = QWidget()
        cargo_page_layout = QVBoxLayout(cargo_page)
        cargo_page_layout.setContentsMargins(0, 6, 0, 0)
        cargo_page_layout.setSpacing(2)
        chdr = QWidget()
        hl = QHBoxLayout(chdr)
        hl.setContentsMargins(0, 0, 8, 0)
        hl.setSpacing(8)
        hl.addWidget(self.text("CARGO", "section-hdr", wrap=False), 1, Qt.AlignVCenter)
        self._price_src = QLabel()
        self._price_src.setTextFormat(Qt.RichText)
        self._price_src.setProperty("role", "dim")
        self._price_src.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        hl.addWidget(self._price_src, 0, Qt.AlignVCenter)
        cargo_page_layout.addWidget(chdr)

        self._cargo_scroll = RowScroll()
        cargo_page_layout.addWidget(self._cargo_scroll, 1)

        footer = QWidget()
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(6, 2, 6, 2)
        fl.setSpacing(8)
        self._target_btn = QPushButton("Set Target")
        self._target_btn.setProperty("role", "link")
        self._target_btn.clicked.connect(self._on_set_target)
        self._galavg_btn = QPushButton("Gal. Avg")
        self._galavg_btn.setProperty("role", "link")
        self._galavg_btn.setToolTip(
            "Price the manifest at galactic average, ignoring the target "
            "market and the station docked at")
        self._galavg_btn.clicked.connect(self._on_galactic_average)
        self._target_lbl = QLabel()
        self._target_lbl.setProperty("role", "dim")
        self._target_lbl.setTextFormat(Qt.RichText)
        self._target_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        fl.addWidget(self._target_btn, 0)
        fl.addWidget(self._galavg_btn, 0)
        fl.addWidget(self._target_lbl, 1)
        cargo_page_layout.addWidget(footer)
        layout.addWidget(cargo_page, foot.weight)

    # ── Target market search ──────────────────────────────────────────────────

    def _on_set_target(self) -> None:
        spansh = self.core._plugins.get("spansh")
        if spansh is None:
            return

        from gui.search_dialog import SearchDialog

        def _on_select(result: dict | None) -> None:
            if not result:
                return
            name    = result.get("name", "")
            raw_rec = result.get("_rec") or result
            spansh.set_target(name, result.get("system", ""), _record=raw_rec)
            self.refresh_data()

        dlg = SearchDialog(
            parent       = self.window(),
            title        = "Set Target Market",
            placeholder  = "Station name…",
            search_fn    = spansh.search,
            result_label = lambda r: f"{r['name']}  {r.get('system', '')}",
            theme        = self.theme,
        )
        dlg.accepted_result.connect(_on_select)
        dlg.exec()

    def _on_galactic_average(self) -> None:
        """Pin the manifest to galactic average."""
        self.core.state.cargo_price_galactic = True
        spansh = self.core._plugins.get("spansh")
        if spansh is not None:
            spansh.clear_target()
        self.refresh_data()

    # ── Refresh ───────────────────────────────────────────────────────────────

    def refresh_data(self) -> None:
        # The window's content is core/windows/ship.py, drawn here as it is
        # in the terminal window and on EDAM.
        from core.windows import ship as W
        self._hdr1.set_text(W.header(self.core))
        self._stats.set_rows(self.render_rows(W.stats(self.core).rows))
        mods = W.modules(self.core)
        self._mods_hdr.set_text(mods.heading or "MODULES")
        self._mods.set_rows(self.render_rows(mods.rows))
        src, target = W.price_source(self.core)
        self._price_src.setText(to_html(f" {src} ", self.palette_map))
        self._target_lbl.setText(to_html(target, self.palette_map))
        self._cargo_scroll.set_rows(self.render_rows(W.cargo(self.core).rows))

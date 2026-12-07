"""gui/blocks/surface.py — Surface window (Qt): what is round you on a body, live.

The rows on the left, the map on the right, square and as tall as the window.
Above them Settings: each situation's default mode, which ones bring this
panel up, and the panel to hand back to on boarding the ship. The mode is the
Role slot's switch (gui/edcars.py RolePage). Under them the mode's
buttons (core/panel_actions.py) and the line beside them.
"""
from __future__ import annotations

import time

from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QGridLayout,
                               QHBoxLayout, QLabel, QPushButton, QVBoxLayout)

from gui.block_base import GuiBlock, MapRow

SURFACE_PANEL = "surface.surface"
#: How long a button's answer stays beside the buttons before the footer returns.
MESSAGE_S = 4.0


def _plugin(core):
    return (getattr(core, "_plugins", None) or {}).get("surface_mining")


class SurfaceBlock(GuiBlock):
    BLOCK_TITLE = "SURFACE"

    def _build_body(self, layout) -> None:
        top = QHBoxLayout()
        top.setContentsMargins(4, 2, 4, 2)
        top.addStretch(1)
        self._settings_btn = QPushButton("Settings…")
        self._settings_btn.clicked.connect(self.open_settings)
        top.addWidget(self._settings_btn)
        layout.addLayout(top)

        split = QHBoxLayout()
        split.setContentsMargins(0, 0, 0, 0)
        split.setSpacing(6)
        self._scroll = self.scroll()
        split.addWidget(self._scroll, 1)
        self._map = MapRow({}, palette=self.palette_map, side=True)
        self._map.on_zoom = lambda step: self.row_action(
            "map-zoom-in" if step > 0 else "map-zoom-out")
        self._map.hide()
        split.addWidget(self._map, 0)
        layout.addLayout(split, 1)

        bar = QHBoxLayout()
        bar.setContentsMargins(4, 2, 4, 2)
        self._bar = bar
        self._buttons: list[QPushButton] = []
        self._msg = QLabel("")
        self._msg.setProperty("role", "dim")
        bar.addStretch(1)
        bar.addWidget(self._msg)
        layout.addLayout(bar)
        self._rows: list | None = None
        self._labels: list | None = None
        self._hold = 0.0
        if _plugin(self.core) is None:
            self._settings_btn.setEnabled(False)

    # ── mode and settings ───────────────────────────────────────────────────


    def open_settings(self) -> None:
        plugin = _plugin(self.core)
        if plugin is None:
            return
        dlg = SurfaceSettings(plugin, self)
        if dlg.exec() == QDialog.Accepted:
            dlg.save()
            self.refresh_data()

    # ── refresh ─────────────────────────────────────────────────────────────

    def refresh_data(self) -> None:
        from core import panel_actions
        from core.windows import surface as W
        if not self.isVisible():
            return
        rows, scene = W.split_map(W.surface(self.core).rows)
        rows = [r for r in rows if not (r[0] == "kv" and r[1] == "Mode")]
        self._map.setVisible(scene is not None)
        if scene is not None:
            self._map.set_scene(scene)
        if rows != self._rows:
            self._rows = rows
            self._scroll.set_rows(self.render_rows(rows))
        acts = [a for a in panel_actions.actions(self.core, SURFACE_PANEL)
                if not a.get("row")]
        labels = [(a["id"], a["label"]) for a in acts]
        if labels != self._labels:
            self._labels = labels
            for b in self._buttons:
                self._bar.removeWidget(b)
                b.setParent(None)
                b.deleteLater()
            self._buttons = []
            for i, (aid, label) in enumerate(labels):
                b = QPushButton(label)
                b.clicked.connect(lambda _c=False, a=aid: self.row_action(a))
                self._bar.insertWidget(i, b)
                self._buttons.append(b)
        if time.monotonic() >= self._hold:
            self._msg.setText(panel_actions.footer(self.core, SURFACE_PANEL))

    def row_action(self, action: str) -> None:
        """A row, a button or the map: core/panel_actions.py runs it."""
        from core import panel_actions
        res = panel_actions.run(self.core, SURFACE_PANEL, action)
        self._msg.setText(res.get("message") or "")
        self._hold = time.monotonic() + MESSAGE_S
        self.refresh_data()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh_data()


class SurfaceSettings(QDialog):
    """Each situation's default mode and whether entering it brings up the
    Surface panel; the panel to hand back to on boarding the ship."""

    def __init__(self, plugin, parent=None) -> None:
        from core import surface_modes as M
        super().__init__(parent)
        self.setWindowTitle("Surface settings")
        self._plugin = plugin
        prefs = plugin.surface_prefs()
        grid = QGridLayout()
        grid.addWidget(QLabel("In"), 0, 0)
        grid.addWidget(QLabel("Mode by default"), 0, 1)
        grid.addWidget(QLabel("Bring up Surface"), 0, 2)
        self._modes: dict[str, QComboBox] = {}
        self._shows: dict[str, QCheckBox] = {}
        for row, sit in enumerate(M.SETTABLE, start=1):
            grid.addWidget(QLabel(M.SITUATION_LABEL[sit]), row, 0)
            combo = QComboBox()
            if sit != "ship":
                combo.addItem("Automatic", "")
            for mid, label in M.MODES:
                combo.addItem(label, mid)
            cur = prefs["defaults"][sit] if sit == "ship" or sit in prefs["set"] else ""
            combo.setCurrentIndex(max(0, combo.findData(cur)))
            grid.addWidget(combo, row, 1)
            self._modes[sit] = combo
            if sit in M.SHOWABLE:
                box = QCheckBox()
                box.setChecked(prefs["show"][sit])
                grid.addWidget(box, row, 2)
                self._shows[sit] = box
        v = QVBoxLayout(self)
        v.addLayout(grid)
        ret = QHBoxLayout()
        ret.addWidget(QLabel("On boarding the ship, from Surface, return to"))
        self._return = QComboBox()
        for sid, name in M.RETURN_PANELS:
            self._return.addItem(name, sid)
        self._return.setCurrentIndex(max(0, self._return.findData(prefs["return"])))
        ret.addWidget(self._return)
        ret.addStretch(1)
        v.addLayout(ret)
        note = QLabel("Automatic takes the role you come from: the ship's, or the SRV's on foot. "
                      "A mode picked on the panel holds until you board the ship; fighting "
                      "switches to Combat until two quiet minutes pass.")
        note.setWordWrap(True)
        note.setProperty("role", "dim")
        v.addWidget(note)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        v.addWidget(buttons)

    def save(self) -> dict:
        return self._plugin.set_surface_prefs(
            defaults={k: c.currentData() for k, c in self._modes.items()},
            show={k: b.isChecked() for k, b in self._shows.items()},
            ret=self._return.currentData())

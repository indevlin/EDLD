"""gui/profiles_dialog.py — commander profiles (core/profiles.py): the list,
with the one running marked, and New, Copy, From global settings, Delete and
Switch. Switching restarts EDLD in the profile chosen."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QHBoxLayout, QInputDialog, QLabel, QListWidget, QListWidgetItem,
    QMessageBox, QPushButton, QVBoxLayout,
)

from core import profiles as P


class ProfilesDialog(QDialog):
    def __init__(self, core, parent=None, on_switch=None) -> None:
        super().__init__(parent)
        self._core = core
        self._cfg = core.cfg
        self._on_switch = on_switch
        self.setWindowTitle("Profiles")
        self.setMinimumWidth(420)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Each profile keeps only what differs from the global settings: "
                             "a journal folder, API keys, a webhook. Switching restarts EDLD."))
        self._list = QListWidget()
        self._list.setObjectName("profiles-list")
        self._list.currentItemChanged.connect(lambda *_: self._enable())
        self._list.itemDoubleClicked.connect(lambda *_: self._switch())
        lay.addWidget(self._list, 1)
        row = QHBoxLayout()
        self._buttons = {}
        for key, label, fn in (("new", "+ New", self._new), ("copy", "Copy", self._copy),
                               ("global", "From global settings", self._from_global),
                               ("rename", "Rename", self._rename),
                               ("delete", "− Delete", self._delete)):
            b = QPushButton(label)
            b.setObjectName(f"profiles-{key}")
            b.clicked.connect(fn)
            row.addWidget(b)
            self._buttons[key] = b
        lay.addLayout(row)
        bottom = QHBoxLayout()
        self._msg = QLabel("")
        self._msg.setWordWrap(True)
        bottom.addWidget(self._msg, 1)
        self._go = QPushButton("Switch and restart")
        self._go.setObjectName("profiles-switch")
        self._go.setProperty("role", "primary")
        self._go.clicked.connect(self._switch)
        close = QPushButton("Close")
        close.clicked.connect(self.reject)
        bottom.addWidget(self._go)
        bottom.addWidget(close)
        lay.addLayout(bottom)
        self._fill()

    # ── the list ─────────────────────────────────────────────────────────────

    def _active(self) -> str:
        return self._cfg.config_profile or P.DEFAULT

    def _config(self) -> dict:
        try:
            return P._read(self._cfg.config_path)
        except Exception:
            return {}

    def _fill(self, select: str | None = None) -> None:
        self._list.clear()
        active = self._active()
        for name in [P.DEFAULT] + P.names(self._config()):
            item = QListWidgetItem(f"{name}  — running" if name == active else name)
            item.setData(Qt.UserRole, name)
            self._list.addItem(item)
            if name == (select or active):
                self._list.setCurrentItem(item)
        self._enable()

    def _chosen(self) -> str:
        item = self._list.currentItem()
        return item.data(Qt.UserRole) if item is not None else ""

    def _enable(self) -> None:
        chosen, active = self._chosen(), self._active()
        self._go.setEnabled(bool(chosen) and chosen != active)
        self._buttons["delete"].setEnabled(chosen not in ("", P.DEFAULT, active))
        self._buttons["copy"].setEnabled(bool(chosen))
        self._buttons["rename"].setEnabled(chosen not in ("", P.DEFAULT))

    def _say(self, ok: bool, msg: str) -> None:
        self._msg.setText(msg if ok else f"<span style='color:#e05c5c'>{msg}</span>")

    # ── actions ──────────────────────────────────────────────────────────────

    def _ask_name(self, title: str, text: str = "") -> str:
        name, ok = QInputDialog.getText(self, title, "Profile name:", text=text)
        return P.tidy(name) if ok else ""

    def _data_dir(self):
        from core.state import EDLD_DATA_DIR
        return EDLD_DATA_DIR

    def _make(self, title: str, source) -> None:
        name = self._ask_name(title)
        if not name:
            return
        ok, msg = P.create(self._cfg.config_path, name, source)
        self._say(ok, msg + (" Switch to it to change its settings in Options." if ok else ""))
        if ok:
            self._fill(select=P.find(self._config(), name) or name)

    def _rename(self) -> None:
        old = self._chosen()
        if old in ("", P.DEFAULT):
            return
        running = old == self._active()
        new = self._ask_name(f"Rename {old}", old)
        if not new or new == old:
            return
        if running and QMessageBox.question(
                self, "Rename profile",
                f"{old} is running. Rename it {new} and restart EDLD?",
                QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel) != QMessageBox.Yes:
            return
        ok, msg = P.rename(self._cfg.config_path, old, new, self._data_dir(),
                           self._cfg.config_profile)
        self._say(ok, msg)
        if not ok:
            return
        if running:
            P.switch(self._cfg.config_path, new)
            self.accept()
            if self._on_switch is not None:
                self._on_switch()
            return
        self._fill(select=P.find(self._config(), new))

    def _new(self) -> None:
        self._make("New profile", None)

    def _copy(self) -> None:
        chosen = self._chosen()
        self._make(f"Copy {chosen}", P.GLOBAL if chosen == P.DEFAULT else chosen)

    def _from_global(self) -> None:
        self._make("Profile from the global settings", P.GLOBAL)

    def _delete(self) -> None:
        name = self._chosen()
        if QMessageBox.question(self, "Delete profile",
                                f"Delete profile {name}? Its settings and its paired devices "
                                "go; commander data stays.",
                                QMessageBox.Yes | QMessageBox.Cancel,
                                QMessageBox.Cancel) != QMessageBox.Yes:
            return
        ok, msg = P.delete(self._cfg.config_path, name, self._cfg.config_profile,
                           self._data_dir())
        self._say(ok, msg)
        if ok:
            self._fill()

    def _switch(self) -> None:
        name = self._chosen()
        if not name or name == self._active():
            return
        P.switch(self._cfg.config_path, name)
        self.accept()
        if self._on_switch is not None:
            self._on_switch()

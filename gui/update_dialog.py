"""gui/update_dialog.py — a new release, offered in place (core/selfupdate.py).

Update and restart downloads the release on a worker thread, checks its
signature and checksum, puts it in place of this copy and closes the window;
the new copy starts as this one exits. Later closes the dialog; Skip this
version stops it being offered until a newer one is out.

With ``force`` the latest release is installed even when it is this
version, and there is nothing to skip.
"""
from __future__ import annotations

import threading

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QLabel, QProgressBar, QPushButton, QTextBrowser, QVBoxLayout,
)


class UpdateDialog(QDialog):
    _progress = Signal(int, int)
    _done = Signal(object, object)

    def __init__(self, parent, repo: str, version: str, updater, theme: str = "default",
                 on_installed=None, force: bool = False) -> None:
        super().__init__(parent)
        from gui.eng_dialogs import _dress
        self._repo, self._version, self._updater = repo, version, updater
        self._on_installed = on_installed
        self._info = None
        self._force = force
        self.setWindowTitle("Force Update" if force else f"EDLD v{version}")
        self.setMinimumSize(560, 420)
        _dress(self, theme)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(8)
        self._head = QLabel(f"Reading the latest release (this copy is v{version})…"
                            if force else f"EDLD v{version} is out.")
        self._head.setWordWrap(True)
        lay.addWidget(self._head)
        self._notes = QTextBrowser()
        self._notes.setOpenExternalLinks(True)
        self._notes.setPlainText("Reading the release notes…")
        lay.addWidget(self._notes, 1)
        self._bar = QProgressBar()
        self._bar.setVisible(False)
        lay.addWidget(self._bar)
        self._status = QLabel("")
        self._status.setWordWrap(True)
        self._status.setProperty("role", "dim")
        lay.addWidget(self._status)
        self._buttons = QDialogButtonBox()
        self._go = QPushButton("Reinstall and restart" if force else "Update and restart")
        self._go.setDefault(True)
        self._later = QPushButton("Later")
        self._skip = QPushButton("Skip this version")
        for b, role in ((self._go, QDialogButtonBox.AcceptRole),
                        (self._skip, QDialogButtonBox.DestructiveRole),
                        (self._later, QDialogButtonBox.RejectRole)):
            self._buttons.addButton(b, role)
        self._go.clicked.connect(self._start)
        self._later.clicked.connect(self.reject)
        self._skip.clicked.connect(self._skip_it)
        self._skip.setVisible(not force)
        lay.addWidget(self._buttons)
        self._progress.connect(self._show_progress)
        self._done.connect(self._finish)
        self._go.setEnabled(False)
        threading.Thread(target=self._read_notes, daemon=True, name="update-notes").start()

    def _read_notes(self) -> None:
        from core import selfupdate
        try:
            self._done.emit(("notes", selfupdate.release_info(self._repo)), None)
        except Exception as exc:
            self._done.emit(("notes", None), str(exc))

    def _skip_it(self) -> None:
        self._updater.skip(self._version)
        self.reject()

    def _start(self) -> None:
        if self._info is None:
            return
        self._go.setEnabled(False)
        self._skip.setEnabled(False)
        self._bar.setVisible(True)
        self._bar.setRange(0, 0)
        self._status.setText("Downloading and checking…")

        def work():
            from core import selfupdate
            try:
                staged = selfupdate.prepare(self._info, lambda d, t: self._progress.emit(d, t))
                program = selfupdate.install(staged)
                self._done.emit(("installed", program), None)
            except Exception as exc:
                self._done.emit(("installed", None), str(exc) or type(exc).__name__)
        threading.Thread(target=work, daemon=True, name="update").start()

    def _show_progress(self, done: int, total: int) -> None:
        if total:
            self._bar.setRange(0, total)
            self._bar.setValue(done)

    def _finish(self, result, error) -> None:
        kind, value = result
        if kind == "notes":
            if error or value is None:
                self._notes.setPlainText(f"The release notes could not be read: {error}")
                return
            self._info = value
            self._notes.setMarkdown(value.get("notes") or "(No notes.)")
            if self._force:
                self._head.setText(f"The latest release, v{value.get('version') or '?'}, "
                                   f"is installed in place of this copy (v{self._version}).")
            from core import selfupdate
            why = selfupdate.blocked()
            if why:
                self._status.setText(why)
                return
            self._go.setEnabled(True)
            return
        self._bar.setVisible(False)
        if error:
            self._status.setText(f"Not updated: {error}")
            self._go.setEnabled(True)
            self._skip.setEnabled(True)
            return
        from core import selfupdate
        selfupdate.restart_on_exit(value)
        self._status.setText("Updated. EDLD starts again now.")
        self.accept()
        if self._on_installed is not None:
            self._on_installed()

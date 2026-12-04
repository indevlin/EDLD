"""tui/update_modal.py — a new release, offered in place (core/selfupdate.py).

The terminal counterpart of gui/update_dialog.py: Restart and update
downloads and checks the release on a worker thread, puts it in place and
quits; the new copy starts in the same terminal as this one exits.
"""
from __future__ import annotations

import threading

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Label, Static


class UpdateModal(ModalScreen):
    BINDINGS = [Binding("escape", "dismiss", "Later")]

    def __init__(self, repo: str, version: str, updater, **kw) -> None:
        super().__init__(**kw)
        self._repo, self._version, self._updater = repo, version, updater
        self._info = None
        self._busy = False

    def compose(self) -> ComposeResult:
        with Vertical(id="eng-modal-outer"):
            yield Label(f" EDLD v{self._version} is out ", classes="block-title")
            with VerticalScroll(id="update-notes"):
                yield Static("Reading the release notes…", id="update-notes-text")
            yield Label("", id="update-status", classes="dim")
            with Horizontal(classes="eng-modal-buttons"):
                yield Button("Restart and update", id="update-go", variant="primary",
                             disabled=True)
                yield Button("Skip this version", id="update-skip")
                yield Button("Later", id="update-later")

    def on_mount(self) -> None:
        threading.Thread(target=self._notes, daemon=True, name="update-notes").start()

    def _notes(self) -> None:
        from core import selfupdate
        try:
            info = selfupdate.release_info(self._repo)
            self.app.call_from_thread(self._got_notes, info, None)
        except Exception as exc:
            self.app.call_from_thread(self._got_notes, None, str(exc))

    def _got_notes(self, info, error) -> None:
        text = self.query_one("#update-notes-text", Static)
        if error or info is None:
            text.update(Text(f"The release notes could not be read: {error}"))
            return
        self._info = info
        text.update(Text(info.get("notes") or "(No notes.)"))
        self.query_one("#update-go", Button).disabled = False

    def _status(self, msg: str) -> None:
        self.query_one("#update-status", Label).update(Text(msg))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        bid = event.button.id
        if bid == "update-later":
            self.dismiss()
        elif bid == "update-skip":
            self._updater.skip(self._version)
            self.dismiss()
        elif bid == "update-go" and self._info is not None and not self._busy:
            self._busy = True
            event.button.disabled = True
            self._status("Downloading and checking…")
            threading.Thread(target=self._work, daemon=True, name="update").start()

    def _work(self) -> None:
        from core import selfupdate

        def progress(done, total):
            if total:
                self.app.call_from_thread(self._status,
                                          f"Downloading… {done * 100 // total}%")
        try:
            program = selfupdate.install(selfupdate.prepare(self._info, progress))
            self.app.call_from_thread(self._installed, program, None)
        except Exception as exc:
            self.app.call_from_thread(self._installed, None, str(exc) or type(exc).__name__)

    def _installed(self, program, error) -> None:
        self._busy = False
        if error:
            self._status(f"Not updated: {error}")
            self.query_one("#update-go", Button).disabled = False
            return
        from core import selfupdate
        selfupdate.restart_on_exit(program)
        self.app.exit()

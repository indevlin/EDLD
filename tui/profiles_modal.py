"""tui/profiles_modal.py — commander profiles (core/profiles.py) in the
terminal: pick one to switch to or delete, or name a new one, empty, a copy of
the one picked, or a copy of the global settings; or rename the one picked.
Switching, or renaming the running profile, restarts EDLD."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label

from core import profiles as P
from tui.select import Select


class ProfilesModal(ModalScreen):
    BINDINGS = [Binding("escape", "dismiss", "Close")]

    def __init__(self, core, on_switch=None, **kw) -> None:
        super().__init__(**kw)
        self._core = core
        self._cfg = core.cfg
        self._on_switch = on_switch

    def _data_dir(self):
        from core.state import EDLD_DATA_DIR
        return EDLD_DATA_DIR

    def _active(self) -> str:
        return self._cfg.config_profile or P.DEFAULT

    def _options(self) -> list:
        try:
            config = P._read(self._cfg.config_path)
        except Exception:
            config = {}
        active = self._active()
        return [(f"{n}  — running" if n == active else n, n)
                for n in [P.DEFAULT] + P.names(config)]

    def compose(self) -> ComposeResult:
        with Vertical(id="eng-modal-outer", classes="eng-modal-small"):
            yield Label(" Profiles ", classes="block-title")
            yield Label("Each keeps only what differs from the global settings. "
                        "Switching restarts EDLD.", classes="dim")
            yield Select(self._options(), value=self._active(), id="profiles-pick",
                         allow_blank=False)
            with Horizontal(classes="eng-modal-buttons"):
                yield Button("Switch", id="profiles-switch", variant="primary")
                yield Button("Delete", id="profiles-delete")
            yield Input(placeholder="Profile name", id="profiles-name")
            with Horizontal(classes="eng-modal-buttons"):
                yield Button("New", id="profiles-new")
                yield Button("Rename picked", id="profiles-rename")
                yield Button("Copy picked", id="profiles-copy")
                yield Button("From global", id="profiles-global")
                yield Button("Close", id="profiles-close")
            yield Label("", id="profiles-msg", classes="dim")

    def _say(self, ok: bool, msg: str) -> None:
        self.query_one("#profiles-msg", Label).update(msg if ok else f"[red]{msg}[/red]")

    def _refill(self, select: str | None = None) -> None:
        pick = self.query_one("#profiles-pick", Select)
        pick.set_options(self._options())
        pick.value = select or self._active()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        bid = event.button.id or ""
        picked = self.query_one("#profiles-pick", Select).value
        picked = picked if isinstance(picked, str) else ""
        name = P.tidy(self.query_one("#profiles-name", Input).value)
        path = self._cfg.config_path
        if bid == "profiles-close":
            self.dismiss()
        elif bid == "profiles-switch":
            if not picked or picked == self._active():
                self._say(False, "Pick another profile to switch to.")
                return
            P.switch(path, picked)
            self.dismiss()
            if self._on_switch is not None:
                self._on_switch()
        elif bid == "profiles-delete":
            if picked in ("", P.DEFAULT):
                self._say(False, "Default is the global settings; it cannot be deleted.")
                return
            ok, msg = P.delete(path, picked, self._cfg.config_profile, self._data_dir())
            self._say(ok, msg)
            if ok:
                self._refill()
        elif bid == "profiles-rename":
            if picked in ("", P.DEFAULT):
                self._say(False, "Default is the global settings; it has no name to change.")
                return
            if not name:
                self._say(False, "Type the new name above, then Rename picked.")
                return
            if picked == self._active() and getattr(self, "_armed", None) != (picked, name):
                self._armed = (picked, name)
                self._say(True, f"{picked} is running: press Rename picked again to rename "
                                f"it {name} and restart EDLD.")
                return
            self._armed = None
            ok, msg = P.rename(path, picked, name, self._data_dir(), self._cfg.config_profile)
            self._say(ok, msg)
            if not ok:
                return
            self.query_one("#profiles-name", Input).value = ""
            if picked == self._active():
                P.switch(path, P.tidy(name))
                self.dismiss()
                if self._on_switch is not None:
                    self._on_switch()
                return
            self._refill(select=P.find(P._read(path), name))
        elif bid in ("profiles-new", "profiles-copy", "profiles-global"):
            source = {"profiles-new": None, "profiles-global": P.GLOBAL}.get(
                bid, P.GLOBAL if picked == P.DEFAULT else picked)
            ok, msg = P.create(path, name, source)
            self._say(ok, msg + (" Switch to it to change its settings in Options." if ok else ""))
            if ok:
                self.query_one("#profiles-name", Input).value = ""
                self._refill(select=P.find(P._read(path), name) or name)

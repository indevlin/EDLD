"""components/updater.py — whether to offer a new release in place, and the
Options tab for it.

core/updates.py finds a newer release; this decides whether the windows
offer to install it (core/selfupdate.py): updating in place is on, the
release is not one the commander chose to skip, and this copy can replace
itself. The skipped release is kept in updater.json.
"""
from __future__ import annotations

from core.plugin_loader import BasePlugin
from core.settings_spec import Action, Heading, Setting, SettingsSpecMixin


class UpdaterPlugin(SettingsSpecMixin, BasePlugin):
    PLUGIN_NAME = "updater"
    PLUGIN_DISPLAY = "Updates"
    PLUGIN_VERSION = "1.0.0"
    PLUGIN_DESCRIPTION = "Offers a new release and installs it in place, checked and signed."
    SUBSCRIBED_EVENTS: list[str] = []

    SETTINGS_SECTION = "Updates"
    SETTINGS_TAB = ("pref-tab-updates", "Updates")
    SETTINGS = (
        Heading("Updates",
                "A new release is downloaded, its signature and checksum checked, and "
                "put in place of this copy when you say so; EDLD then starts again."),
        Setting("InPlace", "Offer to install new releases in place", bool, True),
        Action("check-now", "Check now"),
        Action("force-update", "Force Update…"),
        Action("rollback", "Put back the previous copy"),
    )

    def settings_open(self, action_id: str, host) -> str | None:
        """Force Update over Options, as Help → Force Update… (desktop) or
        the palette's Force Update (terminal) opens it."""
        if action_id != "force-update":
            return None
        from core.state import GITHUB_REPO, VERSION
        if hasattr(host, "app") and hasattr(host.app, "push_screen"):
            from tui.update_modal import UpdateModal
            host.app.push_screen(UpdateModal(GITHUB_REPO, VERSION, self, force=True))
            return ""
        from gui.preferences import parent_window
        from gui.update_dialog import UpdateDialog
        main = parent_window(host)
        theme = getattr(main, "_theme", "default")

        def installed():
            # Options first: a window still open keeps EDLD from exiting.
            host.reject()
            if main is not None and main is not host:
                main.close()
        UpdateDialog(host, GITHUB_REPO, VERSION, self, theme=theme,
                     on_installed=installed, force=True).open()
        return ""

    def blocked(self) -> str:
        from core import selfupdate
        return selfupdate.blocked()

    def offer(self, version: str) -> bool:
        """Whether to offer ``version`` in place."""
        if not self.settings().get("InPlace", True) or self.blocked():
            return False
        return str(self._read().get("skip") or "") != str(version)

    def skip(self, version: str) -> None:
        data = self._read()
        data["skip"] = str(version)
        try:
            self.storage.write_json(data)
        except Exception:
            pass

    def _read(self) -> dict:
        try:
            return self.storage.read_json() or {}
        except Exception:
            return {}

    def settings_action(self, action_id: str) -> str:
        from core import selfupdate
        from core.state import GITHUB_REPO, VERSION, version_key
        if action_id == "rollback":
            msg = selfupdate.rollback()
            return msg + (" Start EDLD again to use it." if msg.startswith("Put back") else "")
        if action_id == "force-update":
            return "Help → Force Update… installs the latest release in place."
        if action_id != "check-now":
            return ""
        try:
            info = selfupdate.release_info(GITHUB_REPO)
        except Exception as exc:
            return f"Could not reach GitHub: {exc}"
        if not info["version"] or version_key(info["version"]) <= version_key(VERSION):
            return f"v{VERSION} is the latest."
        gq = getattr(self.core, "gui_queue", None)
        if gq is not None:
            data = self._read()
            data.pop("skip", None)
            try:
                self.storage.write_json(data)
            except Exception:
                pass
            gq.put(("update_notice", ("release", info["version"])))
        why = self.blocked()
        return f"v{info['version']} is out." + (f" {why}" if why else "")

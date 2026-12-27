"""gui/app.py — PySide6 desktop application for EDLD.

  Left   : Career  |  Cargo  |  Massacre Mission Stack
  Center : Commander  |  Crew/SLF  |  Alerts  |  Exploration
  Right  : Navigation  |  Colonization  |  Exobiology

(the defaults — any of it reassignable from Options → Interface.)

Hotkeys match the TUI where the platform allows it:

  Ctrl+Q  Quit           Ctrl+R  Reset session counters
  Ctrl+L  Clear alerts    Ctrl+O  Options
  Ctrl+K  Session-management overlay
  Ctrl+T  Quit game session
  F11     Full screen
"""

from __future__ import annotations

import queue
import sys
import webbrowser
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QGuiApplication, QIcon, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QMainWindow,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from core.palette import rgb
from gui.about import AboutDialog
from gui.preferences import PreferencesDialog
from gui.sell_dialog import SellDialog
from gui import theme as _typography
from gui.theme import stylesheet

from gui.blocks.career       import CareerBlock
from gui.blocks.commander    import CommanderBlock
from gui.blocks.exploration  import ExplorationBlock
from gui.blocks.navigation   import NavigationBlock
from gui.blocks.ship_info    import ShipInfoBlock
from gui.blocks.objectives   import ObjectivesBlock
from gui.blocks.mining       import MiningBlock
from gui.blocks.surface      import SurfaceBlock
from gui.blocks.trade        import TradeBlock
from gui.blocks.combat       import CombatBlock
from gui.blocks.outlaw       import OutlawBlock
from gui.blocks.engineering  import EngineeringBlock
from gui.blocks.status       import StatusBlock
from gui.blocks.helm         import HelmBlock

if TYPE_CHECKING:
    from core.core_api import CoreAPI

# ── Event → block-id dispatch table ──────────────────────────────────────────
# Mirrors tui/app.py._MSG_DISPATCH exactly.

# block-nav follows the ship's range (Loadout, fuel and cargo: vessel_update,
# cargo_update) and its position on the route (cmdr_update) for the Route tab.
_MSG_DISPATCH: dict[str, list[str]] = {
    "career_update":      ["block-career"],
    # Session counter / reset events repaint the Session window.
    "stats_update":       ["block-career", "block-trade", "block-combat", "block-outlaw"],
    # Generic state changes — keep Career's wealth rows and the Session
    # window live, plus Navigation's Carrier tab readout.
    "state_update":       ["block-career", "block-career", "block-nav"],
    # Colonization now renders in the Cargo window's second tab.
    "colonisation_update": ["block-objectives", "block-trade"],
    "crew_update":        ["block-status", "block-commander"],
    "slf_update":         ["block-status", "block-commander"],
    "vessel_update":      ["block-commander", "block-ship", "block-nav",
                           "block-engineering", "block-helm"],
    "ship_health_update": ["block-ship", "block-engineering"],
    "location_update":    ["block-commander", "block-nav"],
    # Missions render in the Session window's Missions tab.
    "mission_update":     ["block-objectives"],
    "cargo_update":       ["block-ship", "block-nav", "block-trade"],
    # Assets folded into the Commander window's tabs.
    "assets_update":      ["block-commander", "block-engineering"],
    "exploration_update": ["block-exploration", "block-career"],
    # Exobiology nests inside the Exploration window.
    "exobiology_update":  ["block-exploration", "block-career"],
    "materials_update":   ["block-engineering"],
    "alert_update":       ["block-status"],
    # What the alerts component actually sends.
    "alerts_update":      ["block-status"],
    "pp_update":          ["block-career", "block-career", "block-commander"],
    "cmdr_update":        ["block-commander", "block-nav"],
    "capi_updated":       ["block-commander", "block-status",
                           "block-ship", "block-nav", "block-trade"],
    # A Helm button pressed, or its outcome back (components/automation.py).
    "helm_update":        ["block-helm"],
    # update_notice has no block target — handled directly in _poll_queue
}

from core.edcars import ROLE_SECTION as _ROLE_SECTION  # noqa: E402

_PLUGIN_TO_BLOCK: dict[str, str] = {
    "career":        "block-career",
    "combat":        "block-combat",
    "outlaw":        "block-outlaw",
    "navigation":    "block-nav",
    "commander":     "block-commander",
    "session_stats": "block-career",
    "ship_info":     "block-ship",
    "objectives":    "block-objectives",
    "surface_mining": "block-mining",
    "surface_live":  "block-surface",
    "trade":         "block-trade",
    "roles":         "block-role",
    "ring_hotspots": "block-mining",
    "status":        "block-status",
    "automation":    "block-helm",
    "engineering":   "block-engineering",
}

# Window name → GUI block class.
_BLOCK_CLASSES = {
    "commander":    CommanderBlock,
    "navigation":   NavigationBlock,
    "career":       CareerBlock,
    "ship_info":    ShipInfoBlock,
    "objectives":   ObjectivesBlock,
    "mining":       MiningBlock,
    "surface":      SurfaceBlock,
    "trade":        TradeBlock,
    "combat":       CombatBlock,
    "outlaw":       OutlawBlock,
    "engineering":  EngineeringBlock,
    "status":       StatusBlock,
    "exploration":  ExplorationBlock,
    "helm":         HelmBlock,
}

# Window name → block id.  Same ids the TUI uses, so the dispatch table above
# is a literal copy rather than a translation.
BLOCK_ID = {
    "commander":    "block-commander",
    "navigation":   "block-nav",
    "career":       "block-career",
    "ship_info":     "block-ship",
    "objectives":    "block-objectives",
    "mining":        "block-mining",
    "surface":       "block-surface",
    "trade":         "block-trade",
    "combat":        "block-combat",
    "outlaw":        "block-outlaw",
    "engineering":   "block-engineering",
    "status":        "block-status",
    "exploration":  "block-exploration",
    "helm":         "block-helm",
}

#: Queue poll interval.  Matches the TUI's 0.25 s so both front ends impose
#: the same load on the components feeding them.
_POLL_MS = 250


class EdldWindow(QMainWindow):
    """The EDLD desktop window."""

    def __init__(self, core: "CoreAPI", program: str, version: str,
                 author: str, github_repo: str,
                 theme: str = "default") -> None:
        super().__init__()
        self._core = core
        self._program = program
        self._version = version
        self._author = author
        self._github_repo = github_repo
        self._theme = theme
        self._blocks: dict[str, object] = {}
        #: Set while a repaint was suppressed during preload, so exactly one
        #: full refresh is done when the replay finishes.
        self._preload_pending = True

        self._base_title = f"{program}  v{version}"
        self.setWindowTitle(self._base_title)
        # The text and row settings, before anything is built with them.
        _typography.configure(self._ui_cfg())
        _typography.apply_app_font()
        self._type_sig = _typography.signature(self._ui_cfg())
        self.setStyleSheet(stylesheet(theme))
        self.resize(1600, 950)

        central = QWidget()
        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Update-notice bar, hidden until something arrives for it.
        self._notice = QLabel("")
        self._notice.setObjectName("updateNotice")
        self._notice.setVisible(False)
        self._notice.setTextFormat(Qt.RichText)
        self._notice.setOpenExternalLinks(False)
        self._notice.linkActivated.connect(self._on_notice_link)
        self._offered: set[str] = set()
        outer.addWidget(self._notice)

        # EDCARS's rail and sections (gui/edcars.py).
        from core import edcars as _edcars
        from gui.edcars import EdcarsShell
        self._style = _edcars.EDCARS_ID
        ui_cfg = getattr(getattr(core, "cfg", None), "ui_cfg", None) or {}
        from core import display as _display
        from gui import panels as _panels
        _panels.set_active(_display.display_of(ui_cfg))
        self._edcars = EdcarsShell(core, theme, _BLOCK_CLASSES, BLOCK_ID,
                                   on_clear_alerts=self.action_clear_alerts,
                                   console=_edcars.console_of(ui_cfg),
                                   on_options=self.action_options)
        # Dialogs opened from here — message boxes too — wear the console.
        self.setStyleSheet(self._sheet(theme))
        self._blocks = self._edcars.blocks
        self._content = self._edcars
        outer.addWidget(self._content, 1)

        self.setCentralWidget(central)
        self._build_menus()
        self.statusBar().showMessage("Monitoring journal…")

        # Let any component self-register GUI hooks.
        for plugin in self._core._plugins.values():
            fn = getattr(plugin, "register_gui_app", None)
            if callable(fn):
                try:
                    fn(self)
                except Exception:
                    pass

        self._refresh_all()
        self._show_restoring()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._poll_queue)
        self._timer.start(_POLL_MS)

    # ── The last session, while the journals load ─────────────────────────────

    def _show_restoring(self) -> None:
        """Dim the windows and say so while they show the last session
        (core/lastknown.py): the journals are still being read."""
        self._restoring_effect = None
        try:
            from core import lastknown
            if not lastknown.restoring(self._core):
                return
        except Exception:
            return
        from PySide6.QtWidgets import QGraphicsOpacityEffect
        # One paint of every window from the last session; the replay's own
        # repaints are held back as before, until it has finished.
        self._refresh_all(during_preload=True)
        self._preload_pending = True
        effect = QGraphicsOpacityEffect(self._content)
        effect.setOpacity(0.55)
        self._content.setGraphicsEffect(effect)
        self._restoring_effect = effect
        self.statusBar().showMessage("Showing the last session — reading the journals…")

    def _end_restoring(self) -> None:
        if getattr(self, "_restoring_effect", None) is None:
            return
        self._content.setGraphicsEffect(None)
        self._restoring_effect = None
        self.statusBar().showMessage("Monitoring journal…")

    # ── Menus ─────────────────────────────────────────────────────────────────

    def _build_menus(self) -> None:
        bar = self.menuBar()

        file_menu = bar.addMenu("&File")
        prefs = QAction("&Options…", self)
        prefs.setShortcut(QKeySequence("Ctrl+O"))
        prefs.triggered.connect(self.action_options)
        file_menu.addAction(prefs)
        file_menu.addSeparator()
        profiles = QAction("P&rofiles…", self)
        profiles.triggered.connect(self.action_profiles)
        file_menu.addAction(profiles)
        reset_data = QAction("Reset &Player Data…", self)
        reset_data.triggered.connect(self.action_reset_player_data)
        file_menu.addAction(reset_data)
        file_menu.addSeparator()
        quit_act = QAction("&Quit", self)
        quit_act.setShortcut(QKeySequence("Ctrl+Q"))
        quit_act.triggered.connect(self.close)
        file_menu.addAction(quit_act)

        session_menu = bar.addMenu("&Session")
        reset = QAction("&Reset Session Counters", self)
        reset.setShortcut(QKeySequence("Ctrl+R"))
        reset.triggered.connect(self.action_reset_session)
        session_menu.addAction(reset)
        clear = QAction("Clear &Alerts", self)
        clear.setShortcut(QKeySequence("Ctrl+L"))
        clear.triggered.connect(self.action_clear_alerts)
        session_menu.addAction(clear)
        session_menu.addSeparator()
        self._ksw_toggle = QAction("Session &Management", self)
        self._ksw_toggle.setShortcut(QKeySequence("Ctrl+K"))
        self._ksw_toggle.triggered.connect(self.action_toggle_ksw)
        session_menu.addAction(self._ksw_toggle)
        self._ksw_kill = QAction("&Terminate Game Session…", self)
        self._ksw_kill.setShortcut(QKeySequence("Ctrl+T"))
        self._ksw_kill.triggered.connect(self.action_kill_session)
        session_menu.addAction(self._ksw_kill)

        survey_menu = bar.addMenu("Sur&vey")
        self._survey_deposit = QAction("Add / Edit &Deposit Here…", self)
        self._survey_deposit.setShortcut(QKeySequence("Ctrl+D"))
        self._survey_deposit.triggered.connect(self.action_deposit)
        survey_menu.addAction(self._survey_deposit)
        self._survey_push = QAction("&Push to Shared Sheet", self)
        self._survey_push.setShortcut(QKeySequence("Ctrl+G"))
        self._survey_push.triggered.connect(self.action_push_survey)
        survey_menu.addAction(self._survey_push)

        # Disabled when the component is not loaded, the same way the
        # session-management entries are.
        _has_survey = self._core._plugins.get("surface_mining") is not None
        self._survey_deposit.setEnabled(_has_survey)
        self._survey_push.setEnabled(_has_survey)

        # Both session-management entries are disabled when the component is
        # not loaded, matching the TUI's check_action() gate.
        has_ksw = self._core._plugins.get("ksw") is not None
        self._ksw_toggle.setEnabled(has_ksw)
        self._ksw_kill.setEnabled(has_ksw)

        # Squad Goals: only for a commander signed in to Frontier and in a
        # squadron (core/windows/squad.access); checked as the window polls.
        self._squad_menu = bar.addMenu("S&quad Goals")
        squad_act = QAction("&Squad Goals (beta)…", self)
        squad_act.setShortcut(QKeySequence("Ctrl+U"))
        squad_act.triggered.connect(self.action_squad_goals)
        self._squad_menu.addAction(squad_act)
        self._squad_menu.menuAction().setVisible(False)
        self._squad_checked = 0.0

        view_menu = bar.addMenu("&View")
        full = QAction("&Full Screen", self)
        full.setShortcut(QKeySequence("F11"))
        full.setCheckable(True)
        full.triggered.connect(self._toggle_fullscreen)
        view_menu.addAction(full)
        sell_act = QAction("&Sell Table", self)
        sell_act.setShortcut(QKeySequence("Ctrl+S"))
        sell_act.triggered.connect(self.action_sell_table)
        view_menu.addAction(sell_act)

        help_menu = bar.addMenu("&Help")
        repo = QAction("Project on &GitHub", self)
        repo.triggered.connect(
            lambda: webbrowser.open(f"https://github.com/{self._github_repo}"))
        help_menu.addAction(repo)
        force = QAction("&Force Update…", self)
        force.triggered.connect(self.action_force_update)
        help_menu.addAction(force)
        help_menu.addSeparator()
        about = QAction("&About", self)
        about.triggered.connect(self.action_about)
        help_menu.addAction(about)

    def _toggle_fullscreen(self, checked: bool) -> None:
        if checked:
            self.showFullScreen()
        else:
            self.showNormal()

    # ── Queue polling ─────────────────────────────────────────────────────────

    def _poll_queue(self) -> None:
        # config.toml edited by hand: its text and row settings, now.
        if _typography.signature(self._ui_cfg()) != self._type_sig:
            self.apply_text_and_rows()
        self._check_fit()
        self._check_squad()
        dirty: set[str] = set()
        try:
            while True:
                msg_type, payload = self._core.gui_queue.get_nowait()
                targets = _MSG_DISPATCH.get(msg_type)
                if targets is None:
                    if msg_type == "plugin_refresh" and isinstance(payload, str):
                        bid = _PLUGIN_TO_BLOCK.get(payload)
                        if bid:
                            dirty.add(bid)
                        else:
                            dirty.update(self._blocks)
                    elif msg_type == "update_notice":
                        self._on_update_notice(payload)
                    elif msg_type == "panel_switch":
                        self._on_panel_switch(payload)
                    elif msg_type == "ksw_status":
                        self._on_ksw_status(payload)
                    else:
                        dirty.update(self._blocks)
                else:
                    dirty.update(targets)
        except queue.Empty:
            pass
        if self._preload_active():
            self._preload_pending = True
            return
        self._drain_preload()
        for bid in dirty:
            self._refresh_block(bid)
        if self._edcars is not None and dirty:
            self._edcars.refresh_header()
            self._edcars.refresh_role()
            if "block-status" in dirty:
                self._edcars.note_alerts()

    def _on_panel_switch(self, payload) -> None:
        """("srv-out", "role"): an SRV deployed or the commander stepped out
        with Surface asked for — show the Role slot, which shows Surface then.
        ("srv-in", panel): back aboard the ship — hand back to ``panel``, but
        only from the Role slot: anywhere else was the commander's own
        choice."""
        if self._edcars is None or not isinstance(payload, tuple) or len(payload) != 2:
            return
        kind, sid = payload
        if kind == "srv-out":
            self._edcars.show_section(sid)
        elif kind == "srv-in" and self._edcars.current_section() == _ROLE_SECTION:
            self._edcars.show_section(sid)

    def _on_update_notice(self, payload) -> None:
        """Show a version-available notice in the bar below the menu."""
        if isinstance(payload, tuple):
            kind, value = payload
        else:
            kind, value = "release", payload
        url = f"https://github.com/{self._github_repo}/releases/latest"
        c = rgb(self._theme)
        if kind == "release":
            msg = f"⬆ v{value} available"
        else:
            msg = f"⬆ {value} new commit(s) on main"
        upd = self._core._plugins.get("updater")
        install = ""
        if kind == "release" and upd is not None and not upd.blocked():
            install = (f' — <a href="edld:update:{value}" style="color:{c["accent"]}">'
                       f'Install now</a>')
        self._notice.setText(
            f'{msg}{install} — <a href="{url}" style="color:{c["accent"]}">{url}</a>')
        self._notice.setVisible(True)
        if kind == "release" and upd is not None and upd.offer(value) \
                and value not in self._offered:
            self._offered.add(value)
            self._offer_update(value)

    def _on_notice_link(self, href: str) -> None:
        if href.startswith("edld:update:"):
            self._offer_update(href.split(":", 2)[2])
            return
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl(href))

    def _offer_update(self, version: str) -> None:
        """The new release, offered in place (gui/update_dialog.py)."""
        upd = self._core._plugins.get("updater")
        if upd is None:
            return
        from gui.update_dialog import UpdateDialog
        UpdateDialog(self, self._github_repo, version, upd, theme=self._theme,
                     on_installed=self.close).open()

    def action_profiles(self) -> None:
        """Commander profiles: new, copy, delete, switch (core/profiles.py)."""
        from gui.profiles_dialog import ProfilesDialog
        ProfilesDialog(self._core, self, on_switch=self.close).exec()

    def action_force_update(self) -> None:
        """Install the latest release in place, even if it is this version."""
        from core.state import VERSION
        from gui.update_dialog import UpdateDialog
        upd = self._core._plugins.get("updater")
        UpdateDialog(self, self._github_repo, VERSION, upd, theme=self._theme,
                     on_installed=self.close, force=True).open()

    def action_reset_player_data(self) -> None:
        """Ask, leave the reset for the next start, and start again."""
        from PySide6.QtWidgets import QMessageBox
        from core import player_reset, selfupdate
        answer = QMessageBox.question(
            self, "Reset Player Data", player_reset.CONFIRM,
            QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel)
        if answer != QMessageBox.Yes:
            return
        player_reset.request()
        selfupdate.restart_on_exit()
        self.close()

    def _on_ksw_status(self, symbol: str) -> None:
        """Embed the session status indicator in the window title."""
        self.setWindowTitle(f"{self._base_title}  {symbol}")

    def _preload_active(self) -> bool:
        """True while the journal is still being replayed at startup.

        Preload fires thousands of events in a few seconds.
        """
        return bool(getattr(getattr(self._core, "state", None),
                            "in_preload", False))

    def _drain_preload(self) -> None:
        """Do the single full repaint owed once preload finishes."""
        if self._preload_pending and not self._preload_active():
            self._preload_pending = False
            self._refresh_all()
            self._end_restoring()

    def _refresh_block(self, block_id: str) -> None:
        block = self._blocks.get(block_id)
        if block is None:
            return
        try:
            block.refresh_data()
        except Exception as exc:
            # A block that throws must not take the dashboard down with it; the
            # same guard the TUI applies around refresh_data().
            from core.ui_helpers import report_block_fault
            faults = getattr(self, "_block_faults", None)
            if faults is None:
                faults = self._block_faults = set()
            report_block_fault(self._core, block_id, exc, faults)

    def _refresh_all(self, during_preload: bool = False) -> None:
        if self._preload_active() and not during_preload:
            self._preload_pending = True
            return
        for bid in list(self._blocks):
            self._refresh_block(bid)
        if getattr(self, "_edcars", None) is not None:
            self._edcars.refresh_header()
            self._edcars.note_alerts()

    # ── Actions ───────────────────────────────────────────────────────────────

    def action_reset_session(self) -> None:
        self._core.plugin_call("session_stats", "on_new_session", 0)
        self._refresh_block("block-career")

    def action_clear_alerts(self) -> None:
        self._core.plugin_call("alerts", "clear_alerts")
        self._refresh_block("block-status")
        if self._edcars is not None:
            self._edcars.acknowledge()

    def action_deposit(self) -> None:
        """Add or edit the deposit underfoot."""
        plugin = self._core._plugins.get("surface_mining")
        if plugin is None or not hasattr(plugin, "form_for_here"):
            return
        from gui.deposit_dialog import DepositDialog
        DepositDialog(plugin, self).exec()

    def action_push_survey(self) -> None:
        """Send everything pending to the shared sheet, now."""
        from core.survey_push import push_all
        msg = push_all(self._core)
        if msg:
            self.statusBar().showMessage(msg, 8000)

    def action_toggle_ksw(self) -> None:
        """Toggle session management if the component is loaded."""
        plugin = self._core._plugins.get("ksw")
        if plugin:
            fn = getattr(plugin, "_gui_toggle", None) or getattr(plugin, "_tui_toggle", None)
            if callable(fn):
                try:
                    fn(self)
                except Exception:
                    pass

    def action_kill_session(self) -> None:
        """Terminate the game session (Solo only), behind a confirm prompt."""
        if self._core._plugins.get("ksw") is None:
            return
        box = QMessageBox(self)
        box.setWindowTitle("Terminate game session?")
        box.setIcon(QMessageBox.Warning)
        box.setText("Terminate game session?")
        box.setInformativeText(
            "Quits Elite Dangerous now. Solo mode only — ignored in "
            "Open / Private Group.")
        box.setStandardButtons(QMessageBox.Cancel | QMessageBox.Ok)
        box.setDefaultButton(QMessageBox.Cancel)
        if box.exec() == QMessageBox.Ok:
            self._core.plugin_call("ksw", "flush_session",
                                   "Manual activation (GUI)")

    def action_options(self) -> None:
        dlg = PreferencesDialog(self._core, theme=self._theme, parent=self,
                                edcars=self._edcars is not None)
        dlg.exec()
        # Automation turned on or off, or the Helm panel: shown or hidden now.
        self._refresh_block("block-helm")
        self.apply_text_and_rows()

    #: The alert's key, and how many polls in a row must agree before it
    #: is raised or dropped: a window mid-layout is not out of bounds.
    FIT_NOTICE = "value-fit"
    FIT_POLLS = 4

    def _check_fit(self) -> None:
        """Say in Alerts when the value offsets are being corrected in a
        window on screen, and stop saying so when they no longer are."""
        from gui.block_base import fit_report
        report = fit_report()
        out = bool(report and report["corrected"])
        if out == getattr(self, "_fit_out", False):
            self._fit_seen = 0
            return
        self._fit_seen = getattr(self, "_fit_seen", 0) + 1
        if self._fit_seen < self.FIT_POLLS:
            return
        self._fit_out, self._fit_seen = out, 0
        if out:
            self._core.plugin_call(
                "alerts", "push_notice", self.FIT_NOTICE, "⚠",
                "Value offsets out of bounds; corrected. Safe values: "
                "Options › Interface")
        else:
            self._core.plugin_call("alerts", "drop_notice", self.FIT_NOTICE)

    def _ui_cfg(self) -> dict:
        return getattr(getattr(self._core, "cfg", None), "ui_cfg", None) or {}

    def apply_text_and_rows(self) -> None:
        """The [UI] face, size and row settings, as now saved, on every window
        open."""
        from gui.block_base import rearrange
        self._type_sig = _typography.signature(self._ui_cfg())
        _typography.configure(self._ui_cfg())
        _typography.apply_app_font()
        self.setStyleSheet(self._sheet(self._theme))
        sell = getattr(self, "_sell_dialog", None)
        if sell is not None:
            from gui.edcars import dialog_qss
            sell.setStyleSheet(stylesheet(self._theme) + dialog_qss(self._theme))
        for top in QApplication.topLevelWidgets():
            rearrange(top)

    def _check_squad(self) -> None:
        """Show the Squad Goals menu only while it applies; at most every two seconds."""
        import time as _t
        if _t.monotonic() - self._squad_checked < 2:
            return
        self._squad_checked = _t.monotonic()
        from core.windows import squad
        show = bool(squad.access(self._core).get("show"))
        self._squad_menu.menuAction().setVisible(show)
        edcars = getattr(self, "_edcars", None)
        if edcars is not None:
            from core import edcars as H
            edcars.set_shown(H.SQUAD_SECTION, show)

    def action_squad_goals(self) -> None:
        """The Squad Goals section, while it applies."""
        from core.windows import squad
        if not squad.access(self._core).get("show"):
            return
        from core import edcars as H
        self._squad_checked = 0.0
        self._check_squad()
        self._edcars.show_section(H.SQUAD_SECTION)

    def action_sell_table(self) -> None:
        """Open the sell table, or close it if it is already open."""
        existing = getattr(self, "_sell_dialog", None)
        if existing is not None and existing.isVisible():
            existing.close()
            return
        table = self._core.plugin_call("cargo", "sell_table")
        if not isinstance(table, dict):
            return
        if existing is None:
            existing = SellDialog(self, table, theme=self._theme,
                                  sorts=self._core.plugin_call("cargo", "sell_sort") or {},
                                  on_sort=lambda t, c, d: self._core.plugin_call("cargo", "set_sell_sort", t, c, d))
            self._sell_dialog = existing
        else:
            existing.set_table(table)
        existing.show()
        existing.raise_()
        existing.activateWindow()

    def action_about(self) -> None:
        AboutDialog(self, self._program, self._version, self._author,
                    self._github_repo, theme=self._theme).exec()

    def apply_theme(self, theme: str) -> None:
        """Restyle the whole window in ``theme``, as soon as it is chosen."""
        self._theme = theme
        if getattr(self, "_edcars", None) is not None:
            self._edcars.set_theme(theme)
        self._restyle_open()

    def apply_display(self, display: str) -> None:
        """Draw every window's rows in ``display`` (core/display.py), as soon
        as it is chosen."""
        from gui import panels
        from gui.block_base import GuiBlock
        panels.set_active(display)
        for block in self.findChildren(GuiBlock):
            block.redisplay()

    def apply_header(self, header: str) -> None:
        """EDCARS HEADER: the strip on two rows or one, as soon as it is chosen."""
        shell = getattr(self, "_edcars", None)
        if shell is not None:
            shell.header.set_header(header)

    def apply_console(self, console: str) -> None:
        """Dress the window and its dialogs as ``console``, as soon as it is chosen."""
        if getattr(self, "_edcars", None) is not None:
            self._edcars.set_console(console)
        self._restyle_open()

    def _restyle_open(self) -> None:
        self.setStyleSheet(self._sheet(self._theme))
        sell = getattr(self, "_sell_dialog", None)
        if sell is not None:
            from gui.edcars import dialog_qss
            sell.setStyleSheet(stylesheet(self._theme) + dialog_qss(self._theme))

    def _sheet(self, theme: str) -> str:
        """The window's style sheet: the theme's, and, from EDCARS, the
        console's dress for the dialogs the window opens."""
        if getattr(self, "_edcars", None) is None:
            return stylesheet(theme)
        from gui.edcars import dialog_qss
        return stylesheet(theme) + dialog_qss(theme)


def run_gui(core: "CoreAPI", program: str, version: str, author: str,
            github_repo: str, theme: str = "default") -> int:
    """Entry point: build and run the Qt application synchronously."""
    if QApplication.instance() is None:
        from core.state import EDLD_DATA_DIR
        from gui.emoji_font import hide_svg_fonts
        hide_svg_fonts(EDLD_DATA_DIR / "cache")
    QGuiApplication.setDesktopFileName("edld")
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName(program)
    app.setApplicationDisplayName(program)
    app.setApplicationVersion(version)
    app.setOrganizationName(author)

    from gui.emoji_font import steer
    steer()

    icon = _load_app_icon()
    if icon is not None:
        app.setWindowIcon(icon)

    window = EdldWindow(core, program, version, author, github_repo,
                        theme=theme)
    if icon is not None:
        window.setWindowIcon(icon)
    window.show()
    from core import startup
    startup.mark("window shown")
    startup.report_later()
    return app.exec()


def _load_app_icon() -> QIcon | None:
    """Best-effort window icon.

    Frozen builds carry the icon next to the bundled data; a source checkout
    has it in images/.
    """
    from pathlib import Path

    roots = []
    if getattr(sys, "frozen", False):
        roots.append(Path(getattr(sys, "_MEIPASS", ".")))
    roots.append(Path(__file__).resolve().parents[1])

    for root in roots:
        for rel in ("packaging/icons/edld.png", "images/edld_avatar_512.png"):
            p = root / rel
            if p.is_file():
                return QIcon(str(p))
    return None

"""tui/app.py — Textual TUI application for EDLD.

  Left   : Assets  |  Engineering  |  Colonization
  Center : Commander  |  Crew/SLF  |  Alerts  |  Cargo
  Right  : Massacre Mission Stack  |  Navigation  |  Career

Hotkeys
  ctrl+q  Quit
  ctrl+r  Reset session counters
  ctrl+l  Clear alerts
  ctrl+o  Options / theme picker
  ctrl+k  Toggle session-management overlay
"""
from __future__ import annotations
import queue
from pathlib import Path
from typing  import TYPE_CHECKING

from textual.app       import App, ComposeResult
from textual.binding   import Binding
from textual.widgets    import Header, Footer, Label
from textual.containers import Horizontal, Vertical, VerticalScroll

from tui.preferences   import PreferencesScreen
from tui.confirm_modal import ConfirmModal
from tui.sell_modal    import SellModal
from tui.blocks.career import CareerBlock
from tui.blocks.ship_info   import ShipInfoBlock
from tui.blocks.objectives  import ObjectivesBlock
from tui.blocks.mining      import MiningBlock
from tui.blocks.surface     import SurfaceBlock
from tui.blocks.engineering import EngineeringBlock
from tui.blocks.status      import StatusBlock
from tui.blocks.navigation import NavigationBlock
from tui.blocks.commander     import CommanderBlock
from tui.blocks.exploration   import ExplorationBlock
from tui.blocks.helm          import HelmBlock
from tui.theme import build_css, BLOCK_DOM_ID
from core.layout_model import load_assignment, tui_columns, COLUMNS

if TYPE_CHECKING:
    from core.core_api import CoreAPI

# ── Event → block-id dispatch table ──────────────────────────────────────────

# block-nav follows the ship's range (Loadout, fuel and cargo: vessel_update,
# cargo_update) and its position on the route (cmdr_update) for the Route tab.
_MSG_DISPATCH: dict[str, list[str]] = {
    "career_update":      ["block-career"],
    # Session counter / reset events repaint the Session window.
    "stats_update":       ["block-career"],
    # Generic state changes — keep Career's wealth rows and the Session
    # window live, plus Navigation's Carrier tab readout.
    "state_update":       ["block-career", "block-career", "block-nav"],
    # Colonization now renders in the Cargo window's second tab.
    "colonisation_update":["block-objectives"],
    "crew_update":        ["block-status"],
    "slf_update":         ["block-status"],
    "vessel_update":      ["block-commander", "block-ship", "block-nav",
                           "block-engineering", "block-helm"],
    "ship_health_update": ["block-ship", "block-engineering"],
    "location_update":    ["block-commander", "block-nav"],
    # Missions now render inside the Session window's Missions tab.
    "mission_update":     ["block-objectives"],
    "cargo_update":       ["block-ship", "block-nav"],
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
                           "block-ship", "block-nav"],
    # A Helm button pressed, or its outcome back (components/automation.py).
    "helm_update":        ["block-helm"],
    # update_notice has no block target — handled directly in _poll_queue
}

_PLUGIN_TO_BLOCK: dict[str, str] = {
    "crew_slf":      "block-status",
    "alerts":        "block-status",
    "cargo":         "block-ship",
    "engineering":   "block-engineering",
    "ship_health":   "block-ship",
    "assets":        ("block-commander", "block-engineering"),
    "colonisation":  "block-objectives",
    "surface_mining": "block-mining",
    "surface_live":  "block-surface",
    "ring_hotspots": "block-mining",
    "career":        "block-career",
    "navigation":    "block-nav",
    "status":       "block-status",
    "commander":     "block-commander",
    "session_stats": "block-career",
    "ship_info":     "block-ship",
    "automation":    "block-helm",
}

# Window name → TUI block class.  compose() builds the dashboard from the shared
# layout model, instantiating these by name in the positions the model returns.
_BLOCK_CLASSES = {
    "commander":    CommanderBlock,
    "status":       StatusBlock,
    "navigation":   NavigationBlock,
    "career":       CareerBlock,
    "ship_info":    ShipInfoBlock,
    "objectives":   ObjectivesBlock,
    "mining":       MiningBlock,
    "surface":      SurfaceBlock,
    "exploration":  ExplorationBlock,
    "engineering":  EngineeringBlock,
}

# Layout-model column → Textual column container id.
_COLUMN_DOM = {"A": "col-left", "B": "col-centre", "C": "col-right"}


# ── Main app ──────────────────────────────────────────────────────────────────

class EdldTui(App):
    """EDLD Textual dashboard."""

    BINDINGS = [
        Binding("ctrl+q", "quit",           "Quit"),
        Binding("ctrl+r", "reset_session",  "Reset Session"),
        Binding("ctrl+l", "clear_alerts",   "Clear Alerts"),
        Binding("ctrl+o", "options",        "Options"),
        Binding("ctrl+s", "sell_table",     "Sell Table"),
        Binding("ctrl+k", "toggle_ksw",     "Session Mgmt", show=True),
        Binding("ctrl+t", "kill_session",   "Quit Game",    show=True),
        Binding("ctrl+d", "deposit",        "Deposit",      show=True),
        Binding("ctrl+g", "push_survey",    "Push Survey",  show=False),
        Binding("ctrl+u", "squad_goals",    "Squad Goals (beta)", show=True),
    ]

    def __init__(self, core: "CoreAPI", program: str, version: str,
                 theme: str = "default") -> None:
        super().__init__()
        self._core    = core
        self._program = program
        self._version = version
        self._theme   = theme
        self.CSS      = build_css(theme)

    def compose(self) -> ComposeResult:
        yield Header()
        yield Label("", id="update-notice-bar")
        # Columns, block selection, and vertical order all come from the shared
        # layout model (the same source Options → Interface
        # uses), so the two UIs stay in lockstep and windows can be reassigned.
        cols = tui_columns(load_assignment())
        with Horizontal(id="dashboard"):
            for col in COLUMNS:
                with Vertical(id=_COLUMN_DOM[col]):
                    for block_name, _pct in cols[col]:
                        cls = _BLOCK_CLASSES.get(block_name)
                        if cls is not None:
                            yield cls(self._core, id=BLOCK_DOM_ID[block_name])
        # The Helm panel along the foot, shown while automation is on.
        yield HelmBlock(self._core, id=BLOCK_DOM_ID["helm"])
        yield Footer()

    def on_mount(self) -> None:
        #: Set while a repaint was suppressed during preload, so exactly one
        #: full refresh is done when the replay finishes.
        self._preload_pending = True
        self._base_title = f"{self._program}  v{self._version}"
        self.title = self._base_title
        self._refresh_all()
        # Showing the last session (core/lastknown.py) until the journals
        # have been read: said in the header, and dimmed.
        self._restoring = False
        try:
            from core import lastknown
            self._restoring = lastknown.restoring(self._core)
        except Exception:
            pass
        if self._restoring:
            # One paint of every window from the last session; the replay's
            # own repaints are held back as before, until it has finished.
            for bid in self._all_block_ids():
                self._refresh_block(bid)
            self._preload_pending = True
            self.sub_title = "showing the last session — reading the journals…"
            self.screen.styles.opacity = 0.6
        self.set_interval(0.25, self._poll_queue)
        # Let any component self-register TUI hooks (hotkeys, etc.)
        for plugin in self._core._plugins.values():
            fn = getattr(plugin, "register_tui_app", None)
            if callable(fn):
                try:
                    fn(self)
                except Exception:
                    pass

    # ── Queue polling ─────────────────────────────────────────────────────────

    def on_key(self, event) -> None:
        """Delegate keypresses to components that registered hotkeys."""
        table = getattr(self, "_component_keys", {})
        # Normalize: Textual reports ctrl+k as "ctrl+k"
        key = event.key
        handler = table.get(key)
        if handler:
            try:
                handler()
                event.stop()
            except Exception:
                pass

    def _poll_queue(self) -> None:
        dirty: set[str] = set()
        try:
            while True:
                msg_type, payload = self._core.gui_queue.get_nowait()
                targets = _MSG_DISPATCH.get(msg_type)
                if targets is None:
                    if msg_type == "plugin_refresh" and isinstance(payload, str):
                        bid = _PLUGIN_TO_BLOCK.get(payload)
                        if isinstance(bid, tuple):
                            dirty.update(bid)
                        elif bid:
                            dirty.add(bid)
                        else:
                            dirty.update(self._all_block_ids())
                    elif msg_type == "update_notice":
                        self._on_update_notice(payload)
                    elif msg_type == "panel_switch":
                        pass        # EDCARS's panels; the terminal has none
                    elif msg_type == "ksw_status":
                        self._on_ksw_status(payload)
                    else:
                        dirty.update(self._all_block_ids())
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

    def _on_update_notice(self, payload) -> None:
        """Show a version-available notice in the bar below the header."""
        if isinstance(payload, tuple):
            kind, value = payload
        else:
            kind, value = "release", payload
        url = "github.com/indevlin/EDLD/releases/latest"
        if kind == "release":
            msg = f"⬆ v{value} available — {url}"
        else:
            msg = f"⬆ {value} new commit(s) on main — {url}"
        try:
            bar = self.query_one("#update-notice-bar", Label)
            bar.update(f"[bold yellow]{msg}[/bold yellow]")
            bar.styles.height = 1   # make visible — Textual doesn't support :not(:empty)
        except Exception:
            pass

    def _on_ksw_status(self, symbol: str) -> None:
        """Embed the session status indicator in the header title string."""
        try:
            base = getattr(self, "_base_title", self.title)
            self.title = f"{base}  {symbol}"
        except Exception:
            pass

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
            if getattr(self, "_restoring", False):
                self._restoring = False
                self.sub_title = ""
                self.screen.styles.opacity = 1.0

    def _refresh_block(self, block_id: str) -> None:
        try:
            block = self.query_one(f"#{block_id}")
        except Exception:
            return          # window not placed in the current layout
        if not hasattr(block, "refresh_data"):
            return
        try:
            block.refresh_data()
        except Exception as exc:
            from core.ui_helpers import report_block_fault
            faults = getattr(self, "_block_faults", None)
            if faults is None:
                faults = self._block_faults = set()
            report_block_fault(self._core, block_id, exc, faults)

    def _refresh_all(self) -> None:
        if self._preload_active():
            self._preload_pending = True
            return
        for bid in self._all_block_ids():
            self._refresh_block(bid)

    def _all_block_ids(self) -> list[str]:
        """Every window's DOM id, derived."""
        return list(BLOCK_DOM_ID.values())

    # ── Actions ───────────────────────────────────────────────────────────────

    def action_quit(self) -> None:
        self.exit()

    def action_reset_session(self) -> None:
        self._core.plugin_call("session_stats", "on_new_session", 0)
        self._refresh_block("block-career")

    def action_clear_alerts(self) -> None:
        self._core.plugin_call("alerts", "clear_alerts")

    def action_toggle_ksw(self) -> None:
        """Toggles session management if the component is loaded."""
        plugin = self._core._plugins.get("ksw")
        if plugin:
            fn = getattr(plugin, "_tui_toggle", None)
            if callable(fn):
                fn(self)

    def action_kill_session(self) -> None:
        """Manually terminate the game session (Solo only), behind a confirm prompt."""
        if self._core._plugins.get("ksw") is None:
            return

        def _on_confirm(ok: bool | None) -> None:
            if ok:
                self._core.plugin_call("ksw", "flush_session", "Manual activation (TUI)")

        self.push_screen(
            ConfirmModal(
                "Terminate game session?",
                "Quits Elite Dangerous now. Solo mode only — ignored in Open / Private Group.",
            ),
            _on_confirm,
        )

    def check_action(self, action: str, parameters: tuple) -> bool | None:
        """Disable the session-management bindings when the plugin is not loaded."""
        if action in ("toggle_ksw", "kill_session"):
            return self._core._plugins.get("ksw") is not None
        if action == "squad_goals":
            from core.windows import squad
            return bool(squad.access(self._core).get("show"))
        return True

    def action_options(self) -> None:
        # Automation turned on or off, or the Helm panel: shown or hidden on
        # the way back.
        self.push_screen(PreferencesScreen(self._core),
                         lambda _r=None: self._refresh_block("block-helm"))

    def action_deposit(self) -> None:
        """Add or edit the deposit underfoot."""
        plugin = self._core._plugins.get("surface_mining")
        if plugin is None or not hasattr(plugin, "form_for_here"):
            return
        from tui.deposit_screen import DepositScreen
        self.push_screen(DepositScreen(self._core, plugin))

    def action_push_survey(self) -> None:
        """Send everything pending to the shared sheet, now."""
        from core.survey_push import push_all
        msg = push_all(self._core)
        if msg:
            self.notify(msg, title="Survey")

    def action_squad_goals(self) -> None:
        """Squad Goals, read only, while they apply."""
        from core.windows import squad
        from tui.squad_screen import SquadScreen
        if not squad.access(self._core).get("show") or any(isinstance(s, SquadScreen) for s in self.screen_stack):
            return
        self.push_screen(SquadScreen(self._core))

    def action_sell_table(self) -> None:
        """Open the sell table, or close it if it is already open.

        The modal binds Ctrl+S to dismiss, so a second press while it has
        focus closes it and never reaches here.
        """
        if any(isinstance(s, SellModal) for s in self.screen_stack):
            return
        table = self._core.plugin_call("cargo", "sell_table")
        if not isinstance(table, dict):
            return
        self.push_screen(SellModal(table))


def run_tui(core: "CoreAPI", program: str, version: str, theme: str = "default") -> None:
    """Entry point: build and run the Textual app synchronously."""
    app = EdldTui(core, program, version, theme=theme)
    app.run()

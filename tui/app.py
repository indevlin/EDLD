"""tui/app.py — EDLD in a terminal, in the EDCARS layout (Textual).

The desktop window's sections (core/edcars.py), on a rail down the left: one
section shows at a time, its windows laid out in columns as on the desktop.
The strip under the header carries the facts that stay in sight whichever
section shows.

Hotkeys
  ctrl+1 … ctrl+9, f1 … f9   the rail's sections, top to bottom
  ctrl+q  Quit
  ctrl+r  Reset session counters
  ctrl+l  Clear alerts
  ctrl+o  Options
  ctrl+k  Toggle session-management overlay
"""
from __future__ import annotations
import queue
from typing  import TYPE_CHECKING

from textual.app        import App, ComposeResult
from textual.binding    import Binding
from textual.widgets    import Button, ContentSwitcher, Footer, Header, Label
from textual.containers import Horizontal, Vertical

from core import edcars as H
from tui.preferences   import PreferencesScreen
from tui.confirm_modal import ConfirmModal
from tui.sell_modal    import SellModal
from tui.blocks.ship_info   import ShipCargoBlock, ShipInfoBlock, ShipModulesBlock
from tui.blocks.objectives  import ObjectivesBlock
from tui.blocks.mining      import MiningBlock
from tui.blocks.surface     import SurfaceBlock
from tui.blocks.engineering import EngineeringBlock
from tui.blocks.status      import StatusBlock
from tui.blocks.navigation  import NavigationBlock
from tui.blocks.commander   import CommanderBlock
from tui.blocks.exploration import ExplorationBlock
from tui.blocks.helm        import HelmBlock
from tui.blocks.role        import RolePane
from tui.blocks.tabs        import TabsBlock
from tui.theme import build_css, BLOCK_DOM_ID

if TYPE_CHECKING:
    from core.core_api import CoreAPI

# ── Event → block-id dispatch table ──────────────────────────────────────────

# block-nav follows the ship's range (Loadout, fuel and cargo: vessel_update,
# cargo_update) and its position on the route (cmdr_update) for the Route tab.
_MSG_DISPATCH: dict[str, list[str]] = {
    "career_update":      ["block-career"],
    "stats_update":       ["block-career", "block-trade", "block-combat", "block-outlaw"],
    "state_update":       ["block-career", "block-nav"],
    "colonisation_update": ["block-objectives", "block-trade"],
    "crew_update":        ["block-status", "block-commander"],
    "slf_update":         ["block-status", "block-commander"],
    "vessel_update":      ["block-commander", "block-ship", "block-nav",
                           "block-engineering", "block-helm", "block-fleet"],
    "ship_health_update": ["block-ship", "block-engineering"],
    "location_update":    ["block-commander", "block-nav"],
    "mission_update":     ["block-objectives"],
    "cargo_update":       ["block-ship", "block-nav", "block-trade"],
    "assets_update":      ["block-commander", "block-engineering", "block-fleet"],
    "exploration_update": ["block-exploration", "block-career"],
    "exobiology_update":  ["block-exploration", "block-career"],
    "materials_update":   ["block-engineering"],
    "alert_update":       ["block-status"],
    "alerts_update":      ["block-status"],
    "pp_update":          ["block-career", "block-commander"],
    "cmdr_update":        ["block-commander", "block-nav", "block-fleet"],
    "capi_updated":       ["block-commander", "block-status", "block-ship",
                           "block-nav", "block-fleet", "block-trade"],
    "helm_update":        ["block-helm"],
    # update_notice has no block target — handled directly in _poll_queue
}

_PLUGIN_TO_BLOCK: dict[str, str | tuple] = {
    "crew_slf":      ("block-status", "block-commander"),
    "alerts":        "block-status",
    "cargo":         ("block-ship", "block-trade"),
    "engineering":   "block-engineering",
    "ship_health":   "block-ship",
    "assets":        ("block-commander", "block-engineering", "block-fleet"),
    "colonisation":  ("block-objectives", "block-trade"),
    "surface_mining": "block-mining",
    "surface_live":  "block-surface",
    "ring_hotspots": "block-mining",
    "career":        "block-career",
    "navigation":    "block-nav",
    "status":        "block-status",
    "commander":     ("block-commander", "block-fleet"),
    "session_stats": "block-career",
    "ship_info":     "block-ship",
    "automation":    "block-helm",
    "roles":         "block-role",
    "trade":         "block-trade",
    "combat":        "block-combat",
    "outlaw":        "block-outlaw",
}


def _fleet_tabs(core):
    from core.windows import commander
    return commander.fleet_tabs(core)


def _trade_tabs(core):
    from core.windows import trade
    return trade.tabs(core)


def _combat_tabs(core):
    from core.windows import combat
    return combat.tabs(core)


def _outlaw_tabs(core):
    from core.windows import outlaw
    return outlaw.tabs(core)


def _session_tabs(core):
    from core.windows import career
    return career.tabs(core)


def _squad_tabs(core):
    from core.windows import squad
    return [squad.events_tab(core)]


# ── Main app ──────────────────────────────────────────────────────────────────

class EdldTui(App):
    """EDLD in a terminal, in the EDCARS layout."""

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
    ] + [
        Binding(f"ctrl+{H.shortcut_digit(i)},f{i + 1}", f"section('{s.id}')", s.label,
                show=False)
        for i, s in enumerate(H.numbered()[:9])
    ]

    def __init__(self, core: "CoreAPI", program: str, version: str,
                 theme: str = "default") -> None:
        super().__init__()
        self._core    = core
        self._program = program
        self._version = version
        self._theme   = theme
        self.CSS      = build_css(theme)
        self._current = H.DEFAULT_SECTION
        self._role: RolePane | None = None
        from core import display as _display
        from tui import panels as _panels
        _panels.set_active(_display.display_of(
            getattr(getattr(core, "cfg", None), "ui_cfg", None) or {}))
        self._header = H.header_of(getattr(getattr(core, "cfg", None), "ui_cfg", None) or {})

    def apply_header(self, header: str) -> None:
        """EDCARS HEADER: the strip on two rows or one."""
        self._header = header
        self.refresh_strip()

    def apply_display(self, display: str) -> None:
        """Draw every window's rows in ``display`` (core/display.py)."""
        from tui import panels
        from tui.block_base import TuiBlock
        panels.set_active(display)
        for block in self.query(TuiBlock):
            block.redisplay()

    # ── Layout ────────────────────────────────────────────────────────────────

    def compose(self) -> ComposeResult:
        yield Header()
        yield Label("", id="update-notice-bar")
        yield Label("", id="edcars-strip")
        with Horizontal(id="edcars-body"):
            with Vertical(id="edcars-rail"):
                for sec in H.SECTIONS:
                    b = Button(H.section_label(sec, self._core), id=f"pill-{sec.id}",
                               classes="edcars-pill")
                    b.display = not sec.when
                    yield b
                yield Button("Settings", id="pill-settings", classes="edcars-pill")
            with ContentSwitcher(id="edcars-pages", initial=f"page-{self._current}"):
                for sec in H.SECTIONS:
                    yield self._page(sec)
        yield Footer()

    def _page(self, sec) -> Horizontal:
        widths = H.section_columns(sec)
        cols = []
        for c, w in enumerate(widths):
            parts = [self._make(p) for p in sec.parts if p.column == c]
            col = Vertical(*[x for x in parts if x is not None], classes="edcars-col")
            col.styles.width = f"{w}fr"
            cols.append(col)
        return Horizontal(*cols, id=f"page-{sec.id}", classes="edcars-page")

    def _make(self, part):
        c = self._core
        w = part.window
        if w == "alerts":
            return StatusBlock(c, id=BLOCK_DOM_ID["status"])
        if w == "commander":
            if part.part == "fleet":
                return TabsBlock(c, _fleet_tabs, "FLEET", id="block-fleet")
            return CommanderBlock(c, id=BLOCK_DOM_ID["commander"])
        if w == "ship_info":
            if part.part == "modules":
                return ShipModulesBlock(c, id="block-ship-modules")
            if part.part == "cargo":
                return ShipCargoBlock(c, id="block-ship-cargo")
            return ShipInfoBlock(c, id=BLOCK_DOM_ID["ship_info"])
        if w == "helm":
            return HelmBlock(c, id=BLOCK_DOM_ID["helm"])
        if w == "role":
            from core import roles as Rl
            views = {}
            for v, _n in Rl.VIEWS:
                win = Rl.VIEW_WINDOWS[v]
                tabbed = {"trade": _trade_tabs, "combat": _combat_tabs,
                          "outlaw": _outlaw_tabs}.get(win)
                views[v] = (TabsBlock(c, tabbed, "", id=BLOCK_DOM_ID[win])
                            if tabbed else _VIEW_CLASSES[win](c, id=BLOCK_DOM_ID[win]))
            self._role = RolePane(c, views, id="block-role")
            return self._role
        if w == "objectives":
            return ObjectivesBlock(c, id=BLOCK_DOM_ID["objectives"])
        if w == "squad_goals":
            return TabsBlock(c, _squad_tabs, "SQUAD GOALS · BETA", id="block-squadgoals")
        if w == "navigation":
            return NavigationBlock(c, id=BLOCK_DOM_ID["navigation"])
        if w == "engineering":
            return EngineeringBlock(c, id=BLOCK_DOM_ID["engineering"])
        if w == "career":
            return TabsBlock(c, _session_tabs, "STATISTICS", id=BLOCK_DOM_ID["career"])
        return None

    def on_mount(self) -> None:
        from core import startup
        startup.mark("terminal window shown")
        startup.report_later()
        #: Set while a repaint was suppressed during preload, so exactly one
        #: full refresh is done when the replay finishes.
        self._preload_pending = True
        self._base_title = f"{self._program}  v{self._version}"
        self.title = self._base_title
        self._select_pill(self._current)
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
            for bid in self._all_block_ids():
                self._refresh_block(bid)
            self._preload_pending = True
            self.sub_title = "showing the last session — reading the journals…"
            self.screen.styles.opacity = 0.6
        self.set_interval(0.25, self._poll_queue)
        for plugin in self._core._plugins.values():
            fn = getattr(plugin, "register_tui_app", None)
            if callable(fn):
                try:
                    fn(self)
                except Exception:
                    pass

    # ── Sections ──────────────────────────────────────────────────────────────

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = str(event.button.id or "")
        if not bid.startswith("pill-"):
            return
        event.stop()
        sid = bid[len("pill-"):]
        if sid == "settings":
            self.action_options()
        else:
            self.action_section(sid)

    def action_section(self, sid: str) -> None:
        sec = H.section(sid)
        if sec is None or (sec.when and not H.shown(sec, self._core)):
            return
        self._current = sid
        try:
            self.query_one("#edcars-pages", ContentSwitcher).current = f"page-{sid}"
        except Exception:
            return
        self._select_pill(sid)
        if sid == H.ROLE_SECTION:
            self.refresh_role()
        for p in sec.parts:
            bid = BLOCK_DOM_ID.get(p.window)
            if bid:
                self._refresh_block(bid)

    def current_section(self) -> str:
        return self._current

    def _select_pill(self, sid: str) -> None:
        for b in self.query(".edcars-pill"):
            b.set_class(b.id == f"pill-{sid}", "-current")

    def refresh_role(self) -> None:
        if self._role is None:
            return
        try:
            self._role.refresh_data()
            sec = H.section(H.ROLE_SECTION)
            self.query_one(f"#pill-{H.ROLE_SECTION}", Button).label = \
                H.section_label(sec, self._core)
        except Exception as exc:
            from core.ui_helpers import report_block_fault
            faults = self.__dict__.setdefault("_faults", set())
            report_block_fault(self._core, "edcars-role", exc, faults)

    def refresh_strip(self) -> None:
        from rich.text import Text
        tone = {"good": "green", "warn": "yellow", "crit": "bold red"}
        try:
            fields = H.strip(getattr(self._core, "state", None))
        except Exception:
            fields = []
        rows = H.strip_rows(fields, getattr(self, "_header", H.HEADER_TWO))
        text = Text()
        for n, row in enumerate(rows):
            if n:
                text.append("\n")
            for i, f in enumerate(row):
                if i:
                    text.append("   ")
                text.append(f.label.upper() + " ", style="dim")
                if f.parts:
                    for run, tn in f.parts:
                        text.append(run, style=tone.get(tn, ""))
                else:
                    text.append(str(f.value), style=tone.get(f.tone, ""))
        try:
            label = self.query_one("#edcars-strip", Label)
            label.styles.height = len(rows)
            label.update(text)
        except Exception:
            pass

    def _check_squad(self) -> None:
        sec = H.section(H.SQUAD_SECTION)
        if sec is None:
            return
        try:
            show = H.shown(sec, self._core)
            pill = self.query_one(f"#pill-{H.SQUAD_SECTION}", Button)
        except Exception:
            return
        if pill.display != show:
            pill.display = show
            if not show and self._current == H.SQUAD_SECTION:
                self.action_section(H.DEFAULT_SECTION)

    # ── Queue polling ─────────────────────────────────────────────────────────

    def on_key(self, event) -> None:
        """Delegate keypresses to components that registered hotkeys."""
        table = getattr(self, "_component_keys", {})
        handler = table.get(event.key)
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
                        self._on_panel_switch(payload)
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
        if dirty:
            self.refresh_strip()
            self.refresh_role()
        self._check_squad()

    def _on_panel_switch(self, payload) -> None:
        """("srv-out", "role"): show the Role slot. ("srv-in", section): hand
        back, only from the Role slot."""
        if not isinstance(payload, tuple) or len(payload) != 2:
            return
        kind, sid = payload
        if kind == "srv-out":
            self.action_section(sid)
        elif kind == "srv-in" and self._current == H.ROLE_SECTION:
            self.action_section(sid)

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
        upd = self._core._plugins.get("updater") if hasattr(self, "_core") else None
        offered = self.__dict__.setdefault("_offered", set())
        if kind == "release" and upd is not None and upd.offer(value) and value not in offered:
            offered.add(value)
            from core.state import GITHUB_REPO
            from tui.update_modal import UpdateModal
            self.push_screen(UpdateModal(GITHUB_REPO, value, upd))

    def _on_ksw_status(self, symbol: str) -> None:
        """Embed the session status indicator in the header title string."""
        try:
            base = getattr(self, "_base_title", self.title)
            self.title = f"{base}  {symbol}"
        except Exception:
            pass

    def _preload_active(self) -> bool:
        """True while the journal is still being replayed at startup."""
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
        for other in _COMPANIONS.get(block_id, ()):
            self._refresh_block(other)
        try:
            block = self.query_one(f"#{block_id}")
        except Exception:
            return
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
        self.refresh_strip()
        self.refresh_role()

    def _all_block_ids(self) -> list[str]:
        """Every window's DOM id, derived."""
        return list(dict.fromkeys(list(BLOCK_DOM_ID.values()) + list(_EXTRA_IDS)))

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

    def get_system_commands(self, screen):
        """The command palette (Ctrl+P): Textual's own, plus EDLD's."""
        yield from super().get_system_commands(screen)
        try:
            from textual.app import SystemCommand
        except ImportError:
            return
        yield SystemCommand("Profiles",
                            "Switch, add, copy or delete commander profiles",
                            self.action_profiles)
        yield SystemCommand("Force Update",
                            "Install the latest release in place, even if it is this version",
                            self.action_force_update)
        yield SystemCommand("Reset Player Data",
                            "Read every journal again; the configuration stays",
                            self.action_reset_player_data)

    def action_profiles(self) -> None:
        from tui.profiles_modal import ProfilesModal
        self.push_screen(ProfilesModal(self._core, on_switch=self.exit))

    def action_force_update(self) -> None:
        from core.state import GITHUB_REPO, VERSION
        from tui.update_modal import UpdateModal
        upd = self._core._plugins.get("updater")
        self.push_screen(UpdateModal(GITHUB_REPO, VERSION, upd, force=True))

    def action_reset_player_data(self) -> None:
        """Ask, leave the reset for the next start, and start again."""
        from core import player_reset, selfupdate

        def _on_confirm(ok: bool | None) -> None:
            if ok:
                player_reset.request()
                selfupdate.restart_on_exit()
                self.exit()

        self.push_screen(ConfirmModal("Reset player data?",
                                      player_reset.CONFIRM.replace("\n\n", " ")),
                         _on_confirm)

    def action_options(self) -> None:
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
        """The Squad Goals section, while it applies."""
        self.action_section(H.SQUAD_SECTION)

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
        self.push_screen(SellModal(
            table, sorts=self._core.plugin_call("cargo", "sell_sort") or {},
            on_sort=lambda t, c, d: self._core.plugin_call("cargo", "set_sell_sort", t, c, d)))


#: Windows a Role view draws, by window name.
_VIEW_CLASSES = {"surface": SurfaceBlock, "mining": MiningBlock,
                 "exploration": ExplorationBlock}

#: Ids of windows the layout draws that are not named windows of their own.
_EXTRA_IDS = ("block-fleet", "block-squadgoals", "block-ship-modules", "block-ship-cargo")

#: Frames a window is split into, refreshed with it.
_COMPANIONS = {"block-ship": ("block-ship-modules", "block-ship-cargo")}


def run_tui(core: "CoreAPI", program: str, version: str, theme: str = "default") -> None:
    """Entry point: build and run the Textual app synchronously."""
    app = EdldTui(core, program, version, theme=theme)
    app.run()

"""tui/preferences.py — TUI preferences screen for EDLD.

EDLD's own pages, in the order core/options_pages.py sets, with the
components' pages among them:
  General       — journal folder, UTC (and the Backups component's settings)
  Interface     — the interface a plain launch opens; EDCARS's console,
                  theme and alerts
  Notifications — per-event log levels (0–3)
  Discord       — webhook, user ID, display options
  Combat        — kill messages, inactivity alerts
  Services      — CAPI, EDDN, EDSM, EDAstro, Inara, Raven Colonial (and the
                  EDSM Log component's settings)

The pages are picked from a column down the left, as in the desktop window's
Options.

Changes are collected in a pending dict and written to config.toml on Apply.
"""
from __future__ import annotations
from pathlib import Path
import tomllib
from core.config import config_to_toml
from tui.widget_values import widget_text
from typing import TYPE_CHECKING

from textual.app        import ComposeResult
from textual.binding    import Binding
from textual.screen     import ModalScreen
from textual.widgets    import (
    Label, Button, Input, OptionList, ContentSwitcher,
)
from tui.select import Select
from textual.widgets.option_list import Option
from textual.containers import Horizontal, Vertical, VerticalScroll

if TYPE_CHECKING:
    from core.core_api import CoreAPI

# ── Notification event registry ───────────────────────────────────────────────

_NOTIFY_EVENTS = [
    ("RewardEvent",      "Kill (bounty / combat bond)"),
    ("FighterDamage",    "Fighter hull damage"),
    ("FighterLost",      "Fighter destroyed"),
    ("ShieldEvent",      "Ship shields dropped / raised"),
    ("HullEvent",        "Ship hull damaged"),
    ("Died",             "Ship destroyed"),
    ("CargoLost",        "Cargo stolen"),
    ("LowCargoValue",    "Pirate declined to attack"),
    ("PoliceScan",       "Security vessel scan"),
    ("PoliceAttack",     "Security vessel attack"),
    ("FuelStatus",       "Fuel level (routine)"),
    ("FuelWarning",      "Fuel warning"),
    ("FuelCritical",     "Fuel critical"),
    ("MissionUpdate",    "Mission accepted / completed / redirected"),
    ("AllMissionsReady", "All massacre missions ready to hand in"),
    ("MeritEvent",       "Individual merit gain"),
    ("InactiveAlert",    "Inactivity alert"),
    ("RateAlert",        "Kill rate alert"),
    ("InboundScan",      "Incoming cargo scan"),
    ("RouteWarning",     "Route warnings: wrong target, permit, no scoop, dry stretch, re-plot"),
    ("SurveyArrival",    "Arriving at a survey-route system: what is left to do"),
    ("ExploTarget",      "Targeted system: unreported, unscanned or done"),
    ("FirstsWatch",      "Someone else reported your unsold first discoveries"),
    ("MiningCallout",    "Prospector hits, motherlodes and rings you watch for"),
    ("MiningWarning",    "Limpets forgotten, hold nearly full"),
    ("ExobioCallout",    "Safe to sample; a species new to your codex here"),
    ("ExobioWarning",    "Leaving an unfinished sample run"),
    ("CarrierUpkeep",    "Carrier upkeep running low"),
    ("Automation",       "Auto honk and auto-target reports"),
]

_LEVEL_SELECT: list[tuple[str, str]] = [
    ("0  Off",                  "0"),
    ("1  Terminal only",        "1"),
    ("2  Terminal + Discord",   "2"),
    ("3  Terminal + Discord + Ping", "3"),
]

# Restart-required keys per config section.
_RESTART_KEYS: dict[str, set[str]] = {
    "Settings": {"JournalFolder", "DebugLog"},
    "Discord":  {"WebhookURL", "UserID", "Identity",
                 "ForumChannel", "ThreadCmdrNames", "Timestamp"},
    "EDDN":     {"Enabled", "TestMode"},
    "EDSM":     {"Enabled", "ApiKey"},
    "EDAstro":  {"Enabled", "UploadCarrierEvents"},
    "Inara":    {"Enabled", "ApiKey"},
}


def _debug_log(settings: dict) -> str:
    v = str(settings.get("DebugLog", "off")).strip().lower()
    return v if v in ("off", "debug", "trace") else "off"


# ── Screen ────────────────────────────────────────────────────────────────────

def _coerce(raw: str, typ: type):
    """Best-effort cast of a widget's string value, falling back to the text."""
    raw = (raw or "").strip()
    if typ is bool:
        return raw.lower() in ("true", "1", "on", "yes")
    if not raw:
        return 0 if typ in (int, float) else ""
    try:
        return typ(raw)
    except (ValueError, TypeError):
        return raw


class PreferencesScreen(ModalScreen):
    """Full-screen preferences overlay — Ctrl+O to open, Escape to cancel."""

    BINDINGS = [
        Binding("escape", "cancel", "Close"),
        Binding("ctrl+o", "cancel", "Close"),
        Binding("ctrl+pagedown", "step_page(1)", "Next page", show=False),
        Binding("ctrl+pageup", "step_page(-1)", "Previous page", show=False),
    ]

    #: EDLD's own pages, by id and name.
    from core.options_pages import CORE as CORE_PAGES

    def __init__(self, core: "CoreAPI", **kw) -> None:
        super().__init__(**kw)
        self._core    = core
        self._cfg     = core.cfg
        self._pending: dict[tuple[str, str], object] = {}
        self._restart_required = False
        # The theme drawn when the screen opened: Cancel puts it back.
        self._opened_theme = str((self._cfg.ui_cfg or {}).get("Theme", "default") or "default")
        self._shown_theme = self._opened_theme
        from core.display import display_of
        self._opened_display = display_of(self._cfg.ui_cfg or {})
        self._shown_display = self._opened_display
        from core.edcars import header_of
        self._opened_header = header_of(self._cfg.ui_cfg or {})
        self._shown_header = self._opened_header
        # What each control held when the screen opened.
        self._baseline: dict[tuple[str, str], object] = {}
        self._settled = False
        self._cached_bindings = None
        # Every page in the column's order, the desktop window's
        # (core/options_pages.py); some components' pages are drawn at the
        # foot of one of EDLD's own.
        from core import options_pages as _OP
        extra = self._extra_tabs()
        self._pages, self._merged = _OP.arrange(extra)
        own = {pid for pid, _l in self._pages}
        self._cached_extra_tabs = [e for e in extra if str(e[0]) in own]

    def compose(self) -> ComposeResult:
        cfg = self._cfg
        s   = cfg.app_settings
        d   = cfg.discord_cfg
        nl  = cfg.notify_levels
        ui  = cfg.ui_cfg

        with Vertical(id="prefs-outer"):
            yield Label(" OPTIONS ", classes="block-title")

            with Horizontal(id="pref-body"):
                yield OptionList(*[Option(label, id=pid) for pid, label in self._pages],
                                 id="pref-nav")
                with ContentSwitcher(initial=self._pages[0][0], id="pref-pages"):

                    # ── General ───────────────────────────────────────────────
                    with VerticalScroll(id="pref-tab-general", classes="pref-page"):
                        yield Label("JOURNALS", classes="pref-section")
                        with Horizontal(classes="pref-row"):
                            yield Label("Journal Folder  ⚠", classes="key")
                            yield Input(value=str(s.get("JournalFolder", "")),
                                        id="g-journal", classes="pref-input")
                        with Horizontal(classes="pref-row"):
                            yield Label("Use UTC Timestamps", classes="key")
                            yield Select(
                                    [("Off", "false"), ("On", "true")],
                                    value="true" if s.get("UseUTC", False) else "false",
                                    id="g-utc", classes="pref-bool-sel", allow_blank=False)
                        yield Label("DIAGNOSTICS  (⚠ restart required)", classes="pref-section")
                        with Horizontal(classes="pref-row"):
                            yield Label("Diagnostic Log", classes="key")
                            yield Select(
                                    [("Off", "off"), ("Debug", "debug"), ("Trace", "trace")],
                                    value=_debug_log(s),
                                    id="g-debuglog", classes="pref-bool-sel", allow_blank=False)
                        yield from self._merged_parts("pref-tab-general")

                    # ── Notifications ─────────────────────────────────────────
                    with VerticalScroll(id="pref-tab-notif", classes="pref-page"):
                        for key, description in _NOTIFY_EVENTS:
                            current = str(nl.get(key, 2))
                            with Horizontal(classes="pref-row"):
                                yield Label(description, classes="key")
                                yield Select(
                                    [("0  Off",         "0"),
                                     ("1  Terminal",    "1"),
                                     ("2  + Discord",   "2"),
                                     ("3  + Ping",      "3")],
                                    value=current,
                                    id=f"notif-{key}",
                                    classes="pref-notif-sel",
                                    allow_blank=False,
                                )

                    # ── Discord ───────────────────────────────────────────────
                    with VerticalScroll(id="pref-tab-discord", classes="pref-page"):
                        yield Label("CONNECTION  (⚠ restart required)",
                                    classes="pref-section")
                        with Horizontal(classes="pref-row"):
                            yield Label("Webhook URL", classes="key")
                            yield Input(value=str(d.get("WebhookURL", "")),
                                        id="dc-webhook", password=True,
                                        classes="pref-input")
                        with Horizontal(classes="pref-row"):
                            yield Label("User ID (for @mention)", classes="key")
                            yield Input(value=str(d.get("UserID", 0)),
                                        id="dc-uid", restrict="0123456789",
                                        classes="pref-input")
                        yield Label("OPTIONS", classes="pref-section")
                        with Horizontal(classes="pref-row"):
                            yield Label("Use EDLD name and avatar  ⚠", classes="key")
                            yield Select(
                                    [("Off", "false"), ("On", "true")],
                                    value="true" if d.get("Identity", False) else "false",
                                    id="dc-identity", classes="pref-bool-sel", allow_blank=False)
                        with Horizontal(classes="pref-row"):
                            yield Label("Prefix messages with CMDR name", classes="key")
                            yield Select(
                                    [("Off", "false"), ("On", "true")],
                                    value="true" if d.get("PrependCmdrName", False) else "false",
                                    id="dc-prepend", classes="pref-bool-sel", allow_blank=False)
                        with Horizontal(classes="pref-row"):
                            yield Label("Append timestamp to messages  ⚠", classes="key")
                            yield Select(
                                    [("Off", "false"), ("On", "true")],
                                    value="true" if d.get("Timestamp", False) else "false",
                                    id="dc-timestamp", classes="pref-bool-sel", allow_blank=False)
                        with Horizontal(classes="pref-row"):
                            yield Label("Forum channel thread mode  ⚠", classes="key")
                            yield Select(
                                    [("Off", "false"), ("On", "true")],
                                    value="true" if d.get("ForumChannel", False) else "false",
                                    id="dc-forum", classes="pref-bool-sel", allow_blank=False)
                        with Horizontal(classes="pref-row"):
                            yield Label("Use CMDR name as thread title  ⚠", classes="key")
                            yield Select(
                                    [("Off", "false"), ("On", "true")],
                                    value="true" if d.get("ThreadCmdrNames", False) else "false",
                                    id="dc-threads", classes="pref-bool-sel", allow_blank=False)

                    # ── Combat ────────────────────────────────────────────────
                    with VerticalScroll(id="pref-tab-combat", classes="pref-page"):
                        yield Label("KILL MESSAGES", classes="pref-section")
                        with Horizontal(classes="pref-row"):
                            yield Label("Truncate Names (chars)", classes="key")
                            yield Input(value=str(s.get("TruncateNames", 30)),
                                        id="g-trunc", restrict="0123456789",
                                        max_length=3, classes="pref-input-sm")
                        with Horizontal(classes="pref-row"):
                            yield Label("Show Pirate Names", classes="key")
                            yield Select(
                                    [("Off", "false"), ("On", "true")],
                                    value="true" if s.get("PirateNames", False) else "false",
                                    id="g-pirate", classes="pref-bool-sel", allow_blank=False)
                        with Horizontal(classes="pref-row"):
                            yield Label("Show Credit Value per Kill", classes="key")
                            yield Select(
                                    [("Off", "false"), ("On", "true")],
                                    value="true" if s.get("BountyValue", False) else "false",
                                    id="g-bounty-val", classes="pref-bool-sel", allow_blank=False)
                        with Horizontal(classes="pref-row"):
                            yield Label("Show Victim Faction per Kill", classes="key")
                            yield Select(
                                    [("Off", "false"), ("On", "true")],
                                    value="true" if s.get("BountyFaction", False) else "false",
                                    id="g-bounty-fac", classes="pref-bool-sel", allow_blank=False)
                        with Horizontal(classes="pref-row"):
                            yield Label("Extended Kill Stats", classes="key")
                            yield Select(
                                    [("Off", "false"), ("On", "true")],
                                    value="true" if s.get("ExtendedStats", False) else "false",
                                    id="g-extended", classes="pref-bool-sel", allow_blank=False)
                        yield Label("INACTIVITY ALERTS", classes="pref-section")
                        with Horizontal(classes="pref-row"):
                            yield Label("Alert After N Minutes Without Kill", classes="key")
                            yield Input(value=str(s.get("WarnNoKills", 20)),
                                        id="g-warn-kills", restrict="0123456789",
                                        max_length=3, classes="pref-input-sm")
                        with Horizontal(classes="pref-row"):
                            yield Label("Alert When Kill Rate Below (kills/hr)", classes="key")
                            yield Input(value=str(s.get("WarnKillRate", 20)),
                                        id="g-warn-rate", restrict="0123456789",
                                        max_length=3, classes="pref-input-sm")
                        with Horizontal(classes="pref-row"):
                            yield Label("Alert Cooldown (minutes)", classes="key")
                            yield Input(value=str(s.get("WarnCooldown", 15)),
                                        id="g-warn-cd", restrict="0123456789",
                                        max_length=3, classes="pref-input-sm")

                    # ── Services ──────────────────────────────────────────────
                    with VerticalScroll(id="pref-tab-data", classes="pref-page"):
                        eddn    = cfg.eddn_cfg
                        edsm    = cfg.edsm_cfg
                        edastro = cfg.edastro_cfg
                        inara   = cfg.inara_cfg
                        yield Label("FRONTIER CAPI  (Companion API)",
                                    classes="pref-section")
                        yield Label(
                            "Provides authoritative fleet data from Frontier.\n"
                            "Authenticates via your Frontier account in a browser window.",
                            classes="pref-note",
                        )
                        yield Label(self._get_capi_status(), id="capi-status",
                                    classes="pref-note")
                        with Horizontal(classes="pref-row"):
                            yield Label("Account", classes="key")
                            yield Button("Connect",    id="btn-capi-connect",
                                         variant="primary")
                            yield Button("Disconnect", id="btn-capi-disconnect",
                                         variant="default")
                        with Horizontal(classes="pref-row"):
                            yield Label("Sign-in reminders", classes="key")
                            yield Select(
                                    [("Off", "false"), ("On", "true")],
                                    value="true" if cfg.capi_cfg.get("SignInReminders", True) else "false",
                                    id="capi-reminders", classes="pref-bool-sel", allow_blank=False)
                        yield Label("EDDN  (Elite Dangerous Data Network)  ⚠",
                                    classes="pref-section")
                        with Horizontal(classes="pref-row"):
                            yield Label("Enable EDDN", classes="key")
                            yield Select(
                                    [("Off", "false"), ("On", "true")],
                                    value="true" if eddn.get("Enabled", False) else "false",
                                    id="eddn-enabled", classes="pref-bool-sel", allow_blank=False)
                        with Horizontal(classes="pref-row"):
                            yield Label("Test Mode", classes="key")
                            yield Select(
                                    [("Off", "false"), ("On", "true")],
                                    value="true" if eddn.get("TestMode", False) else "false",
                                    id="eddn-test", classes="pref-bool-sel", allow_blank=False)

                        yield Label("EDSM  (Elite Dangerous Star Map)  ⚠",
                                    classes="pref-section")
                        with Horizontal(classes="pref-row"):
                            yield Label("Enable EDSM", classes="key")
                            yield Select(
                                    [("Off", "false"), ("On", "true")],
                                    value="true" if edsm.get("Enabled", False) else "false",
                                    id="edsm-enabled", classes="pref-bool-sel", allow_blank=False)
                        with Horizontal(classes="pref-row"):
                            yield Label("EDSM API Key", classes="key")
                            yield Input(value=str(edsm.get("ApiKey", "")),
                                        password=True, id="edsm-key",
                                        classes="pref-input")

                        yield Label("EDAstro  ⚠", classes="pref-section")
                        with Horizontal(classes="pref-row"):
                            yield Label("Enable EDAstro", classes="key")
                            yield Select(
                                    [("Off", "false"), ("On", "true")],
                                    value="true" if edastro.get("Enabled", False) else "false",
                                    id="edastro-enabled", classes="pref-bool-sel", allow_blank=False)
                        with Horizontal(classes="pref-row"):
                            yield Label("Include Carrier Events", classes="key")
                            yield Select(
                                    [("Off", "false"), ("On", "true")],
                                    value="true" if edastro.get("UploadCarrierEvents", False) else "false",
                                    id="edastro-carrier", classes="pref-bool-sel", allow_blank=False)

                        yield Label("Inara  ⚠", classes="pref-section")
                        with Horizontal(classes="pref-row"):
                            yield Label("Enable Inara", classes="key")
                            yield Select(
                                    [("Off", "false"), ("On", "true")],
                                    value="true" if inara.get("Enabled", False) else "false",
                                    id="inara-enabled", classes="pref-bool-sel", allow_blank=False)
                        with Horizontal(classes="pref-row"):
                            yield Label("Inara API Key", classes="key")
                            yield Input(value=str(inara.get("ApiKey", "")),
                                        password=True, id="inara-key",
                                        classes="pref-input")

                        yield Label("RAVEN COLONIAL", classes="pref-section")
                        yield Label(
                            "Sync colonization project supply needs and\n"
                            "deliveries to ravencolonial.com.  Leave blank\n"
                            "to disable (local tracking still works).",
                            classes="pref-note",
                        )
                        colon_cfg = cfg.colonisation_cfg
                        with Horizontal(classes="pref-row"):
                            yield Label("Raven Colonial API Key", classes="key")
                            yield Input(
                                value=str(colon_cfg.get("ApiKey", "")),
                                password=True, id="raven-key",
                                placeholder="optional — from ravencolonial.com",
                                classes="pref-input",
                            )
                        yield from self._merged_parts("pref-tab-data")

                    # ── Interface ─────────────────────────────────────────────
                    with VerticalScroll(id="pref-tab-interface", classes="pref-page"):
                        # Interface: what a launch without an interface flag
                        # opens. The same setting, worded the same, as the
                        # desktop window's Options (core/modes.py).
                        from core import edcars as _edcars
                        from core import modes as _modes
                        yield Label("INTERFACE", classes="pref-section")
                        yield Label(_modes.OPTIONS_NOTE, classes="pref-note")
                        with Horizontal(classes="pref-row"):
                            yield Label("Interface", classes="key")
                            yield Select(
                                [(lbl, mid) for mid, lbl in _modes.options_choices()],
                                value=_modes.normalise(ui.get("Interface")),
                                id="app-interface",
                                classes="pref-select", allow_blank=False,
                            )
                        from tui.theme import list_custom_themes
                        from core.palette import THEME_CHOICES
                        theme_opts: list[tuple[str, str]] = list(THEME_CHOICES)
                        for tid, stem in list_custom_themes():
                            theme_opts.append((f"Custom: {stem}", tid))
                        current_theme = ui.get("Theme", "default")
                        valid_values = {val for _, val in theme_opts}
                        sel_val = current_theme if current_theme in valid_values else "default"
                        with Horizontal(classes="pref-row"):
                            yield Label(f"{_edcars.EDCARS_NAME} CONSOLE", classes="key")
                            yield Select(
                                [(lbl, cid) for cid, lbl in _edcars.console_choices()],
                                value=_edcars.console_of(ui), id="app-edcars-console",
                                classes="pref-select", allow_blank=False,
                            )
                        from core import display as _display
                        with Horizontal(classes="pref-row"):
                            yield Label(f"{_edcars.EDCARS_NAME} DISPLAY", classes="key")
                            yield Select(
                                [(lbl, did) for did, lbl in _display.DISPLAYS],
                                value=_display.display_of(ui), id="app-edcars-display",
                                classes="pref-select", allow_blank=False,
                            )
                        with Horizontal(classes="pref-row"):
                            yield Label(f"{_edcars.EDCARS_NAME} HEADER", classes="key")
                            yield Select(
                                [(lbl, hid) for hid, lbl in _edcars.HEADER_CHOICES],
                                value=_edcars.header_of(ui), id="app-edcars-header",
                                classes="pref-select", allow_blank=False,
                            )
                        with Horizontal(classes="pref-row"):
                            yield Label(f"{_edcars.EDCARS_NAME} THEME", classes="key")
                            yield Select(theme_opts, value=sel_val, id="app-theme",
                                         classes="pref-select")
                        with Horizontal(classes="pref-row"):
                            yield Label("ALERTS BEHAVIOR", classes="key")
                            yield Select(
                                [(lbl, mid) for mid, lbl in _edcars.ALERT_MODES],
                                value=_edcars.alert_mode_of(ui), id="app-edcars-alerts",
                                classes="pref-select", allow_blank=False,
                            )

                    # ── Component-injected pages (optional components)
                    for tab_id, tab_label, tab_composer in self._cached_extra_tabs:
                        with VerticalScroll(id=tab_id, classes="pref-page"):
                            yield from tab_composer()

            with Horizontal(id="pref-btn-row"):
                yield Label("", id="pref-restart-note")
                yield Button("Cancel",       id="btn-pref-cancel",  variant="default")
                yield Button("Apply & Save", id="btn-pref-apply",   variant="primary")

    def on_mount(self) -> None:
        # The mount-time Changed messages are already queued behind this
        # handler; a refresh later they have all been handled, and anything
        # after that is the commander.
        self.call_after_refresh(self._settle)
        nav = self.query_one("#pref-nav", OptionList)
        nav.highlighted = 0
        nav.focus()
        # Force a full compositor refresh after mount so the modal overlay
        # renders correctly over the dashboard layer on all terminals.
        # self.app.refresh() repaints base screen + modal together.
        self.app.set_timer(0.1, lambda: self.app.refresh(layout=True))

    # ── Pages ─────────────────────────────────────────────────────────────────

    def _merged_parts(self, page_id: str):
        """The components' settings drawn at the foot of one of EDLD's pages."""
        for _tid, _label, composer in self._merged.get(page_id, ()):
            yield from composer()

    def page_labels(self) -> list[str]:
        """The pages' names, top to bottom."""
        return [label for _pid, label in self._pages]

    def show_page(self, which: int | str) -> None:
        """Open a page by its position, its name or its id."""
        if isinstance(which, str):
            idx = next(i for i, (pid, label) in enumerate(self._pages)
                       if which in (pid, label))
        else:
            idx = int(which) % len(self._pages)
        self.query_one("#pref-pages", ContentSwitcher).current = self._pages[idx][0]
        nav = self.query_one("#pref-nav", OptionList)
        if nav.highlighted != idx:
            nav.highlighted = idx

    def current_page(self) -> str:
        cur = self.query_one("#pref-pages", ContentSwitcher).current
        return next(label for pid, label in self._pages if pid == cur)

    def action_step_page(self, delta: int) -> None:
        cur = self.query_one("#pref-pages", ContentSwitcher).current
        idx = next(i for i, (pid, _l) in enumerate(self._pages) if pid == cur)
        self.show_page(idx + delta)

    def on_option_list_option_highlighted(self, event: OptionList.OptionHighlighted) -> None:
        # Moving through the column opens each page as it goes, as the arrow
        # keys moved between tabs.
        if event.option_list.id == "pref-nav" and event.option.id:
            event.stop()
            self.show_page(event.option.id)

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        if event.option_list.id == "pref-nav" and event.option.id:
            event.stop()
            self.show_page(event.option.id)

    # ── Change collection ─────────────────────────────────────────────────────

    def on_input_changed(self, event: Input.Changed) -> None:
        wid = str(event.input.id or "")
        for plugin in self._core._plugins.values():
            fn = getattr(plugin, "collect_tui_prefs", None)
            if callable(fn):
                try:
                    if fn(wid, str(event.value)):
                        event.stop()
                        return
                except Exception:
                    pass
        self._collect_input(event.input)

    def on_select_changed(self, event: Select.Changed) -> None:
        wid = str(event.select.id or "")
        # Let components handle their own widgets first
        for plugin in self._core._plugins.values():
            fn = getattr(plugin, "collect_tui_prefs", None)
            if callable(fn):
                try:
                    if fn(wid, widget_text(event.select)):
                        event.stop()
                        return
                except Exception:
                    pass
        if wid in ("app-interface", "app-edcars-alerts", "app-edcars-console"):
            from core.edcars import ALERTS_KEY, CONSOLE_KEY
            key = {"app-interface": "Interface", "app-edcars-alerts": ALERTS_KEY,
                   "app-edcars-console": CONSOLE_KEY}[wid]
            self._record("UI", key, str(event.value))
            return
        if wid == "app-edcars-header":
            from core.edcars import HEADER_KEY
            self._record("UI", HEADER_KEY, str(event.value))
            self._show_header(str(event.value))
            return
        if wid == "app-edcars-display":
            from core.display import DISPLAY_KEY
            self._record("UI", DISPLAY_KEY, str(event.value))
            self._show_display(str(event.value))
            return
        if wid == "app-theme":
            val = str(event.value)
            self._record("UI", "Theme", val)
            self._show_theme(val)

        _BOOL_MAP: dict[str, tuple[str, str]] = {
            "g-utc":          ("Settings",  "UseUTC"),
            "g-pirate":       ("Settings",  "PirateNames"),
            "g-bounty-val":   ("Settings",  "BountyValue"),
            "g-bounty-fac":   ("Settings",  "BountyFaction"),
            "g-extended":     ("Settings",  "ExtendedStats"),
            "dc-identity":    ("Discord",   "Identity"),
            "dc-prepend":     ("Discord",   "PrependCmdrName"),
            "dc-timestamp":   ("Discord",   "Timestamp"),
            "dc-forum":       ("Discord",   "ForumChannel"),
            "dc-threads":     ("Discord",   "ThreadCmdrNames"),
            "eddn-enabled":   ("EDDN",      "Enabled"),
            "eddn-test":      ("EDDN",      "TestMode"),
            "edsm-enabled":   ("EDSM",      "Enabled"),
            "edastro-enabled":("EDAstro",   "Enabled"),
            "edastro-carrier":("EDAstro",   "UploadCarrierEvents"),
            "inara-enabled":  ("Inara",     "Enabled"),
            "capi-reminders": ("CAPI",      "SignInReminders"),
            "ksw-master":     ("SessionMgmt", "Enabled"),
            "ksw-slf":        ("SessionMgmt", "QuitOnSLFDead"),
            "ksw-fuel":       ("SessionMgmt", "QuitOnLowFuel"),
            "ksw-hull":       ("SessionMgmt", "QuitOnLowHull"),
        }
        if wid == "g-debuglog":
            self._record("Settings", "DebugLog", str(event.value))
            return
        if wid in _BOOL_MAP:
            section, key = _BOOL_MAP[wid]
            self._record(section, key, event.value == "true")
            return
        bound = self._plugin_bindings().get(wid)
        if bound:
            section, key, typ = bound
            raw = str(event.value)
            self._record(section, key,
                         raw == "true" if typ is bool else _coerce(raw, typ))
            return
        elif wid.startswith("notif-"):
            event_key = wid[6:]
            try:
                self._record("LogLevels", event_key, int(str(event.value)))
            except (ValueError, TypeError):
                pass

    def _collect_input(self, widget: Input) -> None:
        wid = str(widget.id or "")
        val = widget.value.strip()

        mapping: dict[str, tuple[str, str, type]] = {
            "g-journal":    ("Settings",  "JournalFolder",  str),
            "g-trunc":      ("Settings",  "TruncateNames",  int),
            "g-warn-kills": ("Settings",  "WarnNoKills",    int),
            "g-warn-rate":  ("Settings",  "WarnKillRate",   int),
            "g-warn-cd":    ("Settings",  "WarnCooldown",   int),
            "dc-webhook":   ("Discord",   "WebhookURL",     str),
            "dc-uid":       ("Discord",   "UserID",         int),
            "edsm-key":     ("EDSM",      "ApiKey",         str),
            "inara-key":    ("Inara",        "ApiKey",         str),
            "raven-key":    ("Colonisation", "ApiKey",         str),
            "ksw-fuel-pct": ("SessionMgmt",  "QuitOnLowFuelPercent",  int),
            "ksw-hull-thr": ("SessionMgmt",  "QuitOnLowHullThreshold", int),
        }
        if wid in mapping:
            section, key, typ = mapping[wid]
            try:
                coerced = typ(val) if val else (0 if typ is int else "")
            except (ValueError, TypeError):
                return
            self._record(section, key, coerced)
            return
        bound = self._plugin_bindings().get(wid)
        if bound:
            section, key, typ = bound
            self._record(section, key, _coerce(val, typ))
            return


    def _settle(self) -> None:
        self._settled = True

    def _record(self, section: str, key: str, value: object) -> None:
        ident = (section, key)
        if ident not in self._baseline:
            if not self._settled:
                self._baseline[ident] = value
                return
        elif value == self._baseline[ident]:
            # Changed and changed back: nothing to write.
            self._pending.pop(ident, None)
            self._update_restart_note()
            return
        self._pending[ident] = value
        self._update_restart_note()

    def _update_restart_note(self) -> None:
        self._restart_required = any(
            key in _RESTART_KEYS.get(section, set()) for section, key in self._pending)
        try:
            self.query_one("#pref-restart-note", Label).update(
                "⚠  Restart required for some changes" if self._restart_required else "")
        except Exception:
            pass

    # ── Buttons ───────────────────────────────────────────────────────────────

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = str(event.button.id or "")
        if bid == "btn-pref-cancel":
            self.action_cancel()
        elif bid == "btn-pref-apply":
            self._apply_changes()
        elif bid == "btn-capi-connect":
            self._capi_connect()
        elif bid == "btn-capi-disconnect":
            self._capi_disconnect()
        else:
            self._component_action(bid)

    def _component_action(self, bid: str) -> None:
        """Route a button from a component-injected tab back to its component.
        """
        for plugin in self._core._plugins.values():
            fn = getattr(plugin, "preferences_action", None)
            if not callable(fn):
                continue
            try:
                try:
                    result = fn(bid, self._widget_values(), host=self)
                except TypeError:
                    try:
                        result = fn(bid, self._widget_values())
                    except TypeError:
                        result = fn(bid)
            except Exception as exc:
                result = f"{type(exc).__name__}: {exc}"
            if result is None:
                continue
            try:
                self.query_one(f"#{bid}-result", Label).update(str(result))
            except Exception:
                pass
            return

    # ── Component-injected preference tabs ────────────────────────────────────

    def _extra_tabs(self) -> list[tuple[str, str, callable]]:
        """Ask loaded components if they want to inject a preferences tab."""
        result = []
        for plugin in self._core._plugins.values():
            fn = getattr(plugin, "tui_preferences_tab", None)
            if callable(fn):
                try:
                    entry = fn()
                    if entry:
                        result.append(entry)
                except Exception as _e:
                    # Textual owns the terminal in this mode, so a print here
                    # draws over the dashboard.  The debug log is the only
                    # channel that is safe to write to from inside the app.
                    try:
                        from core import debug as _debug
                        _debug.exception(
                            f"preferences tab from {plugin.PLUGIN_NAME!r} failed",
                            _e)
                    except Exception:
                        pass
        return result

    def _widget_values(self) -> dict:
        """Current contents of every Input and Select on the screen, by id."""
        from textual.widgets import Input as _Input, Select as _Select

        out: dict[str, str] = {}
        for kind in (_Input, _Select):
            for w in self.query(kind):
                if w.id:
                    out[w.id] = widget_text(w)
        return out

    def _plugin_bindings(self) -> dict:
        """Widget id to (section, key, type), declared by the components.

        The hardcoded maps below cover the tabs this screen builds itself.
        """
        if self._cached_bindings is None:
            merged: dict = {}
            for plugin in self._core._plugins.values():
                fn = getattr(plugin, "preferences_bindings", None)
                if not callable(fn):
                    continue
                try:
                    merged.update(fn() or {})
                except Exception:
                    pass
            self._cached_bindings = merged
        return self._cached_bindings

    # ── CAPI helpers ──────────────────────────────────────────────────────────

    def _capi_provider(self):
        try:
            dp = getattr(self._core, "data", None)
            return dp.capi if dp else None
        except Exception:
            return None

    def _get_capi_status(self) -> str:
        capi = self._capi_provider()
        if capi is None:
            return "CAPI provider not available"
        try:
            status    = capi.auth_status()
            connected = status.get("connected", False)
            cmdr      = status.get("cmdr", "")
            result    = status.get("auth_result", "")
            if result == "auth_running":
                return "[yellow]Waiting for browser authentication…[/yellow]"
            if connected:
                suffix = f" — {cmdr}" if cmdr else ""
                return f"[green]Connected[/green]{suffix}"
            return "Not connected"
        except Exception:
            return "Status unavailable"

    def _capi_connect(self) -> None:
        capi = self._capi_provider()
        if capi is None:
            return
        try:
            capi._auth_result = "auth_running"
            capi.authenticate()
            self.query_one("#capi-status", Label).update(
                "[yellow]Waiting for browser authentication…[/yellow]"
            )
        except Exception:
            pass

    def _capi_disconnect(self) -> None:
        capi = self._capi_provider()
        if capi is None:
            return
        try:
            capi.disconnect()
            self.query_one("#capi-status", Label).update("Not connected")
        except Exception:
            pass

    # ── Apply ─────────────────────────────────────────────────────────────────

    def _apply_changes(self) -> None:
        if not self._pending:
            self.dismiss(None)
            return

        if self._pending:
            config_path = self._cfg.config_path
            try:
                raw    = config_path.read_text(encoding="utf-8")
                config = tomllib.loads(raw)
            except Exception as exc:
                self._show_error(f"Could not read config.toml:\n{exc}")
                return

            profile = self._cfg.config_profile
            for (section, key), value in self._pending.items():
                if profile:
                    target = config.setdefault(profile, {}).setdefault(section, {})
                else:
                    target = config.setdefault(section, {})
                target[key] = value

            try:
                new_toml = config_to_toml(config)
                config_path.write_text(new_toml, encoding="utf-8")
            except Exception as exc:
                self._show_error(f"Could not write config.toml:\n{exc}")
                return

        if self._restart_required:
            self._core.restart_process()
        else:
            try:
                self._cfg.refresh(terminal_print=False)
            except Exception:
                pass
            self.dismiss(None)

    def _show_theme(self, theme: str) -> None:
        """Redraw the whole terminal in ``theme``."""
        if theme == self._shown_theme:
            return
        self._shown_theme = theme
        try:
            from tui.theme import build_css
            app = self.app
            app.CSS = build_css(theme)
            app._theme = theme
            app.refresh_css()
        except Exception:
            pass

    def _show_display(self, display: str) -> None:
        """Redraw every window's rows in ``display`` (core/display.py)."""
        if display == getattr(self, "_shown_display", None):
            return
        self._shown_display = display
        fn = getattr(self.app, "apply_display", None)
        if callable(fn):
            try:
                fn(display)
            except Exception:
                pass

    def _show_header(self, header: str) -> None:
        """Lay the strip out on ``header``'s rows (core.edcars)."""
        if header == getattr(self, "_shown_header", None):
            return
        self._shown_header = header
        fn = getattr(self.app, "apply_header", None)
        if callable(fn):
            try:
                fn(header)
            except Exception:
                pass

    def action_cancel(self) -> None:
        self._show_theme(self._opened_theme)
        if getattr(self, "_opened_display", None):
            self._show_display(self._opened_display)
        if getattr(self, "_opened_header", None):
            self._show_header(self._opened_header)
        self.dismiss(None)

    def _show_error(self, msg: str) -> None:
        # Show briefly in the restart note label
        try:
            self.query_one("#pref-restart-note", Label).update(f"[red]{msg}[/red]")
        except Exception:
            pass


# ── TOML writer (standalone — no UI-framework dependency) ────────────────────

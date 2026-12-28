"""core/state.py — Runtime state containers, constants, and session persistence.

In-game reference data (ship names, module types, rank tables, etc.) now
lives in the ``data/`` package.
"""

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


# ── Version ───────────────────────────────────────────────────────────────────
# The version string has exactly one home: the plain-text file named `version`
# at the repository root. Nothing else in the tree carries a copy, so bumping a
# release is a one-line edit and drift between a constant and the file is not a
# failure mode that exists.
#
# Two layouts resolve to that same file:
#
#   source checkout   <root>/version, and this module is <root>/core/state.py,
#                     so the root is two levels up from __file__.
#   frozen binary     PyInstaller unpacks data files under sys._MEIPASS, and
#                     packaging/build_common.py places `version` at the top of
#                     the bundle, so _MEIPASS *is* the root.
#
# A missing or unreadable file degrades to "unknown" rather than raising. The
# version is cosmetic to everything except the release smoke test, which
# compares it against the tag and would catch "unknown" immediately; an
# import-time exception here would instead take the whole application down.

_FALLBACK_VERSION = "unknown"


def _read_version() -> str:
    """Return the application version, read from <root>/version."""
    bundle = getattr(sys, "_MEIPASS", None)
    root = Path(bundle) if bundle else Path(__file__).resolve().parents[1]
    try:
        text = (root / "version").read_text(encoding="utf-8").strip()
    except OSError:
        return _FALLBACK_VERSION
    return text or _FALLBACK_VERSION


# ── Program identity ──────────────────────────────────────────────────────────

PROGRAM = "ED Live Dashboard"
DESC    = "Continuous monitoring of Elite Dangerous AFK sessions."
AUTHOR  = "CMDR MERRICK CALBRUIN"
VERSION = _read_version()


def version_key(v: str) -> tuple:
    """Sort key for EDLD versions: ``YYYYMMDD``, a letter suffix, ``-dev``.

    ``20260926-dev`` is the work leading up to ``20260926``, so it sorts just
    before it and after everything older.
    """
    import re
    m = re.match(r"^v?(\d{8})([a-z]*)(-dev)?$", str(v or "").strip())
    if not m:
        return (0, "", 0)
    return (int(m.group(1)), m.group(2), 0 if m.group(3) else 1)
GITHUB_REPO = "indevlin/EDLD"
DEBUG_MODE  = False


# ── User data directory ───────────────────────────────────────────────────────
# Linux:   $XDG_DATA_HOME/EDLD  (default ~/.local/share/EDLD), symlinked from
#          $XDG_CONFIG_HOME/EDLD so ~/.config/EDLD keeps working.
# Windows: %LOCALAPPDATA%\EDLD

def _user_data_dir() -> Path:
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA")
        d = (Path(base) if base else Path.home() / "AppData" / "Local") / "EDLD"
        d.mkdir(parents=True, exist_ok=True)
        return d

    base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    d = base / "EDLD"
    d.mkdir(parents=True, exist_ok=True)
    config_link = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "EDLD"
    if not config_link.exists() and not config_link.is_symlink():
        try:
            config_link.symlink_to(d)
        except OSError:
            pass
    return d


EDLD_DATA_DIR: Path = _user_data_dir()


# ── Shared data directory ─────────────────────────────────────────────────────
# Facts about the galaxy, as opposed to facts about a commander.  A surface
# mining deposit is in the same place whoever finds it, and a commodity's
# galactic average is the same number whoever reads it off a market board, so
# neither belongs under commanders/<fid>/.  Storing them there meant a second
# commander started from nothing and the two copies then drifted apart.
#
# ``explo.db`` already sits at the data root for this reason; this is the
# directory the rest of it moves into.

def shared_data_dir() -> Path:
    """Return the cross-commander data directory, creating it if needed."""
    p = EDLD_DATA_DIR / "data"
    p.mkdir(parents=True, exist_ok=True)
    return p

# ── Per-commander data directory ──────────────────────────────────────────────

_LAST_FID_FILE: Path = EDLD_DATA_DIR / "last_fid.json"
_active_fid: str     = ""


def set_active_fid(fid: str) -> None:
    """Set the active commander FID and persist it for next-startup fast-path."""
    global _active_fid
    if not fid:
        return
    _active_fid = fid
    cmdr_data_dir().mkdir(parents=True, exist_ok=True)
    try:
        import json as _json
        tmp = _LAST_FID_FILE.with_suffix(".tmp")
        tmp.write_text(_json.dumps({"fid": fid}), encoding="utf-8")
        tmp.replace(_LAST_FID_FILE)
    except OSError:
        pass


def get_last_fid() -> str:
    """Return the FID from last_fid.json, or '' if absent."""
    try:
        import json as _json
        return _json.loads(_LAST_FID_FILE.read_text(encoding="utf-8")).get("fid", "")
    except Exception:
        return ""


def cmdr_data_dir() -> Path:
    """Return the per-commander data directory, creating it if needed.

    Falls back to EDLD_DATA_DIR / "commanders" / "unknown" until FID is set.
    """
    fid = _active_fid or "unknown"
    # Made once a run, not at every call: components ask for it for every
    # event they store, thousands of times in a start-up replay.
    key = (EDLD_DATA_DIR, fid)
    p = _CMDR_DIRS.get(key)
    if p is None:
        p = EDLD_DATA_DIR / "commanders" / fid
        p.mkdir(parents=True, exist_ok=True)
        _CMDR_DIRS[key] = p
    return p


_CMDR_DIRS: dict = {}


STATE_FILE: Path = EDLD_DATA_DIR / "session_state.json"


# ── Numeric / display constants ───────────────────────────────────────────────

MAX_DUPLICATES       = 5
FUEL_WARN_THRESHOLD  = 0.2   # 20 %
FUEL_CRIT_THRESHOLD  = 0.1   # 10 %
RECENT_KILL_WINDOW   = 10
SESSION_GAP_MINUTES  = 15
LABEL_UNKNOWN        = "[Unknown]"
PATTERN_JOURNAL      = r"^Journal\.\d{4}-\d{2}-\d{2}T\d{6}\.\d{2}\.log$"
PATTERN_WEBHOOK = r"^https:\/\/(?:canary\.|ptb\.)?discord(?:app)?\.com\/api\/webhooks\/\d+/[\w-]+$"

PIRATE_NOATTACK_MSGS = [
    "$Pirate_ThreatTooHigh",
    "$Pirate_NotEnoughCargo",
    "$Pirate_OnNoCargoFound",
]


# ── In-game reference data — imported from data/ package ─────────────────────
# All names are re-exported so existing ``from core.state import X`` calls
# throughout the codebase continue to work without modification.

from data.ships import (                          # noqa: E402
    SHIP_NAME_MAP,
    FIGHTER_TYPE_NAMES,
    FIGHTER_LOADOUT_NAMES,
    normalise_ship_name,
    resolve_fighter_name,
)

# Backward-compat alias used by some older callers
_SHIP_NAMES = SHIP_NAME_MAP

from data.ranks import (                          # noqa: E402
    RANK_NAMES,
    RANK_NAMES_TRADE,
    RANK_NAMES_EXPLORE,
    RANK_NAMES_CQC,
    RANK_NAMES_SOLDIER,
    RANK_NAMES_EXOBIO,
    RANK_NAMES_FEDERATION,
    RANK_NAMES_EMPIRE,
    CAPI_RANK_SKILLS,
)


class SessionData:
    def __init__(self):
        self.reset()

    def reset(self):
        self.recent_inbound_scans  = []
        self.recent_outbound_scans = []
        self.last_kill_time        = 0
        self.kill_interval_total   = 0
        self.recent_kill_times     = []
        self.inbound_scan_count    = 0
        self.kills                 = 0
        self.credit_total          = 0
        self.faction_tally         = {}
        self.merits                = 0
        self.last_security_ship    = ""
        self.low_cargo_count       = 0
        self.fuel_check_time       = 0
        self.fuel_check_level      = 0
        self.pending_merit_events  = 0


# ── Monitor state (persistent across the session, reflects game state) ────────

class MonitorState:
    def __init__(self):
        self.session_start_time      = None
        self.alerted_kill_rate       = None
        self.fuel_tank_size          = 64
        # From Loadout: what core/route_view.py needs to work out the jump
        # range the ship has with the fuel and cargo it carries.
        self.ship_max_jump_range: "float | None" = None
        self.ship_unladen_mass:   "float | None" = None
        self.ship_fsd_booster_ly: float = 0.0
        self.ship_fsd_item: str | None = None     # Loadout's FrameShiftDrive Item
        self.ship_drive = None                    # core.fsd.Drive from the Loadout
        self.ship_has_scoop: bool | None = None   # a fuel scoop fitted (Loadout)
        self.ship_id = None                       # Loadout ShipID: a ship change re-plots
        # On foot, from Status.json: Health and Oxygen 0..1, Temperature in
        # kelvin, the weapon in hand. None off foot.
        self.suit_health = None
        self.suit_oxygen = None
        self.suit_temperature = None
        self.suit_weapon = None
        #: From Status.json: a weapon in hand on foot, cold, heat or low oxygen
        #: on foot, the SRV's turret view in use.
        self.suit_armed = False
        self.suit_hazard = False
        self.srv_turret = False
        #: Status.json's Flags, Flags2 and GuiFocus as last read: the Helm's
        #: lamps (core/helm.py LAMPS). None until it is read.
        self.status_flags: int | None = None
        self.status_flags2 = 0
        self.status_gui_focus = 0
        #: Limpet controllers fitted (Loadout), by kind: "prospector",
        #: "collection", "repair", ... — the undocking limpet reminder.
        self.ship_limpet_controllers: list[str] = []
        #: A refinery fitted (Loadout): the ship is set up to mine.
        self.ship_has_refinery: bool = False
        self.docked_at: dict | None = None        # {system, station, market_id, type}
        self.fuel_current:   "float | None" = None
        self.fuel_reservoir: "float | None" = None    # Status.json FuelReservoir, tons
        #: Status.json Pips: [systems, engines, weapons] in half pips; None
        #: until the ship's Status says.
        self.ship_pips: "list[int] | None" = None
        self.fuel_burn_rate: "float | None" = None
        self.reward_type             = "credit_total"
        self.fighter_integrity       = 0
        self.logged                  = 0
        self.lines                   = 0
        self.missions                = False
        self.active_missions         = []
        self.missions_complete       = 0
        self.prev_event              = None
        self.event_time              = None
        self.last_dup_key            = ""
        self.dup_count               = 1
        self.dup_suppressed          = False
        self.in_preload              = True
        # Set by core.journal._monitor_died when the journal reader stops.
        # Non-empty means the dashboard is showing frozen data.
        self.monitor_error           = ""
        self.pilot_name              = None
        self.pilot_fid               = ""
        self.pilot_squadron_name     = ""
        self.cargo_target_market     = {}
        # SRV hold, tracked apart from the ship's.  Most SRV Cargo events
        # carry only a count; the first after a load carries the manifest, so
        # both are kept.
        self.srv_cargo_count: int    = 0
        self.srv_cargo_items: dict   = {}
        self.cargo_target_market_name= ""
        # Pin the cargo manifest to galactic average, ignoring both the target
        # market and the station currently docked at. Set by the panel's "Gal.
        self.cargo_price_galactic   = False
        self.cargo_target_market_ts  = 0.0
        self.slf_capi_type           = None
        self.pilot_squadron_tag      = ""
        self.pilot_squadron_rank     = ""
        self.pilot_ship              = None
        self.pilot_rank              = None
        self.pilot_rank_progress     = None
        self.pilot_mode              = None
        self.pilot_system            = None
        self.pilot_star_pos: list | None = None
        self.pilot_body              = None
        self.last_rate_check         = None
        self.last_kill_mono: float   = 0.0
        self.last_periodic_summary   = None
        self.last_rate_alert         = None
        self.last_offline_alert      = None
        self.offline_since_mono      = None
        # Set once the not-in-game alert has been sent: terminal and Discord
        # output, quarter-hour summaries included, stops until the commander
        # loads into the game again (LoadGame) or EDLD is restarted.
        self.output_suspended        = False
        self.monitoring_announced    = False
        # Fighting and jumping, for telling a fighter shot down from one left
        # behind and stolen cargo from jettisoned (core/engagement.py).
        self.last_combat_time        = None
        # Cargo: being shot at, a pirate's demand, the cargo panel open.
        self.last_hostile_time       = None
        self.pirate_demand_time      = None
        self.pirate_demand_from      = ""
        self.panel_open_since        = None
        self.panel_closed_at         = None
        self.last_start_jump_time    = None
        self.last_jump_done_time     = None
        self.in_game                 = False
        self.in_supercruise          = False
        self.last_sc_exit_mono       = None
        self.last_shutdown_time      = None
        self.mission_value_map       = {}
        self.mission_detail_map      = {}
        # Massacre missions that have redirected (complete — turn in), kept
        # by components/missions.py and drawn by the Objectives window.
        self.massacre_redirected: set = set()
        # Kills credited per massacre mission (core/massacre.py), rebuilt
        # from the journals at each login by components/missions.py.
        self.massacre_ledger = None
        self.all_missions: dict = {}
        # Failed missions still held: MissionID set (components/missions.py).
        self.failed_missions: set = set()
        self.stack_value             = 0
        self.has_fighter_bay         = False
        self.mission_target_faction_map = {}

        # SLF state
        self.slf_deployed  = False
        self.slf_docked    = True
        self.slf_hull      = 100
        self.slf_orders    = None
        self.slf_loadout   = None

        # Powerplay state
        self.pp_power        = None
        self.pp_rank         = None
        self.pp_merits_total = None
        self.pp_cycle        = None   # core.weekly.CycleMerits

        # Ship identity (from Loadout)
        self.ship_name  = None
        self.ship_ident = None

        # Ship hull and shields
        self.ship_hull              = 100
        self.ship_shields           = True
        self.ship_shields_recharging = False

        # Per-module condition (ship_health component, Ship Health window).
        # ship_modules entries: {slot, name_internal, name_display,
        #                        priority, on, health, engineering?}
        #   priority — raw journal value, 0-based (the in-game power panel
        #              labels the same groups one higher)
        #   health   — 0.0–1.0
        # ship_hull_exact keeps hull integrity at full precision; ship_hull
        # above stays the rounded percentage the commander component owns.
        self.ship_modules:          list         = []
        self.ship_hull_exact:       "float|None" = None

        # ── Vehicle / on-foot state ────────────────────────────────────────
        self.vessel_mode:     str  = "ship"
        self.srv_type:        str  = ""   # display name: "Nomad"
        self.srv_type_id:     str  = ""   # journal id: "lander01"
        self.srv_hull:        int  = 100
        self.suit_name:       str  = ""
        self.suit_loadout:    str  = ""
        self.suit_loadout_id: str  = ""   # LoadoutID, for the role kept per loadout
        self.suit_type:       str  = ""   # journal id: "explorationsuit_class3"
        # Status.json LegalState: Clean, IllegalCargo, Speeding, Wanted,
        # Hostile, PassengerWanted, Warrant; "" before it says.
        self.legal_state:     str  = ""
        self.loadout_at = None             # when the last Loadout was written
        self.suit_shields:    bool = True

        # Commander in SLF
        self.cmdr_in_slf = False

        # Live surface position (Status.json, Odyssey) — for on-foot exobiology aids
        self.surface_latitude:  "float | None" = None
        self.surface_longitude: "float | None" = None
        self.surface_heading:   "float | None" = None
        self.surface_altitude:  "float | None" = None
        self.planet_radius:     "float | None" = None   # meters
        self.on_foot:           bool           = False
        self.current_body_name: str            = ""

        # NPC Crew state
        self.crew_name         = None
        self.crew_rank         = None
        self.crew_hire_time    = None
        self.crew_total_paid   = None
        self.crew_paid_complete = False
        # The newest NpcCrewPaidWage bootstrap_crew counted (core/journal.py).
        self.crew_paid_through  = None
        self.crew_known_hires: dict = {}   # name → CrewHire time, for crew changes
        self.crew_active       = False

        # SLF type and stock
        self.slf_type            = None
        self.slf_stock_total     = 0
        self.slf_destroyed_count = 0

        # CAPI raw store and poll timestamps
        self.capi_raw:        dict = {}
        self.capi_last_poll:  dict = {}

        # CAPI-derived fields
        self.capi_ranks:           dict | None = None
        #: The same from the journal's Rank and Progress events (core/ranks.py).
        self.journal_ranks:         dict | None = None
        self.journal_rank_progress: dict | None = None
        self.capi_progress:        dict | None = None
        self.capi_reputation:      dict | None = None
        self.capi_engineer_ranks:  list | None = None
        self.capi_statistics:      dict | None = None
        self.capi_permits:         list | None = None
        self.capi_ship_health:     dict | None = None
        self.capi_ship_value:      dict | None = None
        self.capi_loadout:         dict | None = None
        self.capi_market:          dict | None = None
        self.capi_shipyard:        dict | None = None
        self.capi_community_goals: list | None = None
        self.capi_debt:            float| None = None

        # Community goals signed up for, by CGID (components/community_goals.py)
        self.cg_joined:            dict        = {}

        # Assets (fleet, wallet)
        self.assets_balance:       float| None = None
        # Status.json's balance and when the game wrote it; see core/credit_flows.py
        self.status_balance:       int  | None = None
        self.status_balance_ts:    float = 0.0
        self.assets_total_wealth:  float| None = None
        self.assets_current_ship:  dict | None = None
        self.assets_stored_ships:  list        = []
        self.assets_stored_modules:list        = []
        self.assets_carrier:       dict | None = None
        # A commander may hold a squadron carrier alongside their own fleet
        # carrier, and the two have separate balances, cargo and services.
        # CarrierStats reports both through the same event, distinguished by
        # CarrierType, so they are kept apart here rather than overwriting
        # each other.
        self.assets_squadron_carrier: dict | None = None
        self.assets_squadron_fc_materials: list | None = None
        self.assets_squadron_carrier_hold: dict | None = None
        self.assets_fc_materials:  list        = []

        # At-risk holdings
        self.holdings_bounties:    int         = 0
        self.holdings_bonds:       int         = 0
        self.holdings_trade:       int         = 0
        self.holdings_cartography: int         = 0
        self.holdings_exobiology:  int         = 0

        # Cargo
        self.cargo_capacity:       int         = 0
        self.cargo_items:          dict        = {}
        self.cargo_market_info:    dict        = {}
        self.cargo_mean_prices:    dict        = {}

        # Engineering materials
        self.materials_raw:          dict = {}
        self.materials_manufactured: dict = {}
        self.materials_encoded:      dict = {}
        self.engineering_locker:     dict = {}
        self.engineering_backpack:   dict = {}

        # Navigation
        self.nav_route:              list = []
        self.nav_jet_boost:          float = 0.0   # supercharge held, ×; 0 when none

        # Pilot extended
        self.pilot_minor_reputation: dict | None = None
        self.pilot_reputation:       dict | None = None
        self.pilot_engineer_ranks:   list | None = None

    def sessionstart(self, active_session: SessionData, reset: bool = False):
        if not self.session_start_time or reset:
            self.session_start_time = self.event_time
            if reset or not active_session.kills:
                active_session.reset()
            self.alerted_kill_rate     = None
            self.last_rate_check       = time.monotonic()
            if reset or self.last_periodic_summary is None:
                self.last_periodic_summary = time.monotonic()
            self.last_rate_alert       = None
            global _session_start_iso
            _session_start_iso = (
                self.session_start_time.isoformat()
                if self.session_start_time else None
            )

    def sessionend(self):
        if self.session_start_time:
            self.session_start_time = None

    def reset_missions(self):
        """Clear mission state so a new game session bootstraps cleanly."""
        self.missions                   = False
        self.active_missions            = []
        self.missions_complete          = 0
        self.stack_value                = 0
        self.mission_value_map          = {}
        self.mission_detail_map         = {}
        self.massacre_redirected        = set()
        self.massacre_ledger            = None
        self.all_missions               = {}
        self.failed_missions            = set()
        self.mission_target_faction_map = {}


# ── Session state persistence ─────────────────────────────────────────────────

_session_start_iso: str | None = None


def save_session_state(journal_path: Path, active_session: SessionData,
                       session_start=None) -> None:
    """Write active session counters to STATE_FILE for the next startup.

    ``session_start`` is the clock that actually drives the display — the
    session_stats plugin's.  It used to be omitted and the module-global
    ``_session_start_iso`` written instead, which is only ever populated by a
    previous *load*.  So the saved start was stale or null, and on restart the
    session re-armed from the first LoadGame in the journal: the start of the
    game session rather than the play session.

    Consumed by ``load_session_state`` at startup, which only restores when
    the same journal is still current.
    """
    try:
        start_iso = _session_start_iso
        if session_start is not None:
            try:
                start_iso = session_start.isoformat()
            except AttributeError:
                start_iso = str(session_start) or None
        payload = {
            "journal":             str(journal_path),
            "session_start_time":  start_iso,
            "kills":               active_session.kills,
            "credit_total":        active_session.credit_total,
            "merits":              active_session.merits,
            "faction_tally":       active_session.faction_tally,
            "kill_interval_total": active_session.kill_interval_total,
            "recent_kill_times":   [t.isoformat() for t in active_session.recent_kill_times],
            "inbound_scan_count":  active_session.inbound_scan_count,
            "low_cargo_count":     active_session.low_cargo_count,
        }
        sf = cmdr_data_dir() / "session_state.json"
        sf.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    except Exception:
        pass


def load_session_state(
    journal_path: Path,
    active_session: SessionData,
) -> None:
    """Restore session counters from STATE_FILE if it matches journal_path."""
    global _session_start_iso
    try:
        sf = cmdr_data_dir() / "session_state.json"
        if not sf.exists():
            return
        payload = json.loads(sf.read_text(encoding="utf-8"))
        if payload.get("journal") != str(journal_path):
            return
        active_session.kills               = int(payload.get("kills", 0))
        active_session.credit_total        = int(payload.get("credit_total", 0))
        active_session.merits              = int(payload.get("merits", 0))
        active_session.faction_tally       = dict(payload.get("faction_tally", {}))
        active_session.kill_interval_total = float(payload.get("kill_interval_total", 0))
        active_session.inbound_scan_count  = int(payload.get("inbound_scan_count", 0))
        active_session.low_cargo_count     = int(payload.get("low_cargo_count", 0))
        active_session.recent_kill_times   = [
            datetime.fromisoformat(t)
            for t in payload.get("recent_kill_times", []) if t
        ]
        _session_start_iso = payload.get("session_start_time")
        sf.unlink(missing_ok=True)
    except Exception:
        pass

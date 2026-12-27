"""components/surface_mining.py — Planetary surface mining survey.

The 4.4.1 surface mining feature added no journal events.  What it added was a
new ``SAASignalsFound`` signal type — ``$PlanetaryMiningLocation_Name;``, which
says how many mining location signals a body has — and a set of commodities
that come out of ``MiningRefined`` exactly as ring ore does.  Neither carries
a position.

  body census    A surface scan reports the mining location count for the body
                 before any of them has been visited.  ``components.mining``
                 already recognizes this token and discards it, correctly, so
                 it does not appear in the hotspot table as "Human 3 hotspots".
                 Here it is the thing being counted.

  deposit        A ``MiningRefined`` arriving while the commander is in an SRV
                 with a live latitude is proof of a deposit underneath them.
                 The position comes from the Status.json ring in
                 :mod:`core.surface_survey`, matched on time.

Tab title: Survey
"""

from __future__ import annotations

import threading
import time

from core.plugin_loader import BasePlugin
from core.activity import ActivityProviderMixin
from core import mining_db
from core.mining_db import AMOUNT_LEVELS, DENSITY_LEVELS
from core import surface_survey as survey
from core.surface_survey import (POSITIONS, canonical_commodity,
                                 learn_commodity_name, parse_journal_ts)
from core.sheets_publish import CFG_DEFAULTS as SHEET_DEFAULTS, publisher_from_config
from core.overlay_content import nearest_deposits
from core.proximity import DEFAULT_ENTER_M, ProximityTracker, distances_to
from core import surface_nav as nav
from core import surface_modes as modes
from core import rig_plan
from core import coverage as cov
from core import surface_map
from core import surface_stats as stats

#: A run of refines from one deposit produces hundreds of events — 608 in one
#: real session.  Every one of them resolves to the same row, but resolving it
#: means a distance query per event.  Refines closer together than this against
#: the same resolved deposit are collapsed into a counter and flushed once.
_CONFIRM_INTERVAL_S = 15.0

#: How often the proximity check runs. Matches the Status.json write rate; an
#: SRV at 30 m/s covers 15 m between samples, comfortably inside the 25 m
#: arrival radius, so a deposit cannot be driven past unnoticed.
_PROX_TICK_S = 0.5

#: Older than this and a MiningRefined is history being replayed at startup.
_LIVE_MAX_LAG_S = 120.0

#: Overlay redraw cadence. Status.json is rewritten twice a second and the SRV
#: does about 30 m/s, so half a second is roughly 15 m of lag on a bearing —
#: below what is readable on a compass tape.
_OVERLAY_TICK_S = 0.5

_POSITION_STALE_S = 3.0


def _gravity_g(raw) -> float | None:
    """Journal gravity is in m/s^2 scaled by 10; the game shows g."""
    try:
        return round(float(raw) / 9.80665, 3)
    except (TypeError, ValueError):
        return None


def _ctx_position(ctx):
    """An overlay frame's context as the position a guide reading takes."""
    from types import SimpleNamespace
    return SimpleNamespace(latitude=ctx.latitude, longitude=ctx.longitude,
                           heading=ctx.heading, radius_m=ctx.body_radius,
                           body_name=ctx.body_name or "",
                           altitude=getattr(ctx, "altitude", None))


def _target_row(r: dict, target) -> tuple[str, str]:
    """The guide target as one overlay row."""
    label = f"\u2192 {target.label}"
    state = r.get("state")
    if state == "guiding":
        rel = r.get("relative")
        turn = "" if rel is None else f"  {r['arrow']} {abs(rel):.0f}\u00b0"
        return label, f"{nav.fmt_distance(r['distance_m'])}{turn}"
    if state == "arrived":
        return label, "here"
    if state == "wrong body":
        return label, f"on {target.body_name}"
    return label, f"on {target.body_name}" if target.body_name else "no position"


#: The Nomad's launch and dock events, as the SRVs'.
_VEHICLE_EVENT = {"LaunchVessel": "LaunchSRV", "DockVessel": "DockSRV"}


def taken_text(sv: dict) -> str:
    """Samples taken of a species, or ? when sampling began before EDLD saw it."""
    t = sv.get("taken")
    return "?" if t is None else str(t)

class SurfaceMiningPlugin(BasePlugin, ActivityProviderMixin):
    PLUGIN_NAME        = "surface_mining"
    ACTIVITY_TAB_TITLE = "Survey"
    PLUGIN_DISPLAY     = "Surface Survey"
    PLUGIN_VERSION     = "1.0.0"
    PLUGIN_DESCRIPTION = ("Records planetary surface mining deposits and their "
                          "positions as they are worked.")

    SUBSCRIBED_EVENTS = [
        "SAASignalsFound",   # body census: how many mining locations exist
        "MiningRefined",     # the deposit itself, joined to a position
        "Scan",              # body facts: class, gravity, radius, atmosphere
        "Location",          # body identity on resume
        "FSDJump",           # the system name, which Scan may never supply
        "ApproachBody",
        "LeaveBody",
        "Touchdown",         # where the ship sat down: its pin
        "Liftoff",
        "SupercruiseExit",
        "LaunchSRV",         # into an SRV: the Surface panel's situation
        "LaunchVessel",      # ... the Nomad
        "DockSRV",           # back aboard the ship
        "DockVessel",
        "Disembark",         # out on foot: from the SRV, the parking pin
        "Embark",            # back in the SRV or a ship: the pin goes
        "Died",
        "Resurrect",
        "LoadGame",          # what the game resumed in
        "ScanOrganic",       # an exobiology sample, joined to a position
        "SuitLoadout", "SwitchSuitLoadout",  # on foot: the loadout's own role
        "Bounty", "FactionKillBond", "UnderAttack", "ShieldState", "CommitCrime",  # fights
    ]

    RETURN_PANELS = modes.RETURN_PANELS

    def on_load(self, core) -> None:
        self._core = core
        # Without this the component is not in core.session_providers and
        # get_tab_rows() is never called by either front end.
        core.register_session_provider(self)
        self._lock = threading.RLock()
        self._db = mining_db.get_db(log=self._log)

        # Current body, as far as the journal has said.  Status.json gives a
        # body *name* but no address or id, so the identity has to be carried
        # forward from the last journal event that supplied one.
        self._system_address: int | None = None
        self._system_name = ""
        self._body_id:     int | None = None
        self._body_name    = ""

        # Collapse a run of refines against one deposit.
        self._pending: dict[str, dict] = {}

        # Session counters, reported in the tab and the log.
        self._new_this_session       = 0
        self._confirmed_this_session = 0
        self._replayed_unpositioned  = 0
        self._replay_warned          = False
        self._live_miss_warned       = False
        self._body_mismatch_warned   = False

        # Sheet publishing.  Off unless configured; see core/sheets_publish.py.
        self._publisher   = None
        self._reporter    = ""
        self._include_test = False
        self._batch_size  = 200
        self._last_publish = 0.0
        self._publish_status = "off"
        self._mark_as_test   = False
        self._fetch_enabled  = False
        #: Bodies already fetched this session, so arriving, leaving and
        #: returning does not spend a request each time.
        self._fetched: set[tuple[int, int]] = set()
        self._fetch_status = ""
        try:
            cfg = core.load_setting("SurfaceSurvey",
                                    {**SHEET_DEFAULTS, "GroupRadius": stats.GROUP_RADIUS_M},
                                    warn=False)
            self._publisher     = publisher_from_config(cfg, log=self._log)
            self._reporter      = str(cfg.get("ReporterName", "") or "")
            self._include_test  = bool(cfg.get("IncludeTest", False))
            self._mark_as_test  = bool(cfg.get("MarkFindsAsTest", False))
            self._fetch_enabled = bool(cfg.get("Fetch", True))
            self._reporter      = str(cfg.get("ReporterName", "") or "")
            self._batch_size    = max(1, int(cfg.get("BatchSize", 200) or 200))
            lo, hi = stats.GROUP_RADIUS_RANGE
            self._group_radius  = max(lo, min(hi, float(cfg.get("GroupRadius",
                                                                stats.GROUP_RADIUS_M))))
            if self._publisher:
                self._publish_status = "configured"
        except Exception as exc:
            self._log(f"sheet publishing unavailable: {type(exc).__name__}: {exc}")

        # Overlay.  Off unless configured; the renderer is a child process and
        # is not started until the first frame is due, so a commander who never
        # Overlay ownership moved to components/overlay.py.  This component
        # contributes a panel; it does not own a window.

        # Proximity confirmation.  Driving within a few meters of a recorded
        # deposit is evidence it is still there, which is the one thing about a
        # deposit that goes stale and that nobody will ever update by hand.
        self._prox = None
        self._stop_prox = threading.Event()
        self._confirmed_by_visit = 0
        try:
            self._prox_enabled = bool(cfg.get("AutoConfirm", True))
            self._prox = ProximityTracker(
                enter_m=float(cfg.get("ConfirmMetres", DEFAULT_ENTER_M)))
            # Started unconditionally: the pending-deposit flush runs on this
            # tick too, and it is not optional.
            threading.Thread(target=self._prox_loop, daemon=True,
                             name="edld-survey").start()
        except Exception as exc:
            self._log(f"proximity confirmation unavailable: "
                      f"{type(exc).__name__}: {exc}")

        # What each commodity is called, before anything is matched: the
        # market catalog and the store's own rows both pair the game's
        # symbol with the name a commander sees and types. Then any deposit
        # recorded under a typed name, or twice at one site, is put right.
        self._learn_commodity_names()
        try:
            self._db.repair()
        except Exception as exc:
            self._log(f"survey store repair failed: {type(exc).__name__}: {exc}")

        self._enrich_known_bodies()

        # The Surface map's ground driven, beside the survey store.
        try:
            from core.state import shared_data_dir
            self._covers = cov.CoverageStore(shared_data_dir() / "coverage.db")
        except Exception as exc:
            self._log(f"coverage store unavailable: {type(exc).__name__}: {exc}")

        try:
            counts = self._db.counts()
            self._log(f"survey store ready — {counts['deposits']} deposit(s) "
                      f"across {counts['bodies']} bod(ies), "
                      f"{counts['pending']} unpublished")
        except Exception as exc:
            # The store failing to open must not be silent; the plugin carries
            # on so the rest of the dashboard is unaffected, but every write
            # below will report its own failure.
            self._log(f"survey store unavailable: {type(exc).__name__}: {exc}")

    def _learn_commodity_names(self) -> None:
        learned = 0
        try:
            from core.commodity_ledger import CommodityLedger
            from core.data_migrate import shared_ledger_path
            ledger = CommodityLedger(shared_ledger_path())
            ledger.load()
            for symbol, row in ledger.rows().items():
                learned += learn_commodity_name(symbol, row.get("name_localised", ""))
        except Exception as exc:
            self._log(f"commodity names from the catalog unavailable: "
                      f"{type(exc).__name__}: {exc}")
        try:
            learned += self._db.learn_names()
        except Exception as exc:
            self._log(f"commodity names from the store unavailable: "
                      f"{type(exc).__name__}: {exc}")
        if learned:
            self._log(f"learned {learned} commodity display name(s)")

    def on_unload(self) -> None:
        self._save_cover()
        self._flush_pending(force=True)
        self.publish_now()
        self._stop_prox.set()
        if self._overlay:
            self._overlay.stop()

    # ── logging ───────────────────────────────────────────────────────────────

    def _log(self, message: str) -> None:
        try:
            from core import debug as _debug
            _debug.info(f"[surface_mining] {message}")
        except Exception:
            pass

    # ── event dispatch ────────────────────────────────────────────────────────

    def on_event(self, event: dict, state) -> None:
        name = event.get("event")
        if name == "SAASignalsFound":
            self._on_saa_signals(event)
        elif name == "MiningRefined":
            self._on_refined(event, state)
        elif name == "Scan":
            self._on_scan(event)
        elif name == "Liftoff":
            self._on_liftoff(event)
        elif name in ("Location", "FSDJump", "ApproachBody", "Touchdown",
                      "SupercruiseExit"):
            if name == "Touchdown":
                self._on_touchdown(event, state)
            self._body_mismatch_warned = False
            was = (self._system_address, self._body_id)
            self._track_body(event)
            if name == "ApproachBody" and (self._system_address, self._body_id) != was:
                self._ship_map_off = False
                self.fetch_body()
        elif name in ("LaunchSRV", "DockSRV", "LaunchVessel", "DockVessel", "Disembark",
                      "Embark", "Died", "Resurrect", "LoadGame"):
            self._on_situation_event(_VEHICLE_EVENT.get(name, name), event, state)
        elif name == "ScanOrganic":
            self._on_sample(event, state)
        elif name in ("SuitLoadout", "SwitchSuitLoadout"):
            self._on_loadout(event)
        elif name in ("Bounty", "FactionKillBond", "UnderAttack", "ShieldState", "CommitCrime"):
            self._on_fight_event(name, event, state)
        elif name == "LeaveBody":
            self._clear_pin()
            self._clear_ship_pin()
            self._touch = None
            self._save_cover()
            self._flush_pending(force=True)
            self.publish_now()
            self._body_id, self._body_name = None, ""
            self._ship_map_off = False

    # ── situation, mode, the Surface panel ───────────────────────────────────

    def _post(self, msg) -> None:
        gq = getattr(getattr(self, "_core", None), "gui_queue", None)
        if gq:
            gq.put(msg)

    def situation(self) -> str:
        """What the commander is in: core/surface_modes.py's SITUATIONS."""
        sit = getattr(self, "_situation", None)
        if sit:
            return sit
        st = getattr(getattr(self, "_core", None), "state", None)
        vm = getattr(st, "vessel_mode", "") or ""
        if vm == "srv":
            from data.ships import srv_type_id
            raw = getattr(st, "srv_type_id", "") or srv_type_id(getattr(st, "srv_type", "") or "")
            return modes.srv_situation(raw)
        if vm == "on_foot":
            return "foot"
        return "ship"

    def _outing(self) -> dict:
        """situation → (mode, how it came about) for this outing."""
        out = getattr(self, "_outing_modes", None)
        if out is None:
            out = self._outing_modes = {}
        return out

    def _resolve(self, situation: str, source: str | None = None,
                 source_mode: str | None = None) -> tuple[str, str]:
        """The mode on entering ``situation`` this outing, and how it came about."""
        held = self._outing().get(situation)
        if held is not None:
            return held
        p = self.surface_prefs()
        mode = modes.kept(p, situation, self.loadout() if situation == "foot" else "")
        how = "kept"
        if mode is None and situation == "foot":
            mode = modes.suit_mode(self._suit_type())
            how = "suit"
        if mode is None and source is not None:
            mode = modes.carry(source, source_mode or "", situation)
            how = "carried"
        if mode is None:
            mode, how = p["defaults"].get(situation, "vehicle"), "default"
        return mode, how

    def loadout(self) -> str:
        """The suit loadout worn (its LoadoutID), "" when not known."""
        lid = getattr(self, "_loadout_id", None)
        if lid is None:
            lid = str(getattr(getattr(getattr(self, "_core", None), "state", None),
                              "suit_loadout_id", "") or "")
        return lid

    def _suit_type(self) -> str:
        st = getattr(getattr(self, "_core", None), "state", None)
        return str(getattr(self, "_suit", None) or getattr(st, "suit_type", "") or "")

    def _loadout_name(self) -> str:
        st = getattr(getattr(self, "_core", None), "state", None)
        return str(getattr(self, "_loadout_label", None) or getattr(st, "suit_loadout", "") or "")

    def _on_loadout(self, event: dict) -> None:
        """A loadout worn: on foot, its own role unless one was picked."""
        self._loadout_id = str(event.get("LoadoutID", "") or "")
        self._suit = str(event.get("SuitName", "") or "").lower()
        self._loadout_label = str(event.get("LoadoutName", "") or "")
        if self.situation() == "foot":
            held = self._outing().get("foot")
            if held is None or held[1] != "picked":
                self._outing().pop("foot", None)
                self._outing()["foot"] = self._resolve("foot")
                self._live_changed()

    def _base_mode(self) -> tuple[str, str]:
        sit = self.situation()
        return self._outing().get(sit) or self._resolve(sit)

    def surface_mode(self) -> str:
        """The mode the Surface panel shows: Combat while fighting, else this
        outing's mode for the situation."""
        if self.fighting():
            return "combat"
        return self._base_mode()[0]

    def mode_chosen(self) -> bool:
        """Set for the moment rather than kept: picked by hand, carried in, or a fight."""
        return self.fighting() or self._base_mode()[1] in ("picked", "carried")

    def mode_why(self) -> str:
        """Why the mode is what it is, in a few words."""
        sit = self.situation()
        name = modes.SITUATION_LABEL.get(sit, sit)
        if self.fighting():
            return "for this conflict zone" if self.in_ground_zone() else "while fighting"
        how = self._base_mode()[1]
        if how == "picked":
            return "for this outing"
        if how == "carried":
            came = getattr(self, "_carried_from", {}).get(sit, "")
            if came == "foot":
                return "carried in from on foot"
            return f"carried in from the {modes.SITUATION_LABEL.get(came, came)}" if came else "carried in"
        if sit == "foot":
            if how == "suit":
                from data.ships import suit_display
                return f"the {suit_display(self._suit_type(), None)}'s starting role"
            if how == "kept" and self.loadout() in self.surface_prefs()["loadouts"]:
                return f"the {self._loadout_name() or 'loadout'}'s role"
            return "your role on foot"
        return f"the {name}'s role"

    def set_mode(self, mode: str) -> str:
        if mode not in modes.MODE_LABEL:
            return "no such mode"
        if self.fighting() and mode != "combat":
            self._fight_waived = True
        self._outing()[self.situation()] = (mode, "picked")
        self._live_changed()
        return f"{modes.MODE_LABEL[mode]} for this outing"

    def clear_mode(self) -> None:
        """Back to the situation's own mode."""
        self._outing().pop(self.situation(), None)
        self._outing()[self.situation()] = self._resolve(self.situation())
        self._live_changed()

    def next_mode(self) -> str:
        ids = [m for m, _l in modes.MODES]
        return self.set_mode(ids[(ids.index(self.surface_mode()) + 1) % len(ids)])

    # ── fights: Combat while one lasts ───────────────────────────────────────

    def in_ground_zone(self) -> bool:
        cz = (getattr(getattr(self, "_core", None), "_plugins", None) or {}).get("combat_zones")
        zone = getattr(getattr(cz, "tracker", None), "zone", None)
        return zone is not None and getattr(zone, "kind", "") == "ground"

    def fighting(self) -> bool:
        """Out of the ship, in a ground conflict zone or with a sign of a fight
        in the last FIGHT_QUIET_S, unless a mode was picked by hand during it."""
        if self.situation() == "ship" or getattr(self, "_fight_waived", False):
            return False
        return self._fight_live()

    def _fight_live(self) -> bool:
        if self.in_ground_zone():
            return True
        at = getattr(self, "_fight_at", None)
        return at is not None and time.time() - at < modes.FIGHT_QUIET_S

    def note_fight(self) -> None:
        """A sign of a fight: shot at, shooting, a kill, a weapon in hand."""
        if self.situation() == "ship":
            return
        was = self.fighting()
        self._fight_at = time.time()
        if not was and self.fighting():
            self._fight_changed()

    def _fight_changed(self) -> None:
        self._live_changed()
        roles = (getattr(getattr(self, "_core", None), "_plugins", None) or {}).get("roles")
        if roles is not None and hasattr(roles, "_changed"):
            roles._changed()

    def _on_fight_event(self, name: str, event: dict, state) -> None:
        if getattr(state, "in_preload", False) or self.situation() == "ship":
            return
        if name == "ShieldState":
            if event.get("ShieldsUp") is False and self.situation() == "foot":
                self.note_fight()
        elif name == "UnderAttack":
            if event.get("Target") in (None, "You"):
                self.note_fight()
        elif name == "CommitCrime":
            kind = str(event.get("CrimeType") or "").lower()
            if any(w in kind for w in ("murder", "assault", "damag", "fire")):
                self.note_fight()
        else:
            self.note_fight()

    def tick(self, state) -> None:
        """Status.json's signs of a fight, and Combat handing back once it ends."""
        if getattr(state, "in_preload", False):
            return
        if self.situation() != "ship":
            health = getattr(state, "suit_health", None)
            last = getattr(self, "_last_health", None)
            hurt = (health is not None and last is not None and health < last - 0.005
                    and not getattr(state, "suit_hazard", False))
            self._last_health = health
            if hurt or getattr(state, "suit_armed", False) or getattr(state, "srv_turret", False):
                self.note_fight()
        else:
            self._last_health = None
        live = self._fight_live()
        if not live and (getattr(self, "_fight_at", None) is not None
                         or getattr(self, "_fight_waived", False) or getattr(self, "_fight_was", False)):
            shown = getattr(self, "_fight_was", False) and not getattr(self, "_fight_waived", False)
            self._fight_at = None
            self._fight_waived = False
            if shown:
                self._fight_changed()
        self._fight_was = live

    def _end_fight(self) -> None:
        self._fight_at = None
        self._fight_waived = False
        self._last_health = None

    # ── getting in and out ───────────────────────────────────────────────────

    def _enter(self, situation: str, state, bring_up: bool = True) -> None:
        """The situation changed: boarding the ship ends the outing; anything
        else takes its mode by _resolve, carried from where the commander was;
        deploying an SRV or stepping out on foot may bring up the Surface panel
        (getting back into the SRV does not: the commander is already out there)."""
        was = getattr(self, "_situation", None) or self.situation()
        if situation == "ship":
            self._outing_modes = {}
            self._carried_from = {}
            self._end_fight()
        elif situation not in self._outing():
            if was == "ship":
                roles = (getattr(getattr(self, "_core", None), "_plugins", None) or {}).get("roles")
                fn = getattr(roles, "ship_role", None)
                try:
                    src_mode = fn() if fn is not None else ""
                except Exception:
                    src_mode = ""
            else:
                src_mode = (self._outing().get(was) or self._resolve(was))[0]
            mode, how = self._resolve(situation, was, src_mode)
            self._outing()[situation] = (mode, how)
            if how == "carried":
                self._carried_from = {**getattr(self, "_carried_from", {}), situation: was}
        self._situation = situation
        live = not getattr(state, "in_preload", False)
        if situation == "ship":
            if getattr(self, "_surfaced", False) and live:
                self._post(("panel_switch", ("srv-in", self.surface_prefs()["return"])))
            self._surfaced = False
        elif bring_up and situation != was and live \
                and modes.shows(self.surface_prefs(), situation):
            self._surfaced = True
            self._post(("panel_switch", ("srv-out", "role")))
        self._live_changed()

    def _fresh(self, situation: str) -> None:
        """A new outing in ``situation`` with nothing carried into it."""
        self._outing_modes = {}
        self._carried_from = {}
        self._end_fight()
        self._situation = situation
        if situation != "ship":
            self._outing()[situation] = self._resolve(situation)

    def _on_situation_event(self, name: str, event: dict, state) -> None:
        # Back aboard the ship from the surface: no map in the ship until it is next out of it or at another body.
        if name in ("LaunchSRV", "Disembark"):
            self._ship_map_off = False
        elif name == "DockSRV" or (name == "Embark" and not event.get("SRV") and not event.get("Taxi")
                                   and event.get("OnPlanet", True)):
            self._ship_map_off = True
        if name == "LaunchSRV":
            self._clear_pin()
            self._set_ship_pin(state)
            self._srv_situation = modes.srv_situation(event.get("SRVType")
                                                      or event.get("VesselType") or "")
            self._enter(self._srv_situation, state)
        elif name == "DockSRV":
            self._clear_pin()
            self._clear_ship_pin()
            self._enter("ship", state)
        elif name == "Disembark":
            if not event.get("OnPlanet", True):
                return
            if event.get("Taxi"):
                # A taxi or dropship drop-off: a new outing, nothing carried.
                self._fresh("foot")
                self._live_changed()
                return
            if event.get("SRV"):
                self._set_pin(state)
            else:
                self._set_ship_pin(state)
            self._enter("foot", state)
        elif name == "Embark":
            self._clear_pin()
            if not event.get("SRV"):
                self._clear_ship_pin()
            if event.get("SRV"):
                self._enter(getattr(self, "_srv_situation", None) or "srv", state,
                            bring_up=False)
            else:
                self._enter("ship", state)
        elif name in ("Died", "Resurrect"):
            self._clear_pin()
            self._clear_ship_pin()
            self._fresh("ship")
            self._surfaced = False
        elif name == "LoadGame":
            self._clear_pin()
            self._clear_ship_pin()
            self._touch = None
            raw = str(event.get("Ship", "") or "").lower()
            from data.ships import SRV_TYPE_NAMES
            if raw in SRV_TYPE_NAMES:
                self._srv_situation = modes.srv_situation(raw)
                self._fresh(self._srv_situation)
            elif "suit" in raw:
                self._fresh("foot")
            else:
                self._fresh("ship")

    def surface_prefs(self) -> dict:
        """core/surface_modes.py's settings, as saved for this commander."""
        p = getattr(self, "_surface_prefs", None)
        if p is None:
            raw = {}
            storage = getattr(self, "storage", None)
            if storage is not None:
                try:
                    raw = storage.read_json("panels") or {}
                except Exception:
                    raw = {}
            p = self._surface_prefs = modes.prefs(raw)
        return {"defaults": dict(p["defaults"]), "show": dict(p["show"]),
                "set": list(p["set"]), "loadouts": dict(p.get("loadouts", {})),
                "return": p["return"]}

    def set_surface_prefs(self, defaults: dict | None = None, show: dict | None = None,
                          ret: str | None = None, loadouts: dict | None = None) -> dict:
        """``defaults`` sets each situation's kept mode; "" makes it automatic.
        ``loadouts`` does the same for suit loadouts, by LoadoutID."""
        p = self.surface_prefs()
        for k, v in (loadouts or {}).items():
            if v:
                p["loadouts"][str(k)] = v
            else:
                p["loadouts"].pop(str(k), None)
        chosen = set(p["set"])
        for k, v in (defaults or {}).items():
            if v:
                p["defaults"][k] = v
                chosen.add(k)
            else:
                p["defaults"][k] = modes.DEFAULT_MODES.get(k, "vehicle")
                chosen.discard(k)
        p["set"] = sorted(chosen)
        p["show"].update(show or {})
        if ret is not None:
            p["return"] = ret
        p = self._surface_prefs = modes.prefs(p)
        storage = getattr(self, "storage", None)
        if storage is not None:
            try:
                storage.write_json(p, "panels")
            except Exception as exc:
                self._log(f"Surface settings not saved: {type(exc).__name__}: {exc}")
        self._live_changed()
        return self.surface_prefs()

    # ── the parking pin: where the SRV was left ───────────────────────────────

    def pin(self):
        """The SRV's parking place as a nav.Target, or None."""
        return getattr(self, "_pin", None)

    def _set_pin(self, state) -> None:
        """Stepping out of the SRV: it stays where the last fix in it was."""
        if getattr(state, "in_preload", False):
            return
        fix = None
        for p in reversed(POSITIONS.snapshot()):
            if p.in_srv:
                fix = p
                break
        if fix is None or time.time() - fix.ts > 30.0:
            return
        self._pin = nav.Target("point", "pin", "SRV", fix.latitude, fix.longitude,
                               body_name=fix.body_name,
                               system_address=self._system_address, body_id=self._body_id)

    def _clear_pin(self) -> None:
        if getattr(self, "_pin", None) is not None:
            self._pin = None
            self._live_changed()

    # ── the ship's pin: where it sat down ────────────────────────────────────

    def ship_pin(self):
        """Where the ship was left, as a nav.Target, or None."""
        return getattr(self, "_ship_pin", None)

    def pins(self) -> list:
        """The SRV's and the ship's pins that are set."""
        return [p for p in (self.pin(), self.ship_pin()) if p is not None]

    def _on_touchdown(self, event: dict, state) -> None:
        lat, lon = event.get("Latitude"), event.get("Longitude")
        if lat is None or lon is None or not event.get("OnPlanet", True) or event.get("Taxi"):
            self._touch = None
            return
        self._touch = (float(lat), float(lon), str(event.get("Body", "") or ""),
                       event.get("BodyID"))
        # Called back while the commander is out: it lands somewhere new.
        if not event.get("PlayerControlled", True) and self.situation() != "ship":
            self._set_ship_pin(state)

    def _on_liftoff(self, event: dict) -> None:
        self._touch = None
        if not event.get("PlayerControlled", True):
            self._clear_ship_pin()

    def _set_ship_pin(self, state) -> None:
        """Leaving the landed ship: it stays where it touched down."""
        t = getattr(self, "_touch", None)
        if t is None:
            return
        lat, lon, body, body_id = t
        self._ship_pin = nav.Target("point", "ship", "Ship", lat, lon, body_name=body,
                                    system_address=self._system_address,
                                    body_id=body_id if body_id is not None else self._body_id)
        self._live_changed()

    def _clear_ship_pin(self) -> None:
        if getattr(self, "_ship_pin", None) is not None:
            self._ship_pin = None
            self._live_changed()

    # ── exobiology samples: where each was taken ─────────────────────────────

    def _on_sample(self, event: dict, state) -> None:
        """Log is the first sample and each Sample the next; Analyse, a few
        seconds after the third, only completes them. Each sample keeps the
        position it was taken at, for spacing the next."""
        if getattr(state, "in_preload", False):
            return
        kind = event.get("ScanType", "")
        if kind not in ("Log", "Sample", "Analyse"):
            return
        pos = self._live_position()
        key = (event.get("SystemAddress"), event.get("Body"), event.get("Species", ""))
        cur = getattr(self, "_samples", None)
        fresh = kind == "Log" or cur is None or cur["key"] != key
        if fresh:
            from core.exobio_data import clonal_distance
            cur = self._samples = {
                "key": key,
                "species": (event.get("Species_Localised") or event.get("Species", "")),
                "genus": event.get("Genus_Localised") or event.get("Genus", ""),
                # By the genus's own name: the journal's species keys spell
                # some genera differently ("Bacterial", "Shrubs").
                "distance": clonal_distance(event.get("Genus_Localised")
                                            or event.get("Species_Localised")
                                            or event.get("Species", "")),
                "at": [], "stage": 0, "taken": 0}
        if kind == "Analyse":
            cur["taken"] = 3
        elif kind == "Log":
            cur["taken"] = 1
        elif fresh or cur["taken"] is None:
            # A Sample with no Log seen: the second or the third, unknown which.
            cur["taken"] = None
        else:
            cur["taken"] = min(3, cur["taken"] + 1)
        cur["stage"] = 3 if kind == "Analyse" else (cur["taken"] or 2)
        if kind != "Analyse" and pos is not None:
            cur["at"].append((pos.latitude, pos.longitude))
        self._live_changed()

    def samples(self) -> dict | None:
        """The species being sampled: species, genus, distance (m), at
        [(lat, lon)], taken (samples, 1-3, None when unknown), stage 1-3."""
        return getattr(self, "_samples", None)

    def sample_view(self, pos=None) -> dict | None:
        s = self.samples()
        if s is None:
            return None
        out = dict(s)
        out["nearest_m"] = None
        out["clear"] = None
        if pos is not None and s["at"]:
            from core.geo import surface_distance
            r = pos.radius_m or (self._db.body_radius(self._system_address, self._body_id)
                                 if self._body_id is not None else None)
            if r:
                d = min(surface_distance(pos.latitude, pos.longitude, a, o, r)
                        for a, o in s["at"])
                out["nearest_m"] = d
                out["clear"] = d >= s["distance"]
        return out

    def clear_samples(self) -> str:
        self._samples = None
        self._live_changed()
        return "samples cleared"

    # ── publishing ────────────────────────────────────────────────────────────

    def publish_now(self) -> str:
        """Send everything pending to the configured sheet. Returns a summary.

        Called when the commander leaves a body.
        """
        if not self._publisher:
            return "off"
        self._remove_merged_from_sheet()
        try:
            pending = self._db.unpublished(limit=self._batch_size,
                                           include_test=self._include_test)
        except Exception as exc:
            self._publish_status = f"store error: {exc}"
            self._log(f"cannot read pending deposits: {type(exc).__name__}: {exc}")
            return self._publish_status
        if not pending:
            self._publish_status = "nothing pending"
            return self._publish_status

        result = self._publisher.publish(pending, reporter=self._reporter)
        if result.ok and result.sent_ids:
            marked = self._db.mark_published(result.sent_ids)
            if marked != len(result.sent_ids):
                # Rows went to the sheet but the local store did not record it,
                # so the next flush would send them again. Harmless on the far
                # side — the script updates rather than duplicates — but it is
                # not silent.
                self._log(f"published {len(result.sent_ids)} row(s) but marked "
                          f"only {marked} locally; they will be re-sent")
        self._last_publish = time.time()
        self._publish_status = result.summary()
        return self._publish_status

    def _remove_merged_from_sheet(self) -> None:
        """Delete from the sheet the rows that were merged away here."""
        try:
            ids = self._db.pending_sheet_removals()
        except Exception as exc:
            self._log(f"cannot read merged deposits: {type(exc).__name__}: {exc}")
            return
        for dep_id in ids:
            result = self._publisher.delete(dep_id)
            if result.ok:
                self._db.mark_removed_from_sheet(dep_id)
                self._log(f"removed merged duplicate {dep_id} from the sheet")
            else:
                self._log(f"could not remove merged duplicate {dep_id} from the "
                          f"sheet: {result.error}; will retry")
                return

    # ── body identity ─────────────────────────────────────────────────────────

    def _track_body(self, event: dict) -> None:
        sa = event.get("SystemAddress")
        if sa is not None:
            self._system_address = int(sa)
        sysname = event.get("StarSystem") or event.get("SystemName")
        if sysname:
            self._system_name = str(sysname)
        bid = event.get("BodyID")
        if bid is not None:
            self._body_id = int(bid)
        bname = event.get("Body") or event.get("BodyName")
        if bname:
            self._body_name = str(bname)

    def _on_scan(self, event: dict) -> None:
        """Record the body facts the survey needs — chiefly the radius, which
        every distance comparison depends on."""
        sa, bid = event.get("SystemAddress"), event.get("BodyID")
        if sa is None or bid is None:
            return
        if not event.get("PlanetClass") and event.get("Radius") is None:
            return  # a star, or a scan too thin to be worth a row
        try:
            self._db.upsert_body(
                int(sa), int(bid),
                system_name  = event.get("StarSystem", "") or "",
                body_name    = event.get("BodyName", "") or "",
                planet_class = event.get("PlanetClass", "") or "",
                gravity      = _gravity_g(event.get("SurfaceGravity")),
                radius_m     = event.get("Radius"),
                atmosphere   = event.get("Atmosphere", "") or "",
                volcanism    = event.get("Volcanism", "") or "",
                surface_temp = event.get("SurfaceTemperature"),
            )
        except Exception as exc:
            self._log(f"body upsert failed for {event.get('BodyName','?')}: "
                      f"{type(exc).__name__}: {exc}")

    def _enrich_body(self, system_address: int, body_id: int) -> None:
        """Fill blank body columns from ``bodies_db.planet_facts``; set values are kept."""
        try:
            from core.bodies_db import get_db as _get_bodies
        except Exception:
            return
        try:
            facts = _get_bodies().planet_facts(system_address, body_id)
        except Exception as exc:
            self._log(f"body catalog lookup failed: {type(exc).__name__}: {exc}")
            return
        if not facts:
            return

        have = self._db.body(system_address, body_id) or {}
        fields = {key: value for key, value in facts.items()
                  if value is not None and have.get(key) in ("", None)}
        if fields:
            try:
                self._db.upsert_body(system_address, body_id, **fields)
                self._log(f"filled {', '.join(sorted(fields))} for body "
                          f"{body_id} from the body catalog")
            except Exception as exc:
                self._log(f"body enrichment failed: {type(exc).__name__}: {exc}")

    def _enrich_known_bodies(self) -> None:
        """Run _enrich_body for every deposit body missing gravity or a system name."""
        try:
            todo = {(d["system_address"], d["body_id"])
                    for d in self._db.all_deposits()
                    if d.get("gravity") in (None, "") or not d.get("system_name")}
        except Exception as exc:
            self._log(f"body backfill unavailable: {type(exc).__name__}: {exc}")
            return
        for sa, bid in sorted(todo):
            self._enrich_body(sa, bid)

    # ── body census ───────────────────────────────────────────────────────────

    def _on_saa_signals(self, event: dict) -> None:
        sa, bid = event.get("SystemAddress"), event.get("BodyID")
        if sa is None or bid is None:
            return
        count = 0
        hotspots = []
        for sig in event.get("Signals", []) or []:
            raw = str(sig.get("Type", "") or "")
            low = raw.lower()
            if low.startswith("$planetarymininglocation"):
                count = int(sig.get("Count", 0) or 0)
            elif not low.startswith("$saa_signaltype_"):
                # Bare commodity names on a surface scan are ring hotspots; the
                # survey keeps them as context for the body, not as deposits.
                nm = sig.get("Type_Localised") or raw
                hotspots.append(f"{nm}:{sig.get('Count', 0)}")
        if count <= 0 and not hotspots:
            return
        scanned = str(event.get("BodyName", "") or "")
        self.fetch_body(int(sa), int(bid))
        try:
            self._db.upsert_body(int(sa), int(bid),
                                 system_name=self._system_name or None,
                                 body_name=scanned or None)
            if count > 0:
                self._db.record_survey(int(sa), int(bid), count,
                                       ",".join(sorted(hotspots)))
                self._log(f"{scanned or bid}: "
                          f"{count} mining location signal(s)")
        except Exception as exc:
            self._log(f"survey record failed for {scanned or bid}: "
                      f"{type(exc).__name__}: {exc}")

    # ── deposits ──────────────────────────────────────────────────────────────

    def _on_refined(self, event: dict, state) -> None:
        ts  = parse_journal_ts(event.get("timestamp", ""))
        pos = POSITIONS.at(ts) if ts is not None else None
        matched = "window"

        if pos is None and ts is not None and (time.time() - ts) < _LIVE_MAX_LAG_S:
            # The journal is buffered: the game writes lines in batches, and
            # the gap between a refine happening and EDLD reading the line
            # routinely exceeds the two-second match window.
            latest = POSITIONS.latest()
            if latest is not None and (time.time() - latest.ts) <= _POSITION_STALE_S:
                pos, matched = latest, "latest"

        if not survey.is_surface_refine(pos):
            # Either a ring refine (no latitude at all, the common case) or a
            # replayed one from a journal read at startup, where there is no
            # Status.json to join against.  The first is not interesting here;
            # the second is counted so the gap is visible.
            if ts is not None and (time.time() - ts) > _LIVE_MAX_LAG_S:
                self._replayed_unpositioned += 1
                if not self._replay_warned:
                    self._replay_warned = True
                    self._log("replayed MiningRefined events carry no position "
                              "and are not being recorded as deposits")
            elif not self._live_miss_warned:
                # A live refine that could not be placed is a defect, not
                # housekeeping. Saying so once beats the silence that hid this.
                self._live_miss_warned = True
                age = "unknown" if ts is None else f"{time.time() - ts:.1f}s old"
                self._log(f"live MiningRefined could not be placed ({age}); "
                          f"position={'none' if pos is None else 'not in SRV'} "
                          f"— deposits are not being recorded")
            return

        if pos.body_name and self._body_name \
                and pos.body_name != self._body_name:
            # Status.json names the body underneath the commander.
            if not self._body_mismatch_warned:
                self._body_mismatch_warned = True
                self._log(f"tracked body is {self._body_name!r} but the game "
                          f"says {pos.body_name!r}; not recording until they "
                          f"agree")
            return

        if self._system_address is None or self._body_id is None:
            # Status.json has a body name but no address or id, and no journal
            # event this session has supplied one.  Recording a deposit with no
            # body to hang it off would produce a row nothing could find again.
            self._log("surface refine seen before any body identity — "
                      "not recorded")
            return

        # Every refine names its commodity both ways; learned before the
        # symbol is used, so a name typed into the form later resolves to it.
        learn_commodity_name(event.get("Type", ""), event.get("Type_Localised", ""))
        commodity = canonical_commodity(event.get("Type", ""))
        if not commodity:
            return

        with self._lock:
            key = f"{self._system_address}:{self._body_id}:{commodity}"
            pending = self._pending.get(key)
            now = time.time()
            if pending is None:
                self._pending[key] = {
                    "system_address": self._system_address,
                    "body_id":        self._body_id,
                    "commodity":      commodity,
                    "display":        event.get("Type_Localised", "") or "",
                    "lat":            pos.latitude,
                    "lon":            pos.longitude,
                    "radius_m":       pos.radius_m,
                    "count":          1,
                    "first":          now,
                    "last":           now,
                }
            else:
                pending["count"] += 1
                pending["last"]   = now
                # Track the position too: a rig run drifts a little and the
                # first sample is no more authoritative than the last.
                pending["lat"] = pos.latitude
                pending["lon"] = pos.longitude
        self._flush_pending()

    def _flush_pending(self, force: bool = False) -> None:
        now = time.time()
        with self._lock:
            ready = [k for k, p in self._pending.items()
                     if force or (now - p["first"]) >= _CONFIRM_INTERVAL_S]
            batch = [self._pending.pop(k) for k in ready]
        for p in batch:
            try:
                self._db.upsert_body(p["system_address"], p["body_id"],
                                     system_name=self._system_name or None,
                                     body_name=self._body_name or None,
                                     radius_m=p["radius_m"] or None)
                self._enrich_body(p["system_address"], p["body_id"])
                dep_id, created = self._db.record_deposit(
                    p["system_address"], p["body_id"], p["commodity"],
                    p["lat"], p["lon"],
                    commodity_display = p["display"],
                    reported_by       = self._reporter,
                    is_test           = self._mark_as_test,
                    refined           = int(p["count"]),
                )
                self._db.record_refines(dep_id, int(p["count"]))
                if created:
                    self._new_this_session += 1
                    self._log(f"new deposit {dep_id} — {p['display'] or p['commodity']} "
                              f"at {p['lat']:.5f}, {p['lon']:.5f}")
                else:
                    self._confirmed_this_session += 1
            except Exception as exc:
                self._log(f"deposit write failed for {p['commodity']}: "
                          f"{type(exc).__name__}: {exc}")

    # ── overlay ───────────────────────────────────────────────────────────────


            return []

    # ── recording what a deposit is actually like ─────────────────────────────

    def record_here(self, commodity: str = "", *, amount: str = "",
                    density: str = "") -> str:
        """Record the deposit the commander is parked on.

        Automatic capture creates a deposit from a MiningRefined, which is the
        only event the game emits that implies one.

        Creates if there is nothing recorded nearby, annotates if there is.
        """
        pos = POSITIONS.latest()
        if pos is None or (time.time() - pos.ts) > _POSITION_STALE_S:
            return "no live position — is the game running?"
        if self._system_address is None or self._body_id is None:
            return "no body identified yet"
        if amount and amount not in AMOUNT_LEVELS:
            return f"amount must be one of {', '.join(AMOUNT_LEVELS)}"
        if density and density not in DENSITY_LEVELS:
            return f"density must be one of {', '.join(DENSITY_LEVELS)}"

        radius = pos.radius_m or self._db.body_radius(self._system_address,
                                                      self._body_id)
        try:
            near = self._db.nearest_deposit(
                self._system_address, self._body_id,
                pos.latitude, pos.longitude, radius)
            if near is not None:
                changed = self._db.annotate_deposit(
                    near["deposit_id"], amount=amount, density_observed=density)
                name = near.get("commodity_display") or near.get("commodity", "")
                return (f"updated {name}" if changed
                        else f"{name} already recorded here")

            commodity = (commodity or "").strip()
            if not commodity:
                return "nothing recorded here — name the commodity to add it"
            self._db.upsert_body(self._system_address, self._body_id,
                                 system_name=self._system_name or None,
                                 body_name=self._body_name or None,
                                 radius_m=radius or None)
            self._enrich_body(self._system_address, self._body_id)
            dep_id, created = self._db.record_deposit(
                self._system_address, self._body_id,
                canonical_commodity(commodity), pos.latitude, pos.longitude,
                commodity_display=commodity, density_observed=density,
                amount=amount, reported_by=self._reporter,
                is_test=self._mark_as_test)
            self._new_this_session += int(created)
            # The deposit id is enough to find it; positions stay out of the log.
            self._log(f"recorded {commodity} as {dep_id}")
            return f"recorded {commodity}"
        except Exception as exc:
            msg = f"could not record: {type(exc).__name__}: {exc}"
            self._log(msg)
            return msg

    def mark_here(self, *, amount: str = "", density: str = "",
                  rigs: int | None = None) -> str:
        """Record a judgment about the deposit the commander is standing on.

        Automatic capture gets the position, the commodity and the fact that a
        deposit exists.
        """
        pos = POSITIONS.latest()
        if pos is None or (time.time() - pos.ts) > _POSITION_STALE_S:
            return "no live position — is the game running?"
        if self._system_address is None or self._body_id is None:
            return "no body identified yet"
        if amount and amount not in AMOUNT_LEVELS:
            return f"amount must be one of {', '.join(AMOUNT_LEVELS)}"
        if density and density not in DENSITY_LEVELS:
            return f"density must be one of {', '.join(DENSITY_LEVELS)}"

        radius = pos.radius_m or self._db.body_radius(self._system_address,
                                                      self._body_id)
        try:
            near = self._db.nearest_deposit(
                self._system_address, self._body_id,
                pos.latitude, pos.longitude, radius)
            if near is None:
                return "no recorded deposit within range of this position"
            changed = self._db.annotate_deposit(
                near["deposit_id"], amount=amount, density_observed=density,
                rigs=rigs)
        except Exception as exc:
            msg = f"could not update the deposit: {type(exc).__name__}: {exc}"
            self._log(msg)
            return msg

        if not changed:
            return "nothing to change"
        name = near.get("commodity_display") or near.get("commodity", "")
        note = ", ".join(x for x in (amount, density) if x)
        self._log(f"marked {near['deposit_id']} ({name}) as {note}")
        return f"{name}: {note}"

    def form_for_here(self) -> tuple[dict, str]:
        """Form contents for the deposit underfoot, and a heading.

        Returns blanks and an "add" heading when there is nothing recorded
        here, the stored values and an "edit" heading when there is.
        """
        from core.deposit_form import prefill

        # A refine queues its deposit and does not write it until the confirm
        # interval has passed, so pressing Ctrl+D moments after mining the
        # first unit would have offered to add a deposit that was already on
        # its way in. Flushing first makes the window describe what is actually
        # there.
        self._flush_pending(force=True)

        pos = POSITIONS.latest()
        if pos is None or (time.time() - pos.ts) > _POSITION_STALE_S:
            return prefill(None), "No live position — is the game running?"
        if self._system_address is None or self._body_id is None:
            return prefill(None), "No body identified yet"

        radius = pos.radius_m or self._db.body_radius(self._system_address,
                                                      self._body_id)
        try:
            near = self._db.nearest_deposit(self._system_address, self._body_id,
                                            pos.latitude, pos.longitude, radius)
        except Exception as exc:
            return prefill(None), f"Could not read the store: {exc}"

        if near is None:
            return prefill(None), (f"New deposit at {pos.latitude:.5f}, "
                                   f"{pos.longitude:.5f}")
        name = near.get("commodity_display") or near.get("commodity", "")
        try:
            history = self._db.depletion_history(near["deposit_id"])
        except Exception:
            history = []
        record = dict(near)
        if history:
            record["depleted_on"] = history[-1]["noted_at"]
        return prefill(record), f"Editing {name} ({near['deposit_id']})"

    def submit_form(self, raw: dict) -> str:
        """Apply a filled-in form to the deposit underfoot, adding if absent.
        """
        from core.deposit_form import clean, describe

        pos = POSITIONS.latest()
        if pos is None or (time.time() - pos.ts) > _POSITION_STALE_S:
            return "no live position — is the game running?"
        if self._system_address is None or self._body_id is None:
            return "no body identified yet"

        radius = pos.radius_m or self._db.body_radius(self._system_address,
                                                      self._body_id)
        try:
            near = self._db.nearest_deposit(self._system_address, self._body_id,
                                            pos.latitude, pos.longitude, radius)
        except Exception as exc:
            return f"could not read the store: {type(exc).__name__}: {exc}"

        cleaned = clean(raw, require_commodity=near is None)
        if cleaned.errors:
            return describe(cleaned.errors)
        values = dict(cleaned.values)

        try:
            if near is None:
                self._db.upsert_body(self._system_address, self._body_id,
                                     system_name=self._system_name or None,
                                     body_name=self._body_name or None,
                                     radius_m=radius or None)
                self._enrich_body(self._system_address, self._body_id)
                dep_id, _created = self._db.record_deposit(
                    self._system_address, self._body_id,
                    values.pop("commodity"), pos.latitude, pos.longitude,
                    commodity_display=values.pop("commodity_display", ""),
                    reported_by=self._reporter,
                    is_test=bool(values.pop("is_test", self._mark_as_test)))
                self._new_this_session += 1
                verb = "recorded"
            else:
                dep_id = near["deposit_id"]
                # A commodity cannot be corrected in place: it is part of the
                # deposit's identity, and changing it would leave the id
                # pointing at something else on every sheet that has it.
                values.pop("commodity", None)
                values.pop("commodity_display", None)
                verb = "updated"
            if values:
                self._db.annotate_deposit(dep_id, **values)
        except Exception as exc:
            msg = f"could not save: {type(exc).__name__}: {exc}"
            self._log(msg)
            return msg

        self._log(f"{verb} {dep_id} from the deposit form")
        return f"{verb} {dep_id}"

    # ── Any deposit, by id (Mining → Surface Sites) ─────────────────────────────

    def deposit_records(self) -> list[dict]:
        """mining_db.all_deposits(); [] when the store cannot be read."""
        try:
            return self._db.all_deposits()
        except Exception as exc:
            self._log(f"could not list deposits: {type(exc).__name__}: {exc}")
            return []

    def form_for(self, dep_id: str) -> tuple[dict, str]:
        """Form contents and heading for deposit ``dep_id``."""
        from core.deposit_form import prefill
        rec = self._db.deposit(dep_id)
        if rec is None:
            return prefill(None), f"{dep_id} is not in the store"
        name = rec.get("commodity_display") or rec.get("commodity", "")
        where = rec.get("body_name") or rec.get("system_name") or ""
        return prefill(rec), f"Editing {name}, {where} ({dep_id})"

    def submit_form_for(self, dep_id: str, raw: dict) -> str:
        """submit_form() for deposit ``dep_id``. Commodity is not editable."""
        from core.deposit_form import clean, describe
        if self._db.deposit(dep_id) is None:
            return f"{dep_id} is not in the store"
        raw = {k: v for k, v in raw.items() if k != "commodity"}
        cleaned = clean(raw)
        if cleaned.errors:
            return describe(cleaned.errors)
        values = {k: v for k, v in cleaned.values.items()
                  if k not in ("commodity", "commodity_display")}
        if not values:
            return "nothing to change"
        try:
            changed = self._db.annotate_deposit(dep_id, **values)
        except Exception as exc:
            msg = f"could not save: {type(exc).__name__}: {exc}"
            self._log(msg)
            return msg
        if not changed:
            return "nothing to change"
        self._log(f"updated {dep_id} from the Surface Sites table")
        gq = getattr(self._core, "gui_queue", None)
        if gq:
            gq.put(("plugin_refresh", "surface_mining"))
        return f"updated {dep_id}"

    def delete_here(self) -> str:
        """Remove the deposit underfoot, locally and from the shared sheet."""
        pos = POSITIONS.latest()
        if pos is None or (time.time() - pos.ts) > _POSITION_STALE_S:
            return "no live position — is the game running?"
        if self._system_address is None or self._body_id is None:
            return "no body identified yet"

        radius = pos.radius_m or self._db.body_radius(self._system_address,
                                                      self._body_id)
        try:
            near = self._db.nearest_deposit(self._system_address, self._body_id,
                                            pos.latitude, pos.longitude, radius)
        except Exception as exc:
            return f"could not read the store: {type(exc).__name__}: {exc}"
        if near is None:
            return "no recorded deposit within range of this position"

        dep_id = near["deposit_id"]
        name = near.get("commodity_display") or near.get("commodity", "")
        shared = ""
        if self._publisher and near.get("published_at"):
            # Only rows that actually reached the sheet are worth a request,
            # and a failure there must not stop the local removal — otherwise a
            # bad row survives on the machine that knows it is bad.
            result = self._publisher.delete(dep_id)
            shared = (" and from the sheet" if result.ok
                      else f" (sheet not updated — {result.error})")

        if not self._db.delete_deposit(dep_id):
            return f"{name} was already gone"
        self._log(f"deleted {dep_id} ({name}){shared}")
        return f"deleted {name}{shared}"

    def flag_here(self, is_test: bool) -> str:
        """Mark the deposit underfoot as test data, or clear the mark."""
        pos = POSITIONS.latest()
        if pos is None or (time.time() - pos.ts) > _POSITION_STALE_S:
            return "no live position — is the game running?"
        if self._system_address is None or self._body_id is None:
            return "no body identified yet"
        radius = pos.radius_m or self._db.body_radius(self._system_address,
                                                      self._body_id)
        try:
            near = self._db.nearest_deposit(self._system_address, self._body_id,
                                            pos.latitude, pos.longitude, radius)
            if near is None:
                return "no recorded deposit within range of this position"
            changed = self._db.annotate_deposit(near["deposit_id"],
                                                is_test=is_test)
        except Exception as exc:
            return f"could not flag: {type(exc).__name__}: {exc}"
        name = near.get("commodity_display") or near.get("commodity", "")
        if not changed:
            return f"{name} was already {'test' if is_test else 'live'} data"
        return f"{name} marked as {'test' if is_test else 'live'} data"

    def mark_depleted_here(self) -> str:
        """Stamp today as the day the deposit underfoot was worked out."""
        pos = POSITIONS.latest()
        if pos is None or (time.time() - pos.ts) > _POSITION_STALE_S:
            return "no live position — is the game running?"
        if self._system_address is None or self._body_id is None:
            return "no body identified yet"
        radius = pos.radius_m or self._db.body_radius(self._system_address,
                                                      self._body_id)
        try:
            near = self._db.nearest_deposit(
                self._system_address, self._body_id,
                pos.latitude, pos.longitude, radius)
            if near is None:
                return "no recorded deposit within range of this position"
            self._db.mark_depleted(near["deposit_id"])
        except Exception as exc:
            msg = f"could not mark the deposit: {type(exc).__name__}: {exc}"
            self._log(msg)
            return msg
        name = near.get("commodity_display") or near.get("commodity", "")
        today = time.strftime("%Y-%m-%d", time.gmtime())
        self._log(f"marked {near['deposit_id']} ({name}) worked out {today}")
        return f"{name}: depleted {today}"

    # ── overlay ───────────────────────────────────────────────────────────────

    OVERLAY_PANELS = ("survey_compass", "rig_guide", "survey_map", "sample_guide")

    def _compass_limit(self) -> int:
        """How many deposits the compass lists: ``[Overlay] MaxTargets``, 1–9."""
        try:
            from core.overlay import CFG_DEFAULTS as _OV
            n = int(self._core.load_setting(
                "Overlay", {"MaxTargets": _OV["MaxTargets"]}, warn=False)["MaxTargets"])
        except Exception:
            n = 4
        return max(1, min(9, n))

    def overlay_panel(self, panel_id: str, ctx):
        """The guide target first, then bearings to deposits on this body.

        Shown wherever Status.json carries a latitude — orbital cruise, low
        flight, the SRV and on foot — so one panel serves the whole approach.
        """
        if panel_id == "rig_guide":
            return self._rig_panel(ctx)
        if panel_id == "survey_map":
            return self._map_panel(ctx)
        if panel_id == "sample_guide":
            return self._sample_panel(ctx)
        if panel_id != "survey_compass":
            return None
        from core.overlay_panels import Panel
        target = self.guide_target()
        rows: list[tuple[str, str]] = []
        live = (ctx.has_latlong and ctx.latitude is not None
                and ctx.longitude is not None and bool(ctx.body_radius))
        if live:
            for pin in self.pins():
                rows.append(_target_row(nav.reading(_ctx_position(ctx), pin), pin))
        if target is not None:
            r = nav.reading(_ctx_position(ctx) if live else None, target)
            rows.append(_target_row(r, target))
        if not live or self._system_address is None or self._body_id is None:
            return Panel(id="survey_compass", title="GUIDE", rows=rows) if rows else None
        try:
            deposits = self._db.deposits_on(self._system_address, self._body_id)
        except Exception as exc:
            self._log(f"overlay panel could not read deposits: "
                      f"{type(exc).__name__}: {exc}")
            deposits = []
        # A worked-out site is not somewhere to drive to. It comes back on
        # its own once the refill time is known and has passed.
        deposits = [d for d in deposits
                    if not mining_db.is_depleted(d.get("depleted_on") or "")
                    and (target is None or d.get("deposit_id") != target.key)]
        near = nearest_deposits(ctx.latitude, ctx.longitude,
                                float(ctx.body_radius), deposits,
                                limit=self._compass_limit())
        for dep in near:
            name = dep.get("commodity_display") or dep.get("commodity", "")
            d = dep["distance_m"]
            dist = f"{d:.0f}m" if d < 1000 else f"{d / 1000:.1f}km"
            cue = nav.arrow(nav.relative(dep["bearing"], ctx.heading))
            rows.append((name, f"{dist}  {dep['bearing']:.0f}\u00b0"
                               + (f" {cue}" if cue else "")))
        if not rows:
            return None
        return Panel(id="survey_compass",
                     title="GUIDE" if target is not None else "DEPOSITS", rows=rows)

    #: Below this the ship is low enough that the map is worth showing.
    _MAP_SHIP_ALTITUDE_M = 2000.0

    def _map_panel(self, ctx):
        """The map, in the SRV, and in the ship low over ground already mapped."""
        if not ctx.has_latlong or ctx.latitude is None:
            return None
        pos = self._live_position()
        if pos is None:
            return None
        on_foot = self.situation() == "foot"
        if on_foot and not self.pins():
            return None
        if not pos.in_srv and not on_foot:
            if getattr(self, "_ship_map_off", False):
                return None
            alt = getattr(pos, "altitude", None)
            if alt is None or alt > self._MAP_SHIP_ALTITUDE_M or \
                    self._cover_for(pos, create=False) is None:
                return None
        sc = self.map_scene(pos)
        if sc is None:
            return None
        from core.overlay_panels import Panel
        try:
            from core.overlay import CFG_DEFAULTS as _OV
            size = int(self._core.load_setting(
                "Overlay", {"MapSize": _OV.get("MapSize", 240)}, warn=False)["MapSize"])
        except Exception:
            size = 240
        return Panel(id="survey_map", title="MAP", scene=sc,
                     scene_px=max(120, min(640, size)))

    def _sample_panel(self, ctx):
        """The species being sampled and the spacing to the samples taken."""
        sv = self.sample_view(self._live_position())
        if sv is None or not ctx.has_latlong:
            return None
        from core.overlay_panels import Panel
        rows = [("SAMPLES", f"{taken_text(sv)} of 3  {sv['species']}")]
        if sv["stage"] < 3 and sv["nearest_m"] is not None:
            rows.append(("SPACING", f"{sv['nearest_m']:.0f} m of {sv['distance']}  "
                                    + ("clear" if sv["clear"] else "too close")))
        return Panel(id="sample_guide", title="EXOBIOLOGY", rows=rows)

    def _rig_panel(self, ctx):
        """The rig being placed and the spacing to those down, in the SRV."""
        if not ctx.in_srv:
            return None
        from core.overlay_panels import Panel
        pos = _ctx_position(ctx) if ctx.latitude is not None else None
        if pos is not None:
            pos.in_srv = True
        v = self.rig_view(pos)
        rows: list[tuple[str, str]] = []
        if v["state"] == "tracing":
            rows.append(("LAP", f"{v['perimeter_m']:.0f} m  {v['gap_m']:.0f} m to start"))
        _, run = self._rig_state()
        t = self.guide_target()
        if run is not None and run.current() is not None and t is not None \
                and t.key.startswith("rig:") and pos is not None:
            r = nav.reading(pos, t)
            rows.append(_target_row(r, t))
        if v["nearest_m"] is not None:
            rows.append(("SPACING", f"{v['nearest_m']:.0f} m  {v['spacing']}"))
        if v["state"] == "done":
            rows.append(("RIGS", f"{v['placed']} placed"))
        return Panel(id="rig_guide", title="RIGS", rows=rows) if rows else None

    # ── guide ─────────────────────────────────────────────────────────────────

    def guide_target(self):
        """The place being guided to, or None."""
        return getattr(self, "_target", None)

    def set_target(self, dep_id: str) -> str:
        """Guide to deposit ``dep_id``, wherever it is."""
        try:
            rec = self._db.deposit(dep_id)
        except Exception as exc:
            return f"could not read the store: {type(exc).__name__}: {exc}"
        if rec is None:
            return f"{dep_id} is not in the store"
        name = rec.get("commodity_display") or rec.get("commodity", "")
        body = rec.get("body_name") or ""
        self._target = nav.Target(
            "deposit", dep_id, name, float(rec["latitude"]), float(rec["longitude"]),
            body_name=body, system_address=rec.get("system_address"),
            body_id=rec.get("body_id"))
        self._live_changed()
        return f"guiding to {name}" + (f" on {body}" if body else "")

    def set_point_target(self, key: str, label: str, latitude: float,
                         longitude: float) -> None:
        """Guide to a point on the current body (a planned rig, say)."""
        self._target = nav.Target("point", key, label, float(latitude), float(longitude),
                                  body_name=self._body_name or "",
                                  system_address=self._system_address,
                                  body_id=self._body_id)
        self._live_changed()

    def clear_target(self) -> str:
        if self.guide_target() is None:
            return "no target set"
        self._target = None
        self._live_changed()
        return "guide cleared"

    def _guide_candidates(self) -> list[dict]:
        """Deposits on the current body still worth driving to, nearest first
        when there is a position, by commodity otherwise."""
        if self._system_address is None or self._body_id is None:
            return []
        try:
            deps = self._db.deposits_on(self._system_address, self._body_id)
        except Exception:
            return []
        deps = [d for d in deps if not mining_db.is_depleted(d.get("depleted_on") or "")]
        pos = self._live_position()
        if pos is not None:
            radius = pos.radius_m or self._db.body_radius(self._system_address,
                                                          self._body_id)
            near = nearest_deposits(pos.latitude, pos.longitude, float(radius), deps,
                                    limit=len(deps) or 1, max_range_m=float("inf"))
            return near
        return deps

    def guide_nearest(self) -> str:
        cands = self._guide_candidates()
        if not cands:
            return "no deposits on this body to guide to"
        return self.set_target(cands[0]["deposit_id"])

    def next_target(self) -> str:
        """The next deposit on this body after the current target."""
        cands = self._guide_candidates()
        if not cands:
            return "no deposits on this body to guide to"
        ids = [d["deposit_id"] for d in cands]
        cur = self.guide_target()
        i = ids.index(cur.key) + 1 if cur is not None and cur.key in ids else 0
        return self.set_target(ids[i % len(ids)])

    def surface_actions(self) -> list[dict]:
        """The Surface panel's buttons for its mode, and the actions its rows
        carry. The mode itself is the Role slot's switch (components/roles.py)."""
        mode = self.surface_mode()
        acts: list[dict] = []
        if mode in ("mining", "vehicle"):
            acts += [{"id": "guide-nearest", "label": "Guide nearest"},
                     {"id": "guide-next", "label": "Next target"}]
        if self.guide_target() is not None and mode != "foot":
            acts.append({"id": "guide-clear", "label": "Clear guide"})
        if mode == "mining":
            trace, run = self._rig_state()
            if trace is not None and not trace.closed:
                acts += [{"id": "rig-finish", "label": "Finish lap"},
                         {"id": "rig-cancel", "label": "Cancel lap"}]
            else:
                acts.append({"id": "rig-trace", "label": "Trace border"})
            if run is not None and run.current() is not None:
                acts.append({"id": "rig-skip", "label": "Next rig"})
            acts.append({"id": "rig-mark", "label": "Rig placed"})
            if run is not None or trace is not None:
                acts.append({"id": "rig-clear", "label": "Clear rigs"})
        if mode == "exobiology" and self.samples() is not None:
            acts.append({"id": "samples-clear", "label": "Clear samples"})
        if self.pin() is not None:
            acts.append({"id": "pin-clear", "label": "Clear SRV pin"})
        if self.ship_pin() is not None:
            acts.append({"id": "ship-pin-clear", "label": "Clear ship pin"})
        acts += [{"id": "map-zoom-in", "label": "Zoom in"},
                 {"id": "map-zoom-out", "label": "Zoom out"}]
        if mode in ("mining", "vehicle"):
            cmap = getattr(self, "_cover", None)
            acts.append({"id": "map-centre", "label": "Set centre"})
            if cmap is not None and cmap.centre is not None:
                acts += [{"id": "map-border", "label": "Set border"},
                         {"id": "map-clear", "label": "Clear centre"}]
        if mode == "mining":
            view = self.live_view()
            for d in view["deposits"]:
                acts.append({"id": f"guide:{d['deposit_id']}",
                             "label": d.get("commodity_display") or d.get("commodity", ""),
                             "row": True})
            for i, _g in enumerate(view.get("groups") or []):
                acts.append({"id": f"group:{i}", "label": f"Group {i + 1}", "row": True})
        return acts

    def surface_action(self, action_id: str) -> str:
        """Press one of :meth:`surface_actions`; returns what happened."""
        if action_id.startswith("mode:"):
            return self.set_mode(action_id.split(":", 1)[1])
        if action_id.startswith("guide:"):
            return self.set_target(action_id.split(":", 1)[1])
        if action_id.startswith("group:"):
            try:
                return self.guide_to_group(int(action_id.split(":", 1)[1]))
            except ValueError:
                return "no such group on this body"
        simple = {"mode-next": self.next_mode, "guide-nearest": self.guide_nearest,
                  "guide-next": self.next_target, "guide-clear": self.clear_target,
                  "samples-clear": self.clear_samples, "pin-clear": self.clear_pin,
                  "ship-pin-clear": self.clear_ship_pin,
                  "map-zoom": self.map_zoom, "map-zoom-in": self.map_zoom_in,
                  "map-zoom-out": self.map_zoom_out, "map-centre": self.set_map_centre,
                  "map-border": self.set_map_border, "map-clear": self.clear_map_centre,
                  "rig-trace": self.start_trace, "rig-finish": self.finish_trace,
                  "rig-cancel": self.cancel_trace, "rig-skip": self.skip_rig,
                  "rig-mark": self.mark_rig, "rig-clear": self.clear_rigs}.get(action_id)
        if simple is not None:
            return simple()
        return "no such action"

    def clear_pin(self) -> str:
        if self.pin() is None:
            return "no SRV pin set"
        self._clear_pin()
        return "SRV pin cleared"

    def clear_ship_pin(self) -> str:
        if self.ship_pin() is None:
            return "no ship pin set"
        self._clear_ship_pin()
        return "ship pin cleared"

    def surface_footer(self) -> str:
        """The line beside the Surface panel's buttons."""
        mode = self.surface_mode()
        pos = self._live_position()
        if mode == "foot" or (self.pins() and mode != "mining"):
            if not self.pins():
                return "No SRV parked"
            pin = self.pins()[0]
            return nav.describe(nav.reading(pos, pin), pin)
        if mode == "exobiology":
            sv = self.sample_view(pos)
            if sv is None:
                return "No species being sampled"
            n = taken_text(sv)
            if sv["nearest_m"] is None or sv["stage"] >= 3:
                return f"{sv['species']}: {n} of 3 taken"
            state = "clear" if sv["clear"] else "too close"
            return (f"{sv['species']}: {n} of 3 · {sv['nearest_m']:.0f} m of "
                    f"{sv['distance']} m — {state}")
        t = self.guide_target()
        if t is None:
            return "No guide target"
        return nav.describe(self.live_view()["reading"], t)

    def _live_position(self):
        """The latest position, or None when it is stale."""
        pos = POSITIONS.latest()
        if pos is None or (time.time() - pos.ts) > _POSITION_STALE_S:
            return None
        return pos

    def live_view(self) -> dict:
        """What the Mining window's Surface tab draws, read once."""
        pos = self._live_position()
        target = self.guide_target()
        radius = None
        if self._system_address is not None and self._body_id is not None:
            try:
                radius = self._db.body_radius(self._system_address, self._body_id)
            except Exception:
                radius = None
        pin = self.pin()
        ship = self.ship_pin()
        view = {"position": pos, "target": target,
                "reading": nav.reading(pos, target, radius),
                "body_name": self._body_name or (pos.body_name if pos else ""),
                "system_name": self._system_name, "deposits": [],
                "rigs": self.rig_view(pos),
                "mode": self.surface_mode(), "situation": self.situation(),
                "chosen": self.mode_chosen(), "why": self.mode_why(), "pin": pin,
                "pin_reading": nav.reading(pos, pin, radius) if pin is not None else None,
                "ship_pin": ship,
                "ship_reading": nav.reading(pos, ship, radius) if ship is not None else None,
                "samples": self.sample_view(pos)}
        if self._system_address is None or self._body_id is None:
            return view
        try:
            deps = self._db.deposits_on(self._system_address, self._body_id)
        except Exception:
            deps = []
        if pos is not None and (pos.radius_m or radius) \
                and nav.same_body(pos.body_name, nav.Target("point", "", "", 0, 0,
                                                            body_name=self._body_name)):
            deps = nearest_deposits(pos.latitude, pos.longitude,
                                    float(pos.radius_m or radius), deps,
                                    limit=len(deps) or 1, max_range_m=float("inf"))
            for d in deps:
                d["relative"] = nav.relative(d["bearing"], pos.heading)
        measured = self.measured() if deps else {}
        for d in deps:
            mined = self.cycle_tons(d)
            d["mined"] = mined
            d["left"] = stats.tons_left(d.get("rigs"),
                                        d.get("density_observed") or d.get("density_claimed")
                                        or "", mined, measured)
            d["refill"] = stats.refill_state(d.get("depleted_on") or "")
        view["deposits"] = deps
        view["groups"] = self.body_groups()
        view["group_radius"] = self.group_radius()
        view["ground"] = self.body_ground()
        if view["ground"]:
            view["odds"] = self.ground_odds().get(view["ground"])
        if pos is not None and view["groups"]:
            r = pos.radius_m or radius
            from core.geo import bearing, surface_distance
            for g in view["groups"]:
                g["distance_m"] = surface_distance(pos.latitude, pos.longitude, *g["centre"], r)
                g["relative"] = nav.relative(bearing(pos.latitude, pos.longitude,
                                                     *g["centre"]), pos.heading)
        return view

    # ── what the records say: groups, tons, grounds ───────────────────────────

    def group_radius(self) -> float:
        return float(getattr(self, "_group_radius", stats.GROUP_RADIUS_M))

    def body_groups(self) -> list[dict]:
        """One-stop groups on the current body (core/surface_stats.py)."""
        if self._system_address is None or self._body_id is None:
            return []
        try:
            deps = self._db.deposits_on(self._system_address, self._body_id)
            radius = self._db.body_radius(self._system_address, self._body_id)
        except Exception:
            return []
        for d in deps:
            d["depleted"] = mining_db.is_depleted(d.get("depleted_on") or "")
        return stats.groups(deps, radius, self.group_radius())

    def guide_to_group(self, index: int) -> str:
        gs = self.body_groups()
        if not 0 <= index < len(gs):
            return "no such group on this body"
        g = gs[index]
        self.set_point_target(f"group:{index}", f"Group {index + 1} ({g['rigs']} rigs)",
                              *g["centre"])
        return f"guiding to group {index + 1}: {g['rigs']} rigs in {len(g['members'])} deposits"

    def measured(self) -> dict:
        """Own tons per rig by density, from completed cycles."""
        try:
            return stats.measured_per_rig(self._db.cycles())
        except Exception:
            return {}

    def cycle_tons(self, dep: dict) -> int:
        """Tons refined at ``dep`` since its last depletion date."""
        try:
            return self._db.tons_since(dep["deposit_id"], dep.get("depleted_on") or "")
        except Exception:
            return 0

    def body_ground(self) -> str:
        if self._system_address is None or self._body_id is None:
            return ""
        try:
            b = self._db.body(self._system_address, self._body_id) or {}
        except Exception:
            return ""
        return stats.ground(b.get("planet_class", ""), b.get("volcanism", ""))

    def ground_odds(self) -> dict:
        return stats.ground_odds(self.deposit_records())

    def _live_signature(self) -> tuple:
        """What the Surface tab shows, coarsely: a change is worth a redraw."""
        view = self.live_view()
        r = view["reading"]
        rv = view["rigs"]
        rigs = (rv["state"], rv["placed"], rv["index"], rv["fixes"] // 5,
                None if rv["nearest_m"] is None else int(rv["nearest_m"]), rv["message"])
        pr = view["pin_reading"] or view.get("ship_reading") or {}
        sv = view["samples"] or {}
        rigs += (view["mode"], view["situation"], view["chosen"], pr.get("state"),
                 None if pr.get("distance_m") is None else int(pr["distance_m"] // 5),
                 None if pr.get("relative") is None else int(pr["relative"] // 10),
                 len(sv.get("at") or []), len(view["deposits"]),
                 None if sv.get("nearest_m") is None else int(sv["nearest_m"] // 5))
        d = r.get("distance_m")
        rel = r.get("relative")
        t = self.guide_target()
        pos = self._live_position()
        return (t.key if t else None, r.get("state"),
                None if d is None else int(d // (10 if d < 2000 else 100)),
                None if rel is None else int(rel // 10),
                (round(pos.latitude, 4), round(pos.longitude, 4)) if pos else None,
                self._body_id, rigs, self._map_zoom(), getattr(self, "_cover_version", 0),
                None if pos is None or pos.heading is None else int(pos.heading) // 5)

    def _live_changed(self) -> None:
        """Ask the windows to redraw the Surface panel."""
        gq = getattr(getattr(self, "_core", None), "gui_queue", None)
        if gq:
            gq.put(("plugin_refresh", "surface_live"))

    # ── rigs: trace the edge, plan, place ────────────────────────────────────

    def _rig_state(self):
        return getattr(self, "_trace", None), getattr(self, "_run", None)

    def _rig_say(self, text: str) -> str:
        self._rig_msg = text
        self._live_changed()
        return text

    def _srv_fix(self):
        """(position, radius) while in the SRV on a known body, else None."""
        pos = self._live_position()
        if pos is None or not pos.in_srv:
            return None
        radius = pos.radius_m
        if not radius and self._system_address is not None and self._body_id is not None:
            radius = self._db.body_radius(self._system_address, self._body_id)
        return (pos, float(radius)) if radius else None

    def start_trace(self) -> str:
        fix = self._srv_fix()
        if fix is None:
            return "no live position in the SRV — board it at the edge of the deposit"
        pos, radius = fix
        self._trace = rig_plan.Trace(pos.body_name, radius)
        self._trace.add(pos.latitude, pos.longitude, pos.body_name)
        self._run = None
        self._zoom = surface_map.RIG_HALF
        return self._rig_say("tracing — drive once round the edge, back to here")

    def finish_trace(self) -> str:
        trace, _ = self._rig_state()
        if trace is None:
            return "no lap being driven"
        if len(trace.fixes) < 3:
            return "not enough of the edge driven yet"
        trace.finish()
        # Off the interface's thread: a large outline takes a second or two.
        threading.Thread(target=self._plan_trace, daemon=True, name="edld-rigplan").start()
        return self._rig_say("lap closed — planning rigs")

    def cancel_trace(self) -> str:
        self._trace = None
        return self._rig_say("lap cancelled")

    def clear_rigs(self) -> str:
        trace, run = self._rig_state()
        self._trace = None
        self._run = None
        t = self.guide_target()
        if t is not None and t.key.startswith("rig:"):
            self._target = None
        return self._rig_say("rigs cleared")

    def skip_rig(self) -> str:
        _, run = self._rig_state()
        if run is None or run.current() is None:
            return "no planned rig to skip"
        run.skip()
        return self._rig_say(self._guide_rig())

    def mark_rig(self) -> str:
        """A rig put down where the SRV is, by hand."""
        fix = self._srv_fix()
        if fix is None:
            return "no live position in the SRV"
        pos, radius = fix
        _, run = self._rig_state()
        if run is None or (run.body and pos.body_name and run.body != pos.body_name):
            run = self._run = rig_plan.RigRun(pos.body_name, radius)
        near = run.nearest_placed(pos.latitude, pos.longitude)
        run.mark(pos.latitude, pos.longitude)
        note = "" if near is None else f", {near:.0f} m from the nearest"
        return self._rig_say(f"rig {len(run.placed)} placed{note}. " + self._guide_rig())

    def _plan_trace(self) -> None:
        """Plan rigs inside the closed lap, guide to the first, and fill the
        deposit's rig count if it has none."""
        trace, _ = self._rig_state()
        if trace is None:
            return
        spots = trace.plan()
        self._run = rig_plan.RigRun(trace.body, trace.radius, spots)
        area = trace.area()
        filled = self._fill_rigs(trace, len(spots))
        self._rig_say(f"lap closed: {area:,.0f} m², room for about {len(spots)} "
                      f"rig{'s' if len(spots) != 1 else ''}{filled}. "
                      + self._guide_rig())

    def _fill_rigs(self, trace, count: int) -> str:
        """Write ``count`` as the rig count of the deposit the lap went round,
        when it has none. Returns a note for the message."""
        centre = trace.centre()
        if centre is None or not count or self._system_address is None \
                or self._body_id is None:
            return ""
        try:
            near = self._db.nearest_deposit(self._system_address, self._body_id,
                                            centre[0], centre[1], trace.radius)
            if near is None or near.get("rigs") not in (None, ""):
                return ""
            self._db.annotate_deposit(near["deposit_id"], rigs=count)
        except Exception as exc:
            self._log(f"rig count not saved: {type(exc).__name__}: {exc}")
            return ""
        name = near.get("commodity_display") or near.get("commodity", "")
        return f"; {name} recorded as {count} rig{'s' if count != 1 else ''}"

    def _guide_rig(self) -> str:
        """Point the guide at the next planned rig. Returns a sentence."""
        _, run = self._rig_state()
        if run is None or not run.planned:
            return ""
        cur = run.current()
        if cur is None:
            t = self.guide_target()
            if t is not None and t.key.startswith("rig:"):
                self._target = None
            return f"all {len(run.planned)} planned rigs done."
        n = len(run.planned)
        self.set_point_target(f"rig:{run.index}", f"Rig {run.index + 1} of {n}", *cur)
        return f"guiding to rig {run.index + 1} of {n}."

    def _rig_tick(self) -> None:
        trace, run = self._rig_state()
        if trace is None and run is None:
            return
        fix = self._srv_fix()
        if fix is None:
            return
        pos, _radius = fix
        if trace is not None and not trace.closed:
            trace.add(pos.latitude, pos.longitude, pos.body_name)
            if trace.closed:
                self._plan_trace()
            return
        if run is not None and run.update(pos.latitude, pos.longitude, time.time(),
                                          pos.body_name):
            self._rig_say(f"rig {len(run.placed)} placed. " + self._guide_rig())

    def rig_view(self, pos=None) -> dict:
        """The trace and the run, for the Surface tab and the overlay."""
        trace, run = self._rig_state()
        out = {"state": "", "fixes": 0, "perimeter_m": 0.0, "gap_m": 0.0, "area_m2": 0.0,
               "planned": 0, "index": 0, "placed": 0, "nearest_m": None, "spacing": "",
               "message": getattr(self, "_rig_msg", "")}
        if trace is not None:
            out.update({k: v for k, v in trace.summary().items() if k != "closed"})
            out["state"] = "planned" if trace.closed else "tracing"
        if run is not None:
            out["planned"], out["index"], out["placed"] = (len(run.planned), run.index,
                                                           len(run.placed))
            if out["state"] != "tracing":
                out["state"] = "placing"
            if run.done:
                out["state"] = "done"
            if pos is not None and pos.in_srv:
                d = run.nearest_placed(pos.latitude, pos.longitude)
                out["nearest_m"] = d
                out["spacing"] = rig_plan.spacing_state(d)
        return out

    # ── the map: ground covered, centre, sweep circles ────────────────────────

    #: Save a map this often while it is being added to, and when the SRV is
    #: left or the body is.
    _COVER_SAVE_S = 30.0

    def _map_zoom(self):
        """surface_map.SITE, or one of surface_map.HALVES."""
        return getattr(self, "_zoom", surface_map.SITE)

    def _site(self, pos=None):
        """(x, y, half) of the site view round ``pos``, or None without one."""
        pos = pos if pos is not None else self._live_position()
        if pos is None:
            return None
        cmap = self._cover_for(pos, create=False)
        deps, trace, run = self._map_inputs()
        sv = self.samples()
        key = (getattr(self, "_cover_version", 0), id(cmap),
               cmap.centre if cmap else None, cmap.border_m if cmap else None,
               len(deps), self._live_signature_core(), self.surface_mode(),
               self.pin(), self.ship_pin(), len(sv["at"]) if sv else -1,
               round(pos.latitude, 3), round(pos.longitude, 3))
        cached = getattr(self, "_site_cache", None)
        if cached is not None and cached[0] == key:
            return cached[1]
        show = self.surface_mode()
        pts = [(p.latitude, p.longitude) for p in self.pins()]
        sv = self.samples()
        if show == "exobiology" and sv is not None:
            pts += list(sv["at"])
        site = surface_map.site_view(
            pos, cover=cmap, driven=show != "foot",
            deposits=deps if show in ("mining", "vehicle") else (),
            run=run if show == "mining" else None,
            trace=trace if show == "mining" else None, points=pts)
        self._site_cache = (key, site)
        return site

    def _set_zoom(self, step) -> str:
        site = self._site()
        site_half = site[2] if site else surface_map.SITE_EMPTY_HALF
        self._zoom = step(self._map_zoom(), site_half)
        self._live_changed()
        half = site_half if self._zoom is surface_map.SITE else self._zoom
        where = "the whole site" if self._zoom is surface_map.SITE else "round you"
        return f"map {surface_map.M.across(half)} across, {where}"

    def map_zoom_in(self) -> str:
        return self._set_zoom(surface_map.zoom_in)

    def map_zoom_out(self) -> str:
        return self._set_zoom(surface_map.zoom_out)

    def map_zoom(self) -> str:
        """One button's worth: in a step, and from the closest back out to the site."""
        return self._set_zoom(surface_map.zoom_cycle)

    def _map_inputs(self):
        """(deposits, trace, run) the map draws on the current body."""
        deps = []
        if self._system_address is not None and self._body_id is not None:
            try:
                deps = self._db.deposits_on(self._system_address, self._body_id)
            except Exception:
                deps = []
        trace, run = self._rig_state()
        return deps, trace, run

    def _cover_for(self, pos, create: bool):
        """The coverage map under ``pos`` on the current body, loading or
        starting one as needed."""
        if self._system_address is None or self._body_id is None or pos is None:
            return None
        cmap = getattr(self, "_cover", None)
        if cmap is not None and (cmap.system_address, cmap.body_id) == \
                (self._system_address, self._body_id) and cmap.reaches(pos.latitude,
                                                                      pos.longitude):
            return cmap
        if cmap is not None and cmap.dirty:
            self._save_cover()
        now = time.time()
        key = (self._system_address, self._body_id)
        miss = getattr(self, "_cover_miss", None)
        if not create and miss is not None and miss[0] == key and now - miss[1] < 10.0:
            return None
        try:
            store = self._cover_store()
            cmap = store.near(self._system_address, self._body_id,
                              pos.latitude, pos.longitude)
        except Exception as exc:
            self._log(f"coverage store unavailable: {type(exc).__name__}: {exc}")
            return None
        if cmap is None and create:
            radius = pos.radius_m or self._db.body_radius(self._system_address, self._body_id)
            cmap = cov.CoverageMap(self._system_address, self._body_id,
                                   self._body_name or pos.body_name, float(radius),
                                   (pos.latitude, pos.longitude))
        if cmap is None:
            self._cover_miss = (key, now)
            return None
        self._cover = cmap
        return cmap

    def _cover_store(self):
        store = getattr(self, "_covers", None)
        if store is None:
            store = self._covers = cov.get_store()
        return store

    def _save_cover(self) -> None:
        cmap = getattr(self, "_cover", None)
        if cmap is None or not cmap.dirty:
            return
        try:
            self._cover_store().save(cmap)
            self._cover_saved = time.time()
        except Exception as exc:
            self._log(f"coverage not saved: {type(exc).__name__}: {exc}")

    def _cover_tick(self) -> None:
        pos = self._live_position()
        if pos is None or not pos.in_srv:
            if getattr(self, "_was_in_srv", False):
                self._save_cover()
            self._was_in_srv = False
            return
        self._was_in_srv = True
        cmap = self._cover_for(pos, create=True)
        if cmap is None:
            return
        if cmap.stamp(pos.latitude, pos.longitude):
            self._cover_version = getattr(self, "_cover_version", 0) + 1
        if cmap.dirty and time.time() - getattr(self, "_cover_saved", 0.0) > self._COVER_SAVE_S:
            self._save_cover()

    def set_map_centre(self) -> str:
        pos = self._live_position()
        cmap = self._cover_for(pos, create=True)
        if cmap is None:
            return "no live position on a known body"
        cmap.centre = (pos.latitude, pos.longitude)
        cmap.border_m = None
        cmap.dirty = True
        self._save_cover()
        radii = ", ".join(f"{r / 1000:g}" for r in cov.sweep_radii())
        self._live_changed()
        return f"centre set — drive circles of {radii} km round it, or set a border"

    def set_map_border(self) -> str:
        pos = self._live_position()
        cmap = self._cover_for(pos, create=False)
        if cmap is None or cmap.centre is None:
            return "no centre set on this map"
        from core.geo import surface_distance
        cmap.border_m = surface_distance(pos.latitude, pos.longitude, *cmap.centre,
                                         cmap.radius)
        cmap.dirty = True
        self._save_cover()
        radii = ", ".join(f"{r / 1000:g}" for r in cov.sweep_radii(cmap.border_m))
        self._live_changed()
        return f"border {cmap.border_m / 1000:.1f} km out — circles at {radii} km"

    def clear_map_centre(self) -> str:
        cmap = getattr(self, "_cover", None)
        if cmap is None or cmap.centre is None:
            return "no centre set"
        cmap.centre, cmap.border_m = None, None
        cmap.dirty = True
        self._save_cover()
        self._live_changed()
        return "centre cleared"

    def map_scene(self, pos=None) -> dict | None:
        """The Surface map around the commander, or None without a position."""
        pos = pos if pos is not None else self._live_position()
        if pos is None or not (pos.radius_m or self._body_id is not None):
            return None
        on_foot = self.situation() == "foot" or \
            bool(getattr(getattr(self._core, "state", None), "on_foot", False))
        mode = "srv" if pos.in_srv else ("foot" if on_foot else "ship")
        cmap = self._cover_for(pos, create=False)
        key = (round(pos.latitude, 5), round(pos.longitude, 5),
               None if pos.heading is None else int(pos.heading) // 5, mode,
               self._map_zoom(), getattr(self, "_cover_version", 0),
               id(cmap), cmap.centre if cmap else None, cmap.border_m if cmap else None,
               self._live_signature_core(), self.surface_mode(), self.pin(),
               self.ship_pin(), len((self.samples() or {}).get("at") or []))
        cached = getattr(self, "_scene_cache", None)
        if cached is not None and cached[0] == key:
            return cached[1]
        deps, trace, run = self._map_inputs()
        for d in deps:
            d["depleted"] = mining_db.is_depleted(d.get("depleted_on") or "")
        radius = self._db.body_radius(self._system_address, self._body_id) \
            if self._body_id is not None else 0
        gs = stats.groups(deps, pos.radius_m or radius, self.group_radius()) if deps else []
        zoom = self._map_zoom()
        site = self._site(pos) if zoom is surface_map.SITE else None
        sc = surface_map.build(pos, zoom=zoom, cover=cmap, deposits=deps,
                               target=self.guide_target(), run=run, trace=trace,
                               mode=mode, body_label=self._body_name or pos.body_name,
                               groups=gs, group_radius=self.group_radius(), site=site,
                               show=self.surface_mode(), pin=self.pins(),
                               samples=self.samples())
        self._scene_cache = (key, sc)
        return sc

    def _live_signature_core(self) -> tuple:
        """The parts of the rigs and target a map draws."""
        trace, run = self._rig_state()
        t = self.guide_target()
        return (t.key if t else None,
                len(trace.fixes) if trace else -1, bool(trace and trace.closed),
                (run.index, len(run.placed), len(run.planned)) if run else None)

    def _live_tick(self) -> None:
        try:
            self._cover_tick()
        except Exception as exc:
            self._log(f"coverage tick failed: {type(exc).__name__}: {exc}")
        try:
            self._rig_tick()
        except Exception as exc:
            self._log(f"rig tick failed: {type(exc).__name__}: {exc}")
        sig = self._live_signature()
        if sig != getattr(self, "_live_sig", None):
            self._live_sig = sig
            self._live_changed()

    # ── display ───────────────────────────────────────────────────────────────

    def has_activity(self) -> bool:
        return bool(self._new_this_session or self._confirmed_this_session)

    def get_summary_line(self) -> str | None:
        if not self.has_activity():
            return None
        return (f"Survey: {self._new_this_session} new, "
                f"{self._confirmed_this_session} confirmed")

    def get_tab_rows(self) -> list[dict]:
        self._flush_pending()
        rows: list[dict] = []
        try:
            counts = self._db.counts()
        except Exception as exc:
            return [{"label": "Survey store", "value": f"unavailable ({exc})"}]

        rows.append({"label": "Deposits recorded", "value": str(counts["deposits"])})
        rows.append({"label": "Bodies surveyed",   "value": str(counts["surveyed"])})
        rows.append({"label": "Awaiting publish",  "value": str(counts["pending"])})
        rows.append({"label": "New this session",  "value": str(self._new_this_session)})
        rows.append({"label": "Confirmed",         "value": str(self._confirmed_this_session)})

        if self._system_address is not None and self._body_id is not None:
            surv = self._db.survey(self._system_address, self._body_id)
            here = self._db.deposits_on(self._system_address, self._body_id)
            label = self._body_name or f"body {self._body_id}"
            if surv:
                rows.append({"label": f"{label} signals",
                             "value": f"{len(here)} of {surv['signal_count']} found"})
            elif here:
                rows.append({"label": f"{label} deposits",
                             "value": str(len(here))})

        if self._publisher:
            rows.append({"label": "Sheet", "value": self._publish_status})

        if self._replayed_unpositioned:
            rows.append({"label": "Replayed, no position",
                         "value": str(self._replayed_unpositioned)})
        return rows

    # ── preferences ───────────────────────────────────────────────────────────
    #
    # One tab with three sections rather than three tabs. The injection hook
    # gives a component one tab, and splitting these across three would mean
    # three plugins or three hooks for settings a commander configures in one
    # sitting. Sections inside a tab read the same and click less.

    #: Widget id to (section, key, type). Read by both front ends so the
    #: controls below actually save. See tui/preferences.py _plugin_bindings.
    # ── fetching what other commanders found ─────────────────────────────────

    def fetch_body(self, system_address: int | None = None,
                   body_id: int | None = None) -> str:
        """Pull this body's known deposits down from the shared sheet.

        Once per body per session.
        """
        if not (self._publisher and self._fetch_enabled):
            return ""
        sa = self._system_address if system_address is None else system_address
        bid = self._body_id if body_id is None else body_id
        if sa is None or bid is None:
            return ""
        key = (int(sa), int(bid))
        if key in self._fetched:
            return ""
        self._fetched.add(key)

        rows, error = self._publisher.fetch_body(sa, bid)
        if error:
            # Recorded, not raised: a sheet that cannot be reached is a reason
            # to have fewer deposits on the compass, not a reason to stop
            # surveying.
            self._fetch_status = f"fetch failed — {error}"
            self._log(self._fetch_status)
            return self._fetch_status
        if not rows:
            self._fetch_status = "no shared deposits on this body"
            return self._fetch_status
        try:
            added, updated = self._db.import_deposits(rows, log=self._log)
        except Exception as exc:
            self._fetch_status = f"import failed — {type(exc).__name__}: {exc}"
            self._log(self._fetch_status)
            return self._fetch_status
        self._fetch_status = (f"{added} shared deposit(s) added, "
                              f"{updated} updated")
        self._log(f"{self._fetch_status} for body {bid}")
        return self._fetch_status

    # ── proximity confirmation ────────────────────────────────────────────────

    def _tick(self) -> None:
        """Flush pending deposits, then confirm anything driven onto.

        The flush has to be on a clock.
        """
        self._flush_pending()
        if self._prox is not None and self._prox_enabled:
            self.check_proximity()
        try:
            self._live_tick()
        except Exception as exc:
            self._log(f"surface view tick failed: {type(exc).__name__}: {exc}")

    def _prox_loop(self) -> None:
        while not self._stop_prox.wait(_PROX_TICK_S):
            try:
                self._tick()
            except Exception as exc:
                self._log(f"survey tick failed: {type(exc).__name__}: {exc}")

    def check_proximity(self) -> list[str]:
        """Confirm any deposit the commander has just driven onto.

        Returns the deposit ids confirmed, for tests.
        """
        if not self._prox:
            return []
        pos = POSITIONS.latest()
        if pos is None or (time.time() - pos.ts) > _POSITION_STALE_S \
                or not pos.in_srv:
            self._prox.reset()
            return []
        if self._system_address is None or self._body_id is None:
            return []

        try:
            deposits = self._db.deposits_on(self._system_address, self._body_id)
        except Exception as exc:
            self._log(f"proximity could not read deposits: "
                      f"{type(exc).__name__}: {exc}")
            return []
        if not deposits:
            return []

        radius = pos.radius_m or self._db.body_radius(self._system_address,
                                                      self._body_id)
        arrived = self._prox.update(
            distances_to(pos.latitude, pos.longitude, radius, deposits))

        for dep_id in arrived:
            try:
                # A visit confirms the deposit is still there; it says nothing
                # about how much is left, which is a judgment and stays with
                # the commander.  annotate_deposit with no fields would be a
                # no-op, so the timestamp is moved explicitly.
                self._db.touch_deposit(dep_id)
                self._confirmed_by_visit += 1
            except Exception as exc:
                self._log(f"could not confirm {dep_id}: "
                          f"{type(exc).__name__}: {exc}")
        if arrived:
            self._log(f"confirmed {len(arrived)} deposit(s) by proximity")
        return arrived

    def preferences_action(self, action_id: str, values: dict | None = None):
        """Handle a button from this component's preferences tab.

        Returns None for ids that are not ours, so the screen can keep
        looking.
        """
        values = values or {}

        if action_id == "btn-srv-record":
            return self.record_here(
                values.get("srv-rec-commodity", "").strip(),
                amount=values.get("srv-rec-amount", "").strip(),
                density=values.get("srv-rec-density", "").strip())

        if action_id == "btn-srv-depleted":
            return self.mark_depleted_here()

        if action_id == "btn-srv-delete":
            return self.delete_here()

        if action_id in ("btn-srv-test-on", "btn-srv-test-off"):
            return self.flag_here(action_id.endswith("-on"))

        if action_id == "btn-srv-fetch":
            if not (self._publisher and self._fetch_enabled):
                return "Sheet fetching is off, or no sheet is configured."
            if self._system_address is None or self._body_id is None:
                return "No body identified yet."
            self._fetched.discard((int(self._system_address), int(self._body_id)))
            return self.fetch_body() or "nothing to fetch"

        if action_id != "btn-srv-test":
            return None
        cfg = self._core.load_setting("SurfaceSurvey", SHEET_DEFAULTS, warn=False)
        pub = publisher_from_config({**cfg, "Enabled": True}, log=self._log)
        if pub is None:
            return "Enter a web app URL and a token first."
        return pub.test_connection().summary()

    def preferences_bindings(self) -> dict:
        return {
            "srv-sheet-enabled":  ("SurfaceSurvey", "Enabled",      bool),
            "srv-sheet-url":      ("SurfaceSurvey", "WebAppURL",    str),
            "srv-sheet-token":    ("SurfaceSurvey", "Token",        str),
            "srv-sheet-reporter": ("SurfaceSurvey", "ReporterName", str),
            "srv-sheet-test":     ("SurfaceSurvey", "IncludeTest",  bool),
            "srv-sheet-fetch":    ("SurfaceSurvey", "Fetch",        bool),
            "srv-mark-test":      ("SurfaceSurvey", "MarkFindsAsTest", bool),
        }

    def _store_lines(self) -> list[tuple[str, str]]:
        """Label/value pairs describing the store, shared by both front ends."""
        from core.state import shared_data_dir
        try:
            counts = self._db.counts()
        except Exception as exc:
            return [("Store", f"unavailable — {type(exc).__name__}: {exc}")]
        return [
            ("Location",  str(shared_data_dir())),
            ("Deposits",  str(counts["deposits"])),
            ("Bodies",    str(counts["bodies"])),
            ("Surveyed",  str(counts["surveyed"])),
            ("Unpublished", str(counts["pending"])),
        ] + self._hotspot_lines()

    @staticmethod
    def _hotspot_lines() -> list[tuple[str, str]]:
        """Ring hotspot store counts; [] when unavailable."""
        try:
            from core.ring_hotspots import get_db
            c = get_db().counts()
        except Exception:
            return []
        return [("Ring hotspots", str(c["hotspots"])),
                ("Hotspots unpublished", str(c["pending"]))]


    def gui_preferences_tab(self):
        # Called with no arguments by gui/preferences.py _extra_tabs() purely
        # to discover the tab; the builder it returns is what receives the
        # dialog.
        def _build(dlg):
            from PySide6.QtWidgets import (
                QLabel, QVBoxLayout, QFormLayout, QWidget, QPushButton,
                QHBoxLayout)

            page = QWidget()
            lay = QVBoxLayout(page)
            lay.setContentsMargins(10, 10, 10, 10)
            lay.setSpacing(6)

            def section(title: str) -> QFormLayout:
                label = QLabel(title)
                label.setProperty("role", "section")
                lay.addWidget(label)
                form = QFormLayout()
                lay.addLayout(form)
                return form

            store = section("STORE")
            for key, value in self._store_lines():
                store.addRow(key, QLabel(value))

            # core.load_setting(), not dlg._cfg.load_setting().  The two are
            # not the same call: ConfigManager's takes ``warn_missing`` while
            # the core wrapper takes ``warn``, so passing warn= to the former
            # raises TypeError.  The tab loop catches that and logs it, so the
            # Survey page simply never appeared in the GUI while the TUI — which
            # goes through the core wrapper — showed it fine.
            sheet_cfg = self._core.load_setting("SurfaceSurvey", SHEET_DEFAULTS,
                                               warn=False)
            sheet = section("SHARING")
            sheet.addRow("Publish to a sheet",
                         dlg._bool_combo(bool(sheet_cfg.get("Enabled")),
                                         "SurfaceSurvey", "Enabled"))
            sheet.addRow("Web app URL",
                         dlg._text_edit(sheet_cfg.get("WebAppURL", ""),
                                        "SurfaceSurvey", "WebAppURL",
                                        placeholder="https://script.google.com/"
                                                    "macros/s/.../exec"))
            sheet.addRow("Token",
                         dlg._text_edit(sheet_cfg.get("Token", ""),
                                        "SurfaceSurvey", "Token", password=True))
            sheet.addRow("Report as",
                         dlg._text_edit(sheet_cfg.get("ReporterName", ""),
                                        "SurfaceSurvey", "ReporterName",
                                        placeholder="blank to publish anonymously"))
            sheet.addRow("Flag my finds as test data",
                         dlg._bool_combo(bool(sheet_cfg.get("MarkFindsAsTest")),
                                         "SurfaceSurvey", "MarkFindsAsTest"))
            sheet.addRow("Fetch others' deposits",
                         dlg._bool_combo(bool(sheet_cfg.get("Fetch", True)),
                                         "SurfaceSurvey", "Fetch"))
            sheet.addRow("Publish test rows too",
                         dlg._bool_combo(bool(sheet_cfg.get("IncludeTest")),
                                         "SurfaceSurvey", "IncludeTest"))

            from PySide6.QtWidgets import QComboBox, QLineEdit

            rec = section("RECORD A DEPOSIT")
            rec_note = QLabel("Park on the deposit, then record it. EDLD takes "
                              "the position from the game; the commodity, "
                              "amount and density are on your HUD and in no "
                              "journal event.")
            rec_note.setWordWrap(True)
            rec_note.setProperty("role", "dim")
            lay.addWidget(rec_note)

            commodity = QLineEdit()
            commodity.setPlaceholderText("e.g. Helium-3")
            rec.addRow("Commodity", commodity)
            amount_box = QComboBox()
            amount_box.addItem("", "")
            for _a in AMOUNT_LEVELS:
                amount_box.addItem(_a, _a)
            rec.addRow("Amount", amount_box)
            density_box = QComboBox()
            density_box.addItem("", "")
            for _d in DENSITY_LEVELS:
                density_box.addItem(_d, _d)
            rec.addRow("Density", density_box)

            rec_row = QHBoxLayout()
            record_btn = QPushButton("Record here")
            depleted_btn = QPushButton("Mark depleted")
            rec_result = QLabel("")
            rec_result.setWordWrap(True)
            rec_result.setProperty("role", "dim")

            def _record() -> None:
                # Read straight from the widgets. These are not settings and
                # must not be saved; they describe one rock, once.
                rec_result.setText(self.preferences_action("btn-srv-record", {
                    "srv-rec-commodity": commodity.text(),
                    "srv-rec-amount": amount_box.currentData() or "",
                    "srv-rec-density": density_box.currentData() or "",
                }))

            record_btn.clicked.connect(_record)
            depleted_btn.clicked.connect(
                lambda: rec_result.setText(
                    self.preferences_action("btn-srv-depleted", {})))
            fetch_btn = QPushButton("Fetch this body")
            fetch_btn.clicked.connect(
                lambda: rec_result.setText(
                    self.preferences_action("btn-srv-fetch", {}) or ""))
            rec_row.addWidget(fetch_btn)
            rec_row.addWidget(record_btn)
            rec_row.addWidget(depleted_btn)
            rec_row.addStretch(1)
            lay.addLayout(rec_row)
            rec_row = QHBoxLayout()
            for _label, _act in (("Delete here", "btn-srv-delete"),
                                 ("Flag as test", "btn-srv-test-on"),
                                 ("Unflag", "btn-srv-test-off")):
                _b = QPushButton(_label)
                _b.clicked.connect(
                    lambda _checked=False, a=_act: rec_result.setText(
                        self.preferences_action(a, {}) or ""))
                rec_row.addWidget(_b)
            rec_row.addStretch(1)
            lay.addLayout(rec_row)
            lay.addWidget(rec_result)

            row = QHBoxLayout()
            test_btn = QPushButton("Test connection")
            result = QLabel("")
            result.setWordWrap(True)
            result.setProperty("role", "dim")

            def _test() -> None:
                # Same code path as the TUI button. Two implementations of
                # "test the connection" would eventually disagree about what
                # counts as success.
                pending = getattr(dlg, "_pending", {})
                live = {**sheet_cfg,
                        "Enabled": True,
                        "WebAppURL": pending.get(("SurfaceSurvey", "WebAppURL"),
                                                 sheet_cfg.get("WebAppURL", "")),
                        "Token": pending.get(("SurfaceSurvey", "Token"),
                                             sheet_cfg.get("Token", ""))}
                pub = publisher_from_config(live, log=self._log)
                if pub is None:
                    result.setText("Enter a web app URL and a token first.")
                    return
                result.setText(pub.test_connection().summary())

            test_btn.clicked.connect(_test)
            row.addWidget(test_btn)
            row.addWidget(result, 1)
            lay.addLayout(row)

            note = QLabel("Deposits are recorded automatically while you mine "
                          "them, and ring hotspots when you map a ring. Both are "
                          "listed in the Mining window. Overlay display is "
                          "configured on the Overlay tab.")
            note.setWordWrap(True)
            note.setProperty("role", "dim")
            lay.addWidget(note)
            lay.addStretch(1)
            return page

        return ("pref-tab-survey", "Survey", _build)

    def tui_preferences_tab(self) -> tuple | None:
        def _compose():
            from textual.widgets import Label, Input
            from tui.select import Select
            from textual.containers import Horizontal

            bools = [("Off", "false"), ("On", "true")]
            sheet_cfg = self._core.load_setting("SurfaceSurvey", SHEET_DEFAULTS,
                                                warn=False)

            def row(label: str, widget):
                with Horizontal(classes="pref-row"):
                    yield Label(label, classes="key")
                    yield widget

            yield Label("STORE", classes="pref-section")
            for key, value in self._store_lines():
                with Horizontal(classes="pref-row"):
                    yield Label(key, classes="key")
                    yield Label(value)

            yield Label("SHARING", classes="pref-section")
            yield from row("Publish to a sheet",
                           Select(bools,
                                  value="true" if sheet_cfg.get("Enabled") else "false",
                                  id="srv-sheet-enabled", classes="pref-bool-sel",
                                  allow_blank=False))
            yield from row("Web app URL",
                           Input(value=str(sheet_cfg.get("WebAppURL", "")),
                                 id="srv-sheet-url", classes="pref-input"))
            yield from row("Token",
                           Input(value=str(sheet_cfg.get("Token", "")),
                                 password=True, id="srv-sheet-token",
                                 classes="pref-input"))
            yield from row("Report as",
                           Input(value=str(sheet_cfg.get("ReporterName", "")),
                                 id="srv-sheet-reporter", classes="pref-input"))
            yield from row("Flag my finds as test data",
                           Select(bools,
                                  value="true" if sheet_cfg.get("MarkFindsAsTest") else "false",
                                  id="srv-mark-test", classes="pref-bool-sel",
                                  allow_blank=False))
            yield from row("Fetch others' deposits",
                           Select(bools,
                                  value="true" if sheet_cfg.get("Fetch", True) else "false",
                                  id="srv-sheet-fetch", classes="pref-bool-sel",
                                  allow_blank=False))
            yield from row("Publish test rows too",
                           Select(bools,
                                  value="true" if sheet_cfg.get("IncludeTest") else "false",
                                  id="srv-sheet-test", classes="pref-bool-sel",
                                  allow_blank=False))

            from textual.widgets import Button

            yield Label("RECORD A DEPOSIT", classes="pref-section")
            yield Label("Park on the deposit, then record it. EDLD takes the "
                        "position from the game; the commodity, amount and "
                        "density are on your HUD and in no journal event.",
                        classes="pref-note")
            yield from row("Commodity",
                           Input(placeholder="e.g. Helium-3",
                                 id="srv-rec-commodity", classes="pref-input"))
            yield from row("Amount",
                           # No value= at all: Textual rejects None on mount,
                           # which took down the whole preferences screen in
                           # TUI mode. See tui/deposit_screen.py.
                           Select([(a, a) for a in AMOUNT_LEVELS],
                                  id="srv-rec-amount", classes="pref-choice",
                                  allow_blank=True))
            yield from row("Density",
                           Select([(d, d) for d in DENSITY_LEVELS],
                                  id="srv-rec-density", classes="pref-choice",
                                  allow_blank=True))
            with Horizontal(classes="pref-row"):
                yield Button("Record here", id="btn-srv-record")
                yield Button("Mark depleted", id="btn-srv-depleted")
                yield Button("Delete here", id="btn-srv-delete")
                yield Button("Flag as test", id="btn-srv-test-on")
                yield Button("Unflag", id="btn-srv-test-off")
                yield Label("", id="btn-srv-record-result", classes="pref-note")

            yield Label("SHARING TEST", classes="pref-section")
            with Horizontal(classes="pref-row"):
                yield Button("Test connection", id="btn-srv-test")
                yield Button("Fetch this body", id="btn-srv-fetch")
                yield Label("", id="btn-srv-test-result", classes="pref-note")

            yield Label("Deposits are recorded automatically while you mine "
                        "them, and ring hotspots when you map a ring. Both are "
                        "listed in the Mining window. Overlay display is "
                        "configured on the Overlay tab.", classes="pref-note")

        return ("pref-tab-survey", "Survey", _compose)

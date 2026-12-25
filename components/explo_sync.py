"""components/explo_sync.py — keep the shared body database current.

1. **Live write-through.**  It subscribes to the exploration / exobiology
   journal events and feeds each one to the shared :class:`Ingestor`, so the
   body database tracks the active session in real time.  Because the journal
   preload replays the current journal through ``on_event`` first, the active
   session's existing history lands the same way.

2. **Historical backfill.**  On load it starts the background journal importer
   for the rest of the archive (every journal *except* the currently-active
   one, which the live path owns).  The import runs on a daemon thread so a
   multi-year archive never blocks startup, and is incremental across launches.
"""

from __future__ import annotations

from typing import Optional

from core.plugin_loader import BasePlugin
from core.bodies_db import BodyDB, db_path, get_db
from core.body_ingest import INGEST_EVENTS, Ingestor
from core.explo_import import JournalImporter
from core.exobio_view import REPAINT_EVENTS as _BIO_EVENTS
from core.explo_view import REPAINT_EVENTS as _VIEW_EVENTS

try:
    from core import debug as _dbg
except Exception:  # pragma: no cover - debug facility optional in some contexts
    _dbg = None


class ExploSyncPlugin(BasePlugin):
    PLUGIN_NAME        = "explo_sync"
    PLUGIN_DISPLAY     = "Exploration Data"
    PLUGIN_VERSION     = "1.0.0"
    PLUGIN_DESCRIPTION = "Maintains the shared body database from journal history and live play."
    PLUGIN_DEFAULT_ENABLED = True
    SUBSCRIBED_EVENTS = list(INGEST_EVENTS)

    def on_load(self, core) -> None:
        super().on_load(core)
        self._importer: Optional[JournalImporter] = None
        self._progress: Optional[tuple[int, int]] = None
        self._import_done = False
        self._ingest_errors = 0
        self._first_error   = ""
        self._db_error      = ""
        self._ingestor      = None

        try:
            self._ingestor = Ingestor(get_db())
            get_db().current_version()      # forces connect + migration
        except Exception as e:
            self._db_error = f"{type(e).__name__}: {e}"
            self._log(f"body database unavailable ({db_path()}): {self._db_error}")

        try:
            self._start_import()
        except Exception as e:
            self._log(f"import bootstrap failed: {e}")

    # ── live write-through ────────────────────────────────────────────────

    def on_event(self, event: dict, state) -> None:
        # Fires during preload (active-journal history) and live play alike.
        try:
            if self._ingestor is not None:
                self._ingestor.ingest(event)
        except Exception as e:
            self._ingest_errors += 1
            if not self._first_error:
                self._first_error = f"{type(e).__name__}: {e}"
                self._log(
                    f"ingest failed on {event.get('event')!r}: {self._first_error}"
                )
        ev_name = event.get("event")

        # On a sample, record the current surface position as a waypoint so the
        # on-foot aid can space samples by clonal distance.
        if ev_name == "ScanOrganic" and state is not None:
            try:
                lat = getattr(state, "surface_latitude", None)
                lon = getattr(state, "surface_longitude", None)
                fid = self._ingestor.last_flora_id()
                cid = self._ingestor.current_commander_id()
                if lat is not None and lon is not None and fid and cid:
                    get_db().add_waypoint(fid, cid, float(lat), float(lon),
                                          wp_type=str(event.get("ScanType", "tag")))
            except Exception:
                pass

        # Nudge the windows to repaint after view-relevant events.  The dashboard
        # coalesces these into a single refresh per poll cycle.  Each window's
        # event set is declared by its own view module rather than here, so the
        # list cannot drift away from what the view actually reads.
        gq = getattr(self.core, "gui_queue", None)
        if gq is not None:
            try:
                if ev_name in _VIEW_EVENTS:
                    gq.put(("exploration_update", None))
                if ev_name in _BIO_EVENTS:
                    gq.put(("exobiology_update", None))
            except Exception:
                pass

    def on_unload(self) -> None:
        if self._importer is not None:
            self._importer.stop()

    # ── historical backfill ───────────────────────────────────────────────

    def _start_import(self) -> None:
        from core.journal import find_latest_journal

        jdir = getattr(self.core, "journal_dir", None)
        if not jdir:
            return

        # Force the shared connection through migration once, before a second
        # connection (the importer's) opens — so they don't race on first-run
        # schema creation.
        try:
            get_db().current_version()
        except Exception:
            pass

        active = find_latest_journal(jdir)
        exclude = [active] if active else []

        # The importer gets its own connection so its per-journal transactions
        # don't serialize against the live write-through path's connection.
        self._importer = JournalImporter(
            jdir,
            db=BodyDB(db_path()),
            on_progress=self._on_progress,
            on_complete=self._on_complete,
        )
        started = self._importer.start(exclude=exclude)
        if started:
            self._log("started journal-history import")

    # ── progress accessors (for the windows) ──────────────────────────────

    def import_running(self) -> bool:
        return self._importer is not None and self._importer.is_running()

    def import_progress(self) -> Optional[tuple[int, int]]:
        """``(done, total)`` while importing, or ``None`` when idle/complete."""
        return self._progress

    def import_done(self) -> bool:
        return self._import_done

    # ── live location (for the Exploration / Exobiology windows) ──────────────

    def current_system_address(self):
        """SystemAddress of the player's current system, or None."""
        return self._ingestor.current_system_address() if self._ingestor else None

    def current_commander_id(self):
        """Db id of the active commander, or None."""
        return self._ingestor.current_commander_id() if self._ingestor else None

    # ── Overlay: HUD ──────────────────────────────────────────────────────────

    OVERLAY_PANELS = ("system_exploration", "system_exobio")
    OVERLAY_CATEGORY = {"system_exploration": "hud", "system_exobio": "hud"}

    #: How long a frame's system views are reused: the overlay asks twice a
    #: second, and each view is a read of the body database.
    _HUD_TTL_S = 3.0

    def _hud_views(self):
        import time
        now = time.monotonic()
        key = (self.current_system_address(), self.current_commander_id())
        cached = getattr(self, "_hud_cache", None)
        if cached and cached[0] == key and now - cached[1] < self._HUD_TTL_S:
            return cached[2]
        v = bio = None
        if key[0] is not None:
            from core.explo_view import build_system_view
            from core.exobio_view import build_exobio_view
            from core.windows.exploration import position
            try:
                v = build_system_view(*key)
            except Exception:
                v = None
            try:
                bio = build_exobio_view(*key, position=position(self.core))
            except Exception:
                bio = None
        self._hud_cache = (key, now, (v, bio))
        return v, bio

    def overlay_panel(self, panel_id: str, ctx):
        """``system_exploration``: the current system's bodies scanned of
        known, those worth mapping not yet mapped, its cartographic value as
        scanned, and what it would be with every planet mapped. ``system_exobio``: each body with biology still to
        sample, and on the body underfoot the species in hand. Nothing once
        there is nothing left to do."""
        from core.overlay_panels import Panel
        from core.windows.exploration import abbr, short
        v, bio = self._hud_views()
        if panel_id == "system_exploration":
            if not v:
                return None
            sysd, tot = v["system"], v["totals"]
            rows = [("Bodies scanned", f"{tot['scanned']} / {sysd['body_count'] or tot['bodies']}")]
            todo = [b for b in v["bodies"]
                    if not b["is_star"] and b["high_value"] and not b["mapped"]]
            if todo:
                rows.append(("To map", " · ".join(f"{b['short'] or b['name']} {abbr(b)}"
                                                for b in todo[:4])
                                    + (f" +{len(todo) - 4}" if len(todo) > 4 else "")))
            rings = [r for b in v["bodies"] for r in b.get("rings") or []]
            if rings:
                icy = sum(1 for r in rings if r["type"] == "Icy")
                rows.append(("Rings", f"{len(rings)} · {icy} icy"))
            # What the system's data is worth as scanned, and once every
            # planet is mapped.
            if tot["value_now"]:
                rows.append(("Cartography", f"{short(tot['value_now'])} cr"))
            if tot["value_max"] > tot["value_now"]:
                rows.append(("All mapped", f"{short(tot['value_max'])} cr"))
            return Panel(id="system_exploration",
                         title=(sysd.get("name") or "SYSTEM").upper(), rows=rows)
        if panel_id == "system_exobio":
            bodies = [b for b in (bio or {}).get("bodies") or []
                      if b.get("bio_signals") and not b.get("complete")]
            if not bodies:
                return None
            rows = []
            for b in bodies[:4]:
                name = b.get("short") or b.get("name") or "?"
                rows.append((("▸ " if b.get("current") else "") + str(name),
                             f"{b.get('analysed', 0)} / {b['bio_signals']} sampled"))
                if b.get("current"):
                    for f in b.get("flora") or []:
                        if not f.get("logged"):
                            rows.append((f"  {f['name']}", f"{f['stage']}/3 · ≥{f['clonal']} m"))
            if len(bodies) > 4:
                rows.append(("", f"+{len(bodies) - 4} more"))
            return Panel(id="system_exobio", title="EXOBIOLOGY", rows=rows)
        return None

    # ── health (for the Exploration / Exobiology windows) ─────────────────────

    def health(self) -> Optional[str]:
        """One-line reason the body data is unusable, or None when healthy."""
        if self._db_error:
            return f"body database unavailable — {self._db_error}"
        if self._ingestor is None:
            return "body data ingest not running"
        if self._ingest_errors:
            return (
                f"{self._ingest_errors} ingest error(s) — {self._first_error}"
            )
        return None

    # ── callbacks ─────────────────────────────────────────────────────────

    def _on_progress(self, done: int, total: int, name: str) -> None:
        self._progress = (done, total)
        self._notify_ui()

    def _on_complete(self, counts: dict) -> None:
        self._progress = None
        self._import_done = True
        self._log(f"journal-history import complete: {counts}")
        self._notify_ui()

    def _notify_ui(self) -> None:
        gq = getattr(self.core, "gui_queue", None)
        if gq is not None:
            try:
                gq.put(("explo_import", None))
            except Exception:
                pass

    def _log(self, msg: str) -> None:
        if _dbg is not None:
            try:
                _dbg.info(f"[ExploSync] {msg}")
            except Exception:
                pass

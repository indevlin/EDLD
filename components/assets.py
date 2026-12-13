"""components/assets.py — Commander assets inventory.

Tracks four asset categories sourced from the journal:

  Wallet    — credit balance (Status.json, live)
  Ships     — current ship (Loadout event) + stored ships (StoredShips event)
  Modules   — modules stored away from any ship (StoredModules event)

Startup strategy
----------------
On load the plugin:
  1. Restores the last-known ship/module lists from plugin storage (data.json).
  2. Scans the last SCAN_JOURNALS journal files (newest first) for the most
     recent StoredShips and StoredModules events, overwriting storage if found.
  3. Falls back to empty lists if neither source has data.

Note: Odyssey ShipLocker inventory is in builtins/engineering/plugin.py.

State stored on MonitorState (added via hasattr guard in on_load):
    assets_balance         float   — current credit balance
    assets_current_ship    dict    — {_key, type, type_display, name, ident,
                                      system, value, hull}
    assets_stored_ships    list    — [{_key, type, type_display, name, ident,
                                        system, value, hot}]
    assets_stored_modules  list    — [{_key, name_internal, name_display,
                                        slot, system, mass, value, hot}]

CAPI note: when FDev CAPI is integrated, stored ships and modules will come
from /profile.
"""


import json
import threading
from datetime import datetime, timezone
from pathlib import Path

from core import debug as _dbg
from core.plugin_loader import BasePlugin
from core.state import normalise_ship_name
from data.ships import learn_ship_name, learn_ship_names_from_event
from data.modules import (
    MODULE_CLASS_MAP  as _CLASS_MAP,
    MODULE_TYPES      as _MODULE_TYPES,
    MODULE_MOUNT_MAP  as _MOUNT_MAP,
    MODULE_SIZE_MAP   as _SIZE_MAP,
    ARMOUR_GRADES     as _ARMOUR_GRADES_MAP,
    normalise_module_name,
    is_known_module,
)

# How many journal files to scan backwards for StoredShips/StoredModules
SCAN_JOURNALS = 10


# ── Legacy inline stubs replaced by data.modules imports above ───────────────
# The dict literals that used to live here have moved to data/modules.py.
# The _ARMOUR_GRADES name is kept below as a local alias for the inline
# per-event parsing block that uses it.
_ARMOUR_GRADES = _ARMOUR_GRADES_MAP


def _build_loadout_from_capi_modules(modules: dict) -> list[dict]:
    """Turn a CAPI ``modules`` mapping into the loadout shape used elsewhere.
    """
    out: list[dict] = []
    for slot, entry in (modules or {}).items():
        if not isinstance(entry, dict):
            continue
        mod = entry.get("module") or entry
        item = str(mod.get("name", "") or "")
        if not item:
            continue

        eng = {}
        engineer = mod.get("engineer") or mod.get("modifiers") or {}
        if isinstance(engineer, dict) and engineer.get("blueprintName"):
            eng = {
                "BlueprintName": engineer.get("blueprintName", ""),
                "Level":         int(engineer.get("level", 0) or 0),
                "Quality":       float(engineer.get("quality", 0) or 0),
                "ExperimentalEffect": engineer.get("experimentalEffect", ""),
                "Modifiers":     engineer.get("modifiers") or [],
            }

        out.append({
            "slot":          str(slot),
            "name_internal": item,
            "name_display":  normalise_module_name(item),
            "on":            bool(mod.get("on", True)),
            "priority":      int(mod.get("priority", 0) or 0),
            "value":         int(mod.get("value", 0) or 0),
            "engineering":   eng,
        })
    return out



def ship_stats_from(ev: dict) -> dict:
    """What a Loadout says about its ship, as the Fleet's folds show it."""
    fuel = ev.get("FuelCapacity") or {}
    out = {
        "max_jump": ev.get("MaxJumpRange"),
        "unladen": ev.get("UnladenMass"),
        "fuel": fuel.get("Main"),
        "reserve": fuel.get("Reserve"),
        "cargo": ev.get("CargoCapacity"),
        "hull": ev.get("HullHealth"),
        "rebuy": ev.get("Rebuy"),
        "value": (ev.get("HullValue") or 0) + (ev.get("ModulesValue") or 0) or None,
    }
    return {k: v for k, v in out.items()
            if isinstance(v, (int, float)) and not isinstance(v, bool)}

class AssetsPlugin(BasePlugin):
    PLUGIN_NAME        = "assets"
    PLUGIN_DISPLAY     = "Assets"
    PLUGIN_VERSION     = "1.0.0"
    PLUGIN_DESCRIPTION = "Commander assets — wallet, ships, and stored modules."

    SUBSCRIBED_EVENTS = [
        # Balance
        "Statistics",
        "Commander",
        # Ships
        "Loadout",
        "ModulesInfo",
        "StoredShips",
        "ShipyardSwap",
        # Modules (move between ship and storage)
        "StoredModules",
        "ModuleRetrieve",
        "ModuleStore",
        "ModuleBuy",
        "ModuleSell",
        "ModuleSwap",
        # Fleet carrier
        "CarrierStats",
        "CarrierJump",
        # Jump lifecycle.  CarrierLocation is how a jump completing is seen
        # when the commander is not aboard; CarrierJump is the aboard case.
        "CarrierJumpRequest",
        "CarrierJumpCancelled",
        "CarrierLocation",
        "CarrierFinance",
        "FCMaterials",
        "CarrierDecommission",   # carrier sold/decommissioned
        # Ships sold/transferred
        "ShipyardSell",
        # Own carrier hold, between companion API polls
        "Docked",
        "Undocked",
        "Location",
        "CargoTransfer",
        "MarketBuy",
        "MarketSell",
        # Session boundaries
        "LoadGame",
    ]


    def on_load(self, core) -> None:
        #: CarrierID (as str) -> pending jump, see the carrier
        #: jump lifecycle section below.
        self._pending_jumps: dict[str, dict] = {}
        super().on_load(core)
        s = core.state
        if not hasattr(s, "assets_balance"):        s.assets_balance        = None
        if not hasattr(s, "assets_total_wealth"):   s.assets_total_wealth   = None
        if not hasattr(s, "assets_current_ship"):   s.assets_current_ship   = None
        if not hasattr(s, "assets_stored_ships"):   s.assets_stored_ships   = []
        if not hasattr(s, "assets_stored_modules"): s.assets_stored_modules = []
        if not hasattr(s, "assets_carrier"):        s.assets_carrier        = None
        if not hasattr(s, "assets_fc_materials"):   s.assets_fc_materials   = None
        # Bootstrap carrier materials from FCMaterials.json if present
        _bootstrap_fc_materials(s, core.journal_dir)
        # Bootstrap fitted module summary from ModulesInfo.json
        _bootstrap_modules_info(s, core.journal_dir)
        self._shiptype_cache: dict[str, str] = {}
        # Per-ShipID loadout cache — persisted to storage, same approach as Inara
        self._ship_loadout_cache: dict = {}
        #: ShipID → the Loadout's own figures (ship_stats_from), newest per ship.
        self._ship_stats_cache: dict = {}

        # ── Step 1: build ShipType→localized name cache from Shipyard.json ────
        # Must happen before any parsing in the background scan thread.
        self._read_shipyard_json()

        # ── Step 2: restore last-known fleet from plugin storage ──────────────
        self._restore_from_storage()

        # ── Step 2b: load persisted CAPI profile (synchronous, no delay) ─────
        # CAPI writes capi_profile.json after every poll. Reading it here gives
        # immediate complete fleet data before the scan thread or CAPI re-poll.
        self._load_capi_profile_from_disk()

        # ── Step 3: scan recent journals for StoredShips/StoredModules ────────
        # Also scans Shipyard journal events to extend the name cache with
        # ships from any station the player has ever visited.
        threading.Thread(target=self._scan_and_refresh, daemon=True,
                         name="assets-scan").start()

        # ── Step 4: read Status.json for initial balance ──────────────────────
        self._read_status_json()

    def _read_shipyard_json(self) -> None:
        """Prime the ShipType→localized name cache from Shipyard.json.

        Shipyard.json is written by the game whenever the player accesses a
        shipyard.  It contains ``ShipType`` and ``ShipType_Localised`` for
        every ship in the price list, giving us authoritative display names
        for newer ships (e.g. ``smallcombat01_nx`` → ``Kestrel Mk II``) that
        may not yet be in our static map.  We cache them in
        ``self._shiptype_cache`` so ``_parse_stored_ships`` and the Loadout
        handler can look them up.
        """
        try:
            path = Path(self.core.journal_dir) / "Shipyard.json"
            if not path.exists():
                return
            data = path.read_text(encoding="utf-8").strip()
            # Shipyard.json is a single multi-line JSON object.
            # Try whole-file parse first; fall back to line-by-line for
            # any journal-format variants (one JSON object per line).
            import json as _json
            def _index_entries(obj):
                for entry in obj.get("PriceList", []):
                    st  = entry.get("ShipType", "").lower()
                    loc = entry.get("ShipType_Localised", "")
                    if st and loc:
                        self._shiptype_cache[st] = loc
                        learn_ship_name(st, loc)
            try:
                _index_entries(_json.loads(data))
            except ValueError:
                for raw_line in data.splitlines():
                    raw_line = raw_line.strip()
                    if not raw_line:
                        continue
                    try:
                        _index_entries(_json.loads(raw_line))
                    except ValueError:
                        pass
        except Exception:
            pass

    def _localised_ship_name(self, ship_type: str) -> str:
        """Return the best display name for a ShipType internal string."""
        # 1. Shipyard.json cache (authoritative, covers newest ships)
        key = ship_type.lower()
        if key in self._shiptype_cache:
            return self._shiptype_cache[key]
        # 2. Static map
        from core.state import normalise_ship_name
        name = normalise_ship_name(ship_type)
        if name:
            return name
        # 3. Fallback: clean up underscores + title-case
        return ship_type.replace("_", " ").strip().title()

    def _load_capi_profile_from_disk(self) -> None:
        """Read persisted CAPI data from disk and populate fleet + carrier state.

        CAPI writes capi_profile.json and capi_fleetcarrier.json after every poll.
        """
        # ── Profile → current ship + stored fleet ─────────────────────────
        try:
            profile_data = self.storage.read_sibling_json("core", "capi_profile.json")
            from core.capi_shape import normalise_profile
            profile_data = normalise_profile(profile_data) if profile_data else profile_data
            if profile_data:
                state = self.core.state
                ship_raw  = profile_data.get("ship")  or {}
                from core.capi_shape import as_map
                ships_raw = as_map(profile_data.get("ships"))

                if ship_raw:
                    ship_type   = ship_raw.get("name", "")
                    ship_type_l = (ship_raw.get("nameLocalized")
                                   or normalise_ship_name(ship_type)
                                   or ship_type)
                    health_obj  = ship_raw.get("health", {})
                    value_obj   = ship_raw.get("value",  {})
                    hf = float(health_obj.get("hull", 1000000))
                    hull_pct = round(hf / 10000) if hf > 1.0 else round(hf * 100)
                    state.assets_current_ship = {
                        "_key":         "current",
                        "current":      True,
                        "ship_id":      ship_raw.get("id"),
                        "type":         ship_type,
                        "type_display": ship_type_l,
                        "name":         ship_raw.get("shipName",  ""),
                        "ident":        ship_raw.get("shipIdent", ""),
                        "system":       (ship_raw.get("starsystem") or {}).get("name", "—"),
                        "value":        value_obj.get("hull", 0),
                        "hull":         hull_pct,
                        "rebuy":        value_obj.get("free", 0),
                        "loadout":      _build_loadout_from_capi_modules(
                                            as_map(ship_raw.get("modules"))),
                        "capi":         True,
                    }

                current_id = (state.assets_current_ship or {}).get("ship_id")
                stored = []
                for sid_str, sv in ships_raw.items():
                    try:    sid = int(sid_str)
                    except: sid = sid_str
                    if sid == current_id:
                        continue
                    val  = sv.get("value") or {}
                    svh  = sv.get("health") or {}
                    svhf = float(svh.get("hull", 1000000))
                    loc  = sv.get("starsystem") or {}
                    stored.append({
                        "_key":         f"ship_{sid}",
                        "ship_id":      sid,
                        "current":      False,
                        "type":         sv.get("name", ""),
                        "type_display": (sv.get("nameLocalized")
                                             or normalise_ship_name(sv.get("name", ""))
                                             or sv.get("name", "")),
                        "name":         sv.get("shipName",  ""),
                        "ident":        sv.get("shipIdent", ""),
                        "system":       loc.get("name", "—") if isinstance(loc, dict) else "—",
                        "value":        val.get("hull", 0),
                        "rebuy":        val.get("free", 0),
                        "hull":         round(svhf / 10000) if svhf > 1.0 else round(svhf * 100),
                        "hot":          False,
                        "loadout":      _build_loadout_from_capi_modules(
                                            as_map(sv.get("modules"))),
                        "capi":         True,
                    })
                if stored:
                    state.assets_stored_ships = stored

                # Commander balance + squadron from CAPI profile
                cmdr = profile_data.get("commander") or {}
                bal = cmdr.get("credits")
                if bal is not None:
                    state.assets_balance = float(bal)
                _cmdr_sq = (profile_data.get("commander") or {}).get("squadron") or {}
                sq = profile_data.get("squadron") or _cmdr_sq
                if sq:
                    state.pilot_squadron_name = sq.get("name", "")
                    state.pilot_squadron_tag = (
                        sq.get("tag") or sq.get("Tag") or sq.get("TAG") or
                        sq.get("shortName") or sq.get("ShortName") or
                        sq.get("shortname") or sq.get("short_name") or ""
                    )
                    state.pilot_squadron_rank = (
                        sq.get("rank") or sq.get("Rank") or
                        sq.get("rankName") or sq.get("currentRankName") or ""
                    )

                else:
                    state.pilot_squadron_name = ""
                    state.pilot_squadron_tag  = ""
                    state.pilot_squadron_rank = ""
                gq = self.core.gui_queue if self.core else None
                if gq:
                    try: gq.put_nowait(("plugin_refresh", "commander"))
                    except Exception: pass

                # NOTE: CAPI launchBays reports wrong fighter type — not used.
        except Exception as exc:
            _dbg.info(f"[assets] fleet from CAPI not applied: {type(exc).__name__}: {exc}")

        # ── Fleet carrier ─────────────────────────────────────────────────
        try:
            fc_data = self.storage.read_sibling_json("core", "capi_fleetcarrier.json")
            if fc_data:
                # Reuse the existing carrier parser.
                carrier = self._parse_carrier_stats_from_capi(fc_data)
                if carrier:
                    self.core.state.assets_carrier = carrier
        except Exception as exc:
            _dbg.info(f"[assets] carrier from CAPI not applied: {type(exc).__name__}: {exc}")

    def _parse_carrier_stats_from_capi(self, fc: dict) -> dict | None:
        """Parse capi_fleetcarrier.json into the assets_carrier state dict."""
        try:
            name_obj  = fc.get("name") or {}
            callsign  = name_obj.get("callsign", "")
            vanity_hex = name_obj.get("filteredVanityName", "")
            # vanityName is hex-encoded ASCII
            try:
                vanity = bytes.fromhex(vanity_hex).decode("ascii").strip()
            except Exception:
                vanity = ""
            cap   = fc.get("capacity") or {}
            fin   = fc.get("finance")  or {}
            mkt   = fc.get("market")   or {}
            svcs  = mkt.get("services") or {}
            tax   = fin.get("service_taxation") or {}

            def _i(v) -> int:
                try:
                    return int(v or 0)
                except (TypeError, ValueError):
                    return 0

            used = (_i(cap.get("cargoForSale")) +
                    _i(cap.get("cargoNotForSale")) +
                    _i(cap.get("cargoSpaceReserved")))
            free = _i(cap.get("freeSpace"))
            balance = _i(fin.get("bankBalance"))
            reserve = _i(fin.get("bankReservedBalance"))

            return {
                "callsign":      callsign,
                "name":          vanity or callsign,
                "system":        fc.get("currentStarSystem", "—"),
                "theme":         fc.get("theme", "—"),
                "carrier_state": fc.get("state", "—"),
                "docking":       fc.get("dockingAccess") or "—",
                "notorious":     bool(fc.get("notoriousAccess", False)),
                "balance":       balance,
                "reserve":       reserve,
                "available":     max(balance - reserve, 0),
                "maintenance":     _i(fin.get("maintenance")),
                "maintenance_wtd": _i(fin.get("maintenanceToDate")),
                "tax_refuel":    tax.get("refuel", 0),
                "tax_repair":    tax.get("repair", 0),
                "tax_rearm":     tax.get("rearm", 0),
                "tax_pioneer":   tax.get("pioneersupplies", 0),
                "fuel":          _i(fc.get("fuel")),
                "debt":          0,
                "cargo_used":    used,
                "cargo_free":    free,
                "cargo_total":   (used + free) or 25_000,
                "cargo_crew":    _i(cap.get("crew")),
                "ship_packs":    _i(cap.get("shipPacks")),
                "module_packs":  _i(cap.get("modulePacks")),
                "micro_total":   _i(cap.get("microresourceCapacityTotal")),
                "micro_free":    _i(cap.get("microresourceCapacityFree")),
                "micro_used":    _i(cap.get("microresourceCapacityUsed")),
                "services":      dict(svcs),
                # CAPI does not expose carrier type; a squadron carrier is
                # rare enough that assuming a fleet carrier is the safer
                # default, and the journal corrects it when CarrierStats fires.
                "carrier_type":  "FleetCarrier",
            }
        except Exception:
            return None

    def _restore_from_storage(self) -> None:
        """Load last-persisted module list from plugin storage."""
        try:
            saved = self.storage.read_json("data.json") or {}
            s = self.core.state
            modules = saved.get("stored_modules")
            if isinstance(modules, list):
                s.assets_stored_modules = modules
            lc = saved.get("ship_loadout_cache")
            if isinstance(lc, dict):
                self._ship_loadout_cache = {
                    int(k): v for k, v in lc.items()
                    if str(k).lstrip("-").isdigit()
                }
            sc = saved.get("ship_stats_cache")
            if isinstance(sc, dict):
                self._ship_stats_cache = {
                    int(k): v for k, v in sc.items()
                    if str(k).lstrip("-").isdigit() and isinstance(v, dict)
                }
        except Exception:
            pass

    def _scan_and_refresh(self) -> None:
        """Rebuild fleet state on startup.

        Additional journal passes collect StoredModules and CarrierStats.
        """
        try:
            journal_dir = Path(self.core.journal_dir)
            state       = self.core.state
            # Every pass below reads the journal index (core/journal_index.py):
            # only the events it wants, the newest SCAN_JOURNALS journals or
            # all of them as before.
            from core.journal_index import index_for, loads as _loads
            idx         = index_for(journal_dir)
            recent      = idx.files()[-SCAN_JOURNALS:]

            # ── Phase 0a: load persisted CAPI fleet ─────────────────────
            # CAPI writes capi/fleet.json after every profile poll.
            # Loading it here gives immediate fleet + full loadouts on startup.
            try:
                # If _load_capi_profile_from_disk already ran, fleet is populated.
                # Skip — nothing to do here.
                pass
            except Exception:
                pass

            # ── Phase 0b: build Shipyard/Shipyard-event name cache ───────
            # Newest journal first, each read forward, as before. Only lines
            # carrying a localized name can teach one.
            for fname in reversed(recent):
                for _f, raw in idx.lines(None, files=(fname,)):
                    if b"_Localised" not in raw:
                        continue
                    try:
                        ev = _loads(raw)
                    except ValueError:
                        continue
                    learn_ship_names_from_event(ev)
                    if ev.get("event") == "Shipyard":
                        for entry in ev.get("PriceList", []):
                            st  = entry.get("ShipType", "").lower()
                            loc = entry.get("ShipType_Localised", "")
                            if st and loc:
                                self._shiptype_cache[st] = loc
                                learn_ship_name(st, loc)

            # ── Phase 1: determine authoritative ShipID set ───────────────────
            # CAPI /profile ships{} is the definitive owned-fleet source.
            # Fall back to the most recent StoredShips journal event when CAPI
            # hasn't polled (disabled / unauthenticated).
            # capi_raw is empty at startup (CAPI polls 10s later).
            # Read capi_profile.json directly so we have the validated
            # roster immediately — same file _load_capi_profile_from_disk used.
            capi_raw = getattr(state, "capi_raw", {})
            from core.capi_shape import as_map
            capi_ships_raw = as_map((capi_raw.get("profile") or {}).get("ships"))
            _capi_profile_data: dict = {}
            if not capi_ships_raw:
                try:
                    _capi_profile_data = self.storage.read_sibling_json("core", "capi_profile.json")
                    capi_ships_raw = as_map(_capi_profile_data.get("ships"))
                except Exception:
                    pass
            capi_owned_ids: set = set()
            if capi_ships_raw:
                for sid_str in capi_ships_raw:
                    try:    capi_owned_ids.add(int(sid_str))
                    except: capi_owned_ids.add(sid_str)

            # Include the ship that was CURRENT at the time of the last CAPI
            # poll. It lives in profile["ship"]["id"], not in ships{}.
            if not _capi_profile_data:
                try:
                    _capi_profile_data = self.storage.read_sibling_json("core", "capi_profile.json")
                except Exception:
                    pass
            _capi_current_sid = (_capi_profile_data.get("ship") or {}).get("id")
            if _capi_current_sid is not None:
                try:    capi_owned_ids.add(int(_capi_current_sid))
                except: capi_owned_ids.add(_capi_current_sid)

            # Supplement with ships from the most recent StoredShips journal event.
            # CAPI may lag by minutes to hours; StoredShips is written in real time.
            if capi_owned_ids:
                _hit = idx.last(("StoredShips",), files=recent)
                if _hit is not None:
                    _sev = _hit[1]
                    for _sect in ("ShipsHere", "ShipsRemote"):
                        for _s in _sev.get(_sect, []):
                            _sid = _s.get("ShipID")
                            if _sid is not None:
                                try:    capi_owned_ids.add(int(_sid))
                                except: capi_owned_ids.add(_sid)

            # ── Phase 2: most recent Loadout → current ship identity ──────────
            current_ship: dict | None = None
            current_sid = None
            for _f, ev in idx.events(("Loadout",), newest_first=True, files=recent):
                if current_ship is not None:
                    break
                if ev.get("event") == "Loadout":
                    sid = ev.get("ShipID")
                    ship_type   = ev.get("Ship", "")
                    ship_type_l = (ev.get("Ship_Localised")
                                   or self._localised_ship_name(ship_type))
                    if ev.get("Ship_Localised") and ship_type:
                        self._shiptype_cache[ship_type.lower()] = ship_type_l
                        learn_ship_name(ship_type, ship_type_l)
                    current_sid = sid
                    # Parse loadout from this event for immediate use
                    _p2_lo = []
                    for _m in (ev.get("Modules") or []):
                        _sl = _m.get("Slot", ""); _it = _m.get("Item", "")
                        if not _sl or not _it: continue
                        _er = _m.get("Engineering") or {}
                        _eng = {}
                        if _er.get("BlueprintName"):
                            _eng = {"BlueprintName": _er["BlueprintName"],
                                    "Level": int(_er.get("Level",0)),
                                    "Quality": float(_er.get("Quality",0)),
                                    "ExperimentalEffect": _er.get("ExperimentalEffect",""),
                                    "Modifiers": _er.get("Modifiers") or []}
                        _p2_lo.append({"slot": _sl, "name_internal": _it,
                                        "name_display": normalise_module_name(_it),
                                        "on": bool(_m.get("On",True)),
                                        "priority": int(_m.get("Priority",0)),
                                        "value": int(_m.get("Value",0)),
                                        "engineering": _eng})
                    current_ship = {
                        "_key":         "current",
                        "ship_id":      sid,
                        "current":      True,
                        "type":         ship_type,
                        "type_display": ship_type_l,
                        "name":         ev.get("ShipName", ""),
                        "ident":        ev.get("ShipIdent", ""),
                        "system":       getattr(state, "pilot_system", None) or "—",
                        "value":        ev.get("HullValue", 0),
                        "rebuy":        ev.get("Rebuy", 0),
                        "hull":         100,
                        "hot":          False,
                        "loadout":      _p2_lo,
                    }
                    break

            if current_ship is not None:
                state.assets_current_ship = current_ship

            # ── Phase 2b: populate loadout cache from journal history ─────────
            # Scan all Loadout events (newest-first, one per ShipID) and cache
            # the fitted modules. Skips ships already in cache.
            # This is the same data Inara accumulates over time.
            # Scan ALL journals (uncapped) — ships not boarded recently need
            # their Loadout event found wherever it appears in history.
            # Ships already in the persistent cache are skipped immediately.
            # Only look for loadouts for ships we know we currently own.
            # capi_owned_ids is the validated roster from Frontier's servers.
            # If CAPI is unavailable, scan for any ShipID (fallback behavior).
            _target_sids = (capi_owned_ids | ({int(current_sid)} if current_sid else set()))\
                           if capi_owned_ids else None
            # seen_sids: already have loadout for these — skip
            seen_sids: set = set(self._ship_loadout_cache.keys())
            seen_stats: set = set(self._ship_stats_cache.keys())
            for _f, ev in idx.events(("Loadout",), newest_first=True):
                ev_sid = ev.get("ShipID")
                if ev_sid is None:
                    continue
                ev_sid_i = int(ev_sid)
                if ev_sid_i not in seen_stats and (
                        _target_sids is None or ev_sid_i in _target_sids):
                    seen_stats.add(ev_sid_i)
                    self._ship_stats_cache[ev_sid_i] = ship_stats_from(ev)
                if ev_sid_i in seen_sids:
                    continue  # already have loadout for this ship
                if _target_sids is not None and ev_sid_i not in _target_sids:
                    continue  # not in our validated roster — skip
                seen_sids.add(ev_sid_i)
                _mods = ev.get("Modules") or []
                _lo = []
                for _m in _mods:
                    _slot = _m.get("Slot", "")
                    _item = _m.get("Item", "")
                    if not _slot or not _item:
                        continue
                    _er = _m.get("Engineering") or {}
                    _eng = {}
                    if _er.get("BlueprintName"):
                        _eng = {
                            "BlueprintName":      _er["BlueprintName"],
                            "Level":              int(_er.get("Level", 0)),
                            "Quality":            float(_er.get("Quality", 0)),
                            "ExperimentalEffect": _er.get("ExperimentalEffect", ""),
                            "Modifiers":          _er.get("Modifiers") or [],
                        }
                    _lo.append({
                        "slot":          _slot,
                        "name_internal": _item,
                        "name_display":  normalise_module_name(_item),
                        "on":            bool(_m.get("On", True)),
                        "priority":      int(_m.get("Priority", 0)),
                        "value":         int(_m.get("Value", 0)),
                        "engineering":   _eng,
                    })
                if _lo:
                    self._ship_loadout_cache[ev_sid_i] = _lo
            # Prune cache of sold/disposed ships (CAPI is authoritative roster)
            if capi_owned_ids:
                # Add current ship to the valid set
                valid_ids = capi_owned_ids | ({int(current_sid)} if current_sid else set())
                orphans = [k for k in self._ship_loadout_cache if k not in valid_ids]
                for k in orphans:
                    del self._ship_loadout_cache[k]
                for k in [k for k in self._ship_stats_cache if k not in valid_ids]:
                    del self._ship_stats_cache[k]
            else:
                # CAPI unavailable: prune against the most recent StoredShips event.
                # Prevents sold ships from accumulating in the persistent cache.
                stored_ids: set = set()
                if current_sid is not None:
                    stored_ids.add(int(current_sid) if isinstance(current_sid, int)
                                   else current_sid)
                _hit = idx.last(("StoredShips",), files=recent)
                if _hit is not None:
                    ev = _hit[1]
                    for section in ("ShipsHere", "ShipsRemote"):
                        for s in ev.get(section, []):
                            sid = s.get("ShipID")
                            if sid is not None:
                                try:    stored_ids.add(int(sid))
                                except: stored_ids.add(sid)
                if stored_ids:
                    orphans = [k for k in self._ship_loadout_cache
                               if k not in stored_ids]
                    for k in orphans:
                        del self._ship_loadout_cache[k]
            # Persist any newly-discovered loadouts (and pruning)
            self._save_to_storage()

            # ── Phase 3: build stored fleet ───────────────────────────────────
            # Source A: CAPI ships{} — authoritative set, enriched by journal.
            # Source B (fallback): most recent StoredShips journal event.
            loadout_by_id: dict = {}

            if capi_owned_ids:
                # Build complete ships from CAPI — includes fitted loadout.
                for sid_str, sv in capi_ships_raw.items():
                    try:    sid = int(sid_str)
                    except: sid = sid_str
                    if sid == current_sid:
                        continue
                    ship_type = sv.get("name", "")
                    disp = sv.get("nameLocalized") or self._localised_ship_name(ship_type)
                    loc  = sv.get("starsystem") or {}
                    sys_n = loc.get("name", "—") if isinstance(loc, dict) else "—"
                    val  = sv.get("value") or {}
                    sv_h = sv.get("health") or {}
                    sv_hr = float(sv_h.get("hull", 1000000))
                    hull_pct = round(sv_hr / 10000) if sv_hr > 1.0 else round(sv_hr * 100)
                    sv_loadout = []
                    for sl, sm in (sv.get("modules") or {}).items():
                        mi = sm.get("name", "")
                        disp_m = (str(normalise_module_name(mi)) if is_known_module(mi)
                                  else (sm.get("nameLocalized") or normalise_module_name(mi)))
                        eng_raw = sm.get("engineering") or {}
                        eng = {}
                        if eng_raw.get("BlueprintName"):
                            eng = {
                                "BlueprintName": eng_raw["BlueprintName"],
                                "Level":         int(eng_raw.get("Level", 0)),
                                "ExperimentalEffect": eng_raw.get("ExperimentalEffect", ""),
                                "Modifiers":     eng_raw.get("Modifiers") or [],
                            }
                        sv_loadout.append({
                            "slot": sl, "name_internal": mi, "name_display": disp_m,
                            "on": bool(sm.get("on", True)),
                            "priority": int(sm.get("priority", 0)),
                            "value": int(sm.get("value", 0)),
                            "engineering": eng,
                        })
                    loadout_by_id[sid] = {
                        "_key":         f"ship_{sid}",
                        "ship_id":      sid,
                        "current":      False,
                        "type":         ship_type,
                        "type_display": disp,
                        "name":         sv.get("shipName",  ""),
                        "ident":        sv.get("shipIdent", ""),
                        "system":       sys_n,
                        "value":        val.get("hull", 0),
                        "rebuy":        val.get("free", 0),
                        "hull":         hull_pct,
                        "hot":          False,
                        "loadout":      sv_loadout,
                    }

                # Ships in capi_owned_ids that have no entry in capi_ships_raw
                # (e.g. the ship that was current at CAPI poll time and has since
                # been swapped out, or ships added from StoredShips journal scan)
                # need to be built from journal StoredShips data.
                _jonly = capi_owned_ids - {int(k) for k in capi_ships_raw} - (
                    {int(current_sid)} if current_sid is not None else set()
                )
                if _jonly:
                    for _f2, _ev2 in idx.events(("StoredShips",), newest_first=True,
                                                files=recent):
                        if not _jonly:
                            break
                        if _ev2.get("event") == "StoredShips":
                            for _sect2 in ("ShipsHere", "ShipsRemote"):
                                for _s2 in _ev2.get(_sect2, []):
                                    _sid2 = _s2.get("ShipID")
                                    if _sid2 is None:
                                        continue
                                    try:    _sid2_i = int(_sid2)
                                    except: _sid2_i = _sid2
                                    if _sid2_i in _jonly:
                                        _st2 = _s2.get("ShipType", "")
                                        _disp2 = (_s2.get("ShipType_Localised")
                                                  or self._localised_ship_name(_st2))
                                        loadout_by_id[_sid2_i] = {
                                            "_key":         f"ship_{_sid2_i}",
                                            "ship_id":      _sid2_i,
                                            "current":      False,
                                            "type":         _st2,
                                            "type_display": _disp2,
                                            "name":         _s2.get("Name", ""),
                                            "ident":        _s2.get("Ident", ""),
                                            "system":       _s2.get("StarSystem", "—"),
                                            "value":        _s2.get("Value", 0),
                                            "hot":          _s2.get("Hot", False),
                                            "loadout":      self._ship_loadout_cache.get(
                                                                _sid2_i, []),
                                        }
                                        _jonly.discard(_sid2_i)
                # Fallback: most recent StoredShips event only
                # The newest StoredShips of each journal, newest journal
                # first, until one names a ship.
                _done_files: set = set()
                for _f, ev in idx.events(("StoredShips",), newest_first=True, files=recent):
                    if loadout_by_id:
                        break
                    if _f in _done_files:
                        continue
                    _done_files.add(_f)
                    if ev.get("event") == "StoredShips":
                        for section in ("ShipsHere", "ShipsRemote"):
                            for s in ev.get(section, []):
                                sid = s.get("ShipID")
                                if sid is None or sid == current_sid:
                                    continue
                                ship_type = s.get("ShipType", "")
                                disp = (s.get("ShipType_Localised")
                                        or self._localised_ship_name(ship_type))
                                loadout_by_id[sid] = {
                                    "_key":         f"ship_{sid}",
                                    "ship_id":      sid,
                                    "current":      False,
                                    "type":         ship_type,
                                    "type_display": disp,
                                    "name":         s.get("Name", ""),
                                    "ident":        s.get("Ident", ""),
                                    "system":       s.get("StarSystem", "—"),
                                    "value":        s.get("Value", 0),
                                    "hot":          s.get("Hot", False),
                                    "loadout":      self._ship_loadout_cache.get(int(sid) if isinstance(sid, int) else sid, []),
                                }

            # ── Phase 4: enrich stored ships from journal StoredShips ─────────
            # (Adds location/hot when CAPI was the roster source)
            _hit = idx.last(("StoredShips",), files=recent)
            if _hit is not None:
                ev = _hit[1]
                for section in ("ShipsHere", "ShipsRemote"):
                    for s in ev.get(section, []):
                        sid = s.get("ShipID")
                        if sid in loadout_by_id:
                            if loadout_by_id[sid]["system"] == "—":
                                loadout_by_id[sid]["system"] = s.get("StarSystem", "—")
                            loadout_by_id[sid]["hot"] = s.get("Hot", False)
                            if not loadout_by_id[sid].get("ident"):
                                loadout_by_id[sid]["ident"] = s.get("Ident", "")
                            # Apply cached loadout if not already present
                            if not loadout_by_id[sid].get("loadout"):
                                _cached = self._ship_loadout_cache.get(
                                    int(sid) if isinstance(sid, int) else sid, [])
                                if _cached:
                                    loadout_by_id[sid]["loadout"] = _cached

            # ── Phase 5: StoredModules + CarrierStats ─────────────────────────
            # StoredModules only fires when the player opens outfitting —
            # this could be in any journal, not just recent ones.
            found_modules = False
            found_fleet = found_squad = False
            # Every journal, newest first — StoredModules may be old. The
            # newest CarrierStats of each type: fleet and squadron carrier.
            for _f, ev in idx.events(("StoredModules", "CarrierStats"), newest_first=True):
                if found_modules and found_fleet and found_squad:
                    break
                name = ev.get("event")
                if not found_modules and name == "StoredModules":
                    state.assets_stored_modules = self._parse_stored_modules(ev)
                    found_modules = True
                elif name == "CarrierStats":
                    parsed = self._parse_carrier_stats(ev)
                    squad = bool(parsed and "Squadron" in str(parsed.get("carrier_type", "")))
                    if squad and not found_squad:
                        state.assets_squadron_carrier = parsed
                        found_squad = True
                    elif not squad and not found_fleet:
                        state.assets_carrier = parsed
                        found_fleet = True
            # A squadron carrier kept as the fleet carrier by earlier versions.
            fc = getattr(state, "assets_carrier", None) or {}
            if "Squadron" in str(fc.get("carrier_type", "")):
                if not getattr(state, "assets_squadron_carrier", None):
                    state.assets_squadron_carrier = fc
                state.assets_carrier = None

            # Commit: prefer the CAPI-loaded roster (set by
            # _load_capi_profile_from_disk). If it exists, apply loadout cache
            # + journal location/hot to those ships.
            existing = state.assets_stored_ships
            if existing:
                # Patch existing CAPI-sourced ships with loadout + journal data
                for ship in existing:
                    sid = ship.get("ship_id")
                    if sid is None:
                        continue
                    sid_i = int(sid) if isinstance(sid, int) else sid
                    # Sanitize type_display — if it looks like an unprocessed
                    # internal name (contains "_" with no spaces, e.g. "type9_military")
                    # refresh it through the localization pipeline.
                    td = ship.get("type_display", "")
                    # Re-localise if type_display looks like an unprocessed internal name.
                    # Catches two patterns CAPI can produce:
                    #   "Type9_Military"  — has underscore, no spaces (existing check)
                    #   "Smallnx01"       — no underscore, no spaces, mixed-case (new)
                    # We attempt re-localisation whenever there are no spaces AND the
                    # display value differs from what _localised_ship_name would produce.
                    if td and " " not in td.strip():
                        refreshed = self._localised_ship_name(ship.get("type", ""))
                        if refreshed and refreshed != td:
                            ship["type_display"] = refreshed
                    # Apply loadout from cache if ship has none
                    if not ship.get("loadout"):
                        ship["loadout"] = self._ship_loadout_cache.get(sid_i, [])
                    # Apply location/hot from journal scan if available
                    journal_ship = loadout_by_id.get(sid_i)
                    if journal_ship:
                        if ship.get("system", "—") == "—" and journal_ship.get("system", "—") != "—":
                            ship["system"] = journal_ship["system"]
                        if journal_ship.get("hot"):
                            ship["hot"] = True
                        if not ship.get("ident") and journal_ship.get("ident"):
                            ship["ident"] = journal_ship["ident"]
            else:
                # No CAPI data — use journal-sourced roster
                state.assets_stored_ships = list(loadout_by_id.values())

            # Sanitize current ship type_display with the same logic applied to
            # stored ships above. Catches cases where
            # _load_capi_profile_from_disk or a stale capi_profile.json left a
            # raw internal name (e.g. "Type9_Military") in assets_current_ship.
            _cur = state.assets_current_ship
            if _cur:
                _td = _cur.get("type_display", "")
                if _td and " " not in _td.strip():
                    _refreshed = self._localised_ship_name(_cur.get("type", ""))
                    if _refreshed and _refreshed != _td:
                        _cur["type_display"] = _refreshed

            self._save_to_storage()
        except Exception:
            pass

        gq = self.core.gui_queue if self.core else None
        if gq:
            gq.put(("plugin_refresh", "assets"))

    def loadout_for(self, ship_id) -> list:
        """The fitted modules last seen on a ship, from its newest Loadout;
        [] when none has been seen."""
        try:
            sid = int(ship_id)
        except (TypeError, ValueError):
            return []
        cur = getattr(self.core.state, "assets_current_ship", None) or {}
        if cur.get("ship_id") is not None and int(cur["ship_id"]) == sid and cur.get("loadout"):
            return list(cur["loadout"])
        return list(self._ship_loadout_cache.get(sid) or [])

    def ship_stats(self, ship_id) -> dict:
        """The Loadout's own figures for a ship (ship_stats_from), from its
        newest Loadout; {} when none has been seen."""
        try:
            return dict(self._ship_stats_cache.get(int(ship_id)) or {})
        except (TypeError, ValueError):
            return {}

    def _parse_stored_ships(self, event: dict) -> list:
        ships = []
        for section in ("ShipsHere", "ShipsRemote"):
            for s in event.get(section, []):
                ship_type = s.get("ShipType", "")
                disp = (s.get("ShipType_Localised")
                        or self._localised_ship_name(ship_type))
                name   = s.get("Name", "")
                ident  = s.get("Ident", "")
                key    = f"{s.get('ShipID', '')}_{ship_type}"
                ships.append({
                    "_key":         key,
                    "ship_id":      s.get("ShipID"),    # used to dedupe vs current ship
                    "current":      False,
                    "type":         ship_type,
                    "type_display": disp,
                    "name":         name,
                    "ident":        ident,
                    # ShipsHere are at the station the event is from, and
                    # carry no system of their own.
                    "system":       (s.get("StarSystem") or
                                     (event.get("StarSystem") if section == "ShipsHere"
                                      else None) or "—"),
                    "station":      (event.get("StationName", "") if section == "ShipsHere"
                                     else ""),
                    "in_transit":   bool(s.get("InTransit")),
                    "value":        s.get("Value", 0),
                    "hot":          s.get("Hot", False),
                })
        return ships

    def _parse_stored_modules(self, event: dict) -> list:
        mods = []
        for i, m in enumerate(event.get("Items", [])):
            internal = m.get("Name", "")
            # normalise_module_name produces "8A Shield Generator" (with
            # size/class). Name_Localised only gives "Shield Generator" (no
            # size/class).
            _norm = normalise_module_name(internal)
            _loc  = m.get("Name_Localised", "")
            # Use the normalized name when EDLD knows the module; otherwise the
            # game's own name.
            disp = str(_norm) if is_known_module(internal) else (_loc or _norm)
            system = m.get("StarSystem", "—")
            key    = f"{i}_{internal}_{system}"
            # StoredModules journal uses flat EngineerModifications/Level/Quality fields
            # (NOT a nested "Engineering" dict like Loadout uses)
            eng = {}
            bp = m.get("EngineerModifications", "")
            if bp:
                eng["BlueprintName"] = bp
                lv = m.get("Level")
                if lv is not None: eng["Level"] = int(lv)
                qu = m.get("Quality")
                if qu is not None: eng["Quality"] = round(float(qu), 2)
            mods.append({
                "_key":         key,
                "name_internal":internal,
                "name_display": disp,
                "slot":         m.get("Slot", "") or internal,
                "storage_slot": m.get("StorageSlot", 0),
                "system":       system,
                "mass":         m.get("Mass", 0.0),
                "value":        m.get("BuyPrice", m.get("Value", 0)),
                "hot":          m.get("Hot", False),
                "engineering":  eng,
            })
        return mods

    # ── Carrier jump lifecycle ────────────────────────────────────────────────
    #
    # A scheduled jump locks the carrier down for roughly fifteen minutes:
    # nobody can dock, and anyone aboard is going wherever it goes.  That is
    # worth a notification whether or not the commander is watching the
    # carrier's own panel, so all three transitions go out through the alerts
    # component, which puts them in the Alerts window and emits them to the
    # terminal and Discord at their configured level.
    #
    # The events themselves are thin.  CarrierJumpRequest names the
    # destination and departure time but not the carrier; CarrierJumpCancelled
    # names neither; and completion arrives as CarrierLocation when the
    # commander is elsewhere or CarrierJump when aboard — and when aboard,
    # both fire, about a minute apart.  So the pending jump is tracked here
    # and cleared by whichever completion event lands first.

    #: Journal spelling → readable carrier kind.
    _CARRIER_KIND = {
        "FleetCarrier":    "Fleet carrier",
        "SquadronCarrier": "Squadron carrier",
    }

    def _carrier_by_id(self, carrier_id, state) -> dict | None:
        """Find the fleet or squadron carrier matching an id, or None."""
        if carrier_id is None:
            return None
        for carrier in (getattr(state, "assets_carrier", None),
                        getattr(state, "assets_squadron_carrier", None)):
            if carrier and str(carrier.get("carrier_id", "")) == str(carrier_id):
                return carrier
        return None

    def _carrier_label(self, carrier_id, state, carrier_type: str = "") -> str:
        """"NAME (IDENT)" for a carrier, falling back as data allows."""
        carrier = self._carrier_by_id(carrier_id, state)
        if carrier:
            name = str(carrier.get("name") or "").strip()
            ident = str(carrier.get("callsign") or "").strip()
            if name and ident:
                return f"{name} ({ident})"
            if name or ident:
                return name or ident
        return self._CARRIER_KIND.get(str(carrier_type), "Carrier")

    @staticmethod
    def _fmt_countdown(seconds: float) -> str:
        """Render a departure countdown as "15m 49s" / "1h 12m"."""
        seconds = max(int(seconds), 0)
        hours, rem = divmod(seconds, 3600)
        minutes, secs = divmod(rem, 60)
        if hours:
            return f"{hours}h {minutes:02d}m"
        if minutes:
            return f"{minutes}m {secs:02d}s"
        return f"{secs}s"

    def _departure_in(self, event: dict) -> tuple[str, str]:
        """Return (countdown text, departure clock time) for a jump request.

        Journal timestamps are UTC.  Printing that clock time raw made the
        figure meaningless to anyone not running on UTC — it read as neither
        their wall clock nor a duration.  The clock time now follows the same
        ``UseUTC`` setting as every other time EDLD prints, and is labeled so
        it cannot be mistaken for part of the countdown.
        """
        departure = str(event.get("DepartureTime") or "")
        stamp = str(event.get("timestamp") or "")
        if not departure:
            return "", ""
        fmt = "%Y-%m-%dT%H:%M:%SZ"
        try:
            dep_dt = datetime.strptime(departure, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            return "", ""
        try:
            now_dt = datetime.strptime(stamp, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            now_dt = None

        countdown = (self._fmt_countdown((dep_dt - now_dt).total_seconds())
                     if now_dt else "")

        use_utc = bool((getattr(self.core, "app_settings", None) or {}).get("UseUTC"))
        local = dep_dt if use_utc else dep_dt.astimezone()
        return countdown, local.strftime("%H:%M") + (" UTC" if use_utc else "")

    def _alerts(self):
        return self.core._plugins.get("alerts")

    def _notify_carrier(self, level_key: str, emoji: str, text: str) -> None:
        """Route a carrier notification through the alerts component."""
        alerts = self._alerts()
        if alerts is not None:
            try:
                alerts.push_external(emoji, text, loglevel=level_key,
                                     sigil="*  CARR")
                return
            except Exception:
                pass
        try:
            self.core.emitter.emit(
                msg_term=text, msg_discord=f"**{text}**", emoji=emoji,
                sigil="*  CARR",
                loglevel=int(self.core.notify_levels.get(level_key, 3)),
            )
        except Exception:
            pass

    def _schedule_carrier_jump(self, event: dict, state) -> None:
        carrier_id = event.get("CarrierID")
        destination = str(event.get("SystemName") or "—")
        body = str(event.get("Body") or "")
        countdown, clock = self._departure_in(event)

        self._pending_jumps[str(carrier_id)] = {
            "system": destination,
            "body": body,
            "departure": event.get("DepartureTime", ""),
            "carrier_type": event.get("CarrierType", ""),
        }

        # Replaying history at startup must not fire notifications for jumps
        # that resolved long ago; the pending entry above is still recorded so
        # a jump scheduled before launch still reports its arrival.
        if getattr(state, "in_preload", False):
            return

        label = self._carrier_label(carrier_id, state, event.get("CarrierType", ""))
        where = f"{destination} ({body})" if body else destination
        when = f" in {countdown}" if countdown else ""
        at = f" (departs {clock})" if clock else ""
        self._notify_carrier(
            "CarrierJumpScheduled", "🛰️",
            f"{label} JUMP SCHEDULED to {where}{when}{at}")

    def _cancel_carrier_jump(self, event: dict, state) -> None:
        carrier_id = event.get("CarrierID")
        pending = self._pending_jumps.pop(str(carrier_id), None)

        if getattr(state, "in_preload", False):
            return

        label = self._carrier_label(carrier_id, state, event.get("CarrierType", ""))
        destination = (pending or {}).get("system") or ""
        where = f" to {destination}" if destination else ""
        self._notify_carrier(
            "CarrierJumpCancelled", "🛑",
            f"{label} JUMP CANCELED{where}")

    def _complete_carrier_jump(self, carrier_id, arrived: str, state,
                               event: dict) -> None:
        """Report an arrival, but only for the jump that was actually pending.

        When the commander is aboard, both CarrierLocation and CarrierJump
        fire for the same arrival about a minute apart.
        """
        key = str(carrier_id)
        pending = self._pending_jumps.get(key)
        if pending is None:
            return

        destination = str(pending.get("system") or "")
        if destination and arrived and arrived != "—":
            if arrived.strip().casefold() != destination.strip().casefold():
                return          # a status update from somewhere else

        if not self._past_departure(pending, event):
            return              # still counting down

        self._pending_jumps.pop(key, None)
        # The five-minute cooldown runs from the arrival.
        from core import carrier_time as _ct
        arrived_at = _ct.parse_ts(event.get("timestamp"))
        carrier = self._carrier_by_id(carrier_id, state) or (
            state.assets_carrier if event.get("event") == "CarrierJump" else None)
        if carrier is not None and arrived_at:
            carrier["cooldown_until"] = arrived_at + _ct.COOLDOWN_S
        if getattr(state, "in_preload", False):
            return
        if carrier is not None and arrived_at:
            self._announce_ready(carrier_id, arrived_at + _ct.COOLDOWN_S, state,
                                 pending.get("carrier_type", ""))

        label = self._carrier_label(carrier_id, state,
                                    pending.get("carrier_type", ""))
        final = arrived if arrived and arrived != "—" else destination or "—"
        self._notify_carrier(
            "CarrierJumpComplete", "✅",
            f"{label} JUMP COMPLETE — arrived at {final}")

    def _announce_ready(self, carrier_id, until: float, state, carrier_type: str) -> None:
        """Say when the carrier can jump again."""
        import threading
        import time as _time
        delay = until - _time.time()
        if delay <= 0 or delay > 600:
            return
        label = self._carrier_label(carrier_id, state, carrier_type)

        def _fire():
            self._notify_carrier("CarrierJumpComplete", "🛰️", f"{label} ready to jump")
            try:
                if self.core.gui_queue:
                    self.core.gui_queue.put(("plugin_refresh", "assets"))
            except Exception:
                pass
        t = threading.Timer(delay, _fire)
        t.daemon = True
        t.start()

    def _check_upkeep(self, carrier: dict | None, state) -> None:
        """Warn, once a week, when the balance will not cover the upkeep due
        within two days."""
        import time as _time
        from core import carrier_time as _ct
        from core.emit import fmt_credits as _fc
        if not carrier or getattr(state, "in_preload", False):
            return
        short = _ct.upkeep_short(carrier)
        due = _ct.next_upkeep()
        left = due.timestamp() - _time.time()
        week = due.strftime("%Y-%m-%d")
        if not short or left > 2 * 86400 or getattr(self, "_upkeep_warned", "") == week:
            return
        self._upkeep_warned = week
        self._notify_carrier(
            "CarrierUpkeep", "💸",
            f"{self._carrier_label(carrier.get('carrier_id'), state)}: upkeep due in "
            f"{_ct.fmt_left(left)} — balance {_fc(short)} short")

    @staticmethod
    def _past_departure(pending: dict, event: dict) -> bool:
        """Has the scheduled departure time passed?"""
        departure = str(pending.get("departure") or "")
        stamp = str(event.get("timestamp") or "")
        if not departure or not stamp:
            return True
        fmt = "%Y-%m-%dT%H:%M:%SZ"
        try:
            return datetime.strptime(stamp, fmt) >= datetime.strptime(departure, fmt)
        except ValueError:
            return True

    def _parse_carrier_stats(self, event: dict) -> dict:
        """Extract display-relevant fields from a CarrierStats journal event."""
        fin   = event.get("Finance", {})
        space = event.get("SpaceUsage", {})

        # Services: journal gives a list of {"Name": ..., "Active": bool}
        raw_svcs = event.get("Services", [])
        services = {}
        if isinstance(raw_svcs, list):
            for svc in raw_svcs:
                k = svc.get("Name", "")
                if k:
                    services[k] = "ok" if svc.get("Active", False) else "unavailable"

        total_cap = space.get("TotalCapacity", 0)
        free_sp   = space.get("FreeSpace", 0)

        return {
            # Identity
            "carrier_id":    event.get("CarrierID"),
            "callsign":      event.get("Callsign", "—"),
            "name":          event.get("Name", "—"),
            "theme":         event.get("Theme", "—"),
            "system":        event.get("CurrentStarSystem", "—"),
            # Fuel
            "fuel":          event.get("FuelLevel", 0),   # 0–1000 tritium
            # Operational state (not in journal — CAPI fills this)
            "carrier_state": "—",
            # Access
            "docking":       event.get("DockingAccess",   "—"),
            "notorious":     event.get("AllowNotorious",  False),
            # Finance
            "balance":       fin.get("CarrierBalance",    0),
            "reserve":       fin.get("ReserveBalance",    0),
            "available":     fin.get("AvailableBalance",  0),
            "reserve_pct":   fin.get("ReservePercent",    0),
            "tax_refuel":    fin.get("TaxRate_Refuel",    0),
            "tax_repair":    fin.get("TaxRate_Repair",    0),
            "tax_rearm":     fin.get("TaxRate_Rearm",     0),
            "tax_pioneer":   fin.get("TaxRate_Pioneer",   0),
            # Cargo
            "cargo_total":   total_cap,
            "cargo_used":    total_cap - free_sp,
            "cargo_free":    free_sp,
            # Pack storage
            "ship_packs":    space.get("ShipPacks",       0),
            "module_packs":  space.get("ModulePacks",     0),
            # Micro-resources
            "micro_total":   space.get("MicroresourceCapacityTotal", 0),
            "micro_free":    space.get("MicroresourceCapacityFree",  0),
            "micro_used":    space.get("MicroresourceCapacityUsed",  0),
            # Services
            "services":      services,
            # Carrier type — determines decommission value
            "carrier_type":  event.get("CarrierType", "FleetCarrier"),
            # When the game wrote it (the Career tab's stale check)
            "reported":      event.get("timestamp", ""),
        }

    def _save_to_storage(self) -> None:
        """Persist module list and per-ship loadout cache to plugin storage."""
        try:
            s = self.core.state
            self.storage.write_json({
                "stored_modules":     getattr(s, "assets_stored_modules", []),
                "ship_loadout_cache": {str(k): v for k, v in self._ship_loadout_cache.items()},
                "ship_stats_cache":   {str(k): v for k, v in self._ship_stats_cache.items()},
            }, "data.json")
        except Exception:
            pass

    def _read_status_json(self) -> None:
        """Read Balance from Status.json on startup."""
        try:
            path = Path(self.core.journal_dir) / "Status.json"
            if path.exists():
                data = json.loads(path.read_text(encoding="utf-8"))
                bal = data.get("Balance")
                if bal is not None:
                    self.core.state.assets_balance = float(bal)
        except Exception:
            pass


    def _carrier_hold_event(self, ev: str, event: dict, state) -> None:
        """state.assets_carrier_hold (companion API snapshot) ± transfers and
        market trades while docked at the own carrier (MarketID == CarrierID)."""
        if ev == "Docked" or (ev == "Location" and event.get("Docked")):
            self._docked_market = event.get("MarketID")
            return
        if ev == "Location":
            self._docked_market = None
            return
        if ev == "Undocked":
            self._docked_market = None
            return
        own = (getattr(state, "assets_carrier", None) or {}).get("carrier_id")
        hold = getattr(state, "assets_carrier_hold", None)
        if own is None or hold is None or str(getattr(self, "_docked_market", "")) != str(own):
            return
        moves: list[tuple[str, int]] = []
        if ev == "CargoTransfer":
            for t in event.get("Transfers", []) or []:
                n = int(t.get("Count", 0) or 0)
                sign = {"tocarrier": 1, "toship": -1}.get(t.get("Direction", ""), 0)
                moves.append((str(t.get("Type", "")).lower(), sign * n))
        else:
            n = int(event.get("Count", 0) or 0)
            moves.append((str(event.get("Type", "")).lower(), n if ev == "MarketSell" else -n))
        for key, n in moves:
            if key and n:
                hold[key] = max(0, hold.get(key, 0) + n)
                if not hold[key]:
                    hold.pop(key)
        gq = self.core.gui_queue
        if gq:
            gq.put(("plugin_refresh", "assets"))

    def on_event(self, event: dict, state) -> None:
        core = self.core
        gq   = core.gui_queue
        ev   = event.get("event")

        if ev in ("Docked", "Undocked", "Location", "CargoTransfer", "MarketBuy", "MarketSell"):
            self._carrier_hold_event(ev, event, state)
            return

        match ev:

            case "LoadGame":
                # LoadGame contains Balance
                bal = event.get("Credits")
                if bal is not None:
                    state.assets_balance = float(bal)
                if gq: gq.put(("plugin_refresh", "assets"))

            case "Commander":
                # Some versions carry balance here too
                bal = event.get("Credits")
                if bal is not None:
                    state.assets_balance = float(bal)
                if gq: gq.put(("plugin_refresh", "assets"))

            case "Statistics":
                # Bank_Account.Current_Wealth is TOTAL wealth — liquid credits +
                # value of all ships + modules + carrier balance.  It must NOT be
                # used as the liquid credit balance.  We store it separately so the
                # wallet tab can display it as "Net Worth" for context.
                bank = event.get("Bank_Account", {})
                total = bank.get("Current_Wealth")
                if total is not None:
                    state.assets_total_wealth = float(total)
                if gq: gq.put(("plugin_refresh", "assets"))

            case "Loadout":
                ship_type   = event.get("Ship", "")
                ship_type_l = (event.get("Ship_Localised")
                               or self._localised_ship_name(ship_type)
                               or ship_type)
                # If localized name still looks like an internal string (no spaces),
                # force it through the static map.
                if ship_type_l and " " not in ship_type_l.strip():
                    _fixed = self._localised_ship_name(ship_type)
                    if _fixed:
                        ship_type_l = _fixed
                # Prime the name cache — only from the game's own name.
                if event.get("Ship_Localised") and ship_type:
                    self._shiptype_cache[ship_type.lower()] = event["Ship_Localised"]
                # Parse fitted modules with engineering for popover display
                _raw_mods = event.get("Modules") or []
                _loadout  = []
                for _m in _raw_mods:
                    _slot = _m.get("Slot", "")
                    _item = _m.get("Item", "")
                    if not _slot or not _item:
                        continue
                    _eng_raw = _m.get("Engineering") or {}
                    _eng = {}
                    if _eng_raw.get("BlueprintName"):
                        _eng["BlueprintName"] = _eng_raw["BlueprintName"]
                        _eng["Level"]         = int(_eng_raw.get("Level", 0))
                        _eng["Quality"]       = float(_eng_raw.get("Quality", 0))
                        if _eng_raw.get("ExperimentalEffect"):
                            _eng["ExperimentalEffect"] = _eng_raw["ExperimentalEffect"]
                        _eng["Modifiers"] = _eng_raw.get("Modifiers") or []
                    _loadout.append({
                        "slot":          _slot,
                        "name_internal": _item,
                        "name_display":  normalise_module_name(_item),
                        "on":            bool(_m.get("On", True)),
                        "priority":      int(_m.get("Priority", 0)),
                        "value":         int(_m.get("Value", 0)),
                        "engineering":   _eng,
                    })
                # Before replacing current ship, apply its cached loadout
                # to its entry in stored_ships (it's about to become stored).
                _prev_id = (state.assets_current_ship or {}).get("ship_id")
                _new_sid = event.get("ShipID")
                if _prev_id is not None and _prev_id != _new_sid:
                    _prev_lo = self._ship_loadout_cache.get(int(_prev_id), [])
                    for _s in getattr(state, "assets_stored_ships", []):
                        if _s.get("ship_id") == _prev_id:
                            _s["loadout"] = _prev_lo
                            break
                state.assets_current_ship = {
                    "_key":         "current",
                    "current":      True,
                    "ship_id":      _new_sid,
                    "type":         ship_type,
                    "type_display": ship_type_l,
                    "name":         event.get("ShipName", ""),
                    "ident":        event.get("ShipIdent", ""),
                    "system":       getattr(state, "pilot_system", None) or "—",
                    "value":        event.get("HullValue", 0) + event.get("ModulesValue", 0),
                    "rebuy":        event.get("Rebuy", 0),
                    "hull":         100,
                    "loadout":      _loadout,
                }
                # Cache this loadout by ShipID — persists across sessions
                if _new_sid is not None:
                    self._ship_stats_cache[int(_new_sid)] = ship_stats_from(event)
                if _new_sid is not None and _loadout:
                    self._ship_loadout_cache[int(_new_sid)] = _loadout
                if _new_sid is not None:
                    self._save_to_storage()
                if gq: gq.put(("plugin_refresh", "assets"))

            case "StoredShips":
                # StoredShips lists every ship in every storage location
                # (ShipsHere + ShipsRemote) — it is authoritative and complete.
                incoming = {
                    d["ship_id"]: d
                    for d in self._parse_stored_ships(event)
                    if d.get("ship_id") is not None
                }
                current_id = (getattr(state, "assets_current_ship", None) or {}).get("ship_id")
                existing   = {
                    d["ship_id"]: d
                    for d in getattr(state, "assets_stored_ships", [])
                    if d.get("ship_id") is not None
                }
                # Build the new list: authoritative incoming + current ship entry
                # (if present in existing and not already in incoming).
                result = dict(incoming)
                if current_id is not None and current_id not in result and current_id in existing:
                    result[current_id] = existing[current_id]
                state.assets_stored_ships = list(result.values())
                self._save_to_storage()
                if gq: gq.put(("plugin_refresh", "assets"))

            case "StoredModules":
                state.assets_stored_modules = self._parse_stored_modules(event)
                self._save_to_storage()
                if gq: gq.put(("plugin_refresh", "assets"))

            case "ShipyardSwap" | "ModuleRetrieve" | "ModuleStore" | "ModuleBuy" | "ModuleSell" | "ModuleSwap":
                # No direct state change — StoredModules / Loadout follow immediately.
                # Refresh the tab titles so Ships(N) / Modules(N) counts stay current.
                if gq: gq.put(("plugin_refresh", "assets"))

            case "ShipyardSell":
                # Remove the sold ship from the loadout cache immediately so it
                # doesn't reappear at the next roster refresh.
                sell_id = event.get("SellShipID")
                if sell_id is not None:
                    try:    sell_id_i = int(sell_id)
                    except: sell_id_i = sell_id
                    self._ship_loadout_cache.pop(sell_id_i, None)
                    self._ship_stats_cache.pop(sell_id_i, None)
                    # Remove from in-memory stored fleet
                    state.assets_stored_ships = [
                        s for s in getattr(state, "assets_stored_ships", [])
                        if s.get("ship_id") not in (sell_id, sell_id_i)
                    ]
                    # Remove from persisted capi_profile.json so the ship
                    # does not reappear on the next restart before a fresh
                    # CAPI poll overwrites the file.
                    try:
                        profile = self.storage.read_sibling_json("core", "capi_profile.json")
                        if profile:
                            from core.capi_shape import as_map
                            ships = as_map(profile.get("ships"))
                            for key in list(ships.keys()):
                                try:
                                    if int(key) in (sell_id, sell_id_i):
                                        del ships[key]
                                except (ValueError, TypeError):
                                    if key in (str(sell_id), str(sell_id_i)):
                                        del ships[key]
                            profile["ships"] = ships
                            self.storage.write_sibling_json("core", "capi_profile.json", profile)
                    except Exception:
                        pass
                    self._save_to_storage()
                if gq: gq.put(("plugin_refresh", "assets"))

            case "CarrierStats":
                # CarrierType distinguishes a personal fleet carrier from a
                # squadron one.
                parsed = self._parse_carrier_stats(event)
                squad = bool(parsed and "Squadron" in str(parsed.get("carrier_type", "")))
                prev = (state.assets_squadron_carrier if squad else state.assets_carrier) or {}
                # A fresh CarrierStats knows nothing of the jump cooldown or
                # the companion API's upkeep figure; keep what was known.
                if parsed:
                    for k in ("cooldown_until", "maintenance", "maintenance_wtd"):
                        if prev.get(k) and not parsed.get(k):
                            parsed[k] = prev[k]
                if squad:
                    state.assets_squadron_carrier = parsed
                else:
                    state.assets_carrier = parsed
                self._check_upkeep(parsed, state)
                if gq: gq.put(("plugin_refresh", "assets"))

            case "FCMaterials":
                # Fired when the player opens the FC commodity screen.
                # Mirrors the FCMaterials.json bootstrap format exactly.
                items = event.get("Items", [])
                if isinstance(items, list):
                    state.assets_fc_materials = [
                        {
                            "name":       i.get("Name", ""),
                            "name_local": i.get("Name_Localised") or i.get("Name", ""),
                            "price":      int(i.get("Price",    0)),
                            "stock":      int(i.get("Stock",    0)),
                            "demand":     int(i.get("Demand",   0)),
                            "buy_order":  bool(i.get("BuyOrder", False)),
                        }
                        for i in items if i.get("Name")
                    ]
                    if gq: gq.put(("plugin_refresh", "assets"))

            case "CarrierDecommission":
                # Carrier has been sold/decommissioned — clear all carrier state.
                # CarrierID tells us which one; without it, clear the fleet
                # carrier, which is the one a lone commander will have.
                cid = event.get("CarrierID")
                squadron = state.assets_squadron_carrier or {}
                if cid and str(squadron.get("carrier_id", "")) == str(cid):
                    state.assets_squadron_carrier = None
                    self._save_to_storage()
                    if gq: gq.put(("plugin_refresh", "assets"))
                    return
                state.assets_carrier = None
                self._save_to_storage()
                if gq: gq.put(("plugin_refresh", "assets"))

            case "CarrierJump":
                # The arrival event, fired only when the commander is aboard.
                arrived = (event.get("StarSystem")
                           or event.get("SystemName") or "—")
                if state.assets_carrier is not None:
                    state.assets_carrier["system"] = arrived
                # CarrierJump identifies the carrier by MarketID.
                self._complete_carrier_jump(
                    event.get("MarketID"), arrived, state, event)
                if gq: gq.put(("plugin_refresh", "assets"))

            case "CarrierJumpRequest":
                self._schedule_carrier_jump(event, state)
                if gq: gq.put(("plugin_refresh", "assets"))

            case "CarrierJumpCancelled":
                # Carries only CarrierType and CarrierID — nothing about where
                # the carrier was headed — so the pending jump recorded at
                # request time is the only source for that.
                self._cancel_carrier_jump(event, state)
                if gq: gq.put(("plugin_refresh", "assets"))

            case "CarrierLocation":
                # Fires periodically as a status event, not only after a jump,
                # so it is only treated as an arrival when a jump is actually
                # pending for that carrier.
                cid = event.get("CarrierID")
                arrived = event.get("StarSystem") or "—"
                carrier = self._carrier_by_id(cid, state)
                if carrier is not None and arrived != "—":
                    carrier["system"] = arrived
                self._complete_carrier_jump(cid, arrived, state, event)
                if gq: gq.put(("plugin_refresh", "assets"))

            case "CarrierFinance":
                if state.assets_carrier is not None:
                    fin = event.get("Finance", {})
                    if fin.get("CarrierBalance")  is not None: state.assets_carrier["balance"]     = fin["CarrierBalance"]
                    if fin.get("ReserveBalance")  is not None: state.assets_carrier["reserve"]     = fin["ReserveBalance"]
                    if fin.get("AvailableBalance") is not None: state.assets_carrier["available"]  = fin["AvailableBalance"]
                    if fin.get("ReservePercent")  is not None: state.assets_carrier["reserve_pct"] = fin["ReservePercent"]
                    self._check_upkeep(state.assets_carrier, state)
                if gq: gq.put(("plugin_refresh", "assets"))


# ── Helpers ───────────────────────────────────────────────────────────────────


# ── FCMaterials JSON helpers ───────────────────────────────────────────────────

def _bootstrap_fc_materials(state, journal_dir) -> None:
    """Bootstrap fleet carrier materials from FCMaterials.json on startup."""
    if journal_dir is None:
        return
    import json as _json
    from pathlib import Path as _Path
    import builtins as _bi
    path = _Path(journal_dir) / "FCMaterials.json"
    try:
        data = _json.load(_bi.open(path, encoding="utf-8"))
    except Exception:
        return
    items = data.get("Items", [])
    if isinstance(items, list) and items:
        state.assets_fc_materials = [
            {
                "name":      i.get("Name", ""),
                "name_local": i.get("Name_Localised") or i.get("Name", ""),
                "price":     int(i.get("Price",  0)),
                "stock":     int(i.get("Stock",  0)),
                "demand":    int(i.get("Demand", 0)),
                "buy_order": bool(i.get("BuyOrder", False)),
            }
            for i in items if i.get("Name")
        ]

# ── ModulesInfo JSON helpers ───────────────────────────────────────────────────

def _bootstrap_modules_info(state, journal_dir) -> None:
    """Bootstrap lightweight fitted module list from ModulesInfo.json on startup.
    Only used before CAPI poll and Loadout event arrive; superseded by capi_loadout.
    """
    if journal_dir is None:
        return
    import json as _json
    from pathlib import Path as _Path
    import builtins as _bi
    path = _Path(journal_dir) / "ModulesInfo.json"
    try:
        data = _json.load(_bi.open(path, encoding="utf-8"))
    except Exception:
        return
    modules = data.get("Modules", [])
    if isinstance(modules, list) and modules:
        # Store as {slot: {name, power, priority}} for quick access
        fitted = {}
        for m in modules:
            slot = m.get("Slot", "")
            if slot:
                fitted[slot] = {
                    "name":     m.get("Item", ""),
                    "power":    float(m.get("Power", 0.0)),
                    "priority": int(m.get("Priority", 0)),
                }
        if fitted and not getattr(state, "capi_loadout", None):
            state.capi_loadout = fitted

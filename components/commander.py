"""components/commander.py — Commander, ship, location, and powerplay state.

Owns: pilot_*, pp_*, ship_*, in_game, pilot_mode, location tracking.
"""

import re

from core.plugin_loader import BasePlugin
from core.state import RANK_NAMES
from data.ships import SRV_TYPE_NAMES, is_suit, resolve_vehicle_name, srv_type_id, suit_display
from core.emit import Terminal


def _read_nav_route_json(journal_dir) -> list | None:
    """Read NavRoute.json from the journal directory.

    Returns the Route list on success, or None if the file is absent,
    unreadable, or contains an empty/cleared route.
    """
    import json as _json
    from pathlib import Path as _Path
    try:
        p = _Path(journal_dir) / "NavRoute.json"
        if not p.exists():
            return None
        data = _json.loads(p.read_text(encoding="utf-8"))
        route = data.get("Route") or []
        return route if route else None
    except Exception:
        return None


def _docked_record(event: dict) -> dict | None:
    """Where the commander is docked: system, station, market id, type."""
    if not event.get("StationName"):
        return None
    return {"system": event.get("StarSystem") or "",
            "station": event.get("StationName") or "",
            "market_id": event.get("MarketID"),
            "type": event.get("StationType") or "",
            "address": event.get("SystemAddress")}


class CommanderPlugin(BasePlugin):
    PLUGIN_NAME    = "commander"
    PLUGIN_DISPLAY = "Commander"
    PLUGIN_DESCRIPTION = "Commander identity, ship vitals, location, ranks, and PowerPlay status."
    PLUGIN_VERSION = "1.0.0"

    SUBSCRIBED_EVENTS = [
        "Fileheader",             # a game launch: closes the last session
        "Commander", "LoadGame", "Rank", "Progress", "Reputation",
        "SquadronStartup", "JoinedSquadron", "SquadronCreated",   # core/squadron.py
        "SquadronPromotion", "SquadronDemotion", "LeftSquadron",
        "KickedFromSquadron", "DisbandedSquadron",
        "Location", "Docked", "Undocked",
        "FSDJump", "SupercruiseEntry", "SupercruiseExit",
        "CarrierJump",            # aboard a carrier that jumps: a new system
        "ApproachBody", "LeaveBody",   # the body, while in supercruise
        "ShipyardSwap", "Loadout",
        "Powerplay", "PowerplayJoin", "PowerplayLeave",
        "PowerplayDefect", "PowerplayRank", "PowerplayMerits",
        "VehicleSwitch", "Shutdown", "Music",
        "NavRoute",
        "EngineerProgress",
        "ReservoirReplenished",   # fuel level updates
        "HullDamage",             # player ship/SRV hull integrity updates
        "RepairAll",              # ship repaired — hull to 100%
        "RepairPartial",          # station repair — hull to 100%
        "ShieldState",            # shield up/down — ship or suit
        "LaunchSRV",              # player entered SRV
        "DockSRV",                # player returned to ship from SRV
        "LaunchVessel",           # ... the Nomad: "VesselType" for "SRVType"
        "DockVessel",
        "Disembark",              # player went on foot
        "Embark",                 # player entered SRV or ship from on foot
        "SuitLoadout",            # suit and loadout name when on foot
        "SwitchSuitLoadout",      # ... and when the commander changes them
    ]

    # Default grid placement (legacy)
    DEFAULT_COL    = 0
    DEFAULT_ROW    = 0
    DEFAULT_WIDTH  = 8
    DEFAULT_HEIGHT = 6

    def on_load(self, core) -> None:
        super().on_load(core)
        core.register_block(self, priority=10)
        # Read current fuel level from Status.json so the block shows a value
        # immediately on startup rather than waiting for the first refuel event.
        self._read_status_json(core)
        # Load persisted home location
        self._load_home_location()
        # True once a live (post-preload) Location or FSDJump event has updated
        # pilot_star_pos.  Prevents displaying a stale preload position as the
        # "current" position for the home distance calculation.
        self._star_pos_live: bool = False

    # ── Home location ──────────────────────────────────────────────────────────

    def _load_home_location(self) -> None:
        """Load persisted home location from plugin storage."""
        data = self.storage.read_json("data.json")
        self._home_name:     str        = data.get("name", "")
        self._home_system:   str        = data.get("system", "")
        self._home_star_pos: list | None = data.get("star_pos")  # [x, y, z] or None

    def get_home_location(self) -> dict | None:
        """Return the stored home location dict or None if not set."""
        if not self._home_name:
            return None
        return {
            "name":     self._home_name,
            "system":   self._home_system,
            "star_pos": self._home_star_pos,
        }

    def set_home_location(self, name: str, system: str, star_pos: list | None) -> None:
        """Persist and activate a new home location."""
        self._home_name     = name
        self._home_system   = system
        self._home_star_pos = star_pos
        self.storage.write_json({
            "name":     name,
            "system":   system,
            "star_pos": star_pos,
        }, "data.json")
        gq = self.core.gui_queue if self.core else None
        if gq:
            try: gq.put_nowait(("cmdr_update", None))
            except Exception: pass

    def clear_home_location(self) -> None:
        """Clear the home location."""
        self._home_name     = ""
        self._home_system   = ""
        self._home_star_pos = None
        self.storage.write_json({}, "data.json")

    def home_distance_ly(self, current_star_pos: list | None) -> float | None:
        """Return distance in ly from current position to home, or None if
        either position is unknown or the current position has not yet been
        confirmed by a live (post-preload) Location or FSDJump event.
        """
        import math
        if not self._star_pos_live:
            return None
        if not self._home_star_pos or not current_star_pos:
            return None
        dx = current_star_pos[0] - self._home_star_pos[0]
        dy = current_star_pos[1] - self._home_star_pos[1]
        dz = current_star_pos[2] - self._home_star_pos[2]
        return math.sqrt(dx*dx + dy*dy + dz*dz)

    def _read_status_json(self, core) -> None:
        """Read the fuel and pips from Status.json for immediate display on startup."""
        import json
        from pathlib import Path
        try:
            path = Path(core.journal_dir) / "Status.json"
            if path.exists():
                data = json.loads(path.read_text(encoding="utf-8"))
                fuel = data.get("Fuel") or {}
                main = fuel.get("FuelMain")
                # In an SRV or on foot this is that vehicle's tank, not the ship's.
                in_vehicle = (bool(int(data.get("Flags", 0) or 0) & 0x04000000)
                              or bool(int(data.get("Flags2", 0) or 0) & 0x1))
                if main is not None and not in_vehicle:
                    core.state.fuel_current = float(main)
                res = fuel.get("FuelReservoir")
                if isinstance(res, (int, float)) and not in_vehicle:
                    core.state.fuel_reservoir = round(float(res), 2)
                pips = data.get("Pips")
                if (isinstance(pips, list) and len(pips) == 3 and not in_vehicle
                        and all(isinstance(x, int) for x in pips)):
                    core.state.ship_pips = list(pips)
        except Exception:
            pass

    def _close_session_if_over(self, state, logtime) -> bool:
        """End the last session if it ended SESSION_GAP_MINUTES or more ago.

        Returns whether the session was ended.
        """
        from core.state import SESSION_GAP_MINUTES
        shutdown_ts = getattr(state, "last_shutdown_time", None)
        if not shutdown_ts or not logtime:
            return False
        gap = (logtime - shutdown_ts).total_seconds() / 60
        if gap < SESSION_GAP_MINUTES:
            return False
        core = self.core
        for provider in getattr(core, "session_providers", []):
            try:
                provider.on_session_reset()
            except Exception:
                pass
        try:
            core.plugin_call("session_stats", "on_new_session", gap)
        except Exception:
            pass
        return True

    # ── surface vehicles ─────────────────────────────────────────────────
    # Launch and dock events name the vehicle and its ID; Embark carries only
    # the ID, so the ID names it there.

    @property
    def _vehicle_ids(self) -> dict:
        ids = self.__dict__.get("_vehicle_id_map")
        if ids is None:
            ids = self.__dict__["_vehicle_id_map"] = {}
        return ids

    def _note_vehicle_id(self, vid, raw, localised) -> None:
        if vid is not None and (raw or localised):
            self._vehicle_ids[vid] = (str(raw or "").lower(), localised or "")

    @staticmethod
    def _board_vehicle(state, raw, localised) -> None:
        state.vessel_mode = "srv"
        state.srv_type_id = srv_type_id(raw) or str(raw or "").lower()
        state.srv_type    = resolve_vehicle_name(raw, localised) or "SRV"
        state.srv_hull    = 100

    def on_event(self, event: dict, state) -> None:
        core    = self.core
        gq      = core.gui_queue
        ev      = event.get("event")
        logtime = event.get("_logtime")

        match ev:
            case "Fileheader" if int(event.get("part", 1) or 1) == 1:
                # A new launch of the game. If the last session ended long
                # enough ago, it is over now, not at the next LoadGame: the
                # commander can sit at the main menu for hours, and until a
                # mode is picked the dashboard would go on showing the last
                # session as this one, its rates divided by every hour since.
                if self._close_session_if_over(state, logtime):
                    state.last_shutdown_time = None

            case "Commander":
                if not state.pilot_name:
                    state.pilot_name = event.get("Name")
                fid = event.get("FID", "")
                if fid and not state.pilot_fid:
                    state.pilot_fid = fid
                    from core.state import set_active_fid
                    set_active_fid(fid)

            case "Rank" | "Progress":
                from core import ranks as _ranks
                _ranks.apply(state, event)

            case ("SquadronStartup" | "JoinedSquadron" | "SquadronCreated"
                  | "SquadronPromotion" | "SquadronDemotion" | "LeftSquadron"
                  | "KickedFromSquadron" | "DisbandedSquadron"):
                from core import squadron as _squadron
                _squadron.apply(state, event)
                if gq: gq.put(("cmdr_update", None))

            case "Reputation":
                # Major faction standing 0-100 floats from Journal.
                # Stored as-is; display layer formats as percentages.
                rep = {}
                for faction in ("Federation", "Empire", "Alliance", "Independent"):
                    val = event.get(faction)
                    if val is not None:
                        rep[faction] = float(val)
                if rep:
                    if not state.pilot_reputation:
                        state.pilot_reputation = {}
                    state.pilot_reputation.update(rep)
                    if gq: gq.put(("cmdr_update", None))

            case "LoadGame":
                state.crew_active    = False
                state.in_game        = True
                state.in_supercruise = False
                state.offline_since_mono = None
                state.last_offline_alert = None
                state.output_suspended   = False   # back in the game: speak again
                # Resuming a save while in a surface vehicle reports the
                # *vehicle* here — "Ship": "MEV_Rhino" — with ShipName and
                # ShipIdent blank.
                raw_ship = str(event.get("Ship", "") or "")
                # Resuming on foot names the *suit* the same way — "Ship":
                # "ExplorationSuit_Class3", and for some suits a Ship_Localised
                # the game never translated, "$ExplorationSuit_Class1_Name;" —
                # which became the ship's type beside the last ship's name:
                # "PROCURATOR (AN-PRO) · $ExplorationSuit_Class1_Name;".
                on_foot = is_suit(raw_ship)
                if raw_ship.lower() in SRV_TYPE_NAMES:
                    self._board_vehicle(state, raw_ship, event.get("Ship_Localised"))
                elif not on_foot:
                    state.pilot_ship = (event.get("Ship_Localised")
                                        or event.get("Ship"))
                fid = event.get("FID", "")
                if fid and not state.pilot_fid:
                    state.pilot_fid = fid
                    from core.state import set_active_fid
                    set_active_fid(fid)
                core.active_session.fuel_check_time  = 0
                core.active_session.fuel_check_level = 0
                # A new session if the last one ended long enough ago —
                # normally already decided at this launch's Fileheader.
                self._close_session_if_over(state, logtime)
                state.last_shutdown_time = None
                if event.get("ShipName"):  state.ship_name  = event["ShipName"]
                # Only claim they are in the ship when LoadGame actually said
                # so.  Resuming in a surface vehicle sets vessel_mode above,
                # and no LaunchSRV follows to correct a wrong guess here.
                if on_foot:
                    state.vessel_mode  = "on_foot"
                    state.srv_type     = ""
                    state.srv_type_id  = ""
                    state.suit_name    = suit_display(raw_ship, event.get("Ship_Localised"))
                elif state.vessel_mode != "srv":
                    state.vessel_mode  = "ship"
                    state.srv_type     = ""
                    state.srv_type_id  = ""
                    state.srv_hull     = 100
                if not on_foot:
                    state.suit_name = ""
                state.suit_loadout = ""
                state.suit_shields = True
                if event.get("ShipIdent"): state.ship_ident = event["ShipIdent"]
                # LoadGame carries FuelLevel (current) and FuelCapacity (tank
                # max). Set both immediately so the fuel display is correct on
                # login without waiting for the first ReservoirReplenished or
                # Loadout.
                lg_fuel = event.get("FuelLevel")
                if lg_fuel is not None and state.vessel_mode == "ship":
                    state.fuel_current = float(lg_fuel)
                lg_cap = event.get("FuelCapacity")
                if lg_cap is not None:
                    cap_main = (lg_cap["Main"] if isinstance(lg_cap, dict)
                                else float(lg_cap))
                    if cap_main >= 2:
                        state.fuel_tank_size = cap_main
                if "GameMode" in event:
                    state.pilot_mode = (
                        "Private Group" if event["GameMode"] == "Group"
                        else event["GameMode"]
                    )
                if gq: gq.put(("vessel_update", None))
                # Rank and Progress come after LoadGame: until they have,
                # the rank is left out rather than shown as "None +None%".
                from core.ranks import combat_rank_text
                _rank = combat_rank_text(state)
                cmdrinfo = (
                    f"{state.suit_name if on_foot else state.pilot_ship} / "
                    f"{state.pilot_mode}" + (f" / {_rank}" if _rank else "")
                )
                core.emitter.emit(
                    msg_term=f"CMDR {state.pilot_name} ({cmdrinfo})",
                    msg_discord=f"**CMDR {state.pilot_name}** ({cmdrinfo})",
                    emoji="👤", sigil="-  INFO",
                    timestamp=event.get("_logtime"),
                    loglevel=2,
                )

            case "ReservoirReplenished":
                # Commander owns fuel state: level, tank size, and burn rate.
                fuel_main = event.get("FuelMain")
                state.fuel_current = fuel_main
                # Burn rate: rolling estimate from consecutive events.
                # No session_start_time guard — just needs two events.
                ses = core.active_session
                if (
                    fuel_main is not None
                    and ses.fuel_check_time
                    and logtime > ses.fuel_check_time
                ):
                    fuel_time = (logtime - ses.fuel_check_time).total_seconds()
                    if fuel_time > 0:
                        consumed = ses.fuel_check_level - fuel_main
                        fuel_hour = 3600 / fuel_time * consumed
                        if fuel_hour > 0:
                            state.fuel_burn_rate = fuel_hour
                if fuel_main is not None:
                    ses.fuel_check_time  = logtime
                    ses.fuel_check_level = fuel_main
                if gq: gq.put(("cmdr_update", None))

            case "Loadout":
                # More fuel than the new tank holds is the last ship's: a swap
                # writes no fuel level, so until Status.json or a refuel says,
                # it is unknown.
                _main = float((event.get("FuelCapacity") or {}).get("Main") or 0)
                if (state.fuel_current is not None and _main >= 2
                        and state.fuel_current > _main + 0.01):
                    state.fuel_current = None
                state.fuel_tank_size = (
                    event["FuelCapacity"]["Main"]
                    if event["FuelCapacity"]["Main"] >= 2 else 64
                )
                state.ship_name  = event.get("ShipName") or None
                state.ship_ident = event.get("ShipIdent") or None
                # Range: unladen, just enough fuel for one jump.  The route
                # views and the plotters work the real range out from it.
                state.ship_max_jump_range = event.get("MaxJumpRange") or None
                state.ship_unladen_mass   = event.get("UnladenMass") or None
                from core.route_view import booster_ly
                state.ship_fsd_booster_ly = booster_ly(event.get("Modules") or [])
                state.ship_fsd_item = next(
                    (str(m.get("Item") or "").lower() for m in event.get("Modules") or []
                     if m.get("Slot") == "FrameShiftDrive"), None)
                # The drive's own figures: range at any fuel and cargo, fuel
                # per jump, and what Spansh's exact plotter needs.
                from core import fsd as _fsd
                state.ship_drive = _fsd.from_loadout(event)
                state.ship_has_scoop = any(
                    "fuelscoop" in str(m.get("Item") or "").lower()
                    for m in event.get("Modules") or [])
                state.ship_id = event.get("ShipID")
                items = [str(m.get("Item") or "").lower() for m in event.get("Modules") or []]
                # "int_multidronecontrol_miningv2_size5_class5" → "mining".
                state.ship_limpet_controllers = sorted({
                    re.sub(r"v\d+$", "", m.group(1))
                    for m in (re.search(r"dronecontrol_([a-z0-9]+)", i) for i in items) if m})
                state.ship_has_refinery = any(i.startswith("int_refinery") for i in items)
                hh = event.get("HullHealth")
                if hh is not None:
                    state.ship_hull = round(hh * 100)
                if gq: gq.put(("vessel_update", None))

            case "ShieldState":
                shields_up = bool(event.get("ShieldsUp"))
                if state.vessel_mode == "on_foot":
                    state.suit_shields = shields_up
                else:
                    state.ship_shields            = shields_up
                    state.ship_shields_recharging = not shields_up
                if gq: gq.put(("vessel_update", None))

            case "HullDamage" if event.get("PlayerPilot") and not event.get("Fighter"):
                if state.vessel_mode == "srv":
                    state.srv_hull = round(event["Health"] * 100)
                else:
                    state.ship_hull = round(event["Health"] * 100)
                if gq: gq.put(("vessel_update", None))

            case "RepairAll" | "RepairPartial":
                state.ship_hull = 100
                if gq: gq.put(("vessel_update", None))

            case "LaunchSRV" | "LaunchVessel":
                raw = event.get("SRVType") or event.get("VesselType") or ""
                loc = event.get("SRVType_Localised") or event.get("VesselType_Localised")
                self._note_vehicle_id(event.get("ID"), raw, loc)
                if event.get("PlayerControlled", True):
                    self._board_vehicle(state, raw, loc)
                if gq: gq.put(("vessel_update", None))

            case "DockSRV" | "DockVessel":
                self._note_vehicle_id(event.get("ID"),
                                      event.get("SRVType") or event.get("VesselType") or "",
                                      event.get("SRVType_Localised") or event.get("VesselType_Localised"))
                state.vessel_mode = "ship"
                state.srv_type    = ""
                state.srv_type_id = ""
                state.srv_hull    = 100
                if gq: gq.put(("vessel_update", None))

            case "Disembark":
                if not event.get("Taxi"):
                    state.vessel_mode  = "on_foot"
                    state.suit_shields = True
                    if gq: gq.put(("vessel_update", None))

            case "Embark":
                if event.get("SRV"):
                    raw, loc = self._vehicle_ids.get(event.get("ID"),
                                                     (state.srv_type_id, state.srv_type))
                    if raw or loc:
                        self._board_vehicle(state, raw, loc)
                    else:
                        state.vessel_mode = "srv"
                elif not event.get("Taxi"):
                    state.vessel_mode  = "ship"
                    state.suit_name    = ""
                    state.suit_loadout = ""
                if gq: gq.put(("vessel_update", None))

            case "SuitLoadout" | "SwitchSuitLoadout":
                state.suit_name    = suit_display(event.get("SuitName"),
                                                  event.get("SuitName_Localised"))
                state.suit_loadout = event.get("LoadoutName", "")
                state.suit_loadout_id = str(event.get("LoadoutID", "") or "")
                state.suit_type = str(event.get("SuitName", "") or "").lower()
                if gq: gq.put(("vessel_update", None))

            case "VehicleSwitch":
                to = event.get("To", "")
                if to == "Fighter":      state.cmdr_in_slf = True
                elif to == "Mothership": state.cmdr_in_slf = False
                if gq:
                    gq.put(("vessel_update", None))
                    gq.put(("slf_update",    None))

            case "Music" if event.get("MusicTrack") == "MainMenu":
                state.in_game = False
                # Exiting to the main menu ends the play session just as a
                # Shutdown does; if the commander picks a mode again within
                # the gap threshold it simply continues.
                state.last_shutdown_time = logtime
                import time
                if state.offline_since_mono is None:
                    state.offline_since_mono = time.monotonic()
                core.emitter.emit(
                    msg_term="Exited to main menu",
                    emoji="🚪", sigil="-  INFO",
                    timestamp=event.get("_logtime"), loglevel=2,
                )


            case "EngineerProgress":
                # Full engineer list fires at every login — authoritative source
                engineers = event.get("Engineers", [])
                if engineers:
                    parsed = []
                    for e in engineers:
                        name  = e.get("Engineer", "")
                        rank  = e.get("Rank")           # int or None
                        prog  = e.get("Progress", "")   # "Unlocked"/"Invited"/"Known"/etc.
                        rprog = e.get("RankProgress")   # 0-100 or None
                        if not name:
                            continue
                        parsed.append({
                            "name":           name,
                            "rank":           rank,
                            "progress":       rprog,
                            "progress_stage": prog,
                            "unlocked":       rank is not None,
                        })
                    if parsed:
                        state.pilot_engineer_ranks = parsed
                if gq: gq.put(("cmdr_update", None))

            case "NavRoute":
                # Full route plotted — read NavRoute.json for waypoints
                route = _read_nav_route_json(self.core.journal_dir)
                if route is not None:
                    state.nav_route = route
                elif event.get("Route"):
                    state.nav_route = event["Route"]
                if gq: gq.put(("vessel_update", None))

            case "Shutdown":
                state.in_game = False
                state.last_shutdown_time = logtime
                import time
                if state.offline_since_mono is None:
                    state.offline_since_mono = time.monotonic()
                core.emitter.emit(
                    msg_term="Quit to desktop",
                    emoji="🛑", sigil="-  INFO",
                    timestamp=event.get("_logtime"), loglevel=2,
                )

            case "ShipyardSwap":
                state.pilot_ship = (
                    event.get("ShipType_Localised") or event["ShipType"].title()
                )
                # Clear fuel burn rate — old ship's consumption is irrelevant —
                # and the fuel level, which was the old ship's: the swap does
                # not say the new one's (Status.json and refuels do).
                state.fuel_burn_rate = None
                state.fuel_current = None
                core.active_session.fuel_check_time  = 0
                core.active_session.fuel_check_level = 0
                core.emitter.emit(
                    msg_term=f"Swapped ship to {state.pilot_ship}",
                    emoji="🚢", sigil="-  SHIP",
                    timestamp=event.get("_logtime"), loglevel=2,
                )

            case "Powerplay":
                if event.get("Power"):             state.pp_power        = event["Power"]
                if event.get("Rank") is not None:  state.pp_rank         = event["Rank"]
                if event.get("Merits") is not None: state.pp_merits_total = event["Merits"]
                if gq: gq.put(("cmdr_update", None))

            case "PowerplayJoin":
                state.pp_power = event.get("Power"); state.pp_rank = 1
                if gq: gq.put(("cmdr_update", None))

            case "PowerplayLeave":
                state.pp_power = state.pp_rank = state.pp_merits_total = None
                if gq: gq.put(("cmdr_update", None))

            case "PowerplayDefect":
                state.pp_power = event.get("ToPower"); state.pp_rank = 1
                if gq: gq.put(("cmdr_update", None))

            case "PowerplayRank":
                state.pp_rank = event.get("Rank")
                if gq: gq.put(("cmdr_update", None))

            case "PowerplayMerits":
                if event.get("TotalMerits") is not None:
                    state.pp_merits_total = event["TotalMerits"]
                    if gq: gq.put(("cmdr_update", None))
                if event.get("Power") and not state.pp_power:
                    state.pp_power = event["Power"]

            case "Location":
                if event.get("StarSystem"): state.pilot_system = event["StarSystem"]
                if event.get("StarPos"):
                    state.pilot_star_pos = list(event["StarPos"])
                    # Location always reflects the player's actual current position
                    # (it fires at login/zone transition, not during historical replay).
                    self._star_pos_live = True
                if event.get("Body"):
                    state.pilot_body = event["Body"] if event.get("Docked") is False else None
                state.docked_at = _docked_record(event) if event.get("Docked") else None
                if event.get("Docked") and event.get("StationName"):
                    state.pilot_body = event["StationName"]
                elif event.get("Docked") and not event.get("StationName"):
                    state.pilot_body = None
                # Harvest local faction standings
                factions = event.get("Factions", [])
                if factions:
                    minor_rep = {}
                    for f in factions:
                        name = f.get("Name") or f.get("FactionName")
                        val  = f.get("MyReputation")
                        if name and val is not None:
                            minor_rep[name] = float(val)
                    if minor_rep:
                        state.pilot_minor_reputation = minor_rep
                # On foot when the game began, or after a crash: no
                # Disembark says so, but Location does.
                if event.get("OnFoot") and state.vessel_mode != "on_foot":
                    state.vessel_mode = "on_foot"
                    if gq: gq.put(("vessel_update", None))
                # Rejoining after dying on foot puts the commander back in the
                # ship: a Location without OnFoot, and no Embark.
                elif (not event.get("OnFoot") and not event.get("Taxi")
                      and state.vessel_mode == "on_foot"):
                    state.vessel_mode = "ship"
                    if gq: gq.put(("vessel_update", None))
                if gq: gq.put(("cmdr_update", None))

            case "Docked":
                if event.get("StationName"): state.pilot_body   = event["StationName"]
                if event.get("StarSystem"):  state.pilot_system = event["StarSystem"]
                state.docked_at = _docked_record(event)
                if gq: gq.put(("cmdr_update", None))

            case "Undocked":
                state.pilot_body = None
                state.docked_at = None
                if gq: gq.put(("cmdr_update", None))

            case "FSDJump":
                state.pilot_system   = event.get("StarSystem", state.pilot_system)
                state.pilot_body     = None
                state.docked_at      = None
                if event.get("StarPos"):
                    state.pilot_star_pos = list(event["StarPos"])
                    if not state.in_preload:
                        self._star_pos_live = True
                # Update fuel display — FuelLevel is accurate post-jump
                fuel_level = event.get("FuelLevel")
                if fuel_level is not None:
                    state.fuel_current = float(fuel_level)
                if gq: gq.put(("vessel_update", None))
                # Harvest local faction standings for the Rep tab
                factions = event.get("Factions", [])
                if factions:
                    minor_rep = {}
                    for f in factions:
                        name = f.get("Name") or f.get("FactionName")
                        val  = f.get("MyReputation")
                        if name and val is not None:
                            minor_rep[name] = float(val)
                    if minor_rep:
                        state.pilot_minor_reputation = minor_rep
                if gq: gq.put(("cmdr_update", None))
                core.emitter.emit(
                    msg_term=f"FSD jump to {event['StarSystem']}",
                    emoji="🌌", sigil=">  JUMP",
                    timestamp=event.get("_logtime"), loglevel=2,
                )
                state.sessionend()

            case "CarrierJump":
                state.pilot_system = event.get("StarSystem", state.pilot_system)
                state.docked_at = _docked_record(event) if event.get("Docked") else None
                if event.get("Docked") and event.get("StationName"):
                    state.pilot_body = event["StationName"]
                else:
                    state.pilot_body = event.get("Body") or None
                if event.get("StarPos"):
                    state.pilot_star_pos = list(event["StarPos"])
                    if not state.in_preload:
                        self._star_pos_live = True
                factions = event.get("Factions", [])
                if factions:
                    minor_rep = {}
                    for f in factions:
                        name = f.get("Name") or f.get("FactionName")
                        val  = f.get("MyReputation")
                        if name and val is not None:
                            minor_rep[name] = float(val)
                    if minor_rep:
                        state.pilot_minor_reputation = minor_rep
                if gq: gq.put(("cmdr_update", None))

            case "ApproachBody":
                # In supercruise near a planet: the body, before any drop.
                if event.get("StarSystem"):
                    state.pilot_system = event["StarSystem"]
                if event.get("Body"):
                    state.pilot_body = event["Body"]
                if gq: gq.put(("cmdr_update", None))

            case "LeaveBody":
                if state.pilot_body == event.get("Body"):
                    state.pilot_body = None
                if gq: gq.put(("cmdr_update", None))

            case "SupercruiseEntry":
                state.pilot_system   = event.get("StarSystem", state.pilot_system)
                state.pilot_body     = None
                state.in_supercruise = True
                if gq: gq.put(("cmdr_update", None))
                core.emitter.emit(
                    msg_term=f"Supercruise entry in {event['StarSystem']}",
                    emoji="🚀", sigil=">  JUMP",
                    timestamp=event.get("_logtime"), loglevel=2,
                )
                state.sessionend()

            case "SupercruiseExit":
                import time as _time
                state.in_supercruise    = False
                state.last_sc_exit_mono = _time.monotonic()
                state.pilot_body        = event.get("Body")
                if gq: gq.put(("cmdr_update", None))
    # ── overlay ───────────────────────────────────────────────────────────────
    #
    # This component owns commander and ship identity, so it owns the overlay
    # panels about them.  Both are pure identity — no context gate — because
    # what a streamer wants on camera is not conditional on what they are
    # doing.  `auto` therefore behaves like `on` here, and that is correct
    # rather than a missing check.

    OVERLAY_PANELS = ("commander", "ship")

    def overlay_panel(self, panel_id: str, ctx):
        from core.overlay_panels import Panel

        s = getattr(self.core, "state", None) if self.core else None
        if s is None:
            return None

        if panel_id == "commander":
            name = getattr(s, "pilot_name", None)
            if not name:
                return None
            # The name is the header. A "COMMANDER" title immediately above
            # "CMDR Merrick Calbruin" spends a line of a very small display
            # saying the same thing twice.
            rows = []
            squad = getattr(s, "pilot_squadron_name", "") or ""
            tag = getattr(s, "pilot_squadron_tag", "") or ""
            if squad:
                rows.append(("", f"{squad} [{tag}]" if tag else squad))
            # pilot_location was read here and never written by anything, so
            # the panel promised a location and never showed one.
            from core.edcars import location_text
            loc = location_text(s)
            if loc:
                rows.append(("", str(loc)))
            return Panel(id="commander", title=f"CMDR {name}", rows=rows) \
                if rows or name else None

        if panel_id == "ship":
            # Titled for what the commander is actually in. "SHIP" while
            # sitting in an SRV is the kind of small wrongness that makes a
            # reader stop trusting the rest of the panel, and the information
            # needed to get it right is already in the frame's context.
            if getattr(ctx, "in_srv", False):
                title, vessel = "SRV", getattr(s, "srv_type", None)
            elif getattr(ctx, "on_foot", False):
                title, vessel = "ON FOOT", getattr(ctx, "suit_name", "") or None
            else:
                title, vessel = "VESSEL", None
            ship = getattr(s, "pilot_ship", None)
            name = getattr(s, "ship_name", None)
            ident = getattr(s, "ship_ident", None)
            if not (ship or name):
                return None
            # The ship's name is the header, the same way the commander's is.
            # Hull and shields are live status the game already shows on the
            # HUD in a form that cannot be missed; repeating them here spends
            # two lines telling the commander something they are already
            # looking at.
            heading = f"{name} [{ident}]" if (name and ident) else (name or title)
            rows: list[tuple[str, str]] = []
            if vessel:
                # What they are in right now, when it is not the ship.
                rows.append(("", str(vessel)))
            if ship:
                rows.append(("", str(ship)))
            value = getattr(s, "capi_ship_value", None)
            if isinstance(value, dict):
                total = value.get("total") or value.get("hull")
                if total:
                    rows.append(("Value", _overlay_credits(total)))
            return Panel(id="ship", title=heading, rows=rows) if rows else None

        return None


def _overlay_credits(value) -> str:
    """Short credit formatting for the overlay."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return str(value)
    for limit, suffix in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(v) >= limit:
            return f"{v / limit:.2f}{suffix} cr"
    return f"{v:.0f} cr"



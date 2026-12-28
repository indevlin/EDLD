"""components/missions.py — Massacre mission stack tracking.

Owns: active_missions, missions_complete, stack_value,
      mission_value_map, mission_target_faction_map, mission_detail_map.

Persistence ─────────── mission_detail_map is persisted to plugin storage on
every change and restored on load.

On the Missions bulk event:
  - The reconciliation ALWAYS runs (no short-circuit guard) so that an empty
    Active list correctly clears any stale stored missions.
  - Any active mission already in mission_detail_map keeps its stored detail.
  - Any active mission NOT in detail_map gets an empty skeleton entry, then
    backfill scans backwards through journals to populate it.
  - Any stored detail for a MissionID no longer in Active is discarded.

Kills against the stack
───────────────────────
state.massacre_ledger (core/massacre.py) holds the kills credited to each
massacre mission. It is not persisted: it is rebuilt from the journals at the
Missions snapshot on every login, from the oldest active massacre's acceptance
up to the snapshot, then fed live.
"""

from datetime import datetime, timedelta

from core.plugin_loader import BasePlugin
from core.emit import fmt_credits
from core import massacre as _massacre


#: Journal mission names look like "Mission_Massacre_Wing_name".  These map
#: recognisable stems to a category so the Missions tab can group them;
#: anything unmatched falls back to "Other" rather than guessing.
_MISSION_CATEGORIES = (
    # On-foot first: Mission_OnFoot_MassacreIllegal is not a ship massacre.
    ("onfoot", "On foot"),
    ("massacre", "Massacre"), ("assassinat", "Assassination"),
    ("delivery", "Delivery"), ("collect", "Collection"),
    ("mining", "Mining"), ("salvage", "Salvage"), ("courier", "Courier"),
    ("passenger", "Passenger"), ("sightsee", "Passenger"),
    ("rescue", "Rescue"), ("altruism", "Donation"), ("donation", "Donation"),
    ("scan", "Scan"), ("smuggle", "Smuggling"),
)


_is_massacre = _massacre.is_massacre


def foot_kind(raw: str) -> str:
    """What an on-foot mission asks, from its journal name."""
    low = (raw or "").lower()
    for stem, kind in (("assassination", "assassination"), ("massacre", "massacre"),
                       ("onslaught", "onslaught"), ("delivery_contact", "deliver"),
                       ("delivery", "deliver"), ("collect_contact", "contact"),
                       ("hack_upload", "upload"), ("hack_download", "download"),
                       ("sabotage_power", "power"), ("sabotage", "sabotage"),
                       ("reboot", "reboot"), ("salvage", "item"), ("heist", "item"),
                       ("collect", "item")):
        if stem in low:
            return kind
    return ""


def _named(event: dict, target: str) -> bool:
    """Whether a Bounty or murder names ``target``."""
    t = target.casefold()
    for key in ("PilotName_Localised", "Victim_Localised", "Victim"):
        if str(event.get(key, "")).strip().casefold() == t:
            return True
    raw = str(event.get("PilotName", ""))
    return f"#name={target};".casefold() in raw.casefold()


def foot_target_kill(entry: dict, event: dict) -> bool:
    """Whether a Bounty or murder is an on-foot assassination's target. The
    game often writes neither; the redirect then marks it done."""
    if (entry.get("category") != "On foot" or entry.get("foot") != "assassination"
            or entry.get("status") == "Ready" or entry.get("seen")
            or not entry.get("target")
            or str(event.get("timestamp", "")) < str(entry.get("accepted", ""))):
        return False
    if event.get("event") == "CommitCrime" and "murder" not in str(event.get("CrimeType", "")).lower():
        return False
    return event.get("event") in ("Bounty", "CommitCrime") and _named(event, str(entry["target"]))


def foot_kill(entry: dict, event: dict) -> bool:
    """Whether a kill is one an on-foot mission asks for: of its target faction,
    of its target type, after it was accepted, while it is not yet done.
    Only a Bounty says who was killed (VictimFaction) and what they were
    (Target: citizensuitai_* for citizens, other *suitai for guards)."""
    if not _foot_open(entry, event) or event.get("event") != "Bounty":
        return False
    target = str(event.get("Target", "")).lower()
    if "suitai" not in target or event.get("VictimFaction") != entry["target_faction"]:
        return False
    kind = str(entry.get("target_type", "")).lower()
    citizen = target.startswith("citizensuitai")
    if "guard" in kind:
        return not citizen
    if "citizen" in kind:
        return citizen
    return True  # faction members: anyone of the faction


def foot_murder(entry: dict, event: dict, owner: str = "") -> bool:
    """A murder on foot at a settlement ``owner`` holds, for a mission against
    that faction. The journal names neither the victim's faction nor what they
    were, and the game does not count these by that alone: shown apart, unconfirmed."""
    if not _foot_open(entry, event) or event.get("event") != "CommitCrime":
        return False
    crime = str(event.get("CrimeType", "")).lower()
    if "murder" not in crime or "onfoot" not in crime:
        return False
    return bool(owner) and (event.get("Faction") or owner) == owner == entry["target_faction"]


def _foot_open(entry: dict, event: dict) -> bool:
    return (entry.get("category") == "On foot" and entry.get("status") != "Ready"
            and entry.get("foot") != "assassination"
            and bool(entry.get("target_faction"))
            and str(event.get("timestamp", "")) >= str(entry.get("accepted", "")))


#: Events that set or clear the settlement's owner.
_SETTLEMENT_EVENTS = ("ApproachSettlement", "LeaveBody", "FSDJump", "SupercruiseEntry", "CarrierJump", "Location")


def _mission_category(raw: str) -> str:
    low = (raw or "").lower()
    for stem, label in _MISSION_CATEGORIES:
        if stem in low:
            return label
    return "Other"


def _pretty_mission_name(raw: str) -> str:
    """Best-effort readable name when the journal gives no localized one."""
    text = (raw or "").strip()
    for prefix in ("Mission_", "MISSION_"):
        if text.startswith(prefix):
            text = text[len(prefix):]
    return text.split("_name")[0].replace("_", " ").strip() or "Mission"


class MissionsPlugin(BasePlugin):
    PLUGIN_NAME    = "missions"
    PLUGIN_DISPLAY = "Missions"
    PLUGIN_DESCRIPTION = ("Active missions of every type, and the massacre stack — "
                          "progress, value, and completion tracking.")
    PLUGIN_VERSION = "1.5.0"

    SUBSCRIBED_EVENTS = [
        "Missions",
        "MissionAccepted",
        "MissionRedirected",
        "MissionAbandoned",
        "MissionCompleted",
        "MissionFailed",
        # Delivery progress: tons delivered of tons asked for.
        "CargoDepot",
        # Kills against the massacre stack, and where they were made.
        "Bounty", "FactionKillBond", "CommitCrime", "ShipTargeted",
        "FSDJump", "Location", "CarrierJump", "SupercruiseEntry",
        # The settlement's owner: everyone at it is a member.
        "ApproachSettlement", "LeaveBody",
    ]

    DEFAULT_COL    = 0
    DEFAULT_ROW    = 6
    DEFAULT_WIDTH  = 8
    DEFAULT_HEIGHT = 4

    def on_load(self, core) -> None:
        super().on_load(core)
        self._restore()
        core.register_block(self, priority=30)

    # ── Overlay: HUD ──────────────────────────────────────────────────────────

    OVERLAY_PANELS = ("massacre", "mining_missions")
    OVERLAY_CATEGORY = {"massacre": "hud", "mining_missions": "hud"}

    def overlay_panel(self, panel_id: str, ctx):
        """``massacre``: each target faction's kills made of kills needed.
        ``mining_missions``: each commodity the mining missions still want,
        what the ship holds of what is still to deliver. Nothing while there
        are no such missions."""
        from core.overlay_panels import Panel
        from core.windows import objectives as O
        s = getattr(self.core, "state", None)
        if s is None:
            return None
        if panel_id == "massacre":
            stacks = O.massacre_summary(s)
            if not stacks:
                return None
            rows = []
            for name, st in stacks.items():
                kills = "done" if st["done"] == st["held"] else O.kills_cell(st["got"], st["need"])
                rows.append((name, kills))
            return Panel(id="massacre", title="MASSACRE", rows=rows)
        if panel_id == "mining_missions":
            need = O.ore_needed(O.mining_missions(s))
            if not need:
                return None
            hold = getattr(s, "cargo_items", {}) or {}
            rows = []
            for key, (name, still) in sorted(need.items(), key=lambda kv: kv[1][0]):
                if still <= 0:
                    continue
                have = O.held(hold, key)
                rows.append((name, "✓" if have >= still else f"{have} / {still} t"))
            return Panel(id="mining_missions", title="MINING", rows=rows) if rows else None
        return None

    # ── Persistence ───────────────────────────────────────────────────────────

    def _restore(self) -> None:
        """Restore mission state from storage on load."""
        data  = self.storage.read_json() or {}
        state = self.core.state

        detail = data.get("mission_detail_map", {})
        # Keys are stored as strings (JSON); convert back to int
        state.mission_detail_map = {int(k): v for k, v in detail.items()}

        active = data.get("active_missions", [])
        state.active_missions = [int(m) for m in active]

        redirected = data.get("redirected_missions", [])
        self._redirected: set[int] = {int(m) for m in redirected}

        # Safety net: prune any redirected IDs that are not in the persisted
        # active_missions list.
        self._redirected &= set(state.active_missions)
        state.massacre_redirected = self._redirected
        state.missions_complete = len(self._redirected)
        state.stack_value       = sum(
            v.get("reward", 0)
            for v in state.mission_detail_map.values()
        )
        state.mission_value_map = {
            mid: v.get("reward", 0)
            for mid, v in state.mission_detail_map.items()
        }
        state.mission_target_faction_map = {
            mid: v.get("target_faction", "")
            for mid, v in state.mission_detail_map.items()
        }

    def _persist(self) -> None:
        """Write mission state to storage."""
        state = self.core.state
        self.storage.write_json({
            "active_missions":    state.active_missions,
            "mission_detail_map": {
                str(k): v for k, v in state.mission_detail_map.items()
            },
            "redirected_missions": list(self._redirected),
        })

    # ── The mission board ─────────────────────────────────────────────────────

    def _rebuild_board(self, event) -> dict:
        """The board for the snapshot's Active missions, from the journals up to
        the snapshot; what follows is replayed or comes live. Returns each
        found MissionAccepted by mission ID, for the massacre detail.
        """
        state = self.core.state
        active = {int(m["MissionID"]): m for m in event.get("Active", [])
                  if m.get("MissionID") is not None}
        until = str(event.get("timestamp", ""))
        accepted: dict[int, dict] = {}
        history: list[dict] = []
        self._oldest_file = None
        jdir = getattr(self.core, "journal_dir", None)
        if active and jdir:
            try:
                from core.journal_index import index_for, journal_sort_key
                idx = index_for(jdir)
                want, oldest = set(active), None
                for fname, ev in idx.events(("MissionAccepted",), newest_first=True):
                    mid = ev.get("MissionID")
                    if mid is not None and int(mid) in want:
                        accepted[int(mid)] = ev
                        want.discard(int(mid))
                        oldest = fname
                        if not want:
                            break
                self._oldest_file = oldest
                if oldest is not None:
                    files = [f for f in sorted(idx.files(), key=journal_sort_key)
                             if journal_sort_key(f) >= journal_sort_key(oldest)]
                    for _f, ev in idx.events(("MissionRedirected", "CargoDepot", "Bounty", "CommitCrime")
                                             + _SETTLEMENT_EVENTS, files=files):
                        if until and str(ev.get("timestamp", "")) >= until:
                            break
                        if ev.get("event") in ("Bounty", "CommitCrime") + _SETTLEMENT_EVENTS or (
                                ev.get("MissionID") is not None and int(ev["MissionID"]) in active):
                            history.append(ev)
            except Exception as exc:
                from core import debug as _dbg
                _dbg.exception("[Missions] mission history not read from the journals", exc)

        state.all_missions = {}
        for mid, snap in active.items():
            ev = accepted.get(mid) or {"MissionID": mid, "Name": snap.get("Name", "")}
            self._track_mission(state, ev)
            entry = state.all_missions[mid]
            if snap.get("PassengerMission") and entry["category"] == "Other":
                entry["category"] = "Passenger"
            if not entry.get("expiry") and snap.get("Expires") and until:
                try:
                    at = datetime.fromisoformat(until.replace("Z", "+00:00"))
                    entry["expiry"] = (at + timedelta(seconds=int(snap["Expires"]))
                                       ).strftime("%Y-%m-%dT%H:%M:%SZ")
                except ValueError:
                    pass
        for ev in history:
            if ev.get("event") in ("Bounty", "CommitCrime"):
                self._foot_kills(state, ev)
            elif ev.get("event") in _SETTLEMENT_EVENTS:
                self._settlement(state, ev)
            else:
                self._progress(state, ev)
        return accepted

    @staticmethod
    def _settlement(state, event) -> None:
        """The owner of the settlement being approached, for murders there; cleared on leaving.
        At an anarchy settlement kills without a bounty write nothing: the
        kill missions against its owner are marked as missing some."""
        if event.get("event") == "ApproachSettlement" or (event.get("event") == "Location" and event.get("Docked")):
            owner = (event.get("StationFaction") or {}).get("Name", "") or ""
            state.settlement_faction = owner
            if owner and "anarchy" in str(event.get("StationGovernment", "")).lower():
                at = str(event.get("timestamp", ""))
                for entry in (getattr(state, "all_missions", {}) or {}).values():
                    if (entry.get("category") == "On foot" and entry.get("status") != "Ready"
                            and entry.get("target_faction") == owner
                            and entry.get("foot") in ("massacre", "onslaught")
                            and at >= str(entry.get("accepted", ""))):
                        entry["unlogged"] = True
        else:
            state.settlement_faction = ""

    @staticmethod
    def _foot_kills(state, event) -> bool:
        """A kill counted against each on-foot mission it is for. True if it
        counted for any."""
        hit = False
        owner = getattr(state, "settlement_faction", "") or ""
        for entry in (getattr(state, "all_missions", {}) or {}).values():
            if foot_target_kill(entry, event):
                entry["seen"] = 1
                hit = True
            elif foot_kill(entry, event):
                entry["seen"] = int(entry.get("seen", 0)) + 1
                hit = True
            elif foot_murder(entry, event, owner):
                entry["unconfirmed"] = int(entry.get("unconfirmed", 0)) + 1
                hit = True
        return hit

    @staticmethod
    def _progress(state, event) -> bool:
        """A redirect or a cargo depot update onto the board. True if it
        changed a mission there."""
        mid = event.get("MissionID")
        entry = state.all_missions.get(int(mid)) if mid is not None else None
        if entry is None:
            return False
        if event.get("event") == "MissionRedirected":
            entry["status"] = "Ready"
            entry["dest_system"] = event.get("NewDestinationSystem") or entry.get("dest_system", "")
            entry["dest_station"] = event.get("NewDestinationStation") or entry.get("dest_station", "")
        elif event.get("event") == "CargoDepot":
            total = int(event.get("TotalItemsToDeliver", 0) or 0)
            if total:
                entry["total"] = total
                entry["delivered"] = int(event.get("ItemsDelivered", 0) or 0)
                entry["collected"] = int(event.get("ItemsCollected", 0) or 0)
        return True

    # ── Kills against the stack ───────────────────────────────────────────────

    def _seed(self, ledger) -> None:
        """Every held massacre on ``ledger``, redirected ones complete."""
        for mid, info in self.core.state.mission_detail_map.items():
            ledger.accept(mid, info.get("faction", ""), info.get("target_faction", ""),
                          info.get("target_system", ""), info.get("kill_count", 0),
                          info.get("accepted_at", ""), info.get("target_type", ""),
                          info.get("wing", False))
        for mid in self._redirected:
            ledger.mark_done(mid)

    def _ledger(self) -> "_massacre.MassacreLedger":
        state = self.core.state
        if getattr(state, "massacre_ledger", None) is None:
            state.massacre_ledger = _massacre.MassacreLedger()
            self._seed(state.massacre_ledger)
        return state.massacre_ledger

    def _rebuild_ledger(self, until: str, live_ids) -> None:
        """The ledger for the held stack from the journals, oldest acceptance
        to the snapshot at ``until``. A failure is logged and the stack
        counts from here."""
        state = self.core.state
        ledger = _massacre.MassacreLedger()
        jdir = getattr(self.core, "journal_dir", None)
        oldest = getattr(self, "_oldest_file", None)
        if live_ids and jdir and oldest is not None:
            try:
                from core.journal_index import index_for, journal_sort_key
                idx = index_for(jdir)
                files = [f for f in sorted(idx.files(), key=journal_sort_key)
                         if journal_sort_key(f) >= journal_sort_key(oldest)]
                ledger = _massacre.rebuild(
                    (ev for _f, ev in idx.events(_massacre.EVENTS, files=files)),
                    live_ids, until)
            except Exception as exc:
                from core import debug as _dbg
                _dbg.exception("[Missions] massacre kills not rebuilt from the journals; "
                               "counting from now", exc)
                ledger = _massacre.MassacreLedger()
        self._seed(ledger)
        state.massacre_ledger = ledger

    def _feed(self, event, gq) -> None:
        if self._ledger().apply(event) and self.core.state.mission_detail_map:
            if gq: gq.put(("mission_update", None))

    # ── Events ────────────────────────────────────────────────────────────────

    def _on_massacre_accepted(self, event, state, core, gq, notify) -> None:
        """Massacre-specific bookkeeping for an accepted mission."""
        mid = int(event["MissionID"])
        # During preload, only skip if this mission is already fully tracked
        # (either restored from storage or enriched by backfill).  Missions
        # accepted after the Missions bulk snapshot, or skeletons that backfill
        # didn't reach, still need to be processed.
        if state.in_preload and mid in state.mission_detail_map:
            return
        already_active = mid in state.active_missions
        if not already_active:
            state.active_missions.append(mid)
        reward = event.get("Reward", 0)
        if reward and mid not in state.mission_value_map:
            state.stack_value += reward
            state.mission_value_map[mid] = reward
        target_f = event.get("TargetFaction", "")
        if target_f:
            state.mission_target_faction_map[mid] = target_f
        state.mission_detail_map[mid] = {
            "faction":        event.get("Faction", ""),
            "kill_count":     event.get("KillCount", 0),
            "target_faction": target_f,
            "target_system":  event.get("DestinationSystem", ""),
            "target_type":    (event.get("TargetType_Localised")
                               or event.get("TargetType", "")),
            "wing":           event.get("Wing", False),
            "reward":         reward,
            "accepted_at":    event.get("timestamp", ""),
        }
        self._ledger().apply(event)
        self._persist()
        if not state.in_preload:
            total_now = len(state.active_missions)
            core.emitter.emit(
                msg_term=f"Accepted massacre mission (active: {total_now})",
                emoji="📋", sigil="*  MISS",
                timestamp=event.get("_logtime"), loglevel=notify["MissionUpdate"],
            )
            full_stack = core.app_settings.get("FullStackSize", 20)
            if total_now == full_stack and state.stack_value > 0:
                _sl = f"Stack full ({total_now} missions) — {fmt_credits(state.stack_value)}"
                core.emitter.emit(
                    msg_term=_sl, msg_discord=f"**{_sl}**",
                    emoji="🏆", sigil="*  MISS",
                    timestamp=event.get("_logtime"), loglevel=notify["MissionUpdate"],
                )
        if gq: gq.put(("mission_update", None))


    def _track_mission(self, state, event) -> None:
        """Record any accepted mission on the general board."""
        mid = event.get("MissionID")
        if mid is None:
            return

        raw_name = str(event.get("Name", ""))
        entry = {
            "name": (event.get("LocalisedName")
                     or event.get("Name_Localised")
                     or _pretty_mission_name(raw_name)),
            "category":     _mission_category(raw_name),
            "faction":      event.get("Faction", ""),
            "reward":       int(event.get("Reward", 0) or 0),
            "dest_system":  event.get("DestinationSystem", "") or "",
            "dest_station": event.get("DestinationStation", "") or "",
            "expiry":       event.get("Expiry", ""),
            "wing":         bool(event.get("Wing", False)),
            "status":       "Active",
            "accepted":     str(event.get("timestamp", "") or ""),
        }
        if "illegal" in raw_name.lower():
            entry["illegal"] = True
        if entry["category"] == "On foot":
            entry["foot"] = foot_kind(raw_name)
        for src, key in (("KillCount", "count"), ("Count", "count"),
                         ("TargetFaction", "target_faction"),
                         ("TargetType_Localised", "target_type"),
                         ("DestinationSettlement", "dest_settlement"),
                         ("Target_Localised", "target"), ("Target", "target"),
                         ("Commodity_Localised", "commodity"), ("Commodity", "commodity"),
                         ("PassengerCount", "passengers"),
                         ("Donated", "donation"), ("Donation", "donation")):
            value = event.get(src)
            if value not in (None, "", 0) and key not in entry:
                entry[key] = value
        raw = str(event.get("Commodity", "") or "")
        if raw:
            entry["commodity_key"] = raw.strip("$;").removesuffix("_Name").removesuffix("_name").lower()
        if "donation" in entry:
            try:
                entry["donation"] = int(entry["donation"])
            except (TypeError, ValueError):
                entry.pop("donation")
        state.all_missions[int(mid)] = entry

    def on_event(self, event: dict, state) -> None:
        core     = self.core
        gq       = core.gui_queue
        notify   = core.notify_levels
        ev       = event.get("event")

        match ev:

            case "Missions" if "Active" in event:
                # Bulk reconciliation on login.
                live_ids = {
                    int(m["MissionID"])
                    for m in event["Active"]
                    if "Mission_Massacre" in m.get("Name", "")
                    and (m.get("Expires", 0) == 0 or m.get("Expires", 0) > 0)
                }

                # Discard stored detail for missions no longer active
                for mid in list(state.mission_detail_map.keys()):
                    if mid not in live_ids:
                        state.mission_detail_map.pop(mid, None)
                        state.mission_value_map.pop(mid, None)
                        state.mission_target_faction_map.pop(mid, None)
                self._redirected &= live_ids

                # Ensure every live mission has a detail entry (skeleton if new)
                for m in event["Active"]:
                    if "Mission_Massacre" not in m.get("Name", ""):
                        continue
                    mid = int(m["MissionID"])
                    if mid not in state.mission_detail_map:
                        state.mission_detail_map[mid] = {
                            "faction":        m.get("Faction", ""),
                            "kill_count":     m.get("KillCount", 0),
                            "target_faction": m.get("TargetFaction", ""),
                            "target_system":  m.get("DestinationSystem", ""),
                            "target_type":    (m.get("TargetType_Localised")
                                               or m.get("TargetType", "")),
                            "wing":           m.get("Wing", False),
                            "reward":         m.get("Reward", 0),
                        }

                # The whole board, every type, from the journals: the
                # snapshot carries no kill counts, factions or rewards, and a
                # mission accepted in an earlier session is not replayed.
                accepted = self._rebuild_board(event)
                for mid, info in list(state.mission_detail_map.items()):
                    ev = accepted.get(mid)
                    if ev is not None and not info.get("kill_count"):
                        state.mission_detail_map[mid] = {
                            "faction":        ev.get("Faction", ""),
                            "kill_count":     ev.get("KillCount", 0),
                            "target_faction": ev.get("TargetFaction", ""),
                            "target_system":  ev.get("DestinationSystem", ""),
                            "target_type":    (ev.get("TargetType_Localised")
                                               or ev.get("TargetType", "")),
                            "wing":           ev.get("Wing", False),
                            "reward":         ev.get("Reward", 0),
                            "accepted_at":    ev.get("timestamp", ""),
                        }
                # A redirect made while EDLD was closed still counts.
                self._redirected |= {mid for mid in live_ids
                                     if state.all_missions.get(mid, {}).get("status") == "Ready"}
                state.massacre_redirected = self._redirected

                state.failed_missions = {int(m["MissionID"]) for m in event.get("Failed", [])
                                         if m.get("MissionID") is not None}
                state.active_missions   = list(live_ids)
                state.missions_complete = len(self._redirected)
                state.stack_value       = sum(
                    v.get("reward", 0) for v in state.mission_detail_map.values()
                )
                state.mission_value_map = {
                    mid: v.get("reward", 0)
                    for mid, v in state.mission_detail_map.items()
                }
                state.mission_target_faction_map = {
                    mid: v.get("target_faction", "")
                    for mid, v in state.mission_detail_map.items()
                }
                state.missions = True
                self._persist()
                self._rebuild_ledger(str(event.get("timestamp", "")), live_ids)

                core.emitter.emit(
                    msg_term=(
                        f"Missions loaded (active massacres: {len(state.active_missions)}"
                        + (f", {len(self._redirected)} redirected)" if self._redirected else ")")
                    ),
                    emoji="📋", sigil="*  MISS",
                    timestamp=event.get("_logtime"), loglevel=notify["MissionUpdate"],
                )
                if gq: gq.put(("mission_update", None))

            case "MissionAccepted":
                # Every mission type, not just massacres.  The general board
                # backs the Session window's Missions tab; the massacre
                # bookkeeping below still runs for those.
                self._track_mission(state, event)
                if gq: gq.put(("mission_update", None))
                if _is_massacre(event.get("Name")):
                    self._on_massacre_accepted(event, state, core, gq, notify)

            case "MissionRedirected":
                # One arm for every mission.
                mid = event.get("MissionID")
                if self._progress(state, event):
                    if gq: gq.put(("mission_update", None))
                if mid is not None and _is_massacre(event.get("Name")):
                    self._on_massacre_redirected(event, state, core, gq, notify)

            case "CargoDepot":
                if self._progress(state, event):
                    if gq: gq.put(("mission_update", None))

            case "ApproachSettlement" | "LeaveBody":
                self._settlement(state, event)

            case ("Bounty" | "FactionKillBond" | "CommitCrime" | "ShipTargeted" | "FSDJump" | "Location"
                  | "CarrierJump" | "SupercruiseEntry"):
                if ev in _SETTLEMENT_EVENTS:
                    self._settlement(state, event)
                if ev in ("Bounty", "CommitCrime") and self._foot_kills(state, event):
                    if gq: gq.put(("mission_update", None))
                self._feed(event, gq)

            case "MissionCompleted" | "MissionFailed" | "MissionAbandoned":
                # Off the board however it ended.  Likewise one arm: the
                # massacre arm that came after this one never ran, so a
                # turned-in massacre stayed on the stack, its reward still
                # counted, until the next login's Missions snapshot.
                mid = event.get("MissionID")
                if mid is not None and int(mid) in state.all_missions:
                    state.all_missions.pop(int(mid), None)
                    if gq: gq.put(("mission_update", None))
                # A failed mission stays held until the game clears it, which
                # it writes no event for: the next Missions snapshot drops it.
                if mid is not None:
                    if ev == "MissionFailed":
                        state.failed_missions.add(int(mid))
                    else:
                        state.failed_missions.discard(int(mid))
                if mid is not None and state.missions:
                    self._on_massacre_ended(ev, event, state, core, gq, notify)

    def _on_massacre_redirected(self, event, state, core, gq, notify) -> None:
        mid = int(event["MissionID"])
        if mid not in state.mission_detail_map:
            return
        ledger = self._ledger()
        m = ledger.missions.get(mid)
        if m is not None and not m.done:
            from core import debug as _dbg
            _dbg.info(f"[Missions] massacre {mid} redirected with {m.seen} of "
                      f"{m.kill_count} kills seen and {m.hidden} more known from "
                      f"other redirects")
        ledger.apply(event)
        if mid in self._redirected:
            return                      # replayed: already counted and said
        self._redirected.add(mid)
        state.missions_complete = len(self._redirected)
        self._persist()
        if not state.in_preload:
            total = len(state.active_missions)
            done  = state.missions_complete
            if done < total:
                log      = notify["MissionUpdate"]
                msg_term = (f"Mission {done} of {total} complete "
                            f"({total - done} remaining)")
            else:
                log      = notify["AllMissionsReady"]
                msg_term = f"All {total} missions complete — ready to turn in!"
            core.emitter.emit(
                msg_term=msg_term, emoji="✅", sigil="*  MISS",
                timestamp=event.get("_logtime"), loglevel=log,
            )
        if gq: gq.put(("mission_update", None))

    def _on_massacre_ended(self, ev, event, state, core, gq, notify) -> None:
        mid = int(event.get("MissionID", 0))
        if mid not in state.active_missions:
            return
        reward = state.mission_value_map.pop(mid, 0)
        if reward:
            state.stack_value -= reward
        state.mission_target_faction_map.pop(mid, None)
        state.mission_detail_map.pop(mid, None)
        self._ledger().drop(mid)
        self._redirected.discard(mid)
        state.active_missions = [m for m in state.active_missions if m != mid]
        state.missions_complete = len(self._redirected)
        self._persist()
        if not state.in_preload:
            event_label = ev[7:].lower()
            core.emitter.emit(
                msg_term=(f"Massacre mission {event_label} "
                          f"(active: {len(state.active_missions)})"),
                emoji="📋", sigil="*  MISS",
                timestamp=event.get("_logtime"), loglevel=notify["MissionUpdate"],
            )
        if gq: gq.put(("mission_update", None))

    def get_summary_line(self) -> str | None:
        state = self.core.state
        if state.stack_value <= 0:
            return None
        done      = state.missions_complete
        total     = len(state.active_missions)
        remaining = total - done
        status = (
            "all complete — turn in!"
            if remaining == 0
            else f"{done}/{total} complete, {remaining} remaining"
        )
        from core.windows.objectives import massacre_stacks
        cells = [r for r in massacre_stacks(state) if r[0] == "cells"]
        totals = [r for r in cells if r[1] == "Totals"] or cells[:1]
        kills = totals[0][2][0] if totals else ""
        return (f"- Missions: {fmt_credits(state.stack_value)} stack ({status}"
                + (f", kills {kills})" if kills else ")"))

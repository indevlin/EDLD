"""components/combat.py — Combat session aggregator.

Maintains session-scoped counters: kills, bounties, bonds, deaths, fighter
losses, faction tallies, and ship tallies; and the same kept apart for the
ship, the SRV and on foot (``by_mode``), with each kill's time, for the
Combat role (core/windows/combat.py).
"""
from __future__ import annotations
import time
from core.state      import LABEL_UNKNOWN
from data.ships      import target_display
from core.emit       import fmt_credits, fmt_duration, Terminal
from core.plugin_loader import BasePlugin
from core.activity import ActivityProviderMixin

try:
    from core.utils import clip_name
except ImportError:
    def clip_name(s, n): return s[:n] if len(s) > n else s

RECENT_KILL_WINDOW = 5


def _bucket() -> dict:
    return {"kills": 0, "bounty": 0, "bonds": 0, "bond_cr": 0, "types": {}, "type_cr": {},
            "factions": {},
            "systems": {}, "grades": {}, "crimes": {}, "interdicted": {}, "times": [],
            "largest": None, "log": [], "bond_log": [], "deaths": 0, "rebuy": 0}


def _inc(d: dict, key, n: int = 1) -> None:
    d[key] = d.get(key, 0) + n


class CombatPlugin(BasePlugin, ActivityProviderMixin):

    PLUGIN_NAME        = "combat"
    PLUGIN_DISPLAY     = "Combat Activity"
    PLUGIN_VERSION     = "2.0.0"
    PLUGIN_DESCRIPTION = "Session combat: kills, bounties, bonds, deaths, idle and rate alerts."
    SUBSCRIBED_EVENTS  = ["Bounty", "FactionKillBond", "Died", "FighterDestroyed",
                          "SupercruiseDestinationDrop", "RedeemVoucher", "CommitCrime",
                          "Interdicted", "EscapeInterdiction", "Interdiction",
                          "SRVDestroyed", "Location", "LoadGame", "LaunchSRV",
                          "LaunchVessel", "DockSRV", "DockVessel", "Resurrect",
                          "Disembark", "Embark"]
    ACTIVITY_TAB_TITLE = "Combat"
    DEFAULT_WIDTH  = 8
    DEFAULT_HEIGHT = 5

    def on_load(self, core) -> None:
        super().on_load(core)
        core.register_block(self, priority=20)
        core.register_session_provider(self)
        self._reset_counters()
        self.mode = "ship"          # ship | srv | foot (core/career_detail.py)
        # Alert cooldown timestamps (plugin-local; survive session resets)
        self._last_inactive_alert_mono: float | None = None
        self._last_rate_alert_mono:     float | None = None
        # Arrival at a combat site with no kill yet this session, for the
        # WarnNoKillsInitial alert: (monotonic time, site name as dropped at).
        self._site_arrival: tuple[float, str] | None = None

    def _reset_counters(self) -> None:
        self.kills:               int   = 0
        self.bounty_total:        int   = 0
        self.bond_total:          int   = 0
        self.deaths:              int   = 0
        self.rebuy_paid:          int   = 0
        self.fighter_losses:      int   = 0
        self.faction_tally:       dict  = {}
        self.ship_tally:          dict  = {}
        self.kill_interval_total: float = 0.0
        self.recent_kill_times:   list  = []
        self.last_kill_time             = None
        self.session_start_time         = None
        self.redeemed:            int   = 0
        self.by_mode:             dict  = {m: _bucket() for m in ("ship", "srv", "foot")}

    def on_session_reset(self) -> None:
        self._reset_counters()

    def on_event(self, event: dict, state) -> None:
        core     = self.core
        gq       = core.gui_queue
        notify   = core.notify_levels
        settings = core.app_settings
        ev       = event.get("event")
        logtime  = event.get("_logtime")
        max_trunc = settings.get("TruncateNames", 30)

        from core import career_detail as CD
        if ev in CD.MODE_EVENTS and ev != "SRVDestroyed":
            self.mode = CD.mode_after(self.mode, event)
        self._tally(event, state)

        match ev:

            case "SupercruiseDestinationDrop":
                # A drop onto a combat site — a RES, nav beacon or compromised
                # beacon ($MULTIPLAYER…) or a conflict zone ($Warzone…) — is
                # the only sign of intent to fight before the first kill. It
                # starts the clock for WarnNoKillsInitial; journal.py names
                # the site in state.pilot_body the same way.
                kind = event.get("Type", "")
                if (not state.in_preload and self.kills == 0
                        and ("$MULTIPLAYER" in kind or "$Warzone" in kind)):
                    self._site_arrival = (
                        time.monotonic(), event.get("Type_Localised", LABEL_UNKNOWN))

            case "Bounty" | "FactionKillBond":
                self._site_arrival = None
                self.kills += 1
                if self.session_start_time is None:
                    self.session_start_time = logtime

                if self.last_kill_time:
                    secs = (logtime - self.last_kill_time).total_seconds()
                    self.kill_interval_total += secs
                    if len(self.recent_kill_times) >= RECENT_KILL_WINDOW:
                        self.recent_kill_times.pop(0)
                    self.recent_kill_times.append(secs)
                self.last_kill_time = logtime

                if not state.in_preload:
                    self._last_inactive_alert_mono = None

                if ev == "Bounty":
                    value  = int(event.get("TotalReward")
                                 or sum(int(r.get("Reward", 0) or 0) for r in event.get("Rewards") or [])
                                 or event.get("Reward") or 0)
                    ship   = target_display(event.get("Target", "Unknown"),
                                            event.get("Target_Localised"))
                    victim = event.get("VictimFaction_Localised") or event.get("VictimFaction", "")
                    self.bounty_total += value
                else:
                    value  = int(event.get("Reward", 0) or 0)
                    ship   = "Bond target"
                    victim = (event.get("VictimFaction_Localised") or event.get("VictimFaction")
                              or event.get("Faction", ""))
                    self.bond_total += value

                self.faction_tally[victim] = self.faction_tally.get(victim, 0) + 1
                self.ship_tally[ship]      = self.ship_tally.get(ship, 0) + 1

                killtime_str = ""
                if self.recent_kill_times:
                    killtime_str = f" (+{fmt_duration(self.recent_kill_times[-1])})"

                kills_t = f" x{self.kills}" if settings.get("ExtendedStats") else ""
                kills_d = f"x{self.kills} " if settings.get("ExtendedStats") else ""
                bv_str  = f" [{fmt_credits(value)} cr]" if settings.get("BountyValue") else ""
                pirate_str = (
                    f" [{clip_name(event['PilotName_Localised'], max_trunc)}]"
                    if "PilotName_Localised" in event and settings.get("PirateNames")
                    else ""
                )
                bf_str = ""
                if settings.get("BountyFaction") and victim:
                    fc = f" x{self.faction_tally[victim]}" if settings.get("ExtendedStats") else ""
                    bf_str = f" [{clip_name(victim, max_trunc)}{fc}]"

                core.emitter.emit(
                    msg_term=(
                        f"{Terminal.WHITE}Kill{Terminal.END}{kills_t}: "
                        f"{ship}{killtime_str}{pirate_str}{bv_str}{bf_str}"
                    ),
                    msg_discord=(
                        f"{kills_d}**{ship}{killtime_str}**"
                        f"{pirate_str}{bv_str}{bf_str}"
                    ),
                    emoji="💥", sigil="*  KILL",
                    timestamp=logtime, loglevel=notify["RewardEvent"],
                )
                if gq: gq.put(("stats_update", None))

            case "Died":
                self.deaths    += 1
                rebuy = event.get("Cost", 0)
                self.rebuy_paid += rebuy
                core.emitter.emit(
                    msg_term=f"{Terminal.BAD}Ship destroyed!{Terminal.END}"
                             + (f" (Rebuy: {fmt_credits(rebuy)} cr)" if rebuy else ""),
                    msg_discord="**Ship destroyed!**"
                                + (f" (Rebuy: {fmt_credits(rebuy)} cr)" if rebuy else ""),
                    emoji="💀", sigil="!! DEAD",
                    timestamp=logtime, loglevel=notify["Died"],
                )
                if gq: gq.put(("stats_update", None))

            case "FighterDestroyed":
                # Left behind by a jump is not a loss (core/engagement.py).
                from core import engagement
                if not engagement.jumping_away(state, event.get("_logtime")):
                    self.fighter_losses += 1
                    if gq: gq.put(("stats_update", None))

    def _tally(self, event: dict, state) -> None:
        """The kept-apart figures: by_mode."""
        from core import career_detail as CD
        ev = event.get("event")
        when = event.get("_logtime")
        system = getattr(state, "pilot_system", None) or LABEL_UNKNOWN
        here = self.by_mode.get(self.mode) or self.by_mode["ship"]
        if ev == "Bounty":
            value = int(event.get("TotalReward")
                        or sum(int(r.get("Reward", 0) or 0) for r in event.get("Rewards") or [])
                        or event.get("Reward") or 0)
            victim = (event.get("VictimFaction_Localised") or event.get("VictimFaction")
                      or LABEL_UNKNOWN)
            npc = CD.foot_npc(event.get("Target"), event.get("Target_Localised", ""))
            b = self.by_mode["foot"] if npc else here
            target = npc[0] if npc else (target_display(event.get("Target", ""),
                                                        event.get("Target_Localised"))
                                         or LABEL_UNKNOWN)
            b["kills"] += 1
            b["bounty"] += value
            _inc(b["types"], target)
            _inc(b["type_cr"], target, value)
            _inc(b["factions"], victim)
            _inc(b["systems"], system)
            if npc:
                _inc(b["grades"], npc[1] if npc[1] is not None else 0)
            if when is not None:
                b["times"].append(when)
            if b["largest"] is None or value > b["largest"][0]:
                b["largest"] = (value, target)
            b["log"].append((when, target, value, victim))
            del b["log"][:-50]
        elif ev == "FactionKillBond":
            reward = int(event.get("Reward", 0) or 0)
            here["bonds"] += 1
            here["bond_cr"] += reward
            here["bond_log"].append((when, reward,
                                     event.get("AwardingFaction_Localised") or event.get("AwardingFaction") or LABEL_UNKNOWN,
                                     event.get("VictimFaction_Localised") or event.get("VictimFaction") or LABEL_UNKNOWN))
            del here["bond_log"][:-50]
            if when is not None:
                here["times"].append(when)
        elif ev == "Died":
            here["deaths"] += 1
            here["rebuy"] += int(event.get("Cost", 0) or 0)
        elif ev == "SRVDestroyed":
            self.by_mode["srv"]["deaths"] += 1
            self.mode = "ship"
        elif ev == "CommitCrime":
            kind = str(event.get("CrimeType") or LABEL_UNKNOWN)
            b = self.by_mode["foot"] if kind.startswith("onFoot") else here
            _inc(b["crimes"], kind)
        elif ev == "RedeemVoucher" and event.get("Type") == "bounty":
            self.redeemed += int(event.get("Amount", 0) or 0)
        elif ev == "Interdicted":
            _inc(self.by_mode["ship"]["interdicted"],
                 "submitted" if event.get("Submitted") else "fought")
        elif ev == "EscapeInterdiction":
            _inc(self.by_mode["ship"]["interdicted"], "escaped")
        elif ev == "Interdiction":
            _inc(self.by_mode["ship"]["interdicted"],
                 "made" if event.get("Success") else "made_failed")

    def tick(self, state) -> None:
        """Called every second."""
        if not state.in_game or state.in_preload:
            return
        if getattr(state, "in_supercruise", False):
            return

        now      = time.monotonic()
        core     = self.core
        settings = core.app_settings
        notify   = core.notify_levels

        last_kill = getattr(state, "last_kill_mono", 0.0)

        # ── Inactivity alert (WarnNoKills) ────────────────────────────────
        # Only check once the plugin has seen a session start and there has
        # been at least one kill (or LoadGame reset the timer to now).
        warn_no_kills = settings.get("WarnNoKills",   60)
        warn_cooldown = settings.get("WarnCooldown",  15)
        if (
            notify.get("InactiveAlert", 3) > 0
            and self.session_start_time is not None
            and warn_no_kills > 0
            and last_kill > 0.0
        ):
            cooldown_ok = (
                self._last_inactive_alert_mono is None
                or now - self._last_inactive_alert_mono >= warn_cooldown * 60
            )
            if cooldown_ok and now - last_kill >= warn_no_kills * 60:
                idle_dur = fmt_duration(int(now - last_kill))
                core.emitter.emit(
                    msg_term=f"No kills in {idle_dur} — session may be inactive",
                    msg_discord=f"⚠️ **No kills in {idle_dur}** — session may be inactive",
                    emoji="⚠️", sigil="!  WARN",
                    timestamp=state.event_time,
                    loglevel=notify.get("InactiveAlert", 3),
                )
                self._last_inactive_alert_mono = now

        # ── First-kill alert (WarnNoKillsInitial) ─────────────────────────
        # Before the session's first kill the alert above cannot fire, so a
        # commander who drops into a site and finds nothing to shoot would hear
        # nothing. This covers that case, timed from arriving at the site, and
        # only while still there: no kills while exploring or trading is not
        # inactivity.
        arrival = getattr(self, "_site_arrival", None)
        if arrival is not None:
            since, site = arrival
            initial = settings.get("WarnNoKillsInitial", 5)
            if getattr(state, "pilot_body", None) != site or self.kills:
                self._site_arrival = None
            elif (notify.get("InactiveAlert", 3) > 0 and initial > 0
                  and now - since >= initial * 60):
                idle_dur = fmt_duration(int(now - since))
                core.emitter.emit(
                    msg_term=f"No kills in {idle_dur} at {site} — session may be inactive",
                    msg_discord=f"⚠️ **No kills in {idle_dur}** at {site} — session may be inactive",
                    emoji="⚠️", sigil="!  WARN",
                    timestamp=state.event_time,
                    loglevel=notify.get("InactiveAlert", 3),
                )
                self._last_inactive_alert_mono = now
                self._site_arrival = None

        # ── Kill rate alert (WarnKillRate) ────────────────────────────────
        warn_rate = settings.get("WarnKillRate", 20)
        if (
            notify.get("RateAlert", 3) > 0
            and warn_rate > 0
            and self.kills >= 3
            and len(self.recent_kill_times) >= 3
        ):
            recent_avg_secs = sum(self.recent_kill_times) / len(self.recent_kill_times)
            recent_rate = 3600 / recent_avg_secs if recent_avg_secs > 0 else 0
            rate_cooldown_ok = (
                self._last_rate_alert_mono is None
                or now - self._last_rate_alert_mono >= warn_cooldown * 60
            )
            if rate_cooldown_ok and recent_rate < warn_rate:
                core.emitter.emit(
                    msg_term=f"Kill rate low: {recent_rate:.1f}/hr (threshold: {warn_rate}/hr)",
                    msg_discord=f"📉 **Kill rate low: {recent_rate:.1f}/hr** (threshold: {warn_rate}/hr)",
                    emoji="📉", sigil="!  WARN",
                    timestamp=state.event_time,
                    loglevel=notify.get("RateAlert", 3),
                )
                self._last_rate_alert_mono = now

        # ── Idle-in-RES auto-quit ────────────────────────────────────────
        # Quit the session when no NPC kill has occurred for the configured
        # interval *while dropped in a Resource Extraction Site* (any tier).
        # AFK kill-farming only happens inside a RES, so the timeout is gated
        # to RES presence — it never fires during ordinary idle elsewhere.
        # Delegated to the ksw component, which hard-gates to Solo at the kill
        # point, so this never fires in Open or Private Group.
        sm = core.load_setting(
            "SessionMgmt", {"Enabled": False, "QuitOnNoKillsMinutes": 0}, warn=False
        )
        limit_minutes = sm.get("QuitOnNoKillsMinutes", 0)
        in_res = "Resource Extraction Site" in (getattr(state, "pilot_body", None) or "")
        if sm.get("Enabled") and limit_minutes and last_kill > 0.0 and in_res:
            elapsed = (now - last_kill) / 60
            if elapsed >= limit_minutes:
                try:
                    core.plugin_call(
                        "ksw", "flush_session",
                        f"Idle in RES: no kills for {elapsed:.0f} min "
                        f"(threshold {limit_minutes} min)"
                    )
                except Exception:
                    pass

    # ── ActivityProviderMixin ─────────────────────────────────────────────────

    def has_activity(self) -> bool:
        return self.kills > 0 or self.deaths > 0 or self.fighter_losses > 0

    def get_session_rows(self) -> list[dict]:
        """Kills only."""
        return [r for r in self.get_summary_rows()
                if r["label"] != "Bounties"]

    def get_summary_rows(self) -> list[dict]:
        if not self.has_activity():
            return []
        dur = self._duration_seconds()
        rows: list[dict] = []
        kph = (self.kills / dur * 3600) if dur > 0 else 0
        rows.append({"label": "Kills",    "value": str(self.kills),
                     "rate": f"{kph:.1f} /hr"})
        if self.bounty_total:
            bph = self.bounty_total / dur * 3600 if dur > 0 else 0
            rows.append({"label": "Bounties", "value": fmt_credits(self.bounty_total),
                         "rate": f"{fmt_credits(bph)} /hr"})
        return rows

    def get_tab_rows(self) -> list[dict]:
        rows: list[dict] = []
        dur = self._duration_seconds()
        kph = (self.kills / dur * 3600) if dur > 0 else 0
        rows.append({"label": "Kills",        "value": str(self.kills),
                     "rate": f"{kph:.1f} /hr"})
        if self.bounty_total:
            bph = self.bounty_total / dur * 3600 if dur > 0 else 0
            rows.append({"label": "Bounties",      "value": fmt_credits(self.bounty_total),
                         "rate": f"{fmt_credits(bph)} /hr"})
        if self.bond_total:
            rows.append({"label": "Combat bonds",  "value": fmt_credits(self.bond_total)})
        if self.deaths:
            rows.append({"label": "Deaths",        "value": str(self.deaths)})
        if self.rebuy_paid:
            rows.append({"label": "Rebuy paid",    "value": fmt_credits(self.rebuy_paid)})
        if self.fighter_losses:
            rows.append({"label": "Fighter losses","value": str(self.fighter_losses)})
        return rows

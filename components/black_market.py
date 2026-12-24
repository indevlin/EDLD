"""components/black_market.py — where to sell what a station would not buy.

While the hold (ship or SRV) carries stolen goods, or goods the game marks
illegal at other markets (Market.json's IllegalElsewhere), finds from Spansh
the nearest station with a black market and the nearest one whose controlling
faction is in Boom. Asked again on reaching another system, or when such goods
come aboard. The Ship window's Cargo tab shows the answer.
"""
from __future__ import annotations

import threading
import time

from core.plugin_loader import BasePlugin

SERVICE = "Black Market"
#: Spansh's station field and filter for the controlling faction's state.
STATE_FIELD = "controlling_minor_faction_state"
BOOM = "Boom"
SEARCH_SIZE = 40
RETRY_S = 60


def _place(r: dict) -> dict:
    return {"station": r.get("name") or "?", "system": r.get("system_name") or "",
            "ly": float(r.get("distance") or 0), "ls": r.get("distance_to_arrival"),
            "large_pad": r.get("has_large_pad"), "type": r.get("type") or "",
            "updated": r.get("updated_at") or "", "state": r.get(STATE_FIELD)}


def _stations(rows: list) -> list[dict]:
    return [r for r in rows or [] if "carrier" not in str(r.get("type") or "").lower()]


class BlackMarketPlugin(BasePlugin):
    PLUGIN_NAME = "black_market"
    PLUGIN_DISPLAY = "Black Markets"
    PLUGIN_DESCRIPTION = "Nearest black market, and nearest in Boom, while carrying stolen or illegal-elsewhere goods."
    SUBSCRIBED_EVENTS: list[str] = []

    def on_load(self, core) -> None:
        super().on_load(core)
        self.core = core
        self._lock = threading.Lock()
        self._busy = False
        self.result: dict | None = None

    # ── what is aboard ───────────────────────────────────────────────────────

    def _illegal_elsewhere(self) -> set[str]:
        cargo = self.core._plugins.get("cargo")
        ledger = getattr(cargo, "_ledger", None)
        return ledger.illegal_elsewhere() if ledger is not None else set()

    def flagged(self) -> list[dict]:
        """Goods aboard a black market is for: {key, name, tons, stolen, illegal}."""
        s = self.core.state
        illegal = self._illegal_elsewhere()
        out: dict[str, dict] = {}
        for items in (getattr(s, "cargo_items", None) or {}, getattr(s, "srv_cargo_items", None) or {}):
            for key, it in items.items():
                stolen = bool(it.get("stolen"))
                bad = key in illegal
                if not (stolen or bad):
                    continue
                row = out.setdefault(key, {"key": key, "name": it.get("name_local") or key,
                                           "tons": 0, "stolen": False, "illegal": bad})
                row["tons"] += int(it.get("count", 0) or 0)
                row["stolen"] |= stolen
        return sorted(out.values(), key=lambda r: r["name"])

    # ── lookups ──────────────────────────────────────────────────────────────

    def tick(self, state) -> None:
        if getattr(state, "in_preload", False):
            return
        system = str(getattr(state, "pilot_system", "") or "")
        if not system or not self.flagged():
            return
        with self._lock:
            r = self.result
            if self._busy or (r and r.get("system") == system
                              and (not r.get("error") or time.time() - r["when"] < RETRY_S)):
                return
            self._busy = True
        self.result = {"system": system, "pending": True, "when": time.time()}
        self._refresh()
        threading.Thread(target=self._look, args=(system,), daemon=True, name="black-market").start()

    def _here(self) -> dict | None:
        try:
            x, y, z = (float(v) for v in getattr(self.core.state, "pilot_star_pos", None))
        except (TypeError, ValueError):
            return None
        return {"x": x, "y": y, "z": z}

    def _look(self, system: str) -> None:
        res: dict = {"system": system, "when": time.time()}
        try:
            sp = self.core._plugins.get("spansh")
            coords = self._here()
            if sp is None:
                res["error"] = "The Spansh component is not loaded."
            elif coords is None:
                res["error"] = "Where you are is not known yet."
            else:
                near = _stations(sp.stations_near(coords, SERVICE, size=SEARCH_SIZE))
                res["nearest"] = _place(near[0]) if near else None
                boom = _stations(sp.stations_near(coords, SERVICE, size=SEARCH_SIZE,
                                                  filters={STATE_FIELD: {"value": [BOOM]}}))
                # Checked as well as asked for, as stations_near checks the service.
                res["state_known"] = any(STATE_FIELD in r for r in boom + near)
                boom = [r for r in boom if str(r.get(STATE_FIELD) or "") == BOOM]
                res["boom"] = _place(boom[0]) if boom else None
                if not near and not boom:
                    res["error"] = "Spansh found no black market (or did not answer)."
                if not res["state_known"]:
                    self._log(f"Spansh station results carry no {STATE_FIELD}; "
                              f"keys: {sorted((near or [{}])[0])}")
        except Exception as exc:
            res["error"] = f"Lookup failed: {type(exc).__name__}"
            self._log(f"lookup failed: {exc}")
        self.result = res
        with self._lock:
            self._busy = False
        self._refresh()

    def _log(self, msg: str) -> None:
        try:
            from core import debug as _dbg
            _dbg.log(f"  [black_market] {msg}")
        except Exception:
            pass

    def _refresh(self) -> None:
        q = getattr(self.core, "gui_queue", None)
        if q is not None:
            try:
                q.put_nowait(("plugin_refresh", self.PLUGIN_NAME))
            except Exception:
                pass

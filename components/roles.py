"""components/roles.py — Each ship's role, and what the Role slot shows.

Owns, in plugin storage ("roles"): {ship id: role} for the roles the
commander has set. A ship not in it has the role its fitting suggests
(core/roles.py). The view picked by hand on the panel is held in memory and
lapses when the ship or the situation changes.
"""
from __future__ import annotations

from core import roles as R
from core.plugin_loader import BasePlugin


class RolesPlugin(BasePlugin):
    PLUGIN_NAME = "roles"
    PLUGIN_DISPLAY = "Ship Roles"
    PLUGIN_VERSION = "1.0.0"
    PLUGIN_DESCRIPTION = "Each ship's role, and what the Role slot on the rail shows."
    SUBSCRIBED_EVENTS = ["Loadout", "ShipyardSwap", "LoadGame", "LaunchSRV", "DockSRV",
                         "Disembark", "Embark"]

    def on_load(self, core) -> None:
        self.core = core
        self._override = None          # (ship id, situation, view)
        self._set: dict | None = None

    def on_event(self, event: dict, state) -> None:
        # Getting in or out of something, or a change of ship, ends a pick.
        if not getattr(state, "in_preload", False):
            self._override = None
        self._changed()

    # ── what the commander has set ──────────────────────────────────────────

    def _saved(self) -> dict:
        if self._set is None:
            raw = {}
            storage = getattr(self, "storage", None)
            if storage is not None:
                try:
                    raw = storage.read_json("roles") or {}
                except Exception:
                    raw = {}
            self._set = {str(k): v for k, v in raw.items() if v in R.ROLE_LABEL or v == ""}
        return self._set

    def ship_id(self):
        st = getattr(self.core, "state", None)
        sid = getattr(st, "ship_id", None)
        return None if sid is None else str(sid)

    def ship_role(self) -> str:
        """The current ship's role: set by the commander, else guessed."""
        sid = self.ship_id()
        saved = self._saved()
        if sid is not None and sid in saved:
            return saved[sid]
        return self.guessed()

    def guessed(self) -> str:
        st = getattr(self.core, "state", None)
        return R.guess(getattr(st, "ship_modules", []) or [],
                       int(getattr(st, "cargo_capacity", 0) or 0))

    def role_is_set(self) -> bool:
        return self.ship_id() in self._saved()

    def set_ship_role(self, role: str) -> str:
        """Give the current ship ``role`` ("" for none); it stays until changed."""
        sid = self.ship_id()
        if sid is None:
            return "no ship known yet"
        if role not in R.ROLE_LABEL and role != "":
            return "no such role"
        self._saved()[sid] = role
        storage = getattr(self, "storage", None)
        if storage is not None:
            try:
                storage.write_json(dict(self._saved()), "roles")
            except Exception:
                pass
        self._override = None
        self._changed()
        return f"this ship's role: {R.ROLE_LABEL.get(role, 'none')}"

    # ── what the slot shows ──────────────────────────────────────────────────

    def situation(self) -> str:
        sm = (getattr(self.core, "_plugins", None) or {}).get("surface_mining")
        fn = getattr(sm, "situation", None)
        try:
            return fn() if fn is not None else "ship"
        except Exception:
            return "ship"

    def view(self) -> str:
        """What the slot shows now: a view picked by hand, while the ship and
        the situation are as they were; else Surface out of the ship and the
        ship's role in it."""
        key = (self.ship_id(), self.situation())
        if self._override is not None and self._override[:2] != key:
            self._override = None
        if self._override is not None:
            return self._override[2]
        return R.view_for(key[1], self.ship_role())

    def view_chosen(self) -> bool:
        self.view()
        return self._override is not None

    def set_view(self, view: str) -> str:
        if view not in R.VIEW_LABEL:
            return "no such view"
        self._override = (self.ship_id(), self.situation(), view)
        self._changed()
        return f"showing {R.VIEW_LABEL[view]} until you change ship or get in or out"

    def label(self) -> str:
        return R.label(self.view())

    def _changed(self) -> None:
        gq = getattr(self.core, "gui_queue", None)
        if gq:
            gq.put(("plugin_refresh", "roles"))

    # ── for EDAM ────────────────────────────────────────────────────────────

    def role_actions(self) -> list[dict]:
        view, role = self.view(), self.ship_role()
        acts = [{"id": "view-next", "label": f"Show: {R.VIEW_LABEL.get(view, 'nothing')}"},
                {"id": "role-next", "label": f"Ship role: {R.ROLE_LABEL.get(role, 'none')}"}]
        acts += [{"id": f"view:{v}", "label": n, "row": True} for v, n in R.VIEWS]
        acts += [{"id": f"role:{r}", "label": n, "row": True} for r, n in R.ROLES]
        return acts

    def role_action(self, action: str) -> str:
        if action.startswith("view:"):
            return self.set_view(action.split(":", 1)[1])
        if action.startswith("role:"):
            return self.set_ship_role(action.split(":", 1)[1])
        if action == "view-next":
            ids = [v for v, _n in R.VIEWS]
            cur = self.view()
            return self.set_view(ids[(ids.index(cur) + 1) % len(ids)] if cur in ids else ids[0])
        if action == "role-next":
            ids = [r for r, _n in R.ROLES] + [""]
            cur = self.ship_role()
            return self.set_ship_role(ids[(ids.index(cur) + 1) % len(ids)])
        return "no such action"

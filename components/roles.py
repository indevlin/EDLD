"""components/roles.py — The Role slot's switch: each ship's role, each SRV
type's and on foot's.

Owns, in plugin storage ("roles"): {ship id: role} for the roles the
commander has set. A ship not in it has the role its fitting suggests
(core/roles.py). An SRV type's role, and on foot's, is the Surface panel's mode
for it, kept by components/surface_mining.py with its other settings. Out of the ship
the role follows the commander for the outing (core/surface_modes.py). A look
at Surface from the ship is held in memory and lapses when the ship or the
situation changes.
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
                         "LaunchVessel", "DockVessel",
                         "Disembark", "Embark"]

    def on_load(self, core) -> None:
        self.core = core
        self._look = None          # (ship id, situation) while looking at Surface
        self._set: dict | None = None

    def on_event(self, event: dict, state) -> None:
        # Getting in or out of something, or a change of ship, ends a look.
        if not getattr(state, "in_preload", False):
            self._look = None
        self._changed()

    # ── each ship's role ─────────────────────────────────────────────────────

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
        self._look = None
        self._changed()
        return f"this ship's role: {R.ROLE_LABEL.get(role, 'none')}"

    # ── the switch ───────────────────────────────────────────────────────────

    def _surface(self):
        return (getattr(self.core, "_plugins", None) or {}).get("surface_mining")

    def situation(self) -> str:
        fn = getattr(self._surface(), "situation", None)
        try:
            return fn() if fn is not None else "ship"
        except Exception:
            return "ship"

    def out(self) -> bool:
        return self.situation() != "ship"

    def looking(self) -> bool:
        """Looking at Surface from the ship, until the ship or situation changes."""
        if self._look is not None and self._look != (self.ship_id(), self.situation()):
            self._look = None
        return self._look is not None and not self.out()

    def role(self) -> str:
        """What the switch says now: the surface role out of the ship; in it,
        the ship's role, or the look at Surface."""
        if self.out():
            fn = getattr(self._surface(), "surface_mode", None)
            try:
                return R.ROLE_FOR_MODE.get(fn() if fn is not None else "", "vehicle")
            except Exception:
                return "vehicle"
        if self.looking():
            return R.SURFACE_LOOK
        return self.ship_role()

    def role_chosen(self) -> bool:
        """Set for the moment rather than kept: out of the ship, a mode set
        for this outing (a ground zone puts on-foot in Combat); in it, a look
        at Surface."""
        if self.out():
            fn = getattr(self._surface(), "mode_chosen", None)
            return bool(fn()) if fn is not None else False
        return self.looking()

    def role_why(self) -> str:
        """Out of the ship, why the role is what it is (Surface's mode_why)."""
        fn = getattr(self._surface(), "mode_why", None)
        try:
            return fn() if fn is not None and self.out() else ""
        except Exception:
            return ""

    def set_role(self, role: str) -> str:
        """The one switch. Out of the ship it sets the role of what you are
        in — this SRV type, or on foot — and keeps it, as for a ship; in the
        ship it sets the ship's role, or looks at Surface."""
        sit = self.situation()
        if role not in dict(R.choices(sit)) and not (role == "" and not self.out()):
            return "no such role here"
        if self.out():
            sm = self._surface()
            if sm is None or not hasattr(sm, "set_surface_prefs"):
                return "no Surface panel"
            loadout = sm.loadout() if sit == "foot" and hasattr(sm, "loadout") else ""
            if loadout:
                sm.set_surface_prefs(loadouts={loadout: R.MODE_FOR[role]})
            else:
                sm.set_surface_prefs(defaults={sit: R.MODE_FOR[role]})
            if hasattr(sm, "clear_mode"):
                sm.clear_mode()
            self._changed()
            from core import surface_modes as M
            where = M.SITUATION_LABEL.get(sit, sit)
            if loadout:
                name = getattr(sm, "_loadout_name", lambda: "")() or "this loadout"
                where = f"{name}"
            return f"{where}: {R.LABEL[role]}, until you change it"
        if role == R.SURFACE_LOOK:
            self._look = (self.ship_id(), sit)
            self._changed()
            return "showing Surface until you change ship or get in or out"
        return self.set_ship_role(role)

    def view(self) -> str:
        """The window the slot shows: Surface out of the ship or while looking
        at it; else the ship's role's window ("" for none)."""
        if self.out() or self.looking():
            return "surface"
        return R.view_for("ship", self.ship_role())

    def label(self) -> str:
        return R.label(self.role())

    def _changed(self) -> None:
        gq = getattr(self.core, "gui_queue", None)
        if gq:
            gq.put(("plugin_refresh", "roles"))

    # ── for EDAM ────────────────────────────────────────────────────────────

    def role_actions(self) -> list[dict]:
        role = self.role()
        acts = [{"id": "role-next", "label": f"Role: {R.LABEL.get(role, 'none')}"}]
        acts += [{"id": f"role:{r}", "label": n, "row": True}
                 for r, n in R.choices(self.situation())]
        return acts

    def role_action(self, action: str) -> str:
        if action.startswith("role:"):
            return self.set_role(action.split(":", 1)[1])
        if action == "role-next":
            ids = [r for r, _n in R.choices(self.situation())]
            cur = self.role()
            return self.set_role(ids[(ids.index(cur) + 1) % len(ids)] if cur in ids else ids[0])
        return "no such action"

"""components/ship_health.py — Per-module health and power priority tracking.

Feeds the Ship Health window.

Why this component exists
-------------------------
Nothing else in EDLD carries per-module health.  ``ModulesInfo.json``
carries ``Priority`` but no ``Health`` at all, and the Assets component
parses ``Loadout`` for value and engineering rather than condition.  The
``Loadout`` event is the only source that carries both fields together, so
this component takes ``Loadout`` as its baseline and then applies the
incremental repair and damage events on top of it.

State published on MonitorState
-------------------------------
    ship_modules       list  — [{slot, name_internal, name_display,
                                 priority, on, health, engineering?}]
                               engineering is the Loadout's own: BlueprintName,
                               Level, Quality, ExperimentalEffect
                               health is 0.0–1.0; priority is the raw
                               journal value (0-based)
    ship_hull_exact    float — hull integrity 0.0–1.0, full precision
"""

from pathlib import Path

from core.modifiers import keep as keep_modifiers
from core.plugin_loader import BasePlugin
from data.modules import is_cosmetic_module, normalise_module_name


# Slot prefixes that are purely cosmetic — never damaged, never actionable.
_COSMETIC_PREFIXES = (
    "paintjob", "decal", "shipname", "shipid", "shipkit",
    "weaponcolour", "enginecolour", "vesselvoice", "bobble",
    "stringlights", "nameplate",
)

# How many journal files to search backwards for a baseline Loadout.
_SCAN_JOURNALS = 6


def _is_cosmetic(slot: str, item: str) -> bool:
    """True for a Loadout entry that is decoration."""
    if (slot or "").lower().startswith(_COSMETIC_PREFIXES):
        return True
    i = (item or "").lower()
    return (is_cosmetic_module(i)
            or i.startswith(("bobble_", "string_lights")))


def _clean_module_token(token: str) -> str:
    """Normalize a journal module token to a bare internal name."""
    t = (token or "").strip()
    if t.startswith("$"):
        t = t[1:]
    if t.endswith(";"):
        t = t[:-1]
    if t.endswith("_name"):
        t = t[:-5]
    return t.lower()


class ShipHealthPlugin(BasePlugin):
    PLUGIN_NAME    = "ship_health"
    PLUGIN_DISPLAY = "Ship Health"
    PLUGIN_DESCRIPTION = (
        "Tracks hull, shields, and per-module health and power priority for "
        "the Ship Health window."
    )
    PLUGIN_VERSION = "1.0.0"

    SUBSCRIBED_EVENTS = [
        # Baseline — carries both Health and Priority for every module.
        "Loadout",
        # Incremental condition changes.
        "HullDamage",
        "AfmuRepairs",
        "Repair",
        "RepairAll",
        "RebootRepair",
        # A module engineered: its blueprint, grade and experimental.
        "EngineerCraft",
        # Full resets.
        "Died",
        "Resurrect",
        "SelfDestruct",
    ]

    def on_load(self, core) -> None:
        super().on_load(core)
        s = core.state
        if not hasattr(s, "ship_modules"):
            s.ship_modules = []
        if not hasattr(s, "ship_hull_exact"):
            s.ship_hull_exact = None

        # Restore the last known loadout so the window has content before the
        # first Loadout of the session fires, then try for something fresher
        # from the journals on disk.
        self._restore()
        self._bootstrap_from_journals()

    # ── Persistence ───────────────────────────────────────────────────────────

    def _restore(self) -> None:
        try:
            data = self.storage.read_json() or {}
            mods = data.get("modules")
            if isinstance(mods, list) and mods:
                self.core.state.ship_modules = mods
            hull = data.get("hull_exact")
            if isinstance(hull, (int, float)):
                self.core.state.ship_hull_exact = float(hull)
        except Exception:
            pass

    def _persist(self) -> None:
        try:
            self.storage.write_json({
                "modules":    self.core.state.ship_modules,
                "hull_exact": self.core.state.ship_hull_exact,
            })
        except Exception:
            pass

    # ── Bootstrap ─────────────────────────────────────────────────────────────

    def _bootstrap_from_journals(self) -> None:
        """Seed from the most recent Loadout found on disk.

        Reads newest-first and stops at the first Loadout, so the cost is a
        single partial file read in the common case.
        """
        try:
            from core.journal_index import index_for
            idx = index_for(Path(self.core.journal_dir))
            hit = idx.last(("Loadout",), files=idx.files()[-_SCAN_JOURNALS:])
        except Exception:
            return
        if hit is not None:
            self._apply_loadout(hit[1])

    # ── Event handling ────────────────────────────────────────────────────────

    def on_event(self, event: dict, state) -> None:
        ev = event.get("event")

        match ev:
            case "Loadout":
                self._apply_loadout(event)

            case "HullDamage":
                # Ship hull only — SRV and fighter damage arrive on the same
                # event and are not what this window reports.
                if event.get("PlayerPilot") and not event.get("Fighter"):
                    if getattr(state, "vessel_mode", "ship") != "srv":
                        state.ship_hull_exact = float(event.get("Health") or 0.0)
                        self._changed()

            case "AfmuRepairs":
                target = _clean_module_token(event.get("Module", ""))
                health = event.get("Health")
                if target and health is not None:
                    self._set_health(target, float(health))
                    self._changed()

            case "EngineerCraft":
                self._apply_craft(event, state)

            case "Repair":
                self._apply_repair(event, state)

            case "RepairAll":
                self._repair_everything(state)

            case "RebootRepair":
                # Reboot & repair restores malfunctioning modules to a partial
                # state the event does not quantify.  The following Loadout
                # carries the true figures, so only nudge zeroed modules off
                # the floor and let Loadout correct them.
                slots = {s.lower() for s in (event.get("Modules") or [])}
                if slots:
                    for m in state.ship_modules:
                        if m.get("slot", "").lower() in slots and m.get("health", 1.0) <= 0.0:
                            m["health"] = 0.01
                    self._changed()

            case "Died" | "SelfDestruct":
                # The rebuy delivers a pristine hull; hold that until the next
                # Loadout confirms it.
                self._repair_everything(state)

            case "Resurrect":
                self._repair_everything(state)

    # ── Mutators ──────────────────────────────────────────────────────────────

    def _apply_loadout(self, event: dict) -> None:
        state = self.core.state
        modules = []
        for m in event.get("Modules") or []:
            slot = m.get("Slot", "")
            item = m.get("Item", "")
            if not slot or not item or _is_cosmetic(slot, item):
                continue
            entry = {
                "slot":          slot,
                "name_internal": item,
                "name_display":  normalise_module_name(item),
                "priority":      int(m.get("Priority", 0) or 0),
                "on":            bool(m.get("On", True)),
                "health":        float(m.get("Health", 1.0) or 0.0),
            }
            # Ammunition as the game last wrote it: Loadout comes after
            # rearming and outfitting, not as rounds are fired.
            for key, src in (("ammo_clip", "AmmoInClip"), ("ammo_hopper", "AmmoInHopper")):
                if m.get(src) is not None:
                    entry[key] = int(m[src] or 0)
            eng = m.get("Engineering") or {}
            if eng.get("BlueprintName") or eng.get("ExperimentalEffect"):
                entry["engineering"] = {
                    k: eng[k] for k in ("BlueprintName", "Level", "Quality",
                                        "ExperimentalEffect", "ExperimentalEffect_Localised")
                    if eng.get(k) not in (None, "")}
                mods = keep_modifiers(eng.get("Modifiers"))
                if mods:
                    entry["engineering"]["Modifiers"] = mods
            modules.append(entry)
        state.ship_modules = modules
        state.loadout_at = event.get("_logtime")

        hull = event.get("HullHealth")
        if hull is not None:
            state.ship_hull_exact = float(hull)
        self._changed()

    def _apply_craft(self, event: dict, state) -> None:
        """The crafted module's engineering, until the next Loadout."""
        slot = str(event.get("Slot") or "").lower()
        mod = next((m for m in state.ship_modules
                    if str(m.get("slot") or "").lower() == slot), None)
        if mod is None or not event.get("BlueprintName"):
            return
        eng = dict(mod.get("engineering") or {})
        if str(eng.get("BlueprintName") or "").lower() != str(event["BlueprintName"]).lower():
            eng = {}
        eng.update({"BlueprintName": event["BlueprintName"],
                    "Level": int(event.get("Level") or 0),
                    "Quality": float(event.get("Quality") or 0)})
        fx = event.get("ApplyExperimentalEffect") or event.get("ExperimentalEffect")
        if fx:
            eng["ExperimentalEffect"] = fx
            local = event.get("ExperimentalEffect_Localised")
            if local and not event.get("ApplyExperimentalEffect"):
                eng["ExperimentalEffect_Localised"] = local
            elif event.get("ApplyExperimentalEffect"):
                eng.pop("ExperimentalEffect_Localised", None)
        mod["engineering"] = eng
        self._changed()

    def _apply_repair(self, event: dict, state) -> None:
        """Apply a station Repair event.

        ``Items`` mixes bare keywords with module tokens: ``"Hull"`` for hull
        integrity, ``"Wear"`` for a whole-ship integrity repair, ``"All"`` for
        everything, and ``$module_name;`` tokens for individual modules.
        """
        items = event.get("Items") or []
        if isinstance(items, str):
            items = [items]

        for raw in items:
            token = (raw or "").strip()
            low   = token.lower()
            if low in ("hull", "all", "wear", "paint"):
                if low in ("hull", "all"):
                    state.ship_hull_exact = 1.0
                if low in ("all", "wear"):
                    for m in state.ship_modules:
                        m["health"] = 1.0
                continue
            self._set_health(_clean_module_token(token), 1.0)
        self._changed()

    def _repair_everything(self, state) -> None:
        for m in state.ship_modules:
            m["health"] = 1.0
        state.ship_hull_exact = 1.0
        self._changed()

    def _set_health(self, internal_name: str, health: float) -> None:
        """Set health on every module matching an internal name."""
        if not internal_name:
            return
        for m in self.core.state.ship_modules:
            if m.get("name_internal", "").lower() == internal_name:
                m["health"] = max(0.0, min(1.0, health))

    # ── Notification ──────────────────────────────────────────────────────────

    def _changed(self) -> None:
        self._persist()
        gq = self.core.gui_queue
        if gq:
            gq.put(("ship_health_update", None))

    # ── Query API ─────────────────────────────────────────────────────────────

    def modules_sorted(self) -> list[dict]:
        """Modules ordered for display: priority ascending, then health
        ascending so whatever most needs repairing sits at the top of its
        power group."""
        mods = list(getattr(self.core.state, "ship_modules", []) or [])
        return sorted(
            mods,
            key=lambda m: (int(m.get("priority", 0) or 0),
                           float(m.get("health", 1.0) or 0.0),
                           m.get("name_display", "")),
        )

    def damaged_count(self, threshold: float = 1.0) -> int:
        """How many fitted modules sit below ``threshold`` health."""
        return sum(
            1 for m in getattr(self.core.state, "ship_modules", []) or []
            if float(m.get("health", 1.0) or 0.0) < threshold
        )

    def worst_health(self) -> float | None:
        """Lowest module health on the ship, or None when nothing is known."""
        mods = getattr(self.core.state, "ship_modules", []) or []
        if not mods:
            return None
        return min(float(m.get("health", 1.0) or 0.0) for m in mods)

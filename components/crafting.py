"""components/crafting.py — technology broker unlocks and syntheses planned.

Plans are kept as crafting.plans.json:

    {"plans": {"<id>": {"kind": "broker" | "synthesis", "key": unlock or recipe,
                        "grade": "Basic" | "Standard" | "Premium" | "",
                        "count": n, "done": n}},
     "learned": {recipe: {grade: {material: n}}}}

A TechnologyBroker or Synthesis event whose materials are a plan's counts
one off it. A synthesis the journal records with materials other than
data/crafting.py's is learned and wins from then on.
"""
from __future__ import annotations

import threading

from core.plugin_loader import BasePlugin

GRADES = ("Basic", "Standard", "Premium")
#: The journal's names for syntheses, where they differ from the recipe's.
JOURNAL_NAMES = {"FSD": "FSD Injection", "Limpet": "Limpets", "Fuel": "SRV Refuel",
                 "Repair": "SRV Repair", "Ammo": "SRV Ammo Restock", "AFM": "AFM Refill",
                 "LifeSupport": "Life Support", "Life Support": "Life Support"}


def _mats(rows) -> dict[str, int]:
    return {str(m.get("Name", "")).lower(): int(m.get("Count", 0) or 0)
            for m in rows or [] if m.get("Name")}


class CraftingPlugin(BasePlugin):
    PLUGIN_NAME        = "crafting"
    PLUGIN_DISPLAY     = "Broker & synthesis"
    PLUGIN_VERSION     = "1.0.0"
    PLUGIN_DESCRIPTION = "Technology broker unlocks and syntheses planned, and their materials."

    SUBSCRIBED_EVENTS = ["TechnologyBroker", "Synthesis"]

    def on_load(self, core) -> None:
        super().on_load(core)
        self._lock = threading.Lock()
        self._data = None
        self._last: list[str] = []
        threading.Thread(target=self._bootstrap, daemon=True, name="crafting").start()

    def _bootstrap(self) -> None:
        """Learn from every synthesis in the journals."""
        try:
            from core.journal_index import index_for
            jdir = getattr(self.core, "journal_dir", None)
            if jdir:
                for _f, ev in index_for(jdir).events(["Synthesis"]):
                    with self._lock:
                        self._learn(str(ev.get("Name") or ""), _mats(ev.get("Materials")))
        except Exception as exc:
            from core import debug
            debug.log(f"  [crafting] syntheses not read: {type(exc).__name__}: {exc}",
                      level="WARN")

    # ── storage ───────────────────────────────────────────────────────────────

    def _store(self) -> dict:
        if self._data is None:
            try:
                data = self.storage.read_json("plans") or {}
            except Exception:
                data = {}
            data.setdefault("plans", {})
            data.setdefault("learned", {})
            self._data = data
        return self._data

    def _save(self) -> None:
        try:
            self.storage.write_json(self._store(), "plans")
        except Exception as exc:
            from core import debug
            debug.log(f"  [crafting] plans not saved: {type(exc).__name__}: {exc}", level="WARN")
        gq = getattr(self.core, "gui_queue", None)
        if gq:
            gq.put(("plugin_refresh", "engineering"))

    # ── recipes ───────────────────────────────────────────────────────────────

    def cost(self, kind: str, key: str, grade: str = "") -> tuple[dict, dict]:
        """({material: n}, {commodity: n}) one of a plan takes."""
        from data.crafting import BROKER, SYNTHESIS
        if kind == "broker":
            b = BROKER.get(key) or {}
            return dict(b.get("mats") or {}), dict(b.get("commodities") or {})
        learned = ((self._store().get("learned") or {}).get(key) or {}).get(grade)
        if learned:
            return dict(learned), {}
        return dict(((SYNTHESIS.get(key) or {}).get(grade) or {}).get("mats") or {}), {}

    @staticmethod
    def grades(key: str) -> list[str]:
        from data.crafting import SYNTHESIS
        have = SYNTHESIS.get(key) or {}
        return [g for g in GRADES if g in have]

    @staticmethod
    def label(plan: dict) -> str:
        if plan.get("kind") == "broker":
            return plan.get("key", "")
        return f"{plan.get('key', '')} ({plan.get('grade') or 'Basic'})"

    # ── plans ─────────────────────────────────────────────────────────────────

    @staticmethod
    def left(plan: dict) -> int:
        return max(0, int(plan.get("count", 0)) - int(plan.get("done", 0)))

    def plans(self) -> list[tuple[str, dict]]:
        with self._lock:
            return sorted(self._store()["plans"].items(), key=lambda kv: int(kv[0]))

    def add(self, kind: str, key: str, grade: str = "", count: int = 1) -> str:
        with self._lock:
            plans = self._store()["plans"]
            for pid, p in plans.items():
                if (p.get("kind"), p.get("key"), p.get("grade", "")) == (kind, key, grade):
                    p["count"] = int(p.get("count", 0)) + max(1, int(count))
                    self._save()
                    return pid
            pid = str(1 + max([int(k) for k in plans if str(k).isdigit()] or [0]))
            plans[pid] = {"kind": kind, "key": key, "grade": grade if kind == "synthesis" else "",
                          "count": 1 if kind == "broker" else max(1, int(count)), "done": 0}
            self._save()
            return pid

    def remove(self, pid: str) -> None:
        with self._lock:
            if self._store()["plans"].pop(str(pid), None) is not None:
                self._last = [x for x in self._last if x != str(pid)]
                self._save()

    def mark(self, pid: str) -> bool:
        """One done by hand."""
        with self._lock:
            p = self._store()["plans"].get(str(pid))
            if p is None or self.left(p) <= 0:
                return False
            p["done"] = int(p.get("done", 0)) + 1
            self._last.append(str(pid))
            self._save()
            return True

    def undo(self) -> str:
        with self._lock:
            while self._last:
                pid = self._last.pop()
                p = self._store()["plans"].get(pid)
                if p and int(p.get("done", 0)) > 0:
                    p["done"] -= 1
                    self._save()
                    return self.label(p)
            return ""

    # ── the journal ───────────────────────────────────────────────────────────

    def on_event(self, event: dict, state) -> None:
        ev = event.get("event")
        mats = _mats(event.get("Materials"))
        with self._lock:
            if ev == "Synthesis":
                self._learn(str(event.get("Name") or ""), mats)
            if getattr(state, "in_preload", False):
                return
            kind = "broker" if ev == "TechnologyBroker" else "synthesis"
            for pid, p in sorted(self._store()["plans"].items(), key=lambda kv: int(kv[0])):
                if p.get("kind") != kind or self.left(p) <= 0:
                    continue
                need, _comms = self.cost(kind, p["key"], p.get("grade", ""))
                if need and need == mats:
                    p["done"] = int(p.get("done", 0)) + 1
                    self._save()
                    return

    def _learn(self, name: str, mats: dict) -> None:
        """A synthesis the journal names, with its materials, when they differ."""
        base, _, grade = name.rpartition(" ")
        if grade not in GRADES or not mats:
            return
        from data.crafting import SYNTHESIS
        key = JOURNAL_NAMES.get(base, base)
        if key not in SYNTHESIS or grade not in SYNTHESIS[key]:
            return
        if SYNTHESIS[key][grade]["mats"] == mats:
            return
        learned = self._store()["learned"].setdefault(key, {})
        if learned.get(grade) != mats:
            learned[grade] = mats
            self._save()

    # ── what the plans take ───────────────────────────────────────────────────

    def needs(self) -> tuple[dict, dict]:
        """({material: n}, {commodity: n}) every plan still takes."""
        mats: dict[str, int] = {}
        comms: dict[str, int] = {}
        for _pid, p in self.plans():
            n = self.left(p)
            if not n:
                continue
            m, c = self.cost(p.get("kind", ""), p.get("key", ""), p.get("grade", ""))
            for k, v in m.items():
                mats[k] = mats.get(k, 0) + v * n
            for k, v in c.items():
                comms[k] = comms.get(k, 0) + v * n
        return mats, comms

    def demands(self):
        from core.mat_need import Demand
        mats, _comms = self.needs()
        return [Demand("Broker & synthesis", ship=mats)] if mats else []

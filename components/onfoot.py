"""components/onfoot.py — on-foot engineering plans and the armory.

Keeps the commander's suits, weapons and loadouts (core/armory.py) from every
journal, and the on-foot plans imported from EDOMH (core/onfoot_import.py),
stored as onfoot.plans.json:

    {"plans":    {"<id>": plan},
     "seen":     {item key: {"cls", "mods"}},   # the gear when last counted
     "prices":   {item: {"each", "when"}},      # what a bartender last paid
     "selected": "all" | "<id>"}                # what the On foot tab shows

    plan = {"name", "source", "link", "imported",
            "scope": "all" | item key | "model:<model>",
            "recipes": {recipe: count}, "materials": {name: count},
            "done": {recipe: n}, "adjust": {recipe: n}}

Work is counted from the gear: every class step and new mod an item gains is
one roll of its recipe, taken off the plan filed against that item first,
then one filed against its model, then an overall plan. A plan for a model
can be made for one not yet owned. ``adjust`` holds what was marked by hand.
"""
from __future__ import annotations

import threading
import time

from core.plugin_loader import BasePlugin
from core import armory


#: A plan for a model, owned or not: "model:<journal model name>".
MODEL = "model:"


def step_free(it: dict) -> bool:
    """An item that takes no engineering (the flight suit)."""
    return it.get("kind") == "suit" and it.get("base") not in armory.SUIT_FAMILY


#: Every model a plan can be for: suits, then weapons.
MODELS = tuple(armory.SUIT_FAMILY) + tuple(armory.WEAPON_NAMES)


def model_name(base: str) -> str:
    kind = "suit" if base in armory.SUIT_FAMILY else "weapon"
    return armory.item_name({"kind": kind, "base": base})


class OnFootPlugin(BasePlugin):
    PLUGIN_NAME        = "onfoot"
    PLUGIN_DISPLAY     = "On-foot engineering"
    PLUGIN_VERSION     = "1.0.0"
    PLUGIN_DESCRIPTION = "Suits, weapons and loadouts, and on-foot engineering plans."

    SUBSCRIBED_EVENTS = list(armory.EVENTS) + ["SellMicroResources"]

    def on_load(self, core) -> None:
        super().on_load(core)
        self._lock = threading.Lock()
        self.gear = armory.Gear()
        self._ready = False
        self._data = None
        self._last: list[tuple[str, str]] = []     # rolls marked by hand, newest last
        threading.Thread(target=self._bootstrap, daemon=True, name="onfoot").start()

    # ── storage ───────────────────────────────────────────────────────────────

    def _store(self) -> dict:
        if self._data is None:
            try:
                data = self.storage.read_json("plans") or {}
            except Exception:
                data = {}
            data.setdefault("plans", {})
            self._data = data
        return self._data

    def _save(self) -> None:
        try:
            self.storage.write_json(self._store(), "plans")
        except Exception as exc:
            from core import debug
            debug.log(f"  [onfoot] plans not saved: {type(exc).__name__}: {exc}", level="WARN")
        self._refresh()

    def _refresh(self) -> None:
        gq = getattr(self.core, "gui_queue", None)
        if gq:
            gq.put(("plugin_refresh", "commander"))
            gq.put(("plugin_refresh", "engineering"))

    # ── the gear ──────────────────────────────────────────────────────────────

    def _bootstrap(self) -> None:
        try:
            from core.journal_index import index_for
            jdir = getattr(self.core, "journal_dir", None)
            if jdir:
                for _f, ev in index_for(jdir).events(self.SUBSCRIBED_EVENTS):
                    with self._lock:
                        if not self.gear.apply(ev):
                            self._price(ev)
        except Exception as exc:
            from core import debug
            debug.log(f"  [onfoot] gear not read: {type(exc).__name__}: {exc}", level="WARN")
        with self._lock:
            self._ready = True
            self._count_work()
        self._refresh()

    def on_event(self, event: dict, state) -> None:
        with self._lock:
            if event.get("event") == "SellMicroResources":
                if self._price(event):
                    self._save()
                return
            if not self.gear.apply(event) or not self._ready:
                return
            if getattr(state, "in_preload", False):
                return
            self._count_work()
        self._refresh()

    # ── bartender prices ──────────────────────────────────────────────────────

    def _price(self, ev: dict) -> bool:
        """What a bartender paid each, from a sale of one kind of item."""
        if ev.get("event") != "SellMicroResources":
            return False
        rows = [r for r in ev.get("MicroResources") or [] if r.get("Name")]
        count = sum(int(r.get("Count", 0) or 0) for r in rows)
        if len(rows) != 1 or count <= 0 or not ev.get("Price"):
            return False
        from core.mat_need import norm
        name = rows[0].get("Name_Localised") or rows[0]["Name"]
        self._store().setdefault("prices", {})[norm(name)] = {
            "each": round(int(ev["Price"]) / count), "when": str(ev.get("timestamp", ""))}
        return True

    def price(self, name: str) -> int | None:
        """What a bartender last paid for one ``name``, if a sale was seen."""
        from core.mat_need import norm
        p = (self._store().get("prices") or {}).get(norm(name))
        return int(p["each"]) if p else None

    def _count_work(self) -> None:
        """Credit the work done since the gear was last counted."""
        data = self._store()
        seen = data.get("seen")
        if seen is not None:
            for key, recipe in self.gear.work_since(seen):
                self._credit(key, recipe)
        data["seen"] = self.gear.snapshot()
        self._save()

    def _credit(self, key: str, recipe: str) -> None:
        plans = self._store()["plans"]
        model = MODEL + str((self.gear.items.get(key) or {}).get("base", ""))
        rank = {key: 0, model: 1, "all": 2}
        order = sorted(plans.items(), key=lambda kv: (rank.get(kv[1].get("scope"), 3), kv[0]))
        for _pid, p in order:
            if p.get("scope") not in rank:
                continue
            if self.left(p, recipe) > 0:
                p.setdefault("done", {})[recipe] = p["done"].get(recipe, 0) + 1
                return

    # ── plans ─────────────────────────────────────────────────────────────────

    @staticmethod
    def left(plan: dict, recipe: str) -> int:
        q = int((plan.get("recipes") or {}).get(recipe, 0))
        return max(0, q - int((plan.get("done") or {}).get(recipe, 0))
                   - int((plan.get("adjust") or {}).get(recipe, 0)))

    def plans(self) -> list[tuple[str, dict]]:
        with self._lock:
            return sorted(self._store()["plans"].items(), key=lambda kv: int(kv[0]))

    def plan(self, pid: str) -> dict | None:
        return self._store()["plans"].get(str(pid))

    def add(self, draft: dict, scope: str = "all", link: str = "") -> str:
        with self._lock:
            plans = self._store()["plans"]
            pid = str(1 + max([int(k) for k in plans if str(k).isdigit()] or [0]))
            plans[pid] = {"name": draft.get("name") or "EDOMH plan",
                          "source": draft.get("source", ""),
                          "link": link if link.startswith(("http", "edomh")) else "",
                          "imported": time.strftime("%Y-%m-%d %H:%M"),
                          "scope": scope or "all",
                          "recipes": dict(draft.get("recipes") or {}),
                          "materials": dict(draft.get("materials") or {}),
                          "done": {}, "adjust": {}}
            self._store()["selected"] = pid
            self._save()
            return pid

    def selected(self) -> str:
        """The plan the On foot tab shows, or "all" for every plan's materials."""
        sel = str(self._store().get("selected") or "all")
        return sel if sel == "all" or sel in self._store()["plans"] else "all"

    def select(self, pid: str) -> None:
        if str(pid) != self.selected():
            self._store()["selected"] = str(pid)
            self._save()

    @staticmethod
    def mod_choices(base: str) -> list[tuple[str, str]]:
        """(recipe, label) for every mod a model can take."""
        from data.onfoot_recipes import RECIPES
        suit = base in armory.SUIT_FAMILY
        dmg = armory.weapon_family(base)[1] if not suit else ""
        out = []
        for r, v in RECIPES.items():
            if v.get("cat") != ("suitmod" if suit else "weaponmod"):
                continue
            typed = r.rsplit("_", 1)[-1]
            if typed in ("KINETIC", "LASER", "PLASMA") and typed != dmg:
                continue
            out.append((r, armory.recipe_label(r)))
        return sorted(out, key=lambda x: x[1])

    def new_plan(self, name: str, base: str, have: int, want: int, mods=()) -> str:
        """A plan for a model, owned or not: class ``have`` to ``want``, and
        ``mods``. Filed against the one owned item of that model, else the
        model."""
        kind = "suit" if base in armory.SUIT_FAMILY else "weapon"
        recipes: dict[str, int] = {}
        for c in range(max(1, int(have)) + 1, min(5, int(want)) + 1):
            r = armory.step_recipe({"kind": kind, "base": base}, c)
            if r:
                recipes[r] = recipes.get(r, 0) + 1
        for r in mods:
            recipes[r] = recipes.get(r, 0) + 1
        if not recipes:
            return ""
        scope = self.guess_scope({"base": base})
        return self.add({"name": name or model_name(base), "source": "new",
                         "recipes": recipes}, scope)

    def needs(self, pid: str | None = None) -> dict[str, int]:
        """{material: n} the rolls left take: one plan's, or every plan's."""
        from data.onfoot_recipes import RECIPES
        out: dict[str, int] = {}
        for qid, p in self.plans():
            if pid is not None and qid != str(pid):
                continue
            for r in p.get("recipes") or {}:
                n = self.left(p, r)
                for m, c in ((RECIPES.get(r) or {}).get("mats") or {}).items():
                    out[m] = out.get(m, 0) + c * n
            for m, c in (p.get("materials") or {}).items():
                out[m] = out.get(m, 0) + int(c)
        return {k: v for k, v in out.items() if v}

    def add_recipe(self, pid: str | None, recipe: str, count: int = 1,
                   name: str = "", scope: str = "all") -> str:
        """``count`` rolls of ``recipe`` onto plan ``pid``, or a new plan."""
        from data.onfoot_recipes import RECIPES
        if recipe not in RECIPES or count < 1:
            return ""
        if not pid or self.plan(pid) is None:
            return self.add({"name": name or "My plan", "source": "picked",
                             "recipes": {recipe: count}}, scope)
        with self._lock:
            p = self.plan(pid)
            p.setdefault("recipes", {})[recipe] = int(p["recipes"].get(recipe, 0)) + count
            self._save()
            return str(pid)

    @staticmethod
    def recipe_choices() -> list[tuple[str, str]]:
        """(recipe, label) for every class upgrade and mod, upgrades first."""
        from data.onfoot_recipes import RECIPES
        order = {"upgrade": 0, "suitmod": 1, "weaponmod": 2}
        kind = {"upgrade": "Upgrade", "suitmod": "Suit mod", "weaponmod": "Weapon mod"}
        return [(r, f"{kind.get(v.get('cat'), '')}: {armory.recipe_label(r)}")
                for r, v in sorted(RECIPES.items(),
                                   key=lambda kv: (order.get(kv[1].get("cat"), 3),
                                                   armory.recipe_label(kv[0])))]

    def remove(self, pid: str) -> None:
        with self._lock:
            data = self._store()
            if data["plans"].pop(str(pid), None) is not None:
                self._last = [m for m in self._last if m[0] != str(pid)]
                self._save()

    def mark(self, pid: str, recipe: str) -> bool:
        """One roll of ``recipe`` done by hand."""
        with self._lock:
            p = self.plan(pid)
            if p is None or self.left(p, recipe) <= 0:
                return False
            adj = p.setdefault("adjust", {})
            adj[recipe] = adj.get(recipe, 0) + 1
            self._last.append((str(pid), recipe))
            self._save()
            return True

    def undo(self) -> str:
        """Take back the last roll marked by hand; what it was, or ""."""
        with self._lock:
            while self._last:
                pid, recipe = self._last.pop()
                p = self.plan(pid)
                adj = (p or {}).get("adjust") or {}
                if adj.get(recipe):
                    adj[recipe] -= 1
                    if not adj[recipe]:
                        del adj[recipe]
                    self._save()
                    return armory.recipe_label(recipe)
            return ""

    def import_text(self, text: str, choose=None) -> tuple[list[str], str]:
        """Import a paste: (ids added, message). ``choose(draft, guess)``
        picks a loadout entry's scope; without it the one owned item of that
        model, else overall."""
        from core import onfoot_import
        from core.builds import redirect_target
        try:
            drafts = onfoot_import.drafts(text, fetch=redirect_target)
        except Exception as exc:
            return [], str(exc)
        link = (text or "").strip().split()[0] if (text or "").strip() else ""
        ids = []
        for d in drafts:
            guess = self.guess_scope(d.get("item"))
            scope = choose(d, guess) if choose else guess
            if scope is None:
                continue
            ids.append(self.add(d, scope, link))
        return ids, (f"Imported {len(ids)} plan{'s' if len(ids) != 1 else ''}."
                     if ids else "Nothing imported.")

    def candidates(self, item: dict | None) -> list[tuple[str, str]]:
        """(scope, label) to file a plan under: overall, the draft's model
        (owned or not), each owned item, those of the draft's model first,
        then every other model."""
        out = [("all", "All on-foot plans (overall)")]
        base = (item or {}).get("base")
        if base:
            out.append((MODEL + base, f"Any {model_name(base)} (owned or not)"))
        with self._lock:
            items = sorted(self.gear.items.items(),
                           key=lambda kv: (kv[1].get("base") != base, kv[1]["kind"],
                                           armory.item_name(kv[1])))
        for key, it in items:
            if step_free(it):
                continue
            mods = ", ".join(armory.mod_name(m) for m in it["mods"]) or "no mods"
            out.append((key, f"{armory.item_name(it)} G{it['cls']} — {mods}"))
        out += [(MODEL + b, f"Any {model_name(b)} (owned or not)") for b in MODELS if b != base]
        return out

    def guess_scope(self, item: dict | None) -> str:
        """The owned item a loadout entry is for when only one matches, else
        its model."""
        if not item or not item.get("base"):
            return "all"
        with self._lock:
            match = [k for k, it in self.gear.items.items() if it.get("base") == item.get("base")]
        return match[0] if len(match) == 1 else MODEL + item["base"]

    def scope_label(self, scope: str) -> str:
        if scope == "all":
            return "overall"
        if scope.startswith(MODEL):
            base = scope[len(MODEL):]
            owned = sum(1 for it in self.gear.items.values() if it.get("base") == base)
            return f"any {model_name(base)}" + ("" if owned else " (not owned)")
        it = self.gear.items.get(scope)
        return f"{armory.item_name(it)} G{it['cls']}" if it else "an item no longer owned"

    def demands(self):
        """core/mat_need.Demand per plan: what its rolls still to do take."""
        from core.mat_need import Demand
        out = []
        for pid, p in self.plans():
            need = self.needs(pid)
            if need:
                out.append(Demand(f"On foot: {p.get('name', '')}", foot=need))
        return out

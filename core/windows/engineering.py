"""core/windows/engineering.py — the Engineering window: Fitting, On foot,
Unlocks and Materials.

Fitting   one ship at a time, owned or planned: what is fitted beside the build
          planned for it, the work still to do, and the materials that work
          takes against what is held. Planned builds are for hulls not yet
          owned, and can be moved onto an owned hull of the same type.
On foot   one on-foot plan at a time (or every plan's materials, pinned
          first): the rolls still to do and its materials, as Materials
          shows them.
Crafting  technology broker unlocks and syntheses planned.
Unlocks   every engineer not yet unlocked and what is left to do for each.
Materials every material held or required, by kind, with what the plans
          and remaining unlocks require of it, what is short and what is
          surplus: they travel with every ship, so they are not the Ship
          window's.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from core.windows import R, Tab

#: Material kinds, in the order the Materials tab presents them.
GRADES = (
    ("raw",          "Raw"),
    ("manufactured", "Mfg"),
    ("encoded",      "Enc"),
    ("components",   "Comp"),
    ("items",        "Items"),
    ("data",         "Data"),
)

#: What the build dialog takes, worded once for both front ends.
IMPORT_HINT = ("Paste an EDSY or Coriolis link (long or short), an EDOMH link, "
               "or SLEF JSON exported by EDSY, Coriolis or EDSX.")

#: The choice at the foot of the ship list that starts a planned build.
NEW_PLAN = "new"
NEW_PLAN_LABEL = "New (Planned)…"


def _plugin(core, name: str):
    return (getattr(core, "_plugins", None) or {}).get(name)


# ── Materials ────────────────────────────────────────────────────────────────

#: The Materials table's columns: (title, width in characters).
MAT_COLUMNS = (("Have", 5), ("Required", 8), ("Short", 5), ("Surplus", 7))
#: On-foot pages add what a bartender last paid each.
VALUE_COLUMN = ("Value", 8)
FOOT_PAGES = ("components", "items", "data")


def materials(core) -> Tab:
    """Every material held or required, by kind: what is held, what the
    builds, on-foot plans and remaining unlocks require (core/mat_need.py),
    what is short and what is surplus."""
    from core import mat_need
    pages_rows = mat_need.table(core)
    plug = _plugin(core, "onfoot")
    pages = []
    for key, label in GRADES:
        items = pages_rows.get(key) or []
        foot = key in FOOT_PAGES and plug is not None
        if not items:
            rows = [R.text("— none —", "dim")]
        else:
            rows = [R.table("Material", MAT_COLUMNS + ((VALUE_COLUMN,) if foot else ()))]
            for r in items:
                cls = ("val health-crit" if r.short
                       else "val health-good" if r.required else "val")
                vals = [str(r.have), str(r.required or "—"), str(r.short or "—"),
                        str(r.surplus or "—")]
                if foot:
                    each = plug.price(r.name)
                    vals.append(f"{each:,}" if each else "—")
                rows.append(R.cells(r.name, vals, cls))
        pages.append(Tab(key, label, rows))
    return Tab("materials", "Materials", pages=pages)


# ── On foot ──────────────────────────────────────────────────────────────────

#: The On foot tab's columns.
FOOT_COLUMNS = (("Left", 4), ("Rolls", 5))
#: Row action: one roll of a recipe done by hand ("roll:<plan id>:<recipe>").
ROLL_ACTION = "roll:"
FOOT_HINT = ("Paste an EDOMH on-foot wishlist or loadout link (https://link.edomh.nl/… "
             "or edomh://…), or EDOMH's text export of a wishlist.")


ALL_PLANS = "all"
ALL_PLANS_LABEL = "All Plan Materials"
#: The kinds of on-foot material, in the Materials tab's order.
FOOT_KINDS = (("components", "Components"), ("items", "Goods"), ("data", "Data"))


def foot_choices(core) -> list[tuple[str, str]]:
    """(id, label) for the On foot picker: every plan's materials, pinned
    first, then each plan."""
    plug = _plugin(core, "onfoot")
    if plug is None:
        return []
    return [(ALL_PLANS, ALL_PLANS_LABEL)] + [
        (pid, f"{p.get('name', '')} · {plug.scope_label(p.get('scope', 'all'))}")
        for pid, p in plug.plans()]


def mat_rows(core, need: dict[str, int], plug=None) -> list:
    """``need`` ({on-foot material: n}) as the Materials tab draws it, by
    kind: Have, Required (here, ``need``), Short, and Surplus beyond
    everything every plan and unlock requires; materials outside ``need``
    are left out."""
    from core import mat_need
    from data.onfoot_recipes import KINDS
    every = {r.key: r for rows in mat_need.table(core).values() for r in rows
             if r.page in dict(FOOT_KINDS)}
    by: dict[str, list] = {}
    for name, n in need.items():
        g = every.get(mat_need.norm(name))
        have = g.have if g else 0
        by.setdefault(mat_need.FOOT_PAGE.get(KINDS.get(name, ""), "items"), []).append(
            (g.name if g else name, have, n, max(0, n - have), g.surplus if g else 0))
    rows: list = []
    for page, title in FOOT_KINDS:
        items = sorted(by.get(page) or [])
        if not items:
            continue
        rows.append(R.hdr(title))
        rows.append(R.table("Material", MAT_COLUMNS + ((VALUE_COLUMN,) if plug else ())))
        for name, have, req, short, surplus in items:
            vals = [str(have), str(req or "—"), str(short or "—"), str(surplus or "—")]
            if plug:
                each = plug.price(name)
                vals.append(f"{each:,}" if each else "—")
            rows.append(R.cells(name, vals, "val health-crit" if short else "val health-good"))
    return rows


def onfoot_tab(core) -> Tab:
    """The on-foot plan picked (foot_choices): the rolls of each recipe
    still to do, who does them, and its materials as the Materials tab shows
    them; or, pinned first, every plan's materials together. Pressing a
    recipe marks one roll done; class steps and mods gained in game are
    counted off as they happen."""
    from core import armory
    from data.onfoot_recipes import RECIPES
    plug = _plugin(core, "onfoot")
    if plug is None:
        return Tab("onfoot", "On foot", [R.text("On-foot engineering is off.", "dim")])
    plans = dict(plug.plans())
    if not plans:
        return Tab("onfoot", "On foot",
                   [R.text("No on-foot plans. New plan… makes one; " + FOOT_HINT, "dim")])
    sel = plug.selected()
    if sel == ALL_PLANS:
        rows: list = [R.hdr(f"{ALL_PLANS_LABEL} · {len(plans)} plan"
                            + ("s" if len(plans) != 1 else ""))]
        need = plug.needs()
        rows += mat_rows(core, need, plug) or [R.text("Every plan is done.", "health-good")]
        return Tab("onfoot", "On foot", rows)
    p = plans[sel]
    recipes = p.get("recipes") or {}
    total = sum(int(n) for n in recipes.values())
    left = sum(plug.left(p, r) for r in recipes)
    rows = [R.hdr(f"{p.get('name', '')} · {plug.scope_label(p.get('scope', 'all'))}")]
    if recipes:
        rows.append(R.kv("Rolls left", f"{left} of {total}",
                         "val health-good" if not left else "val"))
        rows.append(R.table("Recipe", FOOT_COLUMNS))
        for r in sorted(recipes, key=lambda r: (plug.left(p, r) == 0, armory.recipe_label(r))):
            n = plug.left(p, r)
            rec = RECIPES.get(r) or {}
            eng = ("Pioneer Supplies" if rec.get("cat") == "upgrade"
                   else ", ".join(rec.get("engineers") or []) or "—")
            rows.append(R.cells(armory.recipe_label(r), [str(n or "—"), str(recipes[r])],
                                "val dim" if not n else "val",
                                f"{ROLL_ACTION}{sel}:{r}" if n else None))
            rows.append(R.note(eng, "  "))
    rows += mat_rows(core, plug.needs(sel), plug)
    if p.get("imported"):
        how = {"new": "made here", "picked": "picked here"}.get(
            p.get("source", ""), f"from EDOMH {p.get('source', '')}")
        rows.append(R.text(f"Added {p['imported']}, {how}", "dim"))
    return Tab("onfoot", "On foot", rows)


# ── Broker & synthesis ───────────────────────────────────────────────────────

#: Row action: one of a crafting plan done by hand ("craft:<plan id>").
CRAFT_ACTION = "craft:"
CRAFT_COLUMNS = (("Left", 4), ("Of", 4))


def _mat_name(db, key: str) -> str:
    m = db.material(key) if db else None
    return m.name if m else key


def crafting_tab(core) -> Tab:
    """Technology broker unlocks and syntheses planned: how many are left,
    and what of their materials and commodities is short."""
    from core import shipdata, mat_need
    plug = _plugin(core, "crafting")
    if plug is None:
        return Tab("crafting", "Crafting", [R.text("Broker & synthesis planning is off.", "dim")])
    plans = plug.plans()
    if not plans:
        return Tab("crafting", "Crafting",
                   [R.text("No technology broker unlocks or syntheses planned. "
                           "Add… plans one.", "dim")])
    db = shipdata.load()
    rows: list = []
    for kind, title in (("broker", "Technology broker"), ("synthesis", "Synthesis")):
        mine = [(pid, p) for pid, p in plans if p.get("kind") == kind]
        if not mine:
            continue
        rows.append(R.hdr(title))
        rows.append(R.table("Plan", CRAFT_COLUMNS))
        for pid, p in mine:
            n = plug.left(p)
            rows.append(R.cells(plug.label(p), [str(n or "—"), str(p.get("count", 0))],
                                "val" if n else "val dim",
                                f"{CRAFT_ACTION}{pid}" if n else None))
            if kind == "synthesis":
                from data.crafting import SYNTHESIS
                eff = ((SYNTHESIS.get(p["key"]) or {}).get(p.get("grade")) or {}).get("effect")
                if eff:
                    rows.append(R.note(eff, "  "))
    mats, comms = plug.needs()
    held = mat_need.held(core, db)
    short = []
    for k, n in sorted(mats.items(), key=lambda kv: _mat_name(db, kv[0])):
        r = held.get(("ship", k))
        gap = n - (r.have if r else 0)
        if gap > 0:
            short.append(f"{gap}× {_mat_name(db, k)}")
    cargo = getattr(core.state, "cargo_items", None) or {}
    for name, n in sorted(comms.items()):
        want = mat_need.norm(name).rstrip("s")
        have = sum(int(d.get("count", 0) or 0) for k, d in cargo.items()
                   if mat_need.norm(k).rstrip("s") == want
                   or mat_need.norm((d or {}).get("name_local")).rstrip("s") == want)
        if n > have:
            short.append(f"{n - have}× {name} (cargo)")
    if mats or comms:
        rows.append(R.kv("Materials", f"{len(short)} short" if short else "all held",
                         "val health-crit" if short else "val health-good"))
        rows += [R.note(x, "  ", "health-crit") for x in short]
    return Tab("crafting", "Crafting", rows)


def crafting_choices() -> list[tuple[str, str, str]]:
    """(kind, key, label) for every unlock and recipe the Add dialog offers."""
    from data.crafting import BROKER, SYNTHESIS
    out = [("broker", k, f"Broker: {k}") for k in sorted(BROKER)]
    out += [("synthesis", k, f"Synthesis: {k}") for k in sorted(SYNTHESIS)]
    return out


# ── Unlocks ──────────────────────────────────────────────────────────────────

def _need_have(core, need) -> int | None:
    """How much of a countable requirement is held."""
    from core import mat_need
    s = core.state
    if need.kind == "mat":
        for attr in ("materials_raw", "materials_manufactured", "materials_encoded"):
            d = (getattr(s, attr, None) or {}).get(need.items[0] if need.items else "")
            if d:
                return int(d.get("count", 0) or 0)
        return 0
    if need.kind == "onfoot":
        held = mat_need.held(core, None)
        return sum(held[("foot", mat_need.norm(n))].have for n in need.items
                   if ("foot", mat_need.norm(n)) in held)
    if need.kind == "commodity":
        cargo = getattr(s, "cargo_items", None) or {}
        want = {mat_need.norm(n).rstrip("s") for n in need.items}
        return sum(int(d.get("count", 0) or 0) for k, d in cargo.items()
                   if mat_need.norm(k).rstrip("s") in want
                   or mat_need.norm((d or {}).get("name_local")).rstrip("s") in want)
    return None


def unlocks_tab(core) -> Tab:
    """Remaining Unlocks: every engineer not yet unlocked, ship and on foot,
    with the requirements still open and how much of each is held. Their
    materials count as required on the Materials tab."""
    from core import unlocks
    left = unlocks.remaining(core.state)
    if not unlocks.progress(core.state):
        return Tab("unlocks", "Unlocks",
                   [R.text("Waiting for the game's engineer progress (sent at login).", "dim")])
    if not left:
        return Tab("unlocks", "Unlocks", [R.text("Every engineer unlocked.", "health-good")])
    rows: list = []
    kind = None
    for e in left:
        if e.engineer.kind != kind:
            kind = e.engineer.kind
            rows.append(R.hdr("Ship engineers" if kind == "ship" else "On-foot engineers"))
        rows.append(R.kv(e.engineer.name, e.progress or "Not discovered", "val dim"))
        rows.append(R.note(f"{e.engineer.system} · {e.engineer.base}", "  "))
        for n in e.needs:
            have = _need_have(core, n) if n.count else None
            text = n.text
            if have is None:
                rows.append(R.note("• " + text, "  ", "val"))
            else:
                cls = "health-good" if have >= n.count else "val"
                rows.append(R.note(f"• {text} — {min(have, n.count)}/{n.count}", "  ", cls))
    return Tab("unlocks", "Unlocks", rows)


# ── Ships ────────────────────────────────────────────────────────────────────

def _ship_type_name(ship_type: str) -> str:
    """A hull's name, from the tables, else EDLD's own."""
    return hull_name(ship_type)


def hull_name(ship_type: str) -> str:
    from core import shipdata
    db = shipdata.load()
    hull = db.ship(ship_type) if db is not None else None
    if hull is not None:
        return hull.name
    from data.ships import normalise_ship_name
    return normalise_ship_name(ship_type) or ship_type


def owned_ships(core) -> list[dict]:
    from core.windows.commander import _all_ships
    return [s for s in _all_ships(core.state) if s.get("ship_id") is not None]


def ship_label(ship: dict) -> str:
    name = str(ship.get("name") or "").strip()
    ident = str(ship.get("ident") or "").strip()
    kind = ship.get("type_display") or _ship_type_name(str(ship.get("type") or ""))
    named = f"{name} ({ident})" if name and ident else (name or ident)
    return f"{named} · {kind}" if named else str(kind)


def plan_labels(planned: dict) -> dict[str, str]:
    """"<type> (planned)" for each plan, numbered where a type repeats."""
    out: dict[str, str] = {}
    seen: dict[str, int] = {}
    for pid in sorted(planned, key=lambda k: int(k) if str(k).isdigit() else 0):
        t = _ship_type_name(str((planned[pid] or {}).get("ship") or ""))
        seen[t] = seen.get(t, 0) + 1
        out[pid] = f"{t} (planned)" if seen[t] == 1 else f"{t} (planned {seen[t]})"
    return out


def choices(core) -> list[tuple[str, str]]:
    """(key, label) for the ship list: owned ships, planned builds, then the
    choice that starts a new plan."""
    out = [(f"ship:{s['ship_id']}", ship_label(s)) for s in owned_ships(core)]
    eng = _plugin(core, "engineering")
    if eng is not None:
        labels = plan_labels(eng.planned())
        out += [(f"plan:{pid}", labels[pid]) for pid in labels]
    out.append((NEW_PLAN, NEW_PLAN_LABEL))
    return out


def ship_types(core) -> list[tuple[str, str]]:
    """(journal id, name) for every hull a plan can be for."""
    from core import shipdata
    db = shipdata.load()
    if db is not None and db.ships:
        return db.ship_types()
    from data.ships import SHIP_NAME_MAP
    seen: dict[str, str] = {}
    for key, name in SHIP_NAME_MAP.items():
        if " " in key or "fighter" in key or name in ("SRV", "Nomad") or name in seen:
            continue
        seen[name] = key
    return sorted(((k, n) for n, k in seen.items()), key=lambda p: p[1].lower())


def current_fit(core, ship_id) -> list[dict]:
    """A ship's fitted modules: the live ones for the ship flown, the last
    Loadout seen for any other."""
    cur = getattr(core.state, "assets_current_ship", None) or {}
    try:
        flown = cur.get("ship_id") is not None and int(cur["ship_id"]) == int(ship_id)
    except (TypeError, ValueError):
        flown = False
    if flown:
        live = list(getattr(core.state, "ship_modules", None) or [])
        if live:
            return live
    assets = _plugin(core, "assets")
    if assets is not None and hasattr(assets, "loadout_for"):
        lo = assets.loadout_for(ship_id)
        if lo:
            return lo
    for s in owned_ships(core):
        if str(s.get("ship_id")) == str(ship_id):
            return list(s.get("loadout") or [])
    return []


# ── Slots ────────────────────────────────────────────────────────────────────

_CORE = {"armour": ("Bulkheads", 0), "powerplant": ("Power Plant", 1),
         "mainengines": ("Thrusters", 2), "frameshiftdrive": ("Frame Shift Drive", 3),
         "lifesupport": ("Life Support", 4), "powerdistributor": ("Power Distributor", 5),
         "radar": ("Sensors", 6), "fueltank": ("Fuel Tank", 7)}
_HP = re.compile(r"^(tiny|small|medium|large|huge)(mining)?hardpoint(\d+)$")
_HP_SIZE = {"huge": 4, "large": 3, "medium": 2, "small": 1}
_OPT = re.compile(r"^slot(\d+)_size(\d+)$")
_MIL = re.compile(r"^military(\d+)$")


def slot_label(slot: str) -> str:
    s = (slot or "").lower()
    if s in _CORE:
        return _CORE[s][0]
    m = _HP.match(s)
    if m:
        if m.group(1) == "tiny":
            return f"Utility {int(m.group(3))}"
        return (f"{m.group(1).title()}{' Mining' if m.group(2) else ''} "
                f"{int(m.group(3))}")
    m = _OPT.match(s)
    if m:
        return f"Optional {int(m.group(1))} ({m.group(2)})"
    m = _MIL.match(s)
    if m:
        return f"Military {int(m.group(1))}"
    words = re.sub(r"(?<=[a-z])(?=[A-Z0-9])", " ", slot or "").replace("_", " ")
    return re.sub(r"\s*0*(\d+)$", r" \1", words).strip() or slot


def slot_order(slot: str) -> tuple:
    s = (slot or "").lower()
    if s in _CORE:
        return (0, _CORE[s][1], 0)
    m = _HP.match(s)
    if m:
        if m.group(1) == "tiny":
            return (2, 0, int(m.group(3)))
        return (1, 4 - _HP_SIZE[m.group(1)], int(m.group(3)) + (100 if m.group(2) else 0))
    m = _OPT.match(s)
    if m:
        return (3, int(m.group(1)), 0)
    m = _MIL.match(s)
    if m:
        return (4, int(m.group(1)), 0)
    return (3, 50, 0, s)


#: Slots the game fills itself, which build tools leave out.
_BUILT_IN = ("cargohatch", "planetaryapproachsuite", "paintjob", "decal", "shipname",
             "shipid", "shipkit", "weaponcolour", "enginecolour", "vesselvoice", "bobble",
             "stringlights", "nameplate", "datalinkscanner", "codexscanner",
             "discoveryscanner", "colonisationsuite", "shipcockpit", "cockpit")


def fitted(mods) -> list[dict]:
    """The modules a fitting is compared on: no cosmetics or built-ins."""
    from data.modules import is_cosmetic_module
    out = []
    for m in mods or []:
        slot = str(m.get("slot") or "")
        item = str(m.get("item") or m.get("name_internal") or "")
        if not slot or not item or slot.lower().startswith(_BUILT_IN) \
                or is_cosmetic_module(item.lower()):
            continue
        out.append(m)
    return out


def _item(m: Optional[dict]) -> str:
    i = str((m or {}).get("item") or (m or {}).get("name_internal") or "").lower()
    return i[:-5] if i.endswith("_free") else i


def module_name(item: str) -> str:
    from data.modules import normalise_module_name
    return str(normalise_module_name(item)) if item else ""


def eng_line(eng: Optional[dict]) -> str:
    """The Ship window's engineering line, with the share of the grade
    rolled when it is not all of it."""
    from core.windows.ship import engineering_line
    text = engineering_line(eng)
    q = (eng or {}).get("Quality")
    if text and (eng or {}).get("BlueprintName") and q is not None and 0 < float(q) < 0.999:
        text = text.replace(f"G{int(eng.get('Level') or 0)} ",
                            f"G{int(eng.get('Level') or 0)} {float(q) * 100:.0f}% ", 1)
    return text


# ── The Fitting view ─────────────────────────────────────────────────────────

@dataclass
class SlotRow:
    slot: str
    label: str
    current: str = ""
    current_eng: str = ""
    target: str = ""
    target_eng: str = ""
    #: "" the same; "eng" the module matches, its engineering does not;
    #: "module" a different module; "added" only in the target; "removed"
    #: only fitted now.
    state: str = ""


#: Fitting status once the ship matches its target.
DONE_STATUS = "Build complete: the ship matches its target."


@dataclass
class FittingView:
    key: str = ""
    label: str = ""
    planned: bool = False
    ship_type: str = ""
    has_target: bool = False
    target_source: str = ""
    target_url: str = ""
    slots: list = field(default_factory=list)       # [SlotRow]
    work: list = field(default_factory=list)        # model rows
    needs: list = field(default_factory=list)       # model rows
    short: int = 0                                  # materials short, units
    working: bool = False                           # a target with work left
    apply_to: list = field(default_factory=list)    # [(key, label)]
    status: str = ""


def _eng_state(c: dict, t: dict) -> bool:
    ce, te = (c or {}).get("engineering") or {}, (t or {}).get("engineering") or {}
    if str(te.get("BlueprintName") or "").lower() != str(ce.get("BlueprintName") or "").lower():
        return bool(te.get("BlueprintName"))
    if te.get("BlueprintName") and (
            int(ce.get("Level") or 0) < int(te.get("Level") or 0)
            or (int(ce.get("Level") or 0) == int(te.get("Level") or 0)
                and float(ce.get("Quality") or 0) + 1e-6 < float(te.get("Quality") or 1))):
        return True
    tf = str(te.get("ExperimentalEffect") or "").lower()
    return bool(tf) and tf != str(ce.get("ExperimentalEffect") or "").lower()


def compare(current: list, target: Optional[dict]) -> list[SlotRow]:
    cur = {str(m.get("slot")).lower(): m for m in fitted(current)}
    tgt = {str(m.get("slot")).lower(): m for m in fitted((target or {}).get("modules"))}
    names = {}
    for m in fitted(current) + fitted((target or {}).get("modules")):
        names.setdefault(str(m.get("slot")).lower(), str(m.get("slot")))
    rows = []
    for key in sorted(names, key=lambda k: slot_order(names[k])):
        c, t = cur.get(key), tgt.get(key)
        row = SlotRow(names[key], slot_label(names[key]),
                      module_name(str((c or {}).get("item") or (c or {}).get("name_internal") or "")),
                      eng_line((c or {}).get("engineering")),
                      module_name(str((t or {}).get("item") or "")),
                      eng_line((t or {}).get("engineering")))
        if target is None:
            row.state = ""
        elif c is None:
            row.state = "added"
        elif t is None:
            row.state = "removed"
        elif _item(c) != _item(t):
            row.state = "module"
        elif _eng_state(c, t):
            row.state = "eng"
        rows.append(row)
    return rows


def _resolve_key(core, key: Optional[str]) -> str:
    eng = _plugin(core, "engineering")
    keys = [k for k, _l in choices(core) if k != NEW_PLAN]
    want = key or (eng.selected() if eng is not None else "")
    if want in keys:
        return want
    cur = getattr(core.state, "assets_current_ship", None) or {}
    if cur.get("ship_id") is not None and f"ship:{cur['ship_id']}" in keys:
        return f"ship:{cur['ship_id']}"
    return keys[0] if keys else ""


def fitting(core, key: Optional[str] = None) -> FittingView:
    """The Fitting tab for ``key`` (the remembered choice when None)."""
    from core import shipdata
    from core import eng_plan as P
    view = FittingView()
    key = _resolve_key(core, key)
    view.key = key
    labels = dict(choices(core))
    view.label = labels.get(key, "")
    eng = _plugin(core, "engineering")
    if not key:
        view.status = "No ships yet: they come with the first Loadout."
        return view
    kind, _, ident = key.partition(":")
    target = eng.target(key) if eng is not None else None
    view.has_target = bool(target)
    if target:
        view.target_source = str(target.get("source") or "")
        view.target_url = str(target.get("url") or "")
    if kind == "plan":
        view.planned = True
        plan = (eng.planned() if eng is not None else {}).get(ident) or {}
        view.ship_type = str(plan.get("ship") or "")
        current: list = []
        view.apply_to = [(f"ship:{s['ship_id']}", ship_label(s)) for s in owned_ships(core)
                         if str(s.get("type") or "").lower() == view.ship_type]
    else:
        ship = next((s for s in owned_ships(core) if str(s["ship_id"]) == ident), {})
        view.ship_type = str(ship.get("type") or "").lower()
        current = current_fit(core, ident)
    view.slots = compare(current, target)
    if not target:
        view.status = ("No build yet. Add one with Build…" if view.planned
                       else "No target build. Add one with Target…")
        return view
    if not current and not view.planned:
        view.status = "No Loadout seen for this ship yet: board it once to read its fitting."
    stored = list(getattr(core.state, "assets_stored_modules", None) or [])
    db = shipdata.load()
    steps = P.delta(fitted(current), {"modules": fitted(target.get("modules"))}, stored,
                    P.rank_lookup(core.state, db))
    view.work = work_rows(steps, db)
    view.working = bool(steps)
    if not steps:
        view.status = DONE_STATUS
    if db is None:
        view.status = f"The engineering tables could not be read ({shipdata.last_error()})."
        return view
    needs, unknown = P.materials(steps, db)
    rows = P.shortfall(needs, P.holdings(core.state))
    view.needs = need_rows(rows) if steps else []
    view.short = sum(n.short for n in rows)
    if unknown:
        view.status = "Not priced: " + ", ".join(unknown)
    return view


# ── Picking a blueprint ──────────────────────────────────────────────────────

def _build_modules(core, key: str) -> list[dict]:
    """The modules a blueprint is set on: the target's, else what is fitted."""
    eng = _plugin(core, "engineering")
    target = eng.target(key) if eng is not None else None
    if target:
        return fitted(target.get("modules"))
    kind, _, ident = key.partition(":")
    if kind != "ship":
        return []
    return [{"slot": str(m.get("slot")), "item": _item(m).lower(),
             "on": bool(m.get("on", True)), "priority": int(m.get("priority") or 0),
             **({"engineering": {k: v for k, v in (m.get("engineering") or {}).items()
                                 if k in ("BlueprintName", "Level", "Quality",
                                          "ExperimentalEffect") and v}}
                if (m.get("engineering") or {}).get("BlueprintName") else {})}
            for m in fitted(current_fit(core, ident))]


def blueprint_slots(core, key: str) -> list[tuple[str, str]]:
    """(slot, label) for every slot whose module takes a blueprint."""
    from core import shipdata
    db = shipdata.load()
    out = []
    for m in sorted(_build_modules(core, key), key=lambda m: slot_order(m["slot"])):
        mod = db.module(m["item"]) if db else None
        if mod and (db.mtypes.get(mod.mtype) or {}).get("blueprints"):
            out.append((m["slot"], f"{slot_label(m['slot'])}: {module_name(m['item'])}"))
    return out


def blueprint_options(core, key: str, slot: str):
    """(blueprints [(key, name, max grade)], experimentals [(key, name)],
    the slot's engineering now) for ``slot``."""
    from core import shipdata
    db = shipdata.load()
    m = next((m for m in _build_modules(core, key) if m["slot"] == slot), None)
    mod = db.module(m["item"]) if db and m else None
    if mod is None:
        return [], [], {}
    mt = db.mtypes.get(mod.mtype) or {}
    bps = [(k, db.blueprints[k].name, db.blueprints[k].maxgrade)
           for k in mt.get("blueprints", []) if k in db.blueprints]
    effs = [(k, db.effects[k].name) for k in mt.get("expeffects", []) if k in db.effects]
    return bps, effs, dict(m.get("engineering") or {})


def set_blueprint(core, key: str, slot: str, bp_key: str, grade: int,
                  effect_key: str = "") -> bool:
    """Make ``slot``'s target ``bp_key`` at ``grade`` (fully rolled), with an
    experimental or none; a ship without a target gets one from its fitting."""
    from core import shipdata
    import copy
    db = shipdata.load()
    eng = _plugin(core, "engineering")
    if db is None or eng is None or bp_key not in db.blueprints:
        return False
    target = copy.deepcopy(eng.target(key)) if eng.target(key) else None
    if target is None:
        kind, _, ident = key.partition(":")
        ship = next((s for s in owned_ships(core) if str(s["ship_id"]) == ident), None)
        if kind != "ship" or ship is None:
            return False
        target = {"ship": str(ship.get("type") or "").lower(), "name": "", "ident": "",
                  "source": "EDLD", "url": "", "modules": _build_modules(core, key)}
    m = next((m for m in target.get("modules") or [] if m.get("slot") == slot), None)
    if m is None:
        return False
    bp = db.blueprints[bp_key]
    e = {"BlueprintName": bp.fdname, "Level": max(1, min(int(grade), bp.maxgrade)),
         "Quality": 1.0}
    if effect_key and effect_key in db.effects:
        e["ExperimentalEffect"] = db.effects[effect_key].fdname
    m["engineering"] = e
    eng.set_target(key, target)
    return True


# ── Export ───────────────────────────────────────────────────────────────────

def export_choices(core, key: str) -> list[tuple[str, str]]:
    """(which, label) for what Export can send: the fitting, the target."""
    eng = _plugin(core, "engineering")
    kind, _, ident = (key or "").partition(":")
    out = []
    if kind == "ship" and current_fit(core, ident):
        out.append(("current", "Current fitting"))
    if eng is not None and eng.target(key):
        out.append(("target", "Build" if kind == "plan" else "Target build"))
    return out


def export_build(core, key: str, which: str) -> Optional[dict]:
    """The build Export sends: the ship as fitted, or its target."""
    eng = _plugin(core, "engineering")
    kind, _, ident = (key or "").partition(":")
    if which == "target":
        return eng.target(key) if eng is not None else None
    if kind != "ship":
        return None
    ship = next((s for s in owned_ships(core) if str(s["ship_id"]) == ident), {})
    mods = current_fit(core, ident)
    if not mods:
        return None
    return {"ship": str(ship.get("type") or "").lower(), "name": str(ship.get("name") or ""),
            "ident": str(ship.get("ident") or ""),
            "modules": [{"slot": m.get("slot"), "item": _item(m).lower(),
                         "on": m.get("on", True), "priority": m.get("priority", 0),
                         "engineering": m.get("engineering") or {}} for m in mods]}


def work_rows(steps, db) -> list:
    from core import eng_plan as P
    rows: list = []
    if not steps:
        return [R.text("Nothing left: the ship matches its build.", "dim")]
    for st in steps:
        label = slot_label(st.slot)
        if st.remove:
            rows.append(R.kv(f"{label}: {module_name(st.current)}", "remove", "val dim"))
            continue
        tag = {"purchase": "purchase", "stored": "stored"}.get(st.module, "")
        rows.append(R.kv(f"{label}: {module_name(st.item)}", tag,
                         "val health-warn" if tag == "purchase" else "val"))
        if st.grades:
            rolls = sum(r for _g, r in st.grades)
            rows.append(R.note(f"{P.grade_span(st.grades)} "
                               f"{P.blueprint_name(st.blueprint, db, st.item)}  ·  "
                               f"{rolls} roll{'s' if rolls != 1 else ''}", "  "))
        if st.effect:
            rows.append(R.note(f"Experimental: {P.effect_name(st.effect, db)}", "  "))
    return rows


def need_rows(needs) -> list:
    from core import eng_plan as P
    if not needs:
        return [R.text("No materials needed.", "dim")]
    rows: list = [R.table("Material", (("Grade", 5), ("Need", 5), ("Have", 5), ("Short", 5)))]
    kind = None
    for n in needs:
        if n.kind != kind:
            kind = n.kind
            rows.append(R.hdr(P.KIND_LABEL.get(kind, "Other")))
        cls = "val health-crit" if n.short else "val health-good"
        rows.append(R.cells(n.name, [f"G{n.grade}", str(n.need), str(n.have),
                                     str(n.short) if n.short else "—"], cls))
    return rows


# ── Shopping list ────────────────────────────────────────────────────────────

def shopping(core, key: Optional[str] = None, traders: Optional[dict] = None) -> list:
    """Trades that cover what is short from what is spare, what no trade can
    cover, and where the nearest traders of each kind are."""
    from core import shipdata
    from core import eng_plan as P
    key = _resolve_key(core, key)
    eng = _plugin(core, "engineering")
    target = eng.target(key) if eng is not None and key else None
    db = shipdata.load()
    if not target or db is None:
        return [R.text("Nothing to plan: no target build.", "dim")]
    kind, _, ident = key.partition(":")
    current = current_fit(core, ident) if kind == "ship" else []
    steps = P.delta(fitted(current), {"modules": fitted(target.get("modules"))},
                    list(getattr(core.state, "assets_stored_modules", None) or []),
                    P.rank_lookup(core.state, db))
    needs, _unknown = P.materials(steps, db)
    held = P.holdings(core.state)
    rows_n = P.shortfall(needs, held)
    if not any(n.short for n in rows_n):
        return [R.text("Nothing is short: everything the build needs is held.", "health-good")]
    trades, left = P.plan_trades(rows_n, held, db)
    rows: list = []
    by_kind: dict[str, list] = {}
    for t in trades:
        by_kind.setdefault(t.kind, []).append(t)
    for k, label in P.KINDS:
        ts = by_kind.get(k)
        if not ts:
            continue
        rows.append(R.hdr(f"{label} trader"))
        for t in ts:
            rows.append(R.kv(f"{t.give_count} {t.give_name}", f"→ {t.get_count} {t.get_name}"))
        for st in (traders or {}).get(k, []) or []:
            ly = st.get("ly")
            where = f"{st.get('station')}, {st.get('system')}"
            rows.append(R.note(where + (f"  ·  {float(ly):,.1f} ly" if ly is not None else "")
                               + ("  ·  traded here" if st.get("seen") else ""), "  "))
        if traders is not None and not (traders or {}).get(k):
            rows.append(R.note("None known", "  "))
    if left:
        rows.append(R.hdr("Still to collect"))
        for n in left:
            rows.append(R.kv(n.name, str(n.need), "val health-crit"))
    return rows


def trade_kinds(core, key: Optional[str] = None) -> list[str]:
    """The trader kinds the shopping list for ``key`` sends the commander to."""
    rows = shopping(core, key)
    kinds = []
    for kind, label in (("raw", "Raw"), ("mfc", "Manufactured"), ("enc", "Encoded")):
        if any(r[0] == "hdr" and r[1] == f"{label} trader" for r in rows):
            kinds.append(kind)
    return kinds


# ── For the wire, and the terminal ───────────────────────────────────────────

def fitting_tab(core) -> Tab:
    """The Fitting tab as rows, for a device: the ship, each slot fitted and
    planned, the work left and the materials it takes."""
    v = fitting(core)
    rows: list = head_rows(v)
    for s in v.slots:
        if v.planned:
            rows.append(R.kv(s.label, s.target or "—", "val"))
            if s.target_eng:
                rows.append(R.note(s.target_eng, "  "))
            continue
        cls = {"": "val dim", "eng": "val health-warn", "module": "val health-crit",
               "added": "val health-crit", "removed": "val dim"}.get(s.state, "val")
        cur = s.current or "—"
        rows.append(R.kv(f"{s.label}: {cur}", s.target if v.working else "",
                         cls if v.working else "val"))
        if s.current_eng:
            rows.append(R.note(s.current_eng, "  "))
        if v.working and s.target_eng and s.target_eng != s.current_eng:
            rows.append(R.note(f"→ {s.target_eng}", "  ", "health-warn"))
    if v.working:
        rows += [R.rule(), R.hdr("Work left")] + v.work
        if v.needs:
            rows += [R.rule(), R.hdr("Materials")] + v.needs
    return Tab("fitting", "Fitting", rows)


def head_rows(v: FittingView) -> list:
    """The lines above the slots: the ship, a status, where the target came from."""
    rows: list = []
    if v.label:
        rows.append(R.hdr(v.label))
    if v.status:
        rows.append(R.text(v.status, "dim"))
    if v.working:
        rows.append(R.text(f"Target: {v.target_source or 'build'}", "dim"))
    if v.planned and v.has_target and not v.apply_to:
        rows.append(R.text(f"No {_ship_type_name(v.ship_type)} owned to apply it to yet.",
                           "dim"))
    return rows


def tabs(core) -> list[Tab]:
    return [fitting_tab(core), onfoot_tab(core), crafting_tab(core), unlocks_tab(core),
            materials(core)]

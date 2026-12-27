"""core/mat_need.py — every material held beside what the plans require of it.

Required is the sum of every ship build planned (owned ships' targets and
planned hulls), every technology broker unlock and synthesis planned, every
on-foot plan and the engineers not yet unlocked. Short
is what Required lacks; Surplus is what is held beyond it, exactly.

A requirement that takes any mix of several items (sell 15 of three kinds of
entertainment data) is charged to what is held of them first, the rest to the
first named.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

#: Materials tab pages, and the kinds that fill them.
SHIP_PAGE = {"raw": "raw", "mfc": "manufactured", "enc": "encoded"}
FOOT_PAGE = {"goods": "items", "data": "data", "component": "components"}
_LOCKER = ("components", "items", "data")


def norm(s) -> str:
    return re.sub(r"[^a-z0-9]", "", str(s or "").lower())


@dataclass
class Row:
    page: str
    key: str
    name: str
    grade: int = 0
    have: int = 0
    required: int = 0
    why: list[str] = field(default_factory=list)

    @property
    def short(self) -> int:
        return max(0, self.required - self.have)

    @property
    def surplus(self) -> int:
        return max(0, self.have - self.required)


@dataclass
class Demand:
    """What one plan asks for: ship materials by journal name, on-foot items
    by name, and any-of groups as (names, count)."""
    label: str
    ship: dict[str, int] = field(default_factory=dict)
    foot: dict[str, int] = field(default_factory=dict)
    groups: list[tuple[tuple[str, ...], int]] = field(default_factory=list)


def _plugin(core, name):
    return (getattr(core, "_plugins", None) or {}).get(name)


def ship_demands(core, db) -> list[Demand]:
    """One per build planned: its work left, priced."""
    from core import eng_plan as P
    from core.windows import engineering as EW
    eng = _plugin(core, "engineering")
    if eng is None or db is None:
        return []
    b = eng._builds()
    stored = list(getattr(core.state, "assets_stored_modules", None) or [])
    out: list[Demand] = []
    names = {str(s.get("ship_id")): EW.ship_label(s) for s in EW.owned_ships(core)}
    todo = [(f"ship:{sid}", names.get(str(sid), f"Ship {sid}"), EW.current_fit(core, sid), t)
            for sid, t in (b.get("targets") or {}).items() if t]
    todo += [(f"plan:{pid}", f"Planned {EW.hull_name(p.get('ship', ''))}", [], p.get("build"))
             for pid, p in (b.get("planned") or {}).items() if p.get("build")]
    for _key, label, current, target in todo:
        steps = P.delta(EW.fitted(current), {"modules": EW.fitted(target.get("modules"))},
                        stored, P.rank_lookup(core.state, db))
        needs, _unknown = P.materials(steps, db)
        d = Demand(label, ship={k: n.need for k, n in needs.items() if n.need})
        if d.ship:
            out.append(d)
    return out


def unlock_demand(state) -> Demand:
    from core import unlocks
    d = Demand("Remaining unlocks")
    for left in unlocks.remaining(state):
        for n in left.needs:
            if n.kind == "mat":
                d.ship[n.items[0]] = d.ship.get(n.items[0], 0) + n.count
            elif n.kind == "onfoot":
                if len(n.items) == 1:
                    d.foot[n.items[0]] = d.foot.get(n.items[0], 0) + n.count
                else:
                    d.groups.append((n.items, n.count))
    return d


def plugin_demands(core, name: str) -> list[Demand]:
    fn = getattr(_plugin(core, name), "demands", None)
    try:
        return list(fn()) if fn else []
    except Exception:
        return []


def foot_demands(core) -> list[Demand]:
    return plugin_demands(core, "onfoot")


def demands(core) -> list[Demand]:
    from core import shipdata
    out = ship_demands(core, shipdata.load())
    u = unlock_demand(core.state)
    if u.ship or u.foot or u.groups:
        out.append(u)
    return out + plugin_demands(core, "crafting") + foot_demands(core)


def held(core, db) -> dict[tuple[str, str], Row]:
    """Every material held, as rows keyed (page, key): ship materials by
    journal name, on-foot items by their normalized name."""
    s = core.state
    rows: dict[tuple[str, str], Row] = {}
    for page, attr in (("raw", "materials_raw"), ("manufactured", "materials_manufactured"),
                       ("encoded", "materials_encoded")):
        for k, d in (getattr(s, attr, None) or {}).items():
            mat = db.material(k) if db else None
            rows[("ship", str(k).lower())] = Row(
                page, str(k).lower(), (d or {}).get("name_local") or (mat.name if mat else k),
                mat.grade if mat else 0, int((d or {}).get("count", 0) or 0))
    lk = getattr(s, "engineering_locker", None) or {}
    for page in _LOCKER:
        for k, d in (lk.get(page) or {}).items():
            name = (d or {}).get("name_local") or str(k).title()
            key = ("foot", norm(name))
            r = rows.get(key)
            if r is None:
                rows[key] = Row(page, norm(name), name, 0, int((d or {}).get("count", 0) or 0))
            else:
                r.have += int((d or {}).get("count", 0) or 0)
    return rows


def table(core) -> dict[str, list[Row]]:
    """{page: rows} for the Materials tab: every material held or required."""
    from core import shipdata
    from data.onfoot_recipes import KINDS
    db = shipdata.load()
    rows = held(core, db)

    def ship_row(k: str) -> Row:
        key = ("ship", k)
        if key not in rows:
            mat = db.material(k) if db else None
            page = SHIP_PAGE.get(mat.kind if mat else "", "raw")
            rows[key] = Row(page, k, mat.name if mat else k, mat.grade if mat else 0)
        return rows[key]

    def foot_row(name: str) -> Row:
        key = ("foot", norm(name))
        if key not in rows:
            rows[key] = Row(FOOT_PAGE.get(KINDS.get(name, ""), "items"), norm(name), name)
        return rows[key]

    for d in demands(core):
        for k, n in d.ship.items():
            r = ship_row(k)
            r.required += n
            r.why.append(d.label)
        for name, n in d.foot.items():
            r = foot_row(name)
            r.required += n
            r.why.append(d.label)
        for names, n in d.groups:
            cands = [foot_row(x) for x in names]
            left = n
            for r in sorted(cands, key=lambda r: -(r.have - r.required)):
                take = min(left, max(0, r.have - r.required))
                if take:
                    r.required += take
                    r.why.append(d.label)
                    left -= take
            if left:
                cands[0].required += left
                cands[0].why.append(d.label)
    pages: dict[str, list[Row]] = {}
    for r in rows.values():
        pages.setdefault(r.page, []).append(r)
    for page in pages.values():
        page.sort(key=lambda r: r.name.lower())
    return pages

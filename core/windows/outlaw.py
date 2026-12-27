"""core/windows/outlaw.py — The Outlaw role, from components/outlaw.py.

    Status     LEGAL STATUS (where you are, your standing with its controlling
               faction and your legal state; your vessel and its heat),
               ARMAMENT (what runs out: ammunition, limpets; on foot the
               suit's weapons and consumables), CARGO MANIFEST (what you
               carry, stolen and illegal goods marked), TARGET
    Session    the session in tiles, HEAT (crimes, fines and bounties raised,
               paid, murders), then the ship's combat with its interdictions

``surface_rows(core)`` is the role on foot: the same, for what is on foot.
"""
from __future__ import annotations

from core.windows import R, Tab, cr as _cr

LEGAL_TEXT = {"IllegalCargo": "Illegal cargo", "PassengerWanted": "Passenger wanted"}
LEGAL_CLASS = {"Clean": "val health-good", "Wanted": "val health-crit", "Hostile": "val health-crit",
               "Warrant": "val health-warn", "IllegalCargo": "val health-warn",
               "Speeding": "val health-warn", "PassengerWanted": "val health-warn"}

#: Status.json flags for heat: Flags in a ship or SRV, Flags2 on foot.
OVERHEATING, SILENT = 0x100000, 0x400
FOOT_HEAT = ((0x800, "Very hot"), (0x200, "Hot"), (0x400, "Very cold"), (0x100, "Cold"))


def _plugin(core):
    return (getattr(core, "_plugins", None) or {}).get("outlaw")


def _when(w) -> str:
    return w.strftime("%H:%M:%S") if w else "—"


def _situation(core) -> str:
    mode = str(getattr(getattr(core, "state", None), "vessel_mode", "ship") or "ship").lower()
    return "foot" if mode == "on_foot" else "srv" if mode == "srv" else "ship"


def _table(title: str | None, label: str, heads, rows, limit: int | None = None) -> list:
    rows = list(rows)[:limit] if limit else list(rows)
    if not rows:
        return []
    widths = [max(len(h), *(len(str(r[1][i])) for r in rows)) for i, h in enumerate(heads)]
    out = [R.hdr(title)] if title else []
    return out + [R.table(label, list(zip(heads, widths)))] + \
        [R.cells(r[0], [str(c) for c in r[1]]) for r in rows]


# ── Status ───────────────────────────────────────────────────────────────────

def _heat(state, where: str) -> str:
    if where == "foot":
        f2 = int(getattr(state, "status_flags2", 0) or 0)
        return next((name for bit, name in FOOT_HEAT if f2 & bit), "Normal")
    f = int(getattr(state, "status_flags", 0) or 0)
    words = ["Overheating" if f & OVERHEATING else "Normal"]
    if f & SILENT:
        words.append("silent running")
    return " · ".join(words)


def legal_rows(core) -> list:
    from components.outlaw import standing
    from core import vessel
    p, st = _plugin(core), getattr(core, "state", None)
    where = _situation(core)
    place, _faction, rep = p.place(where == "foot") if p is not None else ("", "", None)
    legal = str(getattr(st, "legal_state", "") or "")
    status = " | ".join(x for x in (standing(rep), LEGAL_TEXT.get(legal, legal)) if x) or "—"
    heat = _heat(st, where)
    return [R.hdr("Legal status"),
            R.kv(place or "—", status, LEGAL_CLASS.get(legal, "val")),
            R.kv(vessel.strip_text(st) or "—", f"Heat: {heat}",
                 "val health-crit" if heat.startswith("Overheating") or heat.startswith("Very")
                 else "val")]


def _ship_armament(state) -> list:
    mods = getattr(state, "ship_modules", None) or []
    ammo = [(m.get("name_display") or m.get("name_internal"), m.get("ammo_clip"), m.get("ammo_hopper"))
            for m in mods if m.get("ammo_clip") is not None or m.get("ammo_hopper") is not None]
    rows = _table(None, "Module", ("Clip", "Reserve"),
                  [(n, ["—" if c is None else f"{c:,}", "—" if h is None else f"{h:,}"]) for n, c, h in ammo])
    ctl = [m.get("name_display") or m.get("name_internal") for m in mods
           if str(m.get("name_internal") or "").lower().startswith("int_dronecontrol")]
    if ctl:
        items = getattr(state, "cargo_items", None) or {}
        limpets = sum(int(i.get("count", 0) or 0) for k, i in items.items() if k == "drones")
        rows.append(R.kv("Limpets", f"{limpets:,}"))
        rows += [R.kv(c, "") for c in ctl]
    at = getattr(state, "loadout_at", None)
    if ammo and at is not None:
        rows.append(R.kv("Ammunition as of", at.strftime("%H:%M:%S"), "val dim"))
    return rows


def _foot_armament(core) -> list:
    p, st = _plugin(core), getattr(core, "state", None)
    rows = [R.kv(n, f"G{g}" if g else "") for n, g in (getattr(p, "suit_weapons", None) or [])]
    pack = (getattr(st, "engineering_backpack", None) or {}).get("consumables") or []
    rows += _table(None, "Consumable", ("Count",), [(c["name_local"], [f"{c['count']:,}"]) for c in pack])
    return rows


def armament_rows(core) -> list:
    where = _situation(core)
    if where == "srv":
        return []
    rows = _foot_armament(core) if where == "foot" else _ship_armament(getattr(core, "state", None))
    return [R.hdr("Armament")] + (rows or [R.text("None", "dim")])


def _hold_rows(core, items: dict) -> list:
    from core.ui_helpers import cargo_price_context, fmt_cargo_cr
    from core.windows import ship as S
    bm = (getattr(core, "_plugins", None) or {}).get("black_market")
    illegal = bm.illegal_somewhere() if bm is not None else set()
    rows: list = [S._table(), R.rule()]
    total = S._hold(rows, items, cargo_price_context(core.state), illegal)
    used = sum(int(i.get("count", 0) or 0) for i in items.values())
    rows += [R.rule(), R.cells("Totals", [f"{used} t", "", fmt_cargo_cr(total)])]
    return rows


def _pack_rows(core) -> list:
    p, st = _plugin(core), getattr(core, "state", None)
    pack = getattr(st, "engineering_backpack", None) or {}
    stolen = p.by_mode["foot"]["stolen"] if p is not None else {}
    rows = [(i["name_local"], [f"{i['count']:,}", f"{stolen.get(i['name_local'], 0):,}" if stolen.get(i["name_local"]) else ""])
            for cat in ("items", "components", "data") for i in pack.get(cat) or []]
    return _table(None, "Item", ("Carried", "Stolen this session"), rows)


def manifest_rows(core) -> list:
    where, st = _situation(core), getattr(core, "state", None)
    if where == "foot":
        rows = _pack_rows(core)
    else:
        items = getattr(st, "srv_cargo_items" if where == "srv" else "cargo_items", None) or {}
        rows = _hold_rows(core, items) if items else []
    return [R.hdr("Cargo manifest")] + (rows or [R.text("Empty", "dim")])


def status(core) -> Tab:
    if _plugin(core) is None:
        return Tab("status", "Status", [R.text("Outlaw not loaded", "dim")])
    from core.windows import target
    rows = legal_rows(core) + armament_rows(core) + manifest_rows(core)
    if _situation(core) != "foot":
        rows += target.rows(core)
    return Tab("status", "Status", rows)


# ── Session ──────────────────────────────────────────────────────────────────

def heat_rows(p, modes) -> list:
    """HEAT: crimes, fines and bounties raised, paid, murders."""
    from collections import Counter
    from components.outlaw import crime_name
    crimes = Counter()
    for m in modes:
        crimes.update(p.by_mode[m]["crimes"])
    rows = _table(None, "Crime", ("Count",), [(crime_name(k), [f"{v:,}"]) for k, v in crimes.most_common()])
    owed = p.liability(modes)
    rows += _table(None, "Raised by", ("Fines", "Bounties", "Unconfirmed"),
                   [(f"{n} ({t.lower()})" + (" · hostile" if h else ""),
                     [_cr(f) if f else "—", _cr(b) if b else "—", _cr(u) if u else "—"])
                    for t, n, f, b, u, h in owed])
    if "ship" in modes:
        rows += _table(None, "Paid", ("Amount", "To"),
                       [(f"{k} {_when(w)}", [_cr(a), f]) for w, k, a, f in reversed(p.paid)])
    murders = sorted((x for m in modes for x in p.by_mode[m]["murders"]), key=lambda r: r[0] or 0, reverse=True)
    rows += _table(None, "Murdered", ("Time",), [(v, [_when(w)]) for w, v in murders], 25)
    return [R.hdr("Heat")] + rows if rows else []


def session(core) -> Tab:
    p = _plugin(core)
    if p is None:
        return Tab("session", "Session", [R.text("Outlaw not loaded", "dim")])
    modes = ("ship", "srv")
    stolen = sum(sum(p.by_mode[m]["stolen"].values()) for m in modes)
    murders = sum(len(p.by_mode[m]["murders"]) for m in modes)
    rows = [R.tiles([(_cr(sum(s[4] for s in p.fenced)), "Fenced"),
                     (f"{stolen:,}", "Stolen units collected"),
                     (_cr(sum(r[3] for r in p.liability(modes))), "Bounties raised"),
                     (f"{murders:,}", "Murders")])]
    rows += heat_rows(p, modes)
    from core.windows import combat
    rows += combat.session(core, target=False).rows[1:]
    return Tab("session", "Session", rows)


def tabs(core) -> list[Tab]:
    return [status(core), session(core)]


def surface_rows(core) -> list:
    """The Outlaw role on foot: legal status, armament, what is carried, and
    this session's heat on foot."""
    p = _plugin(core)
    if p is None:
        return [R.text("Outlaw not loaded", "dim")]
    return legal_rows(core) + armament_rows(core) + manifest_rows(core) + heat_rows(p, ("foot",))

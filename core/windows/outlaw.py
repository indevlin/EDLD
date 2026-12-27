"""core/windows/outlaw.py — The Outlaw role: piracy, smuggling, theft and the
law, from components/outlaw.py's figures.

In a ship:

    Now        legal state, wanted here, the hold's stolen goods, scans of you,
               the locked target, hatch breakers launched
    Haul       stolen cargo collected, goods fenced, smuggling and illegal missions
    Heat       crimes, fines and bounties raised by faction and power, paid,
               murders, interdicted
    Session    the session in tiles, interdictions made, then the ship's combat

``surface_rows(core)`` gives the on-foot role, drawn in the Surface panel's
Outlaw mode.
"""
from __future__ import annotations

from core.windows import R, Tab, cr as _cr


def _plugin(core):
    return (getattr(core, "_plugins", None) or {}).get("outlaw")


def _when(w) -> str:
    return w.strftime("%H:%M:%S") if w else "—"


def _table(title: str, label: str, heads, rows, limit: int | None = None) -> list:
    rows = list(rows)[:limit] if limit else list(rows)
    if not rows:
        return []
    widths = [max(len(h), *(len(str(r[1][i])) for r in rows)) for i, h in enumerate(heads)]
    return [R.hdr(title), R.table(label, list(zip(heads, widths)))] + \
        [R.cells(r[0], [str(c) for c in r[1]]) for r in rows]


def _pct(v) -> str:
    return "—" if v is None else f"{v:.0f}%"


LEGAL_CLASS = {"Clean": "val health-good", "Wanted": "val health-crit", "Hostile": "val health-crit",
               "Warrant": "val health-warn", "IllegalCargo": "val health-warn",
               "Speeding": "val health-warn", "PassengerWanted": "val health-warn"}
LEGAL_TEXT = {"IllegalCargo": "Illegal cargo", "PassengerWanted": "Passenger wanted"}


def _legal_rows(core, p) -> list:
    st = getattr(core, "state", None)
    legal = str(getattr(st, "legal_state", "") or "")
    rows = [R.hdr("Legal")]
    rows.append(R.kv("Status", LEGAL_TEXT.get(legal, legal) or "—", LEGAL_CLASS.get(legal, "val")))
    if p.wanted_here is not None:
        where = f" in {p.wanted_system}" if p.wanted_system else ""
        rows.append(R.kv("Wanted" + where, "Yes" if p.wanted_here else "No",
                         "val health-crit" if p.wanted_here else "val"))
    if p.active_fine:
        rows.append(R.kv("Fine outstanding here", "Yes", "val health-warn"))
    if p.hot:
        rows.append(R.kv("Ship", "Hot", "val health-crit"))
    return rows


def _hold_rows(core) -> list:
    st = getattr(core, "state", None)
    items = getattr(st, "cargo_items", None) or {}
    rows = [(i.get("name_local") or k, [f"{i.get('stolen_count', 0):,}", f"{i.get('count', 0):,}"])
            for k, i in items.items() if i.get("stolen_count")]
    rows.sort(key=lambda r: -int(r[1][0].replace(",", "")))
    out = _table("Stolen in the hold", "Commodity", ("Stolen", "Held"), rows)
    if out:
        total = sum(int(r[1][0].replace(",", "")) for r in rows)
        out.insert(1, R.kv("Stolen", f"{total:,} t of {sum(i.get('count', 0) for i in items.values()):,} t"))
    return out


def _target_rows(p) -> list:
    t = p.target
    if not t:
        return [R.hdr("Target"), R.text("No target locked", "dim")]
    rows = [R.hdr("Target"), R.kv("Ship", t["ship"])]
    for key, label in (("pilot", "Pilot"), ("rank", "Rank"), ("faction", "Faction"),
                       ("power", "Power"), ("legal", "Legal status")):
        if t.get(key):
            rows.append(R.kv(label, t[key]))
    if "bounty" in t:
        rows.append(R.kv("Bounty", _cr(t["bounty"]) if t["bounty"] else "None"))
    if "shield" in t or "hull" in t:
        rows.append(R.kv("Shield · hull", f"{_pct(t.get('shield'))} · {_pct(t.get('hull'))}"))
    if t.get("subsystem"):
        rows.append(R.kv("Subsystem", f"{t['subsystem']}  {_pct(t.get('subsystem_health'))}"))
    if t["stage"] < 3:
        rows.append(R.text(f"Scan stage {t['stage']} of 3", "dim"))
    return rows


def now(core) -> Tab:
    p = _plugin(core)
    if p is None:
        return Tab("now", "Now", [R.text("Outlaw not loaded", "dim")])
    rows = _legal_rows(core, p) + _hold_rows(core)
    rows.append(R.hdr("Scanned"))
    if p.scans:
        rows.append(R.kv("This session", ", ".join(f"{k} {v:,}" for k, v in p.scans.most_common())))
        rows.append(R.kv("Last", f"{p.last_scan[1]} at {_when(p.last_scan[0])}"))
    else:
        rows.append(R.text("Not scanned this session", "dim"))
    rows += _target_rows(p)
    if p.hatch:
        rows.append(R.kv("Hatch breakers launched", f"{p.hatch:,}"))
    return Tab("now", "Now", rows)


def _missions(core, foot: bool) -> list:
    st = getattr(core, "state", None)
    out = []
    for m in (getattr(st, "all_missions", None) or {}).values():
        if m.get("status") not in ("Active", "Ready"):
            continue
        on_foot = m.get("category") == "On foot"
        if on_foot != foot or not (m.get("illegal") or m.get("category") == "Smuggling"):
            continue
        where = " · ".join(x for x in (m.get("dest_system"), m.get("dest_station") or m.get("dest_settlement")) if x)
        out.append((m.get("name") or "—", [where or "—", _cr(m.get("reward", 0)), m.get("status")]))
    return out


def haul(core) -> Tab:
    p = _plugin(core)
    if p is None:
        return Tab("haul", "Haul", [R.text("Outlaw not loaded", "dim")])
    ship = [x for m in ("ship", "srv") for x in p.by_mode[m]["stolen_log"]]
    ship.sort(key=lambda r: r[0] or 0, reverse=True)
    rows = _table("Stolen cargo collected", "Time", ("Commodity", "Units"),
                  [(_when(w), [n, f"{c:,}"]) for w, n, c in ship], 25)
    sales = list(reversed(p.fenced))
    if sales:
        rows.append(R.hdr("Fenced"))
        rows.append(R.kv("Sold", f"{sum(s[3] for s in sales):,} units  {_cr(sum(s[4] for s in sales))}"))
        rows += _table("Sales", "Time", ("Station", "Commodity", "Units", "Total", "Sold as"),
                       [(_when(w), [st, n, f"{c:,}", _cr(t), " · ".join(
                           x for x, on in (("black market", bm), ("stolen", sl), ("illegal", il)) if on)])
                        for w, st, n, c, t, bm, sl, il in sales], 25)[1:]
    if p.jettisoned:
        rows += _table("Jettisoned", "Commodity", ("Units",),
                       [(k, [f"{v:,}"]) for k, v in p.jettisoned.most_common()])
    rows += _table("Smuggling and illegal missions", "Mission", ("Destination", "Reward", "Status"),
                   _missions(core, False))
    if not rows:
        rows = [R.text("Nothing stolen, fenced or smuggled this session", "dim")]
    return Tab("haul", "Haul", rows)


def _crime_rows(p, modes) -> list:
    from components.outlaw import crime_name
    from collections import Counter
    c = Counter()
    for m in modes:
        c.update(p.by_mode[m]["crimes"])
    return _table("Crimes", "Crime", ("Count",), [(crime_name(k), [f"{v:,}"]) for k, v in c.most_common()])


def _liability_rows(p, modes) -> list:
    rows = p.liability(modes)
    out = _table("Fines and bounties raised", "Jurisdiction", ("Fines", "Bounties", "Unconfirmed"),
                 [(f"{n} ({t.lower()})" + (" · hostile" if h else ""),
                   [_cr(f) if f else "—", _cr(b) if b else "—", _cr(u) if u else "—"])
                  for t, n, f, b, u, h in rows])
    if out:
        fines, bounties = sum(r[2] for r in rows), sum(r[3] for r in rows)
        out.insert(1, R.kv("Total", "  ".join(x for x in (f"fines {_cr(fines)}" if fines else "",
                                                          f"bounties {_cr(bounties)}" if bounties else "")
                                              if x)))
    return out


def _murder_rows(p, modes) -> list:
    log = sorted((x for m in modes for x in p.by_mode[m]["murders"]), key=lambda r: r[0] or 0, reverse=True)
    return _table("Murders", "Time", ("Victim",), [(_when(w), [v]) for w, v in log], 25)


def heat(core) -> Tab:
    p = _plugin(core)
    if p is None:
        return Tab("heat", "Heat", [R.text("Outlaw not loaded", "dim")])
    modes = ("ship", "srv")
    rows = _crime_rows(p, modes) + _liability_rows(p, modes)
    rows += _table("Paid", "Time", ("Paid", "Amount", "To"),
                   [(_when(w), [k, _cr(a), f]) for w, k, a, f in reversed(p.paid)])
    rows += _murder_rows(p, modes)
    rows += _table("Interdicted", "Time", ("By", "Outcome", "Faction"),
                   [(_when(w), [by + (" (player)" if pl else ""), how, f or pw or "—"])
                    for w, by, how, f, pw, pl in reversed(p.suffered)], 25)
    if not rows:
        rows = [R.text("No crimes, fines or bounties this session", "dim")]
    return Tab("heat", "Heat", rows)


def session(core) -> Tab:
    p = _plugin(core)
    if p is None:
        return Tab("session", "Session", [R.text("Outlaw not loaded", "dim")])
    ship = [p.by_mode[m] for m in ("ship", "srv")]
    stolen = sum(sum(b["stolen"].values()) for b in ship)
    murders = sum(len(b["murders"]) for b in ship)
    ok = sum(1 for m in p.made if m[1])
    raised = sum(r[3] for r in p.liability(("ship", "srv")))
    rows = [R.tiles([(_cr(sum(s[4] for s in p.fenced)), "Fenced"),
                     (f"{stolen:,}", "Stolen units collected"),
                     (f"{ok:,} · {len(p.made) - ok:,}", "Interdictions made · failed"),
                     (_cr(raised), "Bounties raised"),
                     (f"{murders:,}", "Murders")])]
    rows += _table("Interdictions made", "Time", ("Target", "Outcome", "Faction"),
                   [(_when(w), [t + (" (player)" if pl else ""), "succeeded" if ok_ else "failed",
                                f or pw or "—"]) for w, ok_, t, f, pw, pl in reversed(p.made)], 25)
    from core.windows import combat
    rows += [r for r in combat.session(core).rows[1:]]
    return Tab("session", "Session", rows)


def tabs(core) -> list[Tab]:
    return [now(core), haul(core), heat(core), session(core)]


def surface_rows(core) -> list:
    """The Outlaw role on foot: legal state, items stolen, crimes and what
    they raised, murders, illegal on-foot missions."""
    p = _plugin(core)
    if p is None:
        return [R.text("Outlaw not loaded", "dim")]
    b = p.by_mode["foot"]
    st = getattr(core, "state", None)
    legal = str(getattr(st, "legal_state", "") or "")
    rows = [R.hdr("OUTLAW"),
            R.kv("Status", LEGAL_TEXT.get(legal, legal) or "—", LEGAL_CLASS.get(legal, "val"))]
    if b["stolen"]:
        rows.append(R.kv("Stolen this session", f"{sum(b['stolen'].values()):,} items"))
    rows += _table("Stolen", "Time", ("Item", "Count"),
                   [(_when(w), [n, f"{c:,}"]) for w, n, c in reversed(b["stolen_log"])], 15)
    rows += _crime_rows(p, ("foot",)) + _liability_rows(p, ("foot",)) + _murder_rows(p, ("foot",))
    rows += _table("Illegal missions", "Mission", ("Destination", "Reward", "Status"), _missions(core, True))
    if len(rows) == 2:
        rows.append(R.text("Nothing stolen and no crimes on foot this session", "dim"))
    return rows

"""core/windows/surface.py — the Surface window: what is round you on a body, live.

It follows the Surface panel's mode (core/surface_modes.py) for what the
commander is in. Rows carry ``guide:<id>`` and ``group:<i>`` actions
(core/panel_actions.py); the map is one ``map`` row, which the desktop and
the terminal stand beside the others (``split_map``).
"""
from __future__ import annotations

import time

from core.windows import R, Tab
from core.windows.mining import _fixed_table, _plugin


#: The Surface table: each column as wide as its values can reach.
#:   DIST "12.3 km"   BRG "359°"   TURN "◀◀ 180°"   AMOUNT "Medium"
#:   RIGS "12"   MINED "1,234 t"   LEFT~ "1,234–2,345 t"   STATE "may be back"
SURFACE_COLUMNS = (("DIST", 7, "r"), ("BRG", 4, "r"), ("TURN", 7, "r"),
                   ("AMOUNT", 6, "l"), ("RIGS", 4, "r"), ("MINED", 7, "r"),
                   ("LEFT~", 13, "r"), ("STATE", 11, "l"))
SURFACE_HEADINGS = ("DEPOSIT",) + tuple(c[0] for c in SURFACE_COLUMNS)


def _turn(rel) -> str:
    """The turn cue and degrees, the cue two wide so the degrees line up."""
    from core import surface_nav as nav
    return "" if rel is None else f"{nav.arrow(rel):<2} {abs(rel):>3.0f}°"


def _guide_rows(view: dict) -> list:
    from core import surface_nav as nav
    t, r = view["target"], view["reading"]
    rows = [R.hdr("GUIDE")]
    if t is None:
        if view.get("mode", "mining") != "mining":
            return [] if view.get("mode") != "vehicle" else \
                rows + [R.kv("Target", "None — Guide nearest picks the nearest deposit",
                             "val dim")]
        rows.append(R.kv("Target", "None — pick a deposit below, or Guide nearest", "val dim"))
        return rows
    where = t.body_name or "this body"
    rows.append(R.kv("Target", f"{t.label}, {where}", "val highlight"))
    state = r["state"]
    if state == "no position":
        rows.append(R.kv("Status", f"Fly to {where}; the bearing starts in orbital cruise",
                         "val dim"))
    elif state == "wrong body":
        rows.append(R.kv("Status", f"On {r.get('body') or 'another body'}, not {where}",
                         "val health-warn"))
    else:
        rows.append(R.kv("Distance", nav.fmt_distance(r["distance_m"]),
                         "val health-good" if state == "arrived" else "val"))
        rows.append(R.kv("Bearing", f"{r['bearing']:.0f}°"))
        if r.get("relative") is not None:
            rows.append(R.kv("Turn", _turn(r["relative"]) if state != "arrived" else "here"))
        if r.get("altitude_m") is not None:
            rows.append(R.kv("Altitude", nav.fmt_distance(r["altitude_m"])))
    return rows


_SPACING_CLASS = {"clear": "val health-good", "tight": "val health-warn",
                  "too close": "val health-crit"}


def _rig_rows(view: dict) -> list:
    from core import rig_plan
    v = view.get("rigs")
    if v is None:
        return []
    rows = [R.hdr("RIGS")]
    state = v["state"]
    if not state:
        rows.append(R.kv("Plan", "Trace border at the deposit's edge, then drive once round it",
                         "val dim"))
    if state == "tracing":
        rows.append(R.kv("Lap", f"{v['perimeter_m']:,.0f} m driven"))
        rows.append(R.kv("Back to start", f"{v['gap_m']:,.0f} m",
                         "val health-good" if v["perimeter_m"] >= rig_plan.MIN_LAP_M
                         and v["gap_m"] <= 3 * rig_plan.CLOSE_M else "val"))
    if state in ("planned", "placing", "done") and v["area_m2"]:
        rows.append(R.kv("Outline", f"{v['area_m2']:,.0f} m², {v['perimeter_m']:,.0f} m round"))
    if v["planned"]:
        rows.append(R.kv("Planned", f"{v['planned']} rig{'s' if v['planned'] != 1 else ''}, "
                                    f"{rig_plan.RIG_SPACING_M:.0f} m apart (estimate)"))
    if v["planned"] or v["placed"]:
        of = f" of {v['planned']}" if v["planned"] else ""
        rows.append(R.kv("Placed", f"{v['placed']}{of}",
                         "val health-good" if state == "done" else "val"))
    if v["nearest_m"] is not None:
        rows.append(R.kv("Spacing", f"{v['nearest_m']:.0f} m to the nearest rig — {v['spacing']}",
                         _SPACING_CLASS.get(v["spacing"], "val")))
    if v["message"]:
        rows.append(R.text(v["message"], "dim"))
    return rows


def split_map(rows: list) -> tuple[list, dict | None]:
    """The Surface rows without the map, and the map's scene: for an interface
    that stands the map beside the rows rather than among them."""
    out, scene = [], None
    for i, r in enumerate(rows):
        if r[0] == "map":
            scene = r[1]
            continue
        if r[0] == "hdr" and r[1] == "MAP" and i + 1 < len(rows) and rows[i + 1][0] == "map":
            continue
        out.append(r)
    return out, scene


def surface_view(core) -> dict | None:
    plugin = _plugin(core, "surface_mining")
    fn = getattr(plugin, "live_view", None)
    if fn is None:
        return None
    try:
        return fn()
    except Exception:
        return None


def _deposit_rows(view: dict) -> list:
    """This body's deposits, nearest first, and what kind of body it is."""
    from core import surface_nav as nav
    rows: list = []
    deps = view["deposits"]
    body = view.get("body_name") or ""
    rows.append(R.hdr(f"ON {body.upper()}" if body else "ON THIS BODY"))
    if not deps:
        rows.append(R.text("No deposits recorded on this body" if body
                           else "No body yet — approach one to see its deposits", "dim"))
        return rows
    odds = view.get("odds")
    if view.get("ground"):
        from core.surface_stats import GROUND_LABEL
        line = GROUND_LABEL.get(view["ground"], view["ground"])
        if odds:
            top = " · ".join(f"{n} {share:.0%}" for _s, n, _c, share in odds["commodities"][:4])
            line += (f" — on {odds['bodies']} like it: {top}")
        rows.append(R.text(line, "dim"))
    cells_rows = []
    target = view["target"]
    for d in deps:
        name = d.get("commodity_display") or d.get("commodity", "")
        depleted = (d.get("depleted_on") or "")[:10]
        refill = d.get("refill", "empty" if depleted else "")
        state = {"empty": f"empty {depleted[5:]}", "may be back": "may be back"}.get(refill, "")
        if target is not None and target.key == d.get("deposit_id"):
            state = "target"
        dist = nav.fmt_distance(d.get("distance_m")) if "distance_m" in d else ""
        brg = f"{d['bearing']:.0f}°" if "bearing" in d else ""
        left = d.get("left")
        cells_rows.append(R.cells(name, [dist, brg, _turn(d.get("relative")),
                                         d.get("amount") or "",
                                         "" if d.get("rigs") in (None, "") else str(d["rigs"]),
                                         f"{d['mined']:,} t" if d.get("mined") else "",
                                         "" if not left or refill == "empty"
                                         else f"{left[0]:,}–{left[1]:,} t",
                                         state],
                                  "val dim" if refill == "empty" else
                                  ("val highlight" if state == "target" else "val"),
                                  action=f"guide:{d['deposit_id']}"))
    rows += _fixed_table(SURFACE_HEADINGS[0], SURFACE_COLUMNS, cells_rows)
    return rows


def _mode_rows(view: dict) -> list:
    from core import surface_modes as M
    mode, sit = view["mode"], view["situation"]
    why = view.get("why") or ("for this outing" if view["chosen"] else
                              f"the {M.SITUATION_LABEL.get(sit, sit)}'s role")
    return [R.kv("Mode", f"{M.MODE_LABEL[mode]} — {why}", "val highlight")]


def _pin_rows(view: dict) -> list:
    """Where the SRV and the ship were left."""
    from core import surface_nav as nav
    rows: list = []
    for head, pin, r in (("SRV", view.get("pin"), view.get("pin_reading") or {}),
                         ("SHIP", view.get("ship_pin"), view.get("ship_reading") or {})):
        if pin is None:
            continue
        rows.append(R.hdr(head))
        state = r.get("state")
        if state in ("guiding", "arrived"):
            rows.append(R.kv("Distance", nav.fmt_distance(r["distance_m"]),
                             "val health-good" if state == "arrived" else "val highlight"))
            rows.append(R.kv("Bearing", f"{r['bearing']:.0f}°"))
            if r.get("relative") is not None:
                rows.append(R.kv("Turn", _turn(r["relative"]) if state != "arrived" else "here"))
        else:
            rows.append(R.kv("Parked", f"on {pin.body_name}" if pin.body_name else "on this body",
                             "val dim"))
    if not rows and view["mode"] == "foot":
        return [R.hdr("SRV"), R.text("No SRV parked", "dim")]
    return rows


def _sample_rows(view: dict) -> list:
    """The species being sampled, and how far from the samples already taken."""
    sv = view.get("samples")
    rows = [R.hdr("EXOBIOLOGY")]
    if sv is None:
        rows.append(R.text("No species being sampled", "dim"))
        return rows
    rows.append(R.kv("Species", sv["species"]))
    from components.surface_mining import taken_text
    rows.append(R.kv("Samples", f"{taken_text(sv)} of 3",
                     "val health-good" if sv["stage"] >= 3 else "val"))
    rows.append(R.kv("Clonal distance", f"{sv['distance']:,} m"))
    if sv["stage"] < 3 and sv["nearest_m"] is not None:
        ok = sv["clear"]
        rows.append(R.kv("Spacing", f"{sv['nearest_m']:,.0f} m to the nearest sample — "
                                    + ("clear" if ok else "too close"),
                         "val health-good" if ok else "val health-crit"))
    return rows


def _map_rows(core) -> list:
    plugin = _plugin(core, "surface_mining")
    fn = getattr(plugin, "map_scene", None)
    try:
        sc = fn() if fn is not None else None
    except Exception:
        sc = None
    return [R.hdr("MAP"), R.map(sc)] if sc is not None else []


def surface(core, query: str = "", editable: bool = True, view: dict | None = None) -> Tab:
    """The Surface window in its mode: mining (guide, rigs, deposits, groups),
    exobiology (samples and their spacing), vehicle (guide), on foot (the way
    back to the SRV), outlaw on foot (stolen goods, crimes and what they raised). The map in every mode; the SRV pin in every mode while
    there is one. A deposit row's action guides to it."""
    view = view if view is not None else surface_view(core)
    if view is None:
        return Tab("surface", "Surface", [R.text("Surface survey not loaded", "dim")])
    mode = view["mode"]
    rows = _mode_rows(view) + _pin_rows(view)
    if mode != "foot":
        rows += _guide_rows(view)
    rows += _map_rows(core)
    if mode == "mining":
        rows += _rig_rows(view) + _deposit_rows(view) + _group_rows(view)
    elif mode == "exobiology":
        rows += _sample_rows(view) + _body_bio_rows(core)
    elif mode == "combat":
        from core.windows import combat
        out = "foot" if view.get("situation") == "foot" else "srv"
        rows = (_mode_rows(view) + _combat_rows(core) + combat.surface_rows(core, out)
                + _pin_rows(view) + _map_rows(core))
    elif mode == "outlaw":
        from core.windows import outlaw
        rows = _mode_rows(view) + outlaw.surface_rows(core) + _pin_rows(view) + _map_rows(core)
    return Tab("surface", "Surface", rows)


def _body_bio_rows(core) -> list:
    """This body's biology: what is known or predicted, what is sampled, and
    what it is worth — the Exploration window's rows for the body."""
    from core.windows import exploration as X
    sync = _plugin(core, "explo_sync")
    if sync is None:
        return []
    try:
        from core.exobio_view import build_exobio_view
        bio = build_exobio_view(sync.current_system_address(), sync.current_commander_id(),
                                position=X.position(core)) or {}
    except Exception:
        return []
    here = str(getattr(getattr(core, "state", None), "current_body_name", "") or "")
    bodies = bio.get("bodies") or []
    body = next((b for b in bodies if here and b.get("name") == here), None) \
        or next((b for b in bodies if b.get("current")), None)
    if body is None:
        return [R.hdr("THIS BODY"),
                R.text("No biological signals recorded for this body", "dim")]
    return [R.hdr(f"THIS BODY — {body.get('short') or body.get("name")}")] + X.bio_rows(body)


def _combat_rows(core) -> list:
    """The ground conflict zone: the war, this zone, the suit, supplies."""
    from core import combat_zones as CZ
    from data.ranks import RANK_NAMES_SOLDIER
    from data.ships import suit_display
    plugin = _plugin(core, "combat_zones")
    t = getattr(plugin, "tracker", None)
    st = getattr(core, "state", None)
    rows: list = []
    if t is None:
        return [R.text("Conflict zones not loaded", "dim")]
    z = t.zone if t.zone is not None and t.zone.kind == "ground" else None
    if z is not None:
        rows.append(R.hdr("CONFLICT ZONE"))
        rows.append(R.kv("Settlement", f"{z.place} · {z.system}"))
    else:
        rows.append(R.hdr("COMBAT"))
        if t.settlement and t.settlement.get("name"):
            rows.append(R.kv("Settlement", t.settlement["name"]))
        if t.likely_ground_zone():
            rows.append(R.text("Its faction is at war", "dim"))
        else:
            rows.append(R.text("Not a conflict zone", "dim"))
        out = getattr(t, "outing", None) or {}
        if out.get("kills") or out.get("murders"):
            rows.append(R.hdr("THIS OUTING"))
            if out.get("kills"):
                rows.append(R.kv("Kills", f"{out['kills']}   {out.get('bounty', 0):,} cr",
                                 "val highlight"))
            if out.get("murders"):
                rows.append(R.kv("Murders", str(out["murders"]), "val health-warn"))
    war = t.war() if z is not None or t.likely_ground_zone() else None
    if war is not None:
        a, b = war["sides"]
        side = z.side_name() if z is not None else ""
        mark = lambda s: f"{s['name']} ◂ you" if side and s["name"] == side else s["name"]  # noqa: E731
        rows.append(R.kv("War", f"{mark(a)}  vs  {mark(b)}"))
        rows.append(R.kv("Days won", f"{a['won']} – {b['won']}  ({war['status'] or '—'})"))
        if a["stake"] or b["stake"]:
            rows.append(R.kv("At stake", f"{a['stake'] or '—'}  /  {b['stake'] or '—'}", "val dim"))
    if z is not None:
        now = time.time()
        mins = z.minutes(now)
        rows.append(R.hdr("THIS ZONE"))
        rate = f"   {z.bonds * 60 / mins / 1e6:,.1f}M cr/h" if mins >= 2 and z.bonds else ""
        rows.append(R.kv("Kills", f"{z.kills}   {z.bonds:,} cr{rate}", "val highlight"))
        if z.drops:
            rows.append(R.kv("Drops", str(z.drops)))
        rows.append(R.kv("Deaths", str(z.deaths) + (f"   last: {z.killers[-1]}" if z.killers else ""),
                         "val health-crit" if z.deaths else "val"))
        if z.shield_breaks:
            rows.append(R.kv("Shield down", f"{z.shield_breaks}×"))
        rows.append(R.kv("Time", f"{int(mins)} min"))
    rows.append(R.hdr("SUIT"))
    hp, o2 = getattr(st, "suit_health", None), getattr(st, "suit_oxygen", None)
    if hp is not None:
        pct = round(float(hp) * 100)
        rows.append(R.kv("Health", f"{pct}%",
                         "val health-crit" if pct < 35 else ("val health-warn" if pct < 70
                                                            else "val health-good")))
    if o2 is not None and float(o2) < 1.0:
        rows.append(R.kv("Oxygen", f"{round(float(o2) * 100)}%", "val health-warn"))
    if getattr(st, "suit_weapon", None):
        rows.append(R.kv("In hand", str(st.suit_weapon)))
    if t.suit:
        name = suit_display(t.suit["suit"]) or t.suit["suit"]
        rows.append(R.kv("Loadout", f"{t.suit['loadout']} · {name}" if t.suit["loadout"] else name))
        for w in t.suit["weapons"]:
            rows.append(R.kv("  Weapon", f"{w['name']}" + (f" G{w['grade']}" if w.get("grade") else ""),
                             "val dim"))
    rows.append(R.hdr("SUPPLIES"))
    for key, label in CZ.CONSUMABLES:
        have = t.backpack.get(key, 0)
        used = z.used.get(key, 0) if z is not None else 0
        if have or used:
            rows.append(R.kv(label, f"{have}" + (f"   used {used}" if used else ""),
                             "val health-warn" if key == "healthpack" and not have else "val"))
    ranks = getattr(st, "journal_ranks", None) or {}
    idx = t.soldier if t.soldier is not None else ranks.get("soldier")
    if idx is not None and 0 <= idx < len(RANK_NAMES_SOLDIER):
        prog = (getattr(st, "journal_rank_progress", None) or {}).get("soldier")
        rows.append(R.kv("Mercenary rank", RANK_NAMES_SOLDIER[idx]
                         + (f" +{prog}%" if prog is not None and t.soldier is None else "")))
    return rows


def _group_rows(view: dict) -> list:
    """One-stop groups: deposits close enough to work from one place."""
    from core import surface_nav as nav
    gs = view.get("groups") or []
    if not gs:
        return []
    r = view.get("group_radius") or 0
    rows = [R.hdr(f"ONE-STOP GROUPS — within {nav.fmt_distance(r)}")]
    for i, g in enumerate(gs):
        where = ""
        if g.get("distance_m") is not None:
            where = f"  {nav.fmt_distance(g['distance_m'])} {_turn(g.get('relative'))}".rstrip()
        rows.append(R.kv(f"Group {i + 1}",
                         f"{g['rigs']} rigs, {len(g['members'])} deposits{where}",
                         "val highlight" if i == 0 else "val", action=f"group:{i}"))
    return rows

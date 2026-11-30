"""core/windows/mining.py — the Mining window: Surface, Ring Hotspots, Surface Sites,
Grounds.

Surface is live: the guide, the map, the rigs being planned and placed, and
this body's deposits, from Status.json. Its rows carry ``guide:<id>`` actions
(core/panel_actions.py).

Each row is a ``cells`` row with action ``edit:<id>``. ``editable`` appends an
``Edit ›`` cell (desktop and terminal); EDAM receives the tables without it.
"""
from __future__ import annotations

from core.windows import R, Tab

HOTSPOT_HEADINGS = ("BODY", "RING", "TYPE", "RESERVE", "COMMODITY", "OVERLAP", "NOTE")
SITE_HEADINGS = ("BODY", "G", "SITE", "COMMODITY", "AMOUNT", "DENSITY", "RIGS", "DEPLETED")
EDIT = "Edit ›"


def _plugin(core, name: str):
    return (getattr(core, "_plugins", None) or {}).get(name)


def _table(headings: tuple, rows: list, editable: bool) -> list:
    heads = list(headings[1:]) + ([""] if editable else [])
    cells = [r for r in rows if r[0] == "cells"]
    widths = [max(len(h), *(len(r[2][i]) for r in cells)) for i, h in enumerate(heads)]
    return [R.table(headings[0], tuple(zip(heads, widths)))] + rows


def _fixed_table(label: str, columns: tuple, rows: list) -> list:
    """A table whose columns hold the width their values can reach, so they
    stay put as values change: ``columns`` are (heading, width, align). A value
    wider still widens its column."""
    cells = [r for r in rows if r[0] == "cells"]
    cols = []
    for i, (h, w, a) in enumerate(columns):
        widest = max([len(h), w] + [len(r[2][i]) for r in cells if i < len(r[2])])
        cols.append((h, widest, a))
    return [R.table(label, tuple(cols))] + rows


def hotspot_cells(h: dict) -> list[str]:
    return [h.get("ring", "") or "", h.get("ring_type", "") or "",
            h.get("reserve_level", "") or "",
            h.get("commodity_display") or h.get("commodity", ""),
            h.get("overlap", "") or "", h.get("note", "") or ""]


def hotspots(core, query: str = "", editable: bool = True) -> Tab:
    """Ring hotspots by system, body, ring, commodity. Filter matches any
    column and the system name."""
    plugin = _plugin(core, "ring_hotspots")
    records = plugin.records() if plugin is not None else []
    q = (query or "").strip().lower()
    rows: list = []
    for h in records:
        cells = hotspot_cells(h)
        body = h.get("body_name") or ""
        if q and q not in " ".join([body, h.get("system_name") or ""] + cells).lower():
            continue
        label = body + ("  (test)" if h.get("is_test") else "")
        rows.append(R.cells(label, cells + ([EDIT] if editable else []), "val",
                            action=f"edit:{h['hotspot_id']}"))
    if not rows:
        text = ("No hotspots match" if q and records else "No ring hotspots recorded")
        return Tab("hotspots", "Ring Hotspots", [R.text(text, "dim")])
    return Tab("hotspots", "Ring Hotspots", _table(HOTSPOT_HEADINGS, rows, editable))


def site_cells(d: dict) -> list[str]:
    g = d.get("gravity")
    return [f"{float(g):.2f}" if g not in (None, "") else "",
            "" if d.get("signal_no") in (None, "") else f"#{d['signal_no']}",
            d.get("commodity_display") or d.get("commodity", ""),
            d.get("amount", "") or "",
            d.get("density_observed", "") or d.get("density_claimed", "") or "",
            "" if d.get("rigs") in (None, "") else str(d["rigs"]),
            (d.get("depleted_on") or "")[:10]]


def surface_sites(core, query: str = "", editable: bool = True) -> Tab:
    """Surface survey deposits, as the shared sheet lists them; each deposit's
    first note line under its row. A depleted site's row is dim."""
    plugin = _plugin(core, "surface_mining")
    records = plugin.deposit_records() if plugin is not None else []
    q = (query or "").strip().lower()
    rows: list = []
    for d in records:
        body = d.get("body_name") or d.get("system_name") or f"Body {d.get('body_id')}"
        cells = site_cells(d)
        notes = (d.get("notes") or "").strip()
        if q and q not in " ".join([body, d.get("system_name") or "", notes] + cells).lower():
            continue
        label = body + ("  (test)" if d.get("is_test") else "")
        rows.append(R.cells(label, cells + ([EDIT] if editable else []),
                            "val dim" if cells[-1] else "val",
                            action=f"edit:{d['deposit_id']}"))
        if notes:
            rows.append(R.text(f"   {notes.splitlines()[0][:120]}", "dim subnote"))
    if not rows:
        text = ("No sites match" if q and records else "No surface sites recorded")
        return Tab("sites", "Surface Sites", [R.text(text, "dim")])
    return Tab("sites", "Surface Sites", _table(SITE_HEADINGS, rows, editable))


# ── Surface: live, from Status.json ──────────────────────────────────────────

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


def surface(core, query: str = "", editable: bool = True, view: dict | None = None) -> Tab:
    """The guide, then this body's deposits nearest first. A row's action
    guides to that deposit."""
    from core import surface_nav as nav
    view = view if view is not None else surface_view(core)
    if view is None:
        return Tab("surface", "Surface", [R.text("Surface survey not loaded", "dim")])
    rows = _guide_rows(view)
    plugin = _plugin(core, "surface_mining")
    fn = getattr(plugin, "map_scene", None)
    try:
        sc = fn() if fn is not None else None
    except Exception:
        sc = None
    if sc is not None:
        rows += [R.hdr("MAP"), R.map(sc)]
    rows += _rig_rows(view)
    deps = view["deposits"]
    body = view.get("body_name") or ""
    rows.append(R.hdr(f"ON {body.upper()}" if body else "ON THIS BODY"))
    if not deps:
        rows.append(R.text("No deposits recorded on this body" if body
                           else "No body yet — approach one to see its deposits", "dim"))
        return Tab("surface", "Surface", rows)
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
    rows += _group_rows(view)
    return Tab("surface", "Surface", rows)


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


# ── Grounds: how often each commodity turns up on each kind of body ──────────

GROUND_COLUMNS = (("BODIES", 6, "r"), ("SITES", 5, "r"), ("FOUND ON", 40, "l"))
GROUND_HEADINGS = ("GROUND",) + tuple(c[0] for c in GROUND_COLUMNS)


def grounds(core, query: str = "", editable: bool = True) -> Tab:
    """From the survey's own deposits: each kind of body, how many have
    deposits recorded, and the commodities found on the most of them. Then
    tons per rig as measured from your own completed cycles."""
    from core import surface_stats as S
    plugin = _plugin(core, "surface_mining")
    if plugin is None or not hasattr(plugin, "ground_odds"):
        return Tab("grounds", "Grounds", [R.text("Surface survey not loaded", "dim")])
    try:
        odds = plugin.ground_odds()
        here = plugin.body_ground()
        measured = plugin.measured()
    except Exception:
        return Tab("grounds", "Grounds", [R.text("The survey store could not be read", "dim")])
    rows: list = []
    if here:
        rows.append(R.kv("This body", S.GROUND_LABEL.get(here, here), "val highlight"))
    if not odds:
        rows.append(R.text("No deposits recorded on a scanned body yet", "dim"))
    else:
        cells = []
        for g in sorted(odds, key=lambda k: list(S.GROUND_LABEL).index(k)
                        if k in S.GROUND_LABEL else 99):
            e = odds[g]
            top = ", ".join(f"{n} {share:.0%}" for _s, n, _c, share in e["commodities"][:5])
            cells.append(R.cells(S.GROUND_LABEL.get(g, g), [str(e["bodies"]), str(e["sites"]),
                                                            top],
                                 "val highlight" if g == here else "val"))
        rows += _fixed_table(GROUND_HEADINGS[0], GROUND_COLUMNS, cells)
        rows.append(R.text("Share of the bodies of each kind with deposits recorded that "
                           "had that commodity: where to look, not what a site holds.", "dim"))
    rows.append(R.hdr("TONS PER RIG"))
    for density in ("High", "Medium", "Low"):
        lo, hi = S.TONS_PER_RIG[density]
        m = measured.get(density)
        mine = (f"yours {m['per_rig']:,.0f} t over {m['cycles']} cycle"
                f"{'s' if m['cycles'] != 1 else ''}" if m else "none measured yet")
        rows.append(R.kv(f"{density} density", f"field {lo}–{hi} t · {mine}"))
    rows.append(R.text("Yours come from sites recorded as High when full and mined until "
                       "marked depleted.", "dim"))
    return Tab("grounds", "Grounds", rows)

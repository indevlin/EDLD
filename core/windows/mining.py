"""core/windows/mining.py — the Mining window: Ring Hotspots, Surface Sites, Grounds.

The live view of a body — guide, map, rigs — is the Surface window
(core/windows/surface.py).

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

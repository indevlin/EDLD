"""core/windows/trade.py — The Trade window: Hold, This Market, Session, Hauling.

    Hold         the manifest, priced (core/windows/ship.py's Cargo)
    This Market  the docked market against the galactic average: what it pays
                 over the average, and what it sells under it
    Session      trade profit this session (components/trade.py)
    Hauling      what construction sites still need, all sites together,
                 with the hold and this market beside it; community goals
                 signed up for

Prices are the game's own, from the last time the market was opened; the
galactic average is the game's MeanPrice.
"""
from __future__ import annotations

from core.windows import R, Tab
from core.windows.mining import _fixed_table

#: Rows in each of This Market's two tables.
MARKET_ROWS = 12


def _pct(price: int, mean: int) -> str:
    return f"{(price - mean) * 100 / mean:+.0f}%" if mean else "—"


def hold(core) -> Tab:
    from core.windows import ship
    t = ship.cargo(core)
    return Tab("hold", "Hold", t.rows)


def _market(core) -> dict:
    return getattr(core.state, "cargo_market_info", None) or {}


def market(core) -> Tab:
    info = _market(core)
    comms = info.get("commodities") or {}
    if not comms:
        return Tab("market", "This Market",
                   [R.text("Open the commodity market at a station to compare it with the "
                           "galactic average. Carrier markets are left out.", "dim")])
    rows: list = []
    where = " · ".join(x for x in (info.get("station_name"), info.get("star_system")) if x)
    if where:
        rows.append(R.text(where, "dim"))

    sells = [(c.get("name_local") or k, c["sell_price"], c["mean_price"], c.get("demand", 0))
             for k, c in comms.items()
             if c.get("sell_price", 0) > 0 and c.get("mean_price", 0) > 0
             and c["sell_price"] > c["mean_price"] and c.get("demand", 1) > 0]
    sells.sort(key=lambda x: -(x[1] - x[2]) / x[2])
    rows.append(R.hdr("Pays over the average"))
    if sells:
        body = [R.cells(n, [n, f"{p:,}", f"{m:,}", _pct(p, m), f"{d:,}" if d else "—"])
                for n, p, m, d in sells[:MARKET_ROWS]]
        rows += _fixed_table("", (("Commodity", 18, "l"), ("Pays", 7, ""), ("Avg", 7, ""),
                                  ("±", 5, ""), ("Demand", 7, "")), body)
    else:
        rows.append(R.text("Nothing here pays over the average.", "dim"))

    buys = [(c.get("name_local") or k, c.get("buy_price", 0), c["mean_price"], c.get("stock", 0))
            for k, c in comms.items()
            if c.get("buy_price", 0) > 0 and c.get("mean_price", 0) > 0
            and c["buy_price"] < c["mean_price"] and c.get("stock", 0) > 0]
    buys.sort(key=lambda x: (x[1] - x[2]) / x[2])
    rows.append(R.hdr("Sells under the average"))
    if buys:
        body = [R.cells(n, [n, f"{p:,}", f"{m:,}", _pct(p, m), f"{s:,}"])
                for n, p, m, s in buys[:MARKET_ROWS]]
        rows += _fixed_table("", (("Commodity", 18, "l"), ("Costs", 7, ""), ("Avg", 7, ""),
                                  ("±", 5, ""), ("Stock", 7, "")), body)
    elif any("buy_price" in c for c in comms.values()):
        rows.append(R.text("Nothing in stock here sells under the average.", "dim"))
    else:
        rows.append(R.text("Open the market again to see what it sells.", "dim"))
    return Tab("market", "This Market", rows)


def session(core) -> Tab:
    plugin = (getattr(core, "_plugins", None) or {}).get("trade")
    got = []
    if plugin is not None:
        try:
            got = plugin.get_tab_rows() or []
        except Exception:
            got = []
    rows: list = []
    for r in got:
        label = str(r.get("label", ""))
        if label.startswith("───"):
            rows.append(R.hdr(label.strip("─ ").strip()))
            continue
        value = str(r.get("value", ""))
        if r.get("rate"):
            value = f"{value}   {r['rate']}"
        rows.append(R.kv(label.strip(), value))
    return Tab("session", "Session", rows or [R.text("No trading yet this session", "dim")])


def _needs(core) -> dict:
    """commodity key → {name, needed, sites}, over every active site."""
    out: dict = {}
    for site in getattr(core.state, "colonisation_sites", []) or []:
        if site.get("complete") or site.get("failed"):
            continue
        for key, inf in (site.get("resources") or {}).items():
            need = int(inf.get("required", 0)) - int(inf.get("provided", 0))
            if need <= 0:
                continue
            e = out.setdefault(key, {"name": inf.get("name") or key, "needed": 0, "sites": 0})
            e["needed"] += need
            e["sites"] += 1
    return out


def hauling(core) -> Tab:
    s = core.state
    rows: list = []
    needs = _needs(core)
    cargo = getattr(s, "cargo_items", {}) or {}
    comms = _market(core).get("commodities") or {}
    rows.append(R.hdr("Construction"))
    if needs:
        body = []
        for key, e in sorted(needs.items(), key=lambda kv: -kv[1]["needed"]):
            c = cargo.get(key, {})
            have = c.get("count", 0) if isinstance(c, dict) else int(c or 0)
            m = comms.get(key) or {}
            here = f"{m['buy_price']:,}" if m.get("buy_price") and m.get("stock") else "—"
            body.append(R.cells(e["name"], [e["name"], f"{e['needed']:,}",
                                           f"{have:,}" if have else "—", here]))
        rows += _fixed_table("", (("Commodity", 18, "l"), ("Needed", 7, ""), ("Hold", 5, ""),
                                  ("Here", 7, "")), body)
        rows.append(R.kv("Total needed", f"{sum(e['needed'] for e in needs.values()):,} t"))
    else:
        rows.append(R.text("No construction site needs anything. Dock at a depot to "
                           "load its list.", "dim"))
    goals = [g for g in (getattr(s, "cg_joined", {}) or {}).values()
             if not g.get("complete")]
    rows.append(R.hdr("Community goals"))
    if goals:
        for g in goals:
            rows.append(R.kv(g.get("title") or "Goal",
                             " · ".join(x for x in (g.get("station"), g.get("system")) if x)))
            if g.get("objective"):
                rows.append(R.text(g["objective"], "dim"))
            if g.get("contribution") is not None:
                tier = f"tier {g['tier']}" if g.get("tier") else ""
                rows.append(R.kv("  Contributed",
                                 " · ".join(x for x in (f"{int(g['contribution']):,}", tier) if x)))
    else:
        rows.append(R.text("Not signed up for a community goal.", "dim"))
    return Tab("hauling", "Hauling", rows)


def tabs(core) -> list[Tab]:
    return [hold(core), market(core), session(core), hauling(core)]

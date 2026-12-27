"""core/sell_table.py — "what is worth selling here", as one table.

One model, three surfaces.  ``sell_table()`` builds the table from state, and
``render_markdown()`` / ``render_html()`` turn it into the files written
beside the catalog.  The TUI and GUI popups render the same dict, so the
files and the popups cannot disagree about what a commodity is worth.

  * a Spansh target market, when one is set and loaded;
  * otherwise the station underfoot, from Market.json;
  * otherwise the galactic average, from the catalog.

NPC prices only
---------------
A commodity with no galactic average is not one NPCs trade.  Stations list
such commodities anyway and quote a sell price for them, but no NPC will pay
it — the price is whatever players set on carriers.  Those rows are dropped,
so the table only ever offers prices that can actually be collected.  Which
commodities those are is read from the catalog, not from the market in
hand, so the judgment improves as more markets are seen.

Tabs
----
``tabs`` splits the same moment into what the popups show, every list
complete whether or not a market has been seen:

  * Current Cargo — the ship's hold and the SRV's, ⚠ on what is stolen or
    illegal at some market;
  * Mining — what a ship mines; Rhining — what a Rhino mines;
  * Commodities — what markets trade: FDevIDs' commodities and rares, less
    salvage and limpets, plus anything a market has been seen pricing;
  * Bartender — on-foot goods and data, with what is held and the price a
    bartender last paid for one;
  * Black Market — salvage no market has been seen trading (xeno and rescue
    salvage aside), goods illegal at some market, and what has been sold at a
    black market, with the price last paid there.

Prices are the quoted market's; "—" when it does not buy the commodity.
Each tab opens sorted A to Z, and remembers the column last chosen.

Carriers
--------
Fleet and squadron carriers are excluded at every point.  Their markets are
player-run, mobile, and change without notice, so a carrier is never treated
as the focused station — the table falls through to whatever was quoting
before it, exactly as if the commander had not docked at all.  The test is a
substring rather than a fixed list of station types, because Frontier's
``FleetCarrier`` and Spansh's ``Drake-Class Carrier`` are two spellings of the
same thing and a squadron carrier will be a third.
"""

from __future__ import annotations

import html as _html

from core.ui_helpers import cargo_price_context
from data.commodities import COMMODITIES, ONFOOT
from data.mining import RHINO_MINED, SHIP_MINED, is_mineable

#: What the table calls itself when it is quoting nothing in particular.
GALACTIC_LABEL = "Galactic Average"


def is_carrier(station_type: str) -> bool:
    """True for any flavor of carrier, however the source spells it."""
    return "carrier" in (station_type or "").lower()


# ── Model ─────────────────────────────────────────────────────────────────────

def sell_table(state, ledger_rows: dict | None = None, extras: dict | None = None) -> dict:
    """Resolve the sell table for the current moment.

    Returns ``{"mode", "source_label", "rows", "tabs"}``. Each row is
    ``{"name", "price", "mineable"}``, ordered by price, highest first: what
    this market pays for. ``tabs`` is described in the module docstring.

    ``extras``: ``black_market`` and ``bartender``, {symbol: {"price": per
    unit}} last paid; ``illegal``, symbols illegal at some market.
    """
    ctx = cargo_price_context(state)
    mode = ctx["mode"]
    label = ctx["source_label"]
    comms: dict = {}

    if mode == "target":
        target = getattr(state, "cargo_target_market", {}) or {}
        if is_carrier(target.get("station_type", "")):
            mode = "galactic"
        else:
            comms = ctx["tgt_comms"]
    elif mode == "station":
        # cargo_market_info is already carrier-free — the Market.json reader
        # declines to record one — so an empty market here means either a
        # carrier underfoot or nowhere docked.  Either way there is no focused
        # station and the galactic average is the honest answer.
        comms = ctx["gal_comms"]
        if not comms:
            mode = "galactic"

    if mode == "galactic":
        label = GALACTIC_LABEL
        rows = _rows_from_ledger(ledger_rows or {})
    else:
        rows = _rows_from_market(comms, _non_npc_names(ledger_rows or {}))

    rows.sort(key=lambda r: (-r["price"], r["name"].lower()))
    return {"mode": mode, "source_label": label, "rows": rows,
            "tabs": _tabs(state, mode, comms, ledger_rows or {}, extras or {})}


def _squash(name: str) -> str:
    """Reduce a display name to something two sources can agree on."""
    return "".join(ch for ch in str(name or "").lower() if ch.isalnum())


def _non_npc_names(ledger_rows: dict) -> set[str]:
    """Squashed names of commodities no NPC market has ever priced."""
    return {
        _squash(row.get("name_localised") or key)
        for key, row in (ledger_rows or {}).items()
        if _int(row.get("mean_price", 0)) <= 0
    }


def _rows_from_market(comms: dict, non_npc: set[str] | None = None) -> list[dict]:
    """Rows from a station's own market — what it will pay, per ton."""
    non_npc = non_npc or set()
    rows = []
    for key, c in (comms or {}).items():
        price = _int(c.get("sell_price", 0))
        if price <= 0:
            continue
        name = c.get("name_local") or _pretty(key)
        if _squash(name) in non_npc or _squash(key) in non_npc:
            continue
        rows.append({
            "name":     name,
            "price":    price,
            "mineable": is_mineable(name, c.get("category", ""))
                        or is_mineable(key, c.get("category_local", "")),
        })
    return rows


def _rows_from_ledger(ledger_rows: dict) -> list[dict]:
    """Rows from the commodity catalog — the galactic average."""
    rows = []
    for key, r in (ledger_rows or {}).items():
        price = _int(r.get("mean_price", 0))
        if price <= 0:
            continue
        name = r.get("name_localised") or _pretty(key)
        rows.append({
            "name":     name,
            "price":    price,
            "mineable": is_mineable(name, r.get("category", ""))
                        or is_mineable(key),
        })
    return rows


# ── Tabs ──────────────────────────────────────────────────────────────────────

#: Tab ids, in the order the popups show them.
TAB_ORDER = ("cargo", "mining", "rhining", "commodities", "bartender", "blackmarket")
TAB_TITLES = {"cargo": "Current Cargo", "mining": "Mining", "rhining": "Rhining",
              "commodities": "Commodities", "bartender": "Bartender", "blackmarket": "Black Market"}

#: Column key → heading, and whether it holds a number.
COLUMNS = {"name": ("Commodity", False), "item": ("Item", False), "kind": ("Kind", False),
           "tons": ("Tons", True), "held": ("Held", True), "price": ("Sell", True),
           "last": ("Last paid", True), "average": ("Average", True)}
TAB_COLUMNS = {"cargo": ("name", "tons", "price"), "mining": ("name", "price"), "rhining": ("name", "price"),
               "commodities": ("name", "price"), "bartender": ("item", "kind", "held", "last"),
               "blackmarket": ("name", "last", "average")}

#: Salvage that goes to rescue and xeno contacts, not to a black market.
_NOT_BLACK_MARKET = ("thargoid", "titan", "guardian", "mollusc", "pod ", "caustic", "coral sap", "cyst",
                     "bone fragments", "organ sample", "protective membrane", "xenobiological",
                     "spire mineral", "anomaly particles", "escape pod", "unclassified relic",
                     "political prisoners", "hostages")


def _named(key: str, ledger_rows: dict) -> str:
    row = ledger_rows.get(key) or {}
    return row.get("name_localised") or (COMMODITIES.get(key) or ("",))[0] or _pretty(key)


def _priced(comms: dict, mode: str, ledger_rows: dict):
    """symbol → what the quoted market pays, or None."""
    by: dict[str, int] = {}
    for k, c in (comms or {}).items():
        price = _int(c.get("sell_price", 0))
        if price > 0:
            by[_squash(k)] = price
            by[_squash(c.get("name_local"))] = price

    def price(key: str):
        if mode == "galactic":
            return _int((ledger_rows.get(key) or {}).get("mean_price", 0)) or None
        return by.get(_squash(key)) or by.get(_squash(_named(key, ledger_rows))) \
            or by.get(_squash((COMMODITIES.get(key) or ("",))[0])) or None
    return price


def _tabs(state, mode: str, comms: dict, ledger_rows: dict, extras: dict) -> list[dict]:
    price = _priced(comms, mode, ledger_rows)
    seen = {k for k, r in ledger_rows.items() if _int(r.get("mean_price", 0)) > 0}

    listed = {_squash(k): c.get("name_local") for k, c in (comms or {}).items() if c.get("name_local")}

    def name(k: str) -> str:
        return listed.get(_squash(k)) or _named(k, ledger_rows)

    def goods(keys) -> list[dict]:
        return [{"key": k, "name": name(k), "price": price(k)} for k in keys]

    hold: dict[str, dict] = {}
    for items in (getattr(state, "cargo_items", None) or {}, getattr(state, "srv_cargo_items", None) or {}):
        for k, it in items.items():
            row = hold.setdefault(k, {"key": k, "name": it.get("name_local") or _named(k, ledger_rows),
                                      "tons": 0, "price": price(k), "stolen": False,
                                      "stolen_count": 0})
            row["tons"] += _int(it.get("count", 0))
            row["stolen"] |= bool(it.get("stolen"))
            row["stolen_count"] += _int(it.get("stolen_count", 0))
    illegal = set(extras.get("illegal") or ())
    from core.windows.ship import hazard_tag
    for r in hold.values():
        if r["stolen"] or r["key"] in illegal:
            r["name"] = "⚠ " + r["name"] + hazard_tag({**r, "count": r["tons"]}, illegal)

    market = {k for k, (_n, cat, _r) in COMMODITIES.items() if cat not in ("Salvage", "NonMarketable")} | seen
    bm_hist = extras.get("black_market") or {}
    salvage = {k for k, (n, cat, _r) in COMMODITIES.items() if cat == "Salvage" and k not in seen
               and not any(w in n.lower() for w in _NOT_BLACK_MARKET)}
    black = salvage | set(extras.get("illegal") or ()) | set(bm_hist)
    bm_rows = [{"key": k, "name": name(k), "last": (bm_hist.get(k) or {}).get("price"),
                "average": _int((ledger_rows.get(k) or {}).get("mean_price", 0)) or None} for k in black]

    held: dict[str, int] = {}
    locker = getattr(state, "engineering_locker", None) or {}
    for group in ("items", "data"):
        for k, it in (locker.get(group) or {}).items():
            held[k] = held.get(k, 0) + _int(it.get("count", 0))
    for group in ("items", "data"):
        for it in (getattr(state, "engineering_backpack", None) or {}).get(group) or []:
            k = str(it.get("name", "")).lower()
            held[k] = held.get(k, 0) + _int(it.get("count", 0))
    bar_hist = extras.get("bartender") or {}
    bar_rows = [{"key": k, "item": n, "kind": kind, "held": held.get(k) or None,
                 "last": (bar_hist.get(k) or {}).get("price")} for k, (n, kind) in ONFOOT.items()]

    rows = {"cargo": list(hold.values()), "mining": goods(SHIP_MINED), "rhining": goods(RHINO_MINED),
            "commodities": goods(market), "bartender": bar_rows, "blackmarket": bm_rows}
    return [{"id": t, "title": TAB_TITLES[t], "columns": list(TAB_COLUMNS[t]),
             "rows": sort_rows(rows[t], TAB_COLUMNS[t][0], False)} for t in TAB_ORDER]


def sort_rows(rows: list[dict], column: str, descending: bool) -> list[dict]:
    """Rows by one column; empty cells last either way, then A to Z."""
    def label(r):
        return str(r.get("name") or r.get("item") or "").lstrip("⚠ ").lower()
    full = [r for r in rows if r.get(column) not in (None, "")]
    empty = sorted((r for r in rows if r.get(column) in (None, "")), key=label)
    if COLUMNS.get(column, ("", False))[1]:
        full.sort(key=lambda r: (-r[column] if descending else r[column], label(r)))
    else:
        full.sort(key=lambda r: str(r[column]).lstrip("⚠ ").lower(), reverse=descending)
    return full + empty


def cell_text(column: str, value) -> str:
    if value in (None, ""):
        return "—"
    if column in ("price", "last", "average"):
        return _credits(value)
    if column == "tons":
        return f"{value} t"
    if column == "held":
        return f"{value:,}"
    return str(value)


def tab_headings(tab: dict) -> list[str]:
    return [COLUMNS[c][0] for c in tab["columns"]]


def tab_cells(tab: dict, rows: list[dict] | None = None) -> list[list[str]]:
    """A tab's rows as display strings, column by column."""
    return [[cell_text(c, r.get(c)) for c in tab["columns"]] for r in (tab["rows"] if rows is None else rows)]


def is_numeric(column: str) -> bool:
    return COLUMNS.get(column, ("", False))[1]


def _int(value, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _pretty(key: str) -> str:
    return str(key).replace("_", " ").title()


def _credits(n: int) -> str:
    return f"{int(n):,} cr"


# ── Renderers ─────────────────────────────────────────────────────────────────

def render_markdown(table: dict) -> str:
    """The table as GitHub-flavoured Markdown."""
    label = table.get("source_label") or GALACTIC_LABEL
    lines = [f"# {label}", "", "| Commodity | Sell |", "| --- | ---: |"]
    for row in table.get("rows", []):
        # Escape the cell separator; nothing else in a commodity name can
        # break a Markdown table.
        name = str(row["name"]).replace("|", "\\|")
        lines.append(f"| {name} | {_credits(row['price'])} |")
    if not table.get("rows"):
        lines.append("| _no prices available_ | |")
    lines.append("")
    return "\n".join(lines)


#: Self-contained so the file opens correctly from anywhere — no stylesheet to
#: ship alongside it, and no assumption about the reader's browser theme.
_HTML_CSS = """\
:root { color-scheme: light dark; }
body { font: 15px/1.5 system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
       margin: 2rem auto; max-width: 42rem; padding: 0 1rem; }
h1 { font-size: 1.25rem; font-weight: 600; margin: 0 0 1rem; }
table { border-collapse: collapse; width: 100%; }
th, td { padding: .35rem .6rem; border-bottom: 1px solid rgba(128,128,128,.3); }
th { text-align: left; font-weight: 600; }
th.num, td.num { text-align: right; font-variant-numeric: tabular-nums; }
tbody tr:hover { background: rgba(128,128,128,.12); }
"""


def render_html(table: dict) -> str:
    """The table as a standalone HTML document."""
    label = table.get("source_label") or GALACTIC_LABEL
    esc = _html.escape
    parts = [
        "<!doctype html>",
        '<html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        f"<title>EDLD — {esc(label)}</title>",
        f"<style>{_HTML_CSS}</style></head><body>",
        f"<h1>{esc(label)}</h1>",
        '<table><thead><tr><th>Commodity</th><th class="num">Sell</th></tr>'
        "</thead><tbody>",
    ]
    for row in table.get("rows", []):
        parts.append(
            f'<tr><td>{esc(str(row["name"]))}</td>'
            f'<td class="num">{esc(_credits(row["price"]))}</td></tr>'
        )
    if not table.get("rows"):
        parts.append('<tr><td colspan="2">No prices available.</td></tr>')
    parts.append("</tbody></table></body></html>")
    return "\n".join(parts) + "\n"


def mineable_rows(table: dict) -> list[dict]:
    """Just the rows a mining laser can produce, in the same order."""
    return [r for r in table.get("rows", []) if r.get("mineable")]


def render_columns(table: dict, mineable_only: bool = False) -> list[tuple[str, str]]:
    """The table as (name, price) string pairs, for the TUI and GUI popups.
    """
    rows = mineable_rows(table) if mineable_only else table.get("rows", [])
    return [(str(r["name"]), _credits(r["price"])) for r in rows]

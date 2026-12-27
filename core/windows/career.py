"""core/windows/career.py — the Statistics window: Session, and Career with
the lifetime figures as its pages.

    Session   this session's running totals
    Career    Summary · Ship combat · Ground & SRV · Mining · Explore & Exobio ·
              Trade & Credits · Missions & On foot · PowerPlay, from the
              journal history scan (core/career_detail.py for the detail)

The carriers' lifetime figures are drawn in Fleet as Carrier Log (carrier_log).
"""
from __future__ import annotations

from core.summary_model import career_sections, session_sections
from core.windows import R, Tab, cr as _fmt_credits, num as _fmt

#: (title, id) of the tabs drawn.
TABS = [("Session", "session"), ("Career", "career")]

#: (title, id) of Career's pages.
CAREER_PAGES = [
    ("Summary",            "summary"),
    ("Ship combat",        "combat"),
    ("Ground & SRV",       "ground"),
    ("Crime",              "crime"),
    ("Mining",             "mining"),
    ("Explore & Exobio",   "explore"),
    ("Trade & Credits",    "trade"),
    ("Missions & On foot", "missions"),
    ("PowerPlay",          "powerplay"),
]

#: (title, id) of every tab the lifetime scan fills, drawn or not.
ALL_TABS = [("Session", "session")] + CAREER_PAGES[:-1] + [
    ("Carrier", "carrier"), CAREER_PAGES[-1]]


def _fmt_distance(n) -> str:
    try:
        v = float(n)
    except (TypeError, ValueError):
        return "—"
    if v >= 1_000_000:
        return f"{v / 1_000_000:.2f}M ly"
    if v >= 1_000:
        return f"{v:,.0f} ly"
    return f"{v:.2f} ly"


def _fmt_pledged(iso_ts) -> str:
    """Render a pledge start as a date plus elapsed days."""
    if not iso_ts:
        return ""
    try:
        from datetime import datetime, timezone
        when = datetime.fromisoformat(str(iso_ts).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return ""
    days = (datetime.now(timezone.utc) - when).days
    stamp = when.strftime("%Y-%m-%d")
    if days < 0:
        return stamp
    if days == 0:
        return f"{stamp}  (today)"
    if days == 1:
        return f"{stamp}  (1 day)"
    return f"{stamp}  ({days} days)"


# ── Tables ────────────────────────────────────────────────────────────────

def _table(title: str, label: str, heads, rows, limit: int | None = None,
           beside: bool = False) -> list:
    from core.windows import table_rows
    return table_rows(title, label, heads, rows, limit, beside)


def _n(v) -> str:
    """A count, 0 included."""
    return f"{int(v or 0):,}"


def _pct(n, total) -> str:
    return f"{n / total * 100:.1f}%" if total else "—"


#: Star classes as StartJump names them.
STAR_CLASS = {
    "O": "O blue-white", "B": "B blue-white", "A": "A blue-white", "F": "F white",
    "G": "G yellow", "K": "K orange", "M": "M red dwarf", "L": "L brown dwarf",
    "T": "T brown dwarf", "Y": "Y brown dwarf", "TTS": "T Tauri", "AeBe": "Herbig Ae/Be",
    "N": "Neutron star", "H": "Black hole", "SupermassiveBlackHole": "Supermassive black hole",
    "W": "Wolf-Rayet", "WN": "Wolf-Rayet N", "WNC": "Wolf-Rayet NC", "WC": "Wolf-Rayet C",
    "WO": "Wolf-Rayet O", "CS": "Carbon star", "C": "Carbon star", "CN": "Carbon star",
    "CJ": "Carbon star", "MS": "MS-type star", "S": "S-type star",
    "D": "White dwarf", "DA": "White dwarf DA", "DAB": "White dwarf DAB", "DAV": "White dwarf DAV",
    "DAZ": "White dwarf DAZ", "DB": "White dwarf DB", "DBV": "White dwarf DBV",
    "DBZ": "White dwarf DBZ", "DC": "White dwarf DC", "DCV": "White dwarf DCV",
    "DQ": "White dwarf DQ", "A_BlueWhiteSuperGiant": "A blue-white supergiant",
    "F_WhiteSuperGiant": "F white supergiant", "M_RedSuperGiant": "M red supergiant",
    "M_RedGiant": "M red giant", "K_OrangeGiant": "K orange giant",
    "B_BlueWhiteSuperGiant": "B blue-white supergiant", "G_WhiteSuperGiant": "G white supergiant",
}

#: Frontier's earnings by activity, from the Statistics event.
_EARNINGS = (
    ("Market trading", "Trading", "Market_Profits"),
    ("Mining", "Mining", "Mining_Profits"),
    ("Exobiology", "Exobiology", "Organic_Data_Profits"),
    ("Carrier trade", "FLEETCARRIER", "FLEETCARRIER_TRADEPROFIT_TOTAL"),
    ("Bounties", "Combat", "Bounty_Hunting_Profit"),
    ("Exploration data", "Exploration", "Exploration_Profits"),
    ("Combat bonds", "Combat", "Combat_Bond_Profits"),
    ("Smuggling", "Smuggling", "Black_Markets_Profits"),
    ("Assassinations", "Combat", "Assassination_Profits"),
    ("Search and rescue", "Search_And_Rescue", "SearchRescue_Profit"),
)


# ── Session ───────────────────────────────────────────────────────────

def _sections_rows(sections) -> list:
    rows: list = []
    for section in sections:
        rows.append(R.hdr(section["title"]))
        for row in section["rows"]:
            if row["kind"] == "sub":
                rows.append(R.text(row["label"], "dim"))
                continue
            value = row["value"]
            if row.get("rate"):
                value = f"{value}  {row['rate']}"
            rows.append(R.kv(row["label"], value))
    return rows


# ── Explore ───────────────────────────────────────────────────────────────

def sol_rows(core) -> list:
    """Furthest from and closest to Sol, from the history scan."""
    hist = (getattr(core, "_plugins", None) or {}).get("journal_history")
    sol = ((getattr(hist, "results", None) or {}).get("sol") or {}) if hist else {}
    if sol.get("furthest") is None and sol.get("closest") is None:
        return []
    try:
        from edcmdr_core.sol import fmt_near
    except ImportError:
        fmt_near = _fmt_distance
    return [R.kv("Furthest from Sol", _fmt_distance(sol.get("furthest"))
                 if sol.get("furthest") is not None else "—"),
            R.kv("Closest to Sol", fmt_near(sol.get("closest"))
                 if sol.get("closest") is not None else "—")]


def _explore(core, expl, carto, career) -> list:
    # Journal-derived FSS/DSS counts are authoritative — the
    # Statistics Planets_Scanned_To_Level_2/3 fields are unreliable.
    fss = career.get("fss_scanned") or expl.get("Planets_Scanned_To_Level_2")
    dss = career.get("dss_mapped")  or expl.get("Planets_Scanned_To_Level_3")

    rows = [
        R.kv("Systems visited",  _fmt(expl.get("Systems_Visited"))),
        R.kv("Hyperspace jumps", _fmt(expl.get("Total_Hyperspace_Jumps"))),
        R.kv("Distance",
                _fmt_distance(expl.get("Total_Hyperspace_Distance"))),
        R.kv("Planets FSS-scanned", _fmt(fss)),
        R.kv("Planets DSS-mapped",  _fmt(dss)),
        R.kv("First discoveries", _fmt(career.get("first_discoveries"))),
        R.kv("First mapped",      _fmt(career.get("first_mapped"))),
        R.kv("Exploration profit",
                _fmt_credits(expl.get("Exploration_Profits")
                             or carto.get("sold_total"))),
        R.kv("Highest payout", _fmt_credits(expl.get("Highest_Payout"))),
    ]
    if expl.get("Greatest_Distance_From_Start"):
        rows.append(R.kv("Furthest from start", _fmt_distance(expl.get("Greatest_Distance_From_Start"))))
    rows += sol_rows(core)
    for key, label in (
        ("elw",           "Earth-likes"),
        ("water_world",   "Water worlds"),
        ("ammonia_world", "Ammonia worlds"),
        ("terraformable", "Terraformables"),
        ("neutron_star",  "Neutron stars"),
        ("black_hole",    "Black holes"),
    ):
        n = career.get(key)
        if n:
            rows.append(R.kv(label, _fmt(n)))
    return rows

# ── Trade ─────────────────────────────────────────────────────────────────

def _trade(core, trd, smg, finance) -> list:
    # Journal-derived figures are authoritative. Statistics.Trading.
    ms = finance.get("market_sell", {})
    j_count   = ms.get("count",   0)
    j_revenue = ms.get("revenue", 0)
    j_profit  = ms.get("profit",  0)

    market_profit = max(trd.get("Market_Profits", 0), j_profit)
    markets       = trd.get("Markets_Traded_With", 0)
    resources     = max(trd.get("Resources_Traded", 0), j_count)
    highest       = trd.get("Highest_Single_Transaction", 0)
    avg           = trd.get("Average_Profit", 0)

    rows = []
    if markets:   rows.append(R.kv("Markets visited", _fmt(markets)))
    if resources: rows.append(R.kv("Tons sold",     f"{resources:,} t"))
    if j_revenue: rows.append(R.kv("Gross revenue",   _fmt_credits(j_revenue)))
    if market_profit:
        rows.append(R.kv("Net profit", _fmt_credits(market_profit)))
    if highest:
        rows.append(R.kv("Largest transaction", _fmt_credits(highest)))
    if avg:
        rows.append(R.kv("Average per trade", _fmt_credits(avg)))
    if resources and market_profit:
        rows.append(R.kv("Profit per ton",
                            _fmt_credits(market_profit / resources)))

    smg_profit  = smg.get("Black_Markets_Profits", 0)
    smg_markets = smg.get("Black_Markets_Traded_With", 0)
    if smg_profit or smg_markets:
        rows.append(R.hdr("Black market"))
        if smg_markets:
            rows.append(R.kv("Black markets used", _fmt(smg_markets)))
        if smg_profit:
            rows.append(R.kv("Smuggling profit", _fmt_credits(smg_profit)))

    if not rows:
        rows.append(R.text("No trade activity logged", "dim"))
    return rows

# ── Credits ───────────────────────────────────────────────────────────────

def _credits(core, finance, carrier_scan, state) -> list:
    """Earnings & spending ledger + carrier-bank flow + voucher
    reconciliation.
    """
    f_in     = finance.get("in",  {}) or {}
    f_out    = finance.get("out", {}) or {}
    vouchers = finance.get("vouchers", {})

    rows: list = []
    if not f_in and not f_out:
        rows.append(R.text("No financial events logged yet", "dim"))
        return rows

    total_in = sum(f_in.values())
    if f_in:
        rows.append(R.hdr("Lifetime earnings"))
        for k, v in f_in.items():
            pct = (f"  {v / total_in * 100:.1f}%" if total_in else "")
            rows.append(R.kv(k, f"{_fmt_credits(v)}{pct}"))
        rows.append(R.kv("[b]Total earnings[/b]",
                            f"[b]{_fmt_credits(total_in)}[/b]"))

    total_out = sum(f_out.values())
    if f_out:
        rows.append(R.hdr("Lifetime spending", beside=bool(f_in)))
        for k, v in f_out.items():
            pct = (f"  {v / total_out * 100:.1f}%" if total_out else "")
            rows.append(R.kv(k, f"{_fmt_credits(v)}{pct}"))
        rows.append(R.kv("[b]Total spending[/b]",
                            f"[b]{_fmt_credits(total_out)}[/b]"))

    # Carrier bank flow — live balance preferred.
    live_carrier = (getattr(state, "assets_carrier", None) or {}
                    if state else {})
    cbb = (live_carrier.get("balance") or carrier_scan.get("bank_balance", 0))
    cbr = carrier_scan.get("bank_reserve",     0)
    cba = carrier_scan.get("bank_available",   0)
    cbd = carrier_scan.get("bank_deposits",    0)
    cbw = carrier_scan.get("bank_withdrawals", 0)
    if cbb or cbd or cbw:
        rows.append(R.hdr("Carrier bank"))
        if cbb: rows.append(R.kv("Current balance",      _fmt_credits(cbb)))
        if cbr: rows.append(R.kv("Reserve (locked)",     _fmt_credits(cbr)))
        if cba: rows.append(R.kv("Available",            _fmt_credits(cba)))
        if cbd: rows.append(R.kv("Lifetime deposits",    _fmt_credits(cbd)))
        if cbw: rows.append(R.kv("Lifetime withdrawals", _fmt_credits(cbw)))

    # Voucher reconciliation.
    bi = vouchers.get("bounty_issued",   0)
    br = vouchers.get("bounty_redeemed", 0)
    ki = vouchers.get("bonds_issued",    0)
    kr = vouchers.get("bonds_redeemed",  0)
    if bi or br or ki or kr:
        rows.append(R.hdr("Voucher reconciliation"))
        if bi:
            rows.append(R.kv("Bounty vouchers issued",   _fmt_credits(bi)))
            rows.append(R.kv("Bounty vouchers redeemed", _fmt_credits(br)))
            pending = max(bi - br, 0)
            if pending:
                rows.append(R.kv("Bounty vouchers unredeemed",
                                    _fmt_credits(pending)))
        if ki:
            rows.append(R.kv("Combat bonds issued",   _fmt_credits(ki)))
            rows.append(R.kv("Combat bonds redeemed", _fmt_credits(kr)))
            pending = max(ki - kr, 0)
            if pending:
                rows.append(R.kv("Combat bonds unredeemed",
                                    _fmt_credits(pending)))

    return rows

# ── Carrier ───────────────────────────────────────────────────────────────

def _carrier_figures(carrier, fc_stat, live) -> list:
    """(section, label, value) for one carrier, in the order drawn."""
    out: list = []
    cstats = carrier.get("stats", {}) or {}
    add = lambda sec, label, value: out.append((sec, label, value))
    if carrier.get("name"):
        add("Carrier", "Name", carrier.get("name"))
    if carrier.get("callsign"):
        add("Carrier", "Callsign", carrier.get("callsign"))
    ctype = carrier.get("type", "")
    if ctype:
        add("Carrier", "Type", "Squadron carrier" if ctype.lower().startswith("squadron")
            else "Fleet carrier")
    usage = cstats.get("SpaceUsage", {})
    if usage:
        used = usage.get("TotalCapacity", 0) - usage.get("FreeSpace", 0)
        add("Carrier", "Capacity used", f"{used:,} / {usage.get('TotalCapacity', 0):,} t")
    if carrier.get("fuel_level"):
        add("Carrier", "Tritium on board", f"{int(carrier.get('fuel_level')):,} t")
    if carrier.get("jump_range"):
        add("Carrier", "Current jump range", _fmt_distance(carrier.get("jump_range")))

    cbb = (live or {}).get("balance") or carrier.get("bank_balance", 0)
    cbr = carrier.get("bank_reserve",     0)
    cba = carrier.get("bank_available",   0)
    cbd = carrier.get("bank_deposits",    0)
    cbw = carrier.get("bank_withdrawals", 0)
    if cbb or cbd or cbw:
        if cbb: add("Bank", "Current balance",      _fmt_credits(cbb))
        if cbr: add("Bank", "Reserve (locked)",     _fmt_credits(cbr))
        if cba: add("Bank", "Available",            _fmt_credits(cba))
        if cbd: add("Bank", "Lifetime deposits",    _fmt_credits(cbd))
        if cbw: add("Bank", "Lifetime withdrawals", _fmt_credits(cbw))

    jumps    = fc_stat.get("FLEETCARRIER_TOTAL_JUMPS") or 0
    distance = fc_stat.get("FLEETCARRIER_DISTANCE_TRAVELLED") or 0
    if jumps:    add("Lifetime travel", "Total jumps", _fmt(jumps))
    if distance: add("Lifetime travel", "Total distance", _fmt_distance(distance))
    if jumps and distance:
        add("Lifetime travel", "Average jump", _fmt_distance(distance / jumps))

    rearm   = fc_stat.get("FLEETCARRIER_REARM_TOTAL")   or 0
    refuel  = fc_stat.get("FLEETCARRIER_REFUEL_TOTAL")  or 0
    repairs = fc_stat.get("FLEETCARRIER_REPAIRS_TOTAL") or 0
    if refuel:  add("Services rendered", "Refuel services",  _fmt(refuel))
    if rearm:   add("Services rendered", "Rearm services",   _fmt(rearm))
    if repairs: add("Services rendered", "Repair services",  _fmt(repairs))
    return out


#: Days after which a squadron carrier's last report is too old to show.
STALE_DAYS = 30


def _age_days(ts, now=None) -> float | None:
    from datetime import datetime, timezone
    try:
        when = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    now = now or datetime.now(timezone.utc)
    return (now - when).total_seconds() / 86400


def _with_live(squad: dict, live: dict) -> dict:
    """The scan's squadron carrier, updated from a CarrierStats written
    since EDLD started (the scan reads the journals once, at start)."""
    reported = str((live or {}).get("reported") or "")
    if not squad.get("stats") or not reported or reported <= str(squad.get("ts") or ""):
        return squad
    return {**squad, "ts": reported,
            "name": live.get("name") or squad.get("name"),
            "callsign": live.get("callsign") or squad.get("callsign"),
            "fuel_level": live.get("fuel", squad.get("fuel_level")),
            "stats": {**squad["stats"], "SpaceUsage": {
                "TotalCapacity": live.get("cargo_total", 0),
                "FreeSpace": live.get("cargo_free", 0)}},
            "bank_balance": live.get("balance", 0),
            "bank_reserve": live.get("reserve", 0),
            "bank_available": live.get("available", 0)}


def _carrier(core, carrier, fc_stat, state, squad=None, now=None) -> list:
    """The commander's fleet carrier, and beside it in a second column the
    squadron carrier when there is one. Frontier's FLEETCARRIER statistics
    are the fleet carrier's own. A squadron carrier last reported over
    STALE_DAYS ago keeps its column, emptied, under a notice."""
    squad = squad or {}
    live = (getattr(state, "assets_carrier", None) or {}) if state else {}
    live_sq = (getattr(state, "assets_squadron_carrier", None) or {}) if state else {}
    columns = []
    notice = None
    if carrier.get("stats") or fc_stat:
        columns.append((carrier, _carrier_figures(carrier, fc_stat, live)))
    squad = _with_live(squad, live_sq)
    if squad.get("stats"):
        age = _age_days(squad.get("ts"), now)
        if age is not None and age > STALE_DAYS:
            name = squad.get("name") or squad.get("callsign") or "the squadron carrier"
            notice = R.text(
                f"{name}'s figures are hidden: last report {int(age)} days old",
                "health-warn")
            figs = [(s, label, "—") for s, label, _v in _carrier_figures(squad, {}, {})
                    if label != "Name"]
            columns.append((squad, figs or [("Carrier", "Callsign", "—")]))
        else:
            columns.append((squad, _carrier_figures(squad, {}, live_sq)))
    if not columns:
        return [R.text("No fleet carrier data", "dim")]

    rows: list = [notice] if notice else []
    if len(columns) == 1:
        sec = None
        for s, label, value in columns[0][1]:
            if s != sec:
                rows.append(R.hdr(s))
                sec = s
            rows.append(R.kv(label, value))
        return rows

    sections: dict = {}
    for i, (_c, figs) in enumerate(columns):
        for s, label, value in figs:
            sections.setdefault(s, {}).setdefault(label, ["—"] * len(columns))[i] = value
    heads = [str(c.get("name") or c.get("callsign") or "Carrier") for c, _f in columns]
    widths = [max([len(h)] + [len(v[i]) for sec in sections.values() for v in sec.values()])
              for i, h in enumerate(heads)]
    for s, labels in sections.items():
        rows.append(R.table(s.upper(), tuple(zip(heads, widths))))
        for label, values in labels.items():
            if label != "Name":                 # the column headings name them
                rows.append(R.cells(label, values))
    return rows

# ── Summary ───────────────────────────────────────────────────────────────

def _summary(core, stats, detail) -> list:
    """Headline figures; earnings beside ranks; travel beside records."""
    bank, expl = stats.get("Bank_Account", {}), stats.get("Exploration", {})
    exo, trd = stats.get("Exobiology", {}), stats.get("Trading", {})
    fc = stats.get("FLEETCARRIER", {})
    earn = [(label, stats.get(sec, {}).get(key) or 0) for label, sec, key in _EARNINGS]
    earn = sorted([(k, v) for k, v in earn if v], key=lambda kv: -kv[1])
    total = sum(v for _k, v in earn)
    ship = sum(v[0] for v in detail.get("ship_combat", {}).get("by_system", {}).values())
    refined = sum(detail.get("mining", {}).get("refined", {}).values())
    tiles = []
    if bank.get("Current_Wealth"):
        tiles.append((_fmt_credits(bank["Current_Wealth"]), "Net worth (Frontier)"))
    if expl.get("Time_Played"):
        tiles.append((f"{int(expl['Time_Played']) // 3600:,} h", "Time played"))
    if total:
        tiles.append((_fmt_credits(total), "Earned, all activities (Frontier)"))
    if ship:
        tiles.append((_fmt(ship), "Bounty kills in ships"))
    if refined:
        tiles.append((f"{refined:,} t", "Refined"))
    rows: list = [R.tiles(tiles)] if tiles else []
    rows += _table("Earnings by activity (Frontier)", "Activity", ("Credits", "Share"),
                   [(k, [_fmt_credits(v), _pct(v, total)], v) for k, v in earn])
    from core import ranks
    state = getattr(core, "state", None)
    rk = ranks.table(state) if state is not None else []
    if rk:
        rows.append(R.hdr("Ranks", beside=True))
        rows += rk
    rows.append(R.hdr("Travel"))
    if expl.get("Systems_Visited"):
        rows.append(R.kv("Systems visited", _fmt(expl["Systems_Visited"])))
    if expl.get("Total_Hyperspace_Jumps"):
        rows.append(R.kv("Hyperspace jumps", _fmt(expl["Total_Hyperspace_Jumps"])))
    if expl.get("Total_Hyperspace_Distance"):
        rows.append(R.kv("Hyperspace distance", _fmt_distance(expl["Total_Hyperspace_Distance"])))
    if expl.get("Greatest_Distance_From_Start"):
        rows.append(R.kv("Furthest from start", _fmt_distance(expl["Greatest_Distance_From_Start"])))
    rows += sol_rows(core)
    if fc.get("FLEETCARRIER_TOTAL_JUMPS"):
        rows.append(R.kv("Fleet carrier jumps", _fmt(fc["FLEETCARRIER_TOTAL_JUMPS"])))
    if fc.get("FLEETCARRIER_DISTANCE_TRAVELLED"):
        rows.append(R.kv("Fleet carrier distance", _fmt_distance(fc["FLEETCARRIER_DISTANCE_TRAVELLED"])))
    if expl.get("OnFoot_Distance_Travelled"):
        rows.append(R.kv("Distance on foot", f"{expl['OnFoot_Distance_Travelled'] / 1000:,.1f} km"))
    rows.append(R.hdr("Records"))
    if trd.get("Highest_Single_Transaction"):
        rows.append(R.kv("Highest single transaction", _fmt_credits(trd["Highest_Single_Transaction"])))
    best = detail.get("mining", {}).get("best_sale")
    if best:
        rows.append(R.kv(f"Best mined sale ({best[2]:,} t {best[1]})", _fmt_credits(best[0])))
    by_sys = detail.get("ship_combat", {}).get("by_system", {})
    if by_sys:
        name, (kills, _cr) = next(iter(by_sys.items()))
        rows.append(R.kv(f"Most bounty kills in one system ({name})", _fmt(kills)))
    if expl.get("Highest_Payout"):
        rows.append(R.kv("Highest exploration payout", _fmt_credits(expl["Highest_Payout"])))
    if expl.get("First_Footfalls"):
        rows.append(R.kv("First footfalls", _fmt(expl["First_Footfalls"])))
    if exo.get("First_Logged"):
        rows.append(R.kv("First logged species", _fmt(exo["First_Logged"])))
    codex = sum(detail.get("explore", {}).get("codex", {}).values())
    if codex:
        rows.append(R.kv("Codex entries", _fmt(codex)))
    return rows


# ── Ship combat ───────────────────────────────────────────────────────────

def _combat(core, stats, detail, finance) -> list:
    cmb = stats.get("Combat", {})
    sc = detail.get("ship_combat", {})
    n = detail.get("counts", {})
    by_sys = sc.get("by_system", {})
    kills = sum(v[0] for v in by_sys.values())
    issued = sum(v[1] for v in by_sys.values())
    bonds = sc.get("bonds_by_system", {})
    redeemed = (finance.get("vouchers") or {}).get("bounty_redeemed")
    rows: list = [R.tiles([
        (_n(kills), "Bounty kills"),
        (_fmt_credits(issued), "Bounties issued"),
        (_fmt_credits(redeemed), "Bounty vouchers redeemed"),
        (f"{_n(sum(v[0] for v in bonds.values()))} · "
         f"{_fmt_credits(sum(v[1] for v in bonds.values()))}", "Combat bond kills"),
        (f"{_n(n.get('ships_lost'))} · {_n(n.get('fighters_lost'))}", "Ships · fighters lost"),
    ])]
    if not kills and not bonds:
        rows.append(R.text("No ship kills logged", "dim"))
    rows += _table("Bounty kills by system", "System", ("Kills", "Bounties"),
                   [(k, [_fmt(v[0]), _fmt_credits(v[1])], v[0]) for k, v in by_sys.items()], 10)
    rows += _table("Bounty kills by ship type", "Ship", ("Kills", "Bounties", "Average"),
                   [(k, [_fmt(v[0]), _fmt_credits(v[1]),
                         _fmt_credits(v[1] / v[0] if v[0] else 0)], v[0])
                    for k, v in sc.get("by_type", {}).items()], 15, beside=True)
    rows += _table("Victim factions", "Faction", ("Kills",),
                   [(k, [_fmt(v)], v) for k, v in sc.get("by_faction", {}).items()], 10)
    from core import interdictions as I
    rows += I.rows(n.get("interdictions") or I.blank())
    rows += _table("Combat bonds by system", "System", ("Bonds", "Value"),
                   [(k, [_fmt(v[0]), _fmt_credits(v[1])], v[1]) for k, v in bonds.items()], 10)
    rows += _table("Combat bonds by awarding faction", "Faction", ("Bonds", "Value"),
                   [(k, [_fmt(v[0]), _fmt_credits(v[1])], v[1])
                    for k, v in sc.get("bonds_by_faction", {}).items()], 10, beside=True)
    if cmb:
        rows.append(R.hdr("Frontier's figures"))
        rows += [R.kv(k, v) for k, v in (
            ("Bounties claimed", _fmt(cmb.get("Bounties_Claimed"))),
            ("Bounty hunting profit", _fmt_credits(cmb.get("Bounty_Hunting_Profit"))),
            ("Combat bonds", f"{_fmt(cmb.get('Combat_Bonds'))}  "
                             f"{_fmt_credits(cmb.get('Combat_Bond_Profits'))}"),
            ("Assassinations", f"{_fmt(cmb.get('Assassinations'))}  "
                               f"{_fmt_credits(cmb.get('Assassination_Profits'))}"),
            ("Conflict zones fought", _n(cmb.get("ConflictZone_Total"))),
            ("Conflict zones won", _n(cmb.get("ConflictZone_Total_Wins"))))]
    return rows


def _crime_page(core, stats, detail) -> list:
    """Lifetime crime: Frontier's Crime and Smuggling figures, then the
    crimes the journals record, in a ship and on foot.

    Frontier's Total_Murders, and its citizens, guards and Omnipol murdered,
    count every person killed on foot, a wanted one or one in an anarchy
    system as well: they are shown as people killed. A murder is a
    CommitCrime murder, which the game writes only when a jurisdiction records
    the crime; a wanted person killed is a Bounty."""
    c, smg = stats.get("Crime", {}), stats.get("Smuggling", {})
    sc, g = detail.get("ship_combat", {}), detail.get("ground", {})
    n = detail.get("counts", {})

    def murders(crimes: dict) -> int:
        return sum(int(v or 0) for k, v in (crimes or {}).items() if "murder" in str(k).lower())

    ship_m, foot_m = murders(sc.get("crimes")), murders(g.get("crimes"))
    rows: list = [R.tiles([
        (_n(c.get("Notoriety")), "Notoriety"),
        (f"{_n(c.get('Bounties_Received'))} · {_fmt_credits(c.get('Total_Bounties'))}", "Bounties received"),
        (f"{_n(c.get('Fines'))} · {_fmt_credits(c.get('Total_Fines'))}", "Fines"),
        (_n(c.get("Total_Murders")), "People killed on foot"),
        (_n(ship_m + foot_m), "Murders recorded"),
    ])]
    rows.append(R.hdr("Recorded in the journals"))
    rows += [R.kv("Murders on foot", _n(foot_m)),
             R.kv("Murders in a ship", _n(ship_m)),
             R.kv("Wanted people killed on foot, for a bounty", _n((n.get("foot_kills") or [0])[0]))]
    if c:
        rows.append(R.hdr("Frontier's figures"))
        rows += [R.kv(k, v) for k, v in (
            ("Highest bounty", _fmt_credits(c.get("Highest_Bounty"))),
            ("Citizens killed", _n(c.get("Citizens_Murdered"))),
            ("Guards killed", _n(c.get("Guards_Murdered"))),
            ("Omnipol killed", _n(c.get("Omnipol_Murdered"))),
            ("Items stolen", _n(c.get("Total_Stolen"))),
            ("Goods stolen", _n(c.get("Goods_Stolen"))),
            ("Data stolen", _n(c.get("Data_Stolen"))),
            ("Samples stolen", _n(c.get("Sample_Stolen"))),
            ("Profiles cloned", _n(c.get("Profiles_Cloned"))),
            ("Malware uploaded", _n(c.get("Malware_Uploaded"))),
            ("Production sabotaged", _n(c.get("Production_Sabotage"))),
            ("Production stolen", _n(c.get("Production_Theft"))),
            ("Settlements shut down", _n(c.get("Settlements_State_Shutdown"))),
            ("Turrets destroyed", _n(c.get("Turrets_Destroyed"))),
            ("Turrets overloaded", _n(c.get("Turrets_Overloaded"))),
            ("Value stolen by a state change", _fmt_credits(c.get("Value_Stolen_StateChange"))),
        ) if v not in ("—", "0", "0 cr")]
    if smg:
        rows.append(R.hdr("Smuggling"))
        rows += [R.kv(k, v) for k, v in (
            ("Black markets traded with", _n(smg.get("Black_Markets_Traded_With"))),
            ("Black market profits", _fmt_credits(smg.get("Black_Markets_Profits"))),
            ("Goods smuggled", _n(smg.get("Resources_Smuggled"))),
            ("Average profit", _fmt_credits(smg.get("Average_Profit"))),
            ("Largest sale", _fmt_credits(smg.get("Highest_Single_Transaction"))))]
    rows += _table("Crimes recorded in a ship", "Crime", ("Count",),
                   [(_crime(k), [_fmt(v)], v) for k, v in sc.get("crimes", {}).items()])
    rows += _table("Crimes recorded on foot", "Crime", ("Count",),
                   [(_crime(k), [_fmt(v)], v) for k, v in g.get("crimes", {}).items()], beside=True)
    return rows


def _crime(kind: str) -> str:
    import re
    k = str(kind).replace("onFoot_", "").replace("_hulldamage", " (hull damage)")
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", k).capitalize()


# ── Ground & SRV ──────────────────────────────────────────────────────────

def _ground(core, stats, detail) -> list:
    cmb = stats.get("Combat", {})
    g = detail.get("ground", {})
    n = detail.get("counts", {})
    fk, fb = n.get("foot_kills") or [0, 0], n.get("foot_bonds") or [0, 0]
    srv = g.get("srv_kills", {})
    rows: list = [R.tiles([
        (f"{_n(fk[0])} · {_fmt_credits(fk[1])}", "Bounty kills on foot"),
        (f"{_n(fb[0])} · {_fmt_credits(fb[1])}", "Ground combat bonds"),
        (_n(sum(g.get("deaths", {}).values())), "Deaths on foot"),
        (_n(sum(v[0] for v in srv.values())), "Bounty kills from an SRV"),
        (_n(n.get("srv_lost")), "SRVs lost"),
    ])]
    rows += _table("Bounty kills on foot by type", "Type", ("Kills",),
                   [(k, [_fmt(v)], v) for k, v in g.get("by_npc", {}).items()])
    rows += _table("Bounty kills on foot by suit grade", "Suit grade", ("Kills",),
                   [(f"Grade {k}" if int(k) else "No suit grade given", [_fmt(v)], v)
                    for k, v in g.get("by_grade", {}).items()], beside=True)
    rows += _table("Deaths on foot", "Killed by", ("Deaths",),
                   [(k, [_fmt(v)], v) for k, v in g.get("deaths", {}).items()])
    rows += _table("Where deaths on foot happened", "System", ("Deaths",),
                   [(k, [_fmt(v)], v) for k, v in g.get("death_places", {}).items()], 10,
                   beside=True)
    rows += _table("Bounty kills on foot by system", "System", ("Kills",),
                   [(k, [_fmt(v)], v) for k, v in g.get("by_system", {}).items()], 10)
    dep = g.get("deployments", {})
    rows.append(R.hdr("On foot"))
    if dep:
        rows.append(R.kv("Disembarked on a surface", _n(dep.get("planet"))))
        rows.append(R.kv("Disembarked in a station", _n(dep.get("station"))))
    if cmb.get("OnFoot_Skimmers_Killed") or cmb.get("OnFoot_Scavs_Killed"):
        rows.append(R.kv("Skimmers killed (Frontier)", _n(cmb.get("OnFoot_Skimmers_Killed"))))
        rows.append(R.kv("Scavengers killed (Frontier)", _n(cmb.get("OnFoot_Scavs_Killed"))))
    if cmb.get("Settlement_Defended") or cmb.get("Settlement_Conquered"):
        rows.append(R.kv("Settlements defended (Frontier)", _n(cmb.get("Settlement_Defended"))))
        rows.append(R.kv("Settlements conquered (Frontier)", _n(cmb.get("Settlement_Conquered"))))
    rows += _table("SRV launches", "Vehicle", ("Launches",),
                   [(k, [_fmt(v)], v) for k, v in g.get("srv_launches", {}).items()])
    rows += _table("Bounty kills from an SRV", "Target", ("Kills", "Bounties"),
                   [(k, [_fmt(v[0]), _fmt_credits(v[1])], v[0]) for k, v in srv.items()],
                   beside=True)
    return rows


# ── Mining ────────────────────────────────────────────────────────────────

def _mining(core, stats, detail) -> list:
    mine = stats.get("Mining", {})
    m = detail.get("mining", {})
    refined, sold = m.get("refined", {}), m.get("sold", {})
    n = detail.get("counts", {})
    total = sum(refined.values())
    if not total and not mine:
        return [R.text("No mining activity logged", "dim")]
    st, sc = sum(v[0] for v in sold.values()), sum(v[1] for v in sold.values())
    best = m.get("best_sale")
    rows: list = [R.tiles([
        (f"{total:,} t", "Refined"),
        (f"{st:,} t · {_fmt_credits(sc)}", "Mined goods sold"),
        (_fmt_credits(mine.get("Mining_Profits")), "Mining profits (Frontier)"),
        (_n(n.get("prospected")), "Asteroids prospected"),
        (f"{_fmt_credits(best[0])} · {best[2]:,} t {best[1]}" if best else "—",
         "Best single sale"),
    ])]
    mats = []
    for k, t in refined.items():
        s_t, s_cr = sold.get(k) or [0, 0]
        mats.append((k, [f"{t:,}", f"{s_t:,}" if s_t else "—", _fmt_credits(s_cr) if s_cr else "—",
                         _fmt_credits(s_cr / s_t) if s_t else "—"], t))
    rows += _table("Refined, by material", "Material", ("Refined t", "Sold t", "Sold for", "Per t"),
                   mats, 20)
    rows += _table("What became of the tons refined", "Outcome", ("Tons", "Share"),
                   [(k, [f"{v:,}", _pct(v, total)], v) for k, v in m.get("outcomes", {}).items()])
    rows += _table("Top 10 systems by volume", "System", ("Refined t",),
                   [(k, [f"{v:,}"], v) for k, v in m.get("by_system", {}).items()], 10)
    rows += _table("Ship or Rhino", "Vessel", ("Refined t",),
                   [(k, [f"{v:,}"], v) for k, v in m.get("by_vessel", {}).items()], beside=True)
    rows += _table("Motherlodes found", "Material", ("Found",),
                   [(k, [_fmt(v)], v) for k, v in m.get("motherlodes", {}).items()])
    rows += _table("Limpets launched", "Limpet", ("Launched",),
                   [(k, [_fmt(v)], v) for k, v in m.get("limpets", {}).items()], beside=True)
    return rows


# ── Explore & Exobio ──────────────────────────────────────────────────────

def _explore_page(core, stats, detail, carto, career, exobio) -> list:
    expl, exo = stats.get("Exploration", {}), stats.get("Exobiology", {})
    e, b = detail.get("explore", {}), detail.get("exobio", {})
    fss = career.get("fss_scanned") or expl.get("Planets_Scanned_To_Level_2")
    dss = career.get("dss_mapped") or expl.get("Planets_Scanned_To_Level_3")
    rows: list = [R.tiles([
        (_fmt(expl.get("Systems_Visited")), "Systems visited"),
        (f"{_fmt(fss)} · {_fmt(dss)}", "Bodies scanned · mapped"),
        (_fmt(career.get("first_discoveries")), "First discoveries"),
        (_fmt_credits(expl.get("Exploration_Profits") or carto.get("sold_total")),
         "Exploration profits"),
        (_fmt_credits(exo.get("Organic_Data_Profits") or exobio.get("sold_total")),
         "Exobiology profits"),
    ])]
    rows.append(R.hdr("Exploration"))
    rows += _explore(core, expl, carto, career)
    if carto.get("bonus_total"):
        rows.append(R.kv("Cartography bonuses", _fmt_credits(carto["bonus_total"])))
    rows += _table("Jumps and distance by ship", "Ship", ("Jumps", "Distance"),
                   [(k, [_fmt(v[0]), _fmt_distance(v[1])], v[1]) for k, v in e.get("jumps", {}).items()],
                   12)
    rows += _table("Stars jumped to", "Class", ("Arrivals",),
                   [(STAR_CLASS.get(k, k), [_fmt(v)], v) for k, v in e.get("stars", {}).items()], 15,
                   beside=True)
    rows += _table("Bodies scanned, by class", "Class", ("Scanned", "First discovered"),
                   [(k, [_n(v[0]), _n(v[1])], v[0]) for k, v in e.get("bodies", {}).items()])
    rows += _table("Codex entries", "Category", ("Entries",),
                   [(k, [_fmt(v)], v) for k, v in e.get("codex", {}).items()])
    rows.append(R.hdr("Exobiology"))
    rows += [
        R.kv("Samples analysed", _fmt(exo.get("Organic_Data") or exobio.get("sample_count"))),
        R.kv("Species encountered", _fmt(exo.get("Organic_Species_Encountered"))),
        R.kv("Genera encountered", _fmt(exo.get("Organic_Genus_Encountered"))),
        R.kv("First logged", f"{_fmt(exo.get('First_Logged'))}  "
                             f"{_fmt_credits(exo.get('First_Logged_Profits'))}"),
    ]
    rows += _table("Systems sampled", "System", ("Analysed",),
                   [(k, [_fmt(v)], v) for k, v in b.get("systems", {}).items()], 10, beside=True)
    rows += _table("Species by value sold", "Species", ("Sold for",),
                   [(k, [_fmt_credits(v)], v) for k, v in b.get("value", {}).items()], 15)
    rows += _table("Genus analysed", "Genus", ("Analysed",),
                   [(k, [_fmt(v)], v) for k, v in b.get("genus", {}).items()], beside=True)
    return rows


# ── Trade & Credits ───────────────────────────────────────────────────────

def _trade_page(core, stats, detail, finance, carrier, state) -> list:
    t = detail.get("trade", {})
    trd, fc = stats.get("Trading", {}), stats.get("FLEETCARRIER", {})
    ms = finance.get("market_sell", {})
    rows: list = [R.tiles([
        (_fmt_credits(max(trd.get("Market_Profits", 0), ms.get("profit", 0))), "Market profit"),
        (_fmt(trd.get("Markets_Traded_With")), "Markets traded with"),
        (f"{max(trd.get('Resources_Traded', 0), ms.get('count', 0)):,} t", "Tons sold"),
        (_fmt_credits(trd.get("Highest_Single_Transaction")), "Largest transaction"),
        (_fmt_credits(fc.get("FLEETCARRIER_TRADEPROFIT_TOTAL")), "Carrier trade profit"),
    ])]
    rows.append(R.hdr("Trade"))
    rows += _trade(core, trd, stats.get("Smuggling", {}), finance)
    rows += _table("Trade profit by commodity", "Commodity", ("Sold t", "Revenue", "Profit"),
                   [(k, [f"{v[0]:,}", _fmt_credits(v[1]), _fmt_credits(v[2])], v[2])
                    for k, v in t.get("by_commodity", {}).items() if v[2] > 0], 15)
    rows += _table("Trade profit by market", "Market", ("Profit",),
                   [(k, [_fmt_credits(v)], v) for k, v in t.get("by_station", {}).items() if v > 0],
                   10, beside=True)
    return rows + _credits(core, finance, carrier, state)


# ── Missions & On foot ────────────────────────────────────────────────────

def _missions(core, stats, detail, income) -> list:
    m, f, eng = detail.get("missions", {}), detail.get("on_foot", {}), detail.get("engineering", {})
    by_type = m.get("by_type", {})
    expl = stats.get("Exploration", {})
    crafts = eng.get("crafts", {})
    rows: list = [R.tiles([
        (_n(sum(v[0] for v in by_type.values())), "Missions completed"),
        (_n(sum(v[1] for v in by_type.values())), "Failed"),
        (_n(sum(v[2] for v in by_type.values())), "Abandoned"),
        (_fmt_credits(income.get("missions")), "Mission rewards"),
        (_n(sum(crafts.values())), "Engineering rolls"),
    ])]
    rows += _table("Missions by type", "Type", ("Done", "Failed", "Abandoned"),
                   [(k, [_n(v[0]), _n(v[1]), _n(v[2])], v[0]) for k, v in by_type.items()])
    rows += _table("Mission factions", "Faction", ("Completed",),
                   [(k, [_fmt(v)], v) for k, v in m.get("factions", {}).items()], 10)
    rows += _table("Search and rescue", "Item", ("Handed in",),
                   [(k, [_fmt(v)], v) for k, v in m.get("sar", {}).items()])
    settle = list(f.get("settlements", {}).items())
    if settle or expl.get("Settlements_Visited"):
        rows += _table("Settlements approached", "Settlement", ("Times",),
                       [(k, [_fmt(v)], v) for k, v in settle], 10)
    rows += _table("Items collected on foot", "Item", ("Count",),
                   [(k, [_fmt(v)], v) for k, v in f.get("materials", {}).items()], 10, beside=True)
    rows += _table("Suits equipped", "Suit", ("Times",),
                   [(k, [_fmt(v)], v) for k, v in f.get("suits", {}).items()])
    rows += _table("Blueprints rolled", "Blueprint", ("Rolls",),
                   [(k.replace("_", " "), [_fmt(v)], v) for k, v in crafts.items()], 10)
    rows += _table("Synthesis", "Recipe", ("Times",),
                   [(k, [_fmt(v)], v) for k, v in eng.get("synthesis", {}).items()], 10, beside=True)
    return rows


# ── PowerPlay ─────────────────────────────────────────────────────────────

def _pplay(core, pp, detail) -> list:
    """Every merit of the career, by power, the current power first; each
    power's merits by what earned them beside where."""
    from core import weekly
    state = core.state
    powers = detail.get("powerplay", {}) or {}
    current = getattr(state, "pp_power", None) or pp.get("power") or ""
    if not powers and not current:
        return [R.text("Not pledged to a power", "dim")]
    cm = getattr(state, "pp_cycle", None)
    rows: list = [R.tiles([
        (_n(sum(p["merits"] for p in powers.values())), "Merits, all powers"),
        (_n(len(powers)), "Powers pledged to"),
        (current or "—", "Pledged now"),
        (_n(cm.cycle() if cm is not None else 0) if current else "—", "Merits this cycle"),
        (weekly.until_reset() if current else "—", "Cycle resets"),
    ])]
    if current:
        since = _fmt_pledged(pp.get("pledged_since"))
        rank = getattr(state, "pp_rank", None)
        if since or rank is not None:
            rows.append(R.hdr("Pledge"))
            if since:
                rows.append(R.kv("Pledged since", since))
            if rank is not None:
                rows.append(R.kv("Rank", str(rank)))
    order = sorted(powers, key=lambda p: (p != current, -powers[p]["merits"]))
    for power in order:
        p = powers[power]
        total = p["merits"]
        rows.append(R.hdr(f"{power} · current" if power == current else power))
        rows.append(R.kv("Merits", _fmt(total)))
        if p.get("rank"):
            rows.append(R.kv("Highest rank", str(p["rank"])))
        if p.get("first"):
            rows.append(R.kv("Merits earned", f"{p['first'][:10]} – {p['last'][:10]}"))
        rows += _table(f"{power}: merits by activity", "Activity", ("Merits", "Share"),
                       [(k, [_fmt(v), _pct(v, total)], v) for k, v in p["activity"].items()])
        rows += _table(f"{power}: merits by system", "System", ("Merits",),
                       [(k, [_fmt(v)], v) for k, v in p["systems"].items()], 5, beside=True)
    return rows


def _session(core) -> list:
    """This session's running totals, at session scope."""
    try:
        sections = session_sections(core)
    except Exception:
        sections = []
    return _sections_rows(sections) or [R.text("No session activity yet", "dim")]


def all_tabs(core) -> list[Tab]:
    """Every lifetime tab, drawn or not, rows in order."""
    out = {"session": _session(core)}
    hist = (getattr(core, "_plugins", None) or {}).get("journal_history")
    state = getattr(core, "state", None)
    if hist is None or not hist.scan_done.is_set():
        wait = [R.text("Lifetime scan in progress…", "dim")]
        for _t, key in ALL_TABS:
            out.setdefault(key, list(wait))
    else:
        r = hist.results
        stats, detail = r.get("statistics", {}), r.get("detail", {}) or {}
        career, finance = r.get("career", {}), r.get("finance", {})
        carto, exobio = r.get("cartography", {}), r.get("exobiology", {})
        carrier, pp = r.get("carrier", {}), r.get("powerplay", {})
        pages = (
            ("summary", _summary, (core, stats, detail)),
            ("combat", _combat, (core, stats, detail, finance)),
            ("ground", _ground, (core, stats, detail)),
            ("crime", _crime_page, (core, stats, detail)),
            ("mining", _mining, (core, stats, detail)),
            ("explore", _explore_page, (core, stats, detail, carto, career, exobio)),
            ("trade", _trade_page, (core, stats, detail, finance, carrier, state)),
            ("missions", _missions, (core, stats, detail, r.get("income", {}))),
            ("carrier", _carrier, (core, carrier, stats.get("FLEETCARRIER", {}), state,
                                   r.get("squadron_carrier", {}))),
            ("powerplay", _pplay, (core, pp, detail)),
        )
        for key, fn, args in pages:
            try:
                out[key] = fn(*args)
            except Exception as exc:          # one page's fault leaves the rest
                out[key] = [R.text(f"Could not draw this page: {exc}", "health-warn")]
    return [Tab(key, title, out.get(key) or [R.text("—", "dim")]) for title, key in ALL_TABS]


def tabs(core) -> list[Tab]:
    """The tabs drawn: Session, and Career with its pages."""
    by_id = {t.id: t for t in all_tabs(core)}
    pages = [Tab(key, title, by_id[key].rows) for title, key in CAREER_PAGES if key in by_id]
    return [Tab("session", "Session", by_id["session"].rows),
            Tab("career", "Career", [], pages=pages)]


def carrier_log(core) -> Tab | None:
    """The carriers' lifetime figures, once the history scan has them."""
    hist = (getattr(core, "_plugins", None) or {}).get("journal_history")
    if hist is None or not hist.scan_done.is_set():
        return None
    r = hist.results
    fc_stat = r.get("statistics", {}).get("FLEETCARRIER", {})
    carrier, squad = r.get("carrier", {}), r.get("squadron_carrier", {})
    if not (carrier.get("stats") or fc_stat or (squad or {}).get("stats")):
        return None
    return Tab("carrier-log", "Carrier Log",
               _carrier(core, carrier, fc_stat, getattr(core, "state", None), squad))

"""core/windows/ship.py — the Ship window: the vessel's name, then Stats
(condition and pips, fuel, mass, jump range: what the game reports, and the
jump range worked out from it), Modules (each module's health, and each
engineered one's blueprint, grade and experimental effect on the line under
it) and Cargo.

The materials are in the Engineering window's Materials tab
(core/windows/engineering.py): they travel with every ship, not this one.
"""
from __future__ import annotations

import re

from core.windows import R, Tab, health_cls


def fmt_health(fraction: float) -> str:
    """A 0.0–1.0 health fraction. Wear accumulates slowly, so one decimal is
    kept below full health: 99.2% and 98.6% must not both read 99%."""
    pct = max(0.0, min(1.0, fraction)) * 100
    if pct >= 99.95:
        return "100%"
    return f"{pct:.1f}%"


def header(core) -> str:
    """Ship name, ident and type, on one line."""
    s = core.state
    parts = [p for p in ((getattr(s, "ship_name", "") or "").upper(),
                         (getattr(s, "ship_ident", "") or "").upper(),
                         (getattr(s, "pilot_ship", "") or "").upper()) if p]
    return " - ".join(parts) or "SHIP"


def srv_deployed(state) -> bool:
    return bool(getattr(state, "srv_type", "")
                or str(getattr(state, "vessel_mode", "")).lower() == "srv")


def price_source(core) -> tuple[str, str]:
    """(the market the manifest is priced at, the target market line)."""
    from core.ui_helpers import cargo_price_context
    s = core.state
    tgt = getattr(s, "cargo_target_market_name", "") or ""
    return (cargo_price_context(s)["source_label"],
            f"→ {tgt}" if tgt else "No target set")


def _hold(rows: list, items: dict, ctx: dict, illegal: set | None = None) -> int:
    from core.ui_helpers import cargo_manifest
    freight, limpets = cargo_manifest(items, ctx)
    total = 0
    illegal = illegal or set()
    for item in freight:
        line = item["price"] * item["count"]
        total += line
        name = ("⚠ " if item["stolen"] else "") + item["name"]
        warn = item["stolen"] or item.get("key") in illegal
        rows.append(_cells(name, item["count"], item["price"], line, "val health-warn" if warn else "val"))
    if limpets:
        rows.append(R.kv("", ""))
    for item in limpets:
        line = item["price"] * item["count"]
        total += line
        rows.append(_cells(item["name"], item["count"], item["price"], line))
    return total


def _cells(name, count, price, line, classes: str = "val"):
    from core.ui_helpers import fmt_cargo_cr
    return R.cells(name, [f"{count} t", fmt_cargo_cr(price), fmt_cargo_cr(line)], classes)


def _bm_place(p: dict) -> tuple[str, str]:
    """(value, the line under it) for one black market."""
    from components.finder import _age_days
    under = [p["system"]]
    if p.get("ls") is not None:
        under.append(f"{int(round(float(p['ls']))):,} ls")
    if p.get("large_pad") is False:
        under.append("no large pad")
    age = _age_days(p.get("updated"))
    if age is not None:
        under.append(f"seen {age:.0f} d ago" if age >= 1 else "seen today")
    where = "here" if p["ly"] < 0.05 else f"{p['ly']:.1f} ly"
    return f"{where} · {p['station']}", " · ".join(under)


def black_market_rows(core) -> list:
    """The Black market section: what aboard needs one, and the nearest two."""
    bm = getattr(core, "_plugins", {}).get("black_market")
    goods = bm.flagged() if bm is not None else []
    if not goods:
        return []
    rows: list = [R.kv("", ""), R.hdr("Black market")]
    stolen = [g["name"] for g in goods if g["stolen"]]
    illegal = [g["name"] for g in goods if g["illegal"] and not g["stolen"]]
    if stolen:
        rows.append(R.note("Stolen: " + ", ".join(stolen)))
    if illegal:
        rows.append(R.note("Illegal elsewhere: " + ", ".join(illegal)))
    res = bm.result or {}
    if res.get("pending") or not res:
        rows.append(R.note("Looking up black markets…"))
        return rows
    if res.get("error"):
        rows.append(R.note(res["error"]))
    for label, key in (("Nearest", "nearest"), ("Nearest in Boom", "boom")):
        p = res.get(key)
        if p:
            value, under = _bm_place(p)
            rows += [R.kv(label, value), R.note(under, indent="  ")]
        elif not res.get("error"):
            why = ("none in the nearest Spansh lists" if key == "nearest" or res.get("state_known")
                   else "Spansh did not report faction states")
            rows.append(R.kv(label, "—"))
            rows.append(R.note(why, indent="  "))
    if res.get("system"):
        rows.append(R.note(f"Looked up from {res['system']}, from what Spansh has on record."))
    return rows


def _table():
    from core.ui_helpers import _CARGO_PRICE_W, _CARGO_QTY_W, _CARGO_VALUE_W
    return R.table("Commodity", (("Tons", _CARGO_QTY_W), ("Price", _CARGO_PRICE_W),
                                 ("Value", _CARGO_VALUE_W)))


def cargo(core) -> Tab:
    """The hold, cheapest per ton first so the jettison candidate leads,
    limpets last; and the SRV's while one is out."""
    from core.ui_helpers import cargo_price_context, fmt_cargo_cr, srv_tonnage
    from data.ships import srv_cargo_capacity
    s = core.state
    items = getattr(s, "cargo_items", {}) or {}
    cap = getattr(s, "cargo_capacity", 0) or 0
    used = sum(int(i.get("count", 0) or 0) for i in items.values())
    ctx = cargo_price_context(s)
    cap_str = f"{used}/{cap} t" if cap else (f"{used} t" if used else "—")

    illegal = set()
    bm = getattr(core, "_plugins", {}).get("black_market")
    if bm is not None:
        illegal = bm._illegal_elsewhere()
    rows: list = [R.hdr("Ship"), _table(), R.rule()]
    total = _hold(rows, items, ctx, illegal)
    rows.append(R.kv("", ""))
    rows.append(R.rule())
    rows.append(R.cells("Totals", [cap_str, "", fmt_cargo_cr(total)]))

    if srv_deployed(s):
        srv_items = getattr(s, "srv_cargo_items", None) or {}
        srv_used = int(getattr(s, "srv_cargo_count", 0) or 0)
        rows += [R.kv("", ""), R.hdr("SRV"), _table(), R.rule()]
        srv_total = _hold(rows, srv_items, ctx, illegal)
        tonnage = srv_tonnage(srv_used, srv_cargo_capacity(getattr(s, "srv_type", "")))
        if srv_items:
            rows.append(R.cells("Totals", [tonnage, "", fmt_cargo_cr(srv_total)]))
        else:
            # Count-only cargo event: tonnage is known, contents are not.
            rows.append(R.cells("Carrying", [tonnage, "", fmt_cargo_cr(0)]))
    rows += black_market_rows(core)
    return Tab("cargo", "Cargo", rows)


def modules(core) -> Tab:
    s = core.state
    plugin = (getattr(core, "_plugins", None) or {}).get("ship_health")
    if plugin is not None:
        mods = plugin.modules_sorted()
    else:
        mods = sorted(list(getattr(s, "ship_modules", []) or []),
                      key=lambda m: (int(m.get("priority", 0) or 0),
                                     float(m.get("health", 1.0) or 0.0),
                                     m.get("name_display", "")))
    damaged = sum(1 for m in mods if float(m.get("health", 1.0) or 0.0) < 1.0)
    if damaged:
        heading = f"{damaged} of {len(mods)} damaged"
    elif mods:
        heading = f"All {len(mods)} nominal"
    else:
        heading = ""
    if not mods:
        return Tab("modules", "Modules",
                   [R.text("No loadout data yet — dock or jump to populate.", "dim")])
    rows = []
    for m in mods:
        health = float(m.get("health", 1.0) or 0.0)
        prio = f"{int(m.get('priority', 0) or 0) + 1}  "
        name = str(m.get("name_display") or m.get("slot") or "—")
        key = prio + name
        if not m.get("on", True):
            key += " (off)"
        cls = f"val {health_cls(int(health * 100))}" if health < 1.0 else "val dim"
        rows.append(R.kv(key, fmt_health(health), cls))
        eng = engineering_line(m.get("engineering"))
        if eng:
            rows.append(R.note(eng, prio + rating_prefix(name)))
    return Tab("modules", "Modules", rows, heading=heading.upper())


_RATING = re.compile(r"^\d[A-I] ")


def rating_prefix(name: str) -> str:
    """The class and rating that open a module's name ("8A "), which the
    engineering line under it is set in past, so its grade sits under the
    module's own name."""
    m = _RATING.match(name or "")
    return m.group(0) if m else ""


def engineering_line(eng: dict | None) -> str:
    """"G5 Increased Range (Mass Manager)": the grade and blueprint, and the
    experimental effect, of an engineered module; "" for one that is not."""
    from data.engineering import normalise_eng_name
    eng = eng or {}
    bp = str(eng.get("BlueprintName") or "")
    fx = str(eng.get("ExperimentalEffect_Localised") or "") or \
        (normalise_eng_name(str(eng.get("ExperimentalEffect") or ""))
         if eng.get("ExperimentalEffect") else "")
    if not bp and not fx:
        return ""
    text = f"G{int(eng.get('Level') or 0)} {normalise_eng_name(bp)}" if bp else ""
    if fx:
        text = f"{text} ({fx})" if text else fx
    return text


def tabs(core) -> list[Tab]:
    return [stats(core), modules(core), cargo(core)]


# ── Stats: what the game reports, and what follows from it exactly ───────────

def ly(v) -> str:
    return "—" if v is None else f"{v:,.2f} ly"


def tons(v, digits: int = 1) -> str:
    return "—" if v is None else f"{v:,.{digits}f} t"


def pips_text(pips) -> str:
    """"SYS 2 · ENG 4 · WEP 0" from Status.json's half pips."""
    if not pips or len(pips) != 3:
        return "—"
    half = lambda n: f"{n // 2}" + ("½" if n % 2 else "")
    return " · ".join(f"{k} {half(int(n))}" for k, n in zip(("SYS", "ENG", "WEP"), pips))


def shields(s) -> tuple[str, str]:
    """(value, classes): Up, Recharging or Down, coloured."""
    up = getattr(s, "ship_shields", None)
    if up is None:
        return "—", "val dim"
    if up:
        return "Up", "val health-good"
    if getattr(s, "ship_shields_recharging", False):
        return "Recharging", "val health-warn"
    return "Down", "val health-crit"


def hull(s) -> tuple[str, str]:
    """(value, classes): to a tenth below full, from the exact fraction when
    the game gave one."""
    exact = getattr(s, "ship_hull_exact", None)
    if exact is not None:
        return fmt_health(exact), f"val {health_cls(int(exact * 100))}"
    pct = getattr(s, "ship_hull", None)
    if pct is None:
        return "—", "val dim"
    return f"{pct}%", f"val {health_cls(pct)}"


def fuel_left(s) -> tuple[str, str] | None:
    """(the share of the main tank and roughly how long it lasts at the
    current burn, classes); None with no tank known."""
    from core.state import FUEL_CRIT_THRESHOLD, FUEL_WARN_THRESHOLD
    current = getattr(s, "fuel_current", None)
    tank = getattr(s, "fuel_tank_size", None)
    if current is None or not tank or tank <= 0:
        return None
    text = f"{current / tank * 100:.0f}%"
    burn = getattr(s, "fuel_burn_rate", None)
    if burn and burn > 0:
        secs = (current / burn) * 3600
        hours, mins = int(secs // 3600), int((secs % 3600) // 60)
        text += f"  (~{hours}h {mins}m)" if hours else f"  (~{mins}m)"
    if current < tank * FUEL_CRIT_THRESHOLD:
        return text, "val health-crit"
    if current < tank * FUEL_WARN_THRESHOLD:
        return text, "val health-warn"
    return text, "val health-good"


def stats(core) -> Tab:
    """The current ship's figures: from the Loadout and Status.json, and the
    jump range worked out from them with the drive's own formula."""
    from core import route_view as RV
    from core.windows import cr
    s = core.state
    drive = getattr(s, "ship_drive", None)
    if drive is None and getattr(s, "ship_max_jump_range", None) is None:
        return Tab("stats", "Stats",
                   [R.text("No loadout data yet — dock or jump to populate.", "dim")])
    fuel = getattr(s, "fuel_current", None)
    tank = getattr(s, "fuel_tank_size", None)
    reserve = getattr(drive, "reserve", None) if drive else None
    res = getattr(s, "fuel_reservoir", None)
    cargo = RV.cargo_tons(s)
    cap = getattr(s, "cargo_capacity", 0) or 0
    unladen = getattr(s, "ship_unladen_mass", None)
    rows = [R.hdr("Condition"),
            R.kv("Hull", *hull(s)),
            R.kv("Shields", *shields(s)),
            R.kv("Pips", pips_text(getattr(s, "ship_pips", None)))]
    rebuy = ((getattr(s, "assets_current_ship", None) or {}).get("rebuy"))
    if rebuy:
        rows.append(R.kv("Rebuy", cr(rebuy)))
    rows.append(R.hdr("Fuel"))
    left = fuel_left(s)
    if left:
        rows.append(R.kv("Left", *left))
    rows.append(R.kv("Main tank", f"{tons(fuel, 2)} / {tons(tank, 0)}" if fuel is not None and tank
                     else tons(tank, 0) if tank else "—"))
    if reserve:
        rows.append(R.kv("Reservoir", f"{tons(res, 2)} / {tons(reserve, 2)}" if res is not None
                         else tons(reserve, 2)))
    if drive is not None:
        rows.append(R.kv("Most per jump", tons(drive.max_fuel, 2)))
    rows.append(R.hdr("Mass"))
    rows.append(R.kv("Unladen", tons(unladen)))
    rows.append(R.kv("Cargo", f"{cargo:,.0f} / {cap:,} t" if cap else tons(cargo, 0)))
    if unladen is not None and fuel is not None:
        rows.append(R.kv("Total", tons(float(unladen) + fuel + (res or 0.0) + cargo)))
    rows += [R.hdr("Jump range"),
             R.kv("Now", ly(RV.jump_range(s))),
             R.kv("Full tank", ly(RV.plan_range(s))),
             R.kv("Unladen max", ly(getattr(s, "ship_max_jump_range", None)))]
    tj = RV.tank_jumps(s)
    if tj:
        rows.append(R.kv("On this tank", RV.tank_text(tj)))
    return Tab("stats", "Stats", rows)

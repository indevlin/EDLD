"""core/windows/commander.py — the Commander window: who the commander is (Info,
with their crew under it; Ranks, Wallet) and what they own (Ships, Modules,
Carrier, S. Carrier).

EDCARS splits the window: the identity tabs stay in Command, the fleet tabs go
to Fleet.
"""
from __future__ import annotations

from core.windows import R, Tab, cr as _credits, health_cls


def headers(core) -> tuple[str, str]:
    """The two lines over the tabs: the commander and what they are in, and
    the squadron."""
    s = core.state
    name = getattr(s, "pilot_name", "") or ""
    mode = getattr(s, "vessel_mode", "ship")
    if name:
        if mode == "on_foot":
            suit = (getattr(s, "suit_name", "") or "").upper() or "ON FOOT"
            detail = (getattr(s, "suit_loadout", "") or "").upper()
            hdr1 = f"CMDR {name} - {detail} ({suit})" if detail else f"CMDR {name} - {suit}"
        elif mode == "srv":
            hdr1 = f"CMDR {name} - {(getattr(s, 'srv_type', '') or '').upper() or 'SRV'}"
        else:
            hdr1 = f"CMDR {name}" + (" [IN FIGHTER]" if getattr(s, "cmdr_in_slf", False) else "")
    else:
        hdr1 = "COMMANDER"
    sq_rank = getattr(s, "pilot_squadron_rank", "") or ""
    sq_name = getattr(s, "pilot_squadron_name", "") or ""
    sq_tag = getattr(s, "pilot_squadron_tag", "") or ""
    hdr2 = ""
    if sq_name:
        hdr2 = (f"{sq_rank.upper()} - " if sq_rank else "") + sq_name.upper() + \
               (f" [{sq_tag.upper()}]" if sq_tag else "")
    return hdr1, hdr2


from core.ui_helpers import pp_rank_progress  # noqa: E402


def home_line(core) -> tuple[str, str]:
    """(Home System row value, "→ name")."""
    s = core.state
    cmdr = (getattr(core, "_plugins", None) or {}).get("commander")
    if not cmdr:
        return "—", ""
    home = cmdr.get_home_location()
    if not home:
        return "unknown", ""
    name = home["name"]
    system = home.get("system", name)
    is_stn = home.get("is_station", name != system and bool(system))
    display = f"{name}  ({system})" if is_stn and system and system != name else name
    dist = cmdr.home_distance_ly(getattr(s, "pilot_star_pos", None))
    if dist is not None:
        display += f"  |  {dist:,.0f} ly"
    return display, f"→ {name}"


def _home_row(core) -> tuple:
    """Home System; pressable (panel action "home") when search is available."""
    value = home_line(core)[0]
    plugins = getattr(core, "_plugins", None) or {}
    if plugins.get("spansh") is None or plugins.get("commander") is None:
        return R.kv("Home System", value)
    if value in ("unknown", "—"):
        value = "Set…"
    return R.kv("Home System", f"{value}  ›", "val", action="home")


def info(core) -> Tab:
    s = core.state
    body = "—"
    if getattr(s, "pilot_body", None):
        body = s.pilot_body
        if s.pilot_system and body.startswith(s.pilot_system):
            body = body[len(s.pilot_system):].lstrip()
        body = body or "—"
    pprank = "—"
    if getattr(s, "pp_rank", None):
        merits = getattr(s, "pp_merits_total", None)
        if merits is not None:
            frac = pp_rank_progress(s.pp_rank, merits)[0]
            pprank = f"Rank {s.pp_rank}  {int(frac * 100)}%"
        else:
            pprank = f"Rank {s.pp_rank}"
    rows = [R.rule(),
            R.kv("Mode", getattr(s, "pilot_mode", None) or "—"),
            _home_row(core),
            R.kv("Current System", getattr(s, "pilot_system", None) or "—"),
            R.kv("Location", body),
            R.rule(),
            R.kv("Power", getattr(s, "pp_power", None) or "—"),
            R.kv("PP Rank", pprank)]
    from core.windows import crew
    rows += [R.hdr("Crew / SLF")] + crew.rows(core)
    return Tab("info", "Info", rows)


def ranks(core) -> Tab:
    from core import ranks as RK
    rows = [R.kv(label, value) for label, value in RK.rows(core.state)]
    return Tab("ranks", "Ranks", rows or [R.text("No ranks yet — they come with the next login.", "dim")])


def _all_ships(s) -> list:
    current = getattr(s, "assets_current_ship", None)
    stored = list(getattr(s, "assets_stored_ships", []) or [])
    cid = (current or {}).get("ship_id")
    if cid:
        stored = [x for x in stored if x.get("ship_id") != cid]
    return [x for x in ([current] if current else []) + stored if x]


def wallet(core) -> Tab:
    from core.ui_helpers import normalise_carrier
    s = core.state
    bal = getattr(s, "assets_balance", None)
    ships_val = sum(x.get("value", 0) for x in _all_ships(s))
    mods_val = sum(m.get("value", 0) for m in getattr(s, "assets_stored_modules", []) or [])
    carrier = getattr(s, "assets_carrier", None)
    fc_mats = getattr(s, "assets_fc_materials", None) or []
    cargo_val = sum(m.get("price", 0) * m.get("stock", 0) for m in fc_mats)
    hull_val = normalise_carrier(carrier)["hull_value"] if carrier else 0
    h = {k: getattr(s, a, 0) or 0 for k, a in (
        ("bounties", "holdings_bounties"), ("bonds", "holdings_bonds"),
        ("trade", "holdings_trade"), ("carto", "holdings_cartography"),
        ("exobio", "holdings_exobiology"))}
    risk = sum(h.values())
    total_wealth = getattr(s, "assets_total_wealth", None)
    if total_wealth is not None:
        nw = int(total_wealth) + cargo_val + risk + hull_val
    else:
        nw = (bal or 0) + ships_val + mods_val + hull_val + cargo_val + risk
    rows = [R.hdr("Currencies"), R.kv("Credits", _credits(bal)),
            R.hdr("Fleet"), R.kv("Ships", _credits(ships_val)), R.kv("Modules", _credits(mods_val)),
            R.hdr("Fleet Carrier"),
            R.kv("Balance", _credits(carrier.get("balance")) if carrier and carrier.get("balance") else "—"),
            R.kv("Hull (decom.)", _credits(hull_val) if carrier else "—"),
            R.kv("Market listings", _credits(cargo_val) if carrier and cargo_val else "—"),
            R.hdr("Assets at Risk"),
            R.kv("Bounties", _credits(h["bounties"])), R.kv("Combat bonds", _credits(h["bonds"])),
            R.kv("Trade vouchers", _credits(h["trade"])),
            R.kv("Cartography (est.)", _credits(h["carto"])),
            R.kv("Exobiology (est.)", _credits(h["exobio"])),
            R.hdr("Net Worth"), R.kv("Total", _credits(nw) if nw else "—")]
    return Tab("wallet", "Wallet", rows)


def ship_title(ship: dict) -> str:
    """"SPECULATOR [M-SPEC] (Mandalay)": name and ident as the game shows
    them, the type after."""
    name = str(ship.get("name") or "").strip().upper()
    ident = str(ship.get("ident") or "").strip().upper()
    kind = str(ship.get("type_display") or ship.get("type") or "Unknown")
    head = " ".join(p for p in (name, f"[{ident}]" if ident else "") if p)
    return f"{head} ({kind})" if head else kind


def ship_where(ship: dict, current: bool) -> str:
    """Where a ship is: the current one says so rather than naming the
    commander's own location."""
    if current:
        return "Current ship"
    if ship.get("in_transit"):
        return "In transit"
    station = ship.get("station") or ""
    system = ship.get("system") or ""
    if system == "—":
        system = ""
    if station and system and station != system:
        return f"{station} ({system})"
    return system or station or "—"


def ship_fold(core, ship: dict, current: bool) -> list:
    """What a ship's fold holds: its figures, then its fitting."""
    from core.windows import ship as SW
    plugins = getattr(core, "_plugins", None) or {}
    assets = plugins.get("assets")
    sid = ship.get("ship_id")
    rows = []
    if current:
        rows += [r for r in SW.stats(core).rows if r[0] != "text"]
    else:
        st = assets.ship_stats(sid) if assets is not None and sid is not None else {}
        if st:
            rows.append(R.hdr("Stats"))
            if "max_jump" in st:
                rows.append(R.kv("Unladen max jump", SW.ly(st["max_jump"])))
            if "unladen" in st:
                rows.append(R.kv("Unladen mass", SW.tons(st["unladen"])))
            if "fuel" in st:
                fuel = SW.tons(st["fuel"], 0)
                if st.get("reserve"):
                    fuel += f" + {SW.tons(st['reserve'], 2)}"
                rows.append(R.kv("Fuel capacity", fuel))
            if "cargo" in st:
                rows.append(R.kv("Cargo capacity", f"{int(st['cargo']):,} t"))
            if "hull" in st:
                pct = round(float(st["hull"]) * 100)
                rows.append(R.kv("Hull", f"{pct}%",
                                 f"val {health_cls(pct)}" if pct < 100 else "val"))
            if "rebuy" in st:
                rows.append(R.kv("Rebuy", _credits(st["rebuy"])))
    value = ship.get("value")
    if value:
        rows.append(R.kv("Value", _credits(value)))
    if ship.get("hot"):
        rows.append(R.kv("Status", "Wanted", "val health-crit"))
    fitted = (assets.loadout_for(sid) if assets is not None and sid is not None else []) \
        or list(ship.get("loadout") or [])
    if fitted:
        rows.append(R.hdr("Fitting"))
        for m in fitted:
            name = str(m.get("name_display") or m.get("slot") or "—")
            rows.append(R.kv(name, ""))
            eng = SW.engineering_line(m.get("engineering"))
            if eng:
                rows.append(R.note(eng, SW.rating_prefix(name)))
    elif not rows:
        rows.append(R.text("Not flown since EDLD's journals begin: no fitting known.", "dim"))
    return rows


def ships(core) -> Tab:
    """One fold per ship, the current one first: name, ident and type, and
    where it is; open, its figures and its fitting."""
    rows = []
    for i, ship in enumerate(_all_ships(core.state)):
        current = bool(ship.get("current"))
        key = f"ship-{ship.get('ship_id', i)}"
        rows.append(R.fold(ship_title(ship), ship_where(ship, current), key,
                           "val highlight" if current else "val",
                           ident=str(ship.get("ident") or "")))
        rows += R.within(key, ship_fold(core, ship, current))
    return Tab("ships", "Ships", rows or [R.text("No ship data", "dim")])


def modules(core) -> Tab:
    mods = getattr(core.state, "assets_stored_modules", []) or []
    if not mods:
        return Tab("stored-modules", "Modules", [R.text("No stored modules", "dim")])
    by_system: dict[str, list] = {}
    for m in mods:
        by_system.setdefault(m.get("system") or "Unknown", []).append(m)
    rows = []
    for system in sorted(by_system):
        rows.append(R.hdr(system))
        for m in sorted(by_system[system], key=lambda x: x.get("name_display", "").lower()):
            name = m.get("name_display") or m.get("name_internal", "Unknown")
            eng = m.get("engineering", {}) or {}
            eng_tag = f"  G{eng.get('Level')}" if eng.get("BlueprintName") and eng.get("Level") else ""
            hot = "[red]⚠[/red] " if m.get("hot") else ""
            rows.append(R.kv(f"{hot}{name}{eng_tag}", _credits(m.get("value", 0))))
    return Tab("stored-modules", "Modules", rows)


def _carrier_rows(carrier, mats, hold, squadron) -> list:
    from core.ui_helpers import carrier_display_sections
    rows = []
    for title, entries in carrier_display_sections(carrier, mats, hold, squadron):
        rows.append(R.hdr(title))
        rows += [R.kv(label, value) for label, value in entries]
    return rows


def carrier(core) -> Tab | None:
    s = core.state
    if not getattr(s, "assets_carrier", None):
        return None
    return Tab("carrier", "Carrier", _carrier_rows(
        s.assets_carrier, getattr(s, "assets_fc_materials", None),
        getattr(s, "assets_carrier_hold", None), getattr(s, "pilot_squadron_name", "") or ""))


def squadron_carrier(core) -> Tab | None:
    s = core.state
    sq = getattr(s, "assets_squadron_carrier", None)
    if not sq:
        return None
    return Tab("squadron-carrier", "S. Carrier", _carrier_rows(
        sq, getattr(s, "assets_squadron_fc_materials", None),
        getattr(s, "assets_squadron_carrier_hold", None),
        getattr(s, "pilot_squadron_name", "") or ""))


def identity_tabs(core) -> list[Tab]:
    return [info(core), ranks(core), wallet(core)]


def armory(core) -> Tab:
    """Suits and weapons with their class and mods, and the loadouts that
    carry them."""
    from core import armory as A
    plug = (getattr(core, "_plugins", None) or {}).get("onfoot")
    if plug is None:
        return Tab("armory", "Armory", [R.text("On-foot engineering is off.", "dim")])
    with plug._lock:
        items = dict(plug.gear.items)
        loadouts = dict(plug.gear.loadouts)
        ready = plug._ready
    if not items:
        return Tab("armory", "Armory",
                   [R.text("Reading the journals…" if not ready else "No suits or weapons.",
                           "dim")])
    used: dict[str, list[str]] = {}
    for lo in loadouts.values():
        for key in [f"suit:{lo.get('suit')}", *lo.get("slots", {}).values()]:
            used.setdefault(key, []).append(lo.get("name") or "—")
    rows: list = []
    for kind, title in (("suit", "Suits"), ("weapon", "Weapons")):
        mine = sorted(((k, v) for k, v in items.items() if v["kind"] == kind),
                      key=lambda kv: (A.item_name(kv[1]), -kv[1]["cls"]))
        if not mine:
            continue
        rows.append(R.hdr(f"{title} · {len(mine)}"))
        rows.append(R.table(title[:-1], (("Class", 5),)))
        for key, it in mine:
            rows.append(R.cells(A.item_name(it), [f"G{it['cls']}"],
                                "val health-good" if it["cls"] >= 5 else "val"))
            name = A.item_name(it)
            if it["mods"]:
                rows.append(R.note(", ".join(sorted(A.mod_name(m) for m in it["mods"])), name))
            if used.get(key):
                rows.append(R.note("In " + ", ".join(sorted(set(used[key]))), name, "dim"))
    if loadouts:
        rows.append(R.hdr(f"Loadouts · {len(loadouts)}"))
        for lo in sorted(loadouts.values(), key=lambda lo: lo.get("name", "")):
            suit = items.get(f"suit:{lo.get('suit')}")
            rows.append(R.kv(lo.get("name") or "—",
                             f"{A.item_name(suit)} G{suit['cls']}" if suit else "—"))
            for slot, key in sorted(lo.get("slots", {}).items()):
                it = items.get(key)
                if it:
                    rows.append(R.note(f"{A.item_name(it)} G{it['cls']}", lo.get("name") or "—"))
    return Tab("armory", "Armory", rows)


#: On-foot consumables, by the locker's names: (group, name).
CONSUMABLES = {
    "healthpack": ("Healing", "Medkit"),
    "energycell": ("Healing", "Energy Cell"),
    "amm_grenade_frag": ("Grenades", "Frag Grenade"),
    "amm_grenade_emp": ("Grenades", "Shield Disruptor"),
    "amm_grenade_shield": ("Grenades", "Shield Projector"),
    "bypass": ("Tools", "E-Breach"),
}
CONSUMABLE_GROUPS = ("Healing", "Grenades", "Tools", "Other")


def consumables(core) -> Tab:
    """On-foot consumables: what is in the ship locker and in the backpack,
    by kind. They are bought at Pioneer Supplies and carried from the locker."""
    s = core.state
    locker = (getattr(s, "engineering_locker", None) or {}).get("consumables") or {}
    pack = {str(r.get("name", "")).lower(): r
            for r in (getattr(s, "engineering_backpack", None) or {}).get("consumables") or []}
    keys = set(locker) | set(pack) | set(CONSUMABLES)
    rows: list = []
    by: dict[str, list] = {}
    for k in keys:
        group, name = CONSUMABLES.get(k, ("Other", ""))
        name = name or (locker.get(k) or {}).get("name_local") or \
            (pack.get(k) or {}).get("name_local") or k
        by.setdefault(group, []).append(
            (name, int((locker.get(k) or {}).get("count", 0) or 0),
             int((pack.get(k) or {}).get("count", 0) or 0)))
    for group in CONSUMABLE_GROUPS:
        items = sorted(by.get(group) or [])
        if not items:
            continue
        rows.append(R.hdr(group))
        rows.append(R.table("Item", (("Locker", 6), ("Backpack", 8), ("Total", 5))))
        for name, held, carried in items:
            total = held + carried
            rows.append(R.cells(name, [str(held or "—"), str(carried or "—"), str(total or "—")],
                                "val" if total else "val health-warn"))
    rows.append(R.text("Restocked at Pioneer Supplies.", "dim"))
    return Tab("consumables", "Consumables", rows)


def fleet_tabs(core) -> list[Tab]:
    from core.windows.career import carrier_log
    return [t for t in (ships(core), modules(core), armory(core), consumables(core),
                        carrier(core), squadron_carrier(core), carrier_log(core)) if t]

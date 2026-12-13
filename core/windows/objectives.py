"""core/windows/objectives.py — the Objectives window: the mission board and
colonization construction sites.

Missions: every active mission, one table per kind, then the community goals
signed up for or open to join.
"""
from __future__ import annotations

from datetime import datetime, timezone

from core.windows import R, Tab, cr, num


def fmt_reward(v: int) -> str:
    """Compact reward: 103.3M / 1.2B — no 'cr' suffix, one width."""
    if not v:                          return "—"
    if v >= 1_000_000_000:             return f"{v/1_000_000_000:.1f}B"
    if v >= 1_000_000:                 return f"{v/1_000_000:.1f}M"
    if v >= 1_000:                     return f"{v/1_000:.0f}k"
    return str(v)


def strip_target_type(raw: str) -> str:
    s = raw or ""
    if s.startswith("$") and s.endswith(";"):
        inner = s[1:-1]
        if "_" in inner:
            s = inner.rsplit("_", 1)[-1]
    return s.strip()


def missions_cell(done: int, held: int) -> str:
    """Missions complete of missions held, two digits each: 01 / 20."""
    return f"{int(done):02d} / {int(held):02d}"


def time_left(expiry: str, now: datetime | None = None) -> str:
    """6d 21h · 21h 02m · 45m · EXPIRED; blank when there is no deadline."""
    if not expiry:
        return ""
    try:
        end = datetime.fromisoformat(str(expiry).replace("Z", "+00:00"))
    except ValueError:
        return ""
    secs = int((end - (now or datetime.now(timezone.utc))).total_seconds())
    if secs <= 0:
        return "EXPIRED"
    d, h, m = secs // 86400, secs % 86400 // 3600, secs % 3600 // 60
    if d:
        return f"{d}d {h:02d}h"
    if h:
        return f"{h}h {m:02d}m"
    return f"{m}m"


def _asked(m: dict) -> int:
    return int(m.get("total") or m.get("count") or 0)


def tons_cell(delivered: int, asked: int, width: int = 0) -> str:
    """Delivered of asked for, both right-aligned to ``width`` digits so a
    column of them lines up on the slash: '  0 /  36', '120 / 289'."""
    w = max(width, len(str(int(asked))))
    return f"{int(delivered):>{w}} / {int(asked):>{w}}"


def _tons(m: dict) -> str:
    """Delivered of asked for. Nothing is delivered until a cargo depot says
    so. _kind_table pads a whole column to one width."""
    asked = _asked(m)
    return tons_cell(int(m.get("delivered", 0) or 0), asked) if asked else ""


def _destination(m: dict) -> str:
    station, system = m.get("dest_station", ""), m.get("dest_system", "")
    if station and system and station != system:
        return f"{station} · {system}"
    return station or system or m.get("name") or "Mission"


def _foot_kills(m: dict) -> str:
    """Kills seen of kills asked for; kills seen alone when none are asked; blank
    for a mission that asks for an item. A + where the game logs only some."""
    if m.get("foot") == "assassination":
        return kills_cell(1 if m.get("status") == "Ready" or m.get("seen") else 0, 1)
    if m.get("commodity"):
        return "done" if m.get("status") == "Ready" else ""
    seen = int(m.get("seen", 0) or 0)
    need = int(m.get("count", 0) or 0)
    if m.get("status") == "Ready":
        return kills_cell(need, need) if need else "done"
    more = "+" if m.get("unlogged") else ""
    if not need:
        return f"{seen}{more}"
    if more and seen < need:
        return f"{kills_cell(seen, need).split(' / ')[0]}+ / {need}"
    return kills_cell(min(seen, need), need)


def _at(m: dict) -> str:
    """The settlement and system, or what there is of them."""
    if m.get("dest_settlement"):
        return m["dest_settlement"] + (f", {m['dest_system']}" if m.get("dest_system") else "")
    return m.get("dest_system", "")


def _item(m: dict) -> str:
    n = int(m.get("count") or 1)
    return f"the {m['commodity']}" if n == 1 else f"{n} {m['commodity']}"


def _foot_detail(m: dict) -> str:
    """What an on-foot mission asks, and where; where to hand it in once done."""
    if m.get("status") == "Ready":
        return "Hand in at " + _destination(m)
    faction = m.get("target_faction", "")
    kind = m.get("foot", "")
    where = _at(m)
    at = f" at {where}" if where else ""
    if kind == "assassination":
        return f"Kill {m.get('target') or 'the target'}{at}"
    if m.get("commodity"):
        who = m.get("target", "")
        if kind == "deliver":
            return f"Take {_item(m)}" + (f" to {who}" if who else "") + at
        if kind == "contact":
            return f"Get {_item(m)}" + (f" from {who}" if who else "") + at
        if kind == "upload":
            return f"Upload {_item(m)}{at}"
        if kind == "download":
            return f"Download {_item(m)}{at}"
        if kind == "sabotage":
            return f"Sabotage production{at}"
        if kind == "power":
            return f"Cut the power{at}"
        if kind == "reboot":
            return f"Restore the power{at}"
        return f"Get {_item(m)}{at}"
    if m.get("count"):
        who = " ".join(x for x in (str(m["count"]), m.get("target_type") or "people") if x)
        what = f"Kill {who} of {faction}" if faction else f"Kill {who}"
    else:
        what = f"Clear out {faction}" if faction else "Clear the settlement"
    if m.get("dest_settlement"):
        where = _at(m)
    elif faction and m.get("count"):
        where = "its settlements"
    line = what + (f" at {where}" if where else "")
    if m.get("unlogged"):
        line += "; kills at its anarchy settlements are not all logged"
    n = int(m.get("unconfirmed", 0) or 0)
    if n:
        line += f"; {n} murder{'s' if n != 1 else ''} at their settlements, not confirmed"
    return line


#: A line under each mission of these kinds.
_DETAILS = {"On foot": _foot_detail}



#: Kind → (heading: what each row is, the asked-for column, what labels a row,
#: what fills the asked-for column). Kinds not here get the name and no asked-
#: for column.
_KINDS = {
    "Delivery":      ("DELIVERY COMMODITY", "TONS",
                      lambda m: m.get("commodity") or m.get("name"), _tons),
    "Collection":    ("COLLECTION COMMODITY", "TONS",
                      lambda m: m.get("commodity") or m.get("name"), _tons),
    "Mining":        ("MINING COMMODITY", "TONS",
                      lambda m: m.get("commodity") or m.get("name"), _tons),
    "Salvage":       ("SALVAGE COMMODITY", "UNITS",
                      lambda m: m.get("commodity") or m.get("name"),
                      lambda m: str(m.get("count", "")) if m.get("count") else ""),
    "Smuggling":     ("SMUGGLING COMMODITY", "TONS",
                      lambda m: m.get("commodity") or m.get("name"), _tons),
    "Courier":       ("COURIER DESTINATION", None, _destination, None),
    "Passenger":     ("PASSENGER DESTINATION", "PAX", _destination,
                      lambda m: str(m.get("passengers", "")) if m.get("passengers") else ""),
    "Rescue":        ("RESCUE DESTINATION", None, _destination, None),
    "Scan":          ("SCAN DESTINATION", None, _destination, None),
    "Assassination": ("ASSASSINATION TARGET", None,
                      lambda m: m.get("target") or m.get("name"), None),
    "On foot":       ("ON FOOT MISSION", "KILLS", lambda m: m.get("name"), _foot_kills),
    "Donation":      ("DONATION FACTION", "CREDITS",
                      lambda m: m.get("faction") or m.get("name"),
                      lambda m: fmt_reward(int(m.get("donation", 0) or 0))),
}


def ore_needed(ms: list) -> dict[str, list]:
    """Mining missions' commodities: key → [name, tons still to deliver]."""
    need: dict[str, list] = {}
    for m in ms:
        key = m.get("commodity_key")
        if not key:
            continue
        rec = need.setdefault(key, [m.get("commodity") or key, 0])
        rec[1] += max(0, int(m.get("total") or m.get("count") or 0) - int(m.get("delivered", 0) or 0))
    return need


def mining_missions(s) -> list:
    """The active mining missions on the board."""
    return [m for m in (getattr(s, "all_missions", {}) or {}).values()
            if m.get("category") == "Mining"]


def held(hold: dict, key: str) -> int:
    c = (hold or {}).get(key, 0)
    return int(c.get("count", 0) if isinstance(c, dict) else c or 0)


def _ore_held(core, ms: list) -> list:
    """Mining missions' commodities held: ship hold + own carrier (not the
    squadron carrier), and what the missions still need of each, delivered
    tons taken off. Green when held covers what is still to deliver."""
    s = core.state
    ship = getattr(s, "cargo_items", {}) or {}
    carrier = getattr(s, "assets_carrier_hold", None) or {}
    need = ore_needed(ms)
    if not need:
        return []
    count = held
    rows = [R.text(""), R.table("MINING ORE HELD", (("SHIP", 5), ("CARRIER", 7), ("HELD", 5),
                                                    ("NEEDED", 6)))]
    for key, (name, still) in sorted(need.items(), key=lambda kv: kv[1][0]):
        a, b = count(ship, key), count(carrier, key)
        rows.append(R.cells(name, [str(a), str(b) if carrier else "—", str(a + b), str(still)],
                            "val health-good" if a + b >= still > 0 else "val"))
    return rows


def _kind_table(category: str, ms: list, now) -> list:
    heading, qty_head, label_of, qty_of = _KINDS.get(
        category, (f"{category.upper()} MISSION", None, lambda m: m.get("name") or "Mission", None))
    ready = [m.get("status") == "Ready" for m in ms]
    qty = [qty_of(m) if qty_of else "" for m in ms]
    tons_w = len(str(sum(_asked(m) for m in ms))) if qty_of is _tons else 0
    if tons_w:
        # One width for the column, the total's included: the slashes line up.
        qty = [tons_cell(int(m.get("delivered", 0) or 0), _asked(m), tons_w) if _asked(m) else ""
               for m in ms]
    left = ["READY" if r else time_left(m.get("expiry", ""), now) for m, r in zip(ms, ready)]
    cols = []
    if qty_head:
        cols.append((qty_head, max([len(qty_head)] + [len(q) for q in qty])))
    cols.append(("EXPIRES", 7))
    cols.append(("REWARD", 6))
    rows = [R.table(heading, tuple(cols))]
    for m, r, q, t in zip(ms, ready, qty, left):
        # Not "[W]": the terminal dashboard reads that as markup and drops it.
        label = str(label_of(m) or "Mission") + ("  (Wing)" if m.get("wing") else "")
        values = ([q] if qty_head else []) + [t, fmt_reward(int(m.get("reward", 0) or 0))]
        rows.append(R.cells(label, values, "val health-good" if r else "val"))
        if category in _DETAILS:
            rows.append(R.note(_DETAILS[category](m), "  ", "health-good" if r else "dim"))
    if len(ms) > 1:
        rows.append(R.rule())
        total = sum(int(m.get("reward", 0) or 0) for m in ms)
        tq = ""
        if qty_head in ("TONS", "UNITS", "PAX"):
            asked = sum(int(m.get("total") or m.get("count") or m.get("passengers") or 0) for m in ms)
            if qty_head == "TONS" and asked:
                tq = tons_cell(sum(int(m.get("delivered", 0) or 0) for m in ms), asked, tons_w)
            else:
                tq = str(asked) if asked else ""
        elif qty_head == "CREDITS":
            tq = fmt_reward(sum(int(m.get("donation", 0) or 0) for m in ms))
        elif qty_head == "KILLS":
            killing = [m for m in ms if not m.get("commodity")]

            def asked(m):
                return 1 if m.get("foot") == "assassination" else int(m.get("count", 0) or 0)
            need = sum(asked(m) for m in killing)
            got = sum(asked(m) if m.get("status") == "Ready"
                      else min(int(m.get("seen", 0) or 0), asked(m))
                      for m in killing)
            tq = kills_cell(got, need) if need else ""
            if tq and got < need and any(m.get("unlogged") and m.get("status") != "Ready"
                                         for m in killing):
                tq = tq.replace(" / ", "+ / ", 1)
        rows.append(R.cells("Totals", ([tq] if qty_head else []) + ["", fmt_reward(total)]))
    return rows


def kills_cell(done: int, need: int) -> str:
    """Kills credited of kills needed, the first padded to the second: 012 / 045."""
    return f"{int(done):0{len(str(int(need)))}d} / {int(need)}"


def massacre_summary(s) -> dict:
    """The massacre stack by target faction: each with ``need``, ``got``,
    ``held``, ``done``, ``reward``, ``types``, ``systems`` and its
    ``sources``, each source with the same counts."""
    detail = getattr(s, "mission_detail_map", {}) or {}
    if not detail:
        return {}
    finished = getattr(s, "massacre_redirected", set()) or set()
    ledger = getattr(s, "massacre_ledger", None)
    stacks: dict[str, dict] = {}
    for mid, info in detail.items():
        kc = int(info.get("kill_count", 0) or 0)
        if mid in finished:
            got = kc
        else:
            got = min(ledger.credited(mid), kc) if ledger is not None else 0
        st = stacks.setdefault(info.get("target_faction") or "Unknown",
                               {"sources": {}, "systems": set(), "types": set()})
        if info.get("target_system"):
            st["systems"].add(info["target_system"])
        tt = strip_target_type(info.get("target_type", ""))
        if tt:
            st["types"].add(tt)
        f = st["sources"].setdefault(info.get("faction") or "Unknown",
                                     {"need": 0, "got": 0, "reward": 0, "held": 0, "done": 0})
        f["need"] += kc
        f["got"] += got
        f["reward"] += int(info.get("reward", 0) or 0)
        f["held"] += 1
        f["done"] += mid in finished
    for st in stacks.values():
        src = st["sources"].values()
        st["need"] = max(f["need"] for f in src)
        st["got"] = st["need"] - max(f["need"] - f["got"] for f in src)
        st["held"] = sum(f["held"] for f in src)
        st["done"] = sum(f["done"] for f in src)
        st["reward"] = sum(f["reward"] for f in src)
    return dict(sorted(stacks.items(), key=lambda kv: (-kv[1]["need"], kv[0])))


def massacre_stacks(s) -> list:
    """A table of the massacre stack: each target faction, the kills its
    stack needs and has, then under it each source faction's share."""
    stacks = massacre_summary(s)
    if not stacks:
        return []
    order = list(stacks)
    totals = {"need": sum(st["need"] for st in stacks.values()),
              "got": sum(st["got"] for st in stacks.values())}
    kills_w = max([5, len(kills_cell(totals["got"], totals["need"]))]
                  + [len(kills_cell(f["got"], f["need"]))
                     for st in stacks.values() for f in st["sources"].values()])
    rows = [R.table("MASSACRE TARGET FACTION",
                    (("KILLS", kills_w), ("MISSIONS", 8), ("REWARD", 6)))]
    for i, name in enumerate(order):
        st = stacks[name]
        if i:
            rows.append(R.text(""))
        whole = st["done"] == st["held"]
        rows.append(R.cells(name, [kills_cell(st["got"], st["need"]),
                                   missions_cell(st["done"], st["held"]), fmt_reward(st["reward"])],
                            "val health-good" if whole else "val highlight"))
        where = " · ".join(x for x in (", ".join(sorted(st["types"])),
                                       "in " + ", ".join(sorted(st["systems"])) if st["systems"] else "")
                           if x)
        if where:
            rows.append(R.note(where))
        for src in sorted(st["sources"], key=lambda k: (-st["sources"][k]["need"], k)):
            f = st["sources"][src]
            rows.append(R.cells(f"   {src}", [kills_cell(f["got"], f["need"]),
                                              missions_cell(f["done"], f["held"]),
                                              fmt_reward(f["reward"])],
                                "val health-good" if f["done"] == f["held"] else "val"))
        if len(st["types"]) > 1:
            rows.append(R.text(f"[yellow]⚠ Mixed types: {', '.join(sorted(st['types']))}[/yellow]"))
    if len(stacks) > 1:
        rows.append(R.rule())
        done = sum(st["done"] for st in stacks.values())
        held = sum(st["held"] for st in stacks.values())
        rows.append(R.cells("Totals", [kills_cell(totals["got"], totals["need"]),
                                       missions_cell(done, held),
                                       fmt_reward(sum(st["reward"] for st in stacks.values()))],
                            "val health-good" if done == held else "val"))
    return rows


def missions(core, now: datetime | None = None) -> Tab:
    s = core.state
    detail = getattr(s, "mission_detail_map", {}) or {}
    rows: list = massacre_stacks(s)

    # Every other mission, a table per kind.
    board = getattr(s, "all_missions", {}) or {}
    by_kind: dict[str, list] = {}
    for mid, m in board.items():
        if m.get("category") == "Massacre" or mid in detail:
            continue
        by_kind.setdefault(m.get("category") or "Other", []).append(m)
    order = [k for k in _KINDS if k in by_kind] + sorted(k for k in by_kind if k not in _KINDS)
    for kind in order:
        if rows:
            rows.append(R.text(""))
        ms = sorted(by_kind[kind], key=lambda m: -int(m.get("reward", 0) or 0))
        rows.extend(_kind_table(kind, ms, now))
        if kind == "Mining":
            rows.extend(_ore_held(core, ms))
    if not rows:
        rows = [R.text("No active missions", "dim")]
    goals = community_goals(core, now)
    if goals:
        rows.append(R.text(""))
        rows.extend(goals)
    return Tab("missions", "Missions", rows)


def _goal_rows(g: dict, now) -> list:
    from core.community_goals import finished
    rows = [R.text(f"[bold cyan]{g.get('title') or 'Community goal'}[/bold cyan]")]
    where = " · ".join(x for x in (g.get("station"), g.get("system")) if x)
    if where:
        rows.append(R.kv("Where", where))
    if g.get("objective"):
        rows.append(R.text(g["objective"], "dim"))
    if g.get("joined") and finished(g, now):
        rows.append(R.kv("Status", "Finished — hand in to claim", "val health-good"))
    elif g.get("expiry"):
        rows.append(R.kv("Ends in", time_left(g["expiry"], now)))
    if g.get("tier") is not None:
        rows.append(R.kv("Tier", f"{g['tier']} of {g['top_tier']}" if g.get("top_tier") else str(g["tier"])))
    if g.get("contributors"):
        rows.append(R.kv("Contributors", num(g["contributors"])))
    if g.get("joined"):
        rows.append(R.kv("Your contribution", f"{int(g.get('contribution') or 0):,}"))
        # The game gives a band and its reward before anything is handed in.
        if not g.get("contribution"):
            return rows
        if g.get("percentile"):
            band = f"Top {g['percentile']}%"
            if g.get("top_rank"):
                band += " · top commanders"
            rows.append(R.kv("Your band", band))
        if g.get("reward"):
            rows.append(R.kv("Reward", cr(g["reward"])))
    else:
        rows.append(R.kv("Signed up", "No", "val dim"))
    return rows


def community_goals(core, now: datetime | None = None) -> list:
    """Goals signed up for — running, then finished and waiting to be handed
    in — then those running that are open to join; nothing when there are
    none."""
    from core import community_goals as CG
    s = core.state
    goals = CG.merged(getattr(s, "cg_joined", {}) or {},
                      getattr(s, "capi_community_goals", None),
                      CG.from_inara(getattr(s, "inara_community_goals", None)), now)
    rows = [R.hdr("Community Goals")]
    for i, g in enumerate(goals):
        if i:
            rows.append(R.text(""))
        rows.extend(_goal_rows(g, now))
    if not open_goals_known(core):
        if goals:
            rows.append(R.text(""))
        rows.append(R.text(NO_GOAL_SOURCE, "dim"))
    return rows if len(rows) > 1 else []


#: Neither CAPI nor Inara has answered.
NO_GOAL_SOURCE = "Open goals need Frontier's CAPI or Inara (Options › Services)."


def open_goals_known(core) -> bool:
    """CAPI or Inara has answered with the goals running, even if none are."""
    s = core.state
    return (getattr(s, "capi_community_goals", None) is not None
            or bool(getattr(s, "inara_community_goals_ts", 0.0)))


def colonisation(core, expanded: dict | None = None, expanded_sys: dict | None = None) -> Tab:
    """Sites by system. ``expanded`` (market id → bool) and ``expanded_sys``
    (system → bool) are the interface's own collapse state; a group not in
    them is open.
    """
    expanded = {} if expanded is None else expanded
    expanded_sys = {} if expanded_sys is None else expanded_sys
    s = core.state
    sites = getattr(s, "colonisation_sites", []) or []
    cargo = getattr(s, "cargo_items", {}) or {}
    docked = getattr(s, "colonisation_docked", False)
    cur_mid = getattr(s, "_colonisation_current_market_id", None)
    if not sites:
        return Tab("colonisation", "Colonization",
                   [R.text("No recent colonization activity", "dim")])
    rows: list = []
    active = [x for x in sites if not x.get("complete") and not x.get("failed")]
    order: list[str] = []
    by_sys: dict[str, list] = {}
    for site in active:
        name = site.get("system") or "Unknown"
        if name not in by_sys:
            order.append(name)
            by_sys[name] = []
        by_sys[name].append(site)
    for sys_name in order:
        open_sys = expanded_sys.setdefault(sys_name, True)
        rows.append(("toggle", f"{'▼' if open_sys else '▶'} {sys_name}", "system", sys_name))
        if not open_sys:
            continue
        for site in by_sys[sys_name]:
            mid = site.get("market_id")
            current = docked and mid == cur_mid
            name = site.get("station") or site.get("system", "Unknown")
            pct = round(site.get("progress", 0.0) * 100)
            is_open = expanded.setdefault(mid, True)
            pfx = "[bold cyan]▶ [/bold cyan]" if current else ""
            rows.append(("toggle", f"  {'▼' if is_open else '▶'} {pfx}[bold cyan]{name}[/bold cyan]  {pct}%",
                         "site", mid))
            if not is_open:
                continue
            resources = site.get("resources", {}) or {}
            hold = cargo if current else {}
            clear = R.kv("   Stop tracking", "Clear  ›", "val dim", action=f"clear:{mid}")
            if not resources:
                rows.append(R.text("     (dock to load requirements)"))
                rows.append(clear)
                continue
            remaining = [(k, inf) for k, inf in resources.items() if inf["provided"] < inf["required"]]
            if not remaining:
                rows.append(R.text("     [green]All resources delivered![/green]"))
                rows.append(clear)
                continue
            remaining.sort(key=lambda x: -(x[1]["required"] - x[1]["provided"]))
            total = 0
            for key, inf in remaining:
                needed = inf["required"] - inf["provided"]
                total += needed
                c = hold.get(key, {})
                have = c.get("count", 0) if isinstance(c, dict) else int(c)
                text = f"{needed:,} needed" + (f" ({min(have, needed):,} in hold)" if have > 0 else "")
                if have >= needed:
                    text = f"[green]{text}[/green]"
                elif have > 0:
                    text = f"[yellow]{text}[/yellow]"
                rows.append(R.kv(f"   {inf.get('name') or key}", text))
            rows.append(R.kv("   Total remaining", f"{total:,} t"))
            rows.append(clear)
    for site in (x for x in sites if x.get("complete")):
        rows.append(R.text(f"[green]✓ {site.get('station') or site.get('system', 'Unknown')} — complete[/green]"))
    for site in (x for x in sites if x.get("failed")):
        rows.append(R.text(f"[red]✗ {site.get('station') or site.get('system', 'Unknown')} — failed[/red]"))
    return Tab("colonisation", "Colonization", rows)

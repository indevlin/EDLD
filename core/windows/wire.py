"""core/windows/wire.py — the windows, as panels for a paired EDAM device.

    group        panels                                     window
    vessel       cargo (the vessel's name, panel "ship",    Ship
                 comes from its overlay panel)
    ship         ship.stats, ship.modules                   Ship
    engineering  engineering.fitting, .onfoot, .crafting,   Engineering (Assets)
                 .unlocks, .materials (pages)
    commander    commander.info (Crew / SLF under it),      Commander
                 .ranks, .wallet
    fleet        commander.ships (a fold per ship),         Fleet (Assets)
                 .stored-modules, .armory, .carrier,
                 .squadron-carrier, .carrier-log
    exploration  exploration.system                         Role: Exploration
    navigation   navigation.route — and the forms, sent     Navigation
                 in the header as "tools"
    missions     missions.missions                          Objectives
    colonization colonisation.colonisation                  Objectives
    squad_goals  squad_goals.events                         Squad Goals (when signed in to
                                                            Frontier and in a squadron)
    role         role.view (the Role slot's line)           Role
    surface      surface.surface (live)                     Role: Surface
    mining       mining.hotspots, mining.sites (filter),    Role: Mining
                 mining.grounds
    trade        trade.hold, .market, .session, .hauling    Role: Trade
    session      session.session                            Statistics
    career       career.career (pages: Summary, Combat, …)  Statistics
"""
from __future__ import annotations

from core.windows import Tab, wire_rows


def panel(pid: str, title: str, group: str, tab: Tab | None = None, order: int = 100,
          rows: list | None = None, filter: bool = False) -> dict:
    p = {"id": pid, "title": title, "group": group, "order": order,
         "rows": wire_rows(tab.rows if tab is not None else rows or [])}
    if filter:
        p["filter"] = True            # the device offers a text filter over the rows
    if tab is not None and tab.pages:
        p["pages"] = [{"id": pg.id, "title": pg.title, "rows": wire_rows(pg.rows)}
                      for pg in tab.pages]
    if tab is not None and tab.heading:
        p["heading"] = tab.heading
    return p


def _safe(fault, name, fn, *a):
    try:
        return fn(*a)
    except Exception as exc:
        fault(name, exc)
        return None


def panels(core, fault=lambda name, exc: None) -> list[dict]:
    """Every window's panels, in the desktop's tab order."""
    from core import route_view as RV
    from core.windows import (career, commander, engineering, exploration, mining,
                              objectives, ship)
    out: list[dict] = []

    t = _safe(fault, "cargo", ship.cargo, core)
    if t is not None:
        out.append(panel("cargo", t.title, "vessel", t, 30))
    t = _safe(fault, "ship stats", ship.stats, core)
    if t is not None:
        out.append(panel(f"ship.{t.id}", t.title, "ship", t, 1001))
    t = _safe(fault, "ship modules", ship.modules, core)
    if t is not None:
        out.append(panel(f"ship.{t.id}", t.title, "ship", t, 1002))

    order = 1250
    for fn in (engineering.fitting_tab, engineering.onfoot_tab, engineering.crafting_tab,
               engineering.unlocks_tab, engineering.materials):
        t = _safe(fault, "engineering", fn, core)
        if t is not None:
            out.append(panel(f"engineering.{t.id}", t.title, "engineering", t, order))
        order += 1

    order = 1100
    for t in _safe(fault, "commander", commander.identity_tabs, core) or []:
        out.append(panel(f"commander.{t.id}", t.title, "commander", t, order))
        order += 1
    order = 1150
    for t in _safe(fault, "fleet", commander.fleet_tabs, core) or []:
        out.append(panel(f"commander.{t.id}", t.title, "fleet", t, order))
        order += 1

    v = _safe(fault, "exploration", exploration.view, core)
    if v is not None:
        from core.windows import R
        rows = ([R.text(v["summary"], "dim")] if v["summary"] else []) + v["rows"]
        out.append(panel("exploration.system", v["title"], "exploration", rows=rows, order=1300))

    rv = _safe(fault, "route", RV.route_view, core)
    if rv is not None:
        out.append(panel("navigation.route", "Route", "navigation",
                         rows=RV.route_rows(rv), order=1400))

    t = _safe(fault, "missions", objectives.missions, core)
    if t is not None:
        out.append(panel("missions.missions", t.title, "missions", t, 1500))
    t = _safe(fault, "colonisation", objectives.colonisation, core)
    if t is not None:
        out.append(panel("colonisation.colonisation", t.title, "colonisation", t, 1600))
    from core.windows import squad
    if (_safe(fault, "squad goals", squad.access, core) or {}).get("show"):
        t = _safe(fault, "squad goals", squad.events_tab, core)
        if t is not None:
            out.append(panel("squad_goals.events", t.title, "squad_goals", t, 1650))
    from core.windows import role, surface, trade
    t = _safe(fault, "role", role.tab, core)
    if t is not None:
        out.append(panel("role.view", t.title, "role", t, 1680))
    t = _safe(fault, "surface", surface.surface, core, "", False)
    if t is not None:
        out.append(panel("surface.surface", t.title, "surface", t, 1690))
    for order, fn in ((1700, mining.hotspots), (1701, mining.surface_sites),
                      (1702, mining.grounds)):
        t = _safe(fault, "mining", fn, core, "", False)
        if t is not None:
            out.append(panel(f"mining.{t.id}", t.title, "mining", t, order,
                             filter=t.id in ("hotspots", "sites")))
    order = 1750
    for t in _safe(fault, "trade", trade.tabs, core) or []:
        out.append(panel(f"trade.{t.id}", t.title, "trade", t, order))
        order += 1
    from core.windows import combat
    order = 1770
    for t in _safe(fault, "combat", combat.tabs, core) or []:
        out.append(panel(f"combat.{t.id}", t.title, "combat", t, order))
        order += 1
    from core.windows import outlaw
    order = 1790
    for t in _safe(fault, "outlaw", outlaw.tabs, core) or []:
        out.append(panel(f"outlaw.{t.id}", t.title, "outlaw", t, order))
        order += 1

    order = 300
    for t in _safe(fault, "career", career.tabs, core) or []:
        group = "session" if t.id == "session" else "career"
        out.append(panel(f"{group}.{t.id}", t.title, group, t, order))
        order += 1

    # The buttons under a window's tabs, and the line beside them
    # (core/panel_actions.py).
    from core import panel_actions
    for p in out:
        acts = _safe(fault, "actions", panel_actions.actions, core, p["id"])
        if acts:
            p["actions"] = acts
            line = _safe(fault, "footer", panel_actions.footer, core, p["id"])
            if line:
                from core.tooltab import plain
                p["footer"] = plain(line)[0]
    return out

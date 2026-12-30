"""core/plot_tools.py — the FSD, Neutron and Carrier plot forms, described once.

FSD      Spansh's exact plotter, with the ship's own drive and fuel, or an
         EDSM search where no Loadout has been read (components/spansh.py).
Neutron  Neutron-boosted, at the drive's own supercharge.
Fleet Carrier, Squadron Carrier
         Each carrier's own route, kept apart from the route flown
         (core/carrier_routes.py); the squadron carrier's tab only for a
         commander who can manage it.
"""
from __future__ import annotations

from core import route_view as RV
from core.tooltab import Field, ToolAction, ToolResult, ToolTab, number


def _here(core) -> dict:
    s = core.state
    plan = RV.plan_range(s)
    return {"from": str(getattr(s, "pilot_system", "") or ""),
            "range": f"{plan:.2f}" if plan else ""}


def _range_intro(core) -> str:
    return RV.range_hint(core.state)


def _ship_route(core, v: dict, neutron: bool) -> ToolResult:
    src = (v.get("from") or str(getattr(core.state, "pilot_system", "") or "")).strip()
    dst = (v.get("to") or "").strip()
    plan = RV.plan_range(core.state)
    if not src or not dst:
        raise ValueError("Source, destination, and range required.")
    rng = number(v, "range", 0.01, 1000, round(plan, 2) if plan else None, name="Range")
    try:
        if neutron:
            eff = number(v, "eff", 1, 100, 60, integer=True, name="Efficiency")
            result = core.plugin_call("spansh", "plot_neutron_route", src, dst, rng, eff)
        else:
            result = core.plugin_call("spansh", "plot_fsd_route", src, dst, rng,
                                      bool(v.get("neutrons")))
    except ValueError:
        raise
    except Exception as exc:
        result = {"_error": f"{type(exc).__name__}: {exc}"}
    if not result:
        return ToolResult("[yellow]No route returned (timeout or error).[/yellow]")
    if isinstance(result, dict) and result.get("_error"):
        return ToolResult(f"[red]Plot failed: {result['_error']}[/red]")
    if not (result.get("system_jumps") or result.get("jumps")):
        return ToolResult("[yellow]No jumps in response.[/yellow]")
    summary, wp_rows = RV.plot_summary(result, neutron)
    wps = result.get("system_jumps") or result.get("jumps") or []
    names = [str(w.get("system") or w.get("name") or "") for w in wps]
    _PLOTTED["neutron" if neutron else "fsd"] = names
    rows = [("hdr", "Waypoints")] + [
        ("kv", label, value, "", RV.copy_action(names[i] if i < len(names) else ""))
        for i, (label, value) in enumerate(wp_rows)]
    return ToolResult(f"[green]{summary}[/green]", rows,
                      route=(result, "neutron" if neutron else "fsd"))


#: Each plot tab's last answer's systems, which its rows may copy.
_PLOTTED: dict[str, list[str]] = {}


def _copy_plotted(tab_id: str):
    """A plot tab's row action: copy one of its last answer's systems, or of
    the followed route."""
    def run(core, name: str) -> ToolResult:
        nav = (getattr(core, "_plugins", None) or {}).get("navigation")
        if nav is None:
            return ToolResult("Navigation not loaded.")
        names = list(_PLOTTED.get(tab_id, []))
        names += list(getattr(nav, "route_names", lambda: [])())
        ok, msg = nav.copy_system(name, names)
        return ToolResult(msg if ok else f"[yellow]{msg}[/yellow]")
    return run


def _carrier_fill(core, which: str) -> dict:
    from core import carrier_routes as CR
    c = CR.carrier(core.state, which)
    if not c:
        return {}
    out = {"used": str(int(c.get("cargo_used") or 0)), "fuel": str(int(c.get("fuel") or 0))}
    pos = CR.position(core, which)
    start = pos["jump_to"] or pos["system"]
    if start:
        out["from"] = start
    return out


def _carrier_intro(core, which: str) -> str:
    from core import carrier_routes as CR
    c = CR.carrier(core.state, which)
    if not c:
        return "[dim]No carrier on file — enter values by hand.[/dim]"
    pos = CR.position(core, which)
    where = pos["system"] or "—"
    if pos["jump_to"]:
        where += f" → {pos['jump_to']} (jump scheduled)"
    return (f"{CR.name_of(c, which)} · {where} · "
            f"{c.get('fuel') or 0} t tritium · {c.get('cargo_used') or 0}/"
            f"{CR.capacity(c, which)} t")


def _carrier_route(core, v: dict, which: str) -> ToolResult:
    """Plot a carrier's route and keep it as that carrier's, apart from the
    route the commander flies."""
    from core import carrier_routes as CR
    c = CR.carrier(core.state, which) or {}
    pos = CR.position(core, which)
    src = (v.get("from") or pos["jump_to"] or pos["system"]).strip()
    dst = (v.get("to") or "").strip()
    if not src or not dst:
        raise ValueError("Source and destination required.")
    used = number(v, "used", 0, 1e6, int(c.get("cargo_used") or 0), integer=True, name="Cargo")
    fuel = number(v, "fuel", 0, 1000, int(c.get("fuel") or 0), integer=True, name="Tritium")
    try:
        result = core.plugin_call("spansh", "plot_carrier_route", src, dst, used,
                                  CR.capacity(c, which), fuel)
    except Exception as exc:
        result = {"_error": f"{type(exc).__name__}: {exc}"}
    if not result:
        return ToolResult("[yellow]No route returned (timeout or error).[/yellow]")
    if isinstance(result, dict) and result.get("_error"):
        return ToolResult(f"[red]Plot failed: {result['_error']}[/red]")
    if not (result.get("jumps") or []):
        return ToolResult("[yellow]No jumps in response.[/yellow]")
    nav = (getattr(core, "_plugins", None) or {}).get("navigation")
    if nav is not None:
        nav.store_carrier_route(which, result, src, dst)
    from core.ui_helpers import carrier_route_summary
    s = carrier_route_summary(result)
    return ToolResult(f"[green]{s['jumps']} jumps · {s['distance_ly']:,.0f} ly · "
                      f"{s['fuel_total']:,} t tritium — kept until cleared or arrived[/green]")


def _carrier_tab(which: str, order: int) -> ToolTab:
    from core import carrier_routes as CR

    def clear(core) -> ToolResult:
        nav = (getattr(core, "_plugins", None) or {}).get("navigation")
        return ToolResult(nav.clear_carrier_route(which) if nav else "Navigation not loaded.")

    def copy_next(core) -> ToolResult:
        nav = (getattr(core, "_plugins", None) or {}).get("navigation")
        if nav is None:
            return ToolResult("Navigation not loaded.")
        ok, msg = nav.copy_carrier_next(which)
        return ToolResult(msg if ok else f"[yellow]{msg}[/yellow]")

    def copy_waypoint(core, name: str) -> ToolResult:
        nav = (getattr(core, "_plugins", None) or {}).get("navigation")
        if nav is None:
            return ToolResult("Navigation not loaded.")
        ok, msg = nav.copy_carrier_waypoint(which, name)
        return ToolResult(msg if ok else f"[yellow]{msg}[/yellow]")

    def has_route(core) -> bool:
        nav = (getattr(core, "_plugins", None) or {}).get("navigation")
        store = getattr(nav, "carrier_routes", None)
        return bool(store and store.get(which))

    return ToolTab(
        id=f"{which}-carrier", title=CR.LABEL[which], button="Plot Carrier", order=order,
        fields=(
            Field("from", "From (the carrier's system)", system=True),
            Field("to", "To (e.g. Colonia)", system=True),
            Field("used", "Cargo used, t"),
            Field("fuel", "Tritium in tank, t"),
        ),
        run=lambda core, v: _carrier_route(core, v, which),
        autofill=lambda core: _carrier_fill(core, which),
        intro=lambda core: _carrier_intro(core, which),
        available=lambda core: CR.available(core.state, which),
        standing=lambda core: CR.rows(core, which),
        actions=(ToolAction("copy-next", "Copy Next", copy_next, has_route),
                 ToolAction("clear", "Clear Route", clear, has_route),
                 ToolAction(RV.COPY_ACTION, "Copy", copy_waypoint, has_route, row=True)))


def tabs() -> list[ToolTab]:
    return [
        ToolTab(
            id="fsd", title="FSD", button="Plot FSD", order=10,
            fields=(
                Field("from", "From (current system)", system=True),
                Field("to", "To (e.g. Colonia)", system=True),
                Field("range", "Jump range, ly — filled from your ship"),
                Field("neutrons", "Use neutron and white-dwarf boosts", "check"),
            ),
            run=lambda core, v: _ship_route(core, v, neutron=False),
            autofill=_here, intro=_range_intro,
            actions=(ToolAction(RV.COPY_ACTION, "Copy", _copy_plotted("fsd"), row=True),)),
        ToolTab(
            id="neutron", title="Neutron", button="Plot Neutron", order=20,
            fields=(
                Field("from", "From (current system)", system=True),
                Field("to", "To (e.g. Beagle Point)", system=True),
                Field("range", "Jump range, ly — filled from your ship"),
                Field("eff", "Efficiency 1–100", default="60"),
            ),
            run=lambda core, v: _ship_route(core, v, neutron=True),
            autofill=_here, intro=_range_intro,
            actions=(ToolAction(RV.COPY_ACTION, "Copy", _copy_plotted("neutron"), row=True),)),
        _carrier_tab("fleet", 30),
        _carrier_tab("squadron", 31),
    ]

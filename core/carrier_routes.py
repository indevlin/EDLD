"""core/carrier_routes.py — routes for the commander's carriers, kept apart from
the route the commander flies.

Each carrier has at most one route, stored in ``navigation.carriers.json`` by
which carrier it is for ("fleet" or "squadron"). A route stays until it is
cleared, replaced by a new plot, or the carrier arrives at its end.

    CarrierRoutes(storage)          the stored routes
      .get(which) / .store(...) / .clear(which)
      .carrier_moved(which, system, when)   True when that retired the route
    carrier(state, which)            the carrier's record from components/assets.py
    available(state, which)          whether the commander can route that carrier
    position(core, which)            {"system", "jump_to", "departure"}
    rows(core, which)                the tab's standing rows
"""
from __future__ import annotations

from datetime import datetime, timezone

FLEET, SQUADRON = "fleet", "squadron"
WHICH = (FLEET, SQUADRON)
LABEL = {FLEET: "Fleet Carrier", SQUADRON: "Squadron Carrier"}
_STATE = {FLEET: "assets_carrier", SQUADRON: "assets_squadron_carrier"}
_DEFAULT_CAPACITY = {FLEET: 25000, SQUADRON: 60000}
PURPOSE = "carriers"


def _norm(name) -> str:
    return str(name or "").strip().casefold()


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def carrier(state, which: str) -> dict | None:
    c = getattr(state, _STATE.get(which, ""), None)
    return c if isinstance(c, dict) and c else None


def available(state, which: str) -> bool:
    """The fleet carrier tab is always offered; the squadron carrier's only
    once its CarrierStats has been read, which the game writes only for a
    commander allowed to manage it."""
    return which == FLEET or carrier(state, which) is not None


def name_of(c: dict | None, which: str) -> str:
    c = c or {}
    name = str(c.get("name") or "").strip()
    sign = str(c.get("callsign") or "").strip()
    if name and sign:
        return f"{name} ({sign})"
    return name or sign or LABEL[which]


def capacity(c: dict | None, which: str) -> int:
    try:
        return int((c or {}).get("cargo_total") or 0) or _DEFAULT_CAPACITY[which]
    except (TypeError, ValueError):
        return _DEFAULT_CAPACITY[which]


def system_of(c: dict | None) -> str:
    s = str((c or {}).get("system") or "").strip()
    return "" if s in ("", "—") else s


def position(core, which: str) -> dict:
    """Where the carrier is, and where a scheduled jump takes it."""
    c = carrier(core.state, which)
    out = {"system": system_of(c), "jump_to": "", "departure": ""}
    if not c:
        return out
    assets = (getattr(core, "_plugins", None) or {}).get("assets")
    pending = getattr(assets, "_pending_jumps", None) or {}
    jump = pending.get(str(c.get("carrier_id", ""))) or {}
    dest = str(jump.get("system") or "").strip()
    if dest and dest != "—" and _norm(dest) != _norm(out["system"]):
        out["jump_to"] = dest
        out["departure"] = str(jump.get("departure") or "")
    return out


class CarrierRoutes:
    def __init__(self, storage):
        self._storage = storage
        try:
            saved = storage.read_json(PURPOSE) if storage is not None else {}
        except Exception:
            saved = {}
        self._routes: dict[str, dict] = {
            w: saved[w] for w in WHICH
            if isinstance(saved, dict) and isinstance(saved.get(w), dict)
            and (saved[w].get("jumps") or [])}

    def _save(self) -> None:
        if self._storage is None:
            return
        try:
            self._storage.write_json(dict(self._routes), PURPOSE)
        except Exception as exc:
            from core import debug as _dbg
            _dbg.info(f"  [Nav] could not save carrier routes: {exc}")

    def get(self, which: str) -> dict | None:
        return self._routes.get(which)

    def store(self, which: str, result: dict, c: dict | None, src: str, dst: str) -> dict | None:
        jumps = [dict(j) for j in (result or {}).get("jumps") or [] if j.get("name")]
        if not jumps:
            return None
        rec = {"carrier_id": (c or {}).get("carrier_id"), "name": name_of(c, which),
               "from": src, "to": dst or jumps[-1].get("name", ""),
               "plotted": _now_iso(), "jumps": jumps}
        self._routes[which] = rec
        self._save()
        return rec

    def clear(self, which: str) -> bool:
        if self._routes.pop(which, None) is None:
            return False
        self._save()
        return True

    def carrier_moved(self, which: str, system: str, when: str = "") -> bool:
        """The carrier is now in ``system``: drop its route if that is the
        end. An event older than the plot says nothing about this route."""
        rec = self._routes.get(which)
        if not rec or not system:
            return False
        if when and str(when) < str(rec.get("plotted") or ""):
            return False
        if _norm(system) != _norm(rec["jumps"][-1].get("name")):
            return False
        return self.clear(which)

    @staticmethod
    def index_of(rec: dict, system: str) -> int | None:
        target = _norm(system)
        if not target:
            return None
        for i, j in enumerate(rec.get("jumps") or []):
            if _norm(j.get("name")) == target:
                return i
        return None


def which_for(state, carrier_id=None, carrier_type: str = "") -> str | None:
    """Fleet or squadron, from an event's CarrierID or CarrierType."""
    if carrier_id is not None:
        for w in WHICH:
            c = carrier(state, w)
            if c and str(c.get("carrier_id", "")) == str(carrier_id):
                return w
    t = str(carrier_type or "")
    if t == "SquadronCarrier":
        return SQUADRON
    if t == "FleetCarrier":
        return FLEET
    return None


#: A waypoint row's action: copy its system name ("copy:<name>").
COPY_ACTION = "copy"


def summary_rows(rec: dict, at: str) -> list[tuple]:
    """The head of a carrier route: what, where it is, what is next."""
    from core.ui_helpers import carrier_route_summary
    s = carrier_route_summary({"jumps": rec.get("jumps") or []})
    jumps = rec.get("jumps") or []
    idx = CarrierRoutes.index_of(rec, at)
    rows: list[tuple] = [("hdr", rec.get("name") or "Carrier route")]
    rows.append(("kv", "Route", f"{rec.get('from') or jumps[0].get('name')} → "
                               f"{rec.get('to') or jumps[-1].get('name')}"))
    rows.append(("kv", "Jumps", f"{s['jumps']} · {s['distance_ly']:,.0f} ly"))
    if idx is None:
        where = f"[yellow]{at} — not on this route[/yellow]" if at else "unknown"
        rows.append(("kv", "Carrier at", where))
        rows.append(("kv", "Next jump", str(jumps[1].get("name")) if len(jumps) > 1 else "—"))
    else:
        rows.append(("kv", "Carrier at", f"{at} ({idx} of {len(jumps) - 1})"))
        nxt = jumps[idx + 1].get("name") if idx + 1 < len(jumps) else ""
        rows.append(("kv", "Next jump", str(nxt) if nxt else "[green]arrived[/green]"))
    if s["restocks"]:
        rows.append(("text", f"[yellow]{s['restocks']} restock stop(s)[/yellow]"))
    plotted = str(rec.get("plotted") or "")
    if plotted:
        rows.append(("kv", "Plotted", plotted.replace("T", " ").rstrip("Z") + " UTC"))
    return rows


def rows(core, which: str) -> list[tuple]:
    """A carrier tab's standing rows: its stored route with the carrier's
    place on it, or a line saying there is none."""
    from core.ui_helpers import carrier_route_rows
    nav = (getattr(core, "_plugins", None) or {}).get("navigation")
    store = getattr(nav, "carrier_routes", None)
    rec = store.get(which) if store is not None else None
    if not rec:
        return [("text", "[dim]No route stored for this carrier.[/dim]")]
    at = position(core, which)["system"]
    out = summary_rows(rec, at)
    out.append(("hdr", "Waypoints"))
    idx = CarrierRoutes.index_of(rec, at)
    jumps = rec["jumps"]
    for i, (label, value) in enumerate(carrier_route_rows({"jumps": jumps})):
        if idx is not None and i == idx:
            label = f"► {label.strip()}"
        elif idx is not None and i < idx:
            label = f"[dim]{label}[/dim]"
        name = str(jumps[i].get("name") or "")
        out.append(("kv", label, value, "", f"{COPY_ACTION}:{name}" if name else ""))
    return out

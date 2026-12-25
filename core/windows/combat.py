"""core/windows/combat.py — The Combat role in a ship: this session's ship
combat, from the combat component's figures kept apart by mode.

    Session        kills, bounties, bonds, rates, losses, interdictions,
                   kills by ship type, victim faction and system, crimes
    Recent kills   the latest kills, newest first

``surface_rows(core, mode)`` gives the same for the SRV or on foot, drawn in
the Surface panel's Combat mode.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from core.windows import R, Tab, cr as _cr

#: Minutes counted as recent for the kill rate now.
RECENT_MIN = 15


def _plugin(core):
    return (getattr(core, "_plugins", None) or {}).get("combat")


def _bucket(core, mode: str) -> dict | None:
    p = _plugin(core)
    return (getattr(p, "by_mode", None) or {}).get(mode) if p is not None else None


def _hours(core) -> float:
    p = _plugin(core)
    try:
        return float(p._duration_seconds()) / 3600 if p is not None else 0.0
    except Exception:
        return 0.0


def _rate(n, hours: float) -> str:
    return f"{n / hours:,.1f} /hr" if hours > 0 else "—"


def _gap(times) -> str:
    if len(times) < 2:
        return "—"
    secs = (times[-1] - times[0]).total_seconds() / (len(times) - 1)
    return f"{int(secs // 60)} m {int(secs % 60):02d} s"


def _recent(times, now=None) -> int:
    if not times:
        return 0
    now = now or datetime.now(times[-1].tzinfo or timezone.utc)
    since = now - timedelta(minutes=RECENT_MIN)
    return sum(1 for t in times if t >= since)


def _table(title: str, label: str, heads, rows, limit: int | None = None) -> list:
    rows = list(rows)[:limit] if limit else list(rows)
    if not rows:
        return []
    widths = [max([len(h)] + [len(str(r[1][i])) for r in rows]) for i, h in enumerate(heads)]
    return ([R.hdr(title), R.table(label, list(zip(heads, widths)))]
            + [R.cells(str(k), [str(v) for v in vals]) for k, vals in rows])


def _by_count(d: dict) -> list:
    return sorted(d.items(), key=lambda kv: (-kv[1], str(kv[0])))


def _kills_rows(b: dict, hours: float, now=None) -> list:
    rows = []
    kills = b["kills"] + b["bonds"]
    rows.append(R.kv("Kills", f"{kills:,}  {_rate(kills, hours)}", "val highlight"))
    if b["bounty"]:
        per = f"  {_cr(b['bounty'] / hours)} /hr" if hours > 0 else ""
        rows.append(R.kv("Bounties earned", f"{_cr(b['bounty'])}{per}"))
    if b["bonds"]:
        rows.append(R.kv("Combat bonds", f"{b['bonds']:,}  {_cr(b['bond_cr'])}"))
    times = sorted(b["times"])
    if len(times) > 1:
        rows.append(R.kv("Average between kills", _gap(times)))
    recent = _recent(times, now)
    if times:
        rows.append(R.kv(f"Last {RECENT_MIN} minutes",
                         f"{recent:,}  {recent * 60 / RECENT_MIN:,.1f} /hr"))
    if b["largest"]:
        rows.append(R.kv("Largest bounty", f"{_cr(b['largest'][0])}  {b['largest'][1]}"))
    return rows


def session(core, now=None) -> Tab:
    b = _bucket(core, "ship")
    if b is None:
        return Tab("session", "Session", [R.text("Combat not loaded", "dim")])
    p = _plugin(core)
    hours = _hours(core)
    rows: list = [R.hdr("Ship combat this session")] + _kills_rows(b, hours, now)
    if getattr(p, "redeemed", 0):
        rows.append(R.kv("Bounty vouchers redeemed", _cr(p.redeemed)))
    rows.append(R.kv("Ships lost", f"{b['deaths']:,}" + (f"  rebuy {_cr(b['rebuy'])}"
                                                          if b["rebuy"] else ""),
                     "val health-crit" if b["deaths"] else "val"))
    if getattr(p, "fighter_losses", 0):
        rows.append(R.kv("Fighters lost", f"{p.fighter_losses:,}"))
    i = b["interdicted"]
    if i.get("submitted") or i.get("fought"):
        rows.append(R.kv("Interdicted", f"submitted {i.get('submitted', 0)}, "
                         f"fought {i.get('fought', 0)}, escaped {i.get('escaped', 0)}"))
    if i.get("made") or i.get("made_failed"):
        rows.append(R.kv("Interdictions made", f"{i.get('made', 0)}, "
                         f"{i.get('made_failed', 0)} failed"))
    if not (b["kills"] or b["bonds"] or b["deaths"] or i):
        rows.append(R.text("No ship combat yet this session", "dim"))
    rows += _table("Kills by ship type", "Ship", ("Kills", "Bounties"),
                   [(k, [f"{v:,}", _cr(b["type_cr"].get(k, 0))]) for k, v in _by_count(b["types"])],
                   15)
    rows += _table("Victim factions", "Faction", ("Kills",),
                   [(k, [f"{v:,}"]) for k, v in _by_count(b["factions"])], 10)
    if len(b["systems"]) > 1:
        rows += _table("Kills by system", "System", ("Kills",),
                       [(k, [f"{v:,}"]) for k, v in _by_count(b["systems"])], 10)
    rows += _table("Crimes", "Crime", ("Count",),
                   [(_crime(k), [f"{v:,}"]) for k, v in _by_count(b["crimes"])])
    return Tab("session", "Session", rows)


def recent(core) -> Tab:
    b = _bucket(core, "ship")
    log = list(reversed((b or {}).get("log") or []))[:25]
    if not log:
        return Tab("recent", "Recent kills", [R.text("No ship kills yet this session", "dim")])
    rows = _table("Recent kills", "Time", ("Ship", "Bounty", "Faction"),
                  [((w.strftime("%H:%M:%S") if w else "—"), [t, _cr(v), f])
                   for w, t, v, f in log])
    return Tab("recent", "Recent kills", rows)


def tabs(core) -> list[Tab]:
    return [session(core), recent(core)]


def surface_rows(core, mode: str, now=None) -> list:
    """This session's combat in the SRV ("srv") or on foot ("foot")."""
    b = _bucket(core, mode)
    if b is None or not (b["kills"] or b["bonds"] or b["deaths"] or b["crimes"]):
        return []
    rows: list = [R.hdr("This session " + ("on foot" if mode == "foot" else "in the SRV"))]
    rows += _kills_rows(b, _hours(core), now)
    rows.append(R.kv("Deaths" if mode == "foot" else "SRVs lost", f"{b['deaths']:,}",
                     "val health-crit" if b["deaths"] else "val"))
    rows += _table("Kills by type", "Type" if mode == "foot" else "Target", ("Kills",),
                   [(k, [f"{v:,}"]) for k, v in _by_count(b["types"])])
    if mode == "foot":
        rows += _table("Kills by suit grade", "Suit grade", ("Kills",),
                       [((f"Grade {k}" if k else "No suit grade given"), [f"{v:,}"])
                        for k, v in sorted(b["grades"].items(), key=lambda kv: (kv[0] == 0, kv[0]))])
    rows += _table("Crimes", "Crime", ("Count",),
                   [(_crime(k), [f"{v:,}"]) for k, v in _by_count(b["crimes"])])
    return rows


def _crime(kind: str) -> str:
    import re
    k = str(kind).replace("onFoot_", "").replace("_hulldamage", " (hull damage)")
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", k).capitalize()

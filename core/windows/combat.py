"""core/windows/combat.py — The Combat role in a ship: this session's ship
combat, from the combat component's figures kept apart by mode.

    Session        kills, bounties, bonds, rates, losses, interdictions,
                   kills by ship type, victim faction and system, crimes;
                   then on-foot combat in brief
    Recent kills   the latest kills for bounties, then for combat bonds, newest first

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


def _table(title: str, label: str, heads, rows, limit: int | None = None,
           beside: bool = False) -> list:
    from core.windows import table_rows
    return table_rows(title, label, heads, rows, limit, beside)


def _by_count(d: dict) -> list:
    return sorted(d.items(), key=lambda kv: (-kv[1], str(kv[0])))


def _tiles(b: dict, hours: float, lost: str, lost_label: str) -> tuple:
    kills = b["kills"] + b["bonds"]
    per = f" · {_cr(b['bounty'] / hours)} /hr" if hours > 0 and b["bounty"] else ""
    times = sorted(b["times"])
    return R.tiles([
        (f"{kills:,} · {_rate(kills, hours)}", "Kills"),
        (f"{_cr(b['bounty'])}{per}", "Bounties earned"),
        (_gap(times), "Average between kills"),
        (lost, lost_label),
    ])


def _detail_rows(b: dict, now=None) -> list:
    rows = []
    times = sorted(b["times"])
    if times:
        recent = _recent(times, now)
        rows.append(R.kv(f"Last {RECENT_MIN} minutes",
                         f"{recent:,}  {recent * 60 / RECENT_MIN:,.1f} /hr"))
    if b["largest"]:
        rows.append(R.kv("Largest bounty", f"{_cr(b['largest'][0])}  {b['largest'][1]}"))
    if b["bonds"]:
        rows.append(R.kv("Combat bonds", f"{b['bonds']:,}  {_cr(b['bond_cr'])}"))
    return rows


def session(core, now=None) -> Tab:
    b = _bucket(core, "ship")
    if b is None:
        return Tab("session", "Session", [R.text("Combat not loaded", "dim")])
    p = _plugin(core)
    hours = _hours(core)
    lost = f"{b['deaths']:,} · {getattr(p, 'fighter_losses', 0):,}"
    rows: list = [_tiles(b, hours, lost, "Ships · fighters lost")]
    i = b["interdicted"]
    if not (b["kills"] or b["bonds"] or b["deaths"] or i):
        rows.append(R.text("No ship combat yet this session", "dim"))
    rows.append(R.hdr("This session"))
    rows += _detail_rows(b, now)
    rows.append(R.kv("Bounty vouchers redeemed", _cr(getattr(p, "redeemed", 0))))
    if b["rebuy"]:
        rows.append(R.kv("Rebuy", _cr(b["rebuy"])))
    if i:
        rows.append(R.hdr("Interdictions"))
        rows.append(R.kv("Submitted", f"{i.get('submitted', 0):,}"))
        rows.append(R.kv("Fought", f"{i.get('fought', 0):,}"))
        rows.append(R.kv("Escaped", f"{i.get('escaped', 0):,}"))
        rows.append(R.kv("Made", f"{i.get('made', 0):,}, {i.get('made_failed', 0)} failed"))
    rows += _table("Kills by ship type", "Ship", ("Kills", "Bounties"),
                   [(k, [f"{v:,}", _cr(b["type_cr"].get(k, 0))], v)
                    for k, v in _by_count(b["types"])], 15)
    rows += _table("Victim factions", "Faction", ("Kills",),
                   [(k, [f"{v:,}"], v) for k, v in _by_count(b["factions"])], 10, beside=True)
    if len(b["systems"]) > 1:
        rows += _table("Kills by system", "System", ("Kills",),
                       [(k, [f"{v:,}"], v) for k, v in _by_count(b["systems"])], 10)
    rows += _table("Crimes", "Crime", ("Count",),
                   [(_crime(k), [f"{v:,}"]) for k, v in _by_count(b["crimes"])])
    rows += _foot_summary(_bucket(core, "foot"))
    return Tab("session", "Session", rows)


def _foot_summary(f: dict | None) -> list:
    """On-foot combat, kept apart from the ship's, for reading from the ship."""
    if not f or not (f["kills"] or f["bonds"] or f["deaths"] or f["crimes"]):
        return []
    rows = [R.hdr("On foot this session"),
            R.kv("Kills", f"{f['kills'] + f['bonds']:,}"),
            R.kv("Bounties earned", _cr(f["bounty"]))]
    if f["bonds"]:
        rows.append(R.kv("Combat bonds", f"{f['bonds']:,}  {_cr(f['bond_cr'])}"))
    rows.append(R.kv("Deaths", f"{f['deaths']:,}"))
    if f["crimes"]:
        rows.append(R.kv("Crimes", f"{sum(f['crimes'].values()):,}"))
    rows += _table("Kills on foot by type", "Type", ("Kills",),
                   [(k, [f"{v:,}"], v) for k, v in _by_count(f["types"])], 10)
    return rows


def _when(w) -> str:
    return w.strftime("%H:%M:%S") if w else "—"


def _bond_rows(b: dict, limit: int = 25) -> list:
    """Combat zone kills, newest first: the bond, who paid it, who died."""
    log = list(reversed(b.get("bond_log") or []))[:limit]
    return _table("Combat zone kills", "Time", ("Bond", "For", "Against"),
                  [(_when(w), [_cr(v), f, a]) for w, v, f, a in log])


def recent(core) -> Tab:
    b = _bucket(core, "ship") or {}
    log = list(reversed(b.get("log") or []))[:25]
    rows = _table("Recent kills", "Time", ("Ship", "Bounty", "Faction"),
                  [(_when(w), [t, _cr(v), f]) for w, t, v, f in log])
    rows += _bond_rows(b)
    if not rows:
        rows = [R.text("No ship kills yet this session", "dim")]
    return Tab("recent", "Recent kills", rows)


def tabs(core) -> list[Tab]:
    return [session(core), recent(core)]


def surface_rows(core, mode: str, now=None) -> list:
    """This session's combat in the SRV ("srv") or on foot ("foot")."""
    b = _bucket(core, mode)
    if b is None or not (b["kills"] or b["bonds"] or b["deaths"] or b["crimes"]):
        return []
    foot = mode == "foot"
    rows: list = [_tiles(b, _hours(core), f"{b['deaths']:,}", "Deaths" if foot else "SRVs lost")]
    rows.append(R.hdr("This session " + ("on foot" if foot else "in the SRV")))
    rows += _detail_rows(b, now)
    rows += _table("Kills by type", "Type" if foot else "Target", ("Kills",),
                   [(k, [f"{v:,}"], v) for k, v in _by_count(b["types"])])
    if foot:
        rows += _table("Kills by suit grade", "Suit grade", ("Kills",),
                       [((f"Grade {k}" if k else "No suit grade given"), [f"{v:,}"], v)
                        for k, v in sorted(b["grades"].items(), key=lambda kv: (kv[0] == 0, kv[0]))],
                       beside=True)
    rows += _bond_rows(b, 10)
    rows += _table("Crimes", "Crime", ("Count",),
                   [(_crime(k), [f"{v:,}"]) for k, v in _by_count(b["crimes"])])
    return rows


def _crime(kind: str) -> str:
    import re
    k = str(kind).replace("onFoot_", "").replace("_hulldamage", " (hull damage)")
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", k).capitalize()

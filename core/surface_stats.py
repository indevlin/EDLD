"""core/surface_stats.py — What the survey's own records say about deposits.

    one-stop groups   deposits close enough together to work from one place
    refill            when a worked-out site may be back, and when it is taken
                      as refilled
    tons              tons mined this cycle and an estimate of what is left
    grounds           how often each commodity turns up on each kind of body

Every figure here is an estimate and is labelled as one where it is shown. The
refill and tonnage figures start from field reports and give way to the
commander's own measurements as cycles are completed.

No Qt, no Textual.
"""

from __future__ import annotations

import math
from datetime import date, timedelta
from typing import Iterable, Optional

from core.rig_plan import local_frame

# ── One-stop groups ───────────────────────────────────────────────────────────

#: Deposits within this of one point can be worked without moving the ship.
GROUP_RADIUS_M = 1250.0
GROUP_RADIUS_RANGE = (500.0, 2500.0)
#: A group needs this many rigs; failing any, this many.
GROUP_MIN_RIGS = 5
GROUP_FALLBACK_RIGS = 4
GROUP_COUNT = 3


def _rigs(d: dict) -> int:
    try:
        return max(1, int(d.get("rigs") or 1))
    except (TypeError, ValueError):
        return 1


def groups(deposits: Iterable[dict], body_radius_m: float,
           radius_m: float = GROUP_RADIUS_M, count: int = GROUP_COUNT) -> list[dict]:
    """The best groups of deposits within ``radius_m`` of one point.

    Deposits worked out (``depleted`` true) are left out. A deposit with no rig
    count counts as one rig. Candidate centres are every deposit and every
    midpoint of two; the richest is taken, its members removed, and so on.
    Each group: ``{"centre": (lat, lon), "rigs", "members": [deposit ids],
    "spread_m"}``, richest first.
    """
    live = [d for d in deposits if not d.get("depleted")
            and d.get("latitude") is not None and d.get("longitude") is not None]
    if not live or not body_radius_m:
        return []
    lat0 = sum(d["latitude"] for d in live) / len(live)
    lon0 = sum(d["longitude"] for d in live) / len(live)
    to_xy, to_ll = local_frame(lat0, lon0, body_radius_m)
    pts = [(to_xy(d["latitude"], d["longitude"]), d) for d in live]

    for need in (GROUP_MIN_RIGS, GROUP_FALLBACK_RIGS):
        left = list(pts)
        found: list[dict] = []
        while left and len(found) < count:
            cands = [p for p, _d in left]
            cands += [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                      for i, (a, _da) in enumerate(left) for (b, _db) in left[i + 1:]
                      if math.hypot(a[0] - b[0], a[1] - b[1]) <= 2 * radius_m]
            best = None
            for c in cands:
                members = [(p, d) for p, d in left
                           if math.hypot(p[0] - c[0], p[1] - c[1]) <= radius_m]
                rigs = sum(_rigs(d) for _p, d in members)
                spread = max(math.hypot(p[0] - c[0], p[1] - c[1]) for p, _d in members)
                key = (rigs, -spread)
                if best is None or key > best[0]:
                    best = (key, c, members)
            if best is None or best[0][0] < need:
                break
            (_rigs_n, neg_spread), c, members = best
            found.append({"centre": to_ll(*c), "rigs": _rigs_n,
                          "members": [d.get("deposit_id") for _p, d in members],
                          "spread_m": -neg_spread})
            ids = {id(d) for _p, d in members}
            left = [(p, d) for p, d in left if id(d) not in ids]
        if found:
            return found
    return []


# ── Refill ────────────────────────────────────────────────────────────────────

#: From this many days after a site was worked out it may be back, at Low.
MAY_BE_BACK_DAYS = 14
#: After this many it is taken as refilled. Field reports put first returns
#: between eleven days (partly) and about forty (High).
REFILL_DAYS = 40


def _day(raw: str) -> Optional[date]:
    try:
        return date.fromisoformat(str(raw or "")[:10])
    except ValueError:
        return None


def refill_state(depleted_on: str, today: Optional[date] = None) -> str:
    """'' (no depletion, or refilled), 'empty', or 'may be back'."""
    d = _day(depleted_on)
    if d is None:
        return ""
    age = ((today or date.today()) - d).days
    if age >= REFILL_DAYS:
        return ""
    return "may be back" if age >= MAY_BE_BACK_DAYS else "empty"


def may_be_back_on(depleted_on: str) -> str:
    d = _day(depleted_on)
    return (d + timedelta(days=MAY_BE_BACK_DAYS)).isoformat() if d else ""


# ── Tons ──────────────────────────────────────────────────────────────────────

#: Tons a rig position yields over a full cycle, by density, from field
#: reports of sites mined from High to empty. Lower density yields more tons:
#: the fragments are smaller and more of them come off a rig.
TONS_PER_RIG = {"High": (110, 175), "Medium": (220, 350), "Low": (330, 525)}

#: Own measurements this close together are taken as a band of ± this share.
OWN_BAND = 0.15


def per_rig(density: str, measured: Optional[dict] = None) -> Optional[tuple[float, float, str]]:
    """(low, high, source) tons per rig for a density: the commander's own
    measured average when there is one, the field range otherwise."""
    m = (measured or {}).get(density)
    if m and m.get("cycles"):
        avg = float(m["per_rig"])
        return avg * (1 - OWN_BAND), avg * (1 + OWN_BAND), "measured"
    band = TONS_PER_RIG.get(density)
    if band is None:
        return None
    return float(band[0]), float(band[1]), "field"


def tons_left(rigs, density: str, mined: int, measured: Optional[dict] = None
              ) -> Optional[tuple[int, int, str]]:
    """(low, high, source) tons still in a site, or None without rigs and
    density."""
    try:
        n = int(rigs)
    except (TypeError, ValueError):
        return None
    band = per_rig(density, measured)
    if n <= 0 or band is None:
        return None
    lo, hi, src = band
    return (max(0, int(round(n * lo - mined))), max(0, int(round(n * hi - mined))), src)


def measured_per_rig(cycles: Iterable[dict]) -> dict:
    """Own tons per rig by density, from cycles that ran from a full site to
    empty: ``{density: {"per_rig", "cycles"}}``."""
    acc: dict[str, list[float]] = {}
    for c in cycles:
        if not c.get("complete") or not c.get("rigs") or not c.get("density"):
            continue
        acc.setdefault(c["density"], []).append(c["tons"] / float(c["rigs"]))
    return {k: {"per_rig": sum(v) / len(v), "cycles": len(v)} for k, v in acc.items()}


# ── Grounds ───────────────────────────────────────────────────────────────────

GROUND_LABEL = {
    "metal-rich": "Metal-rich body",
    "high-metal": "High metal content body",
    "rocky": "Rocky body",
    "rocky:metallic magma": "Rocky body, metallic magma",
    "rocky:rocky magma": "Rocky body, rocky magma",
    "rocky:silicate magma": "Rocky body, silicate magma",
    "rocky:silicate geysers": "Rocky body, silicate vapour geysers",
    "rocky:other": "Rocky body, other volcanism",
    "rocky-ice": "Rocky ice body",
    "icy": "Icy body",
}


def ground(planet_class: str, volcanism: str = "") -> str:
    """A body's ground: its class, and for a rocky body its volcanism."""
    pc = (planet_class or "").lower()
    v = (volcanism or "").lower()
    if "metal rich" in pc or "metal-rich" in pc:
        return "metal-rich"
    if "high metal" in pc:
        return "high-metal"
    if "rocky ice" in pc:
        return "rocky-ice"
    if "icy" in pc:
        return "icy"
    if "rocky" in pc:
        if not v or "no volcanism" in v:
            return "rocky"
        if "metallic magma" in v:
            return "rocky:metallic magma"
        if "rocky magma" in v:
            return "rocky:rocky magma"
        if "silicate magma" in v:
            return "rocky:silicate magma"
        if "silicate vapour" in v or "silicate geyser" in v:
            return "rocky:silicate geysers"
        return "rocky:other"
    return ""


def ground_odds(deposits: Iterable[dict]) -> dict:
    """How often each commodity is found on each ground.

    ``deposits`` carry ``planet_class``, ``volcanism``, ``system_address``,
    ``body_id`` and ``commodity``. Returns ``{ground: {"bodies", "sites",
    "commodities": [(commodity, name, sites, share_of_bodies), …]}}``, most
    often found first. Share of bodies: of the bodies of that ground with any
    deposit recorded, how many have this commodity.
    """
    by: dict[str, dict] = {}
    for d in deposits:
        g = ground(d.get("planet_class", ""), d.get("volcanism", ""))
        if not g:
            continue
        e = by.setdefault(g, {"bodies": set(), "sites": 0, "c": {}})
        body = (d.get("system_address"), d.get("body_id"))
        e["bodies"].add(body)
        e["sites"] += 1
        sym = d.get("commodity", "")
        c = e["c"].setdefault(sym, {"name": d.get("commodity_display") or sym,
                                    "sites": 0, "bodies": set()})
        c["sites"] += 1
        c["bodies"].add(body)
    out = {}
    for g, e in by.items():
        n = len(e["bodies"])
        coms = sorted(((sym, c["name"], c["sites"], len(c["bodies"]) / n)
                       for sym, c in e["c"].items()), key=lambda t: (-t[3], -t[2], t[1]))
        out[g] = {"bodies": n, "sites": e["sites"], "commodities": coms}
    return out


"""core/best_route.py — the quickest route to a system, of the ways Spansh plots.

Tried at once, each on its own thread:

    exact            Spansh's exact plotter with the ship's own drive
    exact+boosts     the same, using neutron and white-dwarf supercharges
    neutron          the neutron router, efficiency 60

The route with the fewest jumps wins, the shorter on a tie. Without a Loadout
the exact plotter is not available and the plain FSD search stands in for it.

    best(core, here, to, rng) → {"result", "kind", "plot", "tried"} or {"_error", "tried"}
"""
from __future__ import annotations

import threading

NEUTRON_EFFICIENCY = 60


def _jumps(result: dict) -> int:
    rows = result.get("system_jumps") or []
    n = result.get("total_jumps")
    if n:
        return int(n)
    total = 0
    for i, r in enumerate(rows):
        try:
            total += int(r.get("jumps") if r.get("jumps") is not None else (1 if i else 0))
        except (TypeError, ValueError):
            total += 1 if i else 0
    return total


def _distance(result: dict) -> float:
    try:
        return float(result.get("distance") or 0.0)
    except (TypeError, ValueError):
        return 0.0


def best(core, here: str, to: str, rng: float) -> dict:
    sp = (getattr(core, "_plugins", None) or {}).get("spansh")
    if sp is None:
        return {"_error": "Spansh is not loaded.", "tried": []}
    ways = [
        ("exact", "fsd", lambda: sp.plot_fsd_route(here, to, rng, False),
         {"kind": "fsd", "to": to, "range": rng, "neutrons": False}),
        ("exact+boosts", "fsd", lambda: sp.plot_fsd_route(here, to, rng, True),
         {"kind": "fsd", "to": to, "range": rng, "neutrons": True}),
        ("neutron", "neutron", lambda: sp.plot_neutron_route(here, to, rng, NEUTRON_EFFICIENCY),
         {"kind": "neutron", "to": to, "range": rng, "efficiency": NEUTRON_EFFICIENCY}),
    ]
    results: dict[str, object] = {}

    def run(name, fn):
        try:
            results[name] = fn()
        except Exception as exc:
            results[name] = {"_error": f"{type(exc).__name__}: {exc}"}

    threads = [threading.Thread(target=run, args=(name, fn), daemon=True,
                                name=f"best-route-{name}") for name, _k, fn, _p in ways]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    tried, good = [], []
    for name, kind, _fn, plot in ways:
        r = results.get(name)
        if isinstance(r, dict) and not r.get("_error") and (r.get("system_jumps") or []):
            n = _jumps(r)
            tried.append((name, n, ""))
            good.append(((n, _distance(r)), name, kind, r, plot))
        else:
            why = (r or {}).get("_error") if isinstance(r, dict) else "no route"
            tried.append((name, None, str(why or "no route")))
    if not good:
        return {"_error": "; ".join(f"{n}: {w}" for n, _j, w in tried) or "no route",
                "tried": tried}
    good.sort(key=lambda g: g[0])
    _score, name, kind, result, plot = good[0]
    if kind == "neutron":
        result["efficiency"] = NEUTRON_EFFICIENCY
    return {"result": result, "kind": kind, "plot": plot, "chosen": name, "tried": tried}


def tried_text(tried: list) -> str:
    """"exact 41 · exact+boosts 29 · neutron failed"."""
    return " · ".join(f"{n} {j}" if j is not None else f"{n} failed" for n, j, _w in tried)

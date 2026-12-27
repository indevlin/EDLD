"""core/window_names.py — The windows every front end draws, by name.

A window's name is how EDCARS's sections (core/edcars.py) place it and how
each front end finds its block; the display name is how a fault in it is
reported.
"""
from __future__ import annotations

BLOCK_DISPLAY = {
    "exploration":  "Exploration / Exobiology",
    "navigation":   "Navigation",
    "ship_info":    "Ship",
    "career":       "Statistics",
    "objectives":   "Objectives",
    "mining":       "Mining",
    "surface":      "Surface",
    "trade":        "Trade",
    "combat":       "Combat",
    "outlaw":       "Outlaw",
    "engineering":  "Engineering",
    "commander":    "Commander",
    "status":       "Crew / Alerts",
}


def block_display(block: str) -> str:
    return BLOCK_DISPLAY.get(block, block)

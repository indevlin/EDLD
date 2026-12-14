"""core/balance.py — the commander's credit balance, newest report wins.

Status.json, the journal's LoadGame and Commander events and Frontier's
profile all report it. Each report carries the moment it was true; one older
than the balance held is ignored, so replaying the journal at start-up cannot
put back an earlier LoadGame's figure over Status.json's.
"""

from __future__ import annotations

import time
from datetime import datetime

#: The profile's balance carries no time: it fills in only when nothing else has.
UNDATED = 0.0


def epoch(timestamp) -> float:
    """A journal or Status.json timestamp as epoch seconds; now if missing."""
    try:
        return datetime.fromisoformat(str(timestamp).replace("Z", "+00:00")).timestamp()
    except (ValueError, TypeError):
        return time.time()


def note(state, value, at: float) -> bool:
    """Take ``value`` as the balance if it is no older than the one held."""
    if value is None:
        return False
    try:
        amount = float(value)
    except (TypeError, ValueError):
        return False
    if at < (getattr(state, "assets_balance_ts", None) or UNDATED):
        return False
    state.assets_balance = amount
    state.assets_balance_ts = at
    return True

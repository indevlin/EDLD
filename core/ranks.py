"""core/ranks.py — the commander's ranks, from the journal or from Frontier.
"""
from __future__ import annotations

#: Journal key → the companion API's key, as data/ranks.CAPI_RANK_SKILLS names them.
_KEYS = {"Combat": "combat", "Trade": "trade", "Explore": "explore", "CQC": "cqc",
         "Soldier": "soldier", "Exobiologist": "exobiologist",
         "Federation": "federation", "Empire": "empire"}


def apply(state, event: dict) -> None:
    """A Rank, Progress or Promotion event into ``state``."""
    from data.ranks import RANK_NAMES
    ev = event.get("event")
    values = {_KEYS[k]: int(v) for k, v in event.items()
              if k in _KEYS and isinstance(v, (int, float))}
    if ev == "Rank":
        state.journal_ranks = values
        if "combat" in values and 0 <= values["combat"] < len(RANK_NAMES):
            state.pilot_rank = RANK_NAMES[values["combat"]]
    elif ev == "Progress":
        state.journal_rank_progress = values
        if "combat" in values:
            state.pilot_rank_progress = values["combat"]
    elif ev == "Promotion" and values:
        # The new rank; its progress is unknown until the next Progress.
        state.journal_ranks = {**(getattr(state, "journal_ranks", None) or {}), **values}
        state.journal_rank_progress = {k: v for k, v in (getattr(state, "journal_rank_progress", None) or {}).items()
                                       if k not in values}
        if "combat" in values:
            if 0 <= values["combat"] < len(RANK_NAMES):
                state.pilot_rank = RANK_NAMES[values["combat"]]
            state.pilot_rank_progress = None


#: The progress cell at a rank's top: the width of "100%", in dashes.
MAXED = "----"


def _progress(state, key: str, idx: int) -> int | None:
    """Progress in the rank shown. Frontier's profile has none, so with its
    ranks the journal's is used, only where the journal has the same rank."""
    if getattr(state, "capi_ranks", None):
        capi = getattr(state, "capi_progress", None) or {}
        if key in capi:
            return capi[key]
        if (getattr(state, "journal_ranks", None) or {}).get(key) != idx:
            return None
    return (getattr(state, "journal_rank_progress", None) or {}).get(key)


def cells(state) -> list[tuple[str, str, str]]:
    """(label, rank name, progress) for each rank known, in the game's order.
    Progress is "72%", MAXED at the top rank, or "" when not known."""
    from data.ranks import CAPI_RANK_SKILLS
    ranks = getattr(state, "capi_ranks", None) or getattr(state, "journal_ranks", None) or {}
    out = []
    for key, label, table in CAPI_RANK_SKILLS:
        idx = ranks.get(key)
        if idx is None:
            continue
        name = table[idx] if 0 <= idx < len(table) else str(idx)
        if idx == len(table) - 1:
            pct = MAXED
        else:
            prog = _progress(state, key, idx)
            pct = f"{prog}%" if prog is not None else ""
        out.append((label, name, pct))
    return out


def rows(state) -> list[tuple[str, str]]:
    """(label, "Rank name  +72%") for each rank known; the name alone at the
    top rank or when progress is not known."""
    return [(label, f"{name}  +{pct}" if pct and pct != MAXED else name) for label, name, pct in cells(state)]


def table(state) -> list:
    """The ranks as window rows: label, rank and progress in three columns."""
    from core.windows import R
    c = cells(state)
    if not c:
        return []
    w1 = max(len("Rank"), *(len(n) for _, n, _ in c))
    w2 = max(len("Progress"), *(len(p) for _, _, p in c))
    return [R.table("", [("Rank", w1), ("Progress", w2)])] + [R.cells(label, [name, pct]) for label, name, pct in c]


def combat_rank_text(state) -> str:
    """The combat rank as "Expert +16%", or "" before Rank and Progress.

    The game writes LoadGame before Rank and Progress, so on the first
    LoadGame of a run neither is known yet.
    """
    if state.pilot_rank is None:
        return ""
    if state.pilot_rank_progress is None:
        return str(state.pilot_rank)
    return f"{state.pilot_rank} +{state.pilot_rank_progress}%"

"""core/display.py — EDCARS DISPLAY: how a window's rows are drawn inside its
frame, whatever the console and theme.

    List     the rows one under another, as they always were
    Panels   figure tiles, each heading's rows in a panel of its own, two
             panels side by side only where the window declares them a pair
             (R.hdr(..., beside=True)), and bars beside table rows

``blocks(rows)`` groups a window's rows for Panels; ``list_rows(rows)`` turns
the rows Panels alone draws into List's. Every front end draws from these, so
the grouping is the same on the desktop, in the terminal and, from the wire,
on EDAM.
"""
from __future__ import annotations

from typing import Optional

from core.windows import is_beside, is_indented, is_nested

#: The ``[UI]`` key that holds the choice.
DISPLAY_KEY = "Display"
LIST = "list"
PANELS = "panels"
DISPLAYS: tuple[tuple[str, str], ...] = ((LIST, "List"), (PANELS, "Panels"))
DISPLAY_NAMES = dict(DISPLAYS)

#: Narrowest a panel is drawn, in pixels on the desktop and cells in the
#: terminal; a pair narrower than two of them is drawn one above the other.
PANEL_MIN_PX = 300
PANEL_MIN_CELLS = 42


def display_of(ui_cfg: Optional[dict]) -> str:
    """The configured display, List for anything unrecognized."""
    raw = str((ui_cfg or {}).get(DISPLAY_KEY, LIST) or LIST).strip().lower()
    return raw if raw in DISPLAY_NAMES else LIST


def list_rows(rows) -> list:
    """``rows`` as List draws them: tiles become label and value rows."""
    out = []
    for row in rows or []:
        if row and row[0] == "tiles":
            out += [("kv", caption, value, classes) for value, caption, classes in row[1]]
        else:
            out.append(row)
    return out


def blocks(rows) -> list[tuple]:
    """``rows`` as Panels draws them, in order:

        ("rows", [row, …])            rows before the first heading
        ("tiles", [(value, caption, classes), …])
        ("panel", [row, …])           a heading and the rows under it
        ("pair", [row, …], [row, …])  two panels declared to sit together

    A heading marked beside pairs with the panel just before it, if that one
    is a panel not already paired; otherwise it is a panel on its own, the
    full width: a panel is never placed beside another to fill a gap. A
    heading marked nested holds only the indented rows after it: the first
    row at the margin, such as the next body after a body's biology, starts
    the rows after the panel."""
    out: list[tuple] = []
    into: list | None = None             # the list taking rows now
    nested = False                       # into is a nested heading's panel
    for row in rows or []:
        if not row:
            continue
        kind = row[0]
        if kind == "tiles":
            # A heading with nothing under it before the tiles heads them, a
            # line of its own rather than an empty panel.
            if out and out[-1][0] == "panel" and len(out[-1][1]) == 1:
                out[-1] = ("rows", out[-1][1])
            out.append(("tiles", list(row[1])))
            into, nested = None, False
        elif kind in ("hdr", "toggle"):
            into = [row]
            nested = is_nested(row)
            if is_beside(row) and out and out[-1][0] == "panel":
                out[-1] = ("pair", out[-1][1], into)
            else:
                out.append(("panel", into))
        else:
            if nested and not is_indented(row):
                into, nested = None, False
            if into is None:
                into = []
                out.append(("rows", into))
            into.append(row)
    return out

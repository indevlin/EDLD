"""core/windows — what each dashboard window shows, as data, once.

    ("hdr", title)                       a section heading
    ("kv", label, value, classes[, action])  a row; classes as the blocks use them
                                         ("val", "val dim", "val health-warn"…);
                                         action: a core.panel_actions id pressed
                                         by clicking the row
    ("text", body, classes)              a line of text
    ("rule",)                            a horizontal rule
    ("toggle", text, "system"|"site", key) a heading that collapses its group
    ("table", label, [(heading, width[, align]), …])  column headings over
                                         the cells below; label heads the label
                                         column; align "r" (default) or "l"
    ("cells", label, [value, …], classes[, action]) a row of a table
    ("note", body, indent, classes)      a line under the row above it, set in
                                         as far as ``indent`` reaches in the
                                         row's label (a module's engineering)
    ("fold", label, value, key, classes, ident)  a row that opens and closes
                                         the rows under it; ident names its
                                         ship, for a picture
    ("in", key, row)                     a row inside the fold ``key``
    ("map", scene, caption)              a map: core/map_scene.py's scene,
                                         drawn square across the window
"""
from __future__ import annotations

from dataclasses import dataclass, field


# ── Formatters, the blocks' own ──────────────────────────────────────────────
# gui/block_base.py and tui/block_base.py import these: one definition.

def cr(n) -> str:
    """Credits as the windows show them: 1.5K cr, 12.3M cr, 2.50B cr."""
    if not n:
        return "—"
    try:
        v = int(n)
    except (TypeError, ValueError):
        return "—"
    if v >= 1_000_000_000:
        return f"{v / 1_000_000_000:.2f}B cr"
    if v >= 1_000_000:
        return f"{v / 1_000_000:.1f}M cr"
    if v >= 1_000:
        return f"{v / 1_000:.1f}K cr"
    return f"{v} cr"


def num(n) -> str:
    """A count with thousands separators, "—" for none."""
    if not n:
        return "—"
    try:
        return f"{int(n):,}"
    except (TypeError, ValueError):
        return str(n)


def health_cls(pct) -> str:
    if pct is None:
        return ""
    if pct > 75:
        return "health-good"
    if pct >= 25:
        return "health-warn"
    return "health-crit"


class R:
    """Row constructors, named as the blocks' own helpers are."""

    @staticmethod
    def kv(label, value="—", classes: str = "val", action: str | None = None) -> tuple:
        row = ("kv", "" if label is None else str(label),
               "—" if value is None else str(value), classes)
        return row + (action,) if action else row

    @staticmethod
    def hdr(title, beside: bool = False, nested: bool = False) -> tuple:
        """A heading. ``beside``: under Panels (core/display.py), the panel it
        starts sits beside the one before it, as a declared pair. ``nested``:
        under Panels, its panel holds only the indented rows that follow it,
        and the first row at the margin goes on after it, outside."""
        if beside:
            return ("hdr", str(title), BESIDE)
        return ("hdr", str(title), NESTED) if nested else ("hdr", str(title))

    @staticmethod
    def tiles(items) -> tuple:
        """Headline figures: (value, caption) or (value, caption, classes) each.
        Under List they are drawn as label and value rows."""
        return ("tiles", [(str(t[0]), str(t[1]), str(t[2]) if len(t) > 2 else "val")
                          for t in items])

    @staticmethod
    def text(body, classes: str = "") -> tuple:
        return ("text", "" if body is None else str(body), classes)

    @staticmethod
    def rule() -> tuple:
        return ("rule",)

    @staticmethod
    def table(label, columns) -> tuple:
        return ("table", str(label),
                [(str(c[0]), int(c[1])) + ((c[2],) if len(c) > 2 and c[2] == "l" else ())
                 for c in columns])

    @staticmethod
    def note(body, indent: str = "", classes: str = "dim") -> tuple:
        return ("note", "" if body is None else str(body), str(indent or ""), classes)

    @staticmethod
    def fold(label, value, key: str, classes: str = "val", ident: str = "") -> tuple:
        return ("fold", str(label), "" if value is None else str(value), str(key), classes,
                str(ident or ""))

    @staticmethod
    def within(key: str, rows) -> list:
        return [("in", str(key), r) for r in rows or [] if r]

    @staticmethod
    def map(scene: dict, caption: str = "") -> tuple:
        return ("map", scene, str(caption or scene.get("caption", "")))

    @staticmethod
    def cells(label, values, classes: str = "val", action: str | None = None,
              bar: float | None = None) -> tuple:
        """A table row. ``bar``: the row's share, 0 to 1, drawn as a bar under
        Panels."""
        row = ("cells", str(label), [str(v) for v in values], classes)
        if bar is not None:
            return row + (action, max(0.0, min(1.0, float(bar))))
        return row + (action,) if action else row


#: A heading's mark for a panel declared to sit beside the one before it.
BESIDE = "beside"
#: A heading whose panel holds only the indented rows under it (R.hdr nested).
NESTED = "nested"


def bar_of(row) -> float | None:
    """A cells row's bar (R.cells), or None."""
    return row[5] if row and row[0] == "cells" and len(row) > 5 else None


def is_beside(row) -> bool:
    return bool(row) and row[0] == "hdr" and len(row) > 2 and row[2] == BESIDE


def is_nested(row) -> bool:
    return bool(row) and row[0] == "hdr" and len(row) > 2 and row[2] == NESTED


def is_indented(row) -> bool:
    """Whether a row's text starts indented: a nested panel's rows (R.hdr). A
    row with no text, a spacer, counts as indented."""
    text = str(row[1]) if len(row) > 1 and isinstance(row[1], str) else ""
    return not text or text[0].isspace()


def table_rows(title: str, label: str, heads, rows, limit: int | None = None,
               beside: bool = False) -> list:
    """A heading over a table: ``label`` names the first column, ``heads``
    the value columns. Each of ``rows`` is (label, [values]) or (label,
    [values], measure): a measure gives the row a bar, its share of the
    largest. ``beside`` as R.hdr."""
    rows = list(rows)[:limit] if limit else list(rows)
    if not rows:
        return []
    widths = [max([len(h)] + [len(str(r[1][i])) for r in rows]) for i, h in enumerate(heads)]
    top = max((abs(float(r[2])) for r in rows if len(r) > 2 and r[2] is not None), default=0)
    out = [R.hdr(title, beside), R.table(label, list(zip(heads, widths)))]
    for r in rows:
        bar = (abs(float(r[2])) / top if top else 0.0) if len(r) > 2 and r[2] is not None else None
        out.append(R.cells(str(r[0]), [str(v) for v in r[1]], bar=bar))
    return out


@dataclass
class Tab:
    """One tab of a window: an id that stays put, its title, its rows, and
    optionally pages of its own. ``heading`` is a line above the rows that
    the desktop draws as a section header (the Modules count)."""
    id: str
    title: str
    rows: list = field(default_factory=list)
    pages: list = field(default_factory=list)      # [Tab]
    heading: str = ""


# ── Folds ────────────────────────────────────────────────────────────────────

FOLD_ACTION = "fold:"


def fold_mark(is_open: bool) -> str:
    return "−" if is_open else "+"


def unfold(rows, open_keys) -> list:
    """Rows as an interface draws them: each fold as a pressable row marked
    + or −, the rows inside it only while it is open."""
    out = []
    for row in rows or []:
        if not row:
            continue
        if row[0] == "fold":
            is_open = row[3] in open_keys
            label = f"{fold_mark(is_open)} {row[1]}"
            out.append(("kv", label, row[2], row[4] if len(row) > 4 else "val",
                        FOLD_ACTION + row[3]))
        elif row[0] == "in":
            if row[1] in open_keys:
                out.append(row[2])
        else:
            out.append(row)
    return out


# ── Columns, for the interfaces that draw them in text ──────────────────────

def cells_text(widths: list[int], values: list[str]) -> str:
    """A row of cells as one fixed-width string, ' | ' between them: how the
    cargo manifest has always been drawn. A negative width left-aligns."""
    return " | ".join(f"{v:<{-w}}" if w < 0 else f"{v:>{w}}" for v, w in zip(values, widths))


def _signed(col) -> int:
    return -int(col[1]) if len(col) > 2 and col[2] == "l" else int(col[1])


def table_text(columns: list[tuple]) -> str:
    """Column headings over ``cells_text``, three spaces apart, aligned as
    their cells are."""
    return "   ".join(f"{c[0]:<{c[1]}}" if _signed(c) < 0 else f"{c[0]:>{c[1]}}"
                      for c in columns)


def column_align(columns: list[tuple]) -> list[str]:
    """"l" or "r" for each column of a table."""
    return ["l" if _signed(c) < 0 else "r" for c in columns]


def iter_render(rows):
    """Rows with each table's widths carried to its cells: yields
    (kind, row, widths) for an interface to draw. A left-aligned column's
    width is negative."""
    widths: list[int] = []
    for row in rows or []:
        if not row:
            continue
        if row[0] == "table":
            widths = [_signed(c) for c in row[2]]
        yield row[0], row, widths


# ── Value columns ────────────────────────────────────────────────────────────
#
# A value of figures may hold several, two spaces or more apart ("15  6.3 /hr",
# "1,234 cr  12.5%"), each a number and perhaps a unit after a space. Padded
# into columns under each heading, the numbers line up on their last digit
# and the units start together. A value with a part that is not a figure is
# left alone, as is a lone figure under its heading, and rows under a table's
# heading, already padded to it.

import re as _re

_GAP = _re.compile(r" {2,}")
_FIGURE = _re.compile(r"^(?P<num>[-+−]?\d[\d,.:/]*[kKMBT%x]?|—)"
                      r"(?: (?P<unit>[^\s\d]\S{0,5}))?$")
_MARKUP = _re.compile(r"\[/?[a-z#][^\]]*\]")


def _figures(value: str):
    """(piece, number, unit) for each part of ``value``, or None when a part
    is not a figure."""
    out = []
    for piece in _GAP.split(value.strip()):
        m = _FIGURE.match(_MARKUP.sub("", piece))
        if m is None:
            return None
        out.append((piece, m.group("num"), m.group("unit") or ""))
    return out or None


def align_values(rows) -> list:
    """``rows`` with their figures padded into columns: see above."""
    rows = list(rows or [])
    groups: list[dict[int, list]] = [{}]
    in_table = False
    for i, row in enumerate(rows):
        if not row:
            continue
        kind = row[0]
        if kind == "table":
            in_table = True
            groups.append({})
        elif kind in ("hdr", "toggle", "rule", "tiles"):
            in_table = False
            groups.append({})
        elif kind == "kv" and not in_table and len(row) > 2:
            figs = _figures(str(row[2]))
            if figs:
                groups[-1][i] = figs
    for parsed in groups:
        if len(parsed) > 1:
            _pad(rows, parsed)
    return rows


def _pad(rows: list, parsed: dict) -> None:
    ncol = max(len(f) for f in parsed.values())
    wnum = [0] * ncol
    wunit = [0] * ncol
    for figs in parsed.values():
        for c, (_p, num, unit) in enumerate(figs):
            wnum[c] = max(wnum[c], len(num))
            wunit[c] = max(wunit[c], len(unit))
    width = [wnum[c] + (wunit[c] + 1 if wunit[c] else 0) for c in range(ncol)]
    for i, figs in parsed.items():
        cells = []
        for c in range(ncol):
            if c >= len(figs):
                cells.append(" " * width[c])
                continue
            piece, num, unit = figs[c]
            tail = (wunit[c] - len(unit)) if unit else (wunit[c] + 1 if wunit[c] else 0)
            cells.append(" " * (wnum[c] - len(num)) + piece + " " * tail)
        row = rows[i]
        rows[i] = row[:2] + ("  ".join(cells),) + row[3:]


# ── For the wire ──────────────────────────────────────────────────────────────

_CLASS_TONES = (("health-crit", "crit"), ("health-warn", "warn"), ("health-good", "good"),
                ("highlight", "accent"), ("dim", "dim"))


def tone_of(classes: str, text: str = "") -> str | None:
    from core.tooltab import plain
    for cls, tone in _CLASS_TONES:
        if cls in (classes or "").split():
            return tone
    return plain(text)[1]


def wire_rows(rows) -> list[dict]:
    """Model rows as protocol rows: label, value, kind (kv | sub | line |
    cells | note | fold | map), an optional tone, for a map its scene (and
    its caption as the label), for a table its headings and
    cells, for a note the text it is set in under, for a fold its key (and
    ship ident), and for a row inside a fold that fold's key as ``in``."""
    from core.tooltab import plain
    out: list[dict] = []
    align: list[str] | None = None
    for row in rows or []:
        if not row:
            continue
        if row[0] == "table":
            a = column_align(row[2])
            align = a if "l" in a else None
        elif row[0] in ("hdr", "toggle", "rule", "tiles"):
            align = None
        if row[0] == "cells" and align:
            for r in _wire_plain([row]):
                r["align"] = align
                out.append(r)
            continue
        if row[0] == "fold":
            r = {"label": plain(row[1])[0], "value": plain(row[2])[0], "kind": "fold",
                 "fold": row[3]}
            tone = tone_of(row[4] if len(row) > 4 else "", "")
            if tone:
                r["tone"] = tone
            if len(row) > 5 and row[5]:
                r["ident"] = row[5]
            out.append(r)
        elif row[0] == "in":
            for r in _wire_plain([row[2]]):
                r["in"] = row[1]
                out.append(r)
        else:
            out += _wire_plain([row])
    return out


def _wire_plain(rows) -> list[dict]:
    from core.tooltab import plain
    out: list[dict] = []
    for kind, row, _w in iter_render(rows):
        if kind in ("hdr", "toggle"):
            r = {"label": plain(row[1])[0].strip(), "value": "", "kind": "sub"}
            if is_beside(row):
                r["beside"] = True
            if is_nested(row):
                r["nested"] = True
            out.append(r)
        elif kind == "tiles":
            tiles = [{"value": plain(v)[0], "label": plain(c)[0],
                      **({"tone": tone_of(cl, v)} if tone_of(cl, v) else {})}
                     for v, c, cl in row[1]]
            # The value line is for a device that does not know tiles.
            out.append({"label": "", "kind": "tiles", "tiles": tiles,
                        "value": " · ".join(f"{t['value']} {t['label']}" for t in tiles)})
        elif kind == "kv":
            if not str(row[1]).strip() and not str(row[2]).strip():
                continue                    # a spacer between groups
            label, ltone = plain(row[1])
            value, vtone = plain(row[2])
            r = {"label": label, "value": value, "kind": "kv"}
            tone = tone_of(row[3] if len(row) > 3 else "", row[2]) or vtone or ltone
            if tone:
                r["tone"] = tone
            if len(row) > 4 and row[4]:
                r["action"] = row[4]
            out.append(r)
        elif kind == "text":
            body, tone = plain(row[1])
            if not body.strip():
                continue
            r = {"label": "", "value": body, "kind": "line"}
            tone = tone_of(row[2] if len(row) > 2 else "", row[1]) or tone
            if tone:
                r["tone"] = tone
            out.append(r)
        elif kind == "note":
            body, _ = plain(row[1])
            if not body.strip():
                continue
            r = {"label": body, "value": "", "kind": "note",
                 "indent": plain(row[2])[0] if len(row) > 2 else ""}
            tone = tone_of(row[3] if len(row) > 3 else "", "")
            if tone:
                r["tone"] = tone
            out.append(r)
        elif kind == "rule":
            out.append({"label": "", "value": "", "kind": "rule"})
        elif kind == "map":
            out.append({"label": row[2] if len(row) > 2 else "", "value": "", "kind": "map",
                        "scene": row[1]})
        elif kind == "table":
            head = {"label": plain(row[1])[0], "value": "", "kind": "head",
                    "cells": [plain(c[0])[0] for c in row[2]]}
            align = column_align(row[2])
            if "l" in align:
                head["align"] = align
            out.append(head)
        elif kind == "cells":
            label, _ = plain(row[1])
            values = [plain(v)[0] for v in row[2]]
            r = {"label": label, "value": " · ".join(v for v in values if v),
                 "kind": "cells", "cells": values}
            tone = tone_of(row[3] if len(row) > 3 else "", " ".join(row[2]))
            if tone:
                r["tone"] = tone
            if len(row) > 4 and row[4]:
                r["action"] = row[4]
            if bar_of(row) is not None:
                r["bar"] = round(bar_of(row), 4)
            out.append(r)
    return out

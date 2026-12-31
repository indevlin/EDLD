"""core/settings_spec.py — a component's settings, described once, drawn twice.

    class CalloutsPlugin(SettingsSpecMixin, BasePlugin):
        SETTINGS_SECTION = "Callouts"
        SETTINGS_TAB = ("pref-tab-callouts", "Callouts")
        SETTINGS = (
            Heading("Sounds"),
            Setting("Sounds", "Play sounds", bool, True),
            Setting("Volume", "Volume (%)", int, 70),
            Setting("Mode", "Mode", "choice", "pulse",
                    choices=(("pulse", "Pulse"), ("switch", "Switch"))),
            Action("check-gaps", "Check now"),
        )

A ``"file"`` setting is a path: a text box with Browse… in the desktop window
(``filter`` is the dialog's file filter), a text box in the terminal.

``Row`` draws several settings side by side on one line under one label, its
help a tooltip: a table such as a switch and its delay per line. A run of Rows
is headed by its first row's ``head`` over the labels and its settings' own
labels over their columns.

``Action`` draws a button; the component handles it in
``settings_action(action_id) -> str``, whose answer is shown beside it.
A button that opens a window of its own over Options answers in
``settings_open(action_id, host) -> str | None`` instead: ``host`` is the
Options dialog (desktop) or screen (terminal); None hands it on to
settings_action.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Heading:
    text: str
    note: str = ""


@dataclass(frozen=True)
class Setting:
    key: str
    label: str
    kind: Any                 # bool, int, float, str, "choice", or "file" (a path, with Browse…)
    default: Any
    choices: tuple = ()       # (value, label) pairs, for "choice"
    help: str = ""
    filter: str = ""          # for "file": the file dialog's filter, e.g. "Images (*.png *.jpg)"


@dataclass(frozen=True)
class Row:
    label: str
    settings: tuple            # Settings drawn side by side; their own labels head the columns
    help: str = ""             # tooltip only
    cells: int = 0             # columns of the table it is in: a shorter row keeps its controls in line
    note: str = ""             # a line under the row, the full width
    head: str = ""             # the label column's heading, read from the first Row of a run


def run_starts(items) -> set[int]:
    """Indexes of the Rows that begin a run of Rows: each gets the column headings."""
    return {i for i, s in enumerate(items) if isinstance(s, Row) and (i == 0 or not isinstance(items[i - 1], Row))}


def flat(items) -> list:
    """SETTINGS with each Row's settings in its place."""
    out = []
    for s in items:
        out.extend(s.settings if isinstance(s, Row) else (s,))
    return out


@dataclass(frozen=True)
class Action:
    id: str
    label: str
    help: str = ""


def _coerce(kind, raw):
    if kind is bool:
        return raw if isinstance(raw, bool) else str(raw).strip().lower() in ("1", "true", "on", "yes")
    if kind is int:
        return int(float(str(raw).strip() or 0))
    if kind is float:
        return float(str(raw).strip() or 0)
    return str(raw)


class SettingsSpecMixin:
    """Options tabs and bindings from SETTINGS. See the module docstring."""

    SETTINGS_SECTION: str = ""
    SETTINGS_TAB: tuple[str, str] = ("", "")
    SETTINGS: tuple = ()

    # ── Values ────────────────────────────────────────────────────────────────

    @classmethod
    def settings_defaults(cls) -> dict:
        return {s.key: s.default for s in flat(cls.SETTINGS) if isinstance(s, Setting)}

    def settings(self) -> dict:
        try:
            got = self.core.load_setting(self.SETTINGS_SECTION, self.settings_defaults(),
                                         warn=False) or {}
        except Exception:
            got = {}
        out = self.settings_defaults()
        for s in flat(self.SETTINGS):
            if isinstance(s, Setting) and s.key in got:
                try:
                    out[s.key] = _coerce(s.kind if s.kind != "choice" else str, got[s.key])
                except (TypeError, ValueError):
                    pass
        return out

    def _wid(self, key: str) -> str:
        return f"{self.SETTINGS_TAB[0]}-{key}".lower()

    def settings_action(self, action_id: str) -> str:   # override
        return ""

    # ── Terminal dashboard ────────────────────────────────────────────────────

    def preferences_bindings(self) -> dict:
        out = {}
        for s in flat(self.SETTINGS):
            if isinstance(s, Setting):
                typ = bool if s.kind is bool else (str if s.kind in ("choice", "file") else s.kind)
                out[self._wid(s.key)] = (self.SETTINGS_SECTION, s.key, typ)
        return out

    def settings_open(self, action_id: str, host) -> str | None:
        return None

    def preferences_action(self, bid: str, values: dict | None = None,
                           host=None) -> str | None:
        for s in self.SETTINGS:
            if isinstance(s, Action) and bid == self._wid(s.id):
                try:
                    opened = self.settings_open(s.id, host) if host is not None else None
                    return opened if opened is not None else (self.settings_action(s.id) or "")
                except Exception as exc:
                    return f"Failed: {exc}"
        return None

    def tui_preferences_tab(self) -> tuple | None:
        if not self.SETTINGS:
            return None
        values = self.settings()

        def _compose():
            from textual.containers import Horizontal
            from textual.widgets import Button, Input, Label, Select
            bool_opts = [("Off", "false"), ("On", "true")]
            starts = run_starts(self.SETTINGS)
            for i, s in enumerate(self.SETTINGS):
                if i in starts:
                    with Horizontal(classes="pref-row"):
                        yield Label(s.head, classes="key")
                        for x in s.settings:
                            col = Label(x.label, classes="key")
                            col.styles.width = 12 if x.kind is bool else 18
                            col.styles.padding = (0, 1)
                            yield col
                if isinstance(s, Heading):
                    yield Label(s.text.upper(), classes="pref-section")
                    if s.note:
                        # Options' own note style, not the dashboard's "dim",
                        # which is the text color and sits unpadded.
                        yield Label(s.note, classes="pref-note")
                elif isinstance(s, Action):
                    with Horizontal(classes="pref-row"):
                        yield Button(s.label, id=self._wid(s.id))
                    # Under the button, the full width: an answer can run to
                    # several lines (Automation's binding check), which beside
                    # the button ran off the screen's edge.
                    yield Label(s.help, id=f"{self._wid(s.id)}-result", classes="dim pref-result")
                elif isinstance(s, Row):
                    with Horizontal(classes="pref-row"):
                        yield Label(s.label, classes="key")
                        for x in s.settings:
                            v = values.get(x.key, x.default)
                            if x.kind is bool:
                                yield Select(bool_opts, value="true" if v else "false", id=self._wid(x.key),
                                             classes="pref-bool-sel", allow_blank=False)
                            else:
                                opts = [(str(lab), str(val)) for val, lab in x.choices]
                                cur = str(v) if any(str(val) == str(v) for val, _ in x.choices) \
                                    else str(x.choices[0][0])
                                yield Select(opts, value=cur, id=self._wid(x.key),
                                             classes="pref-choice", allow_blank=False)
                    if s.note:
                        yield Label(s.note, classes="pref-note")
                elif isinstance(s, Setting):
                    v = values.get(s.key, s.default)
                    with Horizontal(classes="pref-row"):
                        yield Label(s.label, classes="key")
                        if s.kind is bool:
                            yield Select(bool_opts, value="true" if v else "false",
                                         id=self._wid(s.key), classes="pref-bool-sel",
                                         allow_blank=False)
                        elif s.kind == "choice":
                            opts = [(str(lab), str(val)) for val, lab in s.choices]
                            cur = str(v) if any(str(val) == str(v) for val, _ in s.choices) \
                                else str(s.choices[0][0])
                            yield Select(opts, value=cur, id=self._wid(s.key),
                                         classes="pref-bool-sel", allow_blank=False)
                        else:
                            yield Input(value=str(v), id=self._wid(s.key),
                                        classes="pref-input")
                    if s.help:
                        yield Label(s.help, classes="pref-note")

        return (self.SETTINGS_TAB[0], self.SETTINGS_TAB[1], _compose)

    # ── Desktop window ────────────────────────────────────────────────────────

    def gui_preferences_tab(self) -> tuple | None:
        if not self.SETTINGS:
            return None
        values = self.settings()

        def _build(dlg):
            from PySide6.QtWidgets import (QFormLayout, QHBoxLayout, QLabel,
                                           QPushButton, QScrollArea, QVBoxLayout,
                                           QWidget)
            page = QWidget()
            lay = QVBoxLayout(page)
            lay.setContentsMargins(10, 10, 10, 10)
            form = None
            sec = self.SETTINGS_SECTION
            starts = run_starts(self.SETTINGS)
            for i, s in enumerate(self.SETTINGS):
                if isinstance(s, Heading) or form is None:
                    title = QLabel((s.text if isinstance(s, Heading) else "").upper())
                    title.setProperty("role", "section")
                    lay.addWidget(title)
                    form = QFormLayout()
                    lay.addLayout(form)
                    if isinstance(s, Heading):
                        if s.note:
                            note = QLabel(s.note)
                            note.setWordWrap(True)
                            note.setProperty("role", "dim")
                            form.addRow(note)
                        continue
                if isinstance(s, Action):
                    row = QHBoxLayout()
                    btn = QPushButton(s.label)
                    result = QLabel(s.help)
                    result.setProperty("role", "dim")
                    result.setWordWrap(True)

                    def _run(_c=False, aid=s.id, lab=result):
                        try:
                            opened = self.settings_open(aid, dlg)
                            lab.setText(opened if opened is not None
                                        else (self.settings_action(aid) or ""))
                        except Exception as exc:
                            lab.setText(f"Failed: {exc}")
                    btn.clicked.connect(_run)
                    from PySide6.QtCore import Qt
                    # Top-aligned: an answer can run to many lines.
                    row.addWidget(btn, 0, Qt.AlignmentFlag.AlignTop)
                    row.addWidget(result, 1, Qt.AlignmentFlag.AlignTop)
                    form.addRow(row)
                    continue
                if isinstance(s, Row):
                    if i in starts:
                        form.addRow(_row_head(s))
                    form.addRow(_row(dlg, s, values, sec))
                    continue
                v = values.get(s.key, s.default)
                if s.kind is bool:
                    w = dlg._bool_combo(bool(v), sec, s.key)
                elif s.kind == "choice":
                    w = dlg._choice_pairs(str(v), sec, s.key, s.choices)
                elif s.kind == "file":
                    w = _file_row(dlg, str(v), sec, s.key, s.filter, s.label)
                else:
                    w = dlg._text_edit(v, sec, s.key, s.kind)
                if s.help:
                    w.setToolTip(s.help)
                form.addRow(s.label, w)
                if s.help:
                    hl = QLabel(s.help)
                    hl.setWordWrap(True)
                    hl.setProperty("role", "dim")
                    # The full width, under its setting: no empty column beside it.
                    form.addRow(hl)
            lay.addStretch(1)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(page)
            return scroll

        return (self.SETTINGS_TAB[0], self.SETTINGS_TAB[1], _build)


#: Widths of a Row's label and of each control, so rows line up as a table.
ROW_LABEL = 200
ROW_CELL = 150


def _row_box():
    """A transparent line for a Row: the page's own background shows through."""
    from PySide6.QtWidgets import QWidget
    box = QWidget()
    box.setObjectName("specRow")
    box.setStyleSheet("QWidget#specRow { background: transparent; }")
    return box


def _row_head(s: Row):
    """The headings over a run of Rows, in the dim note style."""
    from PySide6.QtWidgets import QHBoxLayout, QLabel
    box = _row_box()
    lay = QHBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    for text, width in [(s.head, ROW_LABEL)] + [(x.label, ROW_CELL) for x in s.settings]:
        lab = QLabel(text)
        lab.setProperty("role", "dim")
        lab.setFixedWidth(width)
        lay.addWidget(lab, 0)
    lay.addStretch(1)
    return box


def _row(dlg, s: Row, values: dict, section: str):
    """A Row: its label, then each setting's control at a fixed width, on one line."""
    from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout
    box = _row_box()
    outer = QVBoxLayout(box)
    outer.setContentsMargins(0, 0, 0, 0)
    outer.setSpacing(2)
    lay = QHBoxLayout()
    lay.setContentsMargins(0, 0, 0, 0)
    outer.addLayout(lay)
    lab = QLabel(s.label)
    lab.setToolTip(s.help)
    lab.setFixedWidth(ROW_LABEL)
    lay.addWidget(lab, 0)
    for x in s.settings:
        v = values.get(x.key, x.default)
        w = dlg._bool_combo(bool(v), section, x.key) if x.kind is bool else dlg._choice_pairs(str(v), section, x.key, x.choices)
        w.setFixedWidth(ROW_CELL)
        w.setToolTip(f"{s.label}: {x.label}" + (f" · {s.help}" if s.help else ""))
        lay.addWidget(w, 0)
    for _ in range(max(0, s.cells - len(s.settings))):
        lay.addSpacing(ROW_CELL + lay.spacing())
    lay.addStretch(1)
    if s.note:
        note = QLabel(s.note)
        note.setWordWrap(True)
        note.setProperty("role", "dim")
        outer.addWidget(note)
    box.setToolTip(s.help)
    return box


def _file_row(dlg, value: str, section: str, key: str, filt: str, title: str):
    """A path box with Browse…, which opens the system's file chooser."""
    from pathlib import Path
    from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QPushButton, QWidget
    box = QWidget()
    row = QHBoxLayout(box)
    row.setContentsMargins(0, 0, 0, 0)
    edit = dlg._text_edit(value, section, key, str)
    btn = QPushButton("Browse…")

    def _pick(_c=False):
        start = str(Path(edit.text()).expanduser().parent) if edit.text().strip() else str(Path.home())
        path, _ = QFileDialog.getOpenFileName(box, title, start, filt or "All files (*)")
        if path:
            edit.setText(path)          # records the setting, as typing does
    btn.clicked.connect(_pick)
    row.addWidget(edit, 1)
    row.addWidget(btn, 0)
    return box

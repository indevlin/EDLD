"""gui/eng_dialogs.py — the Engineering window's dialogs (Qt).

    TargetDialog    paste a link or SLEF; the build is read on a worker thread
    NewPlanDialog   the hull a planned build is for
    ShoppingDialog  trades that cover what is short, and where to make them
    OnFootImportDialog  paste an EDOMH on-foot link; each plan it holds is
                    filed overall or against an owned suit or weapon
    PickDialog      one of a list
    AddRecipeDialog rolls of an on-foot recipe, onto a plan or a new one
    NewFootPlanDialog  a plan for a suit or weapon model, owned or not
    CraftDialog     a technology broker unlock or a synthesis to plan
    BlueprintDialog the blueprint, grade and experimental a slot's target takes
    ExportDialog    a fitting or build, opened in EDSY or Coriolis or copied as SLEF

The Qt counterparts of tui/eng_modals.py.
"""
from __future__ import annotations

import threading
from typing import Callable, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QPlainTextEdit, QPushButton, QSpinBox, QVBoxLayout,
)

from gui.theme import stylesheet

from core.windows.engineering import FOOT_HINT, IMPORT_HINT


def _dress(dlg: QDialog, theme: str) -> None:
    from gui.edcars import dialog_qss
    dlg.setStyleSheet(stylesheet(theme) + dialog_qss(theme))
    dlg.setWindowFlag(Qt.WindowCloseButtonHint, True)


class TargetDialog(QDialog):
    """Read a build from what is pasted. ``imported`` carries the build."""

    imported = Signal(object)
    _done = Signal(object, object, object)

    def __init__(self, parent, title: str, read: Callable[[str], tuple],
                 theme: str = "default", current: str = "") -> None:
        super().__init__(parent)
        self._read = read
        self.setWindowTitle(title)
        self.setMinimumSize(560, 320)
        _dress(self, theme)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(8)
        hint = QLabel(IMPORT_HINT)
        hint.setWordWrap(True)
        hint.setProperty("role", "dim")
        lay.addWidget(hint)
        self._text = QPlainTextEdit()
        self._text.setPlaceholderText("https://edsy.org/#/L=…")
        if current:
            self._text.setPlainText(current)
        lay.addWidget(self._text, 1)
        self._status = QLabel("")
        self._status.setWordWrap(True)
        self._status.setProperty("role", "dim")
        lay.addWidget(self._status)
        self._buttons = QDialogButtonBox(QDialogButtonBox.Cancel)
        self._ok = QPushButton("Import")
        self._ok.setDefault(True)
        self._buttons.addButton(self._ok, QDialogButtonBox.AcceptRole)
        self._buttons.accepted.connect(self._start)
        self._buttons.rejected.connect(self.reject)
        lay.addWidget(self._buttons)
        self._done.connect(self._finish)
        self._text.setFocus()

    def _start(self) -> None:
        text = self._text.toPlainText().strip()
        if not text:
            self._status.setText("Nothing to import.")
            return
        self._ok.setEnabled(False)
        self._status.setText("Reading the build…")

        def work():
            try:
                build, warnings = self._read(text)
                self._done.emit(build, warnings, None)
            except Exception as exc:
                self._done.emit(None, None, str(exc) or type(exc).__name__)
        threading.Thread(target=work, daemon=True, name="eng-import").start()

    def _finish(self, build, warnings, error) -> None:
        self._ok.setEnabled(True)
        if error:
            self._status.setText(error)
            return
        self.imported.emit(build)
        if warnings:
            self._status.setText("Imported, with notes:\n" + "\n".join(warnings[:6]))
            self._buttons.clear()
            close = self._buttons.addButton(QDialogButtonBox.Close)
            close.clicked.connect(self.accept)
            return
        self.accept()


class NewPlanDialog(QDialog):
    """Pick the hull a planned build is for. ``chosen`` carries its id."""

    chosen = Signal(str)

    def __init__(self, parent, types: list[tuple[str, str]], theme: str = "default") -> None:
        super().__init__(parent)
        self.setWindowTitle("New planned build")
        self.setMinimumWidth(360)
        _dress(self, theme)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.addWidget(QLabel("Which hull is the build for?"))
        self._combo = QComboBox()
        for key, name in types:
            self._combo.addItem(name, key)
        lay.addWidget(self._combo)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._ok)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def _ok(self) -> None:
        key = self._combo.currentData()
        if key:
            self.chosen.emit(str(key))
        self.accept()


class ShoppingDialog(QDialog):
    """The shopping list, with the nearest traders looked up on a worker
    thread and filled in when they arrive."""

    _traders = Signal(object)

    def __init__(self, parent, block, key: str, kinds: list[str],
                 find: Optional[Callable[[list], dict]], theme: str = "default") -> None:
        super().__init__(parent)
        from core.windows import engineering as EW
        from gui.block_base import RowScroll
        self._block = block
        self._key = key
        self.setWindowTitle("Shopping list")
        self.setMinimumSize(520, 460)
        _dress(self, theme)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 12)
        self._note = QLabel("Trades are suggestions, from what you hold beyond the "
                            "build's own needs.")
        self._note.setWordWrap(True)
        self._note.setProperty("role", "dim")
        lay.addWidget(self._note)
        self._scroll = RowScroll()
        lay.addWidget(self._scroll, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        lay.addWidget(buttons)
        self._scroll.set_rows(block.render_rows(EW.shopping(block.core, key)))
        self._traders.connect(self._show_traders)
        if kinds and find is not None:
            self._note.setText(self._note.text() + "  Finding the nearest traders…")

            def work():
                try:
                    found = find(kinds)
                except Exception:
                    found = {}
                self._traders.emit(found)
            threading.Thread(target=work, daemon=True, name="eng-traders").start()

    def _show_traders(self, found) -> None:
        from core.windows import engineering as EW
        self._note.setText("Trades are suggestions, from what you hold beyond the "
                           "build's own needs.")
        self._scroll.set_rows(self._block.render_rows(
            EW.shopping(self._block.core, self._key, found or {})))


class OnFootImportDialog(QDialog):
    """Read an EDOMH paste on a worker thread, then file each plan in it.
    ``plugin`` is components/onfoot.py's."""

    _done = Signal(object, object)

    def __init__(self, parent, plugin, theme: str = "default") -> None:
        super().__init__(parent)
        self._plugin = plugin
        self._drafts: list[dict] = []
        self._scopes: list[QComboBox] = []
        self._link = ""
        self.setWindowTitle("Import on-foot plan")
        self.setMinimumSize(560, 320)
        _dress(self, theme)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(8)
        hint = QLabel(FOOT_HINT)
        hint.setWordWrap(True)
        hint.setProperty("role", "dim")
        lay.addWidget(hint)
        self._text = QPlainTextEdit()
        self._text.setPlaceholderText("https://link.edomh.nl/…")
        lay.addWidget(self._text, 1)
        self._form = QFormLayout()
        lay.addLayout(self._form)
        self._status = QLabel("")
        self._status.setWordWrap(True)
        self._status.setProperty("role", "dim")
        lay.addWidget(self._status)
        buttons = QDialogButtonBox(QDialogButtonBox.Cancel)
        self._ok = QPushButton("Read")
        self._ok.setDefault(True)
        buttons.addButton(self._ok, QDialogButtonBox.AcceptRole)
        buttons.accepted.connect(self._go)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self._done.connect(self._read)
        self._text.setFocus()

    def _go(self) -> None:
        if self._drafts:
            for d, combo in zip(self._drafts, self._scopes):
                self._plugin.add(d, combo.currentData() or "all", self._link)
            self.accept()
            return
        text = self._text.toPlainText().strip()
        if not text:
            self._status.setText("Nothing to import.")
            return
        self._ok.setEnabled(False)
        self._status.setText("Reading…")
        self._link = text.split()[0]

        def work():
            from core import onfoot_import
            from core.builds import redirect_target
            try:
                self._done.emit(onfoot_import.drafts(text, fetch=redirect_target), None)
            except Exception as exc:
                self._done.emit(None, str(exc) or type(exc).__name__)
        threading.Thread(target=work, daemon=True, name="onfoot-import").start()

    def _read(self, drafts, error) -> None:
        self._ok.setEnabled(True)
        if error:
            self._status.setText(error)
            return
        self._drafts = drafts
        self._text.setReadOnly(True)
        for d in drafts:
            combo = QComboBox()
            guess = self._plugin.guess_scope(d.get("item"))
            for scope, label in self._plugin.candidates(d.get("item")):
                combo.addItem(label, scope)
                if scope == guess:
                    combo.setCurrentIndex(combo.count() - 1)
            self._scopes.append(combo)
            tip = QLabel(f"{d['name']}\n{d['summary']}")
            tip.setWordWrap(True)
            self._form.addRow(tip, combo)
        self._status.setText("File each plan overall, or against the suit or weapon it is for.")
        self._ok.setText("Import")


class PickDialog(QDialog):
    """Choose one of ``choices`` ([(key, label)]); ``key`` once accepted."""

    def __init__(self, parent, title: str, prompt: str, choices, theme: str = "default") -> None:
        super().__init__(parent)
        self.key = None
        self.setWindowTitle(title)
        self.setMinimumWidth(380)
        _dress(self, theme)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.addWidget(QLabel(prompt))
        self._combo = QComboBox()
        for key, label in choices:
            self._combo.addItem(label, key)
        lay.addWidget(self._combo)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._ok)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def _ok(self) -> None:
        self.key = self._combo.currentData()
        self.accept()


def _form_dialog(dlg: QDialog, title: str, theme: str) -> QFormLayout:
    dlg.setWindowTitle(title)
    dlg.setMinimumWidth(460)
    _dress(dlg, theme)
    lay = QVBoxLayout(dlg)
    lay.setContentsMargins(12, 12, 12, 12)
    form = QFormLayout()
    lay.addLayout(form)
    buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    buttons.accepted.connect(dlg._ok)
    buttons.rejected.connect(dlg.reject)
    lay.addWidget(buttons)
    return form


class AddRecipeDialog(QDialog):
    """Rolls of a recipe onto an on-foot plan, or a new one. ``plugin`` is
    components/onfoot.py's."""

    def __init__(self, parent, plugin, theme: str = "default") -> None:
        super().__init__(parent)
        self._plugin = plugin
        form = _form_dialog(self, "Add on-foot recipe", theme)
        self._plan = QComboBox()
        self._plan.addItem("New plan", "")
        for pid, p in plugin.plans():
            self._plan.addItem(f"{p.get('name', '')} · {plugin.scope_label(p.get('scope', 'all'))}",
                               pid)
        self._name = QLineEdit("My plan")
        self._scope = QComboBox()
        for scope, label in plugin.candidates(None):
            self._scope.addItem(label, scope)
        self._recipe = QComboBox()
        for r, label in plugin.recipe_choices():
            self._recipe.addItem(label, r)
        self._count = QSpinBox()
        self._count.setRange(1, 99)
        form.addRow("Plan", self._plan)
        form.addRow("Name", self._name)
        form.addRow("For", self._scope)
        form.addRow("Recipe", self._recipe)
        form.addRow("Rolls", self._count)
        self._plan.currentIndexChanged.connect(self._new_or_not)

    def _new_or_not(self) -> None:
        new = not self._plan.currentData()
        self._name.setEnabled(new)
        self._scope.setEnabled(new)

    def _ok(self) -> None:
        self._plugin.add_recipe(self._plan.currentData() or None, self._recipe.currentData(),
                                self._count.value(), self._name.text().strip(),
                                self._scope.currentData() or "all")
        self.accept()


class CraftDialog(QDialog):
    """A technology broker unlock or a synthesis to plan. ``plugin`` is
    components/crafting.py's."""

    def __init__(self, parent, plugin, choices, theme: str = "default") -> None:
        super().__init__(parent)
        self._plugin = plugin
        form = _form_dialog(self, "Plan broker unlock or synthesis", theme)
        self._what = QComboBox()
        for kind, key, label in choices:
            self._what.addItem(label, (kind, key))
        self._grade = QComboBox()
        self._count = QSpinBox()
        self._count.setRange(1, 999)
        form.addRow("What", self._what)
        form.addRow("Grade", self._grade)
        form.addRow("How many", self._count)
        self._what.currentIndexChanged.connect(self._fill)
        self._fill()

    def _fill(self) -> None:
        kind, key = self._what.currentData()
        self._grade.clear()
        for g in (self._plugin.grades(key) if kind == "synthesis" else []):
            self._grade.addItem(g, g)
        self._grade.setEnabled(kind == "synthesis")
        self._count.setEnabled(kind == "synthesis")

    def _ok(self) -> None:
        kind, key = self._what.currentData()
        self._plugin.add(kind, key, self._grade.currentData() or "", self._count.value())
        self.accept()


class BlueprintDialog(QDialog):
    """The blueprint, grade and experimental a slot's target takes."""

    def __init__(self, parent, core, key: str, theme: str = "default") -> None:
        from core.windows import engineering as EW
        super().__init__(parent)
        self._core, self._key, self._ew = core, key, EW
        form = _form_dialog(self, "Blueprint", theme)
        self._slot = QComboBox()
        for slot, label in EW.blueprint_slots(core, key):
            self._slot.addItem(label, slot)
        self._bp = QComboBox()
        self._grade = QComboBox()
        self._eff = QComboBox()
        form.addRow("Slot", self._slot)
        form.addRow("Blueprint", self._bp)
        form.addRow("Grade", self._grade)
        form.addRow("Experimental", self._eff)
        self._slot.currentIndexChanged.connect(self._fill)
        self._bp.currentIndexChanged.connect(self._grades)
        self._fill()

    def _fill(self) -> None:
        bps, effs, now = self._ew.blueprint_options(self._core, self._key,
                                                    self._slot.currentData() or "")
        self._bp.blockSignals(True)
        self._bp.clear()
        for k, name, top in bps:
            self._bp.addItem(name, (k, top))
        self._bp.blockSignals(False)
        self._eff.clear()
        self._eff.addItem("None", "")
        for k, name in effs:
            self._eff.addItem(name, k)
        self._grades()

    def _grades(self) -> None:
        self._grade.clear()
        data = self._bp.currentData()
        for g in range(int(data[1]) if data else 0, 0, -1):
            self._grade.addItem(f"G{g}", g)

    def _ok(self) -> None:
        data = self._bp.currentData()
        if data and self._slot.currentData():
            self._ew.set_blueprint(self._core, self._key, self._slot.currentData(), data[0],
                                   int(self._grade.currentData() or 1),
                                   self._eff.currentData() or "")
        self.accept()


class ExportDialog(QDialog):
    """Send the ship as fitted, or its target, to EDSY or Coriolis, or copy
    it as SLEF for Inara."""

    def __init__(self, parent, core, key: str, choices, theme: str = "default") -> None:
        super().__init__(parent)
        self._core, self._key = core, key
        self.setWindowTitle("Export build")
        self.setMinimumWidth(420)
        _dress(self, theme)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(8)
        self._which = QComboBox()
        for which, label in choices:
            self._which.addItem(label, which)
        lay.addWidget(self._which)
        for text, slot in (("Open in EDSY", self._edsy), ("Open in Coriolis", self._coriolis),
                           ("Copy SLEF (for Inara)", self._slef)):
            b = QPushButton(text)
            b.clicked.connect(lambda _c=False, f=slot: f())
            lay.addWidget(b)
        self._status = QLabel("")
        self._status.setWordWrap(True)
        self._status.setProperty("role", "dim")
        lay.addWidget(self._status)
        close = QDialogButtonBox(QDialogButtonBox.Close)
        close.rejected.connect(self.reject)
        lay.addWidget(close)

    def _build(self):
        from core.windows import engineering as EW
        return EW.export_build(self._core, self._key, self._which.currentData() or "")

    def _open(self, url_of) -> None:
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        build = self._build()
        if build:
            QDesktopServices.openUrl(QUrl(url_of(build), QUrl.TolerantMode))
            self._status.setText("Opened in your browser.")

    def _edsy(self) -> None:
        from core.builds import edsy_url
        self._open(edsy_url)

    def _coriolis(self) -> None:
        from core.builds import coriolis_url
        self._open(coriolis_url)

    def _slef(self) -> None:
        from PySide6.QtGui import QGuiApplication
        from core.builds import slef
        build = self._build()
        if build:
            QGuiApplication.clipboard().setText(slef(build))
            self._status.setText("SLEF copied: paste it into Inara's ship import.")


class NewFootPlanDialog(QDialog):
    """A plan for a suit or weapon model, owned or not: the class it is and
    the class wanted, and the mods to add. ``pid`` once made."""

    def __init__(self, parent, plugin, theme: str = "default") -> None:
        from components.onfoot import MODELS, model_name
        super().__init__(parent)
        self._plugin = plugin
        self.pid = ""
        form = _form_dialog(self, "New on-foot plan", theme)
        self._model = QComboBox()
        for base in MODELS:
            self._model.addItem(model_name(base), base)
        self._name = QLineEdit()
        self._name.setPlaceholderText("Named after the model")
        self._have = QComboBox()
        self._want = QComboBox()
        for g in range(1, 6):
            self._have.addItem(f"G{g}", g)
            self._want.addItem(f"G{g}", g)
        self._want.setCurrentIndex(4)
        self._mods = QListWidget()
        self._mods.setMinimumHeight(180)
        self._note = QLabel("")
        self._note.setProperty("role", "dim")
        self._note.setWordWrap(True)
        form.addRow("Model", self._model)
        form.addRow("Name", self._name)
        form.addRow("Class now", self._have)
        form.addRow("Class wanted", self._want)
        form.addRow("Mods to add", self._mods)
        form.addRow("", self._note)
        self._model.currentIndexChanged.connect(self._fill)
        self._fill()

    def _fill(self) -> None:
        base = self._model.currentData()
        self._mods.clear()
        for r, label in self._plugin.mod_choices(base):
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, r)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Unchecked)
            self._mods.addItem(item)
        self._note.setText("Filed against " + self._plugin.scope_label(
            self._plugin.guess_scope({"base": base})) + ".")

    def _ok(self) -> None:
        mods = [self._mods.item(i).data(Qt.UserRole) for i in range(self._mods.count())
                if self._mods.item(i).checkState() == Qt.Checked]
        self.pid = self._plugin.new_plan(self._name.text().strip(), self._model.currentData(),
                                         self._have.currentData(), self._want.currentData(),
                                         mods)
        if not self.pid:
            self._note.setText("Nothing to do: pick a higher class or a mod.")
            return
        self.accept()

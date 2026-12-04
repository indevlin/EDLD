"""tui/eng_modals.py — the Engineering window's dialogs (Textual).

    TargetModal    paste a link or SLEF; the build is read on a worker thread
    NewPlanModal   the hull a planned build is for
    ShoppingModal  trades that cover what is short, and where to make them
    OnFootImportModal  paste an EDOMH on-foot link; each plan it holds is
                   filed overall or against an owned suit or weapon
    PickModal      one of a list
    AddRecipeModal rolls of an on-foot recipe, onto a plan or a new one
    NewFootPlanModal  a plan for a suit or weapon model, owned or not
    CraftModal     a technology broker unlock or a synthesis to plan
    BlueprintModal the blueprint, grade and experimental a slot's target takes
    ExportModal    a fitting or build, opened in EDSY or Coriolis or copied as SLEF

The terminal counterparts of gui/eng_dialogs.py.
"""
from __future__ import annotations

import threading
from typing import Callable, Optional

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, Select, SelectionList, TextArea

from core.windows.engineering import FOOT_HINT, IMPORT_HINT


class TargetModal(ModalScreen):
    """Read a build from what is pasted; ``on_build(build)`` on success."""

    BINDINGS = [Binding("escape", "dismiss", "Cancel")]

    def __init__(self, title: str, read: Callable[[str], tuple],
                 on_build: Callable[[dict], None], current: str = "", **kw) -> None:
        super().__init__(**kw)
        self._title = title
        self._read = read
        self._on_build = on_build
        self._current = current
        self._busy = False

    def compose(self) -> ComposeResult:
        with Vertical(id="eng-modal-outer"):
            yield Label(f" {self._title} ", classes="block-title")
            yield Label(IMPORT_HINT, classes="dim eng-modal-hint")
            yield TextArea(self._current, id="eng-import-text")
            yield Label("", id="eng-import-status", classes="dim")
            with Horizontal(classes="eng-modal-buttons"):
                yield Button("Import", id="eng-import-ok", variant="primary")
                yield Button("Close", id="eng-import-cancel")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id
        event.stop()
        if bid == "eng-import-cancel":
            self.dismiss()
        elif bid == "eng-import-ok" and not self._busy:
            text = self.query_one("#eng-import-text", TextArea).text.strip()
            if not text:
                self._status("Nothing to import.")
                return
            self._busy = True
            self._status("Reading the build…")
            threading.Thread(target=self._work, args=(text,), daemon=True,
                             name="eng-import").start()

    def _work(self, text: str) -> None:
        try:
            build, warnings = self._read(text)
            self.app.call_from_thread(self._done, build, warnings, None)
        except Exception as exc:
            self.app.call_from_thread(self._done, None, None, str(exc) or type(exc).__name__)

    def _done(self, build, warnings, error) -> None:
        self._busy = False
        if error:
            self._status(Text(error))
            return
        self._on_build(build)
        if warnings:
            self._status(Text("Imported, with notes:\n" + "\n".join(warnings[:6])))
            return
        self.dismiss()

    def _status(self, text) -> None:
        try:
            self.query_one("#eng-import-status", Label).update(text)
        except Exception:
            pass


class NewPlanModal(ModalScreen):
    """Pick the hull a planned build is for; ``on_choice(ship id)``."""

    BINDINGS = [Binding("escape", "dismiss", "Cancel")]

    def __init__(self, types: list[tuple[str, str]], on_choice: Callable[[str], None],
                 **kw) -> None:
        super().__init__(**kw)
        self._types = types
        self._on_choice = on_choice

    def compose(self) -> ComposeResult:
        with Vertical(id="eng-modal-outer", classes="eng-modal-small"):
            yield Label(" New planned build ", classes="block-title")
            yield Label("Which hull is the build for?", classes="dim")
            yield Select([(Text(name), key) for key, name in self._types],
                         id="eng-plan-type", prompt="Hull")
            with Horizontal(classes="eng-modal-buttons"):
                yield Button("OK", id="eng-plan-ok", variant="primary")
                yield Button("Cancel", id="eng-plan-cancel")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        if event.button.id == "eng-plan-ok":
            value = self.query_one("#eng-plan-type", Select).value
            if isinstance(value, str):
                self.dismiss()
                self._on_choice(value)
                return
        self.dismiss()


class ShoppingModal(ModalScreen):
    """The shopping list, the nearest traders filled in when they arrive."""

    BINDINGS = [Binding("escape", "dismiss", "Close")]

    def __init__(self, block, key: str, kinds: list[str],
                 find: Optional[Callable[[list], dict]], **kw) -> None:
        super().__init__(**kw)
        self._block = block
        self._key = key
        self._kinds = kinds
        self._find = find

    def compose(self) -> ComposeResult:
        with Vertical(id="eng-modal-outer"):
            yield Label(" Shopping list ", classes="block-title")
            yield Label("Trades are suggestions, from what you hold beyond the build's "
                        "own needs.", id="eng-shop-note", classes="dim")
            yield VerticalScroll(id="eng-shop-rows")
            with Horizontal(classes="eng-modal-buttons"):
                yield Button("Close", id="eng-shop-close")

    def on_mount(self) -> None:
        from core.windows import engineering as EW
        self._show(EW.shopping(self._block.core, self._key))
        if self._kinds and self._find is not None:
            self._note("Finding the nearest traders…")
            threading.Thread(target=self._work, daemon=True, name="eng-traders").start()

    def _work(self) -> None:
        try:
            found = self._find(self._kinds)
        except Exception:
            found = {}
        self.app.call_from_thread(self._traders, found)

    def _traders(self, found) -> None:
        from core.windows import engineering as EW
        self._note("Trades are suggestions, from what you hold beyond the build's own needs.")
        self._show(EW.shopping(self._block.core, self._key, found or {}))

    def _show(self, rows) -> None:
        try:
            scroll = self.query_one("#eng-shop-rows", VerticalScroll)
        except Exception:
            return
        scroll.remove_children()
        widgets = self._block.render_rows(rows)
        if widgets:
            scroll.mount(*widgets)

    def _note(self, text: str) -> None:
        try:
            self.query_one("#eng-shop-note", Label).update(text)
        except Exception:
            pass

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        self.dismiss()


class OnFootImportModal(ModalScreen):
    """Read an EDOMH paste on a worker thread, then file each plan in it;
    ``on_done()`` once imported."""

    BINDINGS = [Binding("escape", "dismiss", "Cancel")]

    def __init__(self, plugin, on_done: Callable[[], None], **kw) -> None:
        super().__init__(**kw)
        self._plugin = plugin
        self._on_done = on_done
        self._drafts: list[dict] = []
        self._link = ""
        self._busy = False

    def compose(self) -> ComposeResult:
        with Vertical(id="eng-modal-outer"):
            yield Label(" Import on-foot plan ", classes="block-title")
            yield Label(FOOT_HINT, classes="dim eng-modal-hint")
            yield TextArea("", id="foot-import-text")
            yield VerticalScroll(id="foot-import-scopes")
            yield Label("", id="foot-import-status", classes="dim")
            with Horizontal(classes="eng-modal-buttons"):
                yield Button("Read", id="foot-import-ok", variant="primary")
                yield Button("Close", id="foot-import-cancel")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        if event.button.id == "foot-import-cancel":
            self.dismiss()
            return
        if self._busy:
            return
        if self._drafts:
            for i, d in enumerate(self._drafts):
                scope = self.query_one(f"#foot-scope-{i}", Select).value
                self._plugin.add(d, scope if isinstance(scope, str) else "all", self._link)
            self.dismiss()
            self._on_done()
            return
        text = self.query_one("#foot-import-text", TextArea).text.strip()
        if not text:
            self._status("Nothing to import.")
            return
        self._busy = True
        self._link = text.split()[0]
        self._status("Reading…")
        threading.Thread(target=self._work, args=(text,), daemon=True,
                         name="onfoot-import").start()

    def _work(self, text: str) -> None:
        from core import onfoot_import
        from core.builds import redirect_target
        try:
            drafts = onfoot_import.drafts(text, fetch=redirect_target)
            self.app.call_from_thread(self._read, drafts, None)
        except Exception as exc:
            self.app.call_from_thread(self._read, None, str(exc) or type(exc).__name__)

    def _read(self, drafts, error) -> None:
        self._busy = False
        if error:
            self._status(Text(error))
            return
        self._drafts = drafts
        box = self.query_one("#foot-import-scopes", VerticalScroll)
        widgets = []
        for i, d in enumerate(drafts):
            widgets.append(Label(Text(f"{d['name']} — {d['summary']}")))
            guess = self._plugin.guess_scope(d.get("item"))
            widgets.append(Select([(Text(label), scope)
                                   for scope, label in self._plugin.candidates(d.get("item"))],
                                  id=f"foot-scope-{i}", value=guess, allow_blank=False))
        box.mount(*widgets)
        self.query_one("#foot-import-ok", Button).label = "Import"
        self._status("File each plan overall, or against the suit or weapon it is for.")

    def _status(self, text) -> None:
        try:
            self.query_one("#foot-import-status", Label).update(text)
        except Exception:
            pass


class PickModal(ModalScreen):
    """Choose one of ``choices`` ([(key, label)]); ``on_choice(key)``."""

    BINDINGS = [Binding("escape", "dismiss", "Cancel")]

    def __init__(self, title: str, prompt: str, choices, on_choice: Callable[[str], None],
                 **kw) -> None:
        super().__init__(**kw)
        self._title, self._prompt, self._choices = title, prompt, list(choices)
        self._on_choice = on_choice

    def compose(self) -> ComposeResult:
        with Vertical(id="eng-modal-outer", classes="eng-modal-small"):
            yield Label(f" {self._title} ", classes="block-title")
            yield Label(self._prompt, classes="dim")
            yield Select([(Text(label), key) for key, label in self._choices], id="pick-choice",
                         prompt="—")
            with Horizontal(classes="eng-modal-buttons"):
                yield Button("OK", id="pick-ok", variant="primary")
                yield Button("Cancel", id="pick-cancel")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        value = self.query_one("#pick-choice", Select).value
        self.dismiss()
        if event.button.id == "pick-ok" and isinstance(value, str):
            self._on_choice(value)


class _FormModal(ModalScreen):
    BINDINGS = [Binding("escape", "dismiss", "Cancel")]
    TITLE_TEXT = ""

    def __init__(self, on_done: Callable[[], None], **kw) -> None:
        super().__init__(**kw)
        self._on_done = on_done

    def compose(self) -> ComposeResult:
        with Vertical(id="eng-modal-outer", classes="eng-modal-small"):
            yield Label(f" {self.TITLE_TEXT} ", classes="block-title")
            yield from self.fields()
            with Horizontal(classes="eng-modal-buttons"):
                yield Button("OK", id="form-ok", variant="primary")
                yield Button("Cancel", id="form-cancel")

    def fields(self):
        return
        yield

    def value(self, wid: str):
        v = self.query_one(f"#{wid}", Select).value
        return None if v is Select.BLANK else v

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        if event.button.id == "form-ok" and self.apply() is False:
            return
        self.dismiss()
        if event.button.id == "form-ok":
            self._on_done()

    def apply(self):
        return None


class AddRecipeModal(_FormModal):
    TITLE_TEXT = "Add on-foot recipe"

    def __init__(self, plugin, on_done, **kw) -> None:
        super().__init__(on_done, **kw)
        self._plugin = plugin

    def fields(self):
        p = self._plugin
        yield Select([(Text("New plan"), "")] + [
            (Text(f"{x.get('name', '')} · {p.scope_label(x.get('scope', 'all'))}"), pid)
            for pid, x in p.plans()], id="ar-plan", value="", allow_blank=False)
        yield Input("My plan", id="ar-name", placeholder="Name of a new plan")
        yield Select([(Text(label), scope) for scope, label in p.candidates(None)],
                     id="ar-scope", value="all", allow_blank=False)
        yield Select([(Text(label), r) for r, label in p.recipe_choices()], id="ar-recipe",
                     prompt="Recipe")
        yield Input("1", id="ar-count", placeholder="Rolls", type="integer")

    def apply(self):
        recipe = self.value("ar-recipe")
        if not recipe:
            return False
        try:
            n = max(1, int(self.query_one("#ar-count", Input).value or 1))
        except ValueError:
            n = 1
        self._plugin.add_recipe(self.value("ar-plan") or None, recipe, n,
                                self.query_one("#ar-name", Input).value.strip(),
                                self.value("ar-scope") or "all")


class CraftModal(_FormModal):
    TITLE_TEXT = "Plan broker unlock or synthesis"

    def __init__(self, plugin, choices, on_done, **kw) -> None:
        super().__init__(on_done, **kw)
        self._plugin = plugin
        self._choices = choices

    def fields(self):
        yield Select([(Text(label), f"{kind}|{key}") for kind, key, label in self._choices],
                     id="cr-what", prompt="What")
        yield Select([(Text(g), g) for g in ("Basic", "Standard", "Premium")], id="cr-grade",
                     value="Basic", allow_blank=False)
        yield Input("1", id="cr-count", placeholder="How many", type="integer")

    def apply(self):
        what = self.value("cr-what")
        if not what:
            return False
        kind, _, key = what.partition("|")
        grade = ""
        if kind == "synthesis":
            have = self._plugin.grades(key)
            grade = self.value("cr-grade") if self.value("cr-grade") in have else have[0]
        try:
            n = max(1, int(self.query_one("#cr-count", Input).value or 1))
        except ValueError:
            n = 1
        self._plugin.add(kind, key, grade, n)


class BlueprintModal(_FormModal):
    TITLE_TEXT = "Blueprint"

    def __init__(self, core, key: str, on_done, **kw) -> None:
        from core.windows import engineering as EW
        super().__init__(on_done, **kw)
        self._core, self._key, self._ew = core, key, EW

    def fields(self):
        yield Select([(Text(label), slot)
                      for slot, label in self._ew.blueprint_slots(self._core, self._key)],
                     id="bp-slot", prompt="Slot")
        yield Select([], id="bp-bp", prompt="Blueprint")
        yield Select([], id="bp-grade", prompt="Grade")
        yield Select([], id="bp-eff", prompt="Experimental (none)")

    def on_select_changed(self, event: Select.Changed) -> None:
        event.stop()
        if event.select.id == "bp-slot":
            bps, effs, _now = self._ew.blueprint_options(self._core, self._key,
                                                         self.value("bp-slot") or "")
            self._top = {k: top for k, _n, top in bps}
            self.query_one("#bp-bp", Select).set_options([(Text(n), k) for k, n, _t in bps])
            self.query_one("#bp-eff", Select).set_options([(Text(n), k) for k, n in effs])
        elif event.select.id == "bp-bp":
            top = getattr(self, "_top", {}).get(self.value("bp-bp"), 0)
            self.query_one("#bp-grade", Select).set_options(
                [(Text(f"G{g}"), g) for g in range(top, 0, -1)])

    def apply(self):
        slot, bp = self.value("bp-slot"), self.value("bp-bp")
        if not slot or not bp:
            return False
        self._ew.set_blueprint(self._core, self._key, slot, bp,
                               int(self.value("bp-grade") or 1), self.value("bp-eff") or "")


class ExportModal(ModalScreen):
    """Send the ship as fitted, or its target, to EDSY or Coriolis (opened in
    the browser, and the link copied), or copy it as SLEF for Inara."""

    BINDINGS = [Binding("escape", "dismiss", "Close")]

    def __init__(self, core, key: str, choices, **kw) -> None:
        super().__init__(**kw)
        self._core, self._key, self._choices = core, key, list(choices)

    def compose(self) -> ComposeResult:
        with Vertical(id="eng-modal-outer", classes="eng-modal-small"):
            yield Label(" Export build ", classes="block-title")
            yield Select([(Text(label), which) for which, label in self._choices],
                         id="ex-which", value=self._choices[0][0], allow_blank=False)
            with Horizontal(classes="eng-modal-buttons"):
                yield Button("EDSY", id="ex-edsy", variant="primary")
                yield Button("Coriolis", id="ex-coriolis")
                yield Button("SLEF (Inara)", id="ex-slef")
                yield Button("Close", id="ex-close")
            yield Label("", id="ex-status", classes="dim")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        bid = event.button.id
        if bid == "ex-close":
            self.dismiss()
            return
        from core import builds, clipboard
        from core.windows import engineering as EW
        which = self.query_one("#ex-which", Select).value
        build = EW.export_build(self._core, self._key, which if isinstance(which, str) else "")
        if not build:
            return
        if bid == "ex-slef":
            ok, _how = clipboard.copy(builds.slef(build))
            msg = "SLEF copied: paste it into Inara's ship import." if ok \
                else "No clipboard here to copy to."
        else:
            import webbrowser
            url = builds.edsy_url(build) if bid == "ex-edsy" else builds.coriolis_url(build)
            ok, _how = clipboard.copy(url)
            opened = False
            try:
                opened = webbrowser.open(url)
            except Exception:
                pass
            msg = ("Opened in your browser" if opened else "Not opened") + \
                (", and the link copied." if ok else ".")
        self.query_one("#ex-status", Label).update(Text(msg))


class NewFootPlanModal(_FormModal):
    """A plan for a suit or weapon model, owned or not: the class it is, the
    class wanted, and the mods to add."""

    TITLE_TEXT = "New on-foot plan"

    def __init__(self, plugin, on_done, **kw) -> None:
        super().__init__(on_done, **kw)
        self._plugin = plugin

    def fields(self):
        from components.onfoot import MODELS, model_name
        yield Select([(Text(model_name(b)), b) for b in MODELS], id="nf-model",
                     value=MODELS[0], allow_blank=False)
        yield Input("", id="nf-name", placeholder="Name (the model's when blank)")
        grades = [(Text(f"G{g}"), g) for g in range(1, 6)]
        yield Select(grades, id="nf-have", value=1, allow_blank=False, prompt="Class now")
        yield Select(grades, id="nf-want", value=5, allow_blank=False, prompt="Class wanted")
        yield SelectionList(*[(label, r) for r, label in self._plugin.mod_choices(MODELS[0])],
                            id="nf-mods")
        yield Label("", id="nf-note", classes="dim")

    def on_select_changed(self, event: Select.Changed) -> None:
        event.stop()
        if event.select.id == "nf-model" and isinstance(event.value, str):
            mods = self.query_one("#nf-mods", SelectionList)
            mods.clear_options()
            mods.add_options([(label, r) for r, label in self._plugin.mod_choices(event.value)])

    def apply(self):
        pid = self._plugin.new_plan(self.query_one("#nf-name", Input).value.strip(),
                                    self.value("nf-model"), int(self.value("nf-have") or 1),
                                    int(self.value("nf-want") or 5),
                                    list(self.query_one("#nf-mods", SelectionList).selected))
        if not pid:
            self.query_one("#nf-note", Label).update(
                Text("Nothing to do: pick a higher class or a mod."))
            return False

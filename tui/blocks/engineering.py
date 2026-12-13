"""tui/blocks/engineering.py — Engineering window (Textual): Fitting, On foot,
Unlocks and Materials.

Fitting draws core/windows/engineering.py's view in two equal halves: each
slot and what is fitted on the left, the target on the right, and below them
the work left beside the materials it takes. The ship list, and the buttons
for the target build, run along the top.
"""
from __future__ import annotations

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import Label, Static, TabbedContent, TabPane
from tui.select import Select

from core.windows import engineering as EW
from tui.block_base import TuiBlock

#: Slot states → the target's class.
_STATE_CLS = {"module": "health-crit", "added": "health-crit", "eng": "health-warn"}


class EngineeringBlock(TuiBlock):
    BLOCK_TITLE = "ENGINEERING"

    def __init__(self, core, **kw) -> None:
        super().__init__(core, **kw)
        self._key = ""
        self._shown: list = []
        self._apply_shown: list = []
        self._foot_shown: list = []

    def compose(self) -> ComposeResult:
        yield Label("ENGINEERING", classes="block-title")
        with TabbedContent(id="eng-tabs"):
            with TabPane("Fitting", id="eng-pane-fitting"):
                yield Select([], id="eng-ship", prompt="Ship", allow_blank=True)
                with Horizontal(id="eng-actions"):
                    yield Static(">> Target", id="eng-target-btn", classes="footer-lbl")
                    yield Static(">> Blueprint", id="eng-bp-btn", classes="footer-lbl")
                    yield Static(">> Clear", id="eng-clear-btn", classes="footer-lbl")
                    yield Static(">> Export", id="eng-export-btn", classes="footer-lbl")
                    yield Static(">> Shopping list", id="eng-shop-btn", classes="footer-lbl")
                with Horizontal(id="eng-plan-bar"):
                    yield Select([], id="eng-apply", prompt="Apply to", allow_blank=True)
                    with Horizontal(id="eng-plan-actions"):
                        yield Static(">> Apply", id="eng-apply-btn", classes="footer-lbl")
                        yield Static(">> Delete plan", id="eng-delete-btn",
                                     classes="footer-lbl")
                yield VerticalScroll(id="eng-fit")
                with Horizontal(id="eng-lower"):
                    yield VerticalScroll(id="eng-work", classes="eng-half")
                    yield VerticalScroll(id="eng-needs", classes="eng-half")
            with TabPane("On foot", id="eng-pane-onfoot"):
                yield Select([], id="eng-foot-pick", prompt="Plan", allow_blank=True)
                with Horizontal(id="eng-foot-actions"):
                    yield Static(">> Import", id="eng-foot-import-btn", classes="footer-lbl")
                    yield Static(">> Add recipe", id="eng-foot-add-btn", classes="footer-lbl")
                    yield Static(">> Delete plan", id="eng-foot-remove-btn",
                                 classes="footer-lbl")
                    yield Static(">> Undo", id="eng-foot-undo-btn", classes="footer-lbl")
                yield Label("Click a recipe to mark one roll done.", id="eng-foot-status",
                            classes="dim")
                yield VerticalScroll(id="eng-foot")
            with TabPane("Crafting", id="eng-pane-crafting"):
                with Horizontal(id="eng-craft-actions"):
                    yield Static(">> Add", id="eng-craft-add-btn", classes="footer-lbl")
                    yield Static(">> Remove", id="eng-craft-remove-btn", classes="footer-lbl")
                    yield Static(">> Undo", id="eng-craft-undo-btn", classes="footer-lbl")
                yield Label("Click a plan to mark one done.", id="eng-craft-status",
                            classes="dim")
                yield VerticalScroll(id="eng-craft")
            with TabPane("Unlocks", id="eng-pane-unlocks"):
                yield VerticalScroll(id="eng-unlocks")
            with TabPane("Materials", id="eng-pane-materials"):
                with TabbedContent(id="eng-mat-tabs"):
                    for key, label in EW.GRADES:
                        with TabPane(label, id=f"eng-mat-pane-{key}"):
                            yield VerticalScroll(id=f"eng-mat-{key}")

    # ── Refresh ───────────────────────────────────────────────────────────────

    def refresh_data(self) -> None:
        plug = self.core._plugins.get("onfoot")
        if plug is not None:
            self._sync_select("#eng-foot-pick",
                              EW.foot_choices(self.core) + [(EW.NEW_PLAN, "New plan…")],
                              plug.selected(), "_foot_shown")
            self._show("#eng-foot-remove-btn", plug.selected() != EW.ALL_PLANS)
        self._fill("#eng-foot", EW.onfoot_tab(self.core).rows)
        self._fill("#eng-craft", EW.crafting_tab(self.core).rows)
        self._fill("#eng-unlocks", EW.unlocks_tab(self.core).rows)
        for page in EW.materials(self.core).pages:
            self._fill(f"#eng-mat-{page.id}", page.rows)
        self._refresh_fitting()

    def _refresh_fitting(self) -> None:
        v = EW.fitting(self.core)
        self._key = v.key
        self._sync_select("#eng-ship", EW.choices(self.core), v.key, "_shown")
        self._sync_select("#eng-apply", v.apply_to,
                          v.apply_to[0][0] if v.apply_to else None, "_apply_shown")
        self._show("#eng-target-btn", bool(v.key), ">> Build" if v.planned else ">> Target")
        self._show("#eng-clear-btn", v.has_target and not v.planned)
        self._show("#eng-bp-btn", bool(v.key) and (v.has_target or not v.planned))
        self._show("#eng-export-btn", bool(v.key) and bool(EW.export_choices(self.core, v.key)))
        self._show("#eng-shop-btn", v.short > 0)
        try:
            self.query_one("#eng-plan-bar").display = v.planned
        except Exception:
            pass
        self._fill_slots(v)
        try:
            self.query_one("#eng-lower").display = v.working
        except Exception:
            pass
        self._fill("#eng-work", [EW.R.hdr("Work left")]
                   + (v.work if v.working else []))
        self._fill("#eng-needs", [EW.R.hdr("Materials")] + (v.needs if v.working else []))

    def _fill_slots(self, v) -> None:
        try:
            scroll = self.query_one("#eng-fit", VerticalScroll)
        except Exception:
            return
        scroll.remove_children()
        widgets = self.render_rows(EW.head_rows(v))
        lead = max((len(s.label) for s in v.slots), default=4)
        right_head = "BUILD" if v.planned else "TARGET"
        lead = max(lead, 4)
        split = v.working
        widgets.append(self._pair(
            self._cell("SLOT", lead, right_head if v.planned else "FITTED", "",
                       "section-hdr", ""),
            [Label(right_head, classes="eng-mod section-hdr")] if split and not v.planned else [],
            split))
        for s in v.slots:
            if v.planned:
                left = self._cell(s.label, lead, s.target, s.target_eng, "", "dim")
                widgets.append(self._pair(left, [], split))
                continue
            left = self._cell(s.label, lead, s.current, s.current_eng,
                              "dim" if s.state == "removed" else "", "dim")
            right: list = []
            if split:
                eng_cls = "health-warn" if s.state in ("eng", "module", "added") else "dim"
                right = self._cell("", 0, s.target if s.state != "removed" else "—",
                                   s.target_eng,
                                   _STATE_CLS.get(s.state, "") if s.state != "eng" else "",
                                   eng_cls)
            widgets.append(self._pair(left, right, split))
        scroll.mount(*widgets)

    @staticmethod
    def _cell(label: str, lead: int, name: str, eng: str, cls: str, eng_cls: str) -> list:
        mod = Label(name or "—", classes=f"eng-mod {cls}".strip())
        if lead:
            key = Label(label, classes="section-hdr" if "section-hdr" in cls else "eng-slot")
            key.styles.width = lead + 2
            out: list = [Horizontal(key, mod, classes="eng-line")]
        else:
            out = [mod]
        if eng:
            sub = Label(eng, classes=f"eng-mod {eng_cls}")
            sub.styles.padding = (0, 1, 0, 3 + (lead + 2 if lead else 0))
            out.append(sub)
        return out

    @staticmethod
    def _pair(left: list, right: list, split: bool = True) -> Horizontal:
        if not split:
            return Horizontal(Vertical(*left, classes="eng-whole"), classes="eng-pair")
        return Horizontal(Vertical(*left, classes="eng-half"),
                          Vertical(*right, classes="eng-half"), classes="eng-pair")

    def _sync_select(self, selector: str, options, value, attr: str) -> None:
        try:
            sel = self.query_one(selector, Select)
        except Exception:
            return
        if options != getattr(self, attr):
            setattr(self, attr, list(options))
            sel.set_options([(Text(label), key) for key, label in options])
        if value is not None and any(k == value for k, _l in options) and sel.value != value:
            sel.value = value

    def _show(self, selector: str, visible: bool, text: str | None = None) -> None:
        try:
            w = self.query_one(selector, Static)
            w.display = visible
            if text is not None:
                w.update(text)
        except Exception:
            pass

    def _fill(self, selector: str, rows) -> None:
        try:
            scroll = self.query_one(selector, VerticalScroll)
        except Exception:
            return
        scroll.remove_children()
        widgets = self.render_rows(rows)
        if widgets:
            scroll.mount(*widgets)

    # ── Actions ───────────────────────────────────────────────────────────────

    def _plugin(self):
        return self.core._plugins.get("engineering")

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id == "eng-foot-pick":
            event.stop()
            plug = self.core._plugins.get("onfoot")
            pid = event.value
            if plug is None or not isinstance(pid, str) or pid == plug.selected():
                return
            if pid == EW.NEW_PLAN:
                from tui.eng_modals import NewFootPlanModal
                self._foot_shown = []
                self.app.push_screen(NewFootPlanModal(plug, self.refresh_data))
                return
            plug.select(pid)
            self.refresh_data()
            return
        if event.select.id != "eng-ship":
            return
        event.stop()
        key = event.value
        eng = self._plugin()
        if not isinstance(key, str) or eng is None or key == self._key:
            return
        if key == EW.NEW_PLAN:
            self._new_plan()
            return
        eng.select(key)
        self._refresh_fitting()

    def _new_plan(self) -> None:
        from tui.eng_modals import NewPlanModal
        eng = self._plugin()

        def chosen(ship_type: str) -> None:
            eng.add_plan(ship_type)
            self._refresh_fitting()
            self._open_target()
        self.app.push_screen(NewPlanModal(EW.ship_types(self.core), chosen))
        self._refresh_fitting()

    def _open_target(self) -> None:
        from tui.eng_modals import TargetModal
        eng = self._plugin()
        v = EW.fitting(self.core, self._key)
        if eng is None or not v.key:
            return
        ship_type = v.ship_type

        def read(text):
            return eng.import_build(text, ship_type)

        def got(build):
            eng.set_target(v.key, build)
            self._refresh_fitting()

        title = f"Build for {v.label}" if v.planned else f"Target build for {v.label}"
        self.app.push_screen(TargetModal(title, read, got, current=v.target_url))

    def _label(self, selector: str, text: str) -> None:
        try:
            self.query_one(selector, Label).update(text)
        except Exception:
            pass

    def _foot_status(self, text: str) -> None:
        self._label("#eng-foot-status", text)

    def _craft_click(self, wid: str) -> None:
        from tui.eng_modals import CraftModal, PickModal
        craft = self.core._plugins.get("crafting")
        if craft is None:
            return
        if wid == "eng-craft-add-btn":
            self.app.push_screen(CraftModal(craft, EW.crafting_choices(), self.refresh_data))
        elif wid == "eng-craft-remove-btn":
            plans = craft.plans()
            if plans:
                self.app.push_screen(PickModal(
                    "Remove plan", "Which plan?", [(pid, craft.label(p)) for pid, p in plans],
                    lambda pid: (craft.remove(pid), self.refresh_data())))
        elif wid == "eng-craft-undo-btn":
            what = craft.undo()
            self._label("#eng-craft-status", f"Took back one {what}." if what
                        else "Nothing to take back.")
            self.refresh_data()

    def row_action(self, action: str) -> None:
        if action.startswith(EW.CRAFT_ACTION):
            craft = self.core._plugins.get("crafting")
            if craft is not None and craft.mark(action[len(EW.CRAFT_ACTION):]):
                self._label("#eng-craft-status", "One marked done.")
            self.refresh_data()
            return
        plug = self.core._plugins.get("onfoot")
        if plug is None or not action.startswith(EW.ROLL_ACTION):
            return
        pid, _, recipe = action[len(EW.ROLL_ACTION):].partition(":")
        if plug.mark(pid, recipe):
            from core.armory import recipe_label
            self._foot_status(f"One roll of {recipe_label(recipe)} marked done.")
        self.refresh_data()

    def _foot_click(self, wid: str) -> None:
        from tui.eng_modals import OnFootImportModal, PickModal
        plug = self.core._plugins.get("onfoot")
        if plug is None:
            return
        if wid == "eng-foot-import-btn":
            self.app.push_screen(OnFootImportModal(plug, self.refresh_data))
        elif wid == "eng-foot-add-btn":
            from tui.eng_modals import AddRecipeModal
            self.app.push_screen(AddRecipeModal(plug, self.refresh_data))
        elif wid == "eng-foot-remove-btn" and plug.selected() != EW.ALL_PLANS:
            pid = plug.selected()
            name = (plug.plan(pid) or {}).get("name", "")
            self.app.push_screen(PickModal(
                "Delete plan", f"Forget the on-foot plan {name}?", [("yes", "Delete it")],
                lambda _k: (plug.remove(pid), self.refresh_data())))
        elif wid == "eng-foot-undo-btn":
            what = plug.undo()
            self._foot_status(f"Took back one roll of {what}." if what
                              else "Nothing to take back.")
            self.refresh_data()

    def on_click(self, event) -> None:
        wid = str(getattr(event.widget, "id", ""))
        if wid.startswith("eng-foot-") and wid.endswith("-btn"):
            event.stop()
            self._foot_click(wid)
            return
        if wid.startswith("eng-craft-") and wid.endswith("-btn"):
            event.stop()
            self._craft_click(wid)
            return
        if wid == "eng-export-btn":
            event.stop()
            from tui.eng_modals import ExportModal
            choices = EW.export_choices(self.core, self._key)
            if choices:
                self.app.push_screen(ExportModal(self.core, self._key, choices))
            return
        if wid == "eng-bp-btn":
            event.stop()
            from tui.eng_modals import BlueprintModal
            if self._key and EW.blueprint_slots(self.core, self._key):
                self.app.push_screen(BlueprintModal(self.core, self._key,
                                                    self._refresh_fitting))
            return
        eng = self._plugin()
        if eng is None or not wid.startswith("eng-") or not wid.endswith("-btn"):
            return
        event.stop()
        if wid == "eng-target-btn":
            self._open_target()
        elif wid == "eng-clear-btn":
            eng.set_target(self._key, None)
            self._refresh_fitting()
        elif wid == "eng-apply-btn":
            ship = self.query_one("#eng-apply", Select).value
            if isinstance(ship, str):
                name = dict(self._apply_shown).get(ship, "the ship")
                ask = (f"Replace {name}'s target with this plan?" if eng.target(ship)
                       else f"Make this plan {name}'s target?")
                self._confirm(ask, lambda: eng.apply_plan(self._key, ship)
                              and self._refresh_fitting())
        elif wid == "eng-delete-btn":
            self._confirm("Forget this planned build?",
                          lambda: (eng.delete_plan(self._key), self._refresh_fitting()))
        elif wid == "eng-shop-btn":
            from tui.eng_modals import ShoppingModal
            kinds = EW.trade_kinds(self.core, self._key)
            self.app.push_screen(ShoppingModal(self, self._key, kinds,
                                               lambda ks: eng.nearest_traders(ks)))

    def _confirm(self, text: str, then) -> None:
        from tui.confirm_modal import ConfirmModal

        def done(ok) -> None:
            if ok:
                then()
        try:
            self.app.push_screen(ConfirmModal(text), done)
        except Exception:
            then()

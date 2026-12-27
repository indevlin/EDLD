"""tui/theme.py — Textual CSS for the EDLD TUI.

Colors match the theme requested via [UI] Theme config key.
"""

# ── Structural CSS (layout, spacing — no colors) ─────────────────────────────
#
# The EDCARS layout: a rail of section buttons down the left, and the shown
# section's windows in columns beside it (tui/app.py, core/edcars.py).

STRUCTURAL_CSS = """
/* EDCARS DISPLAY: Panels (tui/panels.py). */
TilesRow {
    grid-gutter: 0 1;
    height: 4;
    margin: 0 0 1 0;
}
Tile {
    height: 4;
    border: round $border;
    background: $title-bg;
    padding: 0 1;
}
PanelBox {
    height: auto;
    border: round $border;
    background: $title-bg;
    margin: 0 0 1 0;
}
PairBox {
    height: auto;
    layout: horizontal;
}
PairBox > PanelBox {
    width: 1fr;
}

/* Screen stacks Header / dashboard / Footer vertically. */
Screen {
    layout: vertical;
}

/* The rail and the section beside it fill the space between header and footer. */
#edcars-body {
    layout: horizontal;
    width: 100%;
    height: 1fr;
}
#edcars-strip {
    height: 1;
    padding: 0 1;
    background: $title-bg;
    color: $fg;
}
#edcars-rail {
    width: 20;
    height: 100%;
    background: $bg;
}
.edcars-pill {
    width: 100%;
    height: 1;
    min-width: 8;
    border: none;
    margin: 0 0 1 0;
    padding: 0 1;
    content-align: right middle;
    text-style: bold;
    background: $title-bg;
    color: $fg;
}
.edcars-pill.-current {
    background: $accent;
    color: $bg;
}
#edcars-pages { width: 1fr; height: 100%; }
.edcars-page { width: 100%; height: 100%; }
.edcars-col { height: 100%; }
.edcars-col > * { height: 1fr; }

/* The Role slot: its bar, then the view it shows. */
#block-role { height: 1fr; }
#role-bar { height: 3; padding: 0 1; }
#role-bar Label { height: 3; content-align: left middle; }
.role-select { width: 22; }
#role-why { width: 1fr; }
#role-views { height: 1fr; }
#role-views > * { height: 1fr; }
#role-none { padding: 1 2; }

/* The Ship window: Stats and Cargo side by side. */
#sh-stats, #sh-mods-scroll { height: 1fr; }

/* Blocks: no auto-height, no margin (border provides visual separation). */
TuiBlock {
    border: solid $border;
    background: $block-bg;
    margin: 0;
    height: auto;
    padding: 0;
}

/* Inner scrollable / tabbed content fills remaining space after the title bar. */
TuiBlock > VerticalScroll { height: 1fr; }
TuiBlock > TabbedContent  { height: 1fr; }


.block-title {
    background: $title-bg;
    color: $accent;
    text-style: bold;
    padding: 0 1;
    border-bottom: solid $border;
}

/* Update-available notice bar — sits between Textual header and dashboard.
   Height toggled in Python: 0 when empty, 1 when an update is available. */
#update-notice-bar {
    height: 0;
    background: $title-bg;
    padding: 0 1;
}


.kv-row {
    height: 1;
    padding: 0 1;
}

.key  { color: $dim; width: 1fr; }
.val  { color: $fg; width: auto; text-align: right; }

.health-good { color: $green;  }
.health-warn { color: $amber;  }
.health-crit { color: $red; text-style: bold; }

.status-ready  { color: $green; }
.status-active { color: $amber; }
.dim           { color: $fg;    }
.highlight     { color: $amber; }
.subnote       { padding-left: 3; color: $dim; }

.section-hdr {
    color: $accent;
    text-style: bold;
    padding: 0 1;
    margin-top: 0;
}
/* Commander headers are block-title / block-hdr2 — margin handled by class */

.sep {
    color: $border;
    padding: 0 1;
}

.alert-entry { padding: 0 1; height: 1; }

/* ── The Helm panel along the foot (tui/blocks/helm.py) ───────────────────── */
#block-helm { height: 1fr; }
#helm-note { color: $amber; padding: 0 1; height: auto; }
#helm-status { color: $dim; padding: 0 1; height: 1; }
#helm-groups { height: auto; grid-gutter: 0 0; padding: 0 1; grid-rows: auto; }
.helm-group { height: auto; }
.helm-group-title { color: $accent; text-style: bold; height: 1; }
.helm-buttons { height: auto; grid-gutter: 0 1; grid-rows: 1; }
.helm-buttons Button {
    width: 100%;
    height: 1;
    min-width: 4;
    border: none;
    padding: 0 1;
    margin: 0;
    text-wrap: nowrap;
    text-overflow: ellipsis;
    background: $title-bg;
    color: $fg;
}
.helm-buttons Button:hover { background: $border; color: $accent; }
.helm-buttons Button.helm-on { background: #2b6a37; color: #e8ffe8; text-style: bold; }
.helm-buttons Button:focus { text-style: bold; color: $accent; }
.helm-buttons Button.-disabled { color: $dim; background: $block-bg; }
.helm-buttons Button.helm-bar { content-align: center middle; text-align: center; }

/* ── Navigation block: compact single-row inputs and buttons ───────────────── */
/* Textual's default Input/Button are height 3 with a border ("chunky").  In the
   Navigation routing tabs we collapse them to a single row each. */
#nav-tabs Input {
    height: 1;
    border-top: none;
    border-bottom: none;
    border-left: solid $dim;
    border-right: solid $dim;
    padding: 0 1;
    margin: 0 0 1 0;
    background: $bg;
}
#nav-tabs Input:focus {
    border-left: solid $accent;
    border-right: solid $accent;
    background: $bg;
}
#nav-tabs Button {
    height: 1;
    min-height: 1;
    border: none;
    padding: 0 2;
    margin: 0 0 1 0;
}

/* ── SepRow color (resolved here where palette substitution runs) ─────────── */
SepRow { color: $border; }

/* ── Preferences screen ─────────────────────────────────────────────────────── */
PreferencesScreen {
    align: center middle;
}

#prefs-outer {
    width: 92%;
    height: 92%;
    background: $block-bg;
    border: solid $accent;
}

/* The page column down the left and the page beside it. */
#pref-body { height: 1fr; }
#pref-nav {
    width: 18;
    height: 1fr;
    padding: 0;
    border: none;
    background: $title-bg;
    color: $dim;
    scrollbar-size-vertical: 1;
}
#pref-nav:focus { border: none; }
#pref-nav > .option-list--option { padding: 0 1; }
#pref-nav > .option-list--option-hover { color: $fg; background: $title-bg; }
#pref-nav > .option-list--option-highlighted {
    color: $accent;
    background: $block-bg;
    text-style: bold;
}
#pref-nav:focus > .option-list--option-highlighted {
    color: $bg;
    background: $accent;
    text-style: bold;
}
#pref-pages { width: 1fr; height: 1fr; }

#pref-btn-row {
    height: 3;
    padding: 0 1;
    align: right middle;
}

#pref-restart-note {
    width: 1fr;
    color: $amber;
}

/* The deposit window.  It reuses the preferences row styles, which size the
   label column at 45% — fine inside #prefs-outer, and a chasm in a modal that
   had no container rule at all and so filled the terminal.  A fixed, centered
   box keeps the labels next to their controls at any width. */
DepositScreen, HotspotScreen {
    align: center middle;
}

#hotspot-dialog {
    width: 76;
    height: auto;
    max-height: 90%;
    padding: 1;
    background: $block-bg;
    border: solid $accent;
}
#hotspot-dialog .key { width: 30%; }
#hotspot-fields { height: auto; }
.mining-footer { height: 1; }
#surface-split { height: 1fr; }
#surface-scroll { width: 1fr; }
#hotspots-scroll, #sites-scroll { overflow-x: auto; }
.mining-row { width: auto; min-width: 100%; }
.mining-row Label { width: auto; }

#deposit-dialog {
    width: 76;
    height: auto;
    max-height: 90%;
    padding: 1;
    background: $block-bg;
    border: solid $accent;
}

#deposit-dialog .key { width: 30%; }
#deposit-fields { height: auto; }

/* Notes: a few wrapped lines, label at the top rather than the middle so it
   stays beside the first line of text however long the note grows. */
#deposit-dialog .dep-note-row .key { content-align: left top; }
#deposit-dialog TextArea.dep-note {
    width: 1fr;
    height: 6;
    background: $bg;
    color: $fg;
    border: round $dim;
}
#deposit-dialog TextArea.dep-note:focus { border: round $accent; }

/* Radio tab: Add and Edit Station.  Same box as the deposit window, for the same
   reason; RadioSet's own border is dropped so it sits like the inputs. */
AddStationScreen, EditStationScreen { align: center middle; }
#station-dialog {
    width: 76;
    max-width: 95%;
    height: auto;
    max-height: 90%;
    padding: 1;
    background: $block-bg;
    border: solid $accent;
}
#station-dialog .key { width: 30%; }
#station-scope { width: 1fr; height: auto; border: none; background: $block-bg; }

.pref-title {
    padding: 0 1;
    color: $accent;
    text-style: bold;
}

.pref-buttons {
    height: auto;
    padding: 1 1 0 1;
    align: right middle;
}

/* Each pref row is height: auto so text-input rows expand to 3 rows naturally */
.pref-row {
    padding: 0 1;
    layout: horizontal;
    height: auto;
}

/* Label in each row: 45% width, text vertically centered within the row */
.pref-row .key {
    width: 45%;
    color: $dim;
    content-align: left middle;
}

.pref-section { padding: 0 1; margin-top: 1; color: $accent; text-style: bold; }
.pref-result { padding: 0 2; width: 100%; height: auto; }
.pref-note    { padding: 0 1; color: $dim; width: 1fr; }

/* Long text / password inputs: fill remaining width, clearly bordered */
.pref-input    { width: 1fr; border: round $dim; background: $bg; color: $fg; }

/* Medium inputs: commander names, uploader IDs */
.pref-input-sm { width: 24; border: round $dim; background: $bg; color: $fg; }

/* Notification level digit (0–3): 1-row, visible via contrasting background */
.pref-level    { height: 1; width: 3; border: none; background: $border; color: $fg; }

/* Theme selector */
.pref-select   { width: 1fr; }

/* Accent border on focused input */
PreferencesScreen Input:focus { border: round $accent; }

/* Notification level selector — compact width, one per event row */
/* Boolean On/Off selector — just wide enough for "On" / "Off" + arrow */
.pref-bool-sel  { width: 12; }
/* Wide enough for the longest option text plus the dropdown arrow.  12 was
   sized for On/Off and wrapped anything longer — "top-centre" came out as
   "Cent" / "re" across two lines, and "Reserve" as "Rese" / "rve". */
.pref-choice    { width: 18; }
.pref-choice-lg { width: 24; }

/* Notification level selector */
.pref-notif-sel { width: 22; }

/* Terse hint text below a field */
.pref-hint { padding: 0 2; color: $dim; height: 1; }

/* Each page's scroll area fills the height beside the column */
#prefs-outer .pref-page { height: 1fr; }

/* Prevent bare Horizontal containers from expanding inside pref-rows */
.pref-row > Horizontal { height: auto; width: auto; }

PreferencesScreen Switch { height: 1; }
PreferencesScreen Button { height: 3; margin-left: 1; }

/* ── Reports screen ──────────────────────────────────────────────────────────── */

#reports-outer {
    width: 95%;
    height: 95%;
    layout: horizontal;
}

#reports-sidebar {
    width: 24;
    height: 100%;
    background: $block-bg;
    border: solid $accent;
}

#reports-sidebar .block-title { width: 100%; }

#reports-content {
    width: 1fr;
    height: 100%;
    background: $block-bg;
    border: solid $accent;
}

.reports-sidebar-btn {
    width: 100%;
    height: 1;
    border: none;
    background: $block-bg;
    color: $dim;
    padding: 0 1;
}

.reports-sidebar-btn:hover    { background: $title-bg; color: $fg; }
.reports-sidebar-btn.-active  { background: $title-bg; color: $accent; text-style: bold; }

#reports-scroll { height: 1fr; }

/* Section header fused with primary value (HdrRow) */
.hdr-key {
    color: $accent;
    text-style: bold;
    width: 1fr;
}
/* A table heading's column titles (TableHdr): the header's accent. */
.hdr-val {
    color: $accent;
    text-style: bold;
}

/* Block footer strip — use Static labels, not Buttons */
.footer-lbl {
    height: 1;
    padding: 0 1;
    color: $dim;
    background: $title-bg;
}
.footer-lbl:hover { color: $accent; }

/* Cargo header: title left, price-source label right — both get block-title bg */
#cargo-hdr-row {
    height: auto;
    layout: horizontal;
}
#cargo-title     { width: 1fr; }
#cargo-price-src { width: auto; text-align: right; }

#nav-plot-bar, .nav-tool-buttons {
    height: auto;
}
#nav-plot-bar Button, .nav-tool-buttons Button {
    margin-right: 1;
}
#cargo-footer, #nav-footer, #radio-footer {
    height: 1;
    background: $title-bg;
}

/* A footer control sizes to its own label.  Without this a Static defaults to
   filling its Horizontal, so the first control swallows the strip and every
   control after it is laid out off-screen — visible in the DOM, and reachable
   by a click test, but never drawn. */
.footer-lbl { width: auto; }

/* Navigation footer: three controls then a status label taking the slack */
#nav-follow-lbl { width: 1fr; text-align: right; }

/* Cargo footer: two controls then the target name taking the slack */
#cargo-target-lbl { width: 1fr; text-align: right; }

/* ── Sell table modal ──────────────────────────────────────────────────────── */
SellModal { align: center middle; }

#sell-outer {
    width: 90%;
    max-width: 110;
    height: 80%;
    background: $block-bg;
    border: solid $accent;
    padding: 1 2;
}

#sell-title { width: 100%; }
#sell-hint  { width: 100%; margin-bottom: 1; }

/* The tabs take the slack; each pane's scroller then fills its tab, or the
   rows are laid out past the bottom of the modal and never drawn. */
#sell-tabs             { height: 1fr; }
#sell-tabs TabPane     { height: 1fr; padding: 0; }
.sell-rows             { height: 1fr; }

.sell-row   { width: 100%; height: 1; background: $block-bg; }
.sell-name  { width: 1fr; background: transparent; }
.sell-price { width: 14; text-align: right; background: transparent; }
.sell-heading { width: 14; text-align: right; background: transparent; color: $dim; }
.sell-heading.sell-col-name, .sell-heading.sell-col-item { width: 1fr; text-align: left; }
.sell-col-tons { width: 9; }
.sell-col-kind { width: 7; text-align: left; }
.sell-col-held { width: 8; }
.sell-head { background: $block-bg; }

/* Zebra striping.  $row-alt is derived from $block-bg in core.palette rather
   than being a palette entry a theme states, so custom themes get it free.
   It is deliberately NOT $title-bg: that is only six points per channel above
   the block fill, which a 256-colour terminal quantizes onto the same palette
   entry — the stripe vanished in the terminal while showing perfectly in the
   Qt window, which is always truecolor.

   The two labels are transparent above so the row's own fill shows through
   them rather than punching two block-bg holes in the stripe. */
.sell-row-alt { background: $row-alt; }

/* ── Engineering window and its dialogs ────────────────────────────────────── */
#eng-ship  { width: 100%; max-width: 70; }
#eng-actions, #eng-plan-actions, #eng-foot-actions, #eng-craft-actions {
    height: 1; width: 100%;
}
#eng-actions .footer-lbl, #eng-plan-actions .footer-lbl,
#eng-foot-actions .footer-lbl, #eng-craft-actions .footer-lbl { width: auto; margin-right: 2; }
#eng-foot-status, #eng-craft-status { width: 100%; height: 1; }
#eng-plan-bar { height: auto; width: 100%; layout: vertical; }
#eng-apply { width: 100%; max-width: 70; }
#eng-fit { height: 3fr; }
#eng-lower { height: 2fr; }
.eng-pair { height: auto; width: 100%; }
.eng-half { width: 1fr; height: auto; }
.eng-whole { width: 1fr; height: auto; }
#eng-lower .eng-half { height: 100%; }
.eng-pair .eng-half:first-child, #eng-work { margin-right: 1; }
.eng-line { height: 1; width: 100%; padding: 0 0 0 1; }
.eng-slot { color: $dim; }
.eng-mod { width: 1fr; padding: 0 1; }
TargetModal, NewPlanModal, ShoppingModal, OnFootImportModal, PickModal,
AddRecipeModal, CraftModal, BlueprintModal, UpdateModal, ExportModal, NewFootPlanModal {
    align: center middle;
}
#eng-modal-outer {
    width: 76%;
    height: 76%;
    background: $block-bg;
    border: solid $accent;
    padding: 1 2;
}
#eng-modal-outer.eng-modal-small { height: auto; width: 60; }
.eng-modal-hint { width: 100%; margin-bottom: 1; }
#eng-import-text, #foot-import-text { height: 1fr; }
#foot-import-scopes { height: auto; max-height: 12; }
#update-notes { height: 1fr; }
#nf-mods { height: 10; }
#update-status { width: 100%; height: auto; }
#foot-import-status { width: 100%; height: auto; max-height: 8; }
#eng-import-status { width: 100%; height: auto; max-height: 8; }
#eng-shop-rows { height: 1fr; }
.eng-modal-buttons { height: 3; width: 100%; align: right middle; }

/* ── Search modal ──────────────────────────────────────────────────────────── */
SearchModal { align: center middle; }

#search-outer {
    width: 70%;
    height: 70%;
    background: $block-bg;
    border: solid $accent;
    padding: 1 2;
}

#search-title  { width: 100%; }
#search-hint   { width: 100%; margin-bottom: 1; }
#search-input  { width: 100%; margin-bottom: 0; }
#search-status { width: 100%; height: 1; }
#search-results { height: 1fr; margin-top: 1; }

.search-result-btn {
    width: 100%;
    height: 1;
    border: none;
    background: $block-bg;
    color: $fg;
    padding: 0 1;
    text-align: left;
}
.search-result-btn:hover { background: $title-bg; color: $accent; }

/* Commander: hdr1 has title-bg but NO bottom border — hdr2 supplies that */
#cmdr-hdr1 { border-bottom: none; }

/* Crew name row: Horizontal with two Labels acting as block title */
#crew-name-row {
    height: auto;
    background: $title-bg;
    padding: 0 1;
    layout: horizontal;
    border-bottom: solid $border;
}
#crew-name-lbl { color: $accent; text-style: bold; width: 1fr; }
#crew-type-lbl { color: $accent; text-align: right; }

/* Crew rank line: block-title class supplies background + border-bottom */
#crew-rank-lbl { padding: 0 1; height: 1; }

/* Radio tab.  The station list is collapsed to one row, like the Navigation
   inputs: the default Select is three rows with a border, which in a center
   window leaves no room for the readout beneath it. */
#radio-panel   { height: 1fr; }
#radio-select-row { height: auto; margin: 0 0 1 0; }
#radio-select  { height: auto; width: 1fr; }
.radio-edit-btn { width: 3; content-align: center middle; }
#radio-select > SelectCurrent {
    height: 1;
    border: none;
    padding: 0 1;
    background: $title-bg;
    color: $accent;
}
#radio-select:focus > SelectCurrent { border: none; text-style: bold; }
#radio-body    { height: 1fr; }
#radio-problems { height: auto; }

Footer { color: $dim; background: $bg; }
Header { color: $accent; background: $bg; text-style: bold; }

TabbedContent ContentSwitcher { height: 1fr; }
TabPane { padding: 0; }
Tab     { background: $title-bg; color: $dim; }
Tab.-active { color: $accent; text-style: bold; }
"""

# ── Color palettes ────────────────────────────────────────────────────────────
# The palettes themselves live in core/palette.py so the Qt GUI can render the
# same themes without importing anything from this module (and therefore
# without requiring Textual to be installed).  Re-exported under the original
# private name so nothing else in the TUI needs to change.

from core.palette import PALETTES as _PALETTES  # noqa: E402


def _load_custom_palette(css_path) -> dict | None:
    """Parse a custom theme CSS file and extract a TUI palette dict."""
    from core.palette import load_custom_palette
    return load_custom_palette(css_path)


def list_custom_themes() -> list[tuple[str, str]]:
    """Return [(theme_id, stem)] for .css files in themes/custom/."""
    from core.palette import list_custom_themes as _lct
    return _lct()


def build_css(theme_name: str) -> str:
    """Return the full CSS string for a given theme name."""
    # One resolver for both front ends, so a custom theme is found in the same
    # places — the data directory first — whichever interface is running.
    from core.palette import palette_for
    palette = palette_for(theme_name)
    css = STRUCTURAL_CSS
    for var, colour in palette.items():
        css = css.replace(var, colour)
    return css


# A window's name (core/window_names.py) to its Textual DOM id.  Single source
# of the id mapping, shared with tui/app.py.
BLOCK_DOM_ID = {
    "commander":    "block-commander",
    "status":       "block-status",
    "navigation":   "block-nav",
    "career":       "block-career",
    "ship_info":    "block-ship",
    "objectives":   "block-objectives",
    "mining":       "block-mining",
    "surface":      "block-surface",
    "trade":        "block-trade",
    "combat":       "block-combat",
    "outlaw":       "block-outlaw",
    "exploration":  "block-exploration",
    "engineering":  "block-engineering",
    "helm":         "block-helm",
    "role":         "block-role",
}

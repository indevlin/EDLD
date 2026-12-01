"""core/overlay_panels.py — What the overlay shows, and where.

The overlay is not a second dashboard.

Ownership
---------
Panels belong to the components that own the data.

    OVERLAY_PANELS = ("cargo", "cargo_srv")        # ids it can produce

    def overlay_panel(self, panel_id: str, ctx: PanelContext) -> Panel | None:
        ...                                        # None means "not now"

    OVERLAY_CATEGORY = {"cargo_srv": "hud"}        # optional; else "reporting"

Categories
----------
``reporting``  figures for the record and the camera: credits, session and
               career rates, ranks.
``hud``        what bears on what you are doing now, in a line or a few:
               the massacre stack's kills, the ore the missions want, the
               current system's bodies left to map and biology left to sample.

Hidden panels
-------------
When a panel in ``auto`` mode is not currently eligible, the stack either closes up or holds the space.

``collapse``  the stack closes up. Denser, no wasted screen, but the panels
              below move when one appears or goes, and something that moves is
              something you have to re-find rather than glance at.
``reserve``   the space is held. Every panel stays where it was put, at the
              cost of gaps. Steadier to read, and the better default for
              anyone with the overlay on camera.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Iterable, NamedTuple, Optional

#: Where a panel can be placed.
ZONES = ("left", "centre", "right", "dock-left", "dock-right")

#: Which window each zone is drawn in. The top bar holds three columns; each
#: dock is its own window so it can be sized and positioned independently, and
#: so a commander with nothing docked pays for no extra window at all.
ZONE_WINDOW = {
    "left":       "top",
    "centre":     "top",
    "right":      "top",
    "dock-left":  "dock-left",
    "dock-right": "dock-right",
}

WINDOWS = ("top", "dock-left", "dock-right")

#: The kinds of panel, in the order Options lists them: (id, label).
CATEGORIES: tuple[tuple[str, str], ...] = (("reporting", "Reporting"), ("hud", "HUD"))


def category_of(comp, panel_id: str) -> str:
    """A component's panel's category: its OVERLAY_CATEGORY entry, else
    reporting."""
    cat = (getattr(comp, "OVERLAY_CATEGORY", None) or {}).get(panel_id, "reporting")
    return cat if cat in dict(CATEGORIES) else "reporting"


#: Positions a panel can take within its zone. A closed vocabulary, so it is a
#: picker rather than a number field.
POSITIONS = tuple(str(n) for n in range(1, 10))
MODES = ("on", "off", "auto")
HIDE_MODES = ("collapse", "reserve")

#: Vertical space one line of panel text occupies, before scaling.
LINE_HEIGHT = 17


def line_height(body_size: int = 13) -> int:
    return max(12, int(round(body_size * 1.3)))

#: Gap between the last line of one panel and the title of the next.
PANEL_GAP = 12

#: Config section for the overlay's layout.  Panel placement lives in
#: ``Panels``, a table of ``panel_id = {Zone, Mode, Order}``, so adding a panel
#: never needs a schema change here.
CFG_DEFAULTS = {
    "HideMode": "reserve",
    "TitleSize": 12,
    "BodySize": 13,
    "TitleColour": "#7aa2d2",
    "LabelColour": "#9aa4b2",
    "ValueColour": "#cfd6e4",
}


class PanelContext(NamedTuple):
    """Everything a component needs to decide whether its panel applies now.

    Assembled once per frame from Status.json and MonitorState, so every panel
    in a frame sees the same instant.
    """
    in_srv:       bool = False
    on_foot:      bool = False
    in_ship:      bool = False
    docked:       bool = False
    landed:       bool = False
    supercruise:  bool = False
    in_taxi:      bool = False
    hardpoints:   bool = False
    has_latlong:  bool = False
    latitude:     Optional[float] = None
    longitude:    Optional[float] = None
    heading:      Optional[float] = None
    altitude:     Optional[float] = None
    body_radius:  Optional[float] = None
    body_name:    str = ""
    system_name:  str = ""
    suit_name:    str = ""


@dataclass
class Panel:
    """One block of text the overlay can draw.

    ``rows`` are ``(label, value)``.
    """
    id:     str
    title:  str = ""
    rows:   list[tuple[str, str]] = field(default_factory=list)
    accent: str = ""          # optional color override for the title
    #: A map under the rows (core/map_scene.py), drawn ``scene_px`` square.
    scene:  Optional[dict] = None
    scene_px: int = 0

    #: Set by the layout so height matches the configured body size.
    line_h: int = LINE_HEIGHT

    @property
    def height(self) -> int:
        lines = len(self.rows) + (1 if self.title else 0)
        return lines * self.line_h + (self.scene_px + 4 if self.scene else 0)

    def is_empty(self) -> bool:
        return not self.rows and not self.title and not self.scene


@dataclass
class PanelPlacement:
    """Where the commander wants a panel, and whether it is allowed to show."""
    panel_id: str
    zone:     str = "left"
    mode:     str = "auto"
    order:    int = 100

    def valid(self) -> bool:
        return self.zone in ZONES and self.mode in MODES


#: Flat config key prefixes, one per placement field. Not a nested
#: ``Panels.<id>.Zone`` table, though that reads better.
KEY_ZONE  = "PanelZone_"
KEY_MODE  = "PanelMode_"
KEY_ORDER = "PanelOrder_"
KEY_SCOPE = "PanelScope_"

#: How much of an activity's figures a panel shows. Only offered for panels
#: that actually have both halves.
SCOPES = ("session", "career", "both")
SCOPE_CHOICES: list[tuple[str, str]] = [
    ("Session", "session"),
    ("Career", "career"),
    ("Career (Session: )", "both"),
]


def placement_keys(panel_id: str) -> dict[str, str]:
    """Config keys for one panel's placement."""
    return {"zone":  f"{KEY_ZONE}{panel_id}",
            "mode":  f"{KEY_MODE}{panel_id}",
            "order": f"{KEY_ORDER}{panel_id}",
            "scope": f"{KEY_SCOPE}{panel_id}"}


def placements_from_config(cfg: dict, log=None) -> list[PanelPlacement]:
    """Read placements, dropping nonsense loudly."""
    merged: dict[str, dict] = {}

    for panel_id, spec in (cfg.get("Panels") or {}).items():
        if not isinstance(spec, dict):
            if log:
                log(f"overlay: panel {panel_id!r} is not a table; ignored")
            continue
        merged[panel_id] = {"Zone": spec.get("Zone", "left"),
                            "Mode": spec.get("Mode", "auto"),
                            "Order": spec.get("Order", 100)}

    for key, value in cfg.items():
        for prefix, field_name in ((KEY_ZONE, "Zone"), (KEY_MODE, "Mode"),
                                   (KEY_ORDER, "Order")):
            if isinstance(key, str) and key.startswith(prefix):
                panel_id = key[len(prefix):]
                if panel_id:
                    merged.setdefault(panel_id, {})[field_name] = value

    out: list[PanelPlacement] = []
    for panel_id, spec in merged.items():
        try:
            order = int(spec.get("Order", 100) or 100)
        except (TypeError, ValueError):
            order = 100
        p = PanelPlacement(panel_id=panel_id,
                           zone=str(spec.get("Zone", "left")).lower(),
                           mode=str(spec.get("Mode", "auto")).lower(),
                           order=order)
        if not p.valid():
            if log:
                log(f"overlay: panel {panel_id!r} has zone={p.zone!r} "
                    f"mode={p.mode!r}; expected one of {ZONES} / {MODES}. Ignored.")
            continue
        out.append(p)

    # Ties break on panel id so the stack is stable frame to frame. A sort
    # that fell back on dict order would reshuffle the overlay on restart.
    out.sort(key=lambda p: (p.order, p.panel_id))
    return out


class ResolvedSlot(NamedTuple):
    """One position in a zone's stack after eligibility has been decided."""
    placement: PanelPlacement
    panel:     Optional[Panel]     # None means the slot is empty this frame
    height:    int                 # space it occupies, 0 when collapsed away


def resolve_zone(placements: Iterable[PanelPlacement],
                 panels: dict[str, Optional[Panel]],
                 hide_mode: str = "reserve",
                 reserve_heights: Optional[dict[str, int]] = None,
                 ) -> list[ResolvedSlot]:
    """Decide what occupies a zone's stack this frame.

    ``panels`` maps panel id to the panel its component produced, or None if
    the component said it does not apply now. ``mode`` overrides that: ``on``
    shows it whenever the component produced anything at all, ``off`` never
    shows it, ``auto`` defers to the component.
    """
    reserve_heights = reserve_heights or {}
    slots: list[ResolvedSlot] = []
    for p in placements:
        panel = panels.get(p.panel_id)
        if p.mode == "off":
            continue                      # never drawn, never reserved
        if panel is not None and panel.is_empty():
            panel = None
        show = panel is not None
        if p.mode == "on" and panel is None:
            show = False                  # nothing to draw is nothing to draw
        if show:
            slots.append(ResolvedSlot(p, panel, panel.height))
        elif hide_mode == "reserve":
            slots.append(ResolvedSlot(p, None, reserve_heights.get(p.panel_id, 0)))
        # collapse: contribute nothing at all
    return slots


#: A body character's advance, in ems: generous for a proportional face, so a
#: row reckoned to fit does.
CHAR_EM = 0.62


def zone_chars(zone: str, width: int, margin: int, body_size: int) -> int:
    """How many body characters fit across a zone: a dock window's width, or
    a third of the top window's."""
    room = width if zone.startswith("dock-") else width // 3
    return max(12, int((room - 2 * margin) / (max(6, body_size) * CHAR_EM)))


def fit_rows(rows: list[tuple[str, str]], max_chars: int) -> list[tuple[str, str]]:
    """A row too long for the zone puts its value on a line of its own, under
    its label."""
    out: list[tuple[str, str]] = []
    for label, value in rows:
        value = str(value)
        if label and value.strip() and len(f"{label}  {value}") > max_chars:
            out += [(label, ""), ("", f"  {value.strip()}")]
        else:
            out.append((label, value))
    return out


def zone_x(zone: str, width: int, margin: int = 16) -> tuple[int, str]:
    """Anchor x and text alignment for a zone within its own window."""
    if zone in ("left", "dock-left", "dock-right"):
        return margin, "left"
    if zone == "right":
        return width - margin, "right"
    return width // 2, "centre"


def layout(placements: Iterable[PanelPlacement],
           panels: dict[str, Optional[Panel]],
           width: int, *,
           window: str = "top",
           hide_mode: str = "reserve",
           reserve_heights: Optional[dict[str, int]] = None,
           top: int = 0,
           pad_x: int = 16,
           pad_y: int = 8,
           colours: Optional[dict] = None,
           emphasise_values: bool = False,
           ) -> tuple[list[dict], dict[str, int]]:
    """Turn panels into overlay text elements.

    Returns ``(elements, heights)`` — the drawable frame, and the height each
    panel actually occupied, to be fed back as ``reserve_heights`` next frame.
    """
    from core.overlay import text

    colours = {**CFG_DEFAULTS, **(colours or {})}
    lh = line_height(int(colours.get("BodySize", 13)))
    for p in panels.values():
        if p is not None:
            p.line_h = lh
    zones = [z for z in ZONES if ZONE_WINDOW.get(z) == window]
    by_zone: dict[str, list[PanelPlacement]] = {z: [] for z in zones}
    for p in placements:
        if p.zone in by_zone:
            by_zone[p.zone].append(p)

    elements: list[dict] = []
    heights: dict[str, int] = {}

    body_size = int(colours.get("BodySize", 13))
    for zone, zone_placements in by_zone.items():
        x, align = zone_x(zone, width, pad_x)
        y = top + pad_y
        limit = zone_chars(zone, width, pad_x, body_size)
        fitted = {pl.panel_id: replace(panels[pl.panel_id],
                                       rows=fit_rows(panels[pl.panel_id].rows, limit))
                  for pl in zone_placements if panels.get(pl.panel_id) is not None}
        for slot in resolve_zone(zone_placements, {**panels, **fitted}, hide_mode,
                                 reserve_heights):
            heights[slot.placement.panel_id] = slot.height
            if slot.panel is None:
                y += slot.height + (PANEL_GAP if slot.height else 0)
                continue
            panel = slot.panel
            backing = str(colours.get("BackingColour", "") or "")

            def _finish(el: dict) -> None:
                el["align"] = align
                el["group"] = panel.id
                if backing:
                    el["backing"] = backing
                elements.append(el)

            if panel.title:
                _finish(text(f"{panel.id}.title", x, y, panel.title,
                             colour=panel.accent or colours["TitleColour"],
                             size=int(colours.get("TitleSize", 12)),
                             weight="bold"))
                y += lh
            for label, value in panel.rows:
                body = f"{label}  {value}".strip() if label else str(value)
                el = text(f"{panel.id}.{label or value}", x, y, body,
                          colour=colours["ValueColour"] if not label
                                 else colours["LabelColour"],
                          size=int(colours.get("BodySize", 13)))
                if emphasise_values and label and str(value).strip():
                    el["runs"] = [
                        {"text": f"{label}  ", "colour": colours["LabelColour"]},
                        {"text": str(value), "colour": colours["ValueColour"],
                         "weight": "bold"},
                    ]
                _finish(el)
                y += lh
            if panel.scene and panel.scene_px:
                size = int(panel.scene_px)
                mx = {"left": x, "right": x - size}.get(align, x - size // 2)
                _finish({"type": "map", "id": f"{panel.id}.map", "x": int(mx), "y": int(y),
                         "size": size, "scene": panel.scene})
                y += size + 4
            y += PANEL_GAP

    return elements, heights


def collect(components: Iterable, ctx: PanelContext,
            wanted: Iterable[str], log=None) -> dict[str, Optional[Panel]]:
    """Ask every component for the panels the commander has placed.

    Only ids that are actually placed are requested, so a component's panel
    costs nothing while it is switched off.
    """
    wanted = set(wanted)
    out: dict[str, Optional[Panel]] = {}
    for comp in components:
        ids = getattr(comp, "OVERLAY_PANELS", ()) or ()
        fn = getattr(comp, "overlay_panel", None)
        if not ids or not callable(fn):
            continue
        for panel_id in ids:
            if panel_id not in wanted:
                continue
            try:
                out[panel_id] = fn(panel_id, ctx)
            except Exception as exc:
                out[panel_id] = None
                if log:
                    log(f"overlay panel {panel_id!r} from "
                        f"{getattr(comp, 'PLUGIN_NAME', comp)!r} failed: "
                        f"{type(exc).__name__}: {exc}")
    return out


def context_from(position, state=None) -> PanelContext:
    """Build a frame's context from a Status.json position and MonitorState."""
    if position is None:
        return PanelContext()
    return PanelContext(
        in_srv      = bool(position.in_srv),
        has_latlong = True,
        latitude    = position.latitude,
        longitude   = position.longitude,
        heading     = position.heading,
        altitude    = getattr(position, "altitude", None),
        body_radius = position.radius_m,
        body_name   = position.body_name,
        on_foot     = bool(getattr(state, "on_foot", False)) if state else False,
        docked      = bool(getattr(state, "docked_at", None)) if state else False,
        landed      = bool(getattr(state, "landed", False)) if state else False,
        supercruise = bool(getattr(state, "supercruise", False)) if state else False,
        system_name = str(getattr(state, "star_system", "") or "") if state else "",
        suit_name   = str(getattr(state, "suit_name", "") or "") if state else "",
    )

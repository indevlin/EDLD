"""core/edcars.py — the EDCARS style: its name, its sections, and its header strip.

Helm is the panel of controls and automation (core/helm.py), which EDCARS gives
a section of its own.

* the style's name — ``EDCARS_NAME`` is the only place it is spelled. Renaming
  the style is a change to this one constant; the value stored in config.toml
  (as the interface id) and sent to EDAM is ``EDCARS_ID``, which is not shown
  to anyone;
* the sections, in rail order, and which windows and wire panels each holds;
* the header strip — the handful of facts that stay on screen whichever
  section is showing — and how each is worded and colored;
* which alerts are urgent enough to pulse the Alerts pill.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

from core import roles as R
from core.helm import HELM_NAME, HELM_SECTION

# ── The style ─────────────────────────────────────────────────────────────────

#: The style's display name. The one place it is written: Options, the docs'
#: wording aside, and EDAM all take it from here or from the wire.
EDCARS_NAME = "EDCARS"

#: What config.toml stores and the wire carries. Not a name anyone reads, so a
#: rename of EDCARS_NAME never has to migrate a saved setting.
EDCARS_ID = "edcars"

#: (id, display name) of the layouts EDLD draws; EDAM is sent these.
STYLES: tuple[tuple[str, str], ...] = ((EDCARS_ID, EDCARS_NAME),)

#: How a new urgent alert is surfaced: the Alerts pill pulses, or the rail also
#: switches to the Alerts section.
ALERTS_PULSE = "pulse"
ALERTS_SWITCH = "switch"
ALERT_MODES: tuple[tuple[str, str], ...] = (
    (ALERTS_PULSE, "Pulse the Alerts pill"),
    (ALERTS_SWITCH, "Pulse and switch to Alerts"),
)

#: The ``[UI]`` key that holds the choice.
ALERTS_KEY = "EdcarsAlerts"


# ── Consoles ──────────────────────────────────────────────────────────────────
#
# The EDCARS layout — band, strip, rail, framed windows, radio — can be drawn
# in more than one console's dress. EDCARS's own is the first; the other three
# are homages to a galaxy far, far away, each with a theme of the same name
# whose lights and screens match it (core/palette.py). The panels are the
# console's own paint and stay as they are whatever theme is chosen; the
# lights, the screens and the text take the theme's colors. Chosen in Options
# → Interface as ``[UI] Console``; the interface is still EDCARS.

#: The consoles' display names, each written only here.
ORDER_NAME = "ORDER"      # Imperial fleet console
REBEL_NAME = "REBEL"      # Rebel / New Republic ops board
ROGUE_NAME = "ROGUE"      # independent freighter cockpit
DRIFTER_NAME = "DRIFTER"  # mid-bulk transport's bridge
VECTOR_NAME = "VECTOR"    # vector-line grid terminal
CIRCUIT_NAME = "CIRCUIT"  # edge-lit glass, white light lines
PULSE_NAME = "PULSE"      # red light lines, cut corners
HUNTER_NAME = "HUNTER"    # machine vision overlay
VISOR_NAME = "VISOR"      # inside a sealed helmet's lenses

ORDER_ID = "order"
REBEL_ID = "rebel"
ROGUE_ID = "rogue"
DRIFTER_ID = "drifter"
VECTOR_ID = "vector"
CIRCUIT_ID = "circuit"
PULSE_ID = "pulse"
HUNTER_ID = "hunter"
VISOR_ID = "visor"


@dataclass(frozen=True)
class Console:
    id: str
    name: str
    #: The theme made for it, offered alongside; "" for EDCARS, which suits
    #: them all.
    theme: str
    #: Shown after the name in the pickers.
    vibe: str
    #: Sort key: consoles sharing a source list together.
    group: str


CONSOLES: tuple[Console, ...] = (
    Console(EDCARS_ID, EDCARS_NAME, "", "LCARS", "star trek"),
    Console(ORDER_ID, ORDER_NAME, ORDER_ID, "Galactic Empire", "star wars"),
    Console(REBEL_ID, REBEL_NAME, REBEL_ID, "70s chic Rebellion", "star wars"),
    Console(ROGUE_ID, ROGUE_NAME, ROGUE_ID, "nerf herder", "star wars"),
    Console(DRIFTER_ID, DRIFTER_NAME, DRIFTER_ID, "Serenity", "firefly"),
    Console(VECTOR_ID, VECTOR_NAME, VECTOR_ID, "Tron", "tron"),
    Console(CIRCUIT_ID, CIRCUIT_NAME, CIRCUIT_ID, "Tron Legacy", "tron"),
    Console(PULSE_ID, PULSE_NAME, PULSE_ID, "Tron Ares", "tron"),
    Console(HUNTER_ID, HUNTER_NAME, HUNTER_ID, "T-800 101", "terminator"),
    Console(VISOR_ID, VISOR_NAME, VISOR_ID, "Vader's Visor", "star wars"),
)
CONSOLE_IDS: tuple[str, ...] = tuple(c.id for c in CONSOLES)
CONSOLE_BY_ID: dict[str, Console] = {c.id: c for c in CONSOLES}

#: The ``[UI]`` key that holds the choice.
CONSOLE_KEY = "Console"


def console_of(ui_cfg: Optional[dict]) -> str:
    """The configured console, EDCARS's own for anything unrecognized."""
    raw = str((ui_cfg or {}).get(CONSOLE_KEY, EDCARS_ID) or EDCARS_ID).strip().lower()
    return raw if raw in CONSOLE_BY_ID else EDCARS_ID


def picker_order() -> list[Console]:
    """EDCARS, then the rest by group and name."""
    rest = sorted((c for c in CONSOLES if c.id != EDCARS_ID), key=lambda c: (c.group, c.name))
    return [CONSOLE_BY_ID[EDCARS_ID]] + rest


def vibe_label(c: Console) -> str:
    return f"{c.name} (vibe: {c.vibe})"


def console_choices() -> list[tuple[str, str]]:
    """(id, label) pairs for Options, in picker order."""
    return [(c.id, vibe_label(c)) for c in picker_order()]


def console_theme_choices() -> list[tuple[str, str]]:
    """(label, theme id) for each console's own theme, in picker order."""
    return [(vibe_label(c), c.theme) for c in picker_order() if c.theme]




def style_for_mode(mode_id: str) -> str:
    """The layout EDAM's "follow EDLD" uses for the interface EDLD is running
    as: EDCARS, the only one EDLD draws."""
    return EDCARS_ID


def alert_mode_of(ui_cfg: Optional[dict]) -> str:
    raw = str((ui_cfg or {}).get(ALERTS_KEY, ALERTS_PULSE) or ALERTS_PULSE).strip().lower()
    return raw if raw in dict(ALERT_MODES) else ALERTS_PULSE


#: [UI] key: EDCARS HEADER, the strip of facts on two rows or one.
HEADER_KEY = "Header"
HEADER_TWO = "two"
HEADER_ONE = "one"
HEADER_CHOICES = ((HEADER_TWO, "Two rows"), (HEADER_ONE, "One row"))


def header_of(ui_cfg: Optional[dict]) -> str:
    raw = str((ui_cfg or {}).get(HEADER_KEY, HEADER_TWO) or HEADER_TWO).strip().lower()
    return raw if raw in dict(HEADER_CHOICES) else HEADER_TWO


# ── Sections ──────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Part:
    """One framed window in a section.

    ``window`` is a window name (core.window_names.BLOCK_DISPLAY),
    or ``"alerts"`` for the Alerts list EDCARS draws itself, or ``"helm"`` for
    the Helm panel (core/helm.py). ``part`` picks a piece of a window that EDCARS
    splits between sections or frames: the Commander window's identity tabs
    and its fleet tabs, and the Ship window's Modules and Cargo. ``column`` and ``weight`` place it:
    parts sharing a column stack, columns sit side by side, and weight is the
    share of the column or row it gets.

    ``groups`` and ``panels`` say which of the section's wire panels EDAM puts in
    this frame, by the same rule as sections (see part_for_panel), so a device
    frames the same windows, in the same places, as the desktop does. ``tabs`` is
    whether the desktop window is tabbed: a device shows a frame's panels as tabs
    when it is, and one under another when it is not. ``header`` is a panel drawn
    as the line above the tabs. ``tools`` puts the Navigation window's forms
    (header "tools") after the frame's panels, as the desktop's tabs follow
    Route.
    """
    window: str
    part: str = ""
    column: int = 0
    weight: int = 1
    title: str = ""
    groups: tuple[str, ...] = ()
    panels: tuple[str, ...] = ()
    tabs: bool = True
    header: str = ""
    tools: bool = False

    @property
    def id(self) -> str:
        return f"{self.window}.{self.part}" if self.part else self.window


@dataclass(frozen=True)
class Section:
    id: str
    label: str
    parts: tuple[Part, ...]
    #: Wire groups whose panels belong here on EDAM.
    groups: tuple[str, ...] = ()
    #: Panel-id prefixes that belong here whatever their group — how the
    #: Commander group's fleet panels reach the Assets section.
    panels: tuple[str, ...] = ()
    #: Column widths, relative, left to right.
    columns: tuple[int, ...] = (1,)
    #: Shown only while this holds (see shown()); such a section takes no
    #: Ctrl+number, so the others keep theirs.
    when: str = ""


#: The Commander window's tabs EDCARS moves to the Assets section.
FLEET_TABS = ("Ships", "Modules", "Carrier", "S. Carrier", "Carrier Log")

#: Squad Goals: only for a commander signed in to Frontier and in a squadron.
SQUAD_SECTION = "squad_goals"

#: The Role slot: one place on the rail whose content follows what the
#: commander is doing (core/roles.py). Its wire groups are every view's; EDAM
#: is told which one shows now (wire_sections, "view_groups").
ROLE_SECTION = "role"
ROLE_GROUPS: tuple[str, ...] = ("role",) + tuple(
    g for v, _n in R.VIEWS for g in R.VIEW_GROUPS[v])

SECTIONS: tuple[Section, ...] = (
    Section(
        "alerts", "Alerts",
        parts=(Part("alerts", title="Alerts", tabs=False),),
        groups=("alerts",),
    ),
    Section(
        "command", "Command",
        parts=(Part("commander", "identity", column=0, title="Commander",
                    groups=("commander",)),
               Part("ship_info", column=1, weight=3, title="Ship", groups=("ship", "vessel"),
                    panels=("ship.stats",), header="ship", tabs=False),
               Part("ship_info", "modules", column=2, title="Modules",
                    panels=("ship.modules",), tabs=False),
               Part("ship_info", "cargo", column=1, weight=2, title="Cargo",
                    panels=("cargo",), tabs=False)),
        groups=("commander", "ship", "vessel"),
        columns=(30, 32, 38),
    ),
    Section(
        HELM_SECTION, HELM_NAME,
        parts=(Part("helm", title=HELM_NAME, groups=("helm",), tabs=False),),
        groups=("helm",),
    ),
    Section(
        ROLE_SECTION, R.ROLE_WORD,
        parts=(Part("role", title=R.ROLE_WORD, groups=ROLE_GROUPS, header="role.view"),),
        groups=ROLE_GROUPS,
    ),
    Section(
        "objectives", "Objectives",
        parts=(Part("objectives", title="Objectives"),),
        groups=("missions", "colonisation"),
    ),
    Section(
        SQUAD_SECTION, "Squad Goals",
        parts=(Part("squad_goals", title="Squad Goals · Beta", tabs=False),),
        groups=("squad_goals",),
        when="squad",
    ),
    Section(
        "navigation", "Navigation",
        parts=(Part("navigation", title="Navigation", groups=("navigation",), tools=True),),
        groups=("navigation",),
    ),
    Section(
        "fleet", "Assets",
        parts=(Part("commander", "fleet", column=0, title="Fleet", groups=("fleet",),
                    panels=("commander.ships", "commander.stored-modules", "commander.armory",
                            "commander.consumables", "commander.carrier",
                            "commander.squadron-carrier",
                            "commander.carrier-log")),
               Part("engineering", column=1, title="Engineering", groups=("engineering",))),
        groups=("fleet", "engineering"),
        panels=("commander.ships", "commander.stored-modules", "commander.armory",
                "commander.consumables", "commander.carrier", "commander.squadron-carrier",
                "commander.carrier-log"),
        columns=(40, 60),
    ),
    Section(
        "session", "Statistics",
        parts=(Part("career", title="Statistics", groups=("session", "career")),),
        groups=("session", "career"),
    ),
)

ALERTS_SECTION = "alerts"

#: The section shown at start: Command, though Alerts leads the rail.
DEFAULT_SECTION = "command"

#: Panels EDLD sends that EDCARS does not draw: hull, shields and fuel are in
#: the Ship window's Stats and the header strip; this panel is kept
#: for EDAM's own Dashboard layout.
EDCARS_OMITS: tuple[str, ...] = ("status",)


def shown(sec: Section, core=None) -> bool:
    """Whether a section is on the rail now: always, unless it has a ``when``."""
    if sec.when == "squad":
        if core is None:
            return False
        from core.windows import squad
        return bool(squad.access(core).get("show"))
    return True


def numbered() -> list[Section]:
    """The sections Ctrl+1 to Ctrl+9, then Ctrl+0, go to: those always on the
    rail."""
    return [s for s in SECTIONS if not s.when][:10]


def shortcut_digit(index: int) -> str:
    """The digit for the ``index``-th numbered section, from 0: 1 to 9, then 0."""
    return str((index + 1) % 10)


def section(sid: str) -> Optional[Section]:
    return next((s for s in SECTIONS if s.id == sid), None)


def section_for_panel(panel_id: str, group: str) -> Optional[str]:
    """Which section a wire panel belongs to, or None for one EDCARS does not
    place — a device shows those in a section of their own, so a window a
    newer EDLD adds is never lost."""
    for s in SECTIONS:
        if any(panel_id == p or panel_id.startswith(p + ".") or panel_id.startswith(p + "-")
               for p in s.panels):
            return s.id
    for s in SECTIONS:
        if group in s.groups:
            return s.id
    return None


def part_for_panel(sec: Section, panel_id: str, group: str) -> Part:
    """Which frame of ``sec`` a wire panel already placed in it goes in."""
    for p in sec.parts:
        if any(panel_id == x or panel_id.startswith(x + ".") or panel_id.startswith(x + "-")
               for x in p.panels):
            return p
    for p in sec.parts:
        if group in p.groups:
            return p
    return sec.parts[-1]


def section_columns(sec: Section) -> list[int]:
    """Relative column widths, one per column the section's parts use."""
    n = max(p.column for p in sec.parts) + 1
    return list(sec.columns[:n]) + [1] * (n - len(sec.columns))


def role_view(core=None) -> str:
    """What the Role slot shows now (core/roles.py's VIEWS), or ""."""
    plugin = (getattr(core, "_plugins", None) or {}).get("roles") if core else None
    try:
        return plugin.view() if plugin is not None else ""
    except Exception:
        return ""


def section_label(sec: Section, core=None) -> str:
    """The pill's words: the Role slot says the role."""
    if sec.id == ROLE_SECTION:
        plugin = (getattr(core, "_plugins", None) or {}).get("roles") if core else None
        try:
            return plugin.label() if plugin is not None else R.label("")
        except Exception:
            return R.label("")
    return sec.label


def wire_sections(core=None) -> list[dict]:
    """The sections as EDAM receives them, in rail order: those shown now.

    ``columns`` and ``parts`` are the desktop window's own layout — the frames,
    their titles, which column each sits in and its share of it — so EDAM draws
    each section as the desktop does. The Role slot also carries
    ``view_groups``: the groups of what it shows now, which a device shows
    and the rest of ``groups`` it keeps out of sight.
    """
    out = []
    for s in SECTIONS:
        if not shown(s, core):
            continue
        d = {"id": s.id, "label": section_label(s, core), "groups": list(s.groups),
             "panels": list(s.panels), "columns": section_columns(s),
             "parts": [{"id": p.id, "title": p.title or p.window,
                        "column": p.column, "weight": p.weight, "tabs": p.tabs,
                        "groups": list(p.groups), "panels": list(p.panels),
                        "header": p.header, "tools": p.tools}
                       for p in s.parts]}
        if s.id == ROLE_SECTION:
            view = role_view(core)
            d["view"] = view
            d["view_groups"] = ["role"] + list(R.VIEW_GROUPS.get(view, ()))
        out.append(d)
    return out


# ── Header strip ──────────────────────────────────────────────────────────────

@dataclass
class Field:
    """One fact on the header strip. ``tone`` is "", "good", "warn" or "crit".
    ``parts`` splits ``value`` into (text, tone) runs when its pieces differ
    in tone; ``value`` is their text joined."""
    key: str
    label: str
    value: str
    tone: str = ""
    parts: tuple = ()

    @property
    def gives_way(self) -> bool:
        """Whether this fact's value ends in "…" when the strip is too narrow
        (GIVES_WAY), so the short facts after it stay in sight."""
        return self.key in GIVES_WAY

    def wire(self) -> dict:
        out = {"id": self.key, "label": self.label, "value": self.value}
        if self.tone:
            out["tone"] = self.tone
        if self.parts:
            out["parts"] = [{"text": t, **({"tone": tn} if tn else {})} for t, tn in self.parts]
        if self.gives_way:
            out["shrinks"] = True
        return out


#: The strip's long facts. On a narrow window, a tablet or a phone they end in
#: "…" rather than push fuel, hull and mode — what is checked at a glance — off
#: the end.
GIVES_WAY = ("vessel", "location")


def location_text(state) -> str:
    """Where the commander is: the system, and the body or station within it.
    """
    system = str(getattr(state, "pilot_system", "") or "")
    body = str(getattr(state, "pilot_body", "") or "")
    if body and system and body.startswith(system):
        body = body[len(system):].strip()
    if system and body:
        return f"{system} · {body}"
    return system or body


def vessel_text(state) -> str:
    """What the commander is in (core/vessel.py, shared with the Command panel)."""
    from core.vessel import strip_text
    return strip_text(state)


def cargo_text(state) -> str:
    """Used/total for whichever vessel the commander is in."""
    mode = str(getattr(state, "vessel_mode", "ship") or "ship").lower()
    if mode == "on_foot":
        return ""
    if mode == "srv":
        from data.ships import srv_cargo_capacity
        used = int(getattr(state, "srv_cargo_count", 0) or 0)
        cap = srv_cargo_capacity(str(getattr(state, "srv_type_id", "")
                                     or getattr(state, "srv_type", "") or ""))
        return f"{used:,}/{cap:,} t" if cap else f"{used:,} t"
    items = getattr(state, "cargo_items", None) or {}
    used = sum(int((v or {}).get("count", 0) or 0) for v in items.values())
    cap = int(getattr(state, "cargo_capacity", 0) or 0)
    if not cap and not used:
        return ""
    return f"{used:,}/{cap:,} t" if cap else f"{used:,} t"


#: The most missions the game lets a commander hold.
MISSION_LIMIT = 20


def missions_field(state) -> Optional[Field]:
    """Missions held: "3/5 (20)", ready to turn in of active, or "3+1/5 (20)"
    with failed ones still held. Active only make up the total (see TODO.md,
    Questions). None when none are held."""
    board = getattr(state, "all_missions", None) or {}
    failed = len(getattr(state, "failed_missions", None) or ())
    if not board and not failed:
        return None
    held = len(board)
    ready = sum(1 for m in board.values() if (m or {}).get("status") == "Ready")
    parts = [(str(ready), "good" if ready else "")]
    if failed:
        parts += [("+", ""), (str(failed), "crit")]
    parts.append((f"/{held} ({MISSION_LIMIT})", ""))
    return Field("missions", "Missions", "".join(t for t, _ in parts), parts=tuple(parts))


def _mode(state) -> str:
    return str(getattr(state, "vessel_mode", "ship") or "ship").lower()


def _fuel(state) -> tuple[str, str]:
    """The ship's main tank. Nothing in an SRV or on foot: the journal reports
    no capacity for an SRV's tank, and the ship's is not what is running low."""
    from core.state import FUEL_CRIT_THRESHOLD, FUEL_WARN_THRESHOLD
    if _mode(state) != "ship":
        return "", ""
    cur = getattr(state, "fuel_current", None)
    tank = getattr(state, "fuel_tank_size", None)
    if cur is None or not tank:
        return "", ""
    # More fuel than the tank holds: the tank is not known yet (the default
    # until the replay reaches a Loadout) while Status.json already reports
    # the fuel. Said as nothing rather than as 200%.
    if float(cur) > float(tank) + 0.01:
        return "", ""
    frac = float(cur) / float(tank)
    tone = ("crit" if frac < FUEL_CRIT_THRESHOLD
            else "warn" if frac < FUEL_WARN_THRESHOLD else "good")
    return f"{frac * 100:.0f}%", tone


def _hull(state) -> tuple[str, str]:
    """The hull of whatever the commander is in: the SRV's while driving."""
    mode = _mode(state)
    if mode == "on_foot":
        return "", ""
    if mode == "srv":
        pct = getattr(state, "srv_hull", None)
    else:
        exact = getattr(state, "ship_hull_exact", None)
        pct = (float(exact) * 100) if exact is not None else getattr(state, "ship_hull", None)
    if pct is None:
        return "", ""
    pct = float(pct)
    tone = "good" if pct > 75 else ("warn" if pct >= 25 else "crit")
    return f"{pct:.0f}%", tone


def squadron_text(state) -> str:
    """The squadron and its tag — "Mining and Logistics Ltd [MALL]" — or ""
    when the commander is in none."""
    sq = str(getattr(state, "pilot_squadron_name", "") or "").strip()
    if not sq:
        return ""
    tag = str(getattr(state, "pilot_squadron_tag", "") or "").strip()
    return f"{sq} [{tag.upper()}]" if tag else sq


def title_text(state) -> str:
    """The band's title: the commander, and their squadron when they are in
    one — "CMDR MERRICK CALBRUIN // MINING AND LOGISTICS LTD [MALL]".
    """
    return title_forms(state)[0]


def title_forms(state) -> list[str]:
    """The band's title, longest first, for a band too narrow for the whole
    of it: with the squadron, then with its tag alone, then the commander
    alone — "CMDR MERRICK CALBRUIN // MINING AND LOGISTICS LTD [MALL]",
    "CMDR MERRICK CALBRUIN [MALL]", "CMDR MERRICK CALBRUIN". The first that
    fits is drawn; when none does, the last ends in "…"."""
    name = str(getattr(state, "pilot_name", "") or "").strip() if state is not None else ""
    if not name:
        return ["COMMANDER"]
    sq = squadron_text(state)
    tag = str(getattr(state, "pilot_squadron_tag", "") or "").strip()
    forms = [f"CMDR {name}" + (f" // {sq}" if sq else "")]
    if sq and tag:
        forms.append(f"CMDR {name} [{tag}]")
    forms.append(f"CMDR {name}")
    out: list[str] = []
    for f in forms:
        if f.upper() not in out:
            out.append(f.upper())
    return out


def strip(state) -> list[Field]:
    """The header strip, left to right. Empty values are left out."""
    if state is None:
        return []
    out: list[Field] = []
    name = str(getattr(state, "pilot_name", "") or "")
    if name:
        out.append(Field("cmdr", "CMDR", name))
    # The squadron is in the band's title (title_text), not here.
    v = vessel_text(state)
    if v:
        out.append(Field("vessel", "Vessel", v))
    c = cargo_text(state)
    if c:
        out.append(Field("cargo", "Cargo", c))
    m = missions_field(state)
    if m is not None:
        out.append(m)
    loc = location_text(state)
    if loc:
        out.append(Field("location", "Location", loc))
    fuel, tone = _fuel(state)
    if fuel:
        out.append(Field("fuel", "Fuel", fuel, tone))
    hull, tone = _hull(state)
    if hull:
        out.append(Field("hull", "Hull", hull, tone))
    mode = str(getattr(state, "pilot_mode", "") or "")
    if mode:
        out.append(Field("mode", "Mode", mode))
    return out


#: The strip on two rows: what the commander is in, where and how, over the
#: gauges. A fact on neither list goes on the first.
STRIP_ROWS = (("cmdr", "vessel", "location", "mode"), ("fuel", "hull", "cargo", "missions"))


def strip_rows(fields: list[Field], header: str = HEADER_TWO) -> list[list[Field]]:
    """The strip's facts by row: two rows (STRIP_ROWS order), or one in
    strip() order. Two rows stay two when the second is empty, so the
    header keeps its height on foot."""
    if header == HEADER_ONE:
        return [list(fields)]
    by = {f.key: f for f in fields}
    second = [by[k] for k in STRIP_ROWS[1] if k in by]
    first = [by[k] for k in STRIP_ROWS[0] if k in by]
    first += [f for f in fields if f.key not in STRIP_ROWS[0] + STRIP_ROWS[1]]
    return [first, second]


def clock_text(now: Optional[datetime] = None) -> str:
    """The local time of day, for the end of the strip."""
    return (now or datetime.now()).strftime("%H:%M")


# ── Alerts ────────────────────────────────────────────────────────────────────

def is_urgent(alert: dict) -> bool:
    """Whether an alert should pulse the Alerts pill."""
    return bool((alert or {}).get("urgent"))

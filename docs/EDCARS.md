# EDCARS

EDCARS is EDLD's layout: the desktop window drawn as a console, and the same
layout in a terminal. A header band across the top keeps the essentials in
view, a rail of pills down the left switches between
sections, and each section frames one to three windows at a size where they
can breathe.

EDAM, the Android app, draws EDCARS too, from what EDLD sends it.

<div align="center">
<img src="../images/edcars-command.png" alt="EDCARS, Command section" width="900"/>
<br><em>Command — the commander and crew, and the ship</em>
</div>

---

## Opening it

EDCARS is what EDLD opens by default, so a first `./edld.py` or the Windows
binary opens it, and the **EDLD EDCARS** shortcut always does. `--edcars` asks for
it by name. After that, a plain launch opens whichever interface you last
chose. The Dashboard layout is retired: its flags (`--dashg`, `--gui`), and
a saved `Interface = "gui"`, open EDCARS, and its shortcut is removed the
next time the shortcuts are made.

To make a plain launch open something else, start that interface once with
its shortcut or flag, or set **Options → Interface → Interface**. Both are
kept in `config.toml`:

```toml
[UI]
Interface    = "edcars"   # or "textual", "terminal", "headless"
EdcarsAlerts = "pulse"    # or "switch"
```

In a terminal (`--dasht`), EDCARS is drawn without its curves: the rail of
sections down the left as buttons, the strip of facts under the header, and
the shown section's windows in the desktop's columns. `Ctrl+1` to `Ctrl+8`
move between sections there too, and `F1` to `F8` for terminals that do not
pass Ctrl with a digit. The radio stays in Alerts there, behind the alert
feed. EDAM draws EDCARS too.

---

## The header

The band carries the commander's name — followed by the squadron and its
tag when you are in one, `CMDR MERRICK CALBRUIN // MINING AND LOGISTICS LTD
[MALL]` — and the local time. A window too narrow for the whole title drops
the squadron's name and keeps its tag, `CMDR MERRICK CALBRUIN [MALL]`, then
the tag, and only then ends in "…"; the clock is never pushed off. Beneath it
a strip of facts runs on two rows: what you are in, where, and in which mode,
over the gauges.

| Row | Field | Shows |
|-----|-------|-------|
| 1 | Vessel | The ship's name, ID and type — or the SRV, the fighter, or the suit on foot |
| 1 | Location | The system, and the body or station within it |
| 1 | Mode | Solo, Open or the private group |
| 2 | Fuel | The ship's main tank, colored at the fuel warn and critical thresholds |
| 2 | Hull | The ship's hull, or the SRV's while you are driving one |
| 2 | Cargo | Used and total tonnage of whatever you are in |

**EDCARS HEADER** (Options → Interface; `[UI] Header`) puts it all on one
row instead — Vessel, Cargo, Location, Fuel, Hull, Mode — for a wide window
that would rather have the height. It changes as it is chosen.

A field with nothing to say is left out: no fuel, hull or cargo on foot, when
the second row stays, empty, so the sections do not move. On a narrow window
the vessel and the location give way, ending in "…", so the rest are always
shown whole. Credits are not in the header on
purpose; they are a tab away in Command.

The clock is the time of day where you are, whatever `UseUTC` says. That
setting is for the timestamps in the event log; this is the clock on the wall.

When an urgent alert arrives, it is repeated at the right-hand end of the
strip until you open the Alerts section.

---

## Sections

| Section | Key | Holds |
|---------|-----|-------|
| Alerts | `Ctrl+1` | The alert feed, with its Clear button |
| Command | `Ctrl+2` | The Commander window (Info, with Crew / SLF under it; Ranks, Wallet), Ship (Stats) over Cargo, and Modules |
| Helm | `Ctrl+3` | The Helm panel: the game's controls and EDLD's automation, as buttons |
| Role | `Ctrl+4` | What you are doing now: Surface out of the ship, else the ship's role — Mining, Exploration, Trade or Combat (see below) |
| Objectives | `Ctrl+5` | Missions and colonization |
| Navigation | `Ctrl+6` | The route and the plot and survey forms |
| Fleet | `Ctrl+7` | Ships — a line each, opened with **+** to its figures and fitting — stored modules, the fleet carrier, the squadron carrier and Carrier Log, beside Engineering: Fitting and Materials |
| Session | `Ctrl+8` | This session's totals |

EDCARS opens on Command, though Alerts leads the rail.

### The Role slot

The fourth pill keeps its place and its key. It holds your role — what you
are doing — and one switch, **Role**, across the top of the section sets it.
Where you are decides how the role is shown:

| You are | Roles | It shows |
|---------|-------|----------|
| In a ship | Mining, Exploration & Exobiology, Trade, Combat, Outlaw | That role's window: **Mining** (Ring Hotspots, Surface Sites, Grounds), **Exploration** (**Undiscovered** when the arrival star's scan says no one has been there; the system's bodies, each with its exobiology: signals, the genera known or predicted and what they are worth, the samples taken), **Trade** (Hold, This Market, Session, Hauling) or **Combat** (Session: kills and rates, bounties earned and redeemed, bonds, losses, the locked target, interdictions, kills by ship type, victim faction and system, crimes, then on-foot combat in brief; Recent kills: bounty kills, then combat zone kills with the bond, the side that paid it and the side that lost) or **Outlaw** (Status: legal status, that is where you are with your standing with its controlling faction and your legal state, and your vessel with its heat; armament, what runs out: ammunition as of the last loadout, limpets and their controllers; the cargo manifest, stolen and illegal goods marked; the locked target. Session: fenced, stolen, bounties raised, murders, then Heat: crimes, fines and bounties raised by faction and power with what is not yet confirmed, paid, murders; then the ship's combat) |
| In an SRV | Mining, Exobiology, Combat, Vehicle | **Surface**, live, beside its map, in that role's mode ([SURFACE_SURVEY.md](SURFACE_SURVEY.md)); in Combat, this session's kills in the SRV by target, or on foot by type and suit grade |
| On foot | Exobiology, Combat, Outlaw, On foot | The same; in Outlaw, legal status as in a ship, the suit's weapons and consumables, what you carry with what you picked up stolen this session, and Heat on foot |

The pill says the role: **ROLE: MINING**, **ROLE: EXOBIOLOGY**, or **ROLE**
alone for a ship with none yet.

Exobiology is in both places on purpose. From the ship, the Exploration
window shows each body's biology so you can choose where to land; on the
surface, Exobiology shows the same rows for the body you are on, above the
sample in progress and its spacing.

In a ship, the switch sets that ship's role, and it stays until you change
it, across restarts. The switch also offers **Surface**, to look at the
Surface panel from the ship — the guide from orbit, say — which is not a role
and lasts until you change ship or get in or out of something.

Out of the ship, the role follows you for the outing, from leaving the ship
to boarding it again. Each SRV type, and on foot each suit loadout, can be
given its own role, kept like a ship's. A loadout starts from its suit's
role, Exobiology in an Artemis suit and Combat in a Dominator; a Maverick or
the flight suit has none of its own. Otherwise until then it takes what you came from: the ship's
role into the SRV (Exploration & Exobiology gives Exobiology), the SRV's mode
on stepping out (Vehicle gives On foot), and its default only when nothing
carries: Mining in the Rhino, Exobiology in the Nomad, Vehicle in the Scarab
and the Scorpion, On foot on foot. Changing loadout on foot changes the role
to that loadout's. Fighting puts it in Combat until two quiet
minutes pass outside a conflict zone. The order in full is in
[SURFACE_SURVEY.md](SURFACE_SURVEY.md#modes); the same choices, with
**Automatic**, are in Surface's **Settings…**.

**Combat** out of the ship is headed COMBAT, with the settlement you are at,
and the kills, bounties and murders since you left the ship, until a
conflict zone is known; then it is headed CONFLICT ZONE and follows the
ground conflict zone: the war (both
sides, what each has at stake, days won, which side you are on), this zone
(kills, bonds and their rate, drops by dropship, deaths and what killed you,
how often your shield went down, time), your suit (health, oxygen when it is
short, the weapon in hand, the loadout) and supplies (medkits, energy cells,
grenades and e-breaches carried, and how many used in the zone), and your
Mercenary rank. A kill bond on foot or a drop by dropship starts the count,
and the role is Combat while the zone lasts. The game never says when a zone
is won, so EDLD counts what happened and not the result. Ship conflict zones
are recorded the same way, for later; Operations, the game's mode that mixes
ship and ground combat in stages, is kept apart until it has been logged.

Until you set one, a ship's role is guessed from its fitting: mining lasers,
a refinery or a prospector controller mean Mining; a Detailed Surface Scanner
on a ship with no weapons means Exploration; a hold of 100 t or more on a
ship with none of those and no weapons means Trade. The bar says when a role
is a guess.

Getting out in an SRV, or on foot, with Surface's switch on for it
([SURFACE_SURVEY.md](SURFACE_SURVEY.md)) brings the Role slot up, showing
Surface; getting back aboard hands back to Command or Helm, but only if you
were still on the Role slot.

**Trade** has four tabs. **Hold** is the manifest, priced. **This Market** is
the market you last opened against the galactic average: what it pays over
the average, with its demand, and what it sells under it, with its stock.
Carrier markets are left out. **Session** is this session's trade profit, by
commodity. **Hauling** adds up what every construction site still needs, with
what is in your hold and what this market sells each for, and lists the
community goals you have signed up for.

### Engineering

Engineering sits beside the fleet in the Assets section.


**Fitting** shows one ship at a time, chosen from the list at its top: every
ship you own, then the builds you have planned for hulls you do not own yet,
then **New (Planned)…**, which asks for the hull and starts one. The slots run
down the window in two equal halves, each slot and what is fitted on the
left and the target build on the right, with Work left and Materials beneath
them in the same halves; a module that differs is in red, engineering still to do in amber.
**Target…** (**Build…** for a planned build) takes an EDSY or Coriolis link,
long or short, an EDOMH link, or SLEF JSON exported by EDSY, Coriolis or EDSX;
a build for another hull is refused. A planned build has **Apply to**, which
makes it the target of an owned ship of its hull and drops the plan.

Under the slots, **Work left** lists each slot still to change: the module to
buy, or to take out of storage when you have that module stored, the grades
still to roll with the rolls they take, and the experimental effect.
**Materials** lists each material that costs against what you hold, and
**Shopping list…** suggests the trades that cover a shortfall from what the
build does not need — within a trader's column first, since crossing columns
costs six times as much — with the nearest material trader of each kind.
Traders you have docked at come first, marked *traded here*, with their kind
learned from the trades you made there; Spansh names the rest, and only those
whose kind it states.

A grade takes as many rolls as its number, fifteen from nothing to a full G5;
a grade rolled only part way takes the rest of its rolls. Blueprint recipes,
EDSY links and EDOMH ships are read with the tables EDLD ships with,
`data/shipdata.sqlite`. Every roll at an engineer in your journals is checked
against them, and where the two differ the journal's recipe is used and the
difference logged.

**On foot** shows one on-foot plan at a time, picked as Fitting picks a ship.
**All Plan Materials**, pinned first, is every plan's materials together, and
only those. **New plan…**, last in the list, makes a plan for any suit or
weapon model, owned or not: the class it is, the class wanted and the mods to
add. Plans also come from EDOMH (**Import…** takes a wishlist or loadout link,
or EDOMH's text export of a wishlist) or from **Add recipe…**. A loadout
becomes a plan for each suit or weapon in it, filed against the one you own of
that model, or the model when you own several or none. A plan lists the rolls
still to do of each recipe and who does them, then its materials as the
Materials tab shows them: Have, Required (by this plan), Short, Surplus
(beyond what every plan and unlock requires) and Value. Class upgrades and
mods are counted off as the journal shows them: the plan filed against that
item first, then its model's, then an overall one. Press a recipe to mark a
roll done by hand; **Undo** takes the last one back, and **Delete plan**
forgets the plan showing.

**Crafting** is the technology broker unlocks and syntheses planned
(**Add…**): how many are left, counted off as the journal shows them, and
what of their materials and commodities is short.

**Unlocks** is every engineer, ship and on foot, not yet unlocked, with the
requirements still open and how much you hold against each.

**Materials** is the materials you hold, by kind: they travel with every
ship rather than the one you are in. Each kind is a table of **Have**,
**Required** (the work left in your ship builds and on-foot plans, and what
unlocking the remaining engineers takes), **Short** and **Surplus**: what you
hold beyond what is required, exactly, for you to trade or sell as you
judge. The on-foot pages add **Value**, what a bartender last paid you for one.

**Blueprint…** on Fitting sets the blueprint, grade and experimental a slot's
target takes; a ship without a target gets one from its fitting. **Export…**
sends the ship as fitted, or its target, to EDSY or Coriolis (opened in the
browser), or copies it as SLEF to paste into Inara.

### Assets and Session

The Fleet window holds **Ships**, **Modules** (stored), **Armory** (suits and
weapons, their class and mods, and the loadouts that carry them) and
**Consumables** (medkits, energy cells, grenades and E-Breaches, in the ship
locker and the backpack, restocked at Pioneer Supplies), then the carriers.

**Carrier Log** is the carriers' lifetime figures — bank, travel and services
rendered — from your journals, the fleet carrier and the squadron carrier side
by side.

### Statistics

**Statistics** has two tabs: **Session**, this session's totals, and
**Career**, the lifetime figures from every journal, on nine pages: Summary,
Ship combat, Ground & SRV, Crime, Mining, Explore & Exobio, Trade & Credits,
Missions & On foot and PowerPlay. They appear on [edcmdr.com](https://edcmdr.com) too if
you contribute.

Career shows what the journal states and nothing it does not:

- **Kills** are bounty kills, from Bounty events; conflict zone kills are
  combat bonds, counted apart. Where you were when you made a kill (ship, SRV
  or on foot) decides its page. An on-foot NPC is shown by type and **suit
  grade**, the grade in the journal's name for it; the journal gives no combat
  rank for it, nor a pilot rank for a ship destroyed, so ranks are not shown.
  Bounties issued are vouchers; they pay when redeemed.
- **Mining** follows every ton refined: into the Rhino, across to the ship
  (and on to another ship on a swap, as cargo moves), into and out of a
  carrier, until it leaves the commander's hands. A sale counts as mined only
  up to the refined tons still held, so mined tons sold can never exceed tons
  refined; anything else sold is trade. Tons of one commodity are alike, so a
  sale of mixed goods takes the refined tons first. *What became of the tons
  refined* accounts for every ton: sold, handed to missions, carrier fuel,
  ejected, lost with the vessel, no longer aboard (the hold reported fewer
  than were refined, with no event saying why), aboard now, or still in a
  carrier.
- **Crime** sets Frontier's figures beside the journals'. Frontier's "murders"
  count every person you have killed on foot, wanted or not, in an anarchy
  system or where no one saw: Crime shows them as **people killed on foot**
  (citizens, guards, Omnipol). A **murder** is a crime the game recorded, a
  CommitCrime murder, written only when a jurisdiction records it; a wanted
  person killed is a bounty kill. So Crime shows murders recorded on foot and
  in a ship, wanted people killed on foot for a bounty, Frontier's other crime
  and smuggling figures, and the crimes recorded in a ship and on foot. In an
  anarchy system a killing is recorded nowhere but in Frontier's count.
- **Interdictions**, here and in the Combat and Outlaw roles: *incoming*,
  interdicted (pulled out having fought it) and escaped; a submission is not
  counted, since submitting and jumping on is a manoeuvre. *Performed*, by
  players and by NPCs: interdicted (an NPC's submission counts) and escaped.
- **Trade** profit is the sale price less what was paid, for goods you did not
  refine, put under the market where you were docked.
- **PowerPlay** merits go to the event the game wrote just before each grant:
  a sale, refining, a bounty, a delivery, a mission. Merits after a sale are
  mining for the share of the sale you refined, and trade for the rest. Grants
  that follow a jump, a dock or another event that earns none are
  **Unknown**. Every power you have pledged to is listed, the current one
  first, the rest by merits.

Under the sections, the last pill on the rail is **Settings**, as on EDAM. It
is not a section: it opens Options (`Ctrl+O`, or **File → Options…**) over
whichever section is showing, and leaves that section showing when Options
closes.

<div align="center">
<img src="../images/edcars-exploration.png" alt="EDCARS, Exploration and Navigation" width="900"/>
<br><em>Exploration and Navigation, as they were before the Role slot</em>
</div>

<div align="center">
<img src="../images/edcars-helm.png" alt="EDCARS, Helm section" width="900"/>
<br><em>EDCARS — every button EDLD can press for you, grouped by what it is for</em>
</div>

The Helm section is the Helm panel at its largest: the groups in their
lines, side by side where the width holds them, the buttons widening to fill
each line and growing taller, up to twice their height, to fill the section. A button that cannot be pressed — automation off, or the control
bound to nothing EDLD can press — is grayed, and its tooltip says why. See
[AUTOMATION.md](AUTOMATION.md#the-helm-panel).

<details>
<summary>The other sections</summary>
<p align="center">
<img src="../images/edcars-fleet.png" alt="EDCARS, Assets section" width="900"/><br><em>Assets</em><br><br>
<img src="../images/edcars-objectives.png" alt="EDCARS, Objectives section" width="900"/><br><em>Objectives</em><br><br>
<img src="../images/edcars-career.png" alt="EDCARS, Career section" width="900"/><br><em>Career, before it became Session</em>
</p>
</details>

### Objectives

**Missions** lists every mission held, a table per kind. On-foot missions
have a KILLS column and a line saying what each asks and where:

- A kill counts when it is a bounty kill whose victim is of the mission's
  target faction and of the type it asks for: citizens (Administrator,
  Technician, Researcher), guards (soldiers) or any faction member. Only a
  bounty records both.
- A murder records neither, and the game does not count one for being at the
  target faction's settlement, so murders there show apart on the mission's
  line as not confirmed.
- At an anarchy settlement only a kill with a bounty on it is logged; the
  rest write nothing. A kill mission against the faction that holds one shows
  its count with a + (3+ / 10) once you are at one of its settlements: at
  least that many.
- An assassination asks for its target, by name and place (Kill Warner Gould
  at …), and counts 0 / 1 until the target's bounty or murder names them, or
  the game marks it done; often it writes neither and only the redirect says.
- A mission for an item (salvage, a sample, a heist, a hack) has no kill
  count: its line says what to do with what — get it, take it to a contact,
  get it from one, upload or download it, sabotage or restore the power.
- A mission shows READY once the game says it is done.

**Community Goals** come from your journal for goals you have joined, and
from Frontier's CAPI or Inara for the rest (Options › Services).

A squadron carrier's figures are hidden once its last report is older than
the set number of days; opening its carrier management screen in game (with
the squadron's permission to manage it) refreshes them.

The radio has no section. It runs along the foot of the window as a single
strip — station, add, edit, remove, play, volume, mute — under whichever
section is showing, so the music never has to be looked for.

Crew / SLF is a section of Commander's Info rather than a window of its own:
it is light enough that a frame of its own would be mostly empty. Hull,
shields and fuel are in the Ship window's Stats, not repeated in Info; Modules
beside Stats gives each module's health, damaged first.

The sections are fixed, so that the desktop window, the terminal and EDAM
always agree on where a window lives. A `windows.json` from the Dashboard
layout is no longer read.

---

## Alerts

Not every alert is urgent. Danger and loss are — shields down, hull damage,
fuel low, a fighter or the ship destroyed, cargo stolen, an attack, session
management ending the game. Status is not: a fleet carrier's jump schedule,
shields coming back up, an expired Frontier sign-in, a part of EDLD that
failed to load. Those are listed in the Alerts section as always, but they do
not call for attention.

When an urgent alert arrives:

- **`pulse`** (the default) — the Alerts pill flashes red and the alert is
  repeated in the header. After ten seconds the pill stops flashing and stays
  red until you open the section.
- **`switch`** — the same, and EDCARS also switches to the Alerts section.

Opening the section, or clearing the alerts, settles the pill.

<div align="center">
<img src="../images/edcars-pulse.png" alt="EDCARS with an urgent alert pulsing" width="900"/>
<br><em>An urgent alert while in Exploration: the pill is red and the alert is in the header</em>
</div>

<details>
<summary>The Alerts section</summary>
<p align="center"><img src="../images/edcars-alerts.png" alt="EDCARS, Alerts section" width="900"/><br>
<em>Urgent alerts in red; the carrier jump and shields coming back up are not urgent</em></p>
</details>

---

## Consoles

EDCARS can be drawn as ten consoles. The layout is the same in all of them —
the band and the strip of facts, the rail of sections, the same windows
framed in the same places, the radio along the foot, the same shortcuts and
the same alerts. What differs is how the band, the pills and the frames are
drawn, and the faces the chrome is set in. **Options → Interface →
*Console*** chooses one (`[UI] Console`). The window is redrawn in it as soon
as it is chosen, Options with it; Apply keeps it and Cancel puts the last one
back.

| Console | | Chrome |
|---------|---|--------|
| **EDCARS** | The band and the elbow, pills down the rail | Euro Caps |
| **ORDER** | An Imperial fleet console: gray steel pills each with an indicator light, a black band over a rule of the accent, readouts behind chamfered black glass, a bank of panel lights over the rail | Rajdhani |
| **REBEL** | A Rebel ops board: a cream band between an orange elbow and an amber cap, cream console pills with round lamps, each window's screen set in a cream bezel under a label plate | Saira Condensed |
| **ROGUE** | An independent freighter's cockpit: worn plate and rivets, the title glowing on an amber CRT, each section a strip of masking tape with a lamp and a toggle switch, windows in rounded CRT bezels, a rust patch where the rail runs out | VT323, labels in Permanent Marker |
| **DRIFTER** | A mid-bulk transport's bridge: an olive plate band over a brass rule, hazard stripes over the rail and at its foot, olive pills edged in brass with an amber lamp, windows in brass frames with screws at the corners | Saira Stencil One |
| **VECTOR** | A vector terminal: black, outlined in thin blue lines with square corners, a wire mark over the rail and a grid where it runs out | Orbitron |
| **CIRCUIT** | Edge-lit glass: rounded outlines of white-cyan light with a halo, a lit ring over the rail, circuit traces down it | Orbitron |
| **PULSE** | Red light lines with corners cut, a triangle over the rail, chevrons stacked at its foot | Orbitron |
| **HUNTER** | Machine vision: a red-tinted band with scan lines, readouts in brackets, the section showing bracketed, columns of figures down the rail | Share Tech Mono |
| **VISOR** | Inside a sealed helmet: a band darkening toward the lenses' rims, a heading tape along its foot, two lens rims over the rail, segmented gauges where it runs out | Rajdhani |

<div align="center">
<img src="../images/edcars-order.png" alt="EDCARS as ORDER" width="900"/><br><em>ORDER, with the order theme</em><br><br>
<img src="../images/edcars-rebel.png" alt="EDCARS as REBEL" width="900"/><br><em>REBEL, with the rebel theme</em><br><br>
<img src="../images/edcars-rogue.png" alt="EDCARS as ROGUE" width="900"/><br><em>ROGUE, with the rogue theme</em>
</div>

A console's panels are its own paint: ORDER's steel, REBEL's cream,
ROGUE's plate, tape and rust and DRIFTER's olive and brass stay as they are
whatever the theme. The lights, the screens, the lines and the text are the
theme's, so any theme — custom ones included — can be worn by any console,
and each but EDCARS has a theme of its own name made to match it (see [THEMING.md](THEMING.md#built-in-themes)).
The section's pill lights its lamp, throws its toggle on ROGUE, and an
urgent alert turns the Alerts lamp red.

Options and every dialog opened from the window — the sell table, search,
the deposit form, About, the radio's station forms and the confirmation boxes —
are dressed as the console too: Options picks its pages from the console's
own pills, and every dialog's headings, Apply / OK / Cancel buttons and
scrollbars are the console's.

The names are homages, not borrowings: no insignia, no alien lettering, no
names from anywhere but Elite. The faces are free: Rajdhani, Saira Condensed,
VT323, Saira Stencil One, Orbitron and Share Tech Mono under the SIL Open
Font License, Permanent Marker under the Apache License 2.0, each shipped in `fonts/` with its license (see
[THIRD-PARTY-NOTICES.md](../THIRD-PARTY-NOTICES.md)).

EDAM draws all four. Its **Settings → Console** follows EDLD by default —
the header says which console EDLD wears and names all four (`console`, see
[SERVER.md](SERVER.md#header)) — or keeps one of its own. In landscape and on
tablets each is drawn as the desktop draws it; in portrait the layout is
EDCARS's portrait one, in the console's paint and faces.

---

## Display

**Options → Interface → *EDCARS DISPLAY*** (`[UI] Display`), right under the
console, sets how each window's contents are drawn inside its frame, whatever
the console and theme:

| Display | |
|---------|---|
| **List** | The rows one under another, as they always were |
| **Panels** | A line of headline figures as tiles, each heading's rows in a panel of its own, and bars beside a table's rows showing each row's share |

The window is redrawn as soon as it is chosen; Apply keeps it and Cancel puts
the last one back.

Under Panels, two panels sit side by side only when the window declares them
a pair because they belong together: kills by system beside kills by ship
type, deaths on foot beside where they happened, lifetime earnings beside
lifetime spending. Any other panel takes the full width; a panel is never
placed beside another just to fill the space. A pair too narrow for two
panels is drawn one above the other, so in a narrow frame Panels is a column
of panels. A window that is one list by nature, the route or the cargo
manifest, is one panel. A panel that belongs to a row, a body's biology in
Exploration, sits under that row and holds only its own lines: the next
body's row follows it, outside.

In the terminal, panels are boxes and bars are block characters. EDAM follows
EDLD's display, or keeps its own (Settings → Display); its panels pair in
landscape and stack in portrait.

---

## Themes

EDCARS draws from the theme like everything else: the band, rail and frames are
the theme's accent, and the pills mix it toward the background. Custom themes
work with nothing extra to set. See [THEMING.md](THEMING.md).

<div align="center">
<img src="../images/edcars-light.png" alt="EDCARS, light theme" width="440"/>
<img src="../images/edcars-elite-orange.png" alt="EDCARS, Elite orange theme" width="440"/>
<br><img src="../images/edcars-blue.png" alt="EDCARS, blue theme" width="440"/>
<br><em>EDLD Default Light, Elite Dangerous and EDLD Default Blue</em>
</div>

The section titles, pills and header are set in Euro Caps, which EDLD ships in
`fonts/`; it is free for any use. The band's title and clock, the strip's
labels and the pills are bold: Euro Caps is a thin face, and at the strip's
size, or on a pill's mid-tone color, the regular weight was hard to read.

---

## On EDAM

EDAM's **Settings → Style** offers:

- **Follow EDLD** — the default; EDCARS, the only layout EDLD draws
- **Dashboard**
- **EDCARS**
- **EDCARS in landscape, Dashboard in portrait** — for phones where a portrait
  EDCARS is cramped

In landscape, and on tablets, EDAM draws EDCARS as the desktop window does —
the same elbow, band, cap, strip and rail, to the same measurements, and
each section's windows framed in the same columns at the same widths, tabbed
where the desktop's are, with the same tabs in the same order — the
Navigation forms after Route, the Materials tab's own tabs, tables in
columns, values in the desktop's colors, and the buttons along a window's
foot — with two differences: the radio strip along the
desktop window's foot is not there (the ad banner is), and the band carries
EDAM's connection status beside the clock, and the Settings pill at the end
of the rail opens EDAM's own settings rather than EDLD's Options. The Helm section draws the controls EDLD lets the device press
(Options → Automation → *Allow paired devices to press keys*), in the same
groups and lines as the desktop; with none, it says why. An urgent alert flashes the Alerts pill for ten seconds and then
holds it red until Alerts is opened, as on the desktop. Both draw EDCARS's
scrollbars thin: a 3-pixel thumb, and only where there is more to see. EDAM's
Settings → Header chooses two rows or one for the device, apart from EDLD's,
two by default. In portrait the header shrinks to a short elbow
with the strip wrapping beneath it, the pills run along the bottom, and a
swipe moves between sections. The clock is the phone's own. The title and
the strip give way on a narrow screen as they do on a narrow window, and the
band, the strip and the pills keep their text at the size they are drawn
for, whatever the phone's font size; the sections follow it.

The sections, their order, which pages each holds, the name, the Role slot's
label and the view it shows, and the `EdcarsAlerts` setting all arrive with every snapshot (see
[SERVER.md](SERVER.md#header)), so EDAM and the desktop window cannot
disagree; so does every window, sent from the one model the desktop window
draws (`core/windows`), and a test fails if an EDCARS tab on the desktop has no
counterpart on a device. A page a newer EDLD sends that no section claims gets a section of
its own rather than being lost. An urgent alert that was already older than
two minutes when EDAM first saw it — on opening the app, say — is listed but
does not pulse.

---

## For developers: the name

"EDCARS" is spelled in exactly one place: `EDCARS_NAME` in `core/edcars.py`,
and "Helm", the panel's name, in one other: `HELM_NAME` in `core/helm.py`.
The consoles' names likewise: `ORDER_NAME`, `REBEL_NAME` and
`ROGUE_NAME`, beside `EDCARS_NAME`, stored and sent as their ids. How each
console draws is `gui/consoles.py`: one class per console, overriding the
band, the rail's foot, the pills, the frames and its style sheet.
Options, the wire and EDAM all take them from there, and a test fails if any
other source file writes either out. What `config.toml` stores and the wire
carries is the id `edcars`, which nobody reads, so a rename never has to
migrate a saved setting. EDAM has one
fallback for each name, `EDCARS_FALLBACK_NAME` in `ui/EdcarsScreen.kt` and
`HELM_FALLBACK_NAME` in `ui/HelmPad.kt`, used only before its first snapshot.

The sections themselves, and the header strip, are also defined once in
`core/edcars.py`, for the desktop window and the wire alike; the Helm panel's
buttons and groups in `core/helm.py`.

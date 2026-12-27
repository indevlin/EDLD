# Surface Mining Survey

A record of where planetary mining deposits are, what they yield, and when
somebody last stood on one — kept locally, and optionally shared with other
commanders through a Google Sheet.

## Why it works the way it does

Surface mining added no journal events. The whole feature rides on events that
already existed, and none of them carries a position: across a full journal
corpus the only events with a `Latitude` are `Liftoff`, `Touchdown`,
`CodexEntry`, `Location` and `ApproachSettlement`. None is a mining event.
Driving up to a deposit and parking on it produces nothing at all.

So a deposit's position comes from `Status.json`, joined to a `MiningRefined`
on time. A deposit cannot be refined from anywhere except on top of it, which
makes that join proof of a position and means most deposits are recorded
without anything being pressed.

What cannot be captured is what is on the HUD and in no file: how much is left,
how dense the seam is, how many rigs the site took. Those are typed.

## What is recorded automatically

| From | What it gives |
|---|---|
| `SAASignalsFound` | How many mining location signals a body has, before any has been visited |
| `MiningRefined` in an SRV | A deposit at the current position, with a running refine count |
| Driving within 25 m | Confirmation that a known deposit is still there |
| `Scan`, or the exploration catalog | The body's class, gravity, radius, atmosphere and volcanism |

Depletion is kept as dated history rather than a deletion. "Empty on the
twelfth" is worth more to whoever reads it next than a missing row.

## Recording by hand

**Ctrl+D** opens a form for the deposit underfoot. One binding covers adding and
editing: which it is depends on where you are standing, resolved by proximity,
and you do not have to know before pressing it.

<div align="center">
<img src="../images/gui-deposit-form.png" alt="Editing a recorded deposit with Ctrl+D (example data), desktop window" width="520"/>
<br><em>Editing a recorded deposit with Ctrl+D (example data), desktop window</em>
</div>

<details>
<summary>The same in the terminal window</summary>
<p align="center"><img src="../images/tui-deposit-form.png" alt="Editing a recorded deposit with Ctrl+D (example data), terminal window" width="700"/></p>
</details>

Amount, density, rig count, signal number and the depletion date are validated
against the game's own vocabularies, so a typed row and a captured one are
indistinguishable downstream.

**Amount and density** are what the HUD says the site holds when it is full:
Low, Medium or High. Once set they change only when you correct them. A later
refine or drive-by fills them where they are blank and never overturns them,
and a correction is stamped so that it — and not somebody's older copy —
wins on the shared sheet.

**Depleted on** is the whole record of a site being worked out. It is not an
amount, and setting it changes nothing else about the deposit: the amount stays
what the site holds when full. **Mark depleted** on the Survey tab stamps today;
the form's date field records a site worked out earlier, or corrects the date
already held. How long a site takes to refill is not yet known. When it is, the
refresh date will be calculated from this one, so it is worth getting right
rather than always being the moment somebody noticed.

**Notes** is free text for anything the next commander should know — the way
in, a hazard, what else is nearby — up to 1000 characters over several lines.
It opens holding the current note, so clearing it removes the note. Notes are
shared on the sheet, where the most recently written note wins, blank included.

It is published to the shared sheet and read back from it, because it is the
one fact about a deposit that any commander can contribute and every commander
needs — a site somebody emptied last week is a wasted trip, and only the person
who found it empty knows. The most recent date wins on a merge, unlike every
other field where local observation does: sites reset and are worked out again,
so the freshest sighting of an empty one describes the current state. An empty
field means *leave it alone*, not *set it to nothing* — editing the amount will
not blank a density recorded last week. Notes are the exception, as above.

The commodity cannot be changed on an existing deposit: it is part of the
deposit's identity, and altering it would leave the id pointing at something
else on every sheet that already has the row. A wrong commodity is retired by
flagging it as test data and recording the right one.

## The Mining window

The **Mining** window (EDCARS's Role slot, `Ctrl+4`, while you fly a mining
ship, or picked there by hand) holds the records:
**Surface Sites** and **Ring Hotspots**, each a table with a filter box that
matches any column, and **Grounds** (below). What is round you on a body, live,
is the Surface panel.

**Surface Sites** lists every deposit in the local survey store, the same
columns as the shared sheet: system, body, gravity, mining site, commodity,
amount, density, rigs, depleted on and notes.

**Ring Hotspots** lists every ring hotspot: system, body, ring, ring type,
reserve level, commodity, overlap and note. A hotspot is recorded when the
Detailed Surface Scanner maps a ring (`SAASignalsFound`), one row per commodity;
the ring type and the reserve level come from the planet's scan, whichever
arrives first. Journals from before EDLD knew about hotspots are read once at
startup, so rings you mapped long ago are listed too. Overlap is what shares
the hotspot's location — a resource extraction site (`Resource [LOW]`,
`[HIGH]`, `[HAZ]`, or `[BLANK]` for an unrated one) or another hotspot
(`Hotspot [NOTE]`, with that hotspot's commodity in Note). **Add hotspot…**
records one no scan did.

On the desktop and in EDCARS the tables sort on any column. Every row ends in an
**Edit** button that opens the whole form for that row; double-click a cell to
change it in place (choices offer the game's levels). In the terminal window
each row ends in **Edit ›**, and a row opens the same form. A change is stamped
and published like any other correction; what identifies a row — the commodity
of a site, and the system, body, ring and commodity of a hotspot — stays as
recorded. EDAM shows both tables, filters included, but edits nothing.

Gravity and the system name come from the exploration catalog. EDLD fills them
at startup for any deposit missing them, so a body scanned after the deposit was
recorded catches up on the next launch; a body never scanned shows a blank.

## The Surface panel

**Surface** is what EDCARS's Role slot (`Ctrl+4`, right after Helm) shows
while you are out of the ship, in an SRV or on foot, on the desktop, in the
terminal and on EDAM; pick it there by hand to see it from the ship. It is
live: it follows Status.json while you are on or over a body, with the map
beside it.

### Modes

It works in a **mode** for what you are doing, set by the Role slot's switch
([EDCARS.md](EDCARS.md#the-role-slot)):

| Role | Mode | Shows |
|---|---|---|
| Mining | Mining | The guide, the rigs being planned and placed, the body's deposits with tons and refill, one-stop groups |
| Exobiology | Exobiology | The species being sampled, samples taken, its clonal distance, and the spacing to the samples already taken; then this body's biology as the Exploration window shows it: the genera known or predicted, what each is worth, what is sampled |
| Combat | Combat | The ground conflict zone: the war, kills and bonds, deaths, your suit and supplies ([EDCARS.md](EDCARS.md#the-role-slot)) |
| Outlaw | Outlaw | On foot only: legal status (where you are, your standing there, your legal state; your suit and its temperature), the suit's weapons and consumables, what you carry with what you picked up stolen this session, and Heat on foot: crimes, the fines and bounties they raised, murders |
| Vehicle | Vehicle | The guide to a target, and the map |
| On foot | On foot | The way back to the SRV |

| In | Mode when nothing else applies |
|---|---|
| Rhino | Mining |
| Nomad | Exobiology |
| Scarab, Scorpion | Vehicle |
| On foot | On foot |
| Ship | Vehicle |

An **outing** runs from leaving the ship to boarding it again, and the role
follows you through it. On getting into an SRV or stepping out on foot, the
mode is the first of these that applies:

1. the mode it already had this outing, or one picked by hand;
2. the role you gave that SRV type, or on foot the suit loadout you wear,
   with the Role slot's **Role** switch: kept across outings and restarts, as
   a ship's is (a role set on foot before loadouts had their own still
   applies to any loadout without one);
3. on foot, the suit's own: Exobiology in an Artemis suit, Combat in a
   Dominator;
4. what you came from: the ship's role (Exploration & Exobiology gives
   Exobiology, Mining gives Mining in an SRV), or the SRV's mode on stepping
   out (Vehicle gives On foot; Mining does not carry on foot);
5. the table above.

Changing loadout while on foot changes the mode to that loadout's, unless
one was picked by hand this outing.

So from a ship set to Exploration & Exobiology the SRV comes out in
Exobiology and you step out in Exobiology, while an SRV in Vehicle puts you
On foot. Back aboard the ship, it is the ship's role again. A taxi or dropship
drop-off starts afresh, with nothing carried.

**Settings…** at the top of the panel sets each one's role at once;
**Automatic** leaves it to the carry. On EDAM, **Role** steps through them.

Fighting out of the ship switches to **Combat**: in a ground conflict zone,
when your suit takes harm the cold or heat cannot explain, its shield drops,
you draw a weapon or use the SRV's turret, or you make a kill. Two quiet
minutes outside a conflict zone hand back the mode you had. A mode picked by
hand during a fight holds until it ends. While you are on foot with the SRV
parked, every mode shows the way back to it.

### Bringing up the panel

**Settings…** also has **Bring up Surface** for each SRV and for stepping out
on foot: EDCARS turns to the Role slot, which shows Surface then, as that SRV
leaves the ship, or as you step out. Getting back into the SRV from foot does
not turn it again — you are already out there. **On boarding the ship, from
Surface, return to** picks Command or Helm for when you are back aboard — only
if you are still on the Role slot then; if you have gone to another section,
EDCARS leaves you there.
EDLD reading back the day's journal when it starts turns nothing. All of it is
off by default, and kept between sessions.

### The guide

In Mining and Vehicle modes the panel lists the deposits recorded on the body
you are at, nearest first, with the distance, the bearing, which way to turn
from where the nose points, and what the survey knows about each.

Pick a deposit — click its row, or **Guide nearest** — and it becomes the
**guide target**. The guide holds it wherever you go: before there is a
position it names the body to fly to; from orbital cruise down it gives the
distance, the bearing, the turn (▲ ahead, ◀ or ▶ to turn, ◀◀ or ▶▶ for a wide
turn, ▼ behind) and your altitude; within 50 m it says you are there. **Next
target** steps through the body's deposits, nearest first, and **Clear guide**
lets it go. Depleted sites are left out.

The overlay's `survey_compass` panel puts the target at the top, then the
nearest deposits, and is shown wherever the game gives a latitude — in the
ship as well as the SRV and on foot.

The bearing is the game's own position, compared on a sphere of the body's
radius. It does not know about terrain, so a ridge between you and the target
is yours to drive round.

### The way back to the SRV and the ship

Step out of an SRV and EDLD pins where you left it: the last position the game
gave while you were still in it. Step out of the ship, or launch an SRV from
it, and the ship is pinned where it touched down; dismissed, its pin goes, and
called back it is pinned where it lands. On foot the panel gives each pin's
distance, bearing and which way to turn from where you face; the map draws
them, labelled SRV and Ship, with a line from you; and the overlay's
`survey_compass` panel leads with them, while the `survey_map` panel shows on
foot as long as there is a pin. The SRV's pin goes when you get back in it,
board a ship, die or leave the body, or with **Clear SRV pin**; the ship's
when you board it, dock the SRV, die or leave the body, or with **Clear ship
pin**.

What happens if the SRV is destroyed while you are away from it is not known
yet; the pin may stay until one of those clears it.

### Exobiology samples

In Exobiology mode the panel follows the species you are sampling. The game
logs the first sample as Log and the second and third as Sample, then a few
seconds after the third reports Analyse, which completes them without being a
sample of its own. Each sample keeps the position it was taken at. The panel
shows how many of the three are done (*?* when sampling began before EDLD was
running), the clonal distance for its genus (the distance the next sample must
be from every earlier one), and until the third, how far you are from the
nearest: *clear* at that distance or more, *too close* under it. The map rings each sample at the clonal distance, and the overlay's
`sample_guide` panel carries the same. Logging another species starts again.

## Planning rigs

Rigs closer than 76 m to each other do not deploy, so how many a deposit takes
depends on its shape. The Surface panel measures it for you, in Mining mode.

1. In the SRV at the deposit's edge, press **Trace border** and drive once round
   the edge. The lap closes by itself when you come back within 10 m of where
   you started (after at least 120 m), or press **Finish lap**.
2. EDLD works out the outline's area and lays rig spots inside it on a
   hexagonal grid 80 m apart, trying every rotation and shift of the grid and
   keeping the one that fits the most. The count goes into the deposit's
   **Rigs** if it has none; a count already recorded is left alone.
3. The guide points at rig 1, then the next, in the order that drives
   shortest. Stop within 15 m of the spot and stand still for three seconds —
   as you do to put a rig down — and EDLD takes that as the rig placed, where
   you actually stopped, and moves the guide on. **Next rig** skips one;
   **Rig placed** records one by hand wherever you are, plan or no plan.
4. **Spacing** shows how far you are from the nearest rig already down:
   *clear* at 80 m or more, *tight* from 76 to 80 m, *too close* under 76 m.

The overlay's `rig_guide` panel carries the same: the lap, the next rig, the
spacing.

The game writes nothing when a rig goes down, so a long stop by a planned spot
for any reason counts as one. Next rig and Rig placed put that right. The
count is an estimate: the ground is not flat and a lap is not the exact edge.

## The map

The Surface panel's map stands to the right of the rest of the panel, as tall
as the window allows, so the guide, rigs and deposits fit beside it without
scrolling. What it draws follows the mode: rigs and one-stop groups in Mining,
deposits in Mining and Vehicle, samples in Exobiology, the SRV's and the
ship's pins in every mode. EDAM, on a phone's narrow screen, puts it in line instead. North is up.

Zoomed all the way out, the map shows **the site** you are at, not the body:
the ground driven on this map, the deposits within 10 km of you, the rigs, the
lap and any sweep circles, with a margin, centred on all of that. Zooming in
centres on you, through 12 km, 6 km, 3 km, 1.2 km and 300 m across — only the
steps closer than the site itself. Tracing a lap switches to 300 m, where rigs
80 m apart are easy to tell apart.

Zoom with the mouse wheel over the map, or click the map and use **+** and
**−** (the number row or the keypad); the map's outline turns to the accent
colour while it has the keys. The terminal window takes the wheel and the
keys the same way. **Zoom in** and **Zoom out** under the tab do the same,
and are how EDAM zooms.

- **Ground driven.** Every 200 m in the SRV paints a disc of 2 km — the commonly
  reported reach of the SRV's scanner — around where you were. Painted means
  you drove within 2 km of it, not that the game confirms a scan: nothing it
  writes says so. Maps are kept per body; come back within about 8 km and the
  same map carries on.
- **Deposits** as dots with a two-letter code, depleted ones dimmed, the guide
  target in the accent colour with a line to it.
- **Rigs:** the lap being driven, the planned spots numbered, and round each
  rig already down a band from 76 to 80 m.
- **A sweep round a centre.** **Set centre** where you stand; the map draws
  the circles to drive round it so the scanner's reach overlaps, two of them
  (2 and 5.5 km out). Drive to where the searching should stop and press
  **Set border**: circles are added until the last reaches it. **Clear centre**
  removes them.
- **In the ship**, a dashed 2 km circle round you shows what an SRV put down
  here would scan.

The overlay's `survey_map` panel draws the same map, in the SRV, and in the
ship below 2 km over ground already driven; `[Overlay] MapSize` sets its size.
The terminal window draws it in braille, and EDAM draws it on the phone.
Maps are kept in `coverage.db` beside `mining.db`.

## What the records say

Four things on the Surface and Grounds tabs come from the survey's own records
rather than from anything the game says. Each is an estimate and is shown as
one.

**One-stop groups.** Deposits close enough together to work without moving the
ship: within 1,250 m of one point (`GroupRadius`), with at least five rigs
between them, or four when nothing on the body reaches five. A deposit with no
rig count counts as one. The three richest are listed under the body's
deposits and ringed on the map; click one to guide to its middle.

**Refill.** A site marked depleted shows as *empty* for 14 days, then *may be
back* — at Low, if it is — and after 40 days it is taken as refilled and
returns to the compass. Field reports put first returns anywhere from eleven
days (partly) to about forty (High); these two figures are where that leaves
it until the commander's own records say more.

**Tons.** Every ton refined at a deposit is logged as it is recorded, so each
site shows the tons mined since it was last marked depleted (**MINED**) and an
estimate of what is left (**LEFT~**): its rigs times the tons a rig yields at
its density, less what has been mined. Field figures for a rig over a whole
cycle are 110–175 t at High density, 220–350 t at Medium and 330–525 t at Low —
smaller fragments, more of them. Once you have mined a site recorded as High
when full until you marked it depleted, your own figure for that density
replaces the field one (±15%), and the Grounds tab shows both.

**Grounds.** Each kind of body — metal-rich, high metal content, rocky (split
by its volcanism), rocky ice, icy — with how many bodies of that kind have
deposits recorded, and the commodities found on the largest share of them. It
says where to look, not what a site holds: the game does not say until you
are there. Deposits fetched from the shared sheet count too. The Surface panel
gives the same line for the body you are at.

## Identity and duplicates

Two sightings are the same deposit when they share system, body and commodity
and lie within 200 m of each other; where two deposits are both in range, the
nearer wins. Coordinates are never compared for equality — re-scans do not
repeat floats, and rounding to a fixed precision draws an arbitrary grid across
the body with some deposits straddling a line.

The radius sits between two measurements. A site worked with several rigs is
not a point: the SRV refines wherever it picks up the fragments, and two refine
batches at one five-rig site have landed 180 m apart. Real deposits of one
commodity are 400–500 m apart at the closest, so 200 m covers a whole rig site
without reaching the next one.

The commodity is matched on the game's own symbol, whatever it was called when
it was recorded: the form takes the name the game shows — *Low Temp. Diamonds*
— and EDLD resolves it to the symbol a refine carries,
`lowtemperaturediamond`. Display names are learned from every refine and from
the market catalog, so a commodity added to the game after this release is
resolved too once one has been refined or seen in a market.

If a store already holds one site as several deposits, EDLD folds them together
when it starts: the oldest keeps its id, position and notes, refine counts add
up, and the duplicates are removed from the shared sheet on the next publish.
A row another commander published for a site held here under a different id is
merged into the local one when it is fetched, rather than added beside it.

Each deposit keeps a stable twelve-character id derived from its first recorded
position and never recomputed. That is what the shared sheet matches on.

## Sharing — experimental

Publishing needs a Google Sheet with a small Apps Script bound to it. No Google
Cloud project, no OAuth, no client library: a URL and a token, which is also all
a squadron leader has to hand out. Setup is in
[`sheets/README.md`](../sheets/README.md). The sheet's owner pastes one file,
`sheets/Loader.gs`, once; after that the sheet installs and upgrades its own
code and layout from its **ED Dashboard → Upgrade…** menu, keeping its data,
URL and token. The sheet has a **Surface Sites** tab (called Deposits before
layout v4) and a **Ring Hotspots** tab; Upgrade renames the first and adds the
second.

It reads as well as writes. Arriving at a body, EDLD asks the sheet what is
known about it and merges the answer in, so the in-game compass can point at
deposits nobody running your copy has ever seen. It leaves out any deposit
marked depleted, whoever marked it; once the refill time is known, a site
returns to the compass on the day it should have refilled.

<div align="center">
<img src="../images/overlay-survey-compass.png" alt="The overlay's survey_compass panel: distance and bearing to the nearest recorded deposits" width="340"/>
<br><em>The overlay's survey_compass panel: distance and bearing to the nearest recorded deposits</em>
</div>

Some rules worth knowing:

- **Duplicate checking happens in the sheet**, not in EDLD. Only the sheet knows
  what is in the sheet, and several commanders writing to one of them cannot see
  each other's local stores.
- **Hotspots come down by system.** Arriving in a system fetches the sheet's
  hotspots for it, once per session. A newer overlap and note replace yours;
  otherwise they only fill what yours leaves blank.
- **Imported rows are never sent back up.** Otherwise every commander
  re-publishes every other commander's finds and the sheet spends its write
  quota echoing itself.
- **Local observation wins, until someone corrects it.** An imported row only
  fills fields yours does not have — except an amount or density somebody
  corrected more recently than yours, and a newer note.
- **Depletion dates merge by date.** The latest wins, whoever sent it.
- **Deposits publish when you leave a body**, hotspots when you dock, jump or
  leave a body, and both on **Ctrl+G**. Sheets allows
  roughly sixty writes a minute and one real session produced 608 refine events.
- **Nothing is marked published until the sheet confirms it.** A transport
  error, an error page, a bad token or a partial write all leave the rows
  pending for the next flush.

### A dashboard for the people reading it

Most of a squadron will open the sheet rather than run EDLD. For them there is
a template, `sheets/Mining_Dashboard.xlsx`: filter by system or commodity, sort
by any column, with the rows banded and depleted sites struck through, in one
of five HUD color schemes or your own. Start the sheet from it instead of from
a blank one and the receiver writes into it unchanged. It is optional — the
sharing above works the same either way. The code the loader installs also
applies its colors and adds click-to-sort; setup is in
[`sheets/README.md`](../sheets/README.md#the-dashboard).

### Test data

Two switches, answering different questions. *Flag my finds as test data* marks
everything recorded from now on, for while you are setting up. *Publish test
rows too* decides whether flagged rows leave the machine at all. Individual
deposits can be flagged and unflagged from the Survey tab, which is how a bad
row is retired without deleting the evidence.

## Settings

`[SurfaceSurvey]`. Recording is always on; these govern sharing and
confirmation. All but the last four are on the **Survey** tab in Options.

<div align="center">
<img src="../images/options/gui-survey.png" alt="Options → Survey, desktop window" width="640"/>
<br><em>Options → Survey, desktop window</em>
</div>

<details>
<summary>The same in the terminal window</summary>
<p align="center"><img src="../images/options/tui-survey.png" alt="Options → Survey, terminal window" width="760"/></p>
</details>

| Key | Default | What it does |
|---|---|---|
| `Enabled` | `false` | Publish to and read from a shared sheet |
| `WebAppURL` | blank | The sheet's web app address, from its deployment |
| `Token` | blank | The sheet's token. Never written to the log |
| `ReporterName` | blank | The name your finds are credited to on the sheet |
| `Fetch` | `true` | Read other commanders' deposits back when you arrive at a body |
| `IncludeTest` | `false` | Publish rows flagged as test data too |
| `MarkFindsAsTest` | `false` | Flag everything recorded from now on as test data |
| `BatchSize` | `200` | Most rows sent in one request |
| `AutoConfirm` | `true` | Confirm a known deposit when you drive onto it |
| `ConfirmMetres` | `25.0` | How close counts as onto it |
| `GroupRadius` | `1250.0` | One-stop groups: deposits within this many metres of one point, 500–2500 |

## Where it is stored

`<data>/data/mining.db` — shared across commanders, because a deposit is in the
same place whoever finds it. On Linux that is
`~/.local/share/EDLD/data/mining.db`. Ring hotspots are beside it, in
`ring_hotspots.db`, and the Surface map's ground driven in `coverage.db`.

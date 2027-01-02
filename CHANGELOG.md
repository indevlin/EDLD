# EDLD CHANGELOG

Last updated: 20270102

## Released in 20270102

### Removed: Neutron plotter
- The Neutron tab is gone. Ship routes come from the **Plot** tab (was FSD), button **Plot Route**: Spansh's exact plotter with your ship's drive and fuel.
- **Use neutron and white-dwarf boosts** starts unticked and keeps whatever you last plotted with, on every device. Plot to Carrier tries the boosted route only while it is ticked.
- A route stored from the neutron plotter is plotted again with boosts when you leave it.

### Changed: Ship routes need a loadout
- No more EDSM jump-by-jump fallback. Until EDLD has read your ship's loadout, a plot says so and what to do: log in, or board your ship.
- A system EDSM does not know is looked up on Spansh before plotting from the nearest known one.

### Fixed: Spansh errors
- A failed plot gives Spansh's own reason (for example, no route within the jump range) instead of "persistently erroring". When Spansh's server fails without one, the message says it is Spansh's end and gives the HTTP status.

## Released in 20261231

### Removed: Closest to Sol
- No longer worked out, shown in Statistics or shared with ED Commanders: Frontier does not record how close you get to the star itself. Furthest from Sol stays.

### Added: ED Commanders journal reads
- The Squad Goals window and ED Commanders' status say when your journal was last read from Frontier and when it is read next, or why the last read failed.
- Your journal is read once more five minutes after you close the game, so a contest run counts soon after.

### Changed: ED Commanders
- New sharing switches Exobiology, Exploration, Mining, Trade and Social in Options → ED Commanders. Each starts as your Statistics switch was, with its delay; Social starts off. Deaths now need CMDR PII; bank account figures are split, ships and their upkeep under Fleet, suits and weapons (upgraded ones from Pioneer Supplies included) under Armory, wealth and MercCoins under Statistics; fleet carrier, squadron, crafting and material trader figures need their own switches.
- A section goes out when it changes, within about two minutes, and at once just after you log in and when you log out, with since-login figures for each loop.
- For a verified commander, ED Commanders checks your figures against your journal from Frontier a few minutes after login, every fifteen minutes while you play if your since-login figures changed, and after logout; while you play and share CMDR PII or your fleet carrier, it also reads your rank levels and fleet carrier from Frontier when your journal shows them changed (at most every ten minutes) and every thirty minutes, with EDLD's own sign-in. The privacy policy says so.
- EDCMDR-core with these changes.

### Fixed: Options help text
- A setting's explanation now runs the full width of the page under the setting, rather than squeezed into the control's column beside an empty one (ED Commanders' EDCMDR Competition, and every other page).

## Released in 20261230

### Changed: ED Commanders sharing
- Options › ED Commanders lists the new sharing switches in alphabetical order, one line each under Section, Shared and Delay headings, what it shares in the line's tooltip: Armory, CMDR PII (location, ranks and Powerplay), Codex portrait, Combat, Crime, Engineering, Fleet, Fleet carrier, Squadron, Squadron carrier, Statistics, Show when I am in game, then **Financial** (credit amounts and values for every section shared above), which replaces the net worth switch.
- Earlier choices carry over from the settings EDLD shares with the EDCMDR client without sharing more than before; **Crime and Financial start off**. Options from before the switches never overwrite those settings.
- What is not shared is taken out before anything is sent (EDCMDR-core).
- Settings pages can lay settings out as a table: a `Row` in a component's SETTINGS draws several settings on one line after its label, its help a tooltip and an optional note under it, and a run of them gets column headings, in both the desktop window and the terminal (`core/settings_spec.py`).

### Added: EDCMDR figures confirmed by Frontier
- With a Frontier sign-in, EDCMDR checks a verified commander's statistics, ranks and Powerplay against Frontier's own copy of the journal and marks them **Confirmed by Frontier** on the site; missions, discoveries, deaths, crimes by kind and kills by ship type are published too (EDCMDR-core). A problem with the confirmation shows in the EDCMDR status line.

### Added: copy any system on a route
- Every route line has a **[copy]** link at its start that copies that system to the clipboard, wherever you or the carrier are: the Route tab's lines ahead, an FSD or Neutron plot's waypoints, and a Fleet Carrier or Squadron Carrier route's. Send the carrier one stop ahead and plot your ship to the stop after. Copy Next is unchanged. In the terminal UI the whole line is clicked, and the copy also goes through the terminal, as Copy Next does.
- On a paired device, tapping a route line does the same, copying to the computer EDLD runs on: the Route panel's lines carry the row action `copy:<system>`, and a Navigation form's rows can carry an `action`, sent under `_action` like the form's buttons (docs/SERVER.md).

### Added: Missions on the header strip
- **Missions** follows Cargo: missions ready to turn in, of active missions, and the most the game allows — `2/5 (20)`. The ready count is green. Failed missions still held show after it in red — `2+1/5 (20)` — and are not counted in the total, since whether they take one of the 20 is not known yet (TODO.md, Questions). A failed mission leaves the count at the next login, since the game writes nothing when it clears one. The fact is not shown while no missions are held.

### Changed: Outlaw
- **Armament** in the ship lists weapons that use ammunition and is left out when none is fitted; limpets and their controllers are no longer listed there. On foot it is unchanged.
- **Cargo manifest** is now **Cargo**, as everywhere else.
- Session: **Stolen** is the tonnage collected stolen, and **Stolen value, galactic average** what it is worth at the galactic average; tonnes of a commodity with no known average are counted and marked unpriced, not valued (was Stolen units collected).

### Added: pinned controls for paired devices
- The snapshot's header carries `pins`: rows of controls a device fixes at the top of a section, or of any section showing a panel of the groups named (docs/SERVER.md). EDLD sends none itself.


---

## Released in 20261227

### Added: optional local devtools
- A local `devtools` package, when present, is loaded through `core/extras.py`. Without it nothing changes.

### Changed: ship data built in the repository
- The ship, module, blueprint and material tables are `data/shipdata.sqlite`, read by `core/shipdata.py` (were `data/eddb.sqlite` and `core/eddb.py`). The tables are the same.
- `scripts/build_shipdata.py` builds them, and `scripts/pre_release.sh` runs it at each release in place of an outside tool (`$EDDB2SQLITE` is gone). It needs node; `SHIPDATA_SOURCE` reads another copy of the source file, `SHIPDATA_SKIP=1` keeps the file as it is.

### Added: the Outlaw role
- **Outlaw** is a ship role, guessed for a ship fitted with a hatch breaker limpet controller, a manifest scanner or an FSD interdictor. Two tabs:
  - **Status**: **Legal status**, where you are (the system, or the settlement approached) with your standing with its controlling faction (Allied to Hostile, from the journal's reputation) and your legal state (Status.json), and your vessel as the header names it with its heat (normal, overheating, silent running); **Armament**, what runs out: each module's ammunition in clip and reserve as of the last loadout, limpets and the limpet controllers; **Cargo manifest**, the hold as the Ship window shows it, stolen and illegal goods marked; **Target**.
  - **Session**: fenced, stolen units collected, bounties raised, murders; **Heat**: crimes by type, fines and bounties raised by each faction and power with what is not yet confirmed and which are hostile, fines and bounties paid, murders; then the ship's combat with its interdictions.
- **Outlaw on foot**, in the Surface panel: legal status as in a ship, with your suit and its temperature; the suit's weapons and the consumables carried; what you carry, with how many of each you picked up stolen this session (the backpack does not say what is stolen); and Heat on foot.
- Crimes are read from the journal's jurisdictions (a fine or bounty for the faction and for the power, confirmed or not, hostile or not), and from the older single faction for earlier journals.
- Not shown, because the journal does not say it: which goods are illegal where, what stolen goods are worth before they sell, and bounties held in total.
- The hold keeps how many of each commodity are stolen, not only whether some are, and the Ship window's cargo and the sell table now say why a good is marked ⚠: **(stolen)**, **(3 stolen)**, **(illegal somewhere)**.
- A ship's modules keep their ammunition from the last Loadout.

### Added: Target in Combat
- **Combat → Session** shows the locked target: ship, pilot, combat rank, squadron, faction, power, legal status, bounty, shield, hull and the subsystem aimed at, as far as the game has scanned it.

### Changed: interdictions
- Counted one way everywhere (Combat, Outlaw, Career): **Incoming interdiction**, interdicted and escaped, and **Performed interdiction**, interdicted and escaped for players and for NPCs. Submitting to an interdiction is no longer counted: it is a manoeuvre. An NPC submitting to yours counts as interdicted.

### Added: Career → Crime
- A **Crime** page under Career: notoriety, bounties received, fines, **people killed on foot** and **murders recorded**; then what the journals record (murders on foot and in a ship, wanted people killed on foot for a bounty); then Frontier's crime figures (citizens, guards and Omnipol killed, items, goods, data and samples stolen, profiles cloned, malware, sabotage, settlements shut down, turrets) and smuggling figures; then **Crimes recorded in a ship** and **Crimes recorded on foot**, moved here from Ship combat and Ground & SRV.
- Frontier's "murders" count every person killed on foot, wanted or not, in anarchy or unseen, so they are shown as people killed. A murder is a crime the game recorded (CommitCrime); a wanted person killed is a bounty kill.

### Added: a role for each suit loadout
- On foot, each suit loadout keeps its own role, set with the Role switch while wearing it. Until then a loadout starts from its suit: Exobiology in an Artemis suit, Combat in a Dominator; a Maverick or the flight suit starts from what you came from, else On foot. Changing loadout on foot changes the role.

### Added: combat zone kills
- **Combat → Recent kills** lists combat zone kills under the bounty kills: time, bond, the side that paid it and the side that lost. Powerplay conflict zones show power against power. Only bonds, and no bounty kills, still fill the tab.
- The Surface panel's Combat mode, on foot or in the SRV, lists that outing's combat zone kills the same way.
- A rival power's ship destroyed outside a conflict zone writes no kill to the journal, only merits, so it is not listed.
- **Combat → Session** ends with **On foot this session** when there was on-foot combat: kills, bounties, bonds, deaths, crimes and kills by type, readable from the ship.

### Added: Undiscovered in Exploration
- **Exploration** shows **Discovery: Undiscovered** when the arrival star's scan says the system was not discovered. Nothing is shown otherwise, or before that scan.
- A system scanned only by another of your commanders no longer counts its bodies as undiscovered for this one: its discovery state is not known here.

### Changed: Ranks in columns, with progress
- **Commander → Ranks** and **Career → Ranks** are a table: the rank, then the progress in it (**Explorer · Elite II · 13%**). A top rank shows **----** for its progress.
- Progress showed nothing once Frontier's ranks came in: Frontier's profile has ranks but no progress. Each rank now takes the journal's progress when the journal has the same rank, and shows none when the two disagree.
- A **Promotion** moves the rank at once; its progress shows again with the next login's progress.

### Changed: EDCMDR Competition
- **Options → ED Commanders → Sharing**: the switch that was **Take part in my squadron's events** is now **EDCMDR Competition**, required for EDCMDR Contests and Squad Goals; its help says what each is. Same setting (`SquadEvents`), still on unless switched off. With it off, Squad Goals reads **EDCMDR Competition is off**. The wording comes from EDCMDR-core, pinned to its new release.
- The ED Commanders guide has a section on EDCMDR Contests.

### Fixed: Exploration under Panels
- A body's biology panel took in the next body's row, and the last one every body after it, so the biology seemed to belong to the body below it. It now holds only its own indented lines, under its body; the Surface panel's biology too. A heading can be marked nested (`R.hdr(..., nested=True)`), and the wire carries `nested` on its `sub` row.

## Released in 20261225

### Added: new codex entries marked on the body
- In the Exploration window (and the Surface panel's biology, and EDAM), a ✦ after a body's markers says it has something new to your codex: a genus the game has revealed by mapping that your codex lacks for the region, or a species first logged in your codex on that body. A predicted genus never marks a body.
- A species first logged on a body is tagged "✦ new in codex" on its line, and stays so after sampling: the game adds it to the codex at the first sample, which used to clear the tag at once.
- The codex now keeps the system and body each entry was first logged on (bodies database schema 3). Entries logged before this release have no place, so a species sampled before it is not marked.

### Fixed: cargo capacity after swapping to a ship without cargo racks
- Swapping from a ship with a hold (a Panther Clipper, 1024 t) to one without (a Caspian Explorer, 0 t) left the strip and the Ship window showing the first ship's capacity, live and after a restart: a Loadout's "CargoCapacity": 0 was taken for no figure at all. A ship with no cargo racks is now 0 t, and the strip shows no cargo for it.

### Added: Force Update in Options → Updates
- **Force Update…** sits in Options → Updates, between Check now and Put back the previous copy, in the desktop window and the terminal, and opens the same dialog as Help → Force Update…: the latest release installed in place whatever its version, so a release made again the same day can be picked up.

### Changed: the header strip on two rows
- The strip of facts under the band is on two rows: Vessel, Location and Mode over Fuel, Hull and Cargo, so the vessel and the location have the width to be read whole on a tablet or a narrow window. On foot the second row stays, empty, so the sections do not move.
- **EDCARS HEADER** in Options → Interface (and the terminal's settings), `[UI] Header`, puts it back on one row: "two" or "one". It changes as it is chosen.

### Added: rings in the Exploration window
- Each planet's rings are listed indented under it, as its biology is, by letter ("A Ring"), with their class — Metallic, Metal-Rich, Icy or Rocky — from the planet's own scan, so a ring's class is known from the FSS before flying to it. A ring already mapped shows its class where it showed "?", and a ring not yet mapped is listed too.
- A mapped ring's hotspots, from Ring Hotspots, are on one line beneath it, most first: "Tritium ×2 · Bromellite ×1".
- The summary line counts the system's rings and how many are icy, and so does the overlay's `system_exploration` panel.
- Gas giants with water- or ammonia-based life, helium gas giants and water giants have their own abbreviations — GGw, GGa, GGHe, GGHeR, WG — instead of the first five letters of their name ("Gas g").

### Changed: one name for each ring class
- Ring classes are Metallic, Metal-Rich, Icy and Rocky everywhere: the Exploration window, Ring Hotspots, the hotspot table's choices, the survey sheet, the Mining window and its callouts. Ring Hotspots wrote "Metal Rich" and Mining "Metal-rich"; hotspots already saved are renamed, mining yields saved under "Metal-rich" are added to Metal-Rich's, and "Metal Rich" read back from the survey sheet becomes Metal-Rich. An EDLD before this one leaves a sheet row's Metal-Rich ring type blank rather than guessing it.

### Added: rename a profile
- File → Profiles (and Profiles in the terminal's palette) renames the profile picked: its table in config.toml, in place, and its paired devices' directory, so EDAM stays paired. Renaming the running profile restarts EDLD and finishes the rename as it starts.
- Deleting a profile also removes its paired devices' directory.

### Fixed: profile names with spaces
- A profile named with a space, such as "Merrick Calbruin", was written to config.toml as an unquoted table, which made the file unreadable. Names that need it are now quoted, here and wherever EDLD writes settings.
- Spaces and case no longer tell two profile names apart: "Merrick Calbruin", "MerrickCalbruin" and "merrick calbruin" are one profile, only one can be created, and -p, [Profiles] Last and the commander's name find it however it is written. Its paired devices are kept under its name without spaces.
- An empty global section, such as a bare `[Colonisation]`, was listed in File → Profiles as a profile. Every section EDLD reads settings from is now known as global.

### Fixed: exobiology samples count to 3, not 4
- The Surface panel, the status line and the overlay's EXOBIOLOGY panel counted the game's Analyse, reported a few seconds after the third sample, as a fourth: "4 of 3". Samples are now counted from Log and Sample alone; Analyse marks them complete. Spacing is no longer shown once the third is taken. A species whose sampling began before EDLD was running shows "? of 3" until it completes.

### Fixed: the header names the vehicle, the Nomad included
- The header strip and the Command panel's title read what the commander is in from one place (core/vessel.py): "Nomad", "Scarab", "Scorpion", "Rhino" rather than "SRV" or "SRV Rhino", the suit with its loadout, the fighter by type ("Taipan"). A vehicle EDLD does not know yet keeps the game's own name.
- The Nomad launches with LaunchVessel, which EDLD did not read: it stayed in the ship, then read "SRV" after walking back to the Nomad. Launch and dock events now name each vehicle and its ID, so Embark, which carries only the ID, names it too. The Surface panel, ship roles, conflict zones, push notifications and the hull bootstrap take the Nomad's events as the SRVs'.
- The Cargo window's second hold is headed by the vehicle's name.

### Changed: carrier routes are the carrier's own
- The Navigation window's Carrier tab is now **Fleet Carrier**, beside a **Squadron Carrier** tab shown once the game has shown EDLD the squadron carrier's management screen. A carrier plot no longer becomes the Route tab's route: each carrier keeps its own in `navigation.carriers.json`, shown on its tab with the carrier's place on it and its next jump, with Copy Next and Clear Route, until cleared, replaced, or the carrier arrives at its end. A carrier route stored on the Route tab by an earlier version is dropped from it.
- The squadron carrier's plot uses its own capacity.

### Added: plot to a carrier
- The Route tab has a button for each place a carrier is or is going: Plot to Carrier, …'s jump while a jump is scheduled, …'s route end, and the same for the squadron carrier. Each tries Spansh's exact route, the exact route with neutron and white-dwarf boosts, and the neutron router at once, and keeps the one with the fewest jumps. The Route tab says it is calculating meanwhile, then which won and what the others came to. On EDAM, the Route panel's buttons.

### Added: likely undiscovered systems on a route
- Route systems Spansh holds no body scans for are marked ✧ undiscovered on the Route tab and EDAM: no one has uploaded a discovery. A system discovered but never uploaded is marked too. Looked up once per system, in the background; `[Navigation] MarkUndiscovered` (Options → Routes) turns it off.

### Added: furthest from and closest to Sol
- Career's Summary and Explore show **Furthest from Sol** and **Closest to Sol**, from every journal. Between systems it is the star's distance from Sol; inside Sol, the distance from the Sun itself, so a close pass reads in light seconds, kilometres or metres. Closest counts only a point survived and followed by a dock or touchdown in the same system and session, with no ship lost within five minutes, as on the EDCMDR board. With EDCMDR-core 20261225 or later both are sent with the statistics, for the EDCMDR leaderboards.

### Changed: Session is Statistics, with Career back
- The Session window is now **Statistics**: a Session tab, and a Career tab whose pages are the lifetime figures from every journal: Summary, Ship combat, Ground & SRV, Mining, Explore & Exobio, Trade & Credits, Missions & On foot and PowerPlay. On EDAM, the same.

### Added: Career in detail
- **Summary**: net worth, time played, Frontier's earnings by activity, ranks, travel and records (highest transaction, best mined sale, most bounty kills in one system, highest exploration payout, first footfalls and species, codex entries).
- **Ship combat**: bounty kills and bounties by system, by ship type with the average bounty, and by victim faction; combat bonds by system and awarding faction; ships and fighters lost, interdictions, ship crimes; Frontier's own figures beside them.
- **Ground & SRV**: bounty kills on foot by type, suit grade and system; deaths on foot by what killed you and where; on-foot crimes; SRV launches, kills from an SRV and SRVs lost. The journal gives an on-foot NPC's suit grade, so that is what is shown; it gives no combat rank. A ship destroyed is not given a pilot rank either: only a scanned pilot has one, so ranks are not reported.
- **Mining**: refined, sold and sold for by material, top 10 systems by volume, ship or Rhino, motherlodes found, limpets launched, and what became of every ton refined: sold, handed to missions, carrier fuel, ejected, lost with the vessel, no longer aboard, aboard now, in a carrier now. Refined tons are followed through the Rhino, the ship's hold (as cargo follows a ship swap) and carriers, so a sale counts as mined only up to the refined tons held: mined tons sold never exceed tons refined, and goods bought elsewhere are trade.
- **Explore & Exobio**: jumps and distance by ship, stars jumped to by class, bodies scanned by class with first discoveries, codex entries; exobiology by species sold, genus analysed and system.
- **Trade & Credits**: trade profit by commodity and by market, the market named from the station docked at; then the earnings and spending ledger.
- **Missions & On foot**: missions by type completed, failed and abandoned; mission factions; search and rescue; settlements approached, items collected on foot, suits equipped; engineering rolls and syntheses.

### Fixed: PowerPlay merits by activity
- Merits were credited to the commonest activity among the last twelve events, where scanning a ship counted as combat and mining was never seen: merits earned by mining read as combat. Each grant now goes to the event written just before it. Merits after a sale go to mining for the share of the sale you refined yourself, and to trade for the rest; merits after refining are mining.
- PowerPlay covers the whole career: every power pledged to, the current one first and the rest by merits, each with its merits, highest rank, dates, merits by activity and top systems.

### Added: EDCARS DISPLAY, List or Panels
- **Options → Interface → EDCARS DISPLAY**, under the console, sets how each window's contents are drawn inside its frame, with any console and theme: **List**, the rows one under another as before, or **Panels**: a line of headline figures as tiles, each heading's rows in a panel of its own, and bars beside table rows showing each row's share. The windows redraw as soon as it is chosen, without a restart; Cancel puts the last one back.
- Two panels sit side by side only where the window declares them a pair because they belong together; any other panel takes the full width, never placed beside another to fill the space. A pair too narrow for two panels is drawn one above the other.
- The Career pages and the ship Combat role declare their tiles, pairs and bars, as the mockups drew them. Every other window gets a panel per heading.
- In the terminal, the same: boxes, tiles, and bars of block characters. Sent to EDAM in the header's `display`, with tiles, pairs and bars in the rows (docs/SERVER.md).

### Added: a Combat role for ships
- Ships have a **Combat** role beside Mining, Exploration and Trade, guessed for an armed ship with no mining tools or surface scanner. Its window has **Session** (kills and rate, kills in the last 15 minutes, bounties earned and redeemed, combat bonds, average time between kills, largest bounty, ships and fighters lost, interdictions, kills by ship type, victim faction and system, crimes) and **Recent kills**. On EDAM, the same.
- Combat on foot and in an SRV keep their own figures: the Surface panel's Combat mode adds this session's kills on foot by type and suit grade, or in the SRV by target.

### Added: commander profiles
- **File → Profiles…** (terminal: **Profiles** in the `Ctrl+P` palette) lists the profiles in config.toml with the one running marked, makes new ones (empty, a copy of the one picked, or a copy of the global settings), deletes any but the one running, and switches: EDLD remembers the choice in `[Profiles] Last` and restarts in it. EDLD starts in `-p`, else the last profile switched to, else the commander's own, else the global settings.

---

## Released in 20261224

### Fixed: stuck on an old journal
- EDLD could watch an old journal instead of the game's newest, showing a ship and system from long ago and never updating until a restart, which only refreshed what Frontier's servers send (Assets). It picked the newest journal by its name, and two kinds of name sort after every current one: the game's old style (`Journal.210518183015.01.log`, before 2021), and beta builds' `JournalBeta.*` and `JournalAlpha.*`. It now picks by the time in the name, in every style the game has used: `Journal.210518183015.01.log`, `Journal.20220315T145101.01.log` (Odyssey before Update 11, previously skipped) and `Journal.2022-03-15T145101.01.log`. The dossier, the EDSM flight log and the upload catch-up use the same order.
- Legacy journals are no longer read either: a journal whose Fileheader shows a 3.x client (Horizons 3.8) and a time from 29 November 2022 07:00 UTC, when Update 14 split the galaxy, is Legacy play in a separate galaxy. Horizons 3.8 journals from before the split, the same commander and galaxy, are still read, as is Horizons 4.0.
- Beta and alpha journals, from another server, are no longer read at all: not by the live monitor, the journal index (which drops any it already held), history import, the hold, or the dossier. Backups still keep them.

### Added: Force Update, Reset Player Data, and the diagnostic log in Options
- **Help → Force Update…** (terminal: **Force Update** in the `Ctrl+P` palette), or `--force-update`, installs the latest release in place even when it is the version you have, to repair a copy. It is checked like any update, and says why where this copy cannot update itself.
- **File → Reset Player Data…** (terminal: **Reset Player Data** in the palette), or `--reset-player-data`, sets aside what EDLD built from the journals and reads every journal again. Configuration, window layouts, CAPI data, plans, builds, roles, the commodity ledger, and the record of what was sent to EDDN, EDSM, EDAstro, Inara and EDCMDR stay. Moved files go to `reset-backups/` in the data folder. From a menu EDLD asks first, then starts again and resets before opening anything. The body catalog imports every journal again without counting anything twice.
- **Options → General → Diagnostic Log**: Off, Debug or Trace (`[Settings] DebugLog`), the same as starting with `--debug` or `-d`, kept for every start. A flag given at start wins.
- Starting again after a reset works when EDLD runs from source, and one-shot flags (`--reset-player-data`, `--force-update`) are not passed on to the copy that starts.

### Added: hazardous cargo, and black markets for it
- While the hold (ship or SRV) carries hazardous cargo, goods that are stolen or illegal at some market, the Cargo tab ends with **Black markets**: two lines, **Nearest** and **Nearest (Boom)** (controlling faction in Boom), each with distance, station, system, distance from the star, and "no large pad" where it applies. Fleet carriers are left out. Looked up from Spansh on reaching another system; EDAM shows it too.
- Hazardous goods carry ⚠ in the hold, in the warning colour, as stolen goods already did; the Sell Table's Current Cargo tab marks them the same way.
- Whether a good is illegal somewhere comes from everything markets say: a market listing it with `IllegalElsewhere` (Market.json, or CAPI's market), a station's CAPI prohibited list (illegal there), and a sale the journal marks `IllegalGoods`. A market that lists a good as legal elsewhere marks it legal everywhere. The newest word wins, so a replayed sale cannot undo a newer market; carrier markets are not counted. Onionhead Gamma Strain and Harma Silver Sea Rum, legal at Gabriel Enterprise and illegal at most other markets, count; so does Tobacco sold at a black market.
- The commodity ledger (`cargo.commodities.csv`) gains `illegal_somewhere` (`1`, `0`, or blank before any word) and `illegal_seen` (when that word was heard).

### Changed: the Sell Table has six tabs
- **Current Cargo, Mining, Rhining, Commodities, Bartender, Black Market**, in that order, replacing Mineable and All Items. Every list is complete, whether or not you have opened a market that trades it, and a price reads "—" where the quoted market does not buy it.
- **Mining** is everything a ship mines; **Rhining** everything a Rhino mines (the 37 in the Rhino field guide's survey). The old Mineable list missed Rhino yields filed under Metals and Chemicals: Iridium, Lithium, Tantalum, Titanium, Uranium, Copper, Helium and Helium-3.
- **Commodities** is what markets trade, rares included, without salvage and limpets. **Bartender** lists on-foot goods and data with how many you hold and the price a bartender last paid for one. **Black Market** lists salvage no market has been seen trading, goods illegal somewhere, and anything you have sold at a black market, with the price last paid there.
- Every tab opens A to Z. Clicking a heading sorts by it (numbers highest first), again reverses it, and the choice is kept per tab. In the terminal, 1–4 sort by column too.
- The commodity list comes from FDevIDs, through the new `scripts/export_commodities.py` (`data/commodities.py`).

## Released in 20261213

### Fixed: the window kept trying to resize itself
- Two sections asked for more room than a tiled window has: Helm at least 850 px tall, Engineering 1218 px wide, so the window's minimum was 1422×1032. In a smaller tile (1288×725) Qt asked to grow again on every layout pass, which in flight is every second or two. Each section now scrolls when it does not fit, and none sets the window's minimum; the radio bar's status text gives way too. The minimum is now 736×650, set by the header and the rail.
- Lists taller than their frame (MODULES, at that size) were redrawn on every status update at full height and then squeezed to 10–11 px rows, instead of scrolling. A list's rows now keep their height and the list scrolls.
- The header's figures (FUEL 100%, HULL, cargo) and the clock changed width with their digits and moved every field after them. Each now keeps the width of its widest digits.

### Fixed: credits showed an older balance than the game's
- At start the balance came from Status.json, and replaying the journal then set it back to its last LoadGame's figure; Status.json's next change would have corrected it, but a balance that does not change wrote nothing. Wallet and the overlay showed 109,297,244 cr against the game's 112,656,883 (14 Dec: 14.8M earned, 10M donated and 1.5M in crew wages since the 21:59 load).
- Every report of the balance now carries the time it was true, and an older one is ignored: Status.json and the journal by their timestamps, Frontier's profile only when nothing else has reported (`core/balance.py`).

### Changed: Options › Interface holds the look; Appearance is gone
- Interface now reads: the interface a plain launch opens; EDCARS CONSOLE, EDCARS THEME and ALERTS BEHAVIOR, each a heading with its picker on the same row; then the text and rows settings that were on Appearance. The Appearance page is removed, in the terminal's Options too.
- Console and theme pickers name each console's vibe, "ORDER (vibe: Galactic Empire)", and list EDCARS first, then the rest by source and name. The consoles' themes follow Elite Dangerous and the EDLD defaults in the same order. The console descriptions are gone.
- The Manual alignment note is five short lines, shown only while Manual alignment is chosen.
- The Interface note is one line.

### Fixed: squeezed fields on component pages in Options
- A component's page taller than the window squeezed its fields below their height (Survey's Sharing fields drew at 19 px of 26). Those pages now scroll like EDLD's own. Survey's deposit buttons take two rows instead of running past the window's edge.

### Changed: theme and console change without a restart
- Choosing a console in Options › Interface redresses the window at once, in place: the band, rail and frames, their margins and faces, the Helm's buttons, the dialogs it opens and Options itself. Nothing is rebuilt, so every window keeps its page, tab and scroll.
- Choosing a theme redraws every window's rows in it too, not only the chrome, and no longer restarts EDLD on Apply. The terminal's theme does the same.
- Apply keeps the choice; Cancel, or Escape, puts back what the window wore when Options opened.

### Fixed: the terminal closed on opening Options
- Moving from one page of Options to the next closed the terminal window: the Overlay page offered a panel's own Shows choice (the alerts panel's 1 line or 3 lines) as Session, Career or Both, and a saved value the list did not hold stopped the window. The panel's own choices are offered, and every list in the terminal opens on its first choice, or blank, when a saved value is no longer one of them.

### Fixed: "render glyph failed err=84" with a color emoji font in SVG
- Qt cannot draw a font's SVG glyphs, and the emoji fallback alone did not keep it from them: a symbol any other font lacked still reached them. Before the window or the overlay starts, every installed font file with SVG glyphs is hidden from Qt, through a fontconfig file of EDLD's own (in the data folder's `cache/`) that loads the system's configuration and rejects those files. The system's configuration is untouched.

### Fixed: on-foot missions
- An assassination said "Clear the settlement" and counted every kill: it now names its target and where ("Kill Warner Gould at Mia Khalifa's Twin Peaks, …") and counts 0 / 1 until the target's bounty or murder names them, or the game marks it done.
- An item mission said what to get whatever it asked: a delivery now says what to take to whom, a contact pick-up whom to get it from, and a hack, sabotage or power mission what to do there.
- At an anarchy settlement the game logs only kills with a bounty on them. A kill mission against the faction that holds one shows its count with a + (3+ / 10, at least that many) and says so on its line, once you are at one of its settlements.

### Fixed: kills and bounties by faction
- A conflict zone kill was counted against no faction in the combat summary and the Discord kill line: the bond's victim faction is now read. A bounty is valued at its total, every paying faction included, not the first faction's share, and a bounty with no list of rewards (a skimmer's) no longer stops the kill being counted.

### Fixed: Combat out of the ship is not always a conflict zone
- Surface's Combat mode headed every fight CONFLICT ZONE. Outside a known conflict zone it is now COMBAT, with the settlement you are at, "Not a conflict zone", and the kills, bounties and murders since you left the ship; the war shows only at a settlement whose faction is at war.

### Added: the ship's pin
- Step out of the ship, or launch an SRV from it, and the ship is pinned where it touched down, beside the SRV's pin: in Surface, on its map, and on the overlay's compass and map. Dismissed, its pin goes; called back, it is pinned where it lands. **Clear ship pin** clears it by hand.

### Fixed: first footfall offered where the game pays none
- Checked against every footfall in the journals: the game paid no first footfall in a populated system (48 of 48 landings, whatever the scan said), nor on a body mapped before it was ever discovered. Neither is called out, listed as untrodden, marked in Exploration or Exobiology, or counted among your firsts any more.

### Fixed: rolls counted at engineer rank 5
- The Engineering window counted every grade as rolled at rank 5 (G1 one roll, G5 five). A roll moves a grade 1 / (grade + 5 − rank) of the way, so below rank 5 a build took more rolls and materials than shown, and the shopping list's trades fell short. Rolls are now counted at your best rank among the engineers who work that module to the grade, or at the grade's own rank where none is unlocked; checked against the journals' crafts. `data/engineer_mtypes.py` carries which engineers work which module types.

### Fixed: the fleet from Frontier when its ship ids start at 0
- Frontier sends a commander's ships as a list rather than an object when their ids run 0, 1, 2…, and the fleet, the squadron and Inara's fleet reconcile all stopped on it ("'list' object has no attribute 'items'"). Both shapes are read.

### Fixed: the overlay's deposits
- The overlay's compass could fail to read the deposits ("bad parameter or other API misuse") while the window read them at the same moment: the surface database now serves one reader at a time.

### Fixed: Copy waited five seconds on xclip
- xclip and wl-copy leave a process behind to hold the selection, and copying waited for it, then reported a timeout though the copy had worked. It no longer waits.

### Added: six consoles
- DRIFTER, a transport's bridge of olive plate, brass trim and hazard stripes; VECTOR, CIRCUIT and PULSE, black panels outlined in lines of light (blue with square corners and a grid; white-cyan, rounded, with a halo and circuit traces; red with corners cut and chevrons); HUNTER, a machine's red view with scan lines, bracketed readouts and columns of figures; and VISOR, the view through a sealed helmet's red lenses, with a heading tape and segmented gauges. Each has a theme of its own name, usable with any console. In the desktop window, the terminal (the themes) and on EDAM.
- Their faces ship in `fonts/` with their licenses: Saira Stencil One, Orbitron and Share Tech Mono, under the SIL Open Font License 1.1.

### Changed: TODO.md
- `docs/ROADMAP.md` is gone; `TODO.md` holds planned features, open bugs, questions and what has been fixed.

## Released in 20261210

### Added: the Helm lights the toggles and views that are on
- Landing gear down, cargo scoop out, hardpoints deployed, silent running, lights, night vision, flight assist on and the HUD in analysis mode light their buttons (a green wash and a bar along the foot) while they are on; in an SRV its drive assist, handbrake, headlights, night vision, cargo scoop and turret view; and the cockpit panel, map, FSS or Codex in focus. Read from Status.json, so a key pressed in the game shows too. In the window, the terminal and on devices (`on` on each such control).

## Released in 20261209

### Changed: Engineering › Fitting shows only what is fitted when there is no work
- A ship with no target build, or one that already matches it, drops the Target column and the Work left and Materials halves; Slot and Fitted take the space, and the status reads "Build complete" once the target is met. The terminal and devices (EDAM) follow, since they draw the same tab.

### Changed: the EDCMDR-core pin follows its releases
- `scripts/pre_release.sh` moves `requirements.txt`'s EDCMDR-core pin to the newest release tag on GitHub before the release commit, so a core release no longer needs a hand edit here. `EDCMDR_CORE_PIN=YYYYMMDD` holds a given tag; a tag that is not on GitHub still stops the release.

### Added: the Copperhead
- The Copperhead (`mediumsmuggler01`) by name everywhere a ship is shown, and as an EDOMH hull in the Engineering window's builds. EDSY's database, which EDLD ships, already has its slots.
- Its modules and the update's by name, class and rating: Manifest Scan Neutraliser (0E), Scanner Scrambler (0F), Emissions Sink Stabiliser (2F), the size 5 Mk II Cargo Rack (5D) and the FSD Destabiliser Mine Launcher (1I to 3I, fixed). EDOMH's names for the stabiliser and the mine launcher are mapped to the game's.
- Built on EDCMDR-core 20261209, which names the Copperhead for ED Commanders.

### Changed: EDCMDR-core 20261208
- Built on EDCMDR-core 20261208 (was 20261205): Squad Goals refusals are logged with their code and the server's reference, the protocol spec carries all 20 measures and the factions filter, and the leader's form says when a Discord webhook is saved for the squadron.

### Fixed: the squadron carrier reported as the fleet carrier
- On starting, EDLD took the newest carrier statistics in the journals as the fleet carrier's, so a commander who had last looked at the squadron carrier saw it as their fleet carrier, in the Monitoring Active summary among other places. Each type is now read for itself, and a squadron carrier saved as the fleet carrier by an earlier version is moved back.
- The summary lists both carriers, each named for what it is: Fleet Carrier and Squadron Carrier.

### Changed: local builds and releases
- `scripts/build_local.sh` names the binary in `dist/` for the release, `EDLD-<version>-linux` or `EDLD-<version>-windows.exe` (`EDLD-server-<version>-…` with `--server`), after the archive and checksum are made. docs/BUILDING.md says `dist/`, where the script has always put them.
- `scripts/pre_release.sh` refreshes `data/eddb.sqlite` with `eddb2sqlite` (`$EDDB2SQLITE`, else `~/.local/bin/ed/eddb2sqlite`) and rebuilds the sheet files for the new version, steps grel used to run itself.
- `.gitignore` covers more key material and editor files.

## Released in 20261208

### Changed: explanations out of the windows
- Standing explanations are gone from the windows and kept in the docs: the note under the on-foot missions (it ran past the window's width and made it scroll sideways), the materials' Surplus and Value legends, the Grounds tab's two notes, the conflict zone's note on results, the Surface settings' note, the shopping list's note on trades, and the Squad Goals form's introduction. The form's field help is in each field's tooltip.
- Empty states say what is so, not what to do: No ground conflict zone, No SRV parked, No species being sampled, No station market open, None known. The squadron carrier's stale figures, the open-goals source and not taking part in squadron events each take one line; the Squad Goals beta notice is one line.
- EDCARS.md has an Objectives section with how on-foot kills are counted, where community goals come from and how a squadron carrier's figures are refreshed.

### Fixed: on-foot item missions asked for kills
- An on-foot salvage or sample mission showed 0 / 1 in KILLS and "Kill 1 people", from the item count it asks for, and that count went into the kills total. Its KILLS cell is now blank, its line says what to get ("Get 1 Vehicle Schematic"), and the total counts only kill missions.

---

## Released in 20261207

### Changed: the role follows you out of the ship
- Out of the ship the Role slot now follows you for the whole outing, from leaving the ship to boarding it again. Getting into an SRV or stepping out on foot takes, first to apply: the mode it already had this outing or one picked by hand; the role you gave that SRV type or on foot; what you came from (the ship's role into the SRV, Exploration & Exobiology giving Exobiology and Mining giving Mining; the SRV's mode on stepping out, Vehicle giving On foot); then its default. Boarding the ship gives the ship's role again, and a taxi or dropship drop-off starts afresh.
- Surface's **Settings…** has **Automatic** for each SRV type and on foot, leaving it to the carry. Saved roles that differ from the old defaults are kept as set; the rest become Automatic.
- Fighting out of the ship switches to Combat: in a ground conflict zone, on taking harm the cold or heat cannot explain, the suit's shield dropping, drawing a weapon, using the SRV's turret, or a kill. It hands back after two quiet minutes outside a conflict zone. A mode picked by hand during a fight holds until it ends.
- The Role slot and Surface say why: carried in from the ship, for this outing, while fighting, or for this conflict zone.

### Changed: untrodden ground is called out as soon as it is known
- A landable body no one has set foot on is called out when a scan first shows it, on arrival, from the FSS or on mapping, not only on touching down. Each body is said once.
- The alerts panel lists the system's untrodden worlds until each is set foot on or you leave the system.

### Added: an alerts panel on the overlay
- `alerts`, a HUD panel: callouts raised as alerts until they fade, and lasting notices, leaving out what the game's own HUD shows (shields, hull, fuel). One line or three, set under Shows. With more waiting, it steps through them while the pointer rests on it, without a scrollbar.

### Fixed: "$Lightassaultsuitai Class1 Name;" in the combat callout and summary
- The game can leave an on-foot target's name unresolved in a Bounty (`$LightAssaultSuitAI_Class1_Name;`), and the callout and the Discord summary showed it as it came. On-foot targets are now named from their type and grade: Scout G1, Commando G3, Striker, Sharpshooter, Researcher, Technician, Administrator, Pilot.

### Removed: macOS
- EDLD is no longer built or supported on macOS, where the game does not run. Releases carry Linux and Windows binaries only (EDLD and EDLD-server), the release no longer waits on a macOS build, and the macOS code is gone: the app bundle, its signing and notarisation, the macOS data folder (`~/Library/Application Support/EDLD`), the clipboard through pbcopy and updating an app in place. A macOS copy already installed keeps running but is offered no further updates.

### Fixed: font warnings and fallbacks on Linux
- The Linux binary carried its own copy of fontconfig, freetype and expat. Where the system's fontconfig is newer (Arch, openSUSE Tumbleweed and other rolling distributions), the bundled copy could not read the system's font configuration: every launch printed dozens of "Fontconfig warning: … invalid constant used" lines, and the rules choosing the monospace, sans-serif and emoji fallbacks were skipped. EDLD now uses the system's own copies of the three, which always match its configuration.
- The release build fails if any of the three is bundled again.

### Fixed: the Linux binary needed a very new glibc
- The Linux release was built on GitHub's newest Ubuntu image, so it needed glibc 2.43 and would not start on Ubuntu 24.04, Debian 13, Linux Mint or Pop!_OS ("version `GLIBC_2.42' not found"). It is now built on Ubuntu 22.04 and runs on any Linux with glibc 2.35 or later.
- The release build fails if anything in the Linux binary needs a newer glibc than 2.35.

### Fixed: on-foot kills for "faction members" missions
- An on-foot massacre asking for faction members counted only kills of soldiers and guards, so killing technicians and other workers at a settlement showed 0 until the mission was done. It now counts anyone of the target faction; a mission asking for guards still counts only guards, and one asking for citizens only citizens.
- Only a bounty kill counts: it is the one record that names the victim's faction and what they were (citizen or guard), as the mission asks. Murders at the target faction's own settlement do not count in the game (twenty of them left a citizens massacre at 0 / 12), and the journal names neither who the victim was nor their faction, so they show apart on the mission's line, as murders at their settlements not confirmed.
- The note under the missions says how kills are counted; a mission shows READY when the game says it is done.

### Changed: no surface map in the ship after boarding
- Boarding the ship from the SRV or on foot turns off the overlay's map in the ship, which otherwise showed while low over ground already mapped. It comes back on the next time out of the ship, or at another body.

### Added: Squad Goals measures for every activity
- The Measure list is grouped by activity and has 20 measures. New: kills (for bounties and bonds), missions completed, credits from missions, kills for completed massacre missions, credits donated, tons delivered for missions, trade profit, exploration data sold, bodies mapped, organic data sold, species analysed, Powerplay merits, search and rescue rewards, and search and rescue items handed in. Bounties and bonds still count as earned.
- Each measure shows only the filter that applies to it: commodities for cargo measures, factions for combat and mission measures (the faction paying the bounty or bond, or giving the mission), or one power for merits.
- Counts show in their own unit in standings and on the form ("1,204 kills", "420 merits").
- Requires the ED Commanders server from this release.

### Fixed: Squad Goals event form
- Reward tiers can be entered in any order and show highest first; the help says to enter the top tier first.
- The tiers and shares tables grow with their rows instead of showing two or three behind a scroll bar, and the Add row and Remove row buttons stay clear below the last row. Add row opens the new row for typing.
- An event with a station shows it ("Station: Hutton Orbital") in the Events tab and the terminal, as the Discord posts now do. Needs the ED Commanders server from this release, which also names the station of an event saved before.
- The commodity filter shows only for measures it applies to (tons refined, tons sold, credits from sales, tons delivered to construction), and nothing is sent for it otherwise.
- A failed commodity check on Save now says so on the form instead of leaving it at "Saving…".

### Added: ED Commanders failures in EDLD's log
- With logging on, refusals from ED Commanders (Squad Goals saves and other leader actions, invitation codes, journal syncs) go to EDLD's log with their code, HTTP status, message and the server's reference. A server failure shows its reference on the form as well, to match against the server's fault log.
- Requires edcmdr-core from this release.

### Fixed: on-foot massacre missions went missing

An on-foot massacre (Take out … personnel) was filed as a ship massacre by its
name, so the Missions tab left it to the massacre stack, and the stack, which
is for ship kills, never showed it. It now shows with the other on-foot
missions.

### Added: on-foot missions show what they ask and how far along they are

Each on-foot mission on the Missions tab now has a KILLS column and a line
under it saying what it asks and where: "Kill 6 Citizens of Broke Gear Gang
at its settlements", or "Clear out Broke Gear Gang at Welleweerd Botanical
Enterprise". Kills count the target faction's people of the asked-for type
from when the mission was taken, and are rebuilt from the journals at login.
The journal writes a kill only for a target with a bounty on them, so the
count can run short of what the game counts; the mission turns READY, with
where to hand it in, when the game says it is done. With more than one, a
Totals row adds up the kills asked for and the rewards.

---

## Released in 20261205

### Added: ED Commanders Armory

Options → ED Commanders has a new section, **Suits, weapons and loadouts**,
off until you switch it on. It publishes your suits, weapons and suit loadouts,
with their classes and mods, to the new Armory tab of your edcmdr.com page.
From EDCMDR-core 20261205.


## Released in 20261204

### Added: updating in place

A new release no longer means a trip to the releases page. When one is out,
the binary offers it with its release notes: Update and restart downloads it,
checks the signature on the release's checksum manifest against the release
keys EDLD carries and the archive against the manifest, puts it in place of
the running copy and starts it again; nothing is replaced unless both checks
pass. Later asks again next time, Skip this version waits for a newer one,
and the notice bar keeps an Install now link.

On Linux the binary is replaced in place, on Windows the running EDLD.exe is
moved aside, and on macOS the app is swapped whole. The previous copy is kept
as .old until the start after next: Options → Updates → Put back the previous
copy, or --rollback, restores it. --update installs the latest release from
the command line, for servers and scripts. A copy that cannot replace itself
(run from source, from a folder it cannot write, or on macOS straight from
Downloads) says why and links to the release as before. Options → Updates
turns the offer off.

### Added: export to EDSY, Coriolis and Inara

Export… on Fitting sends the ship as it is fitted, or the build planned for
it, to EDSY or Coriolis, opened in the browser, or copies it as SLEF to paste
into Inara. Engineering comes along: blueprint, grade, experimental and, for
a fitted ship, the rolled values. EDSY links of that kind (#/I=…) can be
imported as well.

### Changed: Consumables moved to the Fleet window

Medkits, energy cells, grenades and E-Breaches are never part of an
engineering plan, so they left Materials for a Consumables tab in the Fleet
window, after Armory: what is in the ship locker, what is in the backpack and
the total, by kind, so it is plain what to restock at Pioneer Supplies. The
locker follows the game's ShipLocker.json, and the backpack its Backpack.json,
as they change.

### Added: technology broker and synthesis plans

The Engineering window gains a Crafting tab. Add… plans a technology broker
unlock, Guardian or human, or any number of syntheses at a grade. Each counts
off when the journal shows it done (matched by the materials it took), or by
pressing it; Undo takes back the last. Their materials count in Required on
the Materials tab, and the tab lists what is short, commodities against what
is in the hold. A synthesis the journal records with other materials than the
table's is learned and used from then on.

### Added: planning without EDOMH or EDSY

- On foot: Add recipe… puts rolls of any class upgrade or mod on a plan, new
  or existing, overall or for one suit or weapon.
- Fitting: Blueprint… sets the blueprint, grade and experimental a slot's
  target takes. A ship with no target gets one from its fitting, so one
  module can be planned without importing a build.

### Added: what on-foot items sell for

The Comp, Items, Cons and Data pages add a Value column: what a bartender
last paid you for one, from your own sales in the journal. Published prices
disagree with what bartenders pay by as much as twenty times, so EDLD shows
only what it has seen.

### Changed: On foot shows one plan at a time

On foot works as Fitting does: a list picks the plan to show, and Delete plan
forgets it. Pinned first, All Plan Materials is the materials of every plan
together, and only those. A plan's materials, and All Plan Materials, are
laid out as the Materials tab's: Have, Required, Short, Surplus and Value, by
kind, with Surplus still what is left beyond everything every plan and
unlock requires.

New plan…, last in the list, makes a plan for any suit or weapon model, owned
or not: the class it is, the class wanted and the mods to add. It is filed
against the one you own of that model, or against the model, and the work
done on any of that model counts off it, so a plan made before buying the
suit or weapon counts from when you do. An EDOMH loadout entry for a model
you own several of, or none, is filed against the model too, rather than
overall.

### Added: on-foot engineering plans

The Engineering window gains an On foot tab, the counterpart of Fitting for
suits and weapons. Import… takes an EDOMH on-foot wishlist or loadout link
(short or long), or EDOMH's text export of a wishlist. A wishlist is one
plan; a loadout is a plan for each suit or weapon in it, filed against the
one you own of that model, or overall when you own several or none, and you
choose which in the import dialog. Each plan lists the rolls still to do of
each recipe, who does them (Pioneer Supplies for class upgrades), and what of
their materials is short.

Class upgrades and mods are counted off as the journal shows them: a suit
or weapon that gains a class or a mod is one roll of that recipe, taken off
the plan filed against it first, then off an overall plan. Work the journals
cannot show, such as rolls done before the import, is marked by pressing the
recipe; Undo takes the last one back. EDAM can import, mark and undo too.

### Added: Unlocks, the engineers still to unlock

A built-in plan, Remaining Unlocks, on its own tab in the Engineering
window: every ship and on-foot engineer not yet unlocked, by the progress
the game sends at login, with each requirement still open: the referral, the
invitation and the hand-in, and how much of a material, good or commodity you
hold against it.

### Added: the Armory

The Fleet window has an Armory tab after Modules: every suit and weapon you
own with its class and mods, the loadouts each is in, and each loadout's
suit and weapons, kept from the journals.

### Changed: Materials says what you need and what you can spare

Each kind of material is a table of Have, Required, Short and Surplus.
Required counts the work left in every ship build planned, every on-foot
plan, and the materials, goods and data that unlocking the remaining
engineers takes, whether or not you have planned work with them. Surplus is
what you hold beyond that, exactly, with no margin kept back: what to trade or
sell is your call.

### Changed: Fleet is Assets on the rail

The section holds the fleet, the armory and engineering, so the rail calls
it Assets. Its windows keep their names; Ctrl+7 still reaches it.

---

## Released in 20261202

### Fixed: "$Tacticalsuit Class1 Name;" in the session summary

The game can send a Dominator suit's name unresolved, as
`$TacticalSuit_Class1_Name;`, and the Discord summaries and Session showed it
as it came. The suit is now named from its internal name, with its grade:
Dominator Suit G3, as the Commander window already names it.

### Changed: the overlay's figures fit, and say what they are

- A row too long for its zone puts its value on a line of its own under its
  label, so the career figures with a session in parentheses no longer run
  off the edge of the dock.
- Career figures on the overlay are a short cut of Career's: Mining and Trade
  drop their credits a ton; Exploration gives jumps and distance jumped on
  rows of their own, planets FSS-scanned / DSS-mapped as one, and gains the
  first footfalls (of all footfalls) and settlements visited; Exobiology's
  "Systems 20 36 planets" is now Systems sampled and Planets sampled.
- With Career (Session: ), the session's rate rides along: tons refined an
  hour, light years jumped.
- The Odyssey panel is gone: none of it was Odyssey's, and its footfalls and
  settlements are under Exploration.
- The current system's panel says what its figures are: Bodies scanned,
  To map, Cartography (as scanned) and All mapped (with every planet mapped).

### Added: HUD panels on the overlay

The overlay's panels were all reporting: who you are, your ship, what the
session has earned, figures for the record and the camera. Nothing on it
helped with the job in hand, so a commander running a massacre stack or a
mining run still looked away to the dashboard for the one number that
mattered. The panels now come in two kinds, listed apart in Options:
Reporting, the panels there were, and HUD, a line or a few on what you are
doing now, each drawn in `auto` only while it has something to say.

The first HUD panels: `massacre`, each target faction's kills made of kills
needed; `mining_missions`, each commodity the mining missions still want with
what the ship holds of it, and no destinations or deadlines; and for the
current system `system_exploration`, bodies scanned, those worth mapping not
yet mapped, and its value, and `system_exobio`, each body with biology left
to sample and, on the body underfoot, the species in hand.

### Changed: EDCARS's rail, and a Role slot that follows what you are doing

- The rail is now **Alerts, Command, Helm, Role, Objectives, Navigation,
  Fleet** and **Session**, with Squad Goals while it applies: eight sections
  where there were ten, `Ctrl+1` to `Ctrl+8`.
- **Role** is what you are doing, with one switch at its top. In a ship it is
  the ship's role — Mining, Exploration & Exobiology or Trade — shown as that
  role's window, and the switch also offers a look at Surface from the ship.
  In an SRV it is Mining, Exobiology, Combat or Vehicle, and on foot
  Exobiology, Combat or On foot, shown as the Surface panel in the matching
  mode. Each SRV type and being on foot keeps the role you give it, as a ship
  does. Its pill says the role, ROLE: MINING. The Surface panel's own Mode
  picker is gone: the Role switch is the one.
- **Exobiology on the surface** shows the body's biology as the Exploration
  window does — the genera known or predicted, what each is worth, what is
  sampled — below the sample in progress.
- **Combat on the surface**, for ground conflict zones: the war (both sides,
  their stakes, days won, your side), this zone (kills, bonds and their rate,
  drops, deaths and what killed you, shield breaks, time), your suit (health,
  oxygen, the weapon in hand, the loadout), supplies carried and used, and
  your Mercenary rank. A kill bond on foot or a drop by dropship starts it and
  turns on-foot to Combat for that outing. Dying and flying back in carries
  on the same zone. The game never records a zone's result, so none is shown.
- Conflict zones are recorded, ship and ground — system, place, intensity,
  side, kills, bonds, deaths — for a ship Combat role and EDCMDR later.
- Each ship's role is guessed from its fitting — mining tools or a refinery
  for Mining, a Detailed Surface Scanner and no weapons for Exploration, a
  hold of 100 t or more for Trade — until you set one, and what you set stays
  until you change it.
- **Navigation** has the route and its forms on their own; Exploration is a
  Role view. **Fleet** holds Engineering beside the fleet. **Command**'s Ship
  window shows Stats and Cargo side by side, without Modules: the fitting is
  in Fleet.
- **Session** is the session's totals. The Career window's lifetime tabs are
  no longer drawn; EDLD still records them from your journals, and edcmdr.com
  shows them if you contribute. The carriers' lifetime figures moved to
  Fleet, as **Carrier Log**.
- Squad Goals is its own section only: its tab in Objectives is gone.

### Changed: faster starts — history readers carry on from where they stopped

Holdings (vouchers, cartography and exobiology held) and the ring hotspots
read from scans now keep a checkpoint of every journal but the newest, as
the career figures do, and a start reads only what came after it. A changed,
missing or reordered journal, or a change to how the totals are worked out,
starts that reader over; the journal being written is always read again. On
338 journals the history read after launch fell from about 5 s to about 1.3 s.
See [Start-up](docs/STARTUP.md).

With `--debug`, the log shows each step of a start as it is reached and, 45
seconds after the window opens, a summary of every history read made in the
first two minutes and what it cost.

### Fixed: the career figures read every journal at every start

The career checkpoint was spoiled by a PowerPlay login in the newest
journal, so every start read the whole history again. It now carries on as
intended.

### Fixed: a fighter with no variant was looked up again at every loadout

A fighter whose name has no variant (a GU-97 on its standard loadout) sent
EDLD through the journals at every Loadout, clearing and reloading the crew
each time. It is looked up once per ship.

### Changed: Command — module health back, Crew / SLF under Info

Command is three columns: Commander; Ship (the vessel's name over Stats)
above Cargo; and **Modules**, the full height of the third, giving each
module's health, damaged first, with its engineering under it, which had been
left out of Command. Hull, shields and fuel are no longer repeated in the
Commander window's Info: Stats has them, hull to a tenth below full and
coloured, and fuel's share of the tank with how long it lasts at the current
burn. Stats reads Condition, Fuel, Mass, then Jump range. Crew / SLF is a
section at the foot of Info rather than a frame of its own. The terminal
window and EDAM lay it out the same way.

### Fixed: the fighter named after the SRV

A restocked SRV was taken for the ship-launched fighter, so Crew / SLF could
name it "SRV Scarab". SRV restocks are now left out, a fighter launch whose
type the game writes under an empty key is read, and a fighter name already
taken from an SRV is cleared at start-up.

### Fixed: blank emoji and "render glyph failed" warnings

On Linux, when fontconfig offers an OpenType-SVG color font (one whose emoji
are SVG documents), Qt cannot draw its glyphs: each emoji came out blank and
the log filled with `render glyph failed err=84` (or `err=9e`). The desktop
window now points its emoji at the installed color fonts Qt can draw (Noto
Color Emoji first) and leaves SVG ones out. With no such font installed it
logs a warning naming the SVG font; installing Noto Color Emoji fixes it.
Needs PySide6 6.9 or later.

### Fixed: back in the ship after dying on foot

Rejoining after dying on foot left EDLD showing the suit as the vessel: the
game puts you back in the ship with no Embark, only a Location without
OnFoot, which now counts.

### Added: a Trade window

The Role slot's Trade view, for a trading ship or picked by hand. **Hold** is
the manifest, priced. **This Market** is the market you last opened against the
galactic average: what it pays over the average, with its demand, and what it
sells under it, with its stock — carrier markets left out. **Session** is this
session's trade profit by commodity. **Hauling** adds up what every
construction site still needs, with what is in the hold and what this market
sells each for, and lists the community goals you have signed up for. The
market's buy price, stock and demand are now kept from Market.json and CAPI
for it.

### Changed: EDCARS in the terminal

`--dasht` draws EDCARS: the rail of sections down the left, the strip of facts
under the header, and the shown section's windows in the desktop's columns.
`Ctrl+1` to `Ctrl+8` move between sections, and `F1` to `F8` for terminals
that do not pass Ctrl with a digit. Ctrl+U opens Squad Goals as a section.

### Removed: the Dashboard layout

EDCARS is the only layout. `--dashg`, `--gui`, `--mode gui` and a saved
`Interface = "gui"` open EDCARS, and the **EDLD Dashboard** shortcut is
removed the next time the shortcuts are made. The window slots
(`windows.json`, Options → Interface → Dashboard windows,
`example.layout.json`) and the Helm strip along the Dashboard's foot
(`[UI] HelmPanel`) went with it.

### Fixed: minimum distance between exobiology samples

The Exobiology window's in-progress line gave 100 m for six genera whatever
their real distance: Bacterium (500 m), Fonticulua (500 m), Cactoida and
Fungoida (300 m), Aleoida and Frutexa (150 m). The game's species keys spell
those genera differently from their names (Bacterial, Fonticulus, Cactoid,
Fungoids, Aleoids, Shrubs), and the lookup went by the names. It now reads
either.

### Added: the Surface panel, live on a body (experimental)

- A new **Surface** panel, shown in EDCARS's Role slot while you are out of
  the ship, on the desktop, in the terminal and on EDAM: what is round you on
  a body, from Status.json, with a map beside it.
- It works in a **mode** for what you are in. Mining in the Rhino, Exobiology
  in the Nomad, Vehicle in the Scarab, the Scorpion and the ship, On foot on
  foot — each changeable in **Settings…**. A mode picked by hand, with the
  Role slot's switch, holds until you next get in or out of something, then
  the default takes over again.
- **Bring up Surface** for each SRV and for stepping out on foot, in the same
  settings: EDCARS turns to the Role slot, showing Surface, as the SRV leaves
  the ship or you step out. Back aboard the ship it returns to Command or
  Helm, as you choose — only if you are still on the Role slot; anywhere else
  is left as you chose it. All off by default.

### Added: a guide to any surface deposit, from orbit down (experimental)

- In Mining and Vehicle modes the Surface panel lists the body's recorded
  deposits nearest first, with distance, bearing and which way to turn.
- Choose a deposit as the **guide target** from its row or with **Guide
  nearest**; **Next target** steps through the body's deposits and **Clear
  guide** lets it go. Before there is a position the guide names the body to
  fly to; from orbital cruise down it gives distance, bearing, the turn from
  your heading and your altitude.
- The overlay's `survey_compass` panel leads with the guide target and now
  shows in the ship and on foot as well as in the SRV, wherever the game
  gives a latitude.

### Added: the way back to the SRV (experimental)

- Step out of an SRV and EDLD pins where you left it. On foot the Surface
  panel gives its distance, bearing and which way to turn, the map draws it
  with a line from you, and the overlay's `survey_compass` panel leads with
  it; the `survey_map` overlay panel shows on foot while there is a pin.
- The pin goes when you get back in the SRV, board a ship, die or leave the
  body, or with **Clear SRV pin**.

### Added: exobiology sample spacing (experimental)

- In Exobiology mode the Surface panel follows the species being sampled:
  samples taken, its genus's clonal distance, and how far you are from the
  nearest sample already taken — clear, or too close. The map rings each
  sample at that distance, and a new overlay panel, `sample_guide`, carries
  the same.

### Added: tracing a deposit's edge and planning its rigs (experimental)

- **Trace border** in Mining mode: drive once round a deposit in the SRV
  and the lap closes itself back at the start (or **Finish lap**). The outline
  gives the area and room for a number of rigs, planned 80 m apart on a
  hexagonal grid fitted to the shape; that number fills the deposit's **Rigs**
  when it has none.
- The guide walks you from rig to rig in the shortest order. Standing still
  for three seconds within 15 m of the spot counts as the rig placed and moves
  the guide on; **Next rig** skips one and **Rig placed** records one by hand.
- **Spacing** to the nearest rig already down — clear, tight or too close —
  on the Surface panel and in a new overlay panel, `rig_guide`.

### Added: a map of the ground driven, on every interface (experimental)

- The Surface panel has a map beside the rest of it, north up: the ground painted
  within 2 km of the SRV as you drive, kept per body and carried on when you
  come back; the body's deposits; the guide target with a line to it; the lap,
  the planned rigs and a 76–80 m band round each rig down; and in the ship a
  2 km circle for what an SRV put down there would scan.
- Zoomed all the way out the map fits the site you are at — the ground
  driven, nearby deposits, rigs and sweep circles — rather than a fixed width;
  zooming in centres on you, down to 300 m across. Zoom with the mouse wheel
  over the map, or click it and press + or − (number row or keypad), on the
  desktop and in the terminal; **Zoom in** and **Zoom out** buttons do the
  same everywhere, EDAM included.
- **Set centre** and **Set border** draw the circles to drive round a spot so
  the scanner's reach overlaps out to where you want to stop.
- Painted means driven within 2 km, not scanned: the game writes nothing to
  say a scan happened.
- Maps are a new kind of row in EDLD's window model, so the desktop, the
  terminal (in braille), the overlay (a new `survey_map` panel, sized by
  `[Overlay] MapSize`) and EDAM all draw the same one.

### Changed: steadier tables on the Surface panel and the Grounds tab

Each column of the Surface panel's deposit table, and of the Grounds table,
holds the width its values can reach, so columns no longer shift as distances
and tons change or a cell fills in. Text (amount, state, what is found) is
aligned left, figures right, and the turn's degrees line up whatever the
arrow. Window tables can now mark a column as left-aligned on every interface,
EDAM included.

### Added: one-stop groups, refill, tons left and what each kind of body holds (experimental)

- **One-stop groups** under the body's deposits on the Surface panel and ringed
  on the map: deposits within 1,250 m of one point with five rigs or more
  between them (four when nothing reaches five), the three richest. Click one
  to guide to it. `[SurfaceSurvey] GroupRadius` sets the radius, 500–2500 m.
- **Refill:** a depleted site shows as *empty* for 14 days, then *may be
  back*, and after 40 days returns to the compass as refilled.
- **Tons:** each ton refined is now logged against its deposit, so the Surface
  panel shows the tons mined this cycle and an estimate of what is left, from the
  rig count and density. Your own completed cycles replace the field figures.
- A new **Grounds** tab in the Mining window, on every interface: each kind of
  body, how many have deposits recorded, and the commodities found on the most
  of them; and tons per rig, the field figures beside your own.

### Changed: depleted sites come back

A site marked depleted now returns to the survey compass 40 days later instead
of never; the shared sheet's depletion dates are read the same way.

## Released in 20261128

### Added: Squad Goals (beta)

**Beta:** Squad Goals is new and still being tested, and is labelled so in
EDLD. Feedback and bug reports are very welcome on the Indevlin Discord
(https://discord.indevlin.com).

Events a squadron's verified leader runs for their squadron on ED Commanders: a
mining push, a bounty week, a trade run or a construction drive, with a prize
pool shared out by place. Members take part just by playing, signed in to
Frontier; only what Frontier's own journal confirms counts.

- A **Squad Goals** button in the EDCARS rail, between Objectives and
  Exploration, and a **Squad Goals** menu (**Ctrl+U**, in the terminal too),
  shown only when you are signed in to Frontier and in a squadron or invited
  to an event. Its **Events** tab shows each event with the squadron's total, the prize pool
  and the standings, your own row highlighted; EDAM gets the same page. Nothing
  about events is on the website.
- **Create event**, a tab for the squadron's verified leader only, in groups
  laid side by side on a wide window: title and
  note, first and last day from calendars (whole UTC days, 00:00:00 to
  23:59:59), the measure, prize pool, reward tiers, shares for the top places
  and for everyone else, a participation floor, and an example payout that
  updates as you type. Optionally one star system (by name or number, checked
  to be real), a station, outpost, settlement or carrier in it chosen from a
  list, and commodities with suggestions as you type and close misses
  understood. Then End now, Finalize results, Cancel event, Make invitation…,
  removing or restoring a member, and the squadron's Discord webhook with
  Save, Forget, Announce now and automatic announcements kept by edcmdr.com.
  Event ids stay out of sight.
- **Options → ED Commanders** keeps **Take part in my squadron's events** (on
  unless switched off) and **Invitation code** with **Use invitation**.
- See docs/EDCMDR.md for the plain-language guide.

### Added: one Frontier sign-in

EDLD verifies your commander with ED Commanders using its own Frontier CAPI
sign-in, by itself, within a minute of signing in: no code to compare and no
second sign-in on edcmdr.com. **Verify with Frontier** opens Frontier's
sign-in if there is none yet, and otherwise takes the commander over from
another computer.

### Changed: Codex portrait

**Screenshot file** has a **Browse…** button that opens the file chooser,
instead of a path to type.

### Fixed: check boxes and date boxes

Check boxes are drawn in the theme, so an unticked one can be seen on a dark
theme, and date boxes have their arrow beside the date and a calendar in the
theme's colors.

### Fixed: Career → Carrier

The Carrier tab shows your own fleet carrier first, where it showed whichever
carrier had last reported, often the squadron carrier. When your journal also
reports a squadron carrier, it gets a second column beside yours: callsign,
type, capacity, tritium, jump range and bank. Frontier's lifetime carrier
travel and service figures are your fleet carrier's, so the squadron column
leaves them blank. Each carrier keeps its own bank deposits and withdrawals,
and the balance comes from whichever of CarrierStats and CarrierFinance is
newer. Net worth and the Credits tab count only your own carrier's bank.

The squadron column shows only while you are still in the squadron the carrier
reported for (a renamed squadron keeps it); leave or change squadrons and it
goes. When the squadron carrier's last report is more than 30 days old, its
column stays but its figures are cleared, under a notice that says how to
refresh them: open its carrier management screen in game, and the new figures
show as soon as the game writes them.

### Changed: ED Commanders, built in

EDLD publishes to ED Commanders itself, through EDCMDR-core (the library the
EDCMDR client uses), instead of running a copy of the client inside it. It
reads your journals once, from EDLD's own journal index, rather than a second
time alongside EDLD.

**Options → ED Commanders** is a page of its own, the same in the desktop
window and the terminal dashboard (where there was no way to set it before):
what to share and each delay, Verify with Frontier, Open my page, Push now,
Status, your Codex portrait, a verified leader's squadron settings, and Forget
on EDCMDR (pressed twice). Sharing saved there applies to every commander EDLD
has a profile for and is shared with the EDCMDR client; a change made in the
client shows up here. Your existing choices carry over.

### Added: Frontier sign-in reminders

A lasting notice a few days before Frontier's sign-in runs out, and once it has
ended, until you connect CAPI again; Clear hides it until the next hourly check.
EDLD now remembers across a restart that the sign-in ended. **Sign-in
reminders** under Frontier CAPI in Options → Services turns it off for good.

### Fixed: Objectives

The TONS column of mining, delivery, collection and smuggling missions lines
up: every row, Totals included, is padded to the same width, so the slashes
sit in one column (`  0 /  36` under `  0 / 159`) instead of each row
zero-padding to its own width. **Mining ore held** gains a **NEEDED** column:
what your mining missions still need of each commodity, delivered tons taken
off, beside what you hold.

### Removed

`vendor/edcmdr-client`, `scripts/sync_edcmdr.py` and `scripts/vendor_edcmdr.sh`.
`scripts/pre_release.sh` now stops a release whose pinned EDCMDR-core tag is
not on GitHub yet. Source runs need `edcmdr-core` (in `requirements.txt`;
`install.sh` installs it).

## Released in 20261126

### Added: carriers on ED Commanders

ED Commanders settings gain a **Carriers** section: your fleet carrier and the
squadron carrier you can manage, with location, docking, services, space and
packs, kept current from your journal. With net worth shared, their bank
balances go too; your page adds your fleet carrier's bank to Frontier's net
worth, and a squadron carrier's bank shows only from the squadron's leader.
Squadrons that never renamed their ranks now show titles (Leader, Senior
Officer, Officer, Agent, Rookie) instead of the game's placeholder.

### Fixed: the committed EDCMDR client was behind

`vendor/edcmdr-client` is the client as of this release. Runs from source had
an older copy, so the squadron refresh through EDLD's Frontier sign-in never
ran there. Its `protocol.lock` is now committed too. Release builds vendor the newest
client tag when they build and were not affected. A test now fails if the
vendored engine lacks what EDLD hooks into, and `scripts/pre_release.sh` vendors
the newest client release before each release so the copy cannot fall behind.

## Released in 20261125

### Changed: a renamed squadron follows on ED Commanders by itself

When ED Commanders asks for a squadron to be confirmed again after a rename in
game, EDLD does it with its own Frontier sign-in (CAPI), so the squadron's new
name and tag appear without anyone pressing Verify.

### Fixed: rows jumped on every refresh with values aligned by hand

With Values set to manual alignment (`ValueFromLeft` or `ValueFromRight`),
each refresh drew a window's new rows with their values at the right edge and
moved them into place a moment later, so the text twitched across the window
several times a second. New rows now take their group's placement before they
are first drawn.

### Changed: uploads catch up on play EDLD did not see

EDDN, EDSM, EDAstro and Inara now get what you played while EDLD was closed.
At startup, before the current journal, EDLD reads the journals since each
upload last sent anything, for the same commander and at most 30 days back,
and each upload sends what it has not sent. Before, only the current journal
was looked at, so a session played without EDLD never reached them.

The first time Inara is switched on, the startup replay sends your commander
as they are now: ranks, credits, statistics, reputation, engineers, ships and
fittings, storage, inventory, suits and location. Older travel, missions and
combat are left out, since another app may have sent them already; from then
on everything goes.

### Fixed: uploads skipped events that shared a second

In the startup replay, an event written in the same second as the one before
it was taken as already sent. The game writes several events in one second
all the time (a session's file header, commander and LoadGame together, a
jump and its scans), so each restart lost some of them for EDDN, EDSM, EDAstro
and Inara. The replay now skips only what the last run had sent.

### Fixed: Inara uploads

EDLD now sends Inara only the events and properties in Inara's API
documentation. A sold ship, or one CAPI no longer lists, is removed from your
Inara fleet with Inara's own event (it was sent under a name Inara does not
know, so sold ships stayed). Stored ships now carry where they are stored, so
Inara shows their locations. The Odyssey ship locker is sent as Inara's
inventory, and a death names who killed you. Multicrew sessions and community
goal joins and rewards, which Inara has no events for, are no longer sent;
community goal progress still is, from the game's community goal updates.

### Added: publishing to ED Commanders

EDLD can publish your commander to [ED Commanders](https://edcmdr.com), the
public commander showcase, as the EDCMDR client does: your dossier, your
squadron's roster and the leaderboards, only the sections you switch on, each
on its own delay. Turn it on in **Options → Services → ED Commanders**; **ED
Commanders settings…** holds the sharing switches and delays, **Verify with
Frontier**, your Codex portrait and **Forget on EDCMDR**. EDLD and the EDCMDR
client share keys and settings, so either can publish a commander and
verification carries over; only one publishes at a time. It is off until you
turn it on, and suppressed on a secondary instance. See
[docs/EDCMDR.md](docs/EDCMDR.md); the privacy policy lists what is sent. A verified squadron leader
gets the Squadron tab in **ED Commanders settings…**: it names the squadron each
commander leads and saves only to that squadron, and it goes away when the journal
shows the commander no longer leads it. "In game" on ED Commanders follows EDLD's own
test: the game running and a session loaded. Release builds now carry the EDCMDR client's latest
release automatically, named in the release notes.

### Changed: simpler download names

Release files drop the processor name: `EDLD-<version>-linux.tar.gz`,
`EDLD-<version>-windows.zip` and `EDLD-<version>-macos.zip`, and
`EDLD-server-<version>-linux.tar.gz` and `EDLD-server-<version>-windows.zip`
for EDLD-server. What is inside each archive is unchanged.

### Added: engineering modifiers in the Modules tab

Under each engineered module, the Modules tab now lists what the engineering
changed, one line per stat with its original and current value and the
change, green where it helps the module and amber where it costs it:
"Optimal mass 1,050 → 1,628 +55.0% ▲". The journal's Loadout carries these
for every module, but EDLD had kept only the blueprint, grade and
experimental effect, so the figures were dropped before any window could
show them. The same lines reach EDAM.

### Added: the Ship window's Stats tab

The Ship window has a third tab, Stats, with the figures the game gives for
the ship and what follows from them exactly: the jump range now, with a full
tank and unladen (the game's own MaxJumpRange), the jumps the fuel in the
tank makes, the main tank and the reservoir, the most one jump burns, the
ship's mass unladen and as it flies, hull, shields, the pips and the rebuy.
The jump range is the drive's formula with the drive's own figures, checked
against the game's MaxJumpRange; the reservoir and pips come from
Status.json. Shield strength, speed and the like are not given by the game,
and are not shown. The same tab reaches EDAM.

### Added: the fleet, a line per ship that opens

The Commander window's Ships tab, EDCARS's Fleet section, lists each ship on
one line, `SPECULATOR [M-SPEC] (Mandalay)` with where it is, the current ship
first. A **+** before the name opens it, **−** closes it, in both interfaces:
the current ship's Stats, and for a stored ship the figures from its last
Loadout — unladen maximum jump, unladen mass, fuel and cargo capacity, hull
and rebuy — then its value and its fitting, each engineered module with its
blueprint under it. A ship not flown since the journals EDLD reads begin has
no fitting to show, and says so. On a paired EDAM device the fleet is a
section of its own, Fleet, beside Commander.

### Fixed: ships stored where you are had no location

StoredShips lists the ships at the station you are docked at without their
system, since it is the station's; EDLD read a system from each ship and so
showed those ships with none. They now show the station and its system, and
a ship being transferred shows as in transit.

## Released in 20261120

### Fixed: a suit listed in the dossier's fleet

Resuming the game on foot, the journal's LoadGame names the commander's suit
as the ship, with the suit loadout's ID as the ShipID. The dossier took it as
a ship: it went into the fleet as "Explorationsuit Class3", became the
current ship beside the one actually flown, and was credited with the time
spent on foot. It went unnoticed because the next visit to a shipyard marked
it sold, and sold ships are not listed, so it only showed between an on-foot
login and the next shipyard; an earlier Artemis suit had come and gone that
way. LoadGame now passes over a suit as it does a surface vehicle, and a
suit kept as a ship in a saved dossier is removed when it is read.

### Added: where ships, suits and weapons were bought

Each ship's service record gives where it was bought or redeemed, and the On
foot page gives the date and place each suit and weapon was bought. The
journal's purchase lines carry no place, so it is where the commander was
docked at the time; a carrier is named, never placed. A dossier kept from
before reads the journals still on disk once to fill in earlier purchases.

## Released in 20261119

### Added: the desktop windows' text face and size, row shading, and manual value alignment

The desktop windows set their text in the system's face at a fixed ten
points, and every row put its label at the window's left edge and its value at
the right, so on a wide screen a figure sat a whole window's width from its
name, with nothing between to lead the eye across. Options → Appearance now
sets the face (`[UI] FontFamily`), a fixed-width face for figures
(`FigureFamily`), and the size from 8 to 20 points (`FontSize`), which
headings, tabs and menus follow. Alternate row shading (`RowStripes`, on by
default) shades every other row, counting afresh under each heading, and
every other row of the tables, which were always shaded and now follow the
setting. Values (`ValuePlacement`) puts them at the right edge as before, or
aligns them by hand: from the labels' left (`ValueFromLeft`) the values start
there, left-aligned, or past the longest label if that is further; from the
right edge (`ValueFromRight`) they end there, right-aligned; with both they
run between the two. Each is pixels, "320", or a share of the window's width,
"25%", each window measured on its own. The right edge is firm: offsets a
window is too narrow for, or below 0, are corrected rather than push the
values past it or scroll it sideways. Options says so as the offsets are
typed, with the range that is safe in every window on screen, and Alerts
says so for as long as a window on screen is being corrected. EDAM and the terminal
dashboard keep their own layout. All of it applies
to the Dashboard and EDCARS alike, and to their dialogs, as soon as Options
closes or config.toml is saved. A console's own lettering, the band, rail and
frame headings, keeps its face and size, since its shapes are drawn to fit
it; the terminal dashboard keeps the terminal's font, and the overlay its own
type settings.

### Fixed: figures in a window's rows did not line up

A row whose value held two figures, a count and its rate ("6  313 ly"), an
amount and its share ("1,234 cr  12.5%"), was one string set against the
window's right edge, as was every lone figure with or without a unit. So the
last character lined up and nothing else did: a count sat further left or
right depending on how long the rate beside it was, "cr" and "ly" pushed their
numbers off the column, and a lone duration sat under the rates. The values
had always been built that way, and only looked ragged once they sat near
their labels, where the eye reads them as a table. A window's figures are now
padded into columns before they are drawn: each number ends where the others
in its column end, each unit starts where the others start, and a row with
fewer figures keeps its first in the first column. Anything that is not a
figure, and the rows of a table, which are padded to their headings already,
are left alone. The desktop window and the terminal dashboard draw it the
same, and the fleet carrier route plotter's waypoints, which ran distance,
fuel used, tank and marks together with no columns at all, now line up too.
EDAM, whose narrower screen never had the problem, is sent its values as
before.

### Changed: Options is regrouped

Two pages were named for the same thing and held different ones: Appearance
held the theme and also which interface opens, EDCARS's alert and console
choices and the Dashboard's Helm panel, while Display held only the
Dashboard's window layout. General mixed the journal folder with how kill
messages are worded and when inactivity alerts fire, and Data held the online
services. Interface now holds everything about which interface opens and how
each is arranged, the window layout included; Appearance holds how it looks;
General holds the journals, with journal backups, which had a page of their
own; a new Combat page holds the kill messages and inactivity alerts; and
Data is renamed Services, with the EDSM flight log's gap filling, also once
a page of its own, at its foot. The column runs in one order in both front
ends, setting up first, then what EDLD tells you, the activities, and the
outside world, where it had been EDLD's pages and then the components'
alphabetically. The settings themselves, their keys and their config.toml
sections are unchanged.

### Fixed: component pages' notes in the terminal's Options were drawn as dashboard text

The notes under a component page's headings and settings, on Routes,
Callouts, Automation, Backups and the rest, were given the dashboard's "dim"
style, which in the terminal is the ordinary text color with no padding, so
they read as loud, unindented lines among Options' own quiet ones. Nothing
was wrong with what they said, so nothing flagged it. They now wear the note
style EDLD's own pages use.

### Fixed: the Objectives window pointed to a page Options never had

With no community goals from CAPI or Inara, the Objectives window said to
connect either under Preferences › Data, but the window is called Options and
the page is now Services. It says Options › Services.

### Fixed: new releases were never announced on Discord

The Discord announcement ran in a workflow of its own, started by GitHub's
release-published event, but GitHub raises no such event for a release
published with the workflow's own token, and the token that would have raised
it was never set. With nothing to start it, the announcement workflow never
ran, and nothing anywhere said so. Had it run, the post would have failed for
most releases all the same: it sent the whole release notes as the embed's
text, past Discord's limit of 4096 characters, and the step reported success
whatever Discord replied. The release job now posts the announcement itself
when it first creates a full release, with the changelog section, or its
headings when the section is too long for Discord, and a link to the release.
A re-run of a tag posts nothing, no `DISCORD_WEBHOOK_URL` secret skips it, and
a post Discord refuses fails the run with Discord's reply.

---

## Released in 20261118

### Added: the mining dashboard shows ring hotspots

The sheet's Dashboard showed surface sites only. A Site Type dropdown beside
the filters now switches the table between Surface and Ring. Ring lists System,
Body, Ring, Type, Commodity, Reserve and Overlap, sorts Reserve by rank, and
highlights Pristine and Major reserves the way High amounts are. A ring holding
two hotspots of one commodity shows "Platinum ×2", and an overlap with another
hotspot names it, "Hotspot: Painite". The System and Commodity lists are drawn
from both tabs, so a filter holds across the switch, and a sort the other table
has no column for falls back to System. Sheet layout v5: ED Dashboard > Upgrade
adds the dropdown to an existing sheet.

---

## Released in 20261117

### Fixed: the Windows binary crashed on every launch from its shortcut

Started from a shortcut or by double-click, the Windows binary has no console,
so Python gives it no standard output at all. Just before the desktop window
opens, EDLD flushed standard output and error to make sure the launch line was
written, and flushing a stream that does not exist raised: every windowed
launch with no console behind it crashed there, before any window appeared.
Until the startup dialog below, the process simply exited without a word,
which is the "does nothing" the binary was reported for. Those flushes now pass over a missing stream, as do the ones
before a restart, the pairing prompt's check for a terminal, and the overlay
renderer's read of its commands, and a test fails the build if any code
outside the console module calls a standard stream bare. A startup crash also
showed two dialogs, EDLD's own with the traceback and then the bootloader's
with only the last line; it now shows the first alone.

### Fixed: a Windows path typed into config.toml stopped EDLD

`JournalFolder = "C:\Users\me\Downloads\EDLOGS"` is how most people write a
Windows path, and TOML reads a backslash inside double quotes as the start of
an escape, so `\U` stopped EDLD with "Invalid hex value" before it opened a
window. A path that happened to contain only valid escapes, such as `\t` or
`\n`, was worse: it parsed, into a folder name holding a tab or a line break,
and EDLD reported a missing journal folder that was spelled correctly in the
file. A double-quoted Windows path is now rewritten into single quotes, where
TOML takes it as typed, before the config is read, and the decode error
explains the quoting when anything else goes wrong.

The same hand-written file had a second fault behind the first. A setting
typed above every table belongs to no section, so `JournalFolder` on a line of
its own was ignored, the journal folder was searched for in the default place,
and a page of "not found" warnings scrolled past. A setting written there is
now moved under the section it belongs to, when only one section has it.
Neither change is written unless the result parses, and each is reported at
startup.

### Fixed: the Windows binary said nothing when run from a command prompt

`EDLD.exe --version`, `--trace` or anything else typed at a command prompt
printed nothing at all. The Windows binary is windowed and borrows the console
of the process that started it, but a one-file build runs as a child of its own
bootloader, and the bootloader is windowed too: the console it asked for did
not exist, so every line went nowhere. The release workflow never saw it, since
it captures output through a pipe or a file, which hands the program a handle
outright and never asks for a console. When the parent is the bootloader, the
console now comes from the bootloader's parent, the prompt the command was
typed at.

### Fixed: a Windows binary that could not start left no trace

Started from its shortcut or by double-click, the binary has no console, so a
reason for stopping printed before the diagnostic log opened went nowhere: no
journal folder, no journal files in it, a config that did not parse, an
exception during startup, or a desktop window that failed to open. The process
exited and nothing else happened — no window, no log, no commander folder —
which on a machine without the game is every launch. Each of these now shows
its message in a dialog when there is no console to print it to, and the
journal folder message names the config file to set `JournalFolder` in. The
terminal shortcuts open a console of their own, which closed the moment EDLD
exited and took the message with it; it now waits for Enter first.

### Fixed: a moved Saved Games folder was not found on Windows

A blank `JournalFolder` is filled in from `Saved Games` under the user's
profile, but Windows lets that folder be moved to another drive, and a moved
one was not looked for, so EDLD stopped with the journal folder error. The
folder is now asked of Windows itself, wherever it lives, before the usual
place is tried.

### Fixed: "Discord webhook missing or invalid" read as the reason EDLD stopped

With no Discord webhook set, which is how EDLD ships, the terminal log printed
"Discord webhook missing or invalid — operating with terminal output only" and
then said nothing while it read the journal history, so the notice looked like
the error that had halted it. Discord is optional: an unset webhook now says
Discord is not set up and its posts are off, a webhook that is set but is not a
Discord webhook URL says so as a warning, and the terminal log says it is
reading the journal history before it does. A pasted URL with spaces or a
line break around it was also refused as invalid; it is trimmed first.

### Fixed: --test sent the startup embed to Discord

`--test` routes Discord posts to the terminal, but the startup embed was posted
to the webhook regardless, the one message a test run is meant to keep out of
the channel. It now prints in the terminal with the rest.

### Fixed: a new release was not marked Latest

The release workflow published 20261116 with the Latest flag, yet GitHub kept
20261115 as the Latest release, and the workflow reported success all the
same, so it took a look at the Releases page to find it. The flag is now set
again once the release is published, and the workflow reads back which
release GitHub calls Latest and fails if it is not the one just published.
Rebuilding an older tag no longer claims Latest either: a release is marked
Latest only when no published release has a later date. A tag push and the
release event it raises no longer run their publish steps at the same time.

---

## Released in 20261116

### Changed: the Helm panel laid out as a helm

The Helm panel drew every button at a fixed width and a tall height with wide
gaps, and set the groups out a fixed number to a row whatever their sizes, so
a twelve-button group and a four-button group took the same space and the
short one left a block of nothing beside it. With the panel's new groups that
meant scrolling on a full desktop window and far more on a phone; nothing
looked wrong in a narrow test because the empty space only shows at width.
The groups themselves read as a list: five identical throttle buttons, next
and previous targets scattered through Targeting with the wingmen among them,
the cockpit's panels mixed in with the maps. On EDAM a label could break
inside a word ("HARDPOINT S"), a button being allowed narrower than its
longest word.

The groups are drawn in lines — in the ship Ship and Throttle; Targeting,
Wing and Fighter orders; Systems and Views; Combat and Power — each line cut
wherever that makes the panel shorter, its groups side by side with the
button columns going where they save the most rows. Buttons are as wide as
the longest label needs, never narrower than its longest word, and in EDCARS
and on EDAM they grow taller, up to twice their height, to fill the section,
so the panel neither scrolls nor leaves the screen half empty. The desktop
window, the terminal and EDAM use the same rule (`core.helm.plan`).

Ship takes in Honk, Next stop, the flight controls, Hardpoints and Silent
running. The throttle, the cockpit's four panels and the pips are upright
bars, as tall as their line: the throttle Reverse then 0% to 100% left to
right; Systems the panels Nav, Comms, Deploy (the role panel) and Ship, as
they sit in the cockpit; Power SYS, ENG, WEP and Reset. A control and its
opposite are one cell, ◀ and ▶ either side of its name, the left half going
back and the right forward — Target, Hostile, Subsystem and Fire group — so
Targeting is the three direct locks over the three cycles, and the wingmen
and nav lock have a Wing group. Views holds the maps, FSS, orbit lines, HUD
mode, Codex and the camera. Fighter orders go two or four to a row, always
in their pairs: Engage at will and Defend, Attack target and Hold fire,
Follow and Hold position, then Request dock.

### Changed: an AUTO lamp in place of the line under the panel

The line under the panel said where it was for, which the group names
already say, and "On its own: auto honk". Honk and Next stop now carry a
small AUTO lamp, green while Options has EDLD do them on its own and red
while not. The line shows only what a press came to, for a few seconds after
it.

### Fixed: a Helm button left lit after it was pressed

A throttle preset could stay lit after another had been pressed, looking
like the throttle's setting when the throttle, moved by hand, said
otherwise. A press brings the game to the front without the window being
told the pointer has left, so a button could keep its hover look. Only the
button just pressed is lit now, for a quarter second, and its hover look is
cleared when the game has the focus. The game writes no throttle position to
Status.json or the journal, so the panel cannot show the throttle's setting.

### Fixed: a Helm press refused as "Status.json not readable"

Every Helm press read Status.json to check the game first, and the game
truncates and rewrites that file several times a second, so a press that
landed mid-write was refused — most often Codex and the panels, which are
pressed while nothing else is happening and so were the ones noticed. The
check never needed the file: a press needs only the game to have the focus.
Presses no longer read Status.json, and where EDLD does read it, a read that
catches it empty or half-written tries again a moment later.

### Changed: the Helm panel follows you

The Helm panel showed the ship's controls wherever the commander was. On foot
or in an SRV its buttons pressed the ship's bindings, which did nothing or
something else, and the controls that do work there — an SRV's headlights,
handbrake and turret, a suit's flashlight, night vision and tools — were not
on it at all, so the panel looked complete while being useless off the ship.
It now shows the controls for where you are: the ship, a ship-launched
fighter you are flying, an SRV (Scarab, Scorpion, Nomad or Rhino, with the
SRV's own bindings) or on foot, and changes as you launch, dock, embark or
disembark, the groups named for it.

The ship gains Hyperspace, Rotation correction, throttle presets (0% to 100%
and Reverse), the Colonisation module, Targeting (target ahead, next and
previous target, hostile and subsystem, highest threat, target's target),
the wing (wingmen and wing nav lock), the fire groups, Fighter orders
(request dock, defend, engage at will, attack target, hold fire, hold
position, follow and the orders panel), the cockpit panels, codex, orbit
lines and camera.
Flying a fighter keeps what a fighter can do, and its orders go to the ship's
crew. The SRV has Drive assist, Handbrake, Headlights, Night vision, Cargo
scoop, Turret view, Recall ship, its target, fire groups, pips and panels. On
foot there are the suit (Flashlight, Night vision, Shields, Medkit, Energy
cell, Recall ship), the tools (Energylink, Profile analyser, Suit tool, Tool
mode), the weapons (Primary, Secondary, Sidearm, Switch, Holster, Reload),
the grenades and the maps.

A control left empty in the game's Controls is one you do not use, and is
left off; one bound only to a controller is grayed with what to add, as
before. Check bindings goes through every context. EDAM is sent only the
current context's controls, named for it, and a press from it meant for
somewhere else — a ship's button tapped as you disembark — is refused and
says why. In the terminal, a change of context waits for the old buttons to
go before mounting the new, whose names they share. Check bindings and the
tooltips named a controller's face buttons by the game's internal names and
its triggers not at all; they read Y, B, X, A, RT and LT now.

### Changed: the massacre stack by target faction

The massacre table was a row for each source faction, with the kills its
missions needed, so it never said whom the kills were against: a stack
against two pirate factions read as one, with a warning line under it. The
table is now MASSACRE TARGET FACTION. Each target faction has a row, with
what its stack needs, the type of target and the system the kills must be
made in under it, then a row for each source faction that gave missions
against it. KILLS is kills made of kills needed: a source faction's own, and
for the target faction its stack's, measured against the tallest source
faction, since every kill of the target counts once for each. MISSIONS is
missions done of missions held and REWARD what they pay; a row turns green
when all its missions are ready. Two target factions are two stacks, with a
Totals row under them. The terminal's summary line gives the kills too, and
EDAM shows the same table with no change of its own.

### Added: massacre kills counted again

Kills were dropped from the stack on 6 November because a count of `Bounty`
events fell behind the game's mission screen, and the missing kills were
taken to leave no trace. Some of them are recorded, just not as bounties. A
kill in a conflict zone pays a combat bond, `FactionKillBond`, not a bounty,
yet a civil-war massacre counts it like any other kill of the faction it
names, so those missions never moved at all. A clean ship of the target
faction counts for the mission but pays no bounty, so killing it writes
`CommitCrime` with `murder` and the victim's name; and a ship destroyed
before your scan of it finishes pays no bounty either, which the journal
shows only as the locked target dropping at no hull. Kills now come from all
four: a `Bounty` or a `FactionKillBond` naming the victim's faction, a murder
of a pilot a full scan found to be of the target faction, and a dropped lock
at no hull with no `Bounty`, bond or murder for that pilot within three
seconds, counted only when one target faction is held for the system, since
its faction was never read. Each goes to the oldest unfinished mission of
each source faction, in the order they were accepted, in the mission's
target system, as the game credits it, and a mission is held one short of
its count until it redirects, which sets it exactly; the next mission of
that faction starts from there.

A redirect also says how many kills the journal missed while its mission was
current, and since every kill counts once for each source faction, those
kills count for every other faction whose mission was current over the same
span. Each redirect is kept as a span of missed kills, from when its mission
became current, or reached its target system, to the redirect; each current
mission is credited the fewest missed kills its own span must hold under
every span kept, the missed count never falling over time, which is a set of
difference constraints solved as a shortest path. A faction that took up its
mission part way through a span gains nothing from it, since the missed kills
may all lie before. A wing mission adds no span once a wing is joined during
it, as a wingmate's kill counts for it alone.

Replayed over the developer's own journals, 189 redirects and 4,765 credited
kills, the kills seen alone came to 3,401, and with what the redirects
recover 4,173, 87.6%; the Bhutatani stack went from 70% to 88%, and the
civil-war missions were exact at every redirect. Over 60 redirects in
another commander's journals it reached 963 of 990. It was ahead of the game
once, by one kill on one mission of the 249, where a bounty seems to have
been paid for a kill the game did not credit. Crediting in any order other
than acceptance read high in both. What it cannot see at all is a stack of
one source faction, which has no other redirects to learn from, and a ship
destroyed before its scan read its faction: the journal shows the lock
dropping and nothing else, and about a third of such kills are of other
factions. Between redirects the count is therefore a floor. It is rebuilt
from the journals at every login, from the oldest active massacre's
acceptance, and each redirect is logged with the kills seen and those known
from other redirects, so a lag can be measured from real play.

### Changed: a brighter EDLD logo

The scope in the logo, the window icon, the Windows and macOS icons and the
Discord avatar was drawn so dark that at small sizes it read as a black
disc. Its green lines and glow are brighter now; the near-black field behind
them is unchanged.

## Released in 20261112

### Added: the Engineering window

Engineering is a window of its own again, with two tabs. Fitting shows one
ship at a time, picked from a list of every ship owned, then the builds
planned for hulls not owned yet, then New (Planned)…, which asks for the hull
from a list and starts one. The window is split into equal halves: each slot
and what is fitted on the left, the target build on the right, a module that
differs in red and engineering still to do in amber. Target… takes the build: an EDSY or Coriolis link, long or short, an
EDOMH link, or SLEF JSON exported by EDSY, Coriolis or EDSX, and refuses a
build for another hull. A planned build is edited the same way and has Apply
to, which makes it the target of an owned ship of its hull, drops the plan and
shows that ship.

Under the slots, in the same two halves, Work left lists what each slot still needs — the module to
buy, or to take out of storage when one of that kind is stored, the grades
still to roll with the rolls each takes, the experimental effect — and
Materials lists each material the work costs against what is held, with
what is short. Shopping list… suggests the trades that cover a shortfall from what
the build does not need, within a trader's column before across one, and the
nearest material trader of each kind. A grade takes as many rolls as its
number, so G1 to G5 is fifteen; a grade rolled part way takes the rest of its
rolls.

Recipes, EDSY links and EDOMH ships are read with tables EDLD ships with,
`data/eddb.sqlite`, made from EDSY's `eddb.js` and refreshed with each
release; nothing is downloaded for them. Every `EngineerCraft` in the journals
is checked against the tables at start-up and as it happens, and where they
disagree the journal's recipe is the one used and the difference is logged
once. The traders come from the journals first: every station docked at that
has a Material Trader, its kind taken from a `MaterialTrade` made there, the
nearest first and marked as traded at. Spansh fills in the rest, but only
stations whose kind it states; a trader's kind is no longer guessed from the
station's economy, which named the wrong kind for some.

Materials is the Ship window's former Engineering tab, moved: the materials
travel with every ship, not the one being flown. In EDCARS the window has the
Engineering section; in the Dashboard layout and the terminal dashboard it is
a large window chosen under Options → Display. EDAM receives it as the
engineering group, with Fitting showing the ship chosen on the desktop.

### Changed: Discord without discord-webhook

EDLD posts to the Discord webhook itself, with Python's own HTTP client, so
discord-webhook and requests are no longer needed, installed or bundled. A
post Discord refuses now says why in the terminal, where before nothing was
printed; a rate limit is waited out once and the post retried.

### Fixed: forum channels

With `ForumChannel` on, no thread name was ever given, so Discord refused
every post to a forum channel's webhook and, since the refusal was not
reported, nothing appeared and nothing said why. The first post now starts a
thread — named `CMDR <name>` with `ThreadCmdrNames` on, otherwise
`ED Live Dashboard` and the date and time — and everything after goes into
it. Turning `ForumChannel` off returns posts to the channel itself.

### Changed: community goals with neither CAPI nor Inara

The Missions tab's Community Goals section now shows when neither Frontier's
CAPI nor Inara has answered, saying that goals not joined come from one of
them, connected under Preferences › Data, and that a goal joined at its
station appears from the journal. Goals already joined are listed above it as
before.

### Removed: funding links

The "Support EDLD Development" strip along the bottom of the desktop window,
its View menu toggle and the same links in Help → About are gone, along with
`.github/FUNDING.yml`.

### Fixed: EDDN fleet carrier bartender messages

The `fcmaterials_capi/1` message, the bartender's orders from a CAPI market
poll of a fleet carrier, was sent after every poll, docked or not: CAPI
answers with the last market docked at, so EDLD uploaded a carrier's orders
from a planet's surface, again at every start, and EDDN flagged each one. It
is now sent only while docked at that carrier, and only when its orders have
changed. A `Location` that says the ship is not docked, as after restarting
the game while landed, now clears the docked station, which only `Undocked`
did before. The message also carried the game version and build from the
journal; a message built from CAPI names the CAPI endpoint instead, so it now
sends `CAPI-Live-market` for both. Messages built from the journal still carry
the journal's values.

### Changed: EDCARS's sections

The rail now runs Alerts, Command, Helm, Objectives, Exploration, Mining,
Fleet, Engineering, Career, then Settings, with `Ctrl+1` to `Ctrl+9` in that
order. EDCARS still opens on Command, and tells EDAM to.

### Added: engineering in the Ship window's Modules

Each engineered module has a line under it with its grade, blueprint and
experimental effect — `G5 Increased Range (Mass Manager)` — set in so the
grade sits under the module's name, past its class and rating. A roll at an
engineer changes the line at once rather than at the next Loadout. EDAM
receives these as a new `note` row and draws them the same way.

### Fixed: material trades were never counted

A `MaterialTrade` names each side's material and amount `Material` and
`Quantity`, where the other material events say `Name` and `Count`; the trade
was read as the latter, so both sides came back empty and were skipped. Every
trade left the Engineering tab showing what was held before it until the
next login's `Materials` snapshot put it right, and since the numbers were
merely stale nothing looked wrong. Materials given as mission rewards, given
to an engineer, and given to research were not counted at all, for the same
lack of any visible failure; all four are counted now.

### Fixed: no materials when the newest journal holds no login

The materials came only from the `Materials` snapshot the game writes at
login, read while replaying the newest journal. A newest journal without one
— the launcher started and closed, a crash before login — left the tab empty
until the next login, and an empty tab reads as nothing held rather than as
nothing read. At start-up the materials are now taken from the newest
snapshot in the earlier journals and every material event after it, as they
stood when the game last closed; checked against the journals, they match
`update_stock.py` to the unit.

## Released in 20261111

### Added: community goals in the Missions tab

The Missions tab now ends with a Community Goals section whenever there is a
goal to show. First come the goals you have signed up for, from the journal's
own CommunityGoal list: those still running, with the time left, then those
that have finished and wait to be handed in, marked in green. Each shows its
station and system, the tier reached of the tiers it has, the number of
contributors and your contribution; once you have handed something in, your
band and the reward it pays. The list is replaced each time the game writes
it, so a goal handed in or left drops out, and a new session starts empty
because the game lists nothing at start-up when you have signed up for
nothing. After those come the goals still running that you have not signed up
for, from Frontier's companion API or, without it, Inara, with what each asks
for. The section is in the desktop window, the terminal dashboard and EDCARS,
and reaches EDAM unchanged.

### Fixed: community goals from Frontier were never read

EDLD has asked Frontier's companion API for `/communitygoals` at every dock,
but looked for the answer under names Frontier does not use — `communityGoals`,
`starsystem`, `contribution` — rather than `activeCommunityGoals`,
`starsystem_name`, `market_name` and `commander_progress`. The list it kept was
always empty, and since nothing showed it, nothing looked missing. It is read
in the documented shape now, and an answer that yields no goals in a shape
other than that is noted in the diagnostic log.

### Fixed: Inara's community goals request

The hourly request for the goals Inara has recorded sent its `eventData` as an
object where Inara's documentation asks for an empty array. Its answer was
kept but shown nowhere, so whether Inara took it was never seen. It sends the
array now, and the Missions tab redraws when an answer arrives.

### Fixed: Options page names cut short in ORDER and REBEL

Opened from EDCARS dressed as ORDER or REBEL, the column of Options pages lost
the first letters of NOTIFICATIONS and SESSION MGMT. The column was a fixed
156 pixels, enough for those names in EDCARS's own dress, but the two consoles
space their letters wider, and the names needed 163 and 169. The column now
widens to its widest page name, and the buttons under the pages move with it.

### Fixed: a newer release could go unannounced

EDLD asked GitHub for the latest release once, on a thread started with the
program, and read the answer once, during start-up, after waiting for it no
more than two seconds. An answer that came later, on a slow connection or
behind a slow name lookup, was dropped, and the next chance was the next
launch. A failed request, refused, rate-limited or unreachable, was swallowed
whole, so the diagnostic log had nothing to say about any of it, and with no
notice either way nothing showed that the check had not happened. A session
left running for days never asked again, so a release published meanwhile
went unseen. The check is its own watcher now: at start-up and every six
hours after, or 15 minutes after a failure, and whenever it learns of a
newer release it says so then, not at a fixed moment of start-up. A failure
is written to the diagnostic log under --debug.

### Added: a newer release in the Alerts panel

A newer release now has a line in the Alerts panel, which reaches EDAM too,
as well as the bars below the desktop window's menu and the terminal
dashboard's header, the scrolling log and Discord. It does not fade or pulse,
survives the clearing of alerts that docking and jumping bring, stays until
Clear, and is replaced by the next newer release, not added to.

### Fixed: a leg from a white dwarf was called beyond range

A route through a white dwarf showed the jump after it in red as beyond range,
said the tank ran dry there, and counted a dry stretch longer than a full
tank, though the game had plotted it and the ship could fly it. The Route tab
measured every one-jump leg against the plain jump range and knew nothing of
a white dwarf's supercharge: ×1.5, or ×3 on the Caspian Explorer's SCO drive
Mk II. A neutron star fared no better on the game's own routes, since only
EDLD's Spansh plots, whose neutron legs are several jumps each, were spared
the check. The fuel figures went the same way: a leg out of reach burns
nothing it can name, so the tank was said to run dry at the end of it. Nothing
in the journal contradicted the warning until the jump was made, so it read as
a cautious estimate rather than a wrong one. A leg leaving a neutron star or
white dwarf is now measured against the drive's supercharge, ×4 or ×6 for a
neutron star, and burns the fuel of a jump that much shorter; a supercharge
already taken, from the game's JetConeBoost, carries the next leg wherever it
starts, and the jump spends it. Such a leg shows its boost — "228.7 ly · ×3
boost" — in the desktop window, the terminal dashboard and EDCARS, and reaches
EDAM unchanged.

---

## Released in 20261110

### Fixed: the diagnostic log is written only under --debug or --trace

Every run wrote the diagnostic log, whatever its flags. The logging module had
no level, so each debug line and each trace line, two overlay frames a second
among them, reached `<data dir>/logs/error[_<profile>]_<YYYYMMDD>.log`; one
evening's play left a file of more than six megabytes, and a file a day piles
up. It went unnoticed because the file was meant to open only when something
was written, and something always was. Without a flag nothing is written now
and no file is created. `--debug` is new and writes errors, warnings, info and
debug lines; `-d`/`--trace` writes those and the trace lines. Log files last
written more than a week ago are deleted at every start, flags or not, which
also clears the files earlier releases left behind.

### Fixed: power distributor and other engineering labels

The commander dossier named an Engine Focused distributor Charge Enhanced, and
a Charge Enhanced one High Frequency Distributor. The blueprint table had been
written from memory rather than from journal names, so other labels were off
as well: Clean Drive Tuning showed as Tuned Drive Tuning, Enhanced Low Power
shields, lightweight bulkheads and several scanners and utilities fell through
to a raw name, and most of the experimental-effect fallbacks used keys the
journal never writes. Only the dossier shows these names, which is why it
went unseen. Both tables now use the journal's own names, the localised
experimental name from the journal still comes first, and a name the tables
do not know reads as words rather than run together.

### Fixed: the wiki's links, and two pages it was missing

On the wiki, a link from one page under `docs/` to another, or up to the
README, led nowhere: the sync rewrote only links written from the repository's
root. On GitHub itself every link worked, which is where they were checked.
Links now resolve from the page they are on; a link to another synced page
becomes that wiki page, an image its raw file, and anything else in the
repository its file or folder on GitHub. The survey sheet guide and this
changelog are published as Survey Sheet and Release Notes, pages no file
produces any more are removed, and the sidebar is rebuilt each time.

---

## Released in 20261108

### Added: the Mining window, with Ring Hotspots and Surface Sites

Mining is a window of its own, and a section of its own on the EDCARS rail
(`Ctrl+6`; Career and Alerts move to `Ctrl+7` and `Ctrl+8`). In the Dashboard
it has no slot by default: choose it for a large slot in Options → Display,
where its tables, wider than the slot, scroll sideways.
It has two tabs, each a table with a filter box that matches any column.

Surface Sites lists every deposit in the local survey store with the shared
sheet's columns. Ring Hotspots lists every ring hotspot: system, body, ring,
ring type, reserve level, commodity, overlap and note. A hotspot is recorded
when the Detailed Surface Scanner maps a ring, one row per commodity, with the
ring type and reserve level taken from the planet's scan whichever comes
first, and the journals are read once at startup so rings mapped before this
release are listed too. Overlap says what shares the hotspot's location — a
resource extraction site, low, high, hazardous or unrated, or another hotspot
named in Note. Add hotspot… records one no scan did.

Every row ends in an Edit button that opens the form for that row; on the
desktop and in EDCARS a double-click edits a cell in place. In the terminal
dashboard each row ends in Edit ›, and a row opens the form. EDAM shows both
tables and their filters, read-only.

### Added: Ring Hotspots on the shared survey sheet

Hotspots are published to the sheet when you dock, jump or leave a body, and
on Ctrl+G, and arriving in a system fetches the sheet's hotspots for it once a
session. Sheet layout v4 renames the Deposits tab to Surface Sites, keeping
every row and column where it was, and adds a Ring Hotspots tab; ED Dashboard
→ Upgrade does both, with the usual backup first. Until a sheet is upgraded it
keeps taking deposits, and EDLD holds its hotspots back and says the sheet
needs Upgrade, in the log and in Test connection.

### Added: colonization sites can be cleared, and clear themselves

Each site in the Colonization tab has a Stop tracking row that clears it, on
every front end and from EDAM. A site you have not delivered to in seven days
is cleared on its own, and a site last visited more than seven days ago is not
brought back by the journal history. With no sites left the tab reads "No
recent colonization activity".

### Added: the ore a mining mission needs that you already hold

Under the mining missions, MINING ORE HELD lists each ore an active mining
mission asks for with the tons in your ship's hold, on your own fleet carrier
and both together, and turns green once that covers what the mission still
needs. A squadron carrier's hold is not counted.

### Added: Settings on the EDCARS rail

The last pill on the EDCARS rail is Settings, as on EDAM. It opens Options,
the same as `Ctrl+O` or File → Options…, over the section showing, and is
drawn by all four consoles.

### Added: the weekly reset is tracked

EDLD now knows the start and end of the current PowerPlay week. The merits
cycle uses it, and the Career PowerPlay tab and the Summary show the time
left until the reset.

### Changed: uploads to EDSM, EDAstro and Inara go out at more moments

The collected events are now sent at every dock and undock (stations, fleet
carriers and surface ports), when a hyperspace jump starts and when it ends,
on a carrier jump, at a ship purchase or swap, when an SRV or fighter
launches, docks or is destroyed, at death, and whenever the loadout changes.
Before, they waited for the next jump, dock or login, so a session that ended
in space sat unsent until the next start. docs/CONFIGURATION.md lists them.

### Changed: Career / Session, not Session / Career

The window and its EDCARS section are titled Career / Session, matching the
order of the tabs.

### Changed: Set Home System is a row, not a button

The Commander window's Set Home System button took a full-width strip, and
more on the phone. The Home System row is now the control: press or tap it
to search, on every front end and in EDAM. It reads "Set…" until a home is
chosen.

### Changed: US English throughout

Every label, message, guide and log line now uses US spelling: Colonization,
Center, color, and Tons over the cargo manifest. Configuration keys and
journal field names are unchanged, so existing config files keep working.

### Changed: the privacy policy names ring hotspots

docs/PRIVACY.md, effective 8 November 2026, lists ring hotspots among what the
survey sheet receives when it is turned on. Nothing else EDLD sends changed.

### Changed: the Missions tab shows every mission, a table for each kind

Massacres come first, by source faction, under MASSACRE SOURCE FACTION with
KILLS, MISSIONS and REWARD columns and a Totals row; MISSIONS is missions done
of missions held, two digits each (`01 / 05`), and a faction turns green when
all of its missions are ready. The two summary lines above the table ("Active
1/20", the redirected count) are gone: the table says the same, and "Active
1/20" sat in the Kills column, where it read as a kill count. Every other
kind follows in a table of its own — DELIVERY COMMODITY with tons delivered of
tons asked for (`1120 / 2890`), COURIER DESTINATION, PASSENGER DESTINATION,
ASSASSINATION TARGET, DONATION FACTION and the rest — each with the time it
has left, READY once it can be turned in, and its reward.

Kills made are not shown. Counting them was tried a second time for this
release and dropped again for the reason it was dropped the first time: the figure fell
behind the mission screen (10 of 45 against the game's 12). The journal writes
a `Bounty` for only about seven in ten of the kills the game credits, and the
rest leave no trace in it at all; docs/MISSION_BOOTSTRAP.md has the numbers.
A redirect is exact, so the stack reports those.

### Fixed: Merits this cycle could exceed Merits this pledge

The cycle figure was a tally of every `PowerplayMerits` gain the journals held
since the weekly reset, while the pledge figure was the server's own running
total. The game writes `PowerplayMerits` again, with the same `TotalMerits`,
when it repeats itself after a relog, and the tally counted each repeat as a
fresh gain; the server's total also takes small corrections the tally never
saw. Over a few sessions the cycle drifted above the pledge it is part of. A
cycle is now the server's total now, less its total before the last reset
(Thursday 07:00 UTC), rebuilt from the journals at login, so it can never be
larger than the pledge. The PowerPlay tab also says when the cycle resets.

### Fixed: deposits recorded by hand had no gravity or system name

Body facts were filled from the exploration catalog only for deposits created
from the form, and only once. A deposit recorded before its body was scanned,
or captured from the journal, kept a blank gravity and an empty system name,
which the shared sheet showed as blank cells without saying why. EDLD now
fills missing body facts at startup for every deposit; a body that was never
scanned still shows a blank.

### Fixed: integrations sent some data wrongly, or said nothing

The logs were checked against the journals for every service. Inara received a
carrier jump as an FSD jump, and no location at login; carrier jumps and
locations now go out as their own events, with the station when docked. Its
heartbeat line counted each send request as an event sent. EDDN's duplicate
check ignored the system, so your own carrier's market, outfitting and
shipyard in a new system after a jump were dropped as already sent, and
docking again did not clear the check. A squadron carrier's `CarrierStats`
also replaced your own carrier's id, after which a trade order set on your own
carrier no longer resent its market. EDAstro logged failures but not
successes, so a working upload looked the same as no upload at all; it now
logs each batch sent.

### Fixed: the Ship window's vessel line lost its color and its place

The vessel's name, ident and type were drawn in the plain value color on a
line of their own under the price source, because the style for a section
heading had no counterpart on the desktop. The vessel line is in the accent
again, with the price source on the same line at its right.

### Fixed: missions from an earlier session vanished from the Missions tab

The general mission board was filled only from `MissionAccepted` as it
happened, and emptied at every `LoadGame`. After a relog or a restart it held
nothing accepted before it, so the Missions tab only ever showed massacres,
which had a journal backfill of their own; it looked like the tab was never
meant to show anything else. The board is now rebuilt from the journals at
every login: each active mission's acceptance, then its redirects and cargo
depot updates up to the login, so deliveries show their progress and
redirected missions show as ready however long EDLD was closed. A failure to
read that history is logged rather than swallowed.

### Fixed: a table's heading row was a dim line on the desktop and terminal

A table's heading — MASSACRE SOURCE FACTION and its KILLS, MISSIONS and REWARD
titles, and the cargo manifest's — was drawn as a dim row, where EDAM draws it
in the accent. Both now draw it as a section header, the column titles in the
same accent and still lined up over the figures. On the desktop the accent
value style also painted a dark box behind its text; it no longer does, which
also clears it from the Exploration window's highlighted values.

### Fixed: the wing marker was missing from the terminal dashboard

A wing mission was labeled `[W]`, which the terminal dashboard read as markup
and dropped. It is now `(Wing)`, in every front end.

### Fixed: a massacre redirect or turn-in did nothing until the next login

The mission component had two arms for `MissionRedirected` and two for the
end of a mission: a general one for the mission board, then a massacre one.
A `match` takes the first arm that fits, so the massacre arms never ran. A
redirect neither counted the mission as complete nor said "Mission 1 of 2
complete", and a turned-in mission stayed on the stack with its reward still
counted. It looked right after every restart, because the login snapshot
rebuilt the stack from scratch, which is why it went unnoticed. Each event now
has one arm doing both jobs. A redirect made while EDLD was closed is now
picked up at login, so the stack's MISSIONS count is right too. The journal
backfill for the stack's details also swallowed any failure (`except: pass`); it now
logs it.

---

## Released in 20261105

### Changed: every journal is read once, not at every start

Everything EDLD shows that reaches back before the current game session — the
crew member and what they have been paid, the massacre stack, the fighter, the
hull, the burn rate, the commander's name and FID, the career figures, the
vouchers held, the fleet and its fittings, stored modules, the carrier,
unsold discoveries — comes from the journals, and each of those readers
opened every journal and decoded every line itself to find the few events it
wanted. With 263 journals (81 MB) that was about six full passes at every
start, nearly all of it spent on chat, signals, music and cargo that none of
them wanted; and the crew and mission bootstraps did theirs on the main thread
before a window could open. A start took 8.5–9 s, 12.5–15 s with a fresh data
folder, and grew with every session played.

`core/journal_index.py` now keeps a small SQLite index of every event in every
journal — which journal, where in it, which event — in `cache/` in EDLD's data
directory, one per journal folder. It holds positions, not copies (14 MB for
those 263 journals), so the journals stay the record and the index can always
be thrown away. The first start builds it, reading each journal once (under a
second for 81 MB); every start after reads only what the game has written
since. Each reader asks for its events by name and gets exactly those, in
journal order, decoded: the crew bootstrap reads 2,218 lines of 268,791. A
journal deleted, shortened or rewritten is read again from its first line; a
line still being written waits for the next look. The readers moved onto it
are the fighter-bay, SLF, crew, mission, hull and burn-rate bootstraps, the
commander name and FID, Journal History, Holdings, Assets (all nine of its
passes), Discoveries, the Crew & SLF type and crew lookups, Ship Health and
the mission backfill. What still reads files directly reads one or a few: the
newest journal, the last four for the hold, the backups, the EDSM gap check,
and the dossier's and the body catalog's own incremental readers.

Each one was checked against the code it replaced on those 263 journals: the
same state, the same career results, the same holdings, fleet and
discoveries, and the same snapshot of every window, to the last field.

### Changed: Session / Career carries on from where the last run left it

The career scan's running totals are kept as they stood after every journal
but the newest — the one the game may still be writing — beside the journal
index, and the next start carries on from there: it reads only the journal
the last run was writing and any written since. A journal that has changed
since (a different size or time), a different EDLD version or a change to the
scan itself is a full scan, about half a second now, which writes a new
checkpoint. A resumed scan is checked against a full one in the tests.

### Changed: the window opens before the history is read

The history bootstraps, the session restore, the startup summary and the
server now run first thing on the monitor thread, before the current journal
is replayed — the order they always ran in — instead of between loading the
components and opening a window. The wait of up to two seconds for the update
check went with them. The desktop window and the terminal dashboard open at once: EDCARS in
0.9 s, from 7.4 s. The scrolling log runs the monitor in the foreground, so
there it is simply the next thing done.

### Added: the last session, while the journals load

Until the current journal has been replayed, every window shows what it
showed at the end of the last run, dimmed, and the status line (the terminal
dashboard's header) says "showing the last session — reading the journals…".
When the replay finishes the windows are redrawn live and brighten.
`core/lastknown.py` wraps each window model — core/windows, the EDCARS
header's facts, the route — so that while the replay runs it answers with
what it answered last; what it answers afterwards is kept in
`last_session.pickle` in the commander's data folder, written when EDLD exits
and every five minutes. Only figures computed after a replay are kept, and a
new EDLD version starts without them.

### Changed: the dossier is first written twenty seconds after start

It read every window's data in the first second of a start, while the
journals were still filling them in, and nothing needs the files that soon.

### Fixed: "Fuel 200%" in the header while the journal is replayed

Status.json reports the fuel before the replay reaches the Loadout that says
how big the tank is, so for a moment a 128 t tank was measured against the
64 t default. The header says nothing of fuel until the tank is known. With
the window now open during the replay this was there to be seen.

### Changed: smaller costs found on the way

The commander's data folder was made again (a `mkdir`) every time a component
asked where it was — for every event an uploader checked against its mark,
thousands of times in a replay. It is made once a run.

`docs/STARTUP.md` describes all of it, with the times. Everyday start, the
same machine and journals: live in 1.7–2.0 s, from 8.5–9.2 s; a fresh data
folder 5.1 s, from 12.6–15.1 s.

### Added: ORDER, REBEL and ROGUE, three more consoles for EDCARS

EDCARS can now be drawn as four consoles, chosen in Options → Appearance →
*EDCARS: console* (`[UI] Console`) and used from the next start. The layout is
the same in all four — the band, the strip, the rail's seven sections, the
same windows in the same frames, the radio, the shortcuts and the alerts —
and what changes is how the band, the pills and the frames are drawn and the
faces the chrome is set in. EDCARS keeps its own. ORDER is an Imperial fleet
console: steel pills each with an indicator light, a black band over a rule
of the accent, a bank of panel lights above the rail, and every window behind
black glass with its corners cut, in Rajdhani. REBEL is a Rebel ops board:
an orange elbow and an amber cap either side of a cream band, cream console
pills with round lamps, and each window's screen in a cream bezel under a
label plate, in Saira Condensed. ROGUE is an independent freighter's
cockpit: riveted plate, the title glowing on an amber CRT, each section a
strip of masking tape in Permanent Marker beside a lamp and a toggle switch
that is thrown for the section showing, windows in rounded CRT bezels, a rust
patch where the rail runs out, and VT323 for the rest. In all of them the
section's lamp is lit and an urgent alert turns the Alerts lamp red.

A console's panels are its own paint — steel, cream, plate, tape and rust —
and stay as they are under any theme; the lights, the screens and the text
are the theme's, so any theme, custom ones included, can be worn by any
console. Each new console has a theme of its own name made to match it,
`order`, `rebel` and `rogue`, which the Dashboard window and the
terminal dashboard can wear too. The names are written once, in
`core/edcars.py`, beside EDCARS's, and a test fails if any other source file
spells one. The four faces are free and ship in `fonts/` with their licenses.
EDAM is told which console EDLD wears, and every console's name, in a new
`console` field of the header, apart from `style`, which stays `edcars` for
all four, so the released app goes on drawing EDCARS; EDAM 20261105
draws all four, and follows EDLD's choice unless told otherwise.

### Added: dialogs dressed as the console

Every dialog opened from the EDCARS window — Options, the sell table, search,
the deposit form, About, the radio's station forms and the confirmation boxes
— now wears the console the window does: headings in its face, its buttons
for Apply, OK and Cancel, the default one lit, and its thin scrollbars, with
Options picking its pages from the console's own pills, lamps, tape and
toggles included. Before, only Options was dressed, and only as EDCARS.
Opened from the Dashboard, the dialogs keep the theme's plain look.

### Fixed: a stopped server went on listening

Stopping the server closed its listening socket, but on Linux closing a
socket does not wake a thread blocked in `accept()` on it, and the socket
went on listening — and accepting — until that call returned. A server
started again in the same process could have its first connections answered
by the old one, with the old key, which a device rejects as the wrong pin.
Nothing reported it: the old server simply carried on. It was found because
the server's own tests failed now and then on a pin mismatch, about one run
in four. The socket is now shut down before it is closed, which wakes the
waiting thread; a test checks that a stopped server's port refuses
connections.

### Fixed: "None +None%" in the commander line at login

The game now writes LoadGame before Rank and Progress (since September; the
journals before then had them the other way round), so the first commander
line of a run said "(Anaconda Mk II / Solo / None +None%)", in the terminal
and on Discord. The rank is left out until the game has said what it is, as
it is in the startup summary, whose Discord embed says "Unknown" instead.
`core/ranks.py` writes the rank text for all of them.

### Fixed: "Pirate didn"t engage"

The line for a pirate that scanned the hold and left had a double quote where
its apostrophe belonged, in the terminal and on Discord.

The screenshots are retaken for this release: EDCARS's sections, its themes
and the urgent-alert pulse, both Dashboards, the sell table and the deposit
form as the console dresses them, every Options page in both front ends with
the column of pages, and the theme sheet with the three new themes; `images/`
gains one of each new console for [docs/EDCARS.md](docs/EDCARS.md#consoles).

### Changed: Options picks its pages from a column

Options had sixteen tabs, six of EDLD's own and ten from components, and a row
of sixteen was wider than the window. In the desktop window the tab bar grew
scroll arrows and the last pages sat off its edge; in the terminal the row ran
past the frame and was cut off mid-word, so Server, Session Mgmt and Survey
could only be reached by stepping through the tabs before them. Nothing said
there were more.

The pages are now listed in a column down the left of both, every one in view
at once: the desktop window at its smallest size and a terminal of 30 rows
show all sixteen. EDLD's six come first, then the components' pages in
alphabetical order rather than the order their modules happened to load in,
which had put Routes after Session Mgmt and Overlay before Server. Both front
ends list the same pages in the same order. The arrow keys move through the
column and open each page as they go, Ctrl+PgDown and Ctrl+PgUp (and in the
desktop window Ctrl+Tab and Ctrl+Shift+Tab) move between pages from anywhere,
and the pages themselves are unchanged.

Opened from EDCARS, the desktop window's Options is dressed as EDCARS: the
column is the rail, its pills in bold Euro Caps running against the window's
left edge with the rail's rounded foot below them, the current page's pill in
the accent; headings are set as EDCARS sets its window titles, Apply and
Cancel are the Helm panel's rounded pills, and the scrollbars are EDCARS's
thin ones. Opened from the Dashboard it keeps the theme's own look. Either way
a theme previewed from Appearance restyles the column with the rest, and the
pages that are not scroll areas — Survey, Server and the components' — now
sit on the same background as the others, with their labels no longer drawn
on patches of the window's darker one.

### Fixed: what GitHub's code scanning reported

* Surface Mining no longer writes a recorded deposit's latitude and longitude
  to the log; the line names the deposit by its id, which is enough to find
  it.
* Six assertions in the server and Sheets tests checked an address or host by
  looking for it anywhere in the text. They now compare it exactly: the
  pairing's address list, the link's `h` parameters, and the whole error
  message.
* The server still listens on every interface when *Bind address* is blank:
  that is how EDAM reaches EDLD across the LAN and through the router. Set
  *Bind address* to one address to listen only there.

## Released in 20261102

### Added: EDCARS, the default interface

The desktop window has a second layout, and it is what EDLD now opens:
EDCARS, the desktop window drawn as a console. A header band keeps the commander — and
the squadron and its tag after the name, `CMDR MERRICK CALBRUIN // MINING AND
LOGISTICS LTD [MALL]` — the vessel, cargo, location, fuel, hull, game mode and
the local time in view; a rail down the left switches between seven sections —
Command, Helm, Fleet, Exploration, Objectives, Career and Alerts — each
framing one to three windows; the radio runs along the foot. `Ctrl+1` to
`Ctrl+7` pick a section, and EDCARS draws the thin scrollbars EDAM does. See
[docs/EDCARS.md](docs/EDCARS.md).

The band's title and clock, the strip's labels and the pills are set in bold
Euro Caps, which at the strip's size and on the pills' mid-tone colors reads
where the regular weight did not. The face has no bold of its own, so it is
drawn thickened, with its kerning off and a little more spacing: Euro Caps
tucks L under O, and a thickened L ran into the O in "LOGISTICS",
"EXPLORATION" and "LOCATION".

The header fits whatever it is given. On a window too narrow for the whole
title, the squadron's name goes first and its tag stays, `CMDR MERRICK
CALBRUIN [MALL]`, then the tag, before anything ends in "…". On the strip the
vessel and the location give way, so cargo, fuel, hull and mode are always
whole. Before, the strip held the window as wide as all of its facts, and on
EDAM, which draws to the same measurements, the title and the facts ran off
the screen of a tablet or a phone.

Alerts are now marked urgent or not as they are raised. An urgent one —
danger or loss, not a carrier's jump schedule or shields coming back up —
flashes the Alerts pill for ten seconds, then holds it red until Alerts is
opened, and is repeated in the header; with `[UI] EdcarsAlerts = "switch"`
EDCARS also switches to the Alerts section.

A plain `edld`, the Windows binary and the macOS app open EDCARS. The Dashboard
layout of the desktop window is an interface of its own rather than a
setting, so changing layout no longer needs a restart — each has its own flag
and shortcut:

| Interface | Flags |
|---|---|
| EDCARS, the desktop window as a console (default) | `--edcars` |
| Dashboard, the desktop window with every window at once | `--dashg`, `--gui` |
| Terminal dashboard | `--dasht`, `--tui` |
| Terminal text, the scrolling event log | `--term`, `--text` |
| No interface, for a service | `--headless` |

`--terminal` still works but is no longer listed; `--mode` takes `edcars` too.

`[UI] Mode` and `[UI] Style` are replaced by one key, `[UI] Interface`: what a
launch without a flag opens. It is set by **Options → Appearance →
Interface**, in both the desktop window and the terminal dashboard, and by
starting an interface by name — its flag, `--mode` or its shortcut — so a
plain launch opens whichever you chose last. It is written where it is read
from, the profile's `UI.Interface` if the profile sets one, otherwise `[UI]`,
by line with comments kept, and only when it changes; `--headless` and `-s`
on their own are never recorded, so a service never leaves the next desktop
launch with no window. Existing configs are converted on first start,
comments kept, in the global `[UI]` table and in every profile. `Mode =
"textual"` was the default written into every config and was never offered in
Options, so it is read as "not chosen" and becomes EDCARS; `gui` keeps the layout
`Style` gave it; `terminal` and `headless` are kept.

A source install without PySide6, the optional desktop dependency, cannot open
EDCARS; a plain `./edld.py` there opens the terminal dashboard instead and says
why. `--edcars` and `--dashg` still exit with an error when PySide6 is missing.

### Added: EDAM, and server mode to serve it

EDAM is EDLD on a phone or tablet: an Android app from Indevlin, LLC, paired
with your own EDLD and talking to nothing else. `-s` / `--server`, or
**Options → Server → Enabled** for every run, serves it beside whichever
interface opens — `-s` on its own opens what a plain `edld` would, EDCARS unless
you have chosen another — and a new `--headless` mode runs with no interface
and no terminal output, for a `systemd --user` unit or a Windows logon task.
See [docs/SERVER.md](docs/SERVER.md).

In landscape, and on a tablet, EDAM draws EDCARS as the desktop window does: the
same elbow, band, strip and rail to the same measurements, the same sections,
and in each the same framed windows in the same columns — less the radio
strip, where its ad banner goes, and with its connection status beside the
clock and a Settings pill of its own. Every window is described once, in
`core/windows`, and the desktop window, the terminal dashboard and EDAM all
draw that description, so they cannot show different things: every tab of
every window in the desktop's order, tables as columns under their headings,
values in the desktop's colors, the line above a tab, and a window's own
inner tabs, as the Engineering locker's seven. A test builds the desktop's
EDCARS and fails if any tab in any section has no counterpart on a device. In
portrait one section fills the screen and swipes to the next, with the pills
along the bottom; EDAM's Dashboard style is a drawer of pages instead, and
**Follow EDLD** picks whichever EDLD runs as.

The Navigation window's forms — FSD, Neutron, Carrier, Survey, Nearby,
Services and Discoveries — are described by EDLD and drawn by the phone, after
Route; the phone sends the values and EDLD runs the plot with the desktop's
code, so a plotted route becomes the followed route wherever it was plotted.
The buttons along the foot of the desktop's windows work from the phone too:
Follow, Copy Next and Clear Route under Route; Set Target and Gal. Avg under
Cargo; Set Home System under Info. Copy Next copies to the clipboard of the
computer the game runs on, ready for the galaxy map, and Set Target and Set
Home search, then offer what matched. EDLD's Options stay on the desktop;
EDAM has only its own settings. A device can end the game session only when
`AllowEndSession` is set, and only in Solo.

`edld --pair`, or **Show pairing code** on the Server tab, gives a QR code and
a five-minute, single-use code; `--paired` lists devices and `--unpair`
removes one, which a running EDLD notices within seconds. Everything is TLS
1.3: the device pins EDLD's key from the pairing code, and EDLD admits only
the certificates of devices that paired, rejecting anything else during the
handshake. Android's keystore gives every certificate the same name and
serial number, so each paired certificate is trusted as itself, by its key's
fingerprint, rather than looked up by name. Nothing is sent to anything but a
paired device, EDLD never scans the network, and its own LAN address is found
without sending a packet. A panel is sent again only when it changes, and
nothing is built at all while no device is connected.

`PortMapping = true` asks the router to forward the port by NAT-PMP or UPnP,
renews the lease, and removes the forward on exit; a router that answers with
a private external address is reported as CGNAT or double NAT. `DuckDNSDomain`
and `DuckDNSToken` keep a DuckDNS name pointed at this connection, used in
pairing codes when `ExternalHost` is blank. Both are off by default, and they
are the only outgoing traffic server mode adds. A phone on the same network
that cannot reach EDLD is almost always this computer's firewall: on Linux
EDLD looks for an active nftables, ufw, firewalld or iptables, says what it
found and gives the command that opens the port, on the Server tab and under
`edld --pair`. The app lists every address it tried and why each failed.

The theme EDLD draws with — custom themes included — reaches the device in
every snapshot, and the app ships EDLD's built-in themes, generated from
`core/palette.py` by `scripts/export_edam_themes.py`. EDAM's icon, EDLD's
scope with a radar sweep, is `images/edam_icon_512.png`.

**EDLD-server** is a second build of the same code without Qt or Textual —
about a fifth of the size — for running as a service. It always serves,
refuses the dashboard interfaces with a sentence saying why, and is published
for Linux and Windows beside EDLD; `scripts/build_local.sh --server` builds it.
Both builds' `--selftest` also generates a server key and draws a QR code,
because cryptography's compiled half is what a bundle is most likely to lose.
New optional requirements: `cryptography` and `segno`. `scripts/edld_client.py`
is a working reference client.

### Added: launcher shortcuts, one per interface

The Windows binary adds a Start-menu folder, **EDLD**, holding **EDLD EDCARS**,
**EDLD Dashboard**, **EDLD Terminal dashboard** and **EDLD Terminal text**. It
does so on its first run, and again when it has been moved or updated, so the
shortcuts always point at the binary in use. The terminal shortcuts open a
console window of their own. `--remove-shortcuts` removes them and stops the
binary adding them back; `--shortcuts` restores them.

On Linux, `install.sh` adds the same four to the application menu as XDG
desktop entries, the terminal two marked to open in a terminal, and `edld
--shortcuts` adds them by hand. EDLD-server gets one shortcut, its terminal
event log.

Server mode adds no shortcuts. It is a setting — **Options → Server →
Enabled**, `[Server] Enabled` — that runs the server beside whichever interface
opens, so each launcher serves EDAM once it is on. `-s` remains for a single
run.

### Added: the Route tab, and jump range from the drive

The Navigation window now opens on a Route tab, in the desktop window, EDCARS,
the terminal dashboard and EDAM: the route being flown, from the game or
plotted in EDLD — where you are on it, its destination, jumps and distance
left, and every system ahead with its star class and the length of the leg to
it. Scoopable stars are marked, and neutron stars and white dwarfs; a one-jump
leg longer than the ship can jump now is marked in red. All of it comes from
one model, `core/route_view.py`.

Range was MaxJumpRange scaled by mass from the ship's unladen mass. The game
measures MaxJumpRange with one jump's fuel aboard, so the result was a little
short — 63.14 ly where a full-tanked PICTOR reaches 63.43 — and on a nearly
empty tank it was too long: below one jump's worth of fuel, the fuel, not the
mass, limits the jump. Range now comes from the drive's own figures
(`core/fsd.py`, with each drive's figures in `data/fsd_drives.py` from EDCD's
coriolis-data), which give back every Loadout's MaxJumpRange to the thousandth
of a light year and each journalled jump's fuel to within a hundredth of a
percent. The Route tab also says how many jumps and light years the fuel in
the tank has in it. The FSD and Neutron forms are filled with the range the
ship has with a full tank and its cargo, and "From" follows the system you are
in; both stop following once you type in them, and a line under each form
says where the range came from.

### Changed: FSD routes are planned with the ship's own drive and fuel

The FSD tab found its own way across EDSM's star list: from each system, the
known system in range closest to the destination, jump after jump. It
stalled wherever EDSM's data is thin, gave up at 120 jumps, and knew nothing
of fuel, so a route could run the tank dry between scoopable stars with
nothing to say so. Routes now come from Spansh's exact plotter, given the
current ship's drive, masses, tanks and cargo: every jump simulated as the
game would fly it, with where to refuel, which stars can be scooped and what
is left in the tank at each stop. A range typed shorter than the ship's
plots a more cautious route. Without a Loadout read for the ship — nothing
to plot with but a typed range — the old search is still used.

### Added: plotting from a system no database knows yet

A route from a system just discovered failed: neither Spansh nor EDSM knows
it, so neither could start there. EDLD knows where the commander is from
the journal, so it now plots from the known system nearest it in the
direction of travel, puts the first leg back on the front, and says which
system it plotted from. On the FSD and Neutron tabs alike.

### Added: checks on the route being followed

A route is now checked as it is plotted, whether EDLD or the game plotted
it. Its systems are looked up on Spansh for permit locks; with no fuel scoop
fitted, it says where the tank runs dry; and it names any run of four or more
stars without a scoopable one, saying when a full tank does not cover it —
from NavRoute.json's star classes, so the game's own routes are checked as
much as EDLD's. Targeting a system that is not the next on EDLD's route says
so (one further along is taken as meant). Leaving an FSD or neutron route,
or changing ship, plots it again from where you are to the same destination,
and the Route tab gives the time left at this session's pace. The FSD tab
can now leave neutron and white-dwarf boosts out of a route. These are on
the Routes tab in Options, and their messages at the RouteWarning level.

### Added: survey routes — Road to Riches, Exomastery, worlds, trade, sweep

A Survey tab in the Navigation window plans, through Spansh, a Road to
Riches route of bodies worth mapping, an Exomastery route of biology worth
sampling, a route of Earth-like, ammonia or terraformable worlds, a trade run
from the station you are docked at, or a sweep through systems you list. It
is followed like any other route. Arriving at a stop says what is still to
map or sample there — bodies you have mapped and species you have analyzed,
by your own journal, are counted as done — or what to buy and sell, and the
Route tab carries the same against each stop ahead.

### Added: systems nearby, and the nearest place with a service

The Navigation window's Nearby tab lists every system anyone has reported
within a radius, nearest first: done (every body reported), partly scanned,
or nothing but its star, with its main star, permit locks, and what you have
done there — honked, scanned or mapped. A system the galaxy map shows that is
not on the list has never been reported at all. Targeting a system plays a
chime for which of those it is, and says so when it has never been reported.

The Services tab finds the nearest stations and fleet carriers offering a
service — Universal Cartographics, Vista Genomics, repair, a shipyard and the
rest — with the Deep Space Support Array's carriers in the black from
EDAstro's list, marked DSSA. A carrier whose owner lets no one dock is left
out, as is one not reported for longer than you choose. In the desktop
window, a system field has a paste button for the game PC's clipboard.

### Added: unsold discoveries watched, the rescan list, and your firsts

Selling first is what puts your name on a discovery, so EDLD now keeps every
body you scanned that no one had discovered, from the scan until the system's
data is sold, and looks those systems up on Spansh every few hours: a body
there reported well after your own scan was scanned by someone else, who
could sell it before you, and that is an alert. A death loses every unsold
scan; what was unsold then becomes the rescan list, system by system, and a
body comes off it when you scan it again. The Navigation window's
Discoveries tab shows both, and your firsts — bodies discovered, mapped and
walked on first, from the body database — and EDAM's Exploration page a
summary. Built once from all your journals, then kept as you play.

### Added: callouts for firsts

Arriving in a system no one has discovered says so. Mapping a world no one
has mapped says you were first. Touching down where no one has set foot says
to step out for first footfall, and stepping out says you made it. All of it
from the game's own Scan — WasDiscovered, WasMapped, WasFootfalled — at the
FirstsWatch level, with a chime.

### Added: the codex by region, in the Exobiology view

The game keeps the codex per region: a species logged in the Inner Orion
Spur is new again in the Norma Arm. EDLD now keeps every CodexEntry from the
journals by region, works out the region of any system from its address
(klightspeed's region map), and marks a genus the surface scan reveals, or
the prediction expects, that is not yet in your codex there — in both
interfaces and on EDAM — with a callout when the scan reveals it.

### Added: sample-run callouts

Heading for supercruise from a body with a sample run unfinished — when
leaving would lose it — says how many samples are left, while there is still
time to turn back. Lifting off to fly to the next site says nothing. On foot, or flying low, the moment
you are far enough from every earlier sample of the species for the next is
said, with a chime.

### Added: mining callouts, hit rates and yields by ring type

A prospected rock holding a mineral you watch at the share you set or more is
called out, and a motherlode always (both set under Options → Callouts); a
rock prospected twice counts once. The hold at 90% says how long until it is
full at the current rate, and full says so. The Mining tab shows how long
until the hold is full, and for each hotspot of the ring being worked, how
many of the rocks prospected there hold its mineral. EDLD now keeps, across
sessions, what you have found in rings of each type — laser-mined minerals
by how often and how rich, and motherlodes — and dropping into a ring
describes its type, reserves and hotspots with your yields in rings like it.
Undocking with a limpet controller fitted and no limpets aboard says so,
once for that ship until it next leaves with limpets. A ship with no
controller is never reminded, and each type of controller — prospector,
collector, each multi-limpet, repair, fuel transfer and the rest, whatever
its size and class — has its own switch under Options → Callouts, so a
combat ship's repair controller can be left out.

### Added: the carrier's jump cooldown and upkeep

The Carrier tab now shows the jump cooldown — five minutes from arrival —
and when the next upkeep comes out (Thursday, 07:00 UTC). When the cooldown
ends, EDLD says the carrier is ready to jump. With the weekly upkeep known
from the Companion API, a balance that will not cover it within two days is
an alert, at the CarrierUpkeep level.

### Added: callout sounds

Callouts can play a short chime: one for a find, one for a warning, one for
something worth a look, one for clear to sample, and three for a targeted
system. Made with earcongen as one family. On by default, with a volume, on
the new Callouts tab in Options with every callout's switch; the
Notifications tab sets where each goes.

### Added: automation — auto honk, the next stop, the Helm panel

Off until turned on under Options → Automation. EDLD reads your keybindings
from the game's own files and presses them as a keyboard and mouse do —
uinput on Linux, under Proton too; scan codes and mouse input on Windows — and
only while the game has the focus. A key is used where an action has one, and
a mouse button (1 to 5) otherwise, only while the pointer is over the game's
window, since a click goes to the window under the pointer. An action bound
only to a controller or joystick cannot be pressed — the game names the
device, and nothing EDLD made could pass for it — and a sequence that needs
one says what it is bound to and what to change: Cycle Next Fire Group on a
pad's X+RB wants a key or mouse button in its empty column. **Check bindings**
lists every binding each automation presses, by the name the game's Controls
page gives it, with what it is bound to and whether EDLD can press it.

Auto honk holds the discovery scanner on arriving in a system you have never
honked or mapped. On a neutron route, after a supercharge, it can plot the
galaxy map to the next stop and check that the game's route ends there. Both,
and the game's own controls, are also buttons on the Helm panel, below. See
docs/AUTOMATION.md.

### Added: the Helm panel — the game's controls and the automata, on buttons

A panel of its own, in every interface: Honk and Next stop, the two automata,
on demand; then the game's controls grouped by what they are for — flight
(supercruise, jump, next system, boost, flight assist), the ship (landing
gear, cargo scoop, lights, night vision), combat (hardpoints, heat sink,
chaff, shield cell, silent running), power (a pip to SYS, ENG or WEP, and
reset) and panels (the galaxy and system maps, the FSS, the HUD mode). Honk
works in normal space as well as supercruise, and says why when the ship is
docked, landed, or not being flown. It is
laid out to the space it has: the groups side by side as many as fit,
evened out over the rows, and each group's buttons in as many columns as its
width holds.

EDCARS gives it a section, second on the rail, where the buttons grow to fill
it. Both Dashboards — the desktop window and the terminal — run it along the
foot while automation is on: on a wide screen every group in one row, two
rows of buttons each, every name whole; **Options → Appearance → Dashboard:
Helm panel** (`[UI] HelmPanel`) turns it off. On EDLD's own panel a control
that cannot be pressed is grayed, with what it is bound to and what to change
as its tooltip, and the line under the buttons says what the last press came
to. A click in EDLD's own window takes the focus from the game, so a button
there brings the game to the front first — on Windows directly, on X11 with
`xdotool` or `wmctrl` — and presses once it has the focus; where the desktop
cannot say which window is in front, it presses nothing rather than type into
EDLD.

On EDAM it replaces the control rail that sat beside EDCARS in landscape and
the Controls page in portrait: a Helm section in EDCARS and a Helm page in the
Dashboard's drawer, in the desktop's groups and order, and, when there is
nothing to press, the reason — automation off, devices not allowed, or
nothing bound — rather than an empty space. A device still presses only what
it is sent, and only with **Allow paired devices to press keys** on; its
honk and its next stop run on EDLD as the desktop's do.

### Added: journal backups

The game keeps its journals in one folder and never backs them up, and
everything EDLD knows is rebuilt from them. EDLD now keeps a compressed copy
of every journal — at startup, hourly, and when the game shuts down — in
`journal-backups` in its data folder, or a folder you choose. Copies are
never deleted.

### Added: filling gaps in the EDSM flight log

Jumps go missing from EDSM whenever the game ran without an uploader. **Find
and fill gaps**, on the EDSM Log tab in Options, compares the jumps in your
journals with EDSM's flight log over the days you choose and sends EDSM the
ones it lacks, through the EDSM uploads, each with the ship and game version
of the time.

### Added: the overlay can step aside

The streamer overlay can hide itself in combat, while docked, or on foot,
each a switch under Auto-hide on the Overlay tab. While adding this, the
overlay's own "docked" was found never to be true: it read a field nothing
sets. Nothing used it until now, so nothing showed it; it now comes from
where the commander is docked.

### Added: the commander dossier

EDLD now writes a dossier for each commander and keeps it up to date: one
self-contained web page, `dossier/html/index.html`, and the same content as
Markdown files under `dossier/md/`, in the commander's data folder.

- **Commander:** squadron, Powerplay, ranks with progress, reputation, career
  statistics, and career income by source and spending by category.
- **Fleet and ships:** every ship with where it is kept, jump range, cargo and
  rebuy; each ship's page has its full fitting — engineering, experimentals and
  engineers, modifiers, cosmetics — links that open it in Coriolis and EDSY, and
  a service record: acquired, named, transferred, destroyed, time as the active
  ship, jumps and distance.
- **Stored modules**, **Engineering** (engineers and every engineered module in
  the fleet), **Carrier** (services, crew, upkeep, tariffs, lifetime figures),
  **Survey & mining** (ring hotspots mined, sorted by commodity and then by
  refinements per minute; surface deposits; hotspots found but not yet mined),
  and **On foot** (loadouts, suits, weapons).

Stored ships keep their fittings. Frontier's account data carries modules only
for the ship being flown, so `core.fleet.json` listed every other ship with an
empty loadout. The journals record a full `Loadout` each time a ship is flown,
and a stored ship cannot be outfitted, so the last one stays true; the dossier
keeps it. A ship aboard a fleet carrier is listed by the carrier, never by a
system, since a carrier moves.

The journals are read incrementally: the first run reads them all (about a
second for 238 journals), and after that only what is new. What has been
learned is kept in `data/dossier.json`, so it survives old journals being
deleted. The commander's location, the carrier's whereabouts and balances are
left out unless `[Dossier] IncludeCurrentLocation` / `IncludeBalance` are set;
the FID is never written. Options has a Dossier tab with both settings and a
Rewrite now button. Documented in [docs/DOSSIER.md](docs/DOSSIER.md).

### Added: overlay Visibility Tweaks

Overlay text could be hard to read. Labels used each theme's dim color, made
to recede on the dashboard's solid background: against a dark scene they
measured 2.2–2.7:1, against a bright station interior under 2:1, and every
labeled row — values included — was drawn in that color. Five independent
switches, under **Visibility Tweaks** in the Overlay options of both front ends,
all off by default:

- **Outline text** — a ring round every letter, outside it.
- **Backing panel** — a translucent panel behind each overlay panel.
- **Keep text solid** — `Opacity` fades the backing, never the text.
- **Contrast floor** — lifts any color too faint to read, keeping its hue, for
  every theme including Custom colors and custom themes.
- **Emphasize values** — values in the value color, bold.

The overlay's color theme can now also be one of your custom dashboard themes,
or **Follow dashboard**. The overlay options no longer say Experimental.
Documented in
[docs/STREAMER_STATS_OVERLAY.md](docs/STREAMER_STATS_OVERLAY.md#visibility-tweaks).

### Added: Unknown Credits

Claiming a PowerPlay care package pays 250,000 cr below rank 100, 500,000 cr
above, and writes nothing to the journal; the credits simply appear in the
balance. EDLD missed them entirely. It now finds them, and anything else the
game pays without logging, by reconciliation, and reports them as **Unknown
Credits** rather than guessing which they were.

- **Session (Income):** the balance in Status.json is compared with the
  credit events the journal logs since the last comparison, once both have
  been quiet for 10 s. A rise the journal does not explain, of 1,000 cr or
  more, is added as Unknown Credits. A journal line that turns up late and
  explains it takes it back. Falls are never income and are ignored.
- **Career (Lifetime Financial Ledger):** the same reconciliation between
  consecutive `LoadGame` balances of one commander. Unknown Credits always has
  its own row, with its share of total earnings, so a large figure is visible
  rather than hidden among the top sources. Over a whole career it also holds
  anything paid while journal files are missing.
- `core/credit_flows.py` holds the table of every event that moves credits,
  shared by both.
- Documented in [docs/CONFIGURATION.md](docs/CONFIGURATION.md#how-income-is-counted)
  and the README's ledger row.

### Added: Session Mgmt in the desktop window's Options

The Session Mgmt tab was only in the terminal dashboard's Options; the desktop
window had no way to turn session management on or set its thresholds short
of editing `config.toml`. It now has the same tab, with the same six settings,
saved the same way.

### Added: the Anaconda Mk II

`anacondamkii` is in the ship names — it showed as "Anacondamkii" wherever
the game had not supplied a name of its own earlier in the run — as are three
journal ids the table had only in other spellings: `asp_scout`, `diamondback`
and `viper_mkiv`, which showed as "Diamondback" for the Diamondback Scout and
"Viper Mkiv". Every ship name was checked against EDSY's list: the Sidewinder
and the Eagle are plain "Sidewinder" and "Eagle", not the "Sidewinder Mk I" and
"Eagle Mk II" EDLD called them. EDSM does not yet know the Anaconda Mk II, and rejects its
loadout events ("Item unknown"); that is EDSM's to fix, and the rejection is
logged.

### Changed: after "Not in game", EDLD goes quiet until you are back

With the game closed or left at the main menu, EDLD said "Not in game" after
fifteen minutes, then said it again every hour, and went on posting the
quarter-hour summary of a session that had ended — to the terminal and, at
your notification level, to Discord, for as long as EDLD was left running.

It now says it once, with "output paused until you load into the game", and
then stops all terminal and Discord output: no repeat of the alert, no
summaries, no event lines. LoadGame — picking a mode and loading in — resumes
it, as does restarting EDLD. The dashboards, the overlay and EDAM go on
showing the last known state; they are a display, not a stream of messages.
The pause is recorded in the diagnostic log.

### Changed: a new config is the commented example

With no `config.toml`, EDLD wrote one generated from its defaults: no
comments, and only the core sections — none of the overlay, survey, dossier,
callouts, automation or the rest, so a new user had nothing to read about
them and no keys to edit. It now writes `example.config.toml`, which carries
every setting at its default with what each does, as `install.sh` already
did. The example itself was missing the Automation, Backups, Callouts,
Navigation and EDSMGaps sections, five overlay switches and a session
management trigger, and left many keys commented out; every setting is now
present at its default, and the remote profile sets every notification
level.

### Changed: one name for the settings window — Options

The terminal dashboard's footer said Options; its window was titled
PREFERENCES and the desktop window's menu item and dialog said Preferences.
All of them, the messages that point to it, and the documentation now say
Options. Ctrl+O is unchanged.

### Changed: the custom theme template lists only what EDLD reads

`themes/custom-template.css` carried a dozen variables — `--font-size`,
`--bg-log`, `--fg-rate`, `--health-good` and the rest — and a note about a
`[GUI] FontSize` setting, all from the GTK4 interface removed in 20260613.
Nothing has read them since. The template now holds the ten colors a theme
is made of, each saying where it shows.

### Fixed: on foot, the suit was shown as the ship, by its game variable

Resuming the game on foot, the journal names the suit where it names the
ship on any other login — `"Ship": "ExplorationSuit_Class3"` — and for a
grade 3 Artemis, a name the game never translated:
`$ExplorationSuit_Class1_Name;`. EDLD took it for the ship's type, beside
the last ship's name, so the header strip read "PROCURATOR (AN-PRO) ·
$ExplorationSuit_Class1_Name;", the Ship window the same in capitals, and
the commander was shown aboard a ship while standing on a planet. Resumed on
foot, EDLD now knows it, keeps the ship as it was, and names the suit from its
internal name with its grade — "Artemis Suit G3" — wherever the game's own
name is missing, on the strip, the Commander window and the overlay. A
`Location` that says you are on foot, and changing loadout on foot, are read
too.

### Fixed: Ranks needed a Frontier login, and never showed progress

The Ranks tab read the companion API's copy of the ranks and nothing else,
so without a Frontier login it said "Awaiting CAPI data…" for ever, while the
Rank and Progress events at every login carry every rank and the progress
toward the next. It also read the API's progress from a name it was never
stored under, so with a login the ranks showed and the progress never did.
Both looked like data not arrived yet. The journal's ranks are now used when
there are no API figures, and the API's progress is read from where it is.

### Fixed: EDAM showed a colonization site's heading with its markup

A site under Colonization reached EDAM as "[bold cyan]HIP 73225 (colonization
ship)[/bold cyan]". What is sent to a device has the terminal dashboard's
markup taken out and its color turned into a tone, but only one-word tags
were recognized, and the site heading uses a two-word one. Tags of any number
of style words are now recognized, and "[/]" as well; the desktop window, which
reads the markup itself, was never affected.

### Fixed: the squadron needed a Frontier login

The squadron was read from Frontier's Companion API alone, so without a
Frontier login the Commander window, the EDCARS title and EDAM never named it,
although the game names the squadron and your rank in it at every login and
on joining, leaving, promotion and demotion. The journal's are now used, and
the API's still win where there are any: they alone carry the tag, which is
kept while the squadron's name matches. Like the Ranks fix above, it looked
like data not arrived yet.

### Fixed: fuel after a ship swap was the last ship's

Swapping ships keeps no record of the new ship's fuel, and EDLD kept the old
ship's: a full Panther's 128 t, read against a Type-11's 32 t tank, was
400% on the EDCARS strip and the Info tab — until the game next wrote
Status.json, and for good once it had shut down. After a swap, or a Loadout
whose tank cannot hold the fuel recorded, the level is now unknown until
Status.json or a refuel gives it.

### Fixed: crew hire date and pay

"Hired" was the crew member's first assignment, not their hiring: a crew
member hired on 28 May and first flown on 3 June showed as hired on 3 June.
It is now the CrewHire, and a crew change during a run brings the new crew
member's own date with it rather than keeping the last one's.

The paid figure stays a floor, shown "≥", always. Every NpcCrewPaidWage in
the journals is counted, and still the game's Total Paid is higher — on one
commander's history, 749.7M cr in the journals against 910.9M cr in the
game — because the game pays wages it writes no event for. It used to drop
the "≥" whenever the journals happened to reach back to the first
assignment, which claimed an exactness the journal cannot give.

The paid figure also counted the current journal's wages twice in whichever
interface replayed that journal after the start-up count had run — the
desktop window and the terminal dashboard showed 798.3M cr and 846.9M cr for
the same crew member — and counted nothing before this session at all when
the ship flown at start-up had no fighter bay, "≥ 48.6M cr" for a crew member
paid 798M. Crew are paid whatever ship is flown, so the history is now read
every time, and a wage already counted is not counted again.

### Fixed: "Monitoring Active" was posted again when the game started

EDLD reads a journal, announces itself, then follows the journal until the
game opens a new one, and starts over on that. The announcement was part of
starting over, so starting EDLD before the game posted the launch summary
twice, a minute apart, with the same figures: once for EDLD starting, once
for the game opening its journal. Each copy was a correct summary, so nothing
looked broken except the repetition. It is now said once per run.

### Fixed: jettisoned cargo reported as stolen

A hatch breaker and the commander's own jettison write the same EjectCargo,
with the same fields, and EDLD took any single unit ejected and not abandoned
for theft: every ton jettisoned while mining raised "Cargo stolen!" in the
alerts and on Discord. On one commander's history that was 133 false thefts.
Requiring a fight was not enough. The game holds its danger flag on while a
pirate scans or threatens, which in a ring is most of the time, and bumping a
rock takes hull and shields, so a limpet dump to make room still read as a
theft, and so did cargo dropped to pay off a pirate. None of it showed in a
journal replay, since the danger flag is in Status.json and is never written
down.

EDLD now looks at what surrounds the jettison. With the cargo panel open, it
was yours: a line in the terminal. Within a minute and a half of a pirate's
demand or his reminder of it, it was a payment: "Jettisoned 1 × Gold for
Shrimpy". Only cargo lost while being shot at or interdicted, with the panel
shut and no demand standing, is reported stolen. Across 316 jettisons in one
commander's journals that leaves no thefts and seven payments. The "Jettison
all cargo" key works without the panel, so a dump by that key in the middle
of a fight is still reported as taken.

### Fixed: session management ended the game for a fighter left behind

The game writes FighterDestroyed for a fighter shot down, for one left out of
range, and for one the ship jumps away from, and session management ended
the game on all of them: mining with nothing hostile near, the ship jumping
to supercruise, the fighter left behind. The dashboards tried to tell the
jump case apart by whether the previous journal line was StartJump, which a
chat message arriving between the two defeated.

Now a fighter lost in a fight ends the session, and nothing else does. One
lost with no fight in progress is reported as lost and the session carries
on. One left behind as the ship jumps is not counted as lost; if the jump was
out of a fight, it is an escape once the ship reaches supercruise or
hyperspace, and if it has not 30 seconds later with the fight still on, the
session ends. Each decision not to end the game is written to the
diagnostic log, so a quiet session can be checked afterwards. Whether a fight
is on comes from one place (core/engagement.py), which the cargo check above
uses too.

### Fixed: the inactivity and kill-rate alerts never fired

"No kills in…", the first-kill reminder at a site, the kill-rate alert and
session management's QuitOnNoKillsMinutes are all decided once a second by
the combat component's timer. Nothing ever ran the timer. Each was in
Options, documented and tested by calling the timer directly, so every test
passed and none of them ever happened. Components' timers now run once a
second in every interface, a failing one reported once rather than stopping
the rest.

### Fixed: neutron routes for the Caspian Explorer used too little boost

Every neutron route was plotted with the standard ×4 supercharge. The
Caspian Explorer's SCO drive Mk II supercharges ×6, so its routes took more
jumps than the ship needs. The multiplier now comes from the drive in the
current ship's Loadout.

### Fixed: the Neutron tab plotted routes the ship could not fly

Its range was typed by hand, and the From field was filled only when empty,
so both went stale. In the Caspian Explorer PICTOR, a route was plotted at
68.95 ly — the ship's best is 66.94 ly unladen, 63.14 ly with a full tank —
from a system three jumps back. Spansh's legs were longer than the ship could
jump, from a start it had left. Nothing compared the two.

The plotted route also misreported itself. It listed each waypoint's
distance with nothing to say how many jumps it took — 509 ly to the next
waypoint reads as one impossible jump — and said every jump was
neutron-boosted, a figure Spansh does not send, which EDLD filled in with the
total. Each waypoint now shows its distance and how many jumps it takes, the
totals are counted from the waypoints, the boosts are the legs that leave
from a neutron star, and the range the route was plotted at is shown.

### Fixed: first footfall was guessed from discovery

The Exploration window marked a body for the first-footfall bonus when no one
had discovered it, and never otherwise. Bodies discovered years ago that no
one has walked on were never marked, and undiscovered ones someone has since
walked on always were. Nothing showed it, because there was no other way to
tell. The game's Scan says whether anyone has set foot on a body; EDLD now
keeps that and marks by it, and keeps the old guess only for scans from
before the game reported it. The body database moves to version 2 for this
and for the codex below, and imports the journals once more in the
background to fill both in.

### Fixed: the location stayed on the system just left

Two ways, in every interface — the EDCARS header, the Commander window, the
terminal dashboard and EDAM all show the same location.

Riding a fleet carrier. When the commander is aboard a carrier as it jumps,
docked or on foot, the game writes CarrierJump rather than FSDJump, and
nothing that keeps the location read it. Aboard VECTURA on 20 October as it
jumped from Col 285 Sector NK-R b20-0 to Kitchang Mu, EDLD went on showing Col
285 until the commander's own next jump or dock. CarrierJump now moves the
commander with the carrier, star position and local faction standings
included.

A journal line read before the game had finished writing it. A long event —
FSDJump with its factions and conflicts runs to several kilobytes — can reach
the journal in two writes. A read between them returned the first half; it
failed to parse and was skipped, then the second half failed and was skipped
too, so the event was lost. The jump is the longest line the game writes and
so the likeliest to be split, and a lost jump leaves the old system on screen;
anything else lost the same way went just as quietly, because the warning was
printed to a terminal the dashboards send to /dev/null. A half line is now
held until the rest arrives, and a line that still cannot be parsed is
recorded in the diagnostic log.

The body is also shown while approaching a planet in supercruise
(ApproachBody), and cleared on leaving it, rather than only after dropping
out.

### Fixed: EDLD threw away the comments in config.toml

When EDLD changed a value in `config.toml` itself — editing a radio station's
name or address, and now the interface — it replaced the whole line after the
`=`, taking any comment after the value with it. The file still
parsed and the value was right, so nothing said a note had gone. The value is
now replaced and the comment kept, including a `#` inside a quoted value,
which is part of the value rather than a comment.

A `[Profile.Section]` table — the form the example once offered for session
management — made EDLD convert the whole file on start by regenerating it
from parsed values: every setting kept, every comment in the file gone. Such
a table is now folded into its profile as `Section.Key` lines, by line, with
every comment where it was, and the result is checked to read as exactly the
same settings before it is written.

### Fixed: a blank JournalFolder stopped EDLD on Windows

A blank `JournalFolder` — what a new config has — is filled in by looking for
the game's own journal folder. Only the Steam/Proton locations on Linux were
looked for, so on Windows, where the folder is always `Saved Games\Frontier
Developments\Elite Dangerous`, EDLD stopped with an error until the path was
typed in, and the documentation called the setting required. It is found on
Windows now too.

### Fixed: every restart uploaded the game session again

At startup EDLD reads the current journal from its first line, so the
dashboard knows what has happened this game session. EDDN, EDSM, Inara and
EDAstro were handed that read-through as if it were new, and uploaded all of
it. Each restart mid-session — and Options restarts EDLD for some settings —
sent the session's jumps, docks, scans and docking requests again: on the
journal of 20 October, one restart re-sent 112 messages to EDDN, 293 events to
EDSM, 54 to Inara and 26 to EDAstro. Nothing reported it, because every one of
them was accepted.

Each uploader now records the time of the last journal event it handled, in
`<uploader>.sent.json` beside its other files, and does not send anything in
the read-through up to that time again. It still sees those events, so what it
knows of the current system, station and game version is unchanged. Started
after the game, EDLD still sends what happened before it started.

### Fixed: Inara's one-hour pause was prolonged, and the events in it lost

Inara allows two requests a minute, and the community-goal fetch counts with
the uploads; EDLD paced the two separately, so together they could exceed it.
On 18 October three restarts within five minutes — each re-sending the
session, above — were followed by Inara revoking the key for an hour. EDLD treated the answer
as a malformed request: it dropped the batch and carried on asking every thirty
seconds, each request refused and each batch dropped. It logged each refusal
as a routine batch failure.

Uploads and community-goal fetches now share one pace. When Inara says "Too
much requests", EDLD keeps the events, asks nothing more until the hour is up
— a restart included — logs once when it will try again, and then sends what
it kept.

### Fixed: queued uploads were deleted when re-sending them failed

When an upload fails, Inara, EDSM and EDAstro keep it in
`<uploader>.queue.jsonl` and send it at the next start. They sent the file and
then deleted it — but a batch that failed again while being re-sent was
appended to that same file first, and went with it. Events were lost exactly
when the service was still having trouble. The file is now set aside before
sending, so a second failure lands in a fresh one, and a send interrupted part
way through resumes where it stopped. The queue is also tried every five
minutes while EDLD runs, not only at the next start. EDSM queued a batch twice
when EDSM answered with an error status, and EDAstro now drops a batch EDAstro
refuses as malformed rather than retrying it for ever.

### Fixed: modules are named and rated as the outfitting screen shows them

The Type-11's and Anaconda Mk II's mining weapon, `hpt_miningtoolv2`, was
mapped to "Abrasion Blaster", a different weapon. And a weapon had no rating at
all — "3 Pulse Laser (Turret)" where the game shows 3F — while an internal's
rating was read from the "class" digit in its id, which is not always the
rating: a size 4 Large Planetary Vehicle Hangar is `class3` and rated F, a
fighter hangar `class1` and rated D.

Names, classes and ratings now come from EDCD's list of every module
(FDevIDs `outfitting.csv`), generated into `data/outfitting.py` by
`scripts/export_outfitting.py`: "3C Mining Volley Repeater (Fixed)", "3F Pulse
Laser (Turret)", "4F Mk II Large Planetary Vehicle Hangar", "8A Mk II
Supercharge Optimized Frame Shift Drive (SCO)". Every module name in the
journals from May to October was checked against it. Most journal names are
the game's abbreviations — "FSD (SCO)", "AFM Unit", "Heatsink", "Prospector"
— where the modules screen uses the full name the list has; where the game
names a module more fully, its name is kept: "0I Point Defence Turret", and
"Multi-Limpet Controller", hyphenated, which the list spells both ways. The
list's one slip — size 6 Mk II passenger cabins given as class 5 — is
corrected from the id. Every rating was also checked against EDSY's module
database: it corrects five (the AX Missile Racks and the medium Guardian Shard
Cannon turret) and supplies the modules the list lacks — the Anaconda Mk II's
size 6 Mk II Cargo Rack (6D), the smaller Corrosion Resistant Cargo Racks,
Prisoner Cells, which showed as "40 Passenger Cabin", and the Cargo Hatch
(1H), which showed as "Modular Cargo Bay Door". A size the list lacks takes
the rating its other sizes agree on — the Anaconda Mk II's size 6 Mk II Cargo
Rack is missing from it — and a module not in the list at all is still named
by EDLD's own rules, which were corrected too: a variant after the class —
`_fast`, `_strong` — was dropped, so Bi-Weave and Prismatic shield generators
showed as plain ones and Enhanced Performance Thrusters as plain thrusters; a
Hatch Breaker controller was called a Resource Siphon; and bobbleheads and
string lights are no longer listed as modules. The dossier had corrected a few
names for itself; it now uses the same names as the dashboard.

Stored modules showed a weapon by the game's short name ("Mining Volley
Repeater"), without size or mount: the test for a name EDLD knew looked for a
size-and-rating prefix, which a weapon's name never had. Modules read from Frontier's
API went through an import of a module that does not exist, which failed every
time, so they were never named by EDLD at all. A second import of the same
kind meant the fleet carrier was never read from the saved API data at
startup; both failures were swallowed without a word, and are now logged.

### Fixed: SRV damage was reported, and kept, as the ship's hull

Hull damage taken while driving belongs to the SRV, but EDLD wrote it into the
ship's hull and announced "Ship hull damaged". The ship then showed the SRV's
hull until the next repair, including after a restart, since the hull at
startup was taken from the last damage in the journals whichever vessel took
it. Damage in an SRV now goes to the SRV and the alert says "SRV hull"; the
startup hull knows which vessel each hit was on.

Session management still ends the game when the SRV's hull reaches the
threshold — an SRV lost with cargo aboard is a loss — but its reason now says
"SRV hull", and ending the game is logged as a warning in the debug log.

The same hull damage was also reported twice: the crew component announced
the player's hull alongside the alerts component. It now leaves that to
alerts.

### Fixed: the SRV's fuel was shown as the ship's

In an SRV or on foot, Status.json reports the SRV's or suit's fuel, which EDLD
read as the ship's main tank — a full ship shown as nearly empty, with the
fuel warning to match. Fuel is now read only while in the ship.

### Fixed: the overlay's commander panel had no location

It read a location field that nothing ever set, so it was always blank. It
now shows the system, and the body or station within it.

### Fixed: alert-feed updates did not redraw the Crew / Alerts window

An `alerts_update` event was missing from the windows' event dispatch, so a
change to the feed waited for the next unrelated refresh. Both the desktop
window and the terminal dashboard now redraw on it.

### Fixed: the terminal Options offered no Elite Dangerous theme

The terminal dashboard's theme list was its own copy and had fallen behind;
it now uses the same list as the desktop window.

### Fixed: the ship's hold counted a transfer twice when EDLD started mid-session

Start EDLD after moving cargo from the SRV to the ship in the same game
session, and the hold showed that cargo twice. In the case reported, the game
was ended by session management with 22 t of Rhodplumsite in the SRV; after
relaunching, those 22 t went to the ship, 44 t more were mined, and EDLD was
started before the 44 t went across. The ship held 66 t and EDLD — and the
overlay's cargo panel — showed 88 t.

At startup the cargo component rebuilds the hold by replaying the recent
journals, the current one included, to its last line. The preload then
replays the current journal again through the same handlers, so every
transfer, refine, purchase or sale already in the hold was applied a second
time. Session management was only the circumstance: any start after a
hold-changing event in the current journal did the same.

The restored hold now records the journal time it is correct as of, and the
preload skips hold events up to that time. The copy EDLD saves records it
too, so a restart that falls back to that copy is covered as well. Live events
are never skipped. The hold corrects itself on the next start, or on the next
Ship cargo event that lists its contents.

### Fixed: the sheet's dashboard said "No deposits match" for a lone deposit

Choosing a system or commodity with exactly one deposit — a single Rhodplumsite
site, in the case reported — showed "No deposits match this filter" although
the row was in Deposits. The dashboard sorts what the filter returns, and
Sheets' SORT takes its second argument as either a range of sort values or a
column number. One matching row makes the sort key a single value, which SORT
read as a column number; a system name is not one, the formula failed, and the
error was reported as no match. A single match is now shown as it is,
unsorted.

The fix is in the sheet's code, so a sheet picks it up from ED Dashboard →
Upgrade… once this reaches the branch it follows: sheet layout v3 rewrites the
dashboard formula. Nothing in Deposits changes.

### Fixed: survey bodies were never filled from the body catalog

A deposit on a body not scanned in the same session should take the body's
class, gravity, radius, atmosphere and volcanism from EDLD's body catalog.
The lookup called a method the catalog does not have, failed every time, and
logged it at INFO, so those columns went to the sheet blank. It now asks the
catalog properly, still fills only what is blank, and treats the catalog's
own blanks as unknown rather than as zero.

### Fixed: the deposit form was cut off on shorter terminals

The Ctrl+D form was one fixed box taller than a 40-row terminal, so on anything
shorter its bottom was cut off — Save and Cancel first. The fields now scroll
and the heading and buttons stay in view, down to a 24-row terminal. The
button row was also a row too short for its buttons at every size, which
clipped them in this form and in the Radio tab's Add and Edit Station forms.

### Fixed: the survey compass pointed at worked-out sites

Deposits marked depleted are left off the overlay's compass. Once the refill
time is known, a site comes back on the day it should have refilled.

### Fixed: drop-downs in the desktop window had no arrow

The style sheet styled the drop-down button, which stops Qt drawing the
platform's arrow, and gave it nothing in its place, so every drop-down read as
a text box. Each theme now draws an arrow in its own label color.

### Fixed: opening Options in the terminal dashboard counted as changing everything

Textual reports every field's starting value as a change when the Options
screen opens, and the screen recorded each one. So the "Restart required" note
showed before anything was touched, and Apply & Save after changing a single
setting wrote every setting on every tab — 124 of them with the example config
— and restarted EDLD, because Theme was among them. With a profile active they
were all written into the profile, where each one then hid the global value it
had copied; a later change to the global section had no effect on that
profile. Only a value that differs from what the field opened with is now a
change, and changing a field back drops it again.

If you have used Apply & Save from the terminal dashboard with a profile
active, that profile in `config.toml` may now hold a copy of every setting.
Removing the copies that match the global section restores the inheritance.

### Fixed: an Options button's answer ran off the terminal

In the terminal dashboard's Options, a button's answer was drawn beside the
button, so a long one — Check bindings lists a line per binding — ran off the
right-hand edge. It is now drawn beneath, the full width, and the desktop
window keeps its button at the top beside a long answer.

### Fixed: custom themes in the packaged binaries

Custom themes were read only from `themes/custom/` beside the code, which in a
packaged binary is inside the executable, so a binary could offer only the
built-in themes. They are now read from `themes/custom/` in EDLD's data
directory first, in every install, and from beside the code second, so themes
kept in a source checkout go on working. Where a name is in both, the data
directory's copy is used. The template's instructions are corrected to match,
and to name the `[UI]` section rather than `[GUI]`.

### Fixed: three settings that did nothing

- **`WarnNoKillsInitial`** now does what its comment always said. The no-kill
  alert is timed from the last kill, so before a session's first kill it could
  never fire. Now, dropping into a combat site — a RES, a nav beacon, a
  compromised beacon or a conflict zone — with no kill yet starts a clock, and
  after `WarnNoKillsInitial` minutes there without one, the inactivity alert
  fires once. Leaving the site or scoring a kill cancels it; `0` turns it off.
  Nothing happens anywhere else, so exploring or trading is never "inactive".
- **`[Overlay] MaxTargets`** sets how many of the nearest deposits the
  `survey_compass` panel lists, 1–9. The default is 4, which is what the panel
  always showed.
- **`[Overlay] SpanDegrees`** is removed. It was for a compass tape the panel
  does not draw.

### Fixed: Options closed EDLD in TUI mode

Ctrl+O ended the session in the terminal dashboard while the same screen worked
in the desktop window. The Survey tab built its Amount and Density pickers with
an initial value of `None`, which current Textual rejects when the picker is
mounted, and an error there ends the app — so opening Options at all, on any
tab, took EDLD down. The deposit dialog had been fixed for the same thing
earlier; these two were missed. Both now start blank, and a test checks that no
picker anywhere is built that way.

A blank picker also read back wrongly in both the Options screen and the
deposit dialog: as the text `Select.NULL` rather than as nothing, so an Amount
or Density left blank on purpose was rejected as not one of Low, Medium or
High. It now reads as empty.

### Fixed: the last session shown as this one until a mode was picked

A session ended at Shutdown at 02:02 and the game was launched again at 20:53
that evening. Sitting at the main menu, EDLD still showed the previous night as
this session — 153.01M earned on Career's Session tab, and 7.14M/hr on the
overlay, the same income divided by the 21 hours since it began. The
boundary was only tested at `LoadGame`, when a mode is picked, and a commander
can wait at the main menu as long as they like.

The test now runs when the game is launched (its new journal's `Fileheader`),
so the old session is cleared there; the new one still starts at `LoadGame`.
A relaunch within 15 minutes, and part 2 of a journal, still continue the
session. Documented in
[docs/CONFIGURATION.md](docs/CONFIGURATION.md#what-a-session-is).

### Fixed: one surface deposit became three

A Low Temp. Diamonds site on Kitchang Mu 3 d, recorded from the deposit form and
then refined with five rigs, reached the shared sheet as three deposits. Two
faults, either of which was enough.

The form keyed the deposit on what was typed. A commander types the name the
game shows, "Low Temp. Diamonds", which squashed to `lowtempdiamonds`; every
refine carries the game's symbol, `lowtemperaturediamond`. Deposits are matched
only within one commodity, so not one refine could find the deposit recorded by
hand, 90 m away. The same was true of anything fetched from the sheet, which
holds the display name and was stored under it. Names are now resolved to the
game's symbol everywhere — the form, refines, and the sheet — from a table
learned from every refine and from the market catalog, seeded with the names
that differ (Low Temp. Diamonds, Void Opals).

A rig site is also wider than the old 100 m match. The SRV refines wherever it
picks up fragments, and the two refine batches at this site landed 180 m apart,
so the second became a deposit of its own. The radius is now 200 m: still half
the closest spacing between real deposits, and the nearer deposit wins where
two are in range.

Stores already holding a site twice are repaired at startup. Rows are re-keyed
to the game's symbol, deposits of one commodity within the radius of an older
one are folded into it — the oldest keeps its id, position, rigs and notes, and
the refine counts add up — and the merged rows are deleted from the shared
sheet on the next publish. For this site that leaves `62cb28f82f30` with 152
refines and 5 rigs, and removes `96bcb13bc7e8` and `1452a7cc00a0` from the
sheet. A deposit another commander published under a different id for a site
held here is now merged into the local one when it is fetched, rather than
added beside it.

### Fixed: session rates used each activity's own clock, and a restart undid a session reset

Every per-hour figure in the Session tab divided by a clock of its own: the
time since that activity's first event, not the length of the session. Merits
earned over the last hour of a five-hour session read as if they had all come
in one hour, and every row ran at a different speed from the session clock
printed above it. Each rate now divides by the session clock — the one the
Session tab shows — and so does mining's tons per hour.

A manual reset (Session → Reset Session Counters, or Ctrl+R) was kept across a
restart only as a clock time. The journal replay at startup then counted every
event from before the reset back in, and the first replayed LoadGame cleared
the reset altogether, so after a restart the figures were those of the whole
game session again. The reset is now replayed where it happened: counters are
cleared at the first event after it, the clock starts from it, and a later
LoadGame still begins a new session as before. A reset is also now written to
the log, since it discards the session's figures and nothing else recorded
that it happened; a reset nobody remembered making looked exactly like
counting that had gone wrong.

### Fixed: the Type-11 Prospector was listed as "LakonMiner"

Commander → Ships named the ship being flown by Frontier's internal id. CAPI
sends that id as the ship's name and leaves the localized name empty for most
hulls, and the current ship — unlike the stored ones — used the id as the
display name without looking it up. The Lynx Highliner was listed as
"Mediumtransport01" for a second reason: it was missing from the ship table.
It has been added, and any ship name the game spells out in the journal
(shipyards, stored ships, swaps, loadouts) is now learned as it goes by, so a
ship released after the table was written shows its real name rather than a
title-cased id. CAPI's shipyard list had the same fault and is fixed with it.

### Fixed: the desktop window's Wallet tab was always blank

The Commander window had two methods called `_kv`, one filling the Info tab
and one the Wallet tab. The second definition replaced the first, so every
Wallet row was written to a row that did not exist and nothing was shown.
The terminal dashboard was unaffected.

### Fixed: a game at the main menu, or docked and idle, was reported as not running

EDLD decides whether the game is running from two signals, and on Linux both
failed at once. Status.json was taken as proof of life only if it had been
written in the last ninety seconds, but the game rewrites it only when
something it reports changes, and at the main menu or docked and idle nothing
does. The fallback looked for the game's process by name, and under Proton the
kernel keeps the first fifteen characters of a process name, so the game runs
as `EliteDangerous6` and the name never matched. Session management's kill has
always searched the command line instead, which is why it found the game when
this did not.

The process is now found by its command line, on the argument that is the
executable itself, with either path separator, since under Proton it is a
Windows path. Where psutil is missing — it is a distro package for source
installs, and a virtualenv may not see it — Linux's /proc gives the same
answer. Status.json still counts as proof of life when it is fresh, which is
what covers a game running on another machine. The not-in-game alerts and the
mobile client's "game not running" both read this.

### Fixed: a cargo or market change read mid-write was lost until the next one

Cargo.json and Market.json are followed by a watcher that looks at them every
two seconds, and each check decided whether the file had changed by its
modification time. It recorded that time before reading the file, so a check
that landed while the game was rewriting it — the game truncates these files
and writes them again in place — read nothing, marked that version as handled,
and never looked at it again. The hold or the market then stayed wrong until
the cargo or the market next changed. The commodity catalog had the same
flaw. A version is now marked handled only once it has been read whole, and a
version is its modification time and its size together, so two writes in the
same second on a share or FAT drive that keeps whole seconds are no longer one.

It was invisible twice over. A lost update looks exactly like a game that has
not written anything yet, and the market watcher ended in `except Exception:
pass`, so a watcher failing on every tick looked like a market that never
changed; it now logs the first of each distinct fault. The test suite hit the
race about one run in eight, as a failure that would not reproduce on rerun,
which is how it was found.

### Fixed: a development build announced every release as an update

The update check compared versions it understood as `YYYYMMDD` with an optional
letter, and a `-dev` build is neither, so it scored as version zero. Every
release on GitHub then looked newer — including one older than the build being
run — and a development build carried a permanent "Update available" notice
that meant nothing. `20260926-dev` now sorts as the work leading up to
`20260926`: after every older release, before that one. A malformed tag still
sorts first rather than stopping EDLD from starting.

### Fixed: the release build stopped on PySide6 6.12

PySide6 6.12 moved Qt's PDF and WebEngine modules out of PySide6-Addons into
wheels of their own, PySide6-Pdf and PySide6-WebEngine, which the PySide6
package now depends on. Like the rest of Qt for Python they carry no license
file of their own — their license is the LGPL text already in `licenses/` —
but the build's license collection only knew to excuse the old names, so it
stopped the build for two packages with no license. Nothing pins PySide6
below 6.12, so the next CI release would have installed it and failed. They
are now excused alongside Essentials and Addons.

### Fixed: smaller things found while taking screenshots

- The desktop window's Options button read "Apply Save", with the S
  underlined: Qt takes a single `&` as a keyboard-shortcut marker.
- Notes in the terminal dashboard's Options ran off the right-hand edge rather
  than wrapping — the Dossier tab's explanation and its "Written to" path.
- `example.config.toml` had no `PrimaryInstance`, so every start with a config
  copied from it warned that the setting was missing.

### Docs: a privacy policy

`docs/PRIVACY.md` is now EDLD's privacy policy rather than a page of notes: it
names Indevlin, LLC as the publisher, gives an effective date and a contact,
and adds what was missing — downloads and their logs, email and bug reports,
children, your rights, and how changes are announced — to the existing list of
every outside service EDLD can talk to and what it sends. Its links are full
addresses, because the same file is published word for word at
[indevlin.com/privacy/edld](https://www.indevlin.com/privacy/edld/); it keeps
typographic quotes so that it prints the same there as on GitHub.

### Docs: a full sweep, and every screenshot retaken

Every document was checked against the code. What was wrong, missing or out of
date is fixed:

- **README** — the feature list covers on-foot, Odyssey and income statistics,
  alerts for carrier jumps and an expired Frontier sign-in, the body catalog,
  the route follower, the overlay's visibility tweaks and the dossier. Rows for
  a career block and a documentation viewer that do not exist are gone, and
  "plugin architecture" now describes components and profiles as they are.
  Quick start lists `--tui`, `--headless` and `--version`; the keys table gains
  Ctrl+P; data directories are given for all three systems; the disclaimer
  covers session management, third-party services and the license's warranty.
- **New: [Data and Privacy](docs/PRIVACY.md)** — every outside service EDLD can
  talk to, when, and what it sends; what stays local; and what a secondary
  instance leaves out.
- **Configuration** — four defaults corrected, five missing `[LogLevels]` keys
  added, and profile examples written with dotted keys.
- **Settings tables** for the overlay and the surface survey, in their own
  guides.
- **Install, Building, Licensing, third-party notices, Theming, Server, Roadmap
  and the guides** — Python 3.11, Fedora steps, the server build's artefact
  names and licenses, the fonts, the newer libraries and services, signed
  release tags, and headings and footers fixed.
- **Screenshots** — the dossier's Fleet and ship pages, the visibility tweaks
  side by side over dark and bright scenes, and a gallery of the built-in
  themes; the Discord quarter-hour summary is now shown where it is described.

For this release every document was checked against the code again. The
configuration reference, the example config and the feature guides cover
every setting, with its default. Server mode and EDAM are documented as
released rather than experimental. The terminal output reference names the
twelve sigil tags added since it was written; the theming guide said a theme
change applied at once, where it restarts EDLD; the session management table
marked hot settings as needing a restart; and the remote access guide walked
through an `edld_launch.sh` that was never in the repository — it now is, as
`scripts/edld_launch.sh`. The Inara and EDSM settings no longer list a
`CommanderName` neither has. Every screenshot of EDCARS, the Dashboard, the
terminal dashboard, Options — the new Automation, Backups, Callouts, Routes
and EDSM Log tabs included — and the sell table has been retaken.

## Released in 20260926

### Fixed: installing into a blank spreadsheet built no dashboard

Pasting `Loader.gs` into a new spreadsheet and running Install produced a bare
`Deposits` tab beside Google's empty `Sheet1`, and nothing else. The upgrade
steps only ever adjusted tabs a sheet already had, on the assumption that every
sheet began as an import of `Mining_Dashboard.xlsx` — which the loader made
unnecessary and nobody would think to do first.

Upgrade now builds whichever of Dashboard, Settings, Queries and Themes a sheet
is missing (`sheets/Template.gs`, sheet layout v2), orders them, hides Queries
and Themes, and removes Google's empty default tab once there are real ones —
only an empty tab with that kind of name, and only when something was built.
A tab that exists is never rewritten. So a blank spreadsheet, a sheet that only
ever had the receiver, and one started from the xlsx all end up the same, and a
sheet already on layout v1 gains its tabs on its next Upgrade. **Repair
dashboard formulas** rebuilds a tab that has been deleted.

The content is not written twice. `build_bundle.py` reads the template's
constants out of `build_dashboard.py` — which now keeps every label, hint,
placeholder, preset and formula as a named literal — into the bundle as
`TEMPLATE`, and `tests/test_sheets_template.py` builds the tabs in a sheet and
compares them with the xlsx cell for cell. That comparison found one fault
before it shipped: a role description beginning with an apostrophe lost it,
because Sheets reads a leading `'` as its "this is text" marker. Template text
now goes through the same escaping as deposit values.

Settings!D1, the release line, is refreshed on every install unless the owner
has put their own text there. The manifest lists each layout step by name, so
Upgrade's confirmation says what it will do before it fetches anything.

`tests/gas_fake.js` now refuses any read it does not implement. It used to
answer them with a placeholder, which let a test pass against code that never
saw the value it asked for.

### Fixed: a sheet could only upgrade from a tagged release

Upgrade fetched the sheet code from the git tag the manifest named, so it
worked only once a release had been tagged — and trying it first meant
publishing one. On `dev` the manifest named `20260924-dev`, a tag that did not
exist, and Upgrade stopped with HTTP 404. The manifest itself was also stale:
the version file had moved to `20260926-dev` without a rebuild.

A sheet now follows a branch. It reads `sheets/release.json` from that branch
and the bundle from beside it; the manifest names the bundle by file name
only, and the loader accepts nothing else, so it cannot be pointed at another
address. Sheets follow `main`, which makes merging to `main` the sheet release.
**ED Dashboard → Update from branch…** switches a sheet to `dev` — or any
branch — to try sheet code before it is merged or tagged. No tag or GitHub
Release is involved at any point.

"Up to date" is now decided by the bundle's hash rather than its version, since
a development branch keeps one version across many commits. The confirmation
shows short hashes when versions tie, says which branch the code comes from,
and warns when stepping back to code that expects an older layout. A branch
with no sheet release says so and suggests another branch instead of reporting
a 404. A hash mismatch — usually GitHub's raw-file cache still serving the
previous copy for a few minutes after a push — says to wait and retry.
**About** shows the branch, the installed hash and where it came from.

`Loader.gs` changed; it has not been on `main`, so no sheet outside testing is
affected, but a sheet that installed the earlier one needs it pasted again.

### Fixed: a manual release run on a branch failed every smoke test

Running the release workflow by hand on `dev` built all three binaries and then
failed each one's smoke test: the workflow's `VERSION` is the ref name, which on
a branch is the branch — `dev` — while the binary correctly reported the
version file. The binaries and checksums jobs now take the version from the
verify job, which reads the version file, so a dry run on any branch builds,
tests and names its artefacts correctly and publishes nothing.
`tests/test_release_workflow.py` pins it.

### Added: a stale sheet bundle stops a release

`sheets/build_bundle.py` builds the sheet bundle and its manifest with the
standard library alone; `build_dashboard.py` now calls it. Its `--check` runs
in the release workflow's verify job and in `scripts/build_local.sh`, so a
version bump without a rebuild fails in seconds, naming the command to run,
instead of shipping a manifest for another version.

### Added: a survey sheet upgrades itself, from its own menu

Upgrading a shared sheet meant pasting new script files into Apps Script,
redeploying, and hoping nothing was missed — for every sheet, every release.
Now the owner pastes one file, `sheets/Loader.gs`, once. After that, upgrading
EDLD and then running **ED Dashboard → Upgrade…** in the sheet is the whole
job.

Upgrade reads `sheets/release.json` from `main`, shows the owner the version and
what will change, and on their say-so fetches the sheet code from that
release's tag, checks its SHA-256 against the manifest, copies `Deposits` to a
hidden backup tab, installs the code and runs the sheet's upgrade steps. Steps
are recorded as they complete, so an interrupted upgrade resumes; running it
on an up-to-date sheet says so and changes nothing. Deposits are only ever
added to, Settings values are left alone, EDLD's writes wait on the same lock
while it runs, and the web app's URL and token do not change.

The code cannot replace its own files: the Apps Script API that would allow it
is off in the hidden Cloud project every sheet script gets, and turning it on
is a Cloud console visit per owner — exactly what the sheet promises nobody
needs. So `Loader.gs` never changes. It holds the entry points Google calls and
runs the real code, which Upgrade stores in the script's properties and the
loader re-checks against its hash every time it loads it. Code is fetched only
from `raw.githubusercontent.com` and only at the address the manifest names. A
release that needs a newer loader says so and stops.

The token moves out of the code, which an upgrade replaces, into the script's
properties: **ED Dashboard → Set sheet token…** sets or changes it, and
revoking a commander no longer needs a redeploy. **About** shows what is
installed, and **Test connection** in EDLD names the release a sheet runs and,
when it is too old, says to run Upgrade.

A sheet set up before this needs one last manual pass — copy the token, paste
`Loader.gs` over the old files, run Upgrade, redeploy once — described in
`sheets/README.md`. Existing deposits, the URL and the token all carry over.

`build_dashboard.py` now also writes `sheets/edld_sheet.js`, the bundle the
loader installs (`Code.gs`, `Dashboard.gs` and the new `Upgrade.gs`), and
`sheets/release.json`; both are committed and must be rebuilt after bumping
`version`, which the tests enforce. `tests/test_sheets_loader.py` runs the real
loader and bundle under Node against a stand-in for Google's services
(`tests/gas_fake.js`), taking an old template sheet through a full upgrade and
checking every refusal.

### Added: notes on a surface deposit

The deposit window (**Ctrl+D**) has a **Notes** box at the bottom, several
lines tall in both interfaces, for anything the next commander should know
about a site — the way in, a hazard, what else is on the ridge. It opens
holding the current note, so clearing it removes the note: the one field in the
form where an empty box means nothing rather than leave-it-alone. Notes are
limited to 1000 characters and stored as plain text.

Notes are shared on the survey sheet and read back from it. They do not merge
like the fields around them, which are observations and follow the freshest
sighting. A note is somebody's writing, so it carries its own timestamp,
`notes_updated`, and the most recently written note wins — a blank one
included, which is how a note is withdrawn. Following `last_confirmed` instead
would have let anyone who drove onto a site re-send a copy they imported weeks
ago and put back text its author had since changed.

The sheet gains `notes` and `notes_updated` columns, and the dashboard template
a wrapped **Notes** column at the end of its table. Anything Sheets would run
as a formula — text starting with `=`, `+`, `-` or `@` — is now stored as
text, in every column, so a note cannot execute in a reader's copy of the sheet.

An existing sheet gets the columns, the Notes column and everything else here
from **ED Dashboard → Upgrade…** — see the next entry. An old script accepts
writes and drops the fields it has no column for, so **Test connection** now
compares the script's column count with EDLD's and says so instead of
reporting success.

The survey store moves to schema version 2, adding the columns; existing
deposits are kept and nothing is re-queued for publishing.

### Changed: depletion is a date, never an amount

Amount and density describe what a site holds when it is full. "Depleted" was
an amount, which meant working a site out overwrote the High it had held, and
somebody had to remember to put it back once the site refilled. It is gone from
the Amount list. The depletion date is now the whole of how a worked-out site
is recorded, shown and shared: **Mark depleted** stamps today, the form's date
records an earlier day, and neither touches the amount.

A store that has `Depleted` as an amount keeps the fact as a dated log line —
its last confirmation, if nothing already dated it — and the amount becomes
blank. The sheet stops serving `Depleted`, clears it from a row the next time
the row is written, and **Repair dashboard formulas** clears it from a template
sheet at once. The overlay no longer has a color for it.

How long a site takes to refill is not yet known. `REPLENISH_DAYS` in
`core/mining_db.py` is `None` and `replenishes_on()` answers nothing until it
is; setting it will turn every depletion date already recorded into a refresh
date.

On the sheet the latest depletion date now wins, whoever sent it. It was
following `last_confirmed`, so a commander confirming a site could replace a
newer date with an older one. The date is also written as text: Sheets parsed a
bare day into a date in the spreadsheet's timezone and handed back a timestamp
that could land on a different day.

### Changed: amount and density change only when corrected

A later sighting could overwrite an assessment. The sheet replaced amount and
density whenever a report carried a newer `last_confirmed`, and every drive-by
of a site republishes it — so a commander who had imported "High" weeks ago
could put it back over somebody's correction just by parking on the rock.

Amount and both densities now fill blanks and otherwise change only when a
commander corrects them in the form. A correction stamps `assessment_updated`,
and on the sheet and on import only a newer stamp replaces a value that is
already there. The sheet gains an `assessment_updated` column.

### Fixed: a carrier jump test that passed only on machines set to UTC

`test_schedule_reports_name_ident_destination_and_countdown` expected the
departure clock in UTC, but the notification prints it in local time unless
`UseUTC` is set, which is the intended behavior. On any machine not set to UTC
the suite reported a failure in code that was working correctly. It went
unnoticed because every place the suite had been run, the GitHub runners
included, runs on UTC. The test now converts the departure the same way the
notification does, and a second test covers `UseUTC`, the case the old
assertion had been checking without meaning to.

### Added: edit a radio station from the Radio tab

A **✎** now sits between **+** and **−** beside the station list, in both
interfaces. It opens the selected station's name and stream address for
editing, with the same checks as adding a station, and writes the change with
the same line-by-line editor, so nothing else in `config.toml` moves. Until now
the only way to correct a mistyped address was to delete the station and add
it again, which gave it a new Id and lost it as the remembered station, or to
edit the file by hand. The station keeps its Id. The change is saved where the
station already lives, the loaded profile when it defines the station and
`[Radio]` otherwise, and the form says which, because writing a profile's
station globally would change nothing and writing a global one into the profile
would quietly fork it for that profile alone. Editing the station that is
playing retunes it to the new address rather than leaving it stopped, and a
new name shows under On air at once; On air previously showed the name the
stream was started with, which would have gone stale after a rename.

### Fixed: the overlay froze on its last frame after Apply & Save

The overlay draws from the same state as both dashboards, yet it could sit on
screen reading SRV 22/72 while the Ship window beside it read 45/72, with the
income rate behind as well. Nothing was wrong with the numbers; the overlay had
simply stopped updating. Reloading the config after Apply & Save built a new
renderer client and dropped the old one without stopping it, so the old
renderer stayed on screen showing whatever it was last sent, while every later
frame went to the new client, which had never been started and so refused
them. From then on the overlay was a snapshot of the moment the button was
pressed, drifting further from the dashboard with every event. It was
invisible because the only record was a TRACE line reading `sent=False` twice a
second, which says nothing unless you already know to look for it. A
layout-only change now keeps the running renderer, a change to the window
settings stops the old renderer before starting its replacement, and switching
the overlay off takes it off the screen. A renderer that goes away for any
reason is now reported once at INFO and restarted after a short pause, rather
than being abandoned in silence. Two smaller faults went with it: the overlay
only noticed config changes if it had been enabled when EDLD started, so
switching it on in Preferences did nothing until the next launch, and
unplacing every panel left the last frame up indefinitely.

### Fixed: release verification could not find the public key

`scripts/verify_release.sh` and `docs/SIGNING.md` both said the release public
key was committed to the repository as `signing_key.pub`, and the script sent
anyone without it to a download link for that file. It was never committed —
`.gitignore` excludes `*.pub` — so the link was a 404 and nobody outside could
check a release signature at all. The key is now in the repository at
`signing/id_ed25519_signing.pub`, and the script and the documentation point
there. The script also checks the key's fingerprint before using it, and
refuses a key file that is not the release key, since a key file downloaded
beside a manifest can be swapped as easily as the manifest can. The
fingerprint is published in `docs/SIGNING.md`.

### Fixed: profile credentials were written in full to every trace log

The `--trace` header redacts credentials, but it only looked at the key sitting
directly beside each value. A profile holds its overrides as nested tables, so
in `[EDP1]` the key beside the EDSM API key is `EDSM`, not `ApiKey`, and the
whole table was written out as it stood. Every profile-level EDSM, Inara and
Colonization API key, the Surface Survey token and the Discord webhook URL went
into every trace log, while the top-level copies of the same settings a few
lines above were correctly redacted, which is what made the leak easy to miss
when reading the file. Redaction now walks nested tables to any depth, and a
table whose own name is credential-shaped is hidden whole. The tests only ever
exercised flat sections, which is why they passed; they now use the shape of a
real profile.

### Fixed: `--terminal` never read Status.json, and lost every live surface refine

The Status.json poller was started by the two dashboards and not by terminal
mode, so a terminal session never saw live fuel, balance or shield changes.
Worse, the poller is also what records surface positions, and surface-mining
deposits are joined against those positions; with none recorded, every live
refine was treated as a ring refine and discarded. Nothing was logged, because
a ring refine is the ordinary case. Terminal mode now starts the poller too.

### Fixed: `--terminal` held every dashboard redraw request in memory

The journal reader, the Status.json poller and the components post redraw
requests to a queue in every mode, but only the dashboards ever read it. In
terminal mode the queue grew for as long as EDLD ran, which is precisely the
mode people leave running through day-long AFK sessions. Terminal mode now
empties it.

---

## Released in 20260923

### Added: a Radio tab in the Crew / Alerts window

Radio Sidewinder, Hutton Orbital Radio and Radio Skvortsov can now be played
from inside EDLD, in both the terminal dashboard and the desktop window: a
station list, Play/Stop, volume down and up, mute, and the song title where the
station sends one. Nothing plays until Play is pressed. The last station chosen
is selected again at the next launch but not started, and volume, mute and
that station are kept in `radio.json` in the data directory rather than in
`config.toml`, so turning the volume down never rewrites a hand-commented
config.

Stations live in a new `[Radio]` section as two keys each, `Name_<Id>` and
`Url_<Id>`. Profiles add, rename, repoint or hide stations with the usual
dotted keys, and an empty URL is how a default is hidden, since deleted default
keys are put back at startup like any other. The flat layout is not a style
choice: `config_to_toml`, which Preferences saves with, writes only scalars
under bare keys, so an array of stations would have been flattened to a string
and a station name with a space in it could not have been a key. Either would
have lost every added station the first time anyone pressed Apply & Save.
`[Radio]` is also now a standard section, without which migration and backfill
would have treated it as a profile. The list follows hot-reload, and a station
hidden or repointed while it plays is stopped. `docs/CONFIGURATION.md`
documents all of it.

Playback is `core/radio.py`, one player shared by both front ends, with
miniaudio (MIT) doing the decoding and output, so there is no player to install.
It plays MP3, Ogg Vorbis and FLAC, and follows `.m3u` and `.pls` addresses. All
three default stations are MP3. miniaudio's own Icecast client was not used: it
connects twice, and its second connection is given no SSL context, so in a
frozen build HTTPS would have failed in a background thread after the first
connection had reported success, after which its reader waits for data forever.
That is a station that says it is playing and makes no sound. The reader here
makes one connection and returns end-of-stream when it stops, and every way a
station can fail arrives in the tab as a message instead: AAC, AAC+, Opus and
HLS streams by name, a web page where a stream was expected, an HTTP error, an
unreachable host, a rejected certificate, a stall, a dropped connection, data
that will not decode, and no audio device. miniaudio falls back to a null
device that accepts audio and plays nothing when a machine has no output; that
is refused as "no audio output device found". A `[Radio]` entry that cannot be
used is listed under Config in the tab rather than left out without comment.

The window's own rule was that an alert needing a tab change is an alert
missed, so any new alert brings the Crew / Alerts tab back to the front while
the radio carries on. Alerts already standing when the window opens do not.

Both tabs draw the same view from one `RadioController`, and a test checks
their controls match. Everything the terminal tab shows is passed as plain
text rather than markup: song titles come from the station, and a problem line
quoting `[Radio]` lost the word entirely when Textual read it as a tag, while
one containing `[/b]` would have raised.

`tests/test_radio.py` drives the real decoder and the real audio callback
against a local Icecast-style server through miniaudio's null backend, which
consumes samples in real time without a sound card, and covers each failure
above.

miniaudio is bundled in all three binaries, so the radio works without
installing anything. Playback is otherwise only exercised by pressing Play, so
a binary missing miniaudio's compiled half would have shipped looking fine;
`--selftest`, which the release workflow runs against each platform's binary,
now decodes a short embedded MP3 through the same reader and decoder a station
uses, needing neither a network nor a sound card.

### Added: add and delete radio stations from the Radio tab

A **+** and **−** beside the station list, in both interfaces. **+** opens a
form for a name, a stream address, and where to keep it — Global (preselected)
or the profile loaded now, which is disabled when there is none. **−** deletes
the selected station after a confirmation that says exactly what will change,
and stops it first if it is playing. A default station is hidden by blanking
its address rather than deleted, since deleted default lines come back at the
next launch. The new station is selected but not started. The logic lives in
`RadioController`, shared by both forms, so validation messages, the Id made
from the name, and what a delete touches are identical in each.

Both write `config.toml` through a new `edit_config_keys()` rather than
`ConfigManager.save()`, which regenerates the file from parsed values and would
have thrown away every comment in a file most people copied from the commented
example — as the side effect of adding a radio station. The new editor works
line by line like the defaults backfill: a key is replaced where it stands with
its alignment kept, a new one goes at the end of its table, a profile's keys go
under `[EDP1.Radio]` if the file has that table and as dotted lines under
`[EDP1]` otherwise. Line editing cannot see all of TOML, so the result is
parsed and compared with the intended document before anything is written, and
anything else is refused with the file left byte-for-byte as it was; the write
itself goes through a temporary file and keeps the file's permissions, since
it can hold credentials. That check caught a real case while this was being
built: deleting the last dotted `Radio.*` key removes the table outright,
which the comparison now treats the same as an emptied `[EDP1.Radio]`.

After a write the config is re-read at once through a new
`ConfigManager.reload_now()`. Waiting for hot-reload would not do: it compares
modification times, and two edits inside the filesystem's timestamp resolution
look like one.

The desktop theme gained a radio-button style. These are the first radio
buttons in the desktop window, and without one the platform draws the
indicator in the window color, so the unchecked choice was invisible.

### Added: a dashboard template for the shared survey sheet

`sheets/Mining_Dashboard.xlsx` is a starting spreadsheet for squadrons that
publish their survey: import it into Google Drive, save it as a Google Sheet,
and bind `Code.gs` to it as before. It arrives with an empty `Deposits` tab
carrying the header row, so the receiver writes straight into it, and with
placeholders on the Settings tab for the squadron and the commander who
maintains it, from which the dashboard takes its title.

The Dashboard tab is the read side for people who open the sheet rather than
run EDLD. Choose a system, a commodity or both, and a table of matching
deposits appears — body, gravity, mining site, amount, density, rigs and when
it was worked out. Rows alternate in color, High amounts and densities are
highlighted and Low ones dimmed, and depleted deposits are struck through.
Deposits flagged as test data are left out, as they are from EDLD's own reads.

The table sorts by any column, from Sort By and Order beside the filters or by
clicking a header, and the sorted header carries ▲ or ▼. Amount and Density
sort by rank — Depleted, Low, Medium, High — rather than alphabetically. The
sort is done inside the table's formula: the table is one `FILTER` expression,
and Sheets cannot reorder a formula's output in place, so Data → Sort range
over it either fails or is undone at the next recalculation.

It is styled after the game's HUD, with five color presets — Classic HUD,
Federation, Empire, Alliance and Thargoid — and a Custom set of twelve hex
codes on the Settings tab, plus a choice of title and body font. Sheets cannot
color a cell from a formula, so something has to turn those codes into
formatting: that is `sheets/Dashboard.gs`, a second script beside `Code.gs` in
the same project, which re-applies the theme whenever Settings changes and
adds the click-to-sort. Without it the template shows Classic HUD and sorts
from the dropdowns only.

An xlsx cell cannot hold `FILTER`, `LET` or an array literal over ranges, so
the template stores those formulas in the wrapper Google's own xlsx export
uses, which Sheets unwraps on import. **ED Dashboard → Repair dashboard
formulas** rewrites them if an import ever does not. Both the template and the
repair take the formula text from `FORMULAS` in `Dashboard.gs`, so they cannot
disagree.

`sheets/build_dashboard.py` generates the template, stamping it with the
`version` file's datestamp. The table picks `Deposits` columns by letter, so
it depends on `COLUMNS` in `Code.gs` the way `core/sheets_publish.py` does, and
nothing would raise if they drifted; the dashboard would show the wrong field.
`tests/test_sheets_dashboard.py` checks every letter against `COLUMNS`, the
sort rank against `AMOUNT_LEVELS` and `DENSITY_LEVELS` in `core/mining_db.py`,
the script's fallback palette against the template's, and that the committed
template is what the build produces now. openpyxl, which the build and the
last check use, is in `requirements-dev.txt`; it is never bundled.

### Fixed: the radio could not load in any release binary

miniaudio's compiled half imports cffi's C runtime, `_cffi_backend`, from its
own C initialiser. PyInstaller follows Python imports, not ones made from C,
and nothing in Python imports `_cffi_backend`, so it was left out of the
bundle. All three binaries built without complaint and would have shipped with
a Radio tab that failed on the first press of Play. The `--selftest` radio
check added with the Radio tab caught it on every platform in the release
workflow, before anything was published. `_cffi_backend` is now a named hidden
import, and `tests/test_dependencies.py` checks it stays one.

### Fixed: the binaries carried none of their dependencies' license texts

Textual, Rich, discord-webhook, requests, psutil and a dozen packages beneath
them are MIT, BSD or Apache 2.0. Permissive, but each sets one condition: its
copyright and license text accompany every copy, plus the NOTICE file for
Apache. A binary is a copy of every package inside it, and PyInstaller bundles
the code while leaving the package metadata, where those texts live, behind.
`licenses/` held only the GPL and LGPL texts for Qt, so every release so far
has shipped the rest without them.

The build now copies each bundled package's license files from the build
environment's own metadata into `licenses/third-party/<package>-<version>/`,
following `requirements.txt` and everything it pulls in, so the texts always
match the versions actually shipped and a new dependency cannot be forgotten.
A bundled package with no license file stops the build. `--selftest` fails a
frozen binary that carries none, and `tests/test_dependencies.py` checks the
collector finds one for every bundled package.

### Changed: the requirements files match what EDLD imports

`requirements.txt` declared cryptography, which nothing imports. It was listed
in the notices as "Frontier CAPI token storage", which was never true: CAPI
tokens are stored as plain JSON in the commander's data directory. It is gone
from the requirements, `install.sh`, and the install commands and tables in
`README.md` and `INSTALL.md`. Rich, which the terminal blocks import directly,
is now declared rather than assumed to arrive with Textual.

`requirements-dev.txt` declared Pillow for `scripts/generate_icons.py`, which
does not exist; the icons are committed. It is gone. pytest and pyflakes, which
the tests need, are added, and so is PyPA's `packaging`, which the license
collector uses. `tests/test_dependencies.py` compares both files with the
imports in both directions: an undeclared import fails, and so does a declared
package nothing imports.

### Fixed: `scripts/build_local.sh --dir` failed before building

It passed `-D` to PyInstaller alongside `packaging/edld.spec`, and PyInstaller
refuses layout options when given a spec file, so the directory build exited
with a usage error every time. The spec now chooses the layout from
`EDLD_ONEDIR=1`, which the script sets, and the script finds the executable
inside `dist/EDLD/` where that layout puts it. The build's preflight also
checks for miniaudio now.

### Fixed: a CAPI token file that failed to save said nothing

`_save_tokens` swallowed any error. A refreshed token that could not be written
worked for the rest of that run and then demanded a new Frontier login at the
next launch, with nothing recorded to say why. Failures to save or read the
token file are now written to the debug log, as the exception only; no token
content is logged.

### Fixed: the desktop Crew / Alerts window stopped updating with crew hired

`gui/blocks/status.py` called `fmt_crew_active` without importing it, so every
redraw raised as soon as hired crew had a hire date. The Active and Paid rows
never filled in, and because alerts are drawn after crew, the window's alert
feed stopped updating too. The terminal window has its own copy of the helper
and was unaffected.

### Fixed: accepting a massacre mission never refreshed the dashboard

`_on_massacre_accepted` read `settings`, a local of the event handler it was
lifted out of, to check for a full stack. Every live acceptance raised there,
after the "Accepted massacre mission" line and before the "Stack full" notice
and the dashboard repaint, so a full stack was never announced and the
Objectives window only caught up at the next unrelated event.

### Fixed: a window that failed to redraw said nothing

Both front ends guard each window's redraw so one fault cannot take the
dashboard down, and both guards were `except Exception: pass`. That is why the
two faults above went unnoticed. A redraw fault is now written to the debug log
with its traceback and shown as a standing fault in the Alerts feed, once per
window and fault since redraws run many times a second.

`tests/test_undefined_names.py` runs pyflakes over the whole tree and fails on
any undefined name, and would have caught both. It skips where pyflakes is not
installed.

---

## Released in 20260922

### Fixed: Ctrl+D closed EDLD instead of opening the deposit window

Textual validates a Select's value when the widget mounts, not when it is
constructed. The deposit form passed `None` for a choice field with nothing
selected, which raised `InvalidSelectValueError` inside a mount handler — and
an unhandled exception there takes the whole application down. So a bad default
on one field presented as EDLD vanishing on a keypress rather than as a broken
control.

Every field is blank on a new deposit, which made it certain the first time
anyone pressed Ctrl+D on unrecorded ground. Nothing was written to the
diagnostic log, because Textual tears the app down before the exception hook
runs; the log simply stops mid-frame.

The value is now omitted entirely when there is nothing to select. Not `None`,
and not the blank sentinel either: that has moved between Textual releases — it
is `Select.NULL` in some and `Select.BLANK` in others, and in at least one
version `BLANK` is a plain `False` that the validator then rejects. Leaving the
argument off uses whichever default a given release considers blank, across the
range `requirements.txt` allows.

`tests/test_deposit_screen.py` mounts the screen in a headless app rather than
constructing it, for the new-deposit case, the fully-populated case, a
partially-filled one, and each choice field blank on its own. Building the
widget was never going to catch this; only mounting it does. The desktop
dialog was checked for the same fault and does not have it — an unknown value
there falls back to the blank entry.

Chasing the same failure further found a second way in that the first fix did
not close. Any stored choice value that is not exactly an option crashes
identically — `high`, `Very High`, `vhigh` — and one can reach the store:
`import_deposits` wrote sheet values verbatim, and a sheet is a document people
edit by hand, so another commander's cell would have taken the window down on
whoever opened it next rather than on whoever typed it. The widget now matches
case-insensitively and drops anything unrecognized, and the import normalizes
amount and density to the vocabulary, discarding what it cannot place: a wrong
value is worse than a blank one a later sighting can fill in.

### Fixed: a surface scan moved the commander to the scanned body

Scanning two bodies back to back while parked in an SRV on the first filed
every later refine against the second. Three deposits landed on a body that had
never been approached, carrying the coordinates of the one underneath — a
Deuterium site on top of a valid Low Temp. Diamond one.

`_on_saa_signals` set the tracked body to whatever it had just scanned. A
surface scan is about a body you may be nowhere near; they are done from orbit,
often several in a row. It records the census for the scanned body now and
leaves the commander where they are. Where that is comes from `ApproachBody`,
`Location`, `Touchdown` and `SupercruiseExit` — events about the ship rather
than about a telescope.

A second guard backs it up: Status.json names the body underneath, and a refine
is refused when that disagrees with the tracked identity. A deposit written
during a disagreement carries the right coordinates under the wrong body, which
is precisely what happened, and no amount of care in one code path prevents
another from drifting.

### Added: deleting a deposit, from the site

For a row that should never have existed — a wrong commodity, a position filed
under the wrong body. A site that is merely empty should be marked Depleted
instead: that is information the next commander wants, and deleting it invites
them to rediscover it.

Restricted to standing at the deposit, like every other action in the survey,
and for a stronger reason than convenience. A deposit on the shared sheet is
somewhere other commanders will fly to, so being able to remove one from a list
would make a stray click into somebody else's wasted trip.

It propagates. Only rows that actually reached the sheet cost a request, and a
sheet that cannot be reached does not stop the local removal — otherwise a row
known to be bad survives on the machine that knows it is bad. Deletion sticks
because imported deposits are stamped as published and never re-sent: the only
copy that could put it back belongs to whoever recorded it, and that is the
commander doing the deleting.

### Added: the depletion date is shared

`depleted_on` is a published column now, read back on import like everything
else. It lives in its own table rather than on the deposit row, so the publish
query fetches it — otherwise it was recorded locally and dropped on the way
out, which is the half of the feature that matters least.

It is the one fact about a deposit that any commander can contribute and every
commander needs: a site somebody emptied last week is a wasted trip, and only
the person who found it empty knows.

The most recent date wins on a merge, unlike every other field where local
observation does. Sites reset and are worked out again, so the freshest
sighting of an empty one describes the current state; an older date would keep
asserting a depletion that has since been undone.

A sheet created before this column keeps its old header, and the script only
writes a header when the sheet is empty — so an existing squadron sheet would
have silently dropped every value past its last column. It is widened in place
instead. Columns are only ever appended, never reordered, so existing data
stays where it is.

### Changed: the deposit window records when a site was worked out

The **Advertised** field is gone. It held the density the body's signals
promised, which on reflection is the density of the fresh deposit — the same
measurement Density already records, so it was two controls for one number.

**Depleted on** takes its place: a date, validated, refused if it is in the
future. A button reading "Mark Depleted" would have been the same redundancy
in a different shape, because choosing Depleted in the Amount list already
stamps today.

Amount and the date divide the work instead of overlapping. Amount says whether
a site is worked out; the date says when. Supplying a date records a site
worked out last week and implies Depleted whether or not Amount was touched.

The date lives in its own table rather than on the deposit row, so the window
fetches it — without that a site already known to be worked out would have
shown the field blank, and saving would have silently re-stamped it with today.
That date is what a reset-period calculation gets built on, so it is worth
being the day it happened rather than the day somebody noticed.

The `density_claimed` column stays in the store and on the sheet: rows imported
from other commanders may carry it, and dropping the field a form offers is not
a reason to discard data already collected.

### Fixed: saving a deposit with a signal number raised TypeError

The form offered a Signal # field and `annotate_deposit()` had no such
parameter, so filling it in and pressing Save failed — after everything else
had been typed. Nothing checks that pairing at import time; the form builds its
controls from one list and the store declares its parameters in another, and
the two had drifted.

`signal_no` is accepted now, and a test asserts every field the form can
produce is one the store takes, so the next field added to either side cannot
quietly fail on the one that matters.

### Fixed: the deposit window filled the terminal

Three of the style classes it asked for did not exist, so it had no width, no
border and no centering — and it inherited the preferences row rules, which size
the label column at 45%. Inside the preferences container that is the house
style; in a window spanning the whole terminal it put every label a thousand
pixels from its control.

It has its own container rule now: a fixed, centered, bordered box with a
narrower label column. A test asserts every class and id the window uses is
styled somewhere, because an unstyled name fails silently and only looks wrong.

### Fixed: Ctrl+D just after a refine offered to add a deposit already on its way

A refine queues its deposit and does not write it until the confirm interval
has passed, so pressing Ctrl+D moments after mining the first unit described
unrecorded ground and invited a second row for the same rock. The pending queue
is flushed before the window is filled, so it now opens on the deposit that is
actually there.

---

## Released in 20260916

### Added: keybinds and a window for adding and editing a deposit

**Ctrl+D** opens a form for the deposit underfoot. **Ctrl+G** pushes everything
pending to the shared sheet. Both are bound identically in the TUI and the GUI,
and the GUI also carries them on a Survey menu.

One binding covers adding and editing, because the commander does not know
which they are doing until EDLD has looked at where they are standing.
`form_for_here()` resolves that by proximity — the same rule every other action
in the survey uses — and returns either blanks and a "New deposit" heading or
the stored values and an "Editing" one.

Typed values reach a sheet other people read, so validation is a module of its
own with tests rather than a few `strip()` calls in a dialog. A malformed row
on a shared sheet is not a local mistake: it is a row somebody else fetches,
fails to parse, and blames on their own install. Amount and density are matched
case-insensitively against Frontier's vocabularies, rigs and signal numbers are
range-checked, and a hand-typed commodity canonicalizes to the journal's own
spelling so it deduplicates against a captured one.

An empty field means leave it alone rather than set it to nothing — editing the
amount must not silently blank the density recorded last week. A rejected form
stays open with the reason on it rather than discarding what was typed.

The commodity cannot be changed on an existing deposit. It is part of the
deposit's identity, and altering it would leave the id pointing at something
else on every sheet that already has the row.

Both windows build their controls from one field list and submit through one
component method, so neither can drift from the other on what a deposit has or
on what counts as valid.

### Added: published deposits carry the body's facts

A deposit was reaching the sheet with five of its twenty-three columns empty —
coordinates and a commodity, but no planet class, gravity, atmosphere or
volcanism, which is what tells a squadron whether a site is drivable. The
survey only learned those from a `Scan` in the current session, and a body
scanned months ago produces none.

EDLD already had all of it. `explo.db` holds a planets table with exactly those
columns, from the same scans; it was simply never asked. The body record is
filled from the catalog before a deposit is written, blanks only, so a live
`Scan` still wins.

### Added: a deposit can be flagged as test data

The config switch flags everything recorded from now on and cannot reach the
one row that was a mistake. **Flag as test** and **Unflag** act on the deposit
underfoot, resolved by position like every other action there. Flagged rows
stay in the local store and are held back from the sheet, so a bad row is
retired without deleting the evidence.

### Changed: the overlay is released on Linux and experimental elsewhere

X11 with a compositor is tested and supported. Windows and macOS are untested
and stay experimental — `--overlay-probe` turns a report from either into a
capability line. Wayland remains unsupported for protocol reasons rather than
effort ones.

The compositor is documented as a dependency rather than a nicety: without one
there is no alpha channel to composite into. EDLD falls back to an opaque panel
so the text stays readable, but transparency needs picom or equivalent running.

### Fixed: published deposits had no system name

The first real row to reach a shared sheet named the body and left the system
column empty — `Ega 3 a` with no `Ega`. A row that names the rock but not the
system is one nobody else can use.

The system name was only ever written to the body record by the `Scan` handler.
A body scanned in an earlier session produces no `Scan` in this one, so the
record was created by the signal census or by the deposit flush, both of which
knew the body name and not the system. It is carried into every path that
touches a body now, from whatever event last said where we were — and
`FSDJump` was added to the subscriptions because in a session that starts in
supercruise it is often the only event that says.

### Added: the survey reads back, not just up

The sheet was write-only. EDLD published deposits and never fetched any, which
made the in-game compass point exclusively at sites the commander had already
found — which the game's own HUD is already showing them, with a marker and a
distance. That is not a feature; the shared half was the feature, and it did
not exist.

On arriving at a body, EDLD asks the sheet what is known about it and merges
the answer into the local store. The compass then points at deposits nobody
running this has ever seen.

Scoped to one body rather than pulling the sheet down, because that is the
question being asked, and once per body per session — arriving, leaving and
coming back should not spend three requests to learn the same thing. There is a
**Fetch this body** button for when it should.

Imported rows are stamped as already published, so a deposit that came down
never goes back up. Without that every commander would re-publish every other
commander's finds on their next flush and the sheet would spend its write quota
echoing itself.

Local observation wins. An imported row only fills fields the local row does not
have, and only advances `last_confirmed` if the sheet's is newer: what the
commander saw with their own eyes is better evidence than what a stranger wrote
down last month. A deposit you found worked out stays Depleted however rich
somebody else remembers it.

A sheet that cannot be reached is recorded and carried on from — it is a reason
to have fewer deposits on the compass, not a reason to stop surveying.

`sheets/Code.gs` gains the read endpoint. It reads the used range once and
filters in memory rather than a `getRange` per row, which is the difference
between answering instantly and timing out once a squadron sheet has a few
thousand rows in it. Test rows are never served.

### Fixed: a finished run of refines was never written

Four tons of silver refined with EDLD running, and no deposit, no error, and
not one log line.

`_flush_pending()` ran only at the end of `_on_refined`. A run of refines
collapses into a single pending entry that is not ready to be written until
`_CONFIRM_INTERVAL_S` has passed — so the last refine queued the deposit, found
it too young to write, and nothing ever ran again to try. The code had
succeeded at every step up to the final one and then had no reason to execute.
The silence was the worst part: every diagnostic added for this feature reports
a failure, and this was not one.

The flush is on a clock now, alongside the proximity check, and that tick runs
whether or not proximity confirmation is switched on — the flush is not
optional.

A collapsed run also advances `refine_count` by how many refines there were
rather than by one, so a deposit worked for an hour and one touched once are
distinguishable.

### Fixed: SRV cargo had no denominator

The overlay read a `srv_cargo_capacity` state field that does not exist, so it
showed "SRV 4" while the dashboard three feet away showed "4/72". The journal
never reports a surface vehicle's capacity; it comes from the same table the
dashboard uses, and is still omitted rather than guessed at for a vehicle that
is not in it.

### Added: a reachable way to record the deposit you are standing on

Preferences → Survey → **Record a deposit**: commodity, amount, density, and a
button. EDLD takes the position from the game; those three are on the HUD and
in no journal event, so they are the only things it has to ask for. There is a
**Mark depleted** button beside it.

`record_here()` and `mark_depleted_here()` have existed and been tested since
they were written, and nothing could call them. That was the whole gap between
a commander parked on a Helium-3 deposit and a survey with a row in it.

Component buttons now receive the screen's live widget values. Not the
pending-change map: a field typed into but not yet saved is exactly the one an
action like "record what I am standing on" needs, and nothing has been applied
at that point. These are not settings and are deliberately not stored — they
describe one rock, once.

### Fixed: a hand-typed commodity did not match the journal's spelling

The journal writes `$helium3_name;`; a commander types `Helium-3`. Those
canonicalized to `helium3` and `helium-3`, so the same rock recorded by hand and
then refined would have become two deposits. Canonicalization now drops
everything that is not a letter or a digit.

### Changed: overlay windows grow to their content

`Height` and `DockHeight` were settings, which meant a stack taller than the
number was silently clipped — with no way to tell a panel that was missing from
one that was merely cut off. Career figures made the stacks taller and the
generous number became the wrong one. Both settings are gone; each window sizes
itself to the frame it is handed.

Only the height moves. Width stays a setting because it is a real choice: it
decides where a centered zone centers and where a right zone right-aligns, and
resizing it underneath the commander would move text they had placed.

### Changed: the overlay is the Streamer Stats Overlay

It is not a second dashboard and has stopped pretending to be one. EDLD already
is a dashboard and is better at it — a second screen has room for everything and
you can look at it whenever you like. The overlay carries the subset you cannot
look away for, and the subset someone else is looking at. The name says which.

`docs/STREAMER_STATS_OVERLAY.md` is new and is the first documentation the
feature has had: panels, placement, the career/session choice, spacing, type
and color, where it will not run, and the three diagnostic commands. Indexed
from the README, and the preferences page and plugin name use the full name.

The "No overlay" decision in `docs/EXPLORATION_EXOBIOLOGY_PLAN.md` is marked
superseded rather than rewritten. Its reasoning still stands for the
exploration and exobiology windows, which put every datum in a box rather than
relying on an overlay to carry it; the overlay was added later for a different
purpose, and pretending the earlier decision had said so would lose why those
windows are built the way they are.

### Changed: the overlay's text shadow is derived from the text

It was a flat black copy offset by one pixel, which is the obvious choice and
wrong twice over. Against a tinted palette flat black reads as a separate
color — a black fringe on Elite orange looks like a printing error — and it
does nothing at all for the light theme's dark ink, where the shadow has to be
*lighter* than the text to separate it from the background.

The shadow now keeps the ink's hue and moves its lightness to the far end,
with saturation pulled down so it reads as depth rather than as a second color
in the palette.

The lightness threshold is deliberately low rather than at the midpoint. What
matters is not whether the ink is light in the abstract but whether it is
lighter than what is behind it, and what is behind it is the game —
overwhelmingly dark. A midpoint threshold gave the muted amber label color a
near-white shadow, which against a starfield would have been the brightest
thing on screen.

`ShadowOffset` (0-2 px, 0 disables) and `ShadowStrength` are settings in both
front ends. The offset is capped at two because past that it stops reading as
depth and starts reading as a second, blurry copy of the text.

The derivation is a pure function taking and returning a hex string, so the
color it picks for every palette can be checked without a display.

### Added: each overlay panel chooses career, session, or both

A per-panel setting alongside zone, position and mode: Session, Career, or
Career (Session: ). The third puts the career figure first with the session in
parentheses, because a commander who wants both wants to know what today added
to the total rather than to read two numbers and do the subtraction.

Career rows come from `core.summary_model.career_sections`, matched to an
activity by its tab title, so nothing needed wiring up per component — only
Odyssey and Income name a section that differs from their tab, and they declare
it. An activity with no matching section has no career figures, and the picker
is simply not offered for it: a dropdown choosing between career and session
where only one of them exists is a control that does nothing.

Scope is set on the component just before it is asked for its panel, rather
than passed through the collector, so a component that overrides
`overlay_panel()` — cargo, the survey compass, powerplay — is unaffected and
takes no argument it has no use for.

`Career` also survives a quiet session, which `Session` by definition does not:
a career figure is true whether or not anything happened today, so a panel set
to Career is drawn from the first frame.

### Added: a PowerPlay overlay panel

The power's name as the header, the commander's rank beneath it, and nothing
else. An unpledged commander gets no panel at all — not an empty one, not one
reading "None". PowerPlay is opt-in, and an overlay line whose only content is
that a feature is switched off is worse than the space it takes.

It overrides the activity mixin's default rather than using it. That default
would have reported session merits, and only once some had been earned;
allegiance and rank are true the moment you undock and are what a pledged
commander would actually want on screen.

### Fixed: nothing reachable controlled the overlay's distance from the screen edge

`OffsetY` set the gap between the monitor's top edge and the overlay window,
defaulted to 40, and was exposed in neither front end. The setting that *was*
exposed, labeled "Padding Y", moved text around inside a window of fixed size.
So the obvious question — what moves the overlay down the screen — had no
answer anyone could reach, and the control that looked like the answer was not
it.

Two layers now, named for what they are:

    Margin   monitor edge  →  window edge   (moves the whole overlay)
    Pad      window edge   →  first glyph   (breathing room in the box)

Both are settings in both front ends. `OffsetX` and `OffsetY` are still read as
a fallback, so an existing config keeps the position it had. The docks use the
same margin as the top bar, so the three windows line up.

### Changed: overlay panel content

Credits moved from the commander panel to income. It is a number about money
and belongs beside the rate that is changing it — a commander watching what
they are earning wants to see what they have. Income now reads as a balance and
a session line with its rate.

The vessel panel is the ship's name and ident as its header, then what you are
currently in when that is not the ship, then the type and the value. Hull and
shields are gone: they are live status the game already shows on the HUD in a
form that cannot be missed, and repeating them spent two lines of a very small
display telling the commander something they were already looking at.

The header stays the ship whether you are sitting in it, driving an SRV or on
foot, so it does not move around; what you are in is the first row.

### Changed: the overlay options list is alphabetical

It was grouped by zone and then position, so the page read like the screen —
but that meant a row jumped the moment its zone changed, and the setting you had
just edited moved somewhere else in the list.

### Added: Apply & Save redraws the overlay

The overlay watches config.toml's modification time and reloads when it
changes. Watched rather than hooked, because both front ends write the same
file and neither had anything to notify a component with; it also means a
hand-edited config takes effect the same way. Reserved panel heights are
dropped on reload, since they describe the layout that has just been replaced
and would otherwise hold gaps open for panels that had been moved or switched
off.

### Fixed: the commander name was read from one journal file only

Elite writes a new journal the moment it launches and does not emit `Commander`
or `LoadGame` until a commander is actually loaded in. Start the game and leave
it at the main menu, start EDLD, and the newest journal is a `Fileheader` and a
couple of `Music` events — so the name lookup, which read that file and only
that file, found nothing.

It is not a missing label. `pilot_name` is what config profile auto-detection
keys on, what EDSM and Inara wait for before sending anything, and what the
overlay's commander panel needs before it will draw. One unscanned file left
all of them idle: `Position check skipped — journal preload did not populate
commander name within 30 s`, `Deferring send — commander name not yet known`,
and an overlay that reported an empty frame every half second because its only
enabled panel had nothing to show.

The FID lookup twelve lines below has always known this — its comment says the
current journal may hold only a Fileheader and that prior journals are reliable
— and the name lookup simply never had the same treatment. Both now share one
scanner that walks backwards through journals, newest first, and takes the
first file that has the field.

### Changed: the commander panel's header is the commander

`CMDR <name>` is the title, with squadron, balance and location beneath it. A
`COMMANDER` heading directly above `CMDR Merrick Calbruin` spent a line of a
very small display saying the same thing twice.

### Added: docked overlay windows down the left and right edges

Two more zones, `dock-left` and `dock-right`, each a window against its screen
edge holding a single stacked column with the same 1-9 positions the top bar
already had. The top bar keeps its three columns and its zone names —
renaming `left` to `top-left` would have silently unplaced every panel in every
existing config, since an unknown zone is reported and skipped.

Each dock is a separate window so it can be sized and placed on its own, and
because a frame sent an empty element list hides its window: a commander who
docks nothing never sees them. Dock width, top offset and height are settings.

Both docks lay their text out left-to-right. Right-aligning the right-hand dock
against a narrow window would press the text into the screen edge, which is
where it is least readable.

### Changed: the overlay does not start where it cannot work

Terminal mode has no window for an overlay to sit beside, a secondary instance
is not the machine the game is running on, and a headless session has no
display at all. None of those are a setting a commander got wrong, so the
component checks before it reads any config and says which one applied.

`CoreAPI` now carries `ui_mode`, because a component cannot ask which front end
is running unless something tells it.

### Fixed: the GUI Overlay tab compressed itself into overlapping rows

The panel grid sat in its own scroll area with a stretch factor, inside a tab
of fixed height. That scroll took the vertical space the form rows above it
needed, so each was squeezed below its own minimum and the WINDOW and TYPE
sections drew on top of one another, with the footnote landing across the grid.

Twenty-odd settings will not fit in that tab whatever the arrangement, so the
page scrolls as one instead: a single scroll area around the whole thing, the
grid back in the normal flow, and a trailing stretch so the last widget does
not absorb the slack.

### Added: EDLD ships its overlay fonts

JetBrains Mono and Euro Caps live in `fonts/`, which is in `DATA_FILES` so
frozen builds carry it. The renderer registers everything it finds there with
Qt at startup, then does the same for `<data>/fonts/` — so the shipped faces
work out of the box and a commander can still drop their own in without
touching fontconfig or needing root. When frozen, the shipped directory is
found under `sys._MEIPASS`.

JetBrains Mono is SIL OFL 1.1; `fonts/OFL.txt` sits beside it because the
license requires the text to travel with the font. Euro Caps is freeware. Both
are recorded in THIRD-PARTY-NOTICES.md.

### Added: an Elite Dangerous color theme, and themes for the overlay

`elite-orange` — the cockpit HUD's own orange, `#ff7100` on near-black. It is
deliberately not one of the "EDLD Default" family: those are EDLD's identity,
this one matches the game so an overlay sitting on top of it does not look like
a different program. It is the overlay's default.

The overlay takes a color theme rather than three colors. The picker offers
every palette in `core/palette.py` plus Custom, and the title, label and value
colors are derived from each palette's accent, dim and foreground — so a theme
added to `palette.py` reaches the overlay with nothing else edited.

A theme overrides what is drawn, never what is stored. Switching back to Custom
restores whatever the commander had set, rather than whatever the last theme
happened to leave behind.

### Added: fonts are discovered, not hardcoded

Every `.ttf` and `.otf` in `<data>/fonts/` is registered with Qt at renderer
startup, so Elite's own faces work by dropping the files in — no fontconfig, no
root, no system install. The renderer reports which families it registered and
the preferences page shows them as the font field's placeholder.

Deliberately not a hardcoded list of Elite font names. The set of faces on
offer is not something this code can know, and a name guessed wrong is a
setting that silently does nothing.

### Fixed: the first row of every overlay panel was clipped

`drawText` takes a *baseline*; the layout works in tops. Passing a top as a
baseline puts the whole ascent of the first line above the requested y, so it
was drawn above the window and cut off — however far the window was padded from
the screen edge, because the padding was never what was wrong.

### Changed: padding is the commander's, and there is none inside the box

The layout began at a hardcoded eight pixels in and sixteen across. Those are
now `PadX` and `PadY`, the panel stack starts at zero, and the offset from the
monitor edge is the only spacing anyone has to reason about.

### Added: font family, sizes and colors

Any locally installed family by name, blank for the default. Title and body
sizes, and the three colors the panels already used — title, label, value —
are settings rather than constants.

Line height is derived from the body size rather than fixed. A commander who
raises the font and finds the rows overlapping each other has been handed a
setting that breaks the layout, which is worse than not offering one.

### Changed: SHIP is now VESSEL, and says what you are actually in

Titled for the current vehicle: SRV with the SRV's type, ON FOOT with the suit,
VESSEL otherwise, and what you are in is listed first. "SHIP" while sitting in
an SRV is the small wrongness that makes a reader stop trusting the rest of the
panel, and the frame's context already carried what was needed to get it right.

### Fixed: every overlay frame stopped at the thread boundary

The parent was sending nine elements twice a second and logging `sent=True`,
truthfully. The renderer was running, had reported itself ready, and drew
nothing.

`QTimer.singleShot` creates its timer in the *calling* thread. The stdin reader
is a plain worker thread with no Qt event loop, so the timer it created had
nothing to fire it and every frame was accepted, marshalled, and silently never
delivered.

That is also exactly why `--overlay-selftest` worked. It calls singleShot from
the main thread, before `app.exec()`, where there is a loop to run it — so the
one path that proved the renderer was the one path that did not use the
mechanism the renderer actually depends on. A working selftest and a blank
overlay were not contradictory; they were the same fact seen from two sides.

Frames now cross by Qt signal, emitted from the reader and received by an
object created on the GUI thread, which is what makes the queued connection
land in the right place. The two `app.quit` calls made from worker threads had
the same fault and use `QMetaObject.invokeMethod` with a queued connection.

A test walks the AST of `_reader` and `_watch_parent` and fails on any
`singleShot` in either.

### Added: the overlay component identifies its own build in the trace

Twelve archives in, "is that fix actually applied" has cost more round trips
than any single defect. The component now logs its version, its placement
count, how many are active and whether a renderer client was constructed — at
load, unconditionally, before anything can fail. A trace log now answers which
build produced it without a repo diff.

Every frame send is logged at TRACE with its element count and whether it went
out. INFO would drown at two frames a second; TRACE is on exactly when someone
is diagnosing.

The child reads stdin with `readline()` rather than iterating the file object.
This was done on the theory that iteration read-ahead was holding frames in a
buffer — a measurement showed both deliver in under 20 ms on a pipe, so that
theory was wrong and the change is kept only because an explicit loop is
clearer about its EOF condition.

### Added: the overlay says what is in its frames

`--overlay-doctor` runs before the components load, so it can report config and
placement but never whether a frame would actually have content in it. With
"placement looks sound" and "renderer ready" both true and nothing on screen,
there was still no way to tell a frame carrying three panels from a frame
carrying none.

The first frame that goes out is logged with its element count and which panels
contributed. A frame that comes back empty is logged once, with how many panels
were asked and how many returned content — because a panel on `auto` deciding
it does not apply is the most likely reason for an empty frame, and it is
indistinguishable from a broken one without being told.

### Fixed: the overlay window was invisible, and nothing could tell you so

The renderer started, reported itself ready on xcb with two screens, and drew
nothing anyone could see.

The capability probe called ``app.isEffectivelyCompositing()``, which does not
exist on QApplication. Wrapped in ``getattr(..., lambda: True)``, it answered
True every time, so compositing was reported and never measured. Without a
compositor there is no alpha channel to composite into, a
WA_TranslucentBackground window has no meaningful backing store, and the
overlay renders nothing at all — which is a bare i3 session with no picom, and
is common. It also explains why the first version, which forced an opaque
surface through setWindowOpacity, at least produced visible boxes.

Compositing is now measured by asking X who owns the ``_NET_WM_CM_S0``
selection, through libX11 which is already loaded in any X session. Without a
compositor the window paints its own background so the text is readable — less
pretty, and actually there. When the answer cannot be determined it errs toward
opaque, because assuming a compositor and being wrong renders an invisible
overlay while assuming none and being wrong renders a readable one.

### Added: --overlay-selftest, and the renderer says where the window went

"The renderer is running" and "there is something on screen" are different
claims, and from outside they looked identical — the process was visible in
``ps`` and that was the whole of the available evidence.

The renderer now reports its first mapped frame back over the protocol:
element count, whether the window is actually visible, its geometry, which
screen it landed on, and the alpha in use. That distinguishes a window drawn
off-screen, on the wrong monitor of two, or at zero size from one that was
never sent anything.

``--overlay-selftest`` draws a fixed frame for twenty seconds with no parent
and no panel pipeline, so "the renderer cannot draw" and "nothing is being sent
to it" stop being the same symptom.

### Fixed: every live refine was dropped, silently

190 `MiningRefined` events for Helium-3 in one real session, between LaunchSRV
and DockSRV, with EDLD running throughout. Nothing recorded.

The position join matched a Status.json sample within two seconds of the
event's timestamp. But the game writes the journal in batches, so the gap
between a refine happening and EDLD reading the line routinely exceeds that —
and every refine fell through the hole.

Worse, it fell through in silence. Only the replay branch logged anything, so
the trace showed "replayed MiningRefined events carry no position" at startup
and then nothing at all for two and a half hours of live mining. The one
message printed was about the case that was working as designed.

When the window misses and the event is recent, the current position is used
instead. That is the right answer rather than a fallback: refining requires the
SRV to be parked on the deposit, so where the commander is now is where the
refine happened. It is only wrong once they have driven off, which the
three-second freshness check already covers, and a test asserts a stale
position is still refused.

A live refine that cannot be placed now says so, once. Silence is what made
this look like nothing happening.

### Fixed: config silently discarded every overlay panel placement

`load_setting()` resolves a section by iterating `defaults` and nothing else, so
a key not declared there is invisible however plainly it is written in
config.toml. The overlay names one key per panel and gets its panels from
whichever components are loaded, so those keys cannot be declared in advance.

Placement was written correctly every time, by both front ends, and never read
back by either — which presented as the front ends clobbering each other, then
as a UI that would not save, then as an overlay that would not draw.
`--overlay-doctor` showed thirty-nine keys in the file and zero reaching the
code.

`load_setting()` takes `include_extra`, off by default so every fixed-schema
section behaves exactly as before.

### Added: --overlay-doctor

Every layer of the overlay is individually tested and the thing still does not
appear, which means the faults are in the joins: config written but not read,
panels offered but not placed, placements that parse and resolve to nothing, a
renderer started and handed an empty frame. From outside, every one of those
looks the same — no overlay — and diagnosing it from a screenshot has produced
several wrong answers.

`--overlay-doctor` reads the live ConfigManager, so it sees the same file,
profile and resolution order the running app does, and prints what each stage
produced: which placement keys exist in config, what they parsed to, which
panels the loaded components offer, whether any placement names a panel nothing
provides, how old the last Status.json sample is, and a verdict naming the
first link that breaks.

A doctor that built its own view of the config would end up diagnosing itself,
which is why it takes the manager rather than re-reading the file.

### Added: record the deposit you are parked on

Automatic capture creates a deposit from a `MiningRefined`, which is the only
event the game emits that implies one. Driving onto a deposit emits nothing at
all: across eighteen minutes of approaching and parking on one, the journal
produced a single `ModuleInfo` and nothing else. No approach, no target, no
signal entry. Meanwhile the HUD shows the commodity, the mineral amount and the
density, none of which reaches any file.

So a deposit seen but not yet worked cannot be captured without the commander
saying so. `record_here()` takes the position from Status.json and asks only
for what is on screen and in no file. It creates if there is nothing recorded
nearby and annotates if there is, so pressing it twice corrects a reading
rather than adding a second rock.

A position older than three seconds is refused rather than used. Recording a
deposit at a coordinate from five minutes ago would put a fictional position in
a store whose only value is that its positions are real.

### Changed: the dedupe radius is 100 m

It was 75 m, sized against the positional error of the capture path. The gap
between real deposits is the number that matters, and observed spacing on
surveyed bodies is 400-500 m at the closest — so 100 m cannot merge two
neighbors, and is still close enough to walk from. The rig spacing the game
actually requires is not known; if it turns out to be consistent, this is the
number to revisit.

### Fixed: overlay panel placement could never be saved

The preferences writer stores a pending change by assigning
``target[key] = value``, so the key is written literally. A dotted
``Panels.<id>.Zone`` therefore became a flat string key containing dots rather
than a nested table, and nothing ever read it back. Panel placement could be
changed in either front end, saved without complaint, and have no effect at
all — which is why the two front ends appeared to disagree and why no overlay
window ever surfaced: every panel stayed at its shipped default of off, with no
way to change it.

Placement uses flat ``PanelZone_<id>`` / ``PanelMode_<id>`` / ``PanelOrder_<id>``
keys now, which survive that writer unchanged. A hand-written ``Panels`` table
is still read, for anyone who prefers editing TOML, with flat keys winning
field by field. A test round-trips a placement through the real config writer
and reads it back, and another fails on any dotted key appearing in the
component at all.

### Added: deposits confirm themselves when you drive onto them

The original design was "keep the deposit targeted and get within X meters".
That cannot be built. `ShipTargeted` is the only targeting event in a full
journal corpus and it is ships only; no surface point of interest appears in
any journal event, and Status.json carries no target field. EDLD cannot know
what is targeted.

Position alone turns out to be enough, and is better: nothing else is within
25 m of a deposit, there is nothing to explain to the commander, and there is
no failure mode where they forgot to lock something.

What a visit records is freshness and nothing else. How much is left is a
judgment and stays with the commander — but freshness is the one thing about a
deposit that decays on its own, because sites are worked out by other people,
and it is the one thing nobody will ever update by hand. An old High is not a
current High.

Hysteresis is the whole of the engineering. The naive version fires on every
sample inside the radius, which at two samples a second means a parked SRV
rewrites the same row a hundred times a minute, `last_confirmed` becomes a
record of how long somebody idled, and — since every confirmation clears
`published_at` — that one deposit is pushed to the shared sheet on every flush
forever. An arrival fires once and the deposit must be left, past a wider exit
radius than the entry one, before it can fire again. The two radii differ
deliberately: a single threshold makes a commander parked at exactly 25 m
generate an arrival every other sample, which is the same bug with extra steps.

The check runs on its own tick rather than the overlay's. A commander with the
overlay switched off should still have their survey stay current; tying data
collection to a display would make the data depend on whether anyone was
looking at it.

`touch_deposit()` moves the timestamp and nothing else. `annotate_deposit()`
refuses a call with no fields — which is exactly what a visit is — because it
exists to apply a judgment.

### Fixed: the overlay was a black rectangle, and outlived the dashboard

Three faults in the renderer, reported from a real run.

`setWindowOpacity()` on a `WA_TranslucentBackground` window asks the compositor
for a semi-transparent *surface*, and several compositors answer by giving the
window an opaque one to fade. With nothing placed there was nothing to paint,
so what reached the screen was a black rectangle over the cockpit. Opacity is
applied to the ink now, so an empty frame is genuinely nothing.

The window was shown at startup rather than when it first had content. A shown
window with no content is still a window — a compositor, a screen recorder or a
task switcher can all find it. It appears with its first non-empty frame and
hides again when a frame comes back empty.

And it outlived its parent. Closing stdin is the normal shutdown and the reader
thread handles it, but a parent killed or stopped without running its unload
path left the renderer drawing over the game with nothing feeding it. A
watchdog now quits when `getppid()` changes.

### Fixed: publishing to a sheet returned HTTP 403

Two causes, both in the transport rather than in anyone's Apps Script.

An `/exec` deployment answers a POST with a 302 to
`script.googleusercontent.com`, and the standard library turns a redirected
POST into a GET — so the request arrived at `doGet()` with no body, from a
deployment configured correctly. Redirects now re-issue the POST.

`script.google.com` also rejects unfamiliar clients, and the request announced
itself as `EDLD-surface-survey/1.0`. It presents as a browser now. The request
is still authenticated by the token and still goes to the user's own script;
the alternative is a feature that only works from a browser.

### Fixed: preferences UI faults reported from a real run

The TUI Survey tab had no Test button — the screen's button dispatch named
every button it builds itself, so an injected tab could draw one that did
nothing. Components handle their own buttons through `preferences_action()`
now, and the Test button runs the same code in both front ends rather than two
implementations that would eventually disagree about what counts as success.

TUI dropdowns were sized for "On"/"Off", so "top-centre" wrapped to "Cent"/"re"
and "Reserve" to "Rese"/"rve".

The GUI overlay tab drew three form rows per panel on a page that does not
scroll — thirty-six rows once a dozen components contributed, which overlapped
into unreadable text. It is one row per panel with three pickers side by side,
inside a scroll area.

### Removed: the dead surface_frame path

Replaced by the survey compass panel and referenced by nothing but its own
tests.

### Added: panel ordering, without editing config.toml

Position within a zone is a picker in both front ends rather than an integer
only reachable by hand-editing config. It is a closed vocabulary like zone and
mode, so it gets the same treatment.

Two panels given the same position fall back to panel id — stable and
alphabetical, and deliberately boring. The alternative reorder-by-insertion
renumbers panels the commander never touched, and a tie broken by whatever
order the config happened to parse in would reshuffle the overlay between
launches, which is worse than a dull rule.

The preferences page now lists panels grouped by zone, left to right, in the
order they will actually stack, so the page reads the way the screen will look.

### Changed: overlay panels come from what components already compute

The first cut had each component write a fresh relevance test and a fresh row
set for the overlay. That was wrong, and it was wrong in a way that would have
kept costing: an activity component already answers both questions. It has
`has_activity()`, which is what decides whether the activity gets a tab in the
session block at all, and `get_summary_rows()`, which is already the condensed
subset because that is exactly what the Summary tab needs it to be. Writing
either again for the overlay is a second answer to a question already answered,
and the two would drift the first time one was updated alone.

`ActivityProviderMixin` now supplies the panel. Nine components contribute one
with nothing added to them — combat, exobiology, exploration, income, mining,
missions, odyssey, powerplay, trade — and any future activity component does
too. A component overrides `overlay_panel()` only when the overlay wants
something the dashboard does not show: cargo's two holds, the survey compass's
bearings. Not merely to have a panel at all.

Where a summary row carries a rate, the rate goes on the overlay with it. A
total is knowable after the session; a rate is only interesting while it is
happening, which is the half worth covering a game for.

### Changed: closed vocabularies get pickers

Zone, mode, hide-mode and anchor were text fields. They have three, three, two
and six valid values respectively, and the dialog has had a combo helper all
along — there was no reason to hand-roll text entry, and a typed setting can be
wrong, which means validating it, reporting it, ignoring it, and leaving the
commander to work out why nothing happened. `_choice_combo()` in the GUI and
`Select` in the TUI. The TUI panel rows were read-only labels; a row telling
you what a setting is, in a window whose purpose is changing settings, is the
worst of both. They are pickers now.

### Changed: the overlay is its own component, with its own preferences tab

It used to live inside `surface_mining`, which was only ever true of the first
thing it drew. It shows cargo, commander and ship identity now, and whatever
else components contribute; owning it from a mining component would have made
every future panel a mining feature. `components/overlay.py` owns the window,
the tick loop and the layout, and nothing else — every panel's data belongs to
the component that produced it, including the survey compass, which is now a
contributed `survey_compass` panel like any other.

Overlay settings moved with it to a dedicated Overlay tab in both front ends.
Leaving a copy behind on the Survey tab would have given two pages writing the
same config keys, and whichever was opened last would appear to win.

Panels ship placed but switched off. An overlay that decides for you what to
cover the game with is not a feature.

New panels: `cargo` (both holds in an SRV), `commander` (name, squadron,
balance, location) and `ship` (name, ident, type, value, hull). Those two are
pure identity with no context gate, so `auto` behaves as `on` for them — that
is correct rather than a missing check, because what a streamer wants on camera
is not conditional on what they are doing.

The repo's existing AST guard caught the leftover `OVERLAY_DEFAULTS` reference
during the move, before it could raise on first open.

### Fixed: one commodity priced off the galactic average while its neighbors priced off the station

Reported as Low Temp. Diamonds showing 96K in a hold where Tritium and
Bromellite were showing the station's actual sell prices. 96,438 is the
galactic average; the station was paying 179,090.

The manifest resolves a price as `station sell price, or the stored galactic
average`. That fallback is right — it is what keeps the panel populated at a
carrier or before a market has loaded — but it is also completely silent, so a
commodity missing from the station table produces a plausible number instead of
an error, and sitting next to two correct rows it reads as a price rather than
a miss.

Two things could put a commodity in that state, and both are fixed.

`core/data.py` built the CAPI market table with `name.lower()` while
`components/cargo.py` built the Market.json table with `canonical_name()`.
Both structures are read with the same keys, so any CAPI name whose lowercased
form differs from its canonical one produced an entry nothing could look up.

The same handler then did `state.cargo_mean_prices = mean_prices`, replacing
the whole fallback map with the current station's subset. Every average learned
anywhere else was discarded on arrival — including, necessarily, the averages
for commodities this station does not trade, which are exactly the ones most
likely to need the fallback. It merges now.

### Added: price provenance under --trace

`--trace` produced nothing useful for the above because nothing in the pricing
path wrote a line. It now records, per held commodity per render, the chosen
price, which of the four inputs produced it, and whether the commodity was
present in the station and target tables at all. That last flag is the one that
distinguishes "this station pays the average" from "this commodity was not
found", which from the outside look identical.

### Added: overlay panels, three zones, and who owns what — experimental

The overlay was built as a surface-mining feature that happened to draw on
screen: blank unless you were in an SRV near a recorded deposit. That is a
special case of what an overlay should be, not an overlay. This is the general
form.

Panels belong to the components that own the data. A component declares the
panel ids it can produce and implements `overlay_panel(id, ctx)`, returning
None when its panel does not apply right now. That None *is* the relevance
test — `core/overlay_panels.py` knows nothing about limpets or bio signals, and
adding a panel touches no overlay code at all. Cargo is the first one: how full
the hold is, and both holds when in an SRV, because the run is limited by the
mothership and a commander who can see only the SRV is the one who drives back
to a full ship.

Three fixed anchors across the top — left, center, right — each holding an
independent vertical stack. No free placement and no drag: that would mean
persisting per-monitor geometry, surviving resolution changes, and a drag mode
that has to defeat click-through to work, all before anyone has found out which
panels are worth keeping on. Zones are anchors rather than boxes, so a stack is
as tall as its contents and nothing can wander into the middle of the viewport.
There is no overflow rule because a stack too tall to fit is visible the moment
it happens.

When an `auto` panel is not eligible the stack either closes up or holds the
space, and that is a setting rather than a decision. `collapse` is denser but
the panels below move, and something that moves has to be re-found rather than
glanced at. `reserve` keeps every panel where it was put at the cost of gaps,
which is steadier to read and the better default with the overlay on camera.
Reserved height is the height the panel last actually had, carried between
frames — reserving a guess would make the stack jump the first time a panel
appeared, which is the exact thing reserving exists to prevent.

The layout works in anchor points because it has no font metrics; turning "this
x is the right edge" into a draw position happens in the renderer, where there
is a QFontMetrics. Without that every zone would have drawn left-aligned and
the right-hand stack would have run off the screen.

One context is built per frame and handed to every panel. A panel reading live
state directly could answer from a position half a second newer than its
neighbor used, and the overlay would disagree with itself.

An invalid zone or mode in config is reported and skipped rather than coerced
to a default, because a typo that silently relocates a panel is worse than one
that says so.

### Fixed: the Survey tab still did not appear in GUI mode (third attempt)

`ConfigManager.load_setting()` takes `warn_missing`; only the `core_api`
wrapper takes `warn`. The GUI builder called the former with `warn=False`,
which raises TypeError, which the preferences tab loop catches and logs — so
the page silently did not exist. The TUI composer reaches the same settings
through the core wrapper, which is why it kept working and why this looked
like a rendering problem rather than a broken call.

That is three failures of one shape: the component calling something the GUI
side did not offer in the form it was offered, with the exception swallowed by
the loop that builds the tabs. None of them could have been caught by testing
the component alone, because each was a disagreement *between* two files.

`tests/test_preferences_contract.py` now reads the real signatures out of
`gui/preferences.py`, `core/config.py` and `core/core_api.py` with `ast` — no
Qt, no Textual, no display — and binds the component's calls against them.
Every `dlg.` attribute the builder reaches for must exist on
`PreferencesDialog`; every helper call must be one the real helper would
accept; both discovery methods must be callable with no arguments; and
`ConfigManager.load_setting` must not be called from a builder at all. The
first version of that last check passed against the reintroduced bug — it
grepped tokens joined by spaces, so the substring never matched. It is an AST
check now, and it has been verified to fail with the bug present and pass with
it fixed.

### Fixed: the Survey tab was invisible in GUI mode, and its rows in both

Three defects, and the last two were hiding each other.

`gui/preferences.py` calls `gui_preferences_tab()` with **no arguments** to
discover a tab, and only the builder it returns receives the dialog. The
component treated the discovery call as the build call and returned `None` when
handed no dialog, so the tab was never registered. TUI has a different discovery
path and showed the page fine, which is why this presented as a GUI-only
problem. The test written alongside asserted the broken behavior, because the
test and the code came from the same wrong idea about the contract.

`get_tab_rows()` is only called for components registered through
`core.register_session_provider()`. Defining the method is not enough — an
unregistered component renders nowhere in either front end regardless of what it
returns. The component now inherits `ActivityProviderMixin`, declares a tab
title, and registers in `on_load()`.

Registering it immediately surfaced the third: a dead call to `best_parking()`,
left behind when rig placement was removed. It survived a full pass of the test
suite because the method containing it was never invoked — the one code path
that would have raised was the one the second defect had disabled. Tests now
execute `get_tab_rows()` and the discovery calls rather than asserting they
exist.

The on-screen overlay in this entry is marked **experimental** and ships
switched off. It is verified on X11 only — there is no Windows or macOS machine
here to test against — and it stays in the development branch until it has
survived contact with play. `--overlay-probe` reports what any given machine can
actually do, which is what a bug report from one of them should carry.

### Added: a Survey tab in preferences, and a working hook to put it there

One tab with three sections — store, sharing, overlay — rather than three tabs.
The injection hook gives a component one tab, and these are settings a commander
configures in one sitting.

Getting it there meant fixing the hook, which only half worked. On the TUI side
an injected tab's controls were collected through a hardcoded widget-id map
inside `tui/preferences.py`, so a component could draw a tab whose settings were
silently discarded on save unless somebody had also edited the front end. A
component knows its own widget ids and its own config keys, so it now declares
them with `preferences_bindings()` and the screen asks. On the GUI side builders
were called with no arguments and so had no route to the dialog's `_record()`,
which is why nothing had ever used that hook; they are now handed the dialog,
with the bare call kept for anything written against the old signature. A test
asserts every declared binding names a config key that actually exists, because
a binding pointing at a missing key fails invisibly — the control moves, Apply
succeeds, the value is gone by the next load.

The overlay row reports what the renderer is doing rather than what the config
says. "Enabled" and "working on this machine" are different claims and only the
second is worth printing, so the status line distinguishes off, enabled but
unconfigurable, enabled but not yet started, and the capability summary the
renderer actually returned.

The sheet Test button tests what is in the boxes, not what was loaded when the
window opened. A test that checks the saved credentials tells you nothing about
the ones you have just typed in.

### Fixed: the TUI preferences screen printed to stdout

`_extra_tabs()` announced each component it found and printed a traceback when
one failed. Textual owns the terminal in that mode, so both drew over the
dashboard. They go to the debug log now.

### Added: an overlay of EDLD's own, on the platforms that can carry one — experimental

EDLD draws its own rather than speaking to somebody else's. Hooking into an
existing overlay tool would mean every EDLD user installing that tool first,
which is a poor answer to "why would I run this", and the established one is
GPLv3 against EDLD's MIT.

The renderer is a child process rather than a thread. Qt wants its event loop on
the main thread and EDLD's main thread is already the terminal's, the TUI's or
the dashboard's depending on mode; a child gives all three the same overlay,
keeps a renderer crash from taking the dashboard with it, and leaves the TUI
without a runtime Qt dependency. Frames go over stdin as newline-delimited JSON.
A socket was the obvious choice and is the wrong one — binding a localhost
listener raises a Windows Firewall prompt, collides with whatever else wanted
the port, and survives a parent that died badly. A pipe does none of that and
the child exits when the parent closes it.

Capabilities are measured rather than asserted. The renderer tries to be
translucent, click-through and always-on-top, reports what it actually managed,
and the parent logs it. Click-through is treated as mandatory: an overlay that
swallows mouse input over the cockpit presents as the game having locked up, and
nothing about that points the user at EDLD. Wayland reports unavailable outright
instead of half-working, because an ordinary Wayland client cannot request
always-on-top or place itself absolutely at all, and a window that appears
somewhere arbitrary and then sinks behind the game is worse than none. Exclusive
fullscreen defeats every overlay on every platform and cannot be detected from
outside the game; it is documented rather than worked around.

`--overlay-probe` runs the whole capability path and prints the result without
starting EDLD, so "will this work on my machine" is answerable in one command.

The protocol owns the child's stdout, so the real descriptor is duplicated away
and kept private while `sys.stdout` is pointed at stderr. This is not
hypothetical: EDLD's own import graph prints to stdout when an optional
dependency is missing, which lands between process start and the first protocol
line. The parent tolerates it by skipping anything that is not JSON, but a
stray print added later would have become a protocol bug rather than a stray
print.

What it draws is deliberately almost nothing. In an SRV, within 20 km of a
deposit already recorded on this body: a compass tape with the bearings, the
nearest one named with its range, and how many of the body's mining signals are
still unfound. Everywhere else — docked, in supercruise, in the ship, on a body
with nothing recorded — it is blank. There is no header, no logo and no idle
state, because an overlay that is always on is wallpaper and stops being read. A
mark behind the commander is dropped rather than pinned to the edge of the tape,
since a mark at the edge reads as "over there" when the truth is "behind you".

Bearings are driven from the Status.json position ring on a half-second tick
rather than from journal events, because they have to track a moving SRV and no
journal event fires while driving in a straight line. A position older than
three seconds means the game has stopped writing Status.json, and the overlay
clears rather than leaving bearings that are now fiction.

### Added: recording what a deposit is actually like

Automatic capture gets the position, the commodity, and the fact that a deposit
is there. It cannot get how much is left or how dense the seam is, because
nothing in the journal says — those are the commander's assessment and there was
no way to record one. The store had the columns and nothing wrote to them.

`mark_here()` resolves the deposit by position rather than by selection: the
commander standing on the thing they are describing is both the natural way to
do it and the one that needs no list to pick from. Matching uses the same
proximity rule that records a deposit in the first place, so a judgment cannot
attach itself to a neighbor, and unlike the recording path it ignores the
commodity — you do not have to name what you are standing on.

Blank fields leave stored values alone, so setting the amount does not wipe a
density recorded last week, and re-setting a value to what it already was is not
treated as a change. Any real change clears `published_at`, so the correction
reaches the sheet on the next flush; a fix that stays local while the squadron
keeps reading the old number is worse than no fix.

Marking a deposit Depleted stamps the depletion log, the same as the explicit
path already did.

Two separate test-data switches, because they answer different questions.
"Flag my finds as test data" marks everything recorded from now on, for while
you are setting up. "Publish test rows too" decides whether flagged rows leave
the machine at all. Default is flag nothing, publish nothing flagged.

### Added: the survey can publish to a Google Sheet

Optional, off by default, and separate from the store. What EDLD records stays
in `mining.db` on the machine that recorded it; this is the other half, for
commanders who want a squadron reading their finds.

Writing to Sheets needs OAuth or a service account — an API key authenticates
reads of public data and cannot write at all. Both alternatives cost the user a
Google Cloud project, and neither can ship in an open-source binary, because an
embedded client secret is a published one. So the receiver is an Apps Script
web app bound to the target spreadsheet: `sheets/Code.gs`, with the walkthrough
in `sheets/README.md`. No project, no OAuth, no Google client library, and what
a squadron leader hands out is a URL and a token.

The duplicate check lives in the script rather than in EDLD, because only the
sheet knows what is in the sheet. Several commanders write to a squadron sheet
and none of them can see the others' local stores, so a client-side check would
still have two people who found the same rock on the same evening both
appending it, each correct about what they had seen. The script takes a document
lock and the second one updates the first one's row. EDLD's side of the contract
is the deposit id — the geometry is resolved here, where the body radius is
known, and the script matches a twelve-character string.

An existing row is only overwritten by a report carrying a newer
`last_confirmed`, so a commander replaying an old session cannot walk back a
fresher reading; blank cells are filled in regardless of age.

Nothing is marked published until the script has confirmed it. A transport
error, an HTML error page from an uncaught server-side fault, a rejected token,
or a response that accounts for fewer rows than were sent all leave the deposits
pending for the next flush. The failure this is guarding against is the one
where the HTTP request completes and the rows are marked sent on the strength of
that, which is how a shared sheet quietly stops filling up.

Deposits go out when the commander leaves a body rather than as they are mined.
Sheets permits roughly sixty writes a minute and one real session produced 608
refine events, so a send per event would be rate limited inside the first minute
of a rig run.

The deployment URL carries the deployment id in its path, which is half of what
is needed to write to somebody's spreadsheet, so only the hostname is ever
logged. `Token` is redacted from the debug header by name.

The column order is a positional contract between `Code.gs` and
`core/sheets_publish.py` — a field added to one and not the other lands in the
wrong column rather than raising anything, so a test asserts the two lists match.

### Changed: galactic facts moved out of the commander directory

Some of what EDLD stores is a fact about a commander and some of it is a fact
about the galaxy. A commodity's galactic average is the same number whoever
reads it off a market board, and a surface deposit is in the same place whoever
finds it. Both were being written under `commanders/<fid>/`, so a second
commander started from nothing and the two copies then drifted with nothing to
say which was current. `explo.db` has always sat at the data root for this
reason; the rest now joins it in a shared `data/` directory.

The commodity ledger move is a merge rather than a file move, because each
commander directory may hold its own copy. Per commodity the earliest
`first_seen` wins, the latest `last_updated` wins and carries its `mean_price`
with it, and the observation counts are summed. That last one is the trap: the
obvious merge picks a winning row and takes its counters along, silently
discarding the other commander's count, and the number that comes out still
looks entirely plausible. Every merge logs its row count so the arithmetic can
be checked afterwards. Source files are left where they are.

### Fixed: the data directory was Linux-shaped on every platform

`_user_data_dir()` had one branch, and it was the XDG one. That was true of the
machine EDLD was written on and of nothing else the release pipeline builds for.
Windows and macOS binaries were putting the config, the databases and every
plugin's state in `~/.local/share/EDLD` — a directory neither platform shows the
user, backs up, or expects anything to be in. It now resolves to `%LOCALAPPDATA%`
on Windows and `~/Library/Application Support` on macOS, with the XDG path and
its `~/.config/EDLD` symlink unchanged on Linux.

### Fixed: a Status.json the poller could not read looked like a closed game

The Status poller ended in `except Exception: pass`. Status.json is the live
source for hull, shields, fuel, balance and surface position, and it is also the
freshness signal for whether the game is running at all, so a payload the poller
could never parse presented as a commander who had quit — every one of those
values frozen, and nothing anywhere saying why. The poller now reports the first
occurrence of each distinct fault and counts repeats, which keeps a torn read of
a file the game rewrites twice a second from flooding the log while still making
a persistent fault visible.

---

## Released in 20260914

### Fixed: the hold was only ever as fresh as the journal

Cargo.json is a live file — the game rewrites it whenever the hold changes,
for whichever vessel changed. EDLD read it once at startup and thereafter only
when a journal event said to, so the manifest could only ever be as current as
the journal was.

Journals lag. They are buffered, they rotate, and a directory that is synced,
rotated, or rewritten underneath the running game leaves the file on disk
frozen while the game carries on appending to a handle that no longer has a
name. In a real capture the newest journal stood still for five hours — its
last line a return to the main menu — while Cargo.json tracked 620 t of ore
into the hold. EDLD showed an empty ship the whole time, and reported the
commander as not in game, because nothing had told it to look at either.

Cargo.json is now followed the way Market.json already was: the same watcher
thread, the same two-second mtime check, no re-read and no refresh when
nothing has changed. Applied strictly by vessel, as everywhere else that
touches this file — reading it without checking which hold it describes is
what once put SRV ore in the ship's.

This does not repair the journal itself. A stalled journal still costs the
mode, the location, and everything else only the event stream carries. It does
mean the hold is read from the file the game keeps current, rather than
inferred from a record that may have stopped.

---

### Fixed: the SRV's hold was empty until the next chunk was refined

The startup replay rebuilds the ship's hold from the journals, and `on_load`
applies `Cargo.json` over it when that file describes the Ship.  Neither did
anything for the SRV.

The SRV's hold is never listed in a journal event — those carry a count and
nothing else — so the only record of what is in it is `Cargo.json`, and only
while the commander is aboard.  A mining session is left in the SRV, which
means the very case where it matters: resuming with 11 t of Monazite aboard
and `Cargo.json` saying exactly that, the SRV manifest read empty and stayed
empty until the next refined chunk landed.

Seeded from `Cargo.json` at startup now, applied strictly by vessel — reading
that file without checking which hold it describes is what once put SRV ore in
the ship's.  A test asserts the ship's hold is left alone when the snapshot is
the SRV's, so a second unguarded application cannot creep back in here.

---

### Fixed: the cargo replay was reading four-month-old journals

`_bootstrap_from_journals` took the four most recent journals by modification
time.  Elite's journal names are ISO timestamps and sort chronologically on
their own; mtimes do not, and do not survive a file sync between machines.  In
a real capture the four newest by mtime were from 19 May and the newest by
name was from 13 September, so the replay rebuilt the hold from journals four
months stale and never opened the current one.

This had been latent.  The replay used to apply its result with `if items:`,
so an unhelpful answer from an old journal was falsy and fell through to the
persisted copy, which was usually about right — the wrong-file bug was hidden
behind a second bug that happened to mask it.  Correcting the first, so an
empty hold could stand, let the wrong file speak: no cargo after startup, and
a capacity read from whatever ship was flown in May.

`find_latest_journal()` has always chosen by name.  The cargo replay and the
hull bootstrap in `ship_health.py`, which had the same mtime sort, now agree
with it.

---

### Fixed: a dimmed or highlighted value stopped being monospace

The GUI aligns its value columns by rendering them in a monospace face, which
`QLabel[role="val"]` supplied.  But a value's color is carried by that same
role: `classes_to_props` turns `"val dim"` into `role="dim"` and
`"val highlight"` into `role="highlight"`, and neither named a font family, so
either one dropped the value back to the proportional face.  Every column the
shared helpers had padded into line then lined up with nothing.

The cargo manifest's new column headings were the visible case — the headings
are dimmed, so Tons, Price and Value were set proportionally above monospace
figures and sat over none of them.  The fault was not new and was not confined
to cargo; the headings were simply the first place two rows that had to agree
were colored differently.

Monospace is now keyed on a property `KVRow` sets on its value label once and
never rewrites, rather than on the role, because the role is exactly what
changes when the color does.  Prose rows are untouched: they are not value
columns and do not carry the property.

The terminal dashboard was never affected — a terminal has one cell width —
and its headings were checked against the same data to confirm it.

---

## Released in 20260913

### Fixed: sold cargo came back after every restart

The hold cannot be read from any one journal event, so it is rebuilt at
startup by replaying the recent journals: the last event carrying a manifest
is the baseline, and everything that moved cargo afterwards is applied on top.
Sales were skipped, on the stated grounds that a sale emits its own cargo
event which resets the baseline.

It does emit one.  It carries no manifest.  In a real capture, selling 120 t
of Tritium produced `Count: 127` with no Inventory, and selling the remaining
127 t of Low Temperature Diamonds produced `Count: 0` with no Inventory.
Neither reset anything, so both cargoes stayed in the hold across every
restart, and a Thortveitite transfer made three hours later was added on top
of goods that had been sold.  The panel read 326 t of a 1024 t hold with 79 t
aboard, and reported 82M credits of cargo when 38M was there.

The replay now applies `MarketSell`, `MarketBuy` and `EjectCargo` as well, and
a Ship cargo event reading `Count: 0` empties the hold whether or not it names
a manifest — that being the one count-only form whose contents are not in
doubt.  A count-only event with a non-zero count is still left alone: the
journal does not say what the count is made of, and `Cargo.json` on disk
belongs to the present rather than to the replayed moment, which after an SRV
session means it is the SRV's.

Alongside it, a second fault in the same handful of lines: the replayed result
was applied with `if items:`, so an empty hold — falsy — fell through to the
persisted copy.  Even once the sales were replayed correctly, a sold-out hold
would have kept its old contents.  The test is now against `None`.

The regression test replays that capture event for event.

---

### Added: column headings on the cargo manifest

The manifest showed three unlabeled numbers per row and left the reader to
work out that the middle one was per ton and the last was the line total.
Both front ends now head the ship's hold and the SRV's with Commodity, Tons,
Price and Value, built from the same column widths as the rows so the headings
sit over what they name, and placed above the rule so it underlines them.

---

### Fixed: the GUI collapsed the column padding the TUI lines up with

The cargo manifest lines up its three columns — tons, price per ton, line
value — by padding each to a fixed width in `core.ui_helpers`.  Both front
ends call the same helper and receive the same string, which is why this was
invisible from the code: the strings were never wrong.

Every label in the Qt window is `Qt.RichText`, and Qt collapses runs of spaces
exactly as a browser does, so the padding was being squeezed to a single space
between the label and the screen.  `    57K cr` arrived as `57K cr`, the
separators in a manifest lined up with nothing, and the totals row — whose
price column is deliberately blank but full width, so the line still sits
under what it totals — rendered as `| |`.

`to_html` now protects runs of two or more spaces, and a leading single space,
as non-breaking.  Ordinary single spaces between words are left alone so the
prose rows elsewhere in the window still wrap.  This was never specific to
cargo: any column the shared helpers pad was arriving squashed, and all of
them now line up.

The tests round-trip each value through a real `QLabel` and a `QTextDocument`
and assert on where the separators land, because comparing the built strings
against each other proves nothing when both front ends are handed the same
one.

---

## Released in 20260912

### Added: the sell table, as two files and a popup

The catalog answers what a commodity is worth on average.  It does not
answer the question actually asked on arriving somewhere with a full hold,
which is what this place will pay, and in what order to unload.  Market.json
holds that answer for as long as the commander stands there, sorted by
Frontier's own ordering rather than by anything useful.

Two files now sit beside the catalog and are rewritten on the same trigger:
`data/cargo.commodities.md` and `data/cargo.commodities.html`.  Each carries a
heading naming the market being quoted and a two-column table of localized
commodity name against price, most valuable first.  The HTML is standalone —
no stylesheet to ship beside it, and it follows the reader's light or dark
preference rather than assuming one.

Which market gets quoted comes from `cargo_price_context()`, the same resolver
the Cargo panel prices the manifest against, so the panel and these files can
never name different markets: a Spansh target when one is set and loaded, the
station underfoot otherwise, and the galactic average when there is neither.
The galactic figures come from the catalog rather than from
`cargo_mean_prices`, because the catalog is the only source that carries a
display name alongside the price, and a table of internal symbols would not be
readable.

Carriers are excluded throughout.  A fleet or squadron carrier market is
player-run, mobile, and rewritten without notice, so docking at one leaves the
files and the popups describing whatever was quoting beforehand, exactly as if
the commander had not docked at all.  The catalog still absorbs a carrier's
commodities — identity is worth having wherever it turns up — but its prices
never reach the sell table.  The carrier test is a substring match rather than
a list of station types: Frontier writes `FleetCarrier`, Spansh writes
`Drake-Class Carrier`, and a squadron carrier will be a third spelling that
nobody has captured yet.  Nothing else in the game has "carrier" in its station
type, so the looser test is both sufficient and does not need revisiting.  The
Market.json reader's existing `FleetCarrier` check widens to the same rule,
which means a squadron carrier no longer prices the manifest either — it never
should have.

Only prices an NPC will actually pay appear.  Stations list carrier-only
commodities and quote a sell price for them regardless, and nobody in the
galaxy will honor it: the three Titan Maw tissue samples list at 476,614,
317,614 and 209,527 cr at an ordinary Coriolis station, which put one of them
second in the table at almost every market in the bubble.  The tell is that
they carry no galactic average, because there is no NPC trade in them to
average — every other tissue sample, Titan Deep included at nearly half a
million, has one and sells perfectly well.

So the exclusion is the absence of a galactic average, not the absence of
demand.  A station with nothing on order still pays, and filtering on demand
would have cut the table from 367 rows to 67 and hidden most of what is worth
carrying.  The commodities concerned are read from the catalog rather than
from the market in hand, which means the judgment improves as more markets
are seen: a commodity that shows a real average anywhere drops out of the
exclusion everywhere, and an empty catalog excludes nothing rather than
guessing.  Matching is on the display name, since Frontier's internal symbol
for a Titan Maw sample is `thargoidtissuesampletype10a` and no other source
spells it that way.  The catalog still records them — it records everything
— it just stops quoting them.

The popup opens on a Mineable tab, with All Items behind it.  Arriving with a
hold full of ore, the question is about ore, and the unfiltered table answers
it badly: at a real captured market the most valuable line is Iridium at
542,736 cr, which cannot be mined, and the first thing that can is four rows
down.  Mineable cuts that market from 364 rows to 53.  Both tabs carry their
count in the tab label, so the size of each is known before it is opened.

What can be mined is stated in `data/mining.py`, because Frontier publishes no
flag for it, and it is nearly all category: everything in Minerals is mined,
plus ten named Metals — the refinery outputs — and four named Chemicals, the
ice-ring yields and carrier tritium.  Those fourteen are exactly what appears
in `MiningRefined` and `ProspectedAsteroid` across a real 210-journal capture;
nothing outside Minerals turned up beyond them.  Leaning on the category is
what keeps the table cheap: a mineral added in a future update is mined the
day it ships without an edit, and only a new mineable metal or chemical would
need one.

Both tables stripe their rows.  Two columns a hundred rows deep are hard to
read across without one, and the price sits at the far edge from the name.
The stripe is a new derived palette entry, `$row-alt`: the block fill pulled
12% toward the text color, which lightens it on the dark palettes and darkens
it on the light one with no per-theme case, and which custom themes inherit
without stating anything.

That figure is set by the terminal rather than by taste.  The obvious choice
was `$title-bg`, already one step above the block fill and already what the
panel title bars use — but one step is six points per channel, and a
256-colour terminal quantizes `#1c1810` and `#241e16` onto the same xterm
entry.  Six of the eight palettes collapsed that way.  The stripe was
therefore perfectly visible in the Qt window, which is always truecolor, and
completely absent in the terminal, which is exactly how it was reported.
Anything under a 10% blend still collides somewhere; 12% clears every palette
with margin and still reads as about a 9% step where truecolor is available.
A test now quantizes both colors for every palette and fails if they land on
the same entry.

Neither front end got there for free.  Textual has no `:nth-child`, so the
stripe is a class applied while composing, and the two labels in a row had to
be made transparent or they punched the block fill back through the middle of
it.  Qt supplies an `alternate-background-color` of its own when the
stylesheet states none, and its default is a light gray that is unreadable on
every dark palette here; the tables are now styled from the palette like
everything else, header and gridlines included.  The tests assert on rendered
color — sampled across each row's full width in the TUI, and from the
rendered viewport in the GUI — because a class that is applied but paints
nothing looks exactly like working code from the source.  Rendering in
truecolor was not enough on its own, though: that is what passed while the
terminal showed nothing.

Mineability is decided once, on the row, rather than by each surface — the
files carry it too even though neither renders it, so a later decision to
split them the same way needs no second opinion about what a mineral is.

`Ctrl+S` opens the same table as a popup in both front ends, and closes it
again; `Esc` closes it too.  The key was free — EDLD saves nothing on demand —
and a second press reaches the popup's own binding rather than the app's,
which is the arrangement `Ctrl+O` already uses for Preferences.  The GUI also
carries it as View → Sell Table.  Both front ends ask the Cargo component for
the table rather than building one, so all four surfaces render the same dict
and a commander comparing the popup against the file sees one answer.

The popup is built when it is opened rather than cached, so it reflects the
market underfoot at that moment even when no Market.json has been written
since the last time it was looked at.  The GUI window is non-modal and reused
between openings, which means it has to be refilled rather than rebuilt — a
window that kept its first table would quote a station left behind hours ago.

Tests render both popups for real and assert where the columns landed, rather
than that the widgets exist.  Existence was what let an off-screen footer
survive review once already.

---

### Added: a running catalog of every commodity seen

Market.json is a snapshot of one station, overwritten the next time the
commander docks, so the galactic average it carries for each commodity is
visible while standing there and gone afterwards.  The prices were already
being kept — `cargo.json` accumulates a name-to-price map so the manifest can
still be priced after leaving — but only the price, with nothing to say which
commodity it belonged to beyond a lowercase symbol, and no record of when it
moved.

EDLD now keeps `data/cargo.commodities.csv` alongside the other per-commander
files: one row per commodity, carrying its internal symbol, Frontier's numeric
id, both localized names, its category, and the galactic average last recorded
for it, with the first sighting, the last price change, and a count of how many
times the price has moved.  A commodity is written once and its row is rewritten
whenever `MeanPrice` drifts from what is on file, so the catalog accumulates
across stations and sessions rather than tracking the station underfoot.

It follows Market.json wherever it is written from — the existing file watcher
picks up a market opened from the galaxy map within two seconds, and the
`Market`, `Docked` and `Location` events update it immediately when they fire
first.  All of them are guarded on the file's modification time, so one market
write is one pass no matter how many of them notice it.

Fleet Carrier markets are included, which is the one place this parts company
with the manifest pricing: `_read_market_json` discards them because their
`MeanPrice` of 0 is useless for pricing cargo, but a carrier still names real
commodities worth cataloguing.  A zero is treated as the absence of a galactic
average rather than a new one — it never overwrites a price already on file and
never counts as drift — so a carrier visit cannot flatten the catalog.  The
same rule covers the Thargoid tissue samples, which report zero at ordinary
station markets too: they are recorded, and their rows fill in if Frontier ever
gives them an average.

The catalog is a side record, so it is built not to take anything with it if
it fails.  A ledger that cannot be created leaves the Cargo component loading
normally, an unreadable file is rebuilt from the next market, and a failed write
leaves the previous file intact — but none of those pass quietly, which is the
failure mode this codebase keeps paying for.  Each one is reported to the debug
log.

`_canonicalise_key` in the Cargo component now delegates to the catalog's
canonicaliser rather than keeping a second copy of the same regex, so the two
cannot disagree about whether `$gold_name;` and `gold` are the same commodity —
a disagreement there would be two rows for one commodity and no drift ever
detected on either.

---

## Released in 20260911

### Fixed: a bounce to the main menu ended the session

Sessions split on the gap between the end of the last one and the next
`LoadGame`, and the end is recovered from the previous journal — a `Shutdown`,
an exit to the main menu, or, when the client crashed and wrote neither, the
last event in the file.  The scan kept the last main-menu marker it saw
regardless of what followed it, so a commander who dropped to the menu and
picked a mode again seconds later left one sitting mid-file, and everything
played after it counted as idle.

One real capture bounced at 20:22:43, was back in-game at 20:22:48, and played
another eighteen hours before the client died without a clean exit.  The
session was dated as ending at the bounce, so sitting back down two minutes
later looked like an 18.7-hour gap and split the session.

A marker only ends a session when no `LoadGame` follows it.  Checked against
all 194 journal pairs in a real capture: every boundary decision now matches
the actual idle gap, where seven previously split a session that had never
stopped.

### Fixed: the Cargo panel never said which market it was pricing from

The TUI queried `#cargo-price-src` and updated it inside a bare `except`,
`theme.py` carried layout rules for the row, and the row was never composed —
so the query raised on every repaint and the label simply never appeared.  The
GUI built its own copy and worked, with a comment claiming it sat "the same
place the TUI puts it".  The row is now composed, and both front ends read one
label built by `cargo_price_context()` beside the prices it describes, so the
header and the manifest cannot name different markets.

### Fixed: footer controls after the first were laid out off-screen

`.footer-lbl` carried no width rule, and a Textual `Static` defaults to filling
its `Horizontal`, so the first control in a footer took the whole strip and
everything after it was placed past the right edge — present in the DOM,
reachable by a synthetic click, and never drawn.  The navigation footer escaped
only because it set `width: auto` on each of its three controls by id.

The Cargo footer had one control and so never showed the fault, until a second
was added beside it: `cargo-target-btn` computed to the full 80 columns,
putting "Gal. Avg" at x=81 and the target-name label at x=161.  That label had
been invisible all along for the same reason — "No target set" has never once
been drawn.

`.footer-lbl` now sizes to its content, which is what all three footers wanted,
and the per-id navigation rules fold into it.  The Cargo footer gets the same
slack-taking label rule the navigation footer already had.

Tests for this render the block against the real stylesheet and assert where
things actually landed, rather than that a widget exists.  Existence in the DOM
was what made the bug survive review.

### Added: a control to pin the manifest to galactic average

Prices follow the target station when one is set and the docked station
otherwise, and there was no way back to galactic average short of undocking.
Clearing the target was not enough on its own — it falls back to whatever
station is underfoot, which is not what galactic average means — so this is an
explicit third mode rather than a target reset.

"Gal. Avg" sits beside "Set Target" in the Cargo footer in both front ends.  It
drops the target and pins pricing to the average until a new target is chosen;
`set_target()` releases the pin itself, so it is released for every caller
rather than each panel remembering to.


## Released in 20260909

### Fixed: the SRV's cargo was priced from a different market than the ship's

Per-unit value is a property of the commodity and the chosen price source.  It
does not depend on which vessel the ton is sitting in, but the Cargo tab said
otherwise: the ship's manifest resolved the target station's sell price, or the
docked station's, falling back to galactic average, while the SRV's manifest
only ever read `cargo_mean_prices`.  Docked at Metz Enterprise in Ega, 33 tons
of osmium in the Rhino read 44,051 a ton against the same ore's 264,306 in the
ship's hold, a sixfold difference on identical cargo.

It was invisible for three reasons.  Both figures are plausible on their own,
and nothing in the panel invites comparing them.  The panel prints one
price-source label above both sections, so the SRV rows appeared to come from
the market named in the header when they never did.  And the error is not a
consistent offset that could be eyeballed — sell price runs several hundred per
cent over galactic average on osmium, painite and ruby, and forty to sixty per
cent under it on alexandrite, low temperature diamonds and the other high-value
gems, so the SRV read high on some cargo and low on other cargo in the same
hold.

The sorts diverged with the prices.  Freight is ordered cheapest per ton first
so that a full hold answers the question of what to jettison, but the ship
ordered on the resolved price and the SRV on galactic average, which are
different orderings of the same manifest.  The SRV section also had no limpet
handling at all, so limpets sorted in with freight and headed the jettison list
at around a hundred credits a ton — the exact placement the ship's manifest
was changed to avoid.

Pricing, limpet separation and ordering now live in `core.ui_helpers`, in
`cargo_price_context()` and `cargo_manifest()`.  One context is built per
repaint and every hold in that repaint is valued against it, so the two
manifests cannot answer the same question differently.  Both front ends call
the same functions; neither prices anything locally any more.

The two expressions sat eighty lines apart in one method, duplicated across the
TUI and the GUI, which is why the front ends agreed with each other and both
disagreed with themselves.  A structural test now asserts the shape rather than
the output — one price context per panel, one manifest call per hold, no price
arithmetic left in either block — because a test that only exercises
`cargo_manifest()` would not notice a future edit that open-codes a lookup in a
renderer again.


### Fixed: the SRV totals line was assembled by string surgery

It rendered a manifest row with a price of zero and then replaced the
formatted zero back out to blank the column, which produced the right output
only for as long as the credit formatter's output stayed exactly nine
characters wide.  Both totals lines — the ship's and the SRV's — are now built
by `cargo_totals_cols()` alongside the manifest's own `cargo_cols()`, from one
set of column widths, so the separators cannot drift apart.

`_fmt_cr` and `_cargo_cols` moved to `core.ui_helpers` with them.  They were
byte-identical copies in the TUI and the GUI, which is the arrangement that let
the two price paths diverge in the first place.  Both names remain importable
from either block module.

### Changed: the SRV totals line shows capacity where it is known

It read "Carrying 41 t" while the ship's read "62/256 t", so there was no way
to tell from the panel how much room was left.  It now reads "41/72 t" in the
same columns.

The game never reports a surface vehicle's cargo capacity.  `LaunchSRV` gives
only a loadout name, a `Cargo` event for a surface vehicle carries a count and
nothing else, and `Status.json` reports current tonnage with no capacity beside
it — so the denominator comes from a table in `data/ships.py`, keyed by vehicle
and consulted through `srv_cargo_capacity()`.

Only established figures are listed: the Rhino at 72 tons, read off the
in-game panels, the Scarab at 4 and the Scorpion at 2.  Third-party references
giving the Rhino 24 tons are wrong, and provably so from the journals — real
SRV cargo counts run smoothly past 24 to a high-water mark of 68, which a 24 t
denominator would have displayed as a hold 283% full.  A vehicle with no
confirmed figure falls back to plain tonnage rather than a denominator that
might be wrong, because a wrong one reads as a full hold while there is still
room, or the reverse.  Adding one is a single line, and the totals line picks
it up with no other change.


## Released in 20260907

### Fixed: the ship's cargo vanished after resuming in an SRV

Resume a save while already in a surface vehicle and the new journal contains
no `Loadout` and no ship `Cargo` event at all — only SRV ones.  A real capture
of that session ran to 282 events without either.  Since only the current
journal is replayed, EDLD had no capacity and no manifest, so the Cargo tab
rendered an empty Ship section with a dash for its totals.

Capacity and hold are now recovered by replaying the recent journals forward.
No single event holds the hold: ship cargo events are often count-only — the
newest in a real capture read "71" with no inventory — and the contents are
frequently the product of transfers made afterwards, which had brought it to
110.  Reading one event found an older, emptied snapshot and reported nothing
aboard.

The last cargo event carrying an inventory is the baseline and every transfer
after it is applied.  Sales and jettisons emit their own cargo event, which
resets the baseline, so they need no special handling.  The journals win over
the persisted copy, so a save written while the hold was not yet known cannot
stick.

### Fixed: resuming in an SRV renamed the commander's ship

`LoadGame` reports the *vehicle* in that case — `"Ship": "MEV_Rhino"`,
`"Ship_Localised": "SRV Rhino"`, with `ShipName` and `ShipIdent` blank — and
taking it at face value replaced the ship's identity everywhere it is named.

It also reset `vessel_mode` to "ship" while the commander was plainly in an
SRV, and no `LaunchSRV` follows a resume to correct it.  A surface vehicle
reported here now sets the SRV state and leaves the ship's identity alone.


### Fixed: the ship's and the SRV's holds are told apart

Three faults kept the two confused, all of them surfacing now that the Rhino
carries a refinery and can hold cargo of its own:

- **Cargo.json was read as the ship's regardless of whose it was.**  The game
  rewrites that file for whichever hold last changed, so while the commander
  is in an SRV it holds the SRV's manifest.  It is now only applied to the
  hold it actually describes.
- **LoadGame emptied the ship's hold.**  Resuming does not unload anything,
  and no `Vessel: Ship` cargo event necessarily follows — resume straight
  into an SRV and only SRV events arrive, so the ship's cargo was lost for
  the rest of the session with nothing to restore it.
- **The SRV's manifest froze.**  Most SRV cargo events carry a count and no
  inventory, so the listing stuck at whatever the last event with one said.
  The count-only events now take the manifest from Cargo.json, which is the
  SRV's while the commander is aboard.

The Cargo tab lists both holds under their own headings, each with its own
totals, so a full ship and a full SRV read at a glance.

### Fixed: ore refined in an SRV was counted twice

The Rhino carries a refinery, and what it refines goes into the SRV's hold,
not the ship's.  `MiningRefined` credited the ship's manifest regardless, so
the ore was counted once when it was refined and again when `CargoTransfer`
moved it across — a hold showing 20 t in game read 40 t in EDLD.

Refining is credited to the ship only when the ship is the hold being filled.
The vessel the game last reported cargo for decides that, rather than the
commander's tracked vessel mode: `LoadGame` resets that mode to "ship", and
resuming a save while already in an SRV emits no `LaunchSRV` to correct it, so
a mode-based check silently stopped working after any reload — 60 t aboard
read 84 after another 24 refines.  The SRV's own `Cargo` events keep arriving
the whole time it is being filled, which makes them the dependable signal.


## Released in 20260906

### Changed: the desktop window opens at the terminal's proportions

Column widths lived twice — as literals in the terminal stylesheet, and not at
all in the desktop window, which handed the job to a pair of nested
QSplitters.  Qt sized those from widget size hints, so the desktop dashboard
opened with columns bearing no relation to the terminal's, and one stray drag
left it permanently lopsided with no way back.

`COLUMN_WIDTH_PCT` in the layout model is now the single definition, read by
both front ends.  The desktop columns are fixed proportional layouts rather
than splitters, measured at 34.0 / 32.0 / 34.0 percent against a model of
34 / 32 / 34.

Which window occupies which slot is still changed through
Preferences > Display; the geometry itself is not draggable, matching the
terminal.


### Fixed: session boundaries were never detected

A play session ends when the commander stops playing, and the journal records
that three different ways: a `Shutdown`, a `Music` event with `MainMenu`, or —
when the client crashed and wrote neither — simply the last event in the file.
A `LoadGame` more than fifteen minutes later starts a new session.

The check only ever looked at the journal being replayed.  Elite opens a new
journal on every launch, so the closing marker is always in an earlier file:
across a 269-journal capture a `LoadGame` never once followed a `Shutdown`
within the same file, and the comparison could not fire.  Every restart
therefore inherited the previous session's clock.

The marker is now recovered from the preceding journal before the replay
begins, covering all three cases, and an exit to the main menu closes the
session live as a `Shutdown` does.  Validated against 242 real journal
transitions.

### Fixed: the session clock was saved from the wrong variable

Two clocks existed: the `session_stats` plugin's, which the display reads, and
`state.session_start_time`.  Persistence wrote a module global that is only
ever populated by a previous *load*, so the stored value was stale or null.

Worse, the save was unreachable — `state.sessionend()` cleared
`state.session_start_time` on the line immediately above the `if` that guarded
on it.  The clock is now read before it is cleared, and the plugin's value is
what gets written.

### Changed: the dashboard is drawn before the journal is replayed

Preload fires thousands of events in a few seconds, and each one triggered a
repaint, so startup flickered through months of history before settling.
Repaints are held while the replay runs and done once when it finishes.


### Fixed: Commander and Crew windows stopped rendering partway down

`_fmt_health` lives in the Ship window, and the hull row that uses it was
moved to Commander without it.  The module imports cleanly and only fails when
the row is drawn — and because blocks swallow refresh errors, the window
simply stopped updating at that point.  Mode and Shields, set before the hull
row, populated; Hull, Fuel, Home System, Current System, Location, Power and
PP Rank, all set after it, stayed blank.

Three more of the same kind were found by scanning for it:

- `gui/blocks/commander.py` — the same missing `_fmt_health`.
- `gui/blocks/status.py` — `PP_RANK_NAMES` and `TextRow`, lost when Crew / SLF
  merged with Alerts, so the crew rank line raised.
- `gui/blocks/ship_info.py` — a whole colonization renderer left behind when
  colonization moved to Objectives, calling a helper the module no longer had.

Two were older than this release and had never worked: `ClickableHdr`, which
the Qt colonization view has called since before these merges and which was
never defined anywhere, and `_build_loadout_from_capi_modules`, referenced by
the CAPI stored-ships path and likewise never written.  Both are implemented.

`tests/test_layout_windows.py` now parses every module under `tui/`, `gui/`,
`core/`, `components/` and `data/` and fails on any helper or class name used
but never defined.  Compiling and importing cleanly is not enough to catch
this; only calling the code was, and nothing called these paths.

### Fixed: repaint routing lost seven plugin mappings

`_PLUGIN_TO_BLOCK` had been reduced to six entries — `crew_slf`, `alerts`,
`cargo`, `engineering`, `ship_health`, `assets` and `colonisation` were deleted
rather than retargeted when their windows merged.  An unmapped name falls back
to repainting every block, so nothing looked broken; the dashboard just
repainted wholesale on every crew wage payment.  That fallback is exactly what
hid the omission.

`_all_block_ids()` had drifted the same way, naming a window that no longer
exists and repeating two others.  It is derived from the id map again.

A layout release.  The window set had accumulated more panels than a screen
holds, several of them near-empty most of the time, and three size classes to
arrange them in.  This reduces the set by merging windows with their natural
neighbors and reduces the classes to two, which makes far more of the layout
interchangeable.

### Changed: two size classes, and columns that mirror

Every window is now either **Large** or **Center**, and every column adds up
to the same height so rows line up across all three:

    left / right   PANEL  + PANEL                   = 50 + 50      = 100
    center         CENTER + CENTER + CENTER         = 33 + 33 + 33 = 100

The right column mirrors the left: two large windows apiece, four such
positions in total, and any large window may occupy any of them.  The center
column is three equal windows, freely interchangeable.  Preferences > Display
already filtered its options by class and now offers five large windows for
the four large slots and three center windows for the three center slots.

``COMPACT`` and ``ANCHOR`` are retained as aliases of ``CENTER`` so a
``windows.json`` written against the previous three-class scheme still loads.

### Changed: Crew / SLF and Alerts merged

They are almost never busy at the same time — crew and fighter status is a
short fixed set of rows, empty unless a fighter is deployed or crew is hired,
and alerts are empty until something fires — so they share one window instead
of each holding a slot.  No tabs: an alert that needs a tab change to see is
an alert you miss.  Crew above, alerts flowing beneath.

This is what makes the center column three equal windows rather than a tall
pair with a short pair wedged between them.

### Changed: the Ship window

Ship Health became **Ship**, because the ship rather than its health is the
subject.  One header line — name, ident and type — over three tabs:

    Cargo         the hold, leading because it changes constantly
    Modules       every fitted module, worst-first within each power group
    Engineering   the material store by grade

Cargo and Engineering had windows of their own; both are about the vessel's
contents and neither filled a slot on its own.

### Changed: a new Objectives window

Work with an end state, as distinct from the running totals in Session and
the ship's contents:

    Missions      the massacre stack, then every other mission held
    Colonization  construction sites and their outstanding requirements

Missions came out of Session and Colonization out of Cargo.  Neither belonged
where it was: a mission stack is not a session statistic, and a depot's
shopping list is not the hold.

### Changed: ship condition is back in Commander

Shields, hull and fuel return to the Commander window's Info tab, under
Powerplay rank and separated by a rule.  Info is the default view, so that is
the one place they cost nothing to reach.  They are no longer duplicated in
the Ship window.

"Set Home" now reads "Set Home System", and the carrier tabs are "Carrier" and
"S. Carrier".  Both appear only when the commander actually owns a carrier of
that class — an empty tab implying one they do not own is worse than no tab.

### Changed: every window fits on screen at once

Objectives moved to the center column and Session merged into Career as its
first tab, leaving seven windows for seven slots.  Rearranging now swaps two
windows rather than hiding one.

Session and lifetime figures are the same question over two spans of time, so
they share one tab bar — Session, then Summary, Combat, Explore and the rest —
rather than two slots.  An Operations tab and a Career statistics panel are
planned once there is data to build them from.

### Changed: saved layouts are migrated once

A `windows.json` from before this release names windows that no longer exist —
Cargo, Engineering, Alerts, Crew / SLF and Session were all folded into other
windows — and the slot grid changed shape with them.  Salvaging what survived
would leave a half-populated grid, so a pre-version-2 file is replaced with the
current defaults and rewritten once.  A read-only home does not stop the
dashboard drawing.

### Changed: seams between sections that share a window

Crew / Alerts now carries an "Alerts" heading and a rule between the two
halves.  Sharing a window without a visible seam meant an alert read as
another crew row.

The Ship window's Cargo tab is likewise headed "Ship", and gains an "SRV"
section while a surface vehicle is out.

### Changed: the Session view stops repeating activity detail

Each provider fed its **full tab rows** into the Session view, which is a
different question from what the session produced.  A breakdown of the body
you are mining and a line per commodity describe the *place*; they belong in
the window that is about the place.  That is how ring hotspots, planetary
site counts and a row per refined commodity ended up in a session summary.

Providers now supply ``get_session_rows()`` for this view, falling back to
their condensed summary rows.  Removed from it:

- **Cargo currently held** — a state of the hold, not something the session
  produced, and already on the Ship window.
- **Ring and planetary sites** — the place, not the session.
- **The ship in use** — named in the Ship window's header and in Commander.
- **A line per refined commodity** — now one Refined total, with a count of
  how many kinds when there is more than one.
- **A line per raw material category** — now one Raw materials total.
- **Limpet stock and yield distribution** — states of the hold and of the
  ring rather than session output.  Both stay on the Mining tab, where the
  question is "how is this run going" and running dry ends it.

The Mining tab keeps every bit of that detail; only the Session view is
narrower.

### Changed: income is accounted for once, in its own section

The session total appeared twice in the Overview and again as a Credits row,
while the streams that make it up were scattered across the sections of
whichever activity produced them — and mined ore was filed under Trade, so a
mining session read as a trade run.

There is now one Income section, last because it tallies everything above it:
every earning stream largest-first, then Total earned and the hourly rate.
Mined sales are told apart from trade by `AvgPricePaid` — ore was never
bought, so it has no average paid price.

Only **redeemed** vouchers count.  Bounties accrued from `Bounty` events are
money earned that is still lost on death, so counting them as session income
counts credits that are not the commander's yet.  Bounties, combat bonds and
trade vouchers are all recorded when cashed in.

### Changed: further Session view corrections

- **Mining** — the commodity-kinds count and materials-collected total both
  proved uninteresting and are gone; Refined and Prospected remain.
- **Exploration** — "Distance" reported a jump count with light-years in the
  rate column, and its value repeated its own unit: now "Jumps  14  |  812 ly".
- **On foot** — surface deployment counting removed, same objection as the SRV
  counter.  Settlements visited and raw materials remain.
- **Exobiology** — "Bodies with bio" describes where you were rather than what
  you produced; Samples remains.
- **Missions** — "Failed" appears only when something failed, rather than
  standing at a permanent zero.

Every one of these stays in full on the activity's own window.

### Removed: SRV deployment counting

How many times a vehicle was deployed says nothing about what a session
produced.  Losing one would, and that already arrives as ``SRVDestroyed``.
The counter, its row and its ``LaunchSRV``/``DockSRV`` subscriptions are gone.

### Changed: the cargo manifest is sorted for jettisoning

Freight is ordered by value per unit, cheapest first.  With a full hold the
question is what to throw out, and that is answered by whatever is worth least
per ton — which was previously buried in the middle of an alphabetical list.
Prices follow the chosen source: the target station's when one is set,
galactic average otherwise.

Each row now carries three columns — units, price per unit, line value — at
fixed widths so the separators line up down the manifest and under the totals.

Limpets are consumables, not freight: never sold, and their count is what says
whether the run can continue.  They sit below a blank line, immediately above
the totals, and are excluded from the value sort — at around 100 cr a ton
they would otherwise permanently head the jettison list.

### Fixed: SRV cargo was applied to the ship's hold

``Cargo`` fires for the SRV as well, and those events name only a count —
never an inventory.  Untangled from the ship's, an SRV event with a count
above zero sent the hold off to re-read ``Cargo.json``, and an SRV ``Count: 0``
emptied the ship's manifest outright.  In a real journal that is 149 SRV
events against 12,815 for the ship, so it fired rarely and looked like cargo
mysteriously vanishing.

SRV tonnage is tracked separately and shown in its own section.  The journal
gives no inventory for it, so tonnage is all that section can show.

### Fixed: module names read like internal ids

The module list showed "Largecargorack", "Panthermkii Cockpit", "Mkii
Passengercabin" and "0 Point Defence (Turret)".  Three separate causes:

- Modules with no mapping fell through to title-casing their raw id.  The
  ones a real 299-module capture turns up are now named — cargo racks,
  passenger cabins, fighter hangars, vehicle hangars, limpet controllers,
  abrasion blasters, cargo bay doors.
- Utility mounts carry no size in game, so prefixing the size digit produced
  "0 Point Defence".  The prefix is dropped for them, and utility mounts whose
  id omits the mount type entirely — `hpt_chafflauncher_tiny` — are handled
  rather than falling through.
- Cosmetics ride in the same Loadout list as real modules.  The filter matched
  id prefixes, so anything whose id begins with the ship rather than the item
  type got through: ship kits, bumpers, spoilers, cockpit skins.  Matching on
  substrings catches them whatever the ship prefix.  A real 51-entry loadout
  now yields 39 modules and filters 12 decorations.

### Fixed: the SRV that called itself Testbuggy

Surface vehicles carry Frontier's internal development names in the journal,
and they are not guessable: ``testbuggy`` is the Scarab and has been since
2015.  The fallback title-cased the raw id, so "Testbuggy" reached the screen.
All four are now mapped — Scarab, Scorpion, Nomad and Rhino — with the
journal's own localized field preferred wherever it supplies one.

---

### Added: a guard against window-registry drift

Windows are declared in four places that have to stay in step — the layout
model's class registry and display names, the slot grid, and each front end's
DOM-id and block-class maps.  Every merge in this release left one of those
behind at least once, and every such failure is silent: the window simply
never appears, or never refreshes.

`tests/test_layout_windows.py` derives what must line up from the registries
themselves.  Adding a window without wiring it now fails four tests
immediately rather than going missing on someone's dashboard.  It also checks
that every column sums to a full height, that every window has a slot of its
class, that Preferences > Display offers only class-matching windows, and that
every repaint target names a live DOM id.

## Released in 20260905

A consolidation release.  Several windows had grown to restate one another —
the same body listed twice for its value and its flora, hull and shields shown
in two places, a mission stack sitting apart from the session it belongs to —
and the dashboard was paying grid space for the duplication.  This release
folds each of those into the window it belonged with, and fixes the routing
and carrier bugs found along the way.

### Fixed: routing worked in the desktop window and never in the terminal

FSD and Neutron plots ran to completion and then vanished.  Both routers were
returning results the whole time; the worker thread died on its own last line
marshalling the result back onto the event loop.  `call_from_thread` is defined
on `App`, not on `Widget`, so calling it on the block raised `AttributeError`
in a daemon thread — silently — leaving the status label on "Plotting…"
indefinitely.  The desktop window was unaffected because Qt marshals through a
signal instead.  `tui/search_modal.py` had been using the correct
`self.app.call_from_thread` form all along, which is why the Cargo target
search worked and this did not.

`tests/test_tui_thread_marshalling.py` scans every module under `tui/` for
App-only methods called on `self`, so this class of bug is caught for windows
that do not exist yet, and separately pins the premise that `App` has the
method and `Widget` does not.

### Fixed: fleet-carrier routing

Carrier plots were accepted with `HTTP 202` and then never resolved.  The
endpoint and every parameter name had been correct all along.  Spansh's own
front end submits through jQuery with `traditional: true`, which serializes a
list as repeated bare keys — `destination_systems=6681123623626` — where EDLD
was sending a JSON string.  The job was queued with a destination list that
parsed to nothing.  `refuel_destinations` had the same problem in reverse: an
empty array is omitted entirely under that serialization, not sent as an empty
value.

Carrier routes now come back with the fuel planning that makes them worth
having: tritium burned per jump, tank level on arrival, restock stops and
amounts, and which systems have a market or a pristine icy ring to mine.  The
Carrier tab has a real form in both interfaces, prefilled from live carrier
state.

Expectations in `tests/test_spansh_carrier_params.py` are derived from a
completed job saved from the site rather than restated by hand, so a future
list-shaped parameter fails the test instead of being quietly JSON-encoded onto
the wire.

### Fixed: squadron carriers overwrote fleet carriers

`CarrierStats` reports both kinds of carrier through the same event,
distinguished by `CarrierType`, and both were being written to the same state
field.  Whichever event arrived last won, and the other carrier disappeared
from the display.  They are now tracked separately, with `CarrierID` recorded
so `CarrierDecommission` can tell which one was sold.

### Fixed: the Assets carrier tab read keys nothing produced

Four of its ten rows could never populate.  Reserve read `reserve_balance`
where the parsers write `reserve`; Upkeep read `coreCost`, which no parser has
ever written; and both cargo rows read a `capacity` sub-dict that is read
*from* the CAPI payload but never written *into* the carrier state.  Meanwhile
twenty-one parsed fields had nowhere to appear.

Three separate parsers populate that state and they did not agree on key names,
so the tab's content depended on whether CAPI had polled recently.  They now
share a vocabulary, and `core/ui_helpers.py` holds the single description of
what the tab shows so the two interfaces cannot drift.  A test extracts every
key the display reads and every key the parsers write, and fails if the display
reads something nobody produces.

### Changed: windows folded into the window they belonged with

| Was | Now |
|-----|-----|
| Assets | Wallet / Ships / Modules / Fleet Carrier / Squadron Carrier tabs on **Commander** |
| Exobiology | nested under each body's row in **Exploration** |
| Massacre Mission Stack | the Missions tab in **Session** |
| Colonization | the Colonization tab in **Cargo** |

Exobiology is the clearest case: every body carrying biological signals was
listed twice, once for its cartographic value and again for its flora.  The
biology now sits indented beneath the body it belongs to, so a body's full
story is in one place.  Cargo and Colonization are the same activity from
opposite ends — what you are carrying against what the depot still needs — and
Cargo collapses to a couple of rows on a hauling run, which is exactly when a
construction site is live.

Hull, shields and fuel were shown in both Commander and Ship Health.  They now
live only in Ship Health, which is also where the ship names itself: its name
and ident head the window, with the hull type on a second row.  Commander's
header is the commander alone.

No data was dropped in any of this.  A `windows.json` written before the merges
still loads: names that no longer exist are dropped, and any window whose saved
slot has since gone — column A went from three positions to two — is rehomed
into the first free slot of its class rather than being silently lost.

### Added: every mission type on the board

Mission tracking only ever covered massacres, because that is all the stack
view needed.  The Session window's Missions tab now shows the massacre stack
summarized by source faction as before, followed by every other mission the
commander holds, grouped by type and dropping off as each is completed, failed
or abandoned.

The massacre-specific bookkeeping moved out of the event match into a method of
its own so the general handler can record every mission first and then delegate,
rather than one `case` shadowing the other.

### Added: mining session context

Tonnage and rate figures said nothing about where they were earned — 180 t is
excellent in a depleted ring and mediocre in a pristine one.  Mining now
captures the ring's reserve level, its class and its hotspots, alongside the
two numbers that actually end a run: limpets remaining and how full the hold
is.  Raw materials collected while mining are recorded too.  Reserve level was
not captured anywhere in the codebase before this.

### Changed: Discord launch message and periodic summary

The periodic summary had no commander, no ship and no location, so a reader had
numbers with no idea where they came from — and despite income being tracked,
it never appeared.  Both are fixed.  Values wider than the numeric columns no
longer set the column width, which had been right-shifting every figure in the
block.

The launch embed leads with who and where, then reports credits, cargo, fuel
and the fleet carrier, all of which were tracked and none of which were shown.
A carrier parked twenty thousand light years away is easy to forget about.

### Fixed: `--trace` wrote the Discord webhook in cleartext

The trace header dumps the effective config on every launch, and those logs get
attached to bug reports.  A webhook URL is a bearer credential.  Credential-
shaped keys are now redacted by substring match — `webhook`, `token`, `secret`,
`password`, `apikey`, `auth`, `credential` — reporting whether a value is set
without the value itself, which is the only thing that dump was answering.

**If you have shared a `--trace` log, rotate your webhook.**  The redaction
only protects logs written from here on.

### Fixed: a new window could silently never refresh

`_all_block_ids()` in the terminal interface was a hand-maintained list.  A
window absent from it rendered its placeholder rows forever, which is exactly
what happened during development of this release.  It is now derived from the
window registry.

### Added: carrier jump notifications

A scheduled jump locks a carrier down for about fifteen minutes — nothing can
dock, and anyone aboard is going wherever it goes — so all three transitions
now notify: scheduled (with carrier name, ident, destination and countdown),
canceled, and arrived.  Fleet and squadron carriers are tracked separately and
can have jumps in flight at the same time.  They go out through the alerts
component, so each lands in the Alerts window and is emitted to the terminal
and Discord at its own configurable level — `CarrierJumpScheduled`,
`CarrierJumpCancelled` and `CarrierJumpComplete` under `[LogLevels]`.

The events are thinner than they look.  A jump request names the destination
and departure time but not the carrier; a cancellation names neither, so the
pending jump recorded at request time is the only record of where it was going.
Completion arrives as `CarrierLocation` when the commander is elsewhere and
`CarrierJump` when aboard — and when aboard, both fire about a minute apart.
`CarrierLocation` is also a periodic status event, outnumbering real arrivals
roughly two to one in a real journal, so an arrival is only recognized when it
names the destination that was requested and the departure time has passed.
Replaying a 269-journal capture accounts for every request exactly: 178
scheduled resolve to 170 completed, 3 canceled, 4 re-targeted and 1 still
pending at the end of the logs.

### Fixed: riding a carrier through a jump blanked its system

The `CarrierJump` handler read `SystemName`, which that event does not carry —
it names the arrival system in `StarSystem`.  Every jump the commander rode
along with set the carrier's recorded system to a dash.

### Fixed: a departure time nobody could read

The carrier jump notification ended with `— departs 05:19`, taken straight
from the journal's UTC timestamp regardless of the `UseUTC` setting.  For
anyone not on UTC it was neither their wall clock nor a duration.  It now
follows `UseUTC` like every other time EDLD prints, is bracketed rather than
dash-separated so it cannot be misread as part of the countdown, and is
labeled when it is UTC.

### Changed: config files gain new settings automatically

Every release that adds a setting left existing configs without it.  Nothing
broke — resolution falls back to the default — but the warned sections printed
a line per missing key on every launch, and a key absent from the file is one
the user cannot discover or edit.

New defaults are now appended to the existing `config.toml` on startup, in
place and by line so the comments in a hand-edited file survive.  Only
additions, only at the top level, and never keys whose default is empty:
credentials and paths are the user's to supply, and writing `ApiKey = ""` into
their file is noise.  Profile sections are untouched.

`example.config.toml` had drifted — missing keys and two whole sections — and
the config generated for a fresh install omitted `[CAPI]`, `[Colonisation]`
and `[SessionMgmt]` entirely.  Both are current, and a test now derives what
must be present from the defaults themselves, so the next setting added fails
there rather than in someone's log.

### Changed: the Session summary no longer repeats the route

Remaining jumps and next destination were duplicated into the Session window
from Exploration.  The Navigation window owns the route, including the
follower's next-system readout in its footer.

### Fixed: a finished route outlived the trip

Arriving at the last waypoint of an EDLD-plotted route left it stored, so
jumping onward reported being off a route that had already been completed.
Reaching the final destination now retires the route.  The game's
`NavRoute.json` is left alone — that one is the game's to manage.

### Fixed: mining recorded surface points of interest as hotspots

A surface scan returns two unrelated families of signal through one event.
Bare commodity names — Painite, Monazite, Low Temperature Diamonds — are
mining hotspots.  Everything spelled as a `$SAA_SignalType_*` token is a
surface point-of-interest category, and `$PlanetaryMiningLocation_Name` marks
the body itself.  All of them were being counted, which put rows like
"Human  3 hotspots" and "Planetary Mining Location  28 hotspots" in the mining
panel next to the real ones.

Only commodities are counted now, localized names are preferred where the
journal supplies one, and case is normalized — the same commodity appears as
both `Tritium` and `tritium` across a real journal.

### Added: ring and planetary mining sites, listed separately

Planetary mining locations are new, and a ring and a planetary surface are
different kinds of place — one has hotspots you fly into, the other has sites
you land at.  They now get a heading each, with every mineable body scanned
this session listed under the right one and the body you are currently at
marked:

    ─── Ring sites ───
      Ega 3 A Ring          Common · Rocky
        Serendibite         2 hotspots
        Musgravite          2 hotspots
    ─── Planetary sites ───
      Ega 3 a               20 sites
    ▸ Ega 3 d               28 sites
      Ogmar A 1             13 sites

The journal records how many surface sites a body has and nothing about what
any individual one holds — that detail exists only on the in-game surface map.
Checked against every body carrying a planetary mining location across a
269-journal capture: the count is all there is.

Dropping into a ring hotspot from supercruise now marks which one is being
worked, which overlapping hotspots make ambiguous from the ring's signal list
alone.

Bodies scanned but with nothing to mine are omitted.

### Changed: the mining section is headed by the body, not "Ring"

Mining happens at planetary locations as well as in rings, so a section headed
"Ring" with the body demoted to a row inside it was wrong for half the cases.
The body is now the heading, with reserve level, ring class where there is one,
and hotspots beneath it.

### Changed: smaller things

- Engineering no longer prints a totals row above every material grade.
- Navigation's Carrier tab lost its "unfinished" banner.
- The README badge row is down from ten to six.
- `example.layout.json` was on a schema the loader has not read for some time
  and named windows that no longer exist; it now matches `windows.json` and the
  shipped default.

---

## Released in 20260901

A structural release.  The body-data layer that feeds the Exploration and
Exobiology windows had grown as one undifferentiated block, and a bug that had
been sitting in it for some time turned out to be a direct consequence of that
shape rather than a slip in any one place.  Splitting the layer along the seam
the two domains actually have is most of this release; the bug is fixed, and a
test now derives what used to be maintained by hand.

### Changed: the body-data layer is split by domain

`core/explo_db.py` and `core/explo_ingest.py` each did two jobs.  They carried
Exploration — what a body is, what scanning and mapping it recorded — alongside
Exobiology — what grows on it, what the commander has sampled, where.  The two
share a database because flora rows hang off planets, and that shared storage
had quietly become shared code as well, so that neither domain could be read,
changed or reasoned about without the other in view.

The database module is now three.  `core/bodies_db.py` owns what neither domain
owns alone: the connection, the schema and its migrations, the corrupt-file
quarantine, the generic upsert and status helpers, and the tables both sides
share — commanders, systems, journals, and `planet_signals`.  `core/explo_db.py`
keeps stars, planets, rings and non-bodies.  A new `core/exobio_db.py` takes
flora, sample status and waypoints.  The two domain modules are mixins that
`bodies_db` composes into a single class over a single connection: the split is
by concern, not by storage, and no migration is involved.

`planet_signals` stays in the shared module deliberately.  One `FSSBodySignals`
event carries biological, geological and human signals together, so the table
has one writer and two readers and belongs to neither side.  Trying to divide it
is where a tidy split would have turned ugly.

Ingestion divides the same way.  `core/body_ingest.py` holds the dispatcher and
the context both domains need — the current commander, the current system — and
routes each event to `core/explo_ingest.py` for scanning and mapping or to a new
`core/exobio_ingest.py` for sampling and footfall.  The field-reading helpers
they share moved to `core/journal_fields.py`, which imports nothing, so neither
domain module has to import the other or the dispatcher that imports them both.

Nothing about what is stored changed.  Replaying an identical event stream
through the old and new code produces databases that match row for row across
all sixteen tables, and view output that matches exactly.

### Fixed: the Exobiology window ignored the scan that fills a body in

A body reaches the Exobiology window through its biological signals, and
`FSSBodySignals` arrives with nothing but a name and a count.  Everything the
window estimates from — whether the body is landable, its gravity, atmosphere
and temperature — is written by the `Scan`, and `landable` gates the genus
prediction outright.  A body known only from its signals therefore shows no
predicted genera and no value at all.

`Scan` was in the Exploration window's repaint list but not the Exobiology
window's, so scanning such a body repainted one window and not the other.  The
Exobiology window kept showing the stub's empty estimate until some later
sampling event or a jump happened to repaint it.

In practice the two events are usually written together and both land before
the next repaint, which is why this survived: the common path is correct by
accident, and the stale window only appears when the two fall either side of a
poll — during an archive replay, or catching up after the app has been closed.
It was never a wrong number, only an absent one, and it always healed itself
eventually.  It is nonetheless the window showing less than it knows.

### New: the repaint lists are derived rather than remembered

The bug above was not a typo.  Two lists of journal events lived in the
component that dispatches repaints, several files away from the views whose
data they governed, and nothing anywhere connected one to the other.  Adding a
field to a view could not fail to update the list, because there was no link to
fail.

Each view module now declares its own `REPAINT_EVENTS` beside the code that
reads the data, and the component imports those declarations instead of keeping
its own copies.  `tests/test_repaint_events.py` then checks the declarations
against reality rather than restating them: for every event the ingestor
handles, it builds each view over a fresh database, ingests the event, and
builds the view again.  If the output changed, that event must be in that
window's list.  That is the invariant itself, checked mechanically.  Removing
`Scan` from the Exobiology list makes the test fail with the symptom named.

The test also fails when a new handler is added to either ingest module without
a scenario covering it, so the check cannot quietly stop covering the code it
was written for.

### Changed: fewer release artefacts

A release attached a detached signature beside every archive, which came to
twelve files for four downloads.  Only the checksum manifest is signed now.  It
lists every artefact by digest and is itself signed, so a single signature check
still authenticates the whole release — a signature beside each file asserted
nothing the signed manifest did not already assert transitively.  The checksum
job no longer re-uploads the archives it only needed to read, either.  Four
archives, a manifest and one signature replace the previous twelve.

---

## Released in 20260830

A maintenance release about failure that does not announce itself.  The
Exploration and Exobiology windows had been coming up empty on some installs
with nothing anywhere to say why, and tracing that turned up a handful of
places where a real fault rendered as an ordinary quiet session.  Two
integration errors and a build-tooling gap are fixed alongside.

### Fixed: a corrupt body database left Exploration and Exobiology empty forever

A damaged `explo.db` — SQLite reporting `database disk image is malformed` —
failed every read and every write, so both windows fell back to their
empty-state text and the journal-history import completed `0/168 journals` on
every launch.  Nothing recovered on its own: the same file was reopened next
time and failed the same way, and the only way out was deleting it by hand.

Every row in that database derives from the journal archive and nothing else,
which makes the file a cache rather than a record.  It is now treated as one.
A corruption error on open or on migration moves the file aside as
`explo.db.corrupt-<timestamp>` — renamed rather than deleted, because a corrupt
SQLite file is often still partly readable and keeping it costs nothing — and a
fresh database is rebuilt from the archive on the same run.

The check has to cover opening as well as migrating: `_open()` issues
`PRAGMA journal_mode=WAL`, and on a truncated or overwritten file that is where
SQLite refuses first.  Corruption is matched on the error text, because SQLite
raises the same `DatabaseError` class for an ordinary query error, which must
not trigger a rebuild.

### Fixed: a component that failed to load disappeared without trace

`--tui` and `--gui` detach stdout before components load, so the loader's
warning about a component that raised during `on_load` went to `/dev/null`.
The component was then simply absent: its events were never dispatched and
every window reading it showed its empty-state placeholder, which looks exactly
like a session in which nothing has happened yet.

Load failures are now recorded, written to the diagnostic log with a traceback,
echoed to the real stderr, and raised as a dashboard alert naming the
components affected.

### Fixed: the body-data windows reported every fault as "nothing scanned yet"

Exploration and Exobiology reduced a missing view to the same sentence
regardless of cause, so a component that never loaded, a database that could
not be opened and a genuinely unvisited system were indistinguishable on
screen.  All four windows — both front ends — now distinguish them, and a fault
reads as a fault:

    Body data unavailable: body database unavailable — DatabaseError: …

`components/explo_sync.py` no longer swallows ingest errors in a bare
`except: pass`; it counts them, logs the first, and reports the reason.  A
database that cannot be opened at all no longer takes the whole component down
with it — it stays loaded carrying the reason, which is more useful than
vanishing.

### Fixed: the journal monitor could die mid-session in silence

Two independent faults with the same symptom: a dashboard still on screen,
still refreshing hull, shields, fuel and credit balance from `Status.json`,
while every journal-driven window sat frozen.

The first was an unguarded timestamp parse in the component-dispatch path of
`handle_event`.  A single journal line whose timestamp `fromisoformat` could
not read aborted the preload loop, unwound through `monitor_journal` into
`run_monitor`, and killed the thread.  A bad timestamp is now traced and
treated as absent.

The second was `run_monitor`'s own error handling calling `sys.exit(1)`, which
in a daemon thread raises `SystemExit` in that thread and nowhere else.  Losing
the monitor now sets a flag on the shared state, writes the traceback to the
diagnostic log and the real stderr, and raises a persistent alert reading
`Journal monitor stopped — …. Restart EDLD.`  The exit is kept only on the main
thread, which is the terminal-mode path.

### Changed: alerts distinguish faults from events

The alerts deque is cleared on every context reset — `LoadGame`, `Docked`,
`FSDJump` — which during preload wiped anything raised at startup before it
could be seen.  Subsystem faults now live in a list of their own: they ignore
preload, they do not fade, and they clear only on an explicit Ctrl+L.

### Fixed: EDDN discarded the last scan of every system left

The game finishes writing a body scan for the system being left up to a few
seconds *after* the `FSDJump` line:

    20:33:52  FSDJump  Colonia    SystemAddress=3238296097059
    20:33:54  Scan     Ogmar B    SystemAddress=84180519395914

The scan is valid, it just arrives late.  Augmenting it from the tracked
location would have filed an Ogmar body under Colonia's coordinates, so
dropping it was the safe thing to do — but the data was recoverable all along,
because the system it belongs to is the one just left and its `StarPos` was
known a moment earlier.

The component now keeps one level of location history and augments a late event
from it.  A `SystemAddress` matching neither the current system nor the
previous one is still dropped.  This was not rare: a single evening's journal
carried fourteen such scans, all of them discarded.

### Fixed: Inara rejected every wealth snapshot

The `Statistics` handler sent `setCommanderCredits` carrying only
`commanderAssets`.  That field is not sufficient on its own — Inara answers
`400: No credits value provided.` and the wealth figure is lost with it.
`Statistics` carries no credit balance of its own, so the most recently
observed one is used, in practice the `LoadGame` from seconds earlier, which is
the balance the snapshot was taken against.  With no credits anchor yet seen
the wealth is cached and carried forward to the next push that has one, rather
than sent as an event that cannot succeed.

### Fixed: release signing steps never ran

`if: runner.os == 'Windows' && env.CERT != ''` sat next to a step-level `env`
block defining `CERT` from a secret.  A step's own `env` is not visible to that
step's `if`, and the `secrets` context is not available in a step `if` at all,
so the condition was always false and both the Windows signing and the macOS
signing-and-notarisation steps were skipped unconditionally — including on runs
where the certificates were configured.  The certificates are hoisted to
job-level `env`, which is visible to a step `if`, so skipping only when a
secret is genuinely absent now works as documented.

### New: build the release artefacts locally

`scripts/build_local.sh` runs what the release workflow runs, on your own
machine: the preflight on the checkout, `pyinstaller packaging/edld.spec`, both
smoke tests, the archive carrying the license texts, and the SHA-256 file.
Artefacts land in `out/` named exactly as the released ones are.

    scripts/build_local.sh                 # build, test, package
    scripts/build_local.sh --no-package    # build and test only
    scripts/build_local.sh --dir           # directory layout instead of onefile
    scripts/build_local.sh --sign          # sign, using SIGNING_KEY

It detects platform and architecture, falls back to `xvfb-run` when there is no
display, and warns when `packaging/edld.spec` or `packaging/build_common.py` is
git-ignored — the trap that bites only in CI, because the file is present
locally.  PyInstaller does not cross-compile, so a full set still needs three
machines.

Beyond convenience this is a diagnostic: if a local build passes and CI does
not, the difference is the runner rather than the tree.

---

## Released in 20260811

The headline change is that EDLD is cross-platform again, with a desktop
interface alongside the terminal one and prebuilt binaries for Linux, Windows
and macOS.  Because the project no longer runs only on Linux, it has been
renamed.

### Renamed: ED Linux Dash is now ED Live Dashboard

"Linux" in the name had become wrong.  The acronym, the GitHub repository, the
data directory at `~/.local/share/EDLD/` and every config key are unchanged,
so there is nothing to migrate — existing installs pick the new name up and
carry on with the same config, the same per-commander data and the same window
layout.

### New: desktop interface (`--gui`)

A PySide6 desktop window rendering the same dashboard as the terminal
interface.  It is built from the same layout model and the same components, so
the two show the same windows in the same positions with the same data;
Preferences → Display drives both.

All fourteen windows are present — Career, Session, Ship Health, Commander,
Crew/SLF, Alerts, Cargo, Missions, Navigation, Colonization, Exploration,
Exobiology, Assets and Engineering — along with the preferences dialog, the
home-location and target-market search pickers, the update notice and the
session-management controls.  Columns are draggable splitters, initially sized
from the layout model's own proportions.  Window controls are the platform's
own: minimize, maximize, snap, tiling and the close button all behave as the
desktop expects, on all three operating systems.

All eight themes render in both front ends, custom themes included; the
palettes moved to `core/palette.py` so a theme added once appears in both.

The terminal dashboard remains the default.  Nothing about it changed.

### New: `--tui`, `--gui` and `--terminal`

The three interfaces now have flags of their own.  `--mode textual|terminal|gui`
still works and means the same thing; passing both a flag and a conflicting
`--mode` is an error rather than a silent resolution.  `UI.Mode` in
`config.toml` accepts `gui` as well.

Two diagnostic flags are new:

- `--version` prints the version and exits before touching config, journals or
  components, so it answers on a machine that has never run Elite Dangerous.
- `--selftest` imports both front ends and reports on each.  A packaged build
  can start cleanly and still be missing a lazily-imported module that only
  fails when the dashboard is drawn; this turns that into something the
  release workflow can catch on every platform.

### New: cross-platform binaries

The release workflow builds single-file binaries for Linux, Windows and macOS
alongside the source tarball, with optional code signing and macOS notarisation
that skip cleanly when the secrets are absent.  Windows and macOS users no
longer need a Python install.

Pushing a version tag now publishes the release itself: notes are taken from
this changelog, artefacts and checksums are attached, and a version suffix such
as `-rc1` marks it a prerelease.  A manual dry run builds everything without
publishing.

Every artefact is smoke-tested before publication.  This is not ceremony — a
binary that cannot load its own components starts perfectly and shows an empty
dashboard, which is indistinguishable from a working build until you notice no
data ever arrives.

### Fixed: HTTPS failed in every packaged build

A frozen binary carries its own OpenSSL, compiled with the *build* machine's
certificate paths baked in.  Those paths do not exist on most target machines,
so certificate verification failed for everything and every network feature
stopped working at once — CAPI returned no profile, which is why the Commander
window lost its squadron line and its ranks, and EDDN, EDSM, EDAstro, Inara and
Spansh all went quiet.

Nothing crashed, which is what made it hard to spot: each failure was a single
unremarkable warning line and none of them said "none of this is going to
work".

Binaries now ship a CA bundle and point OpenSSL at it before anything opens a
connection, leaving a deliberately-set `SSL_CERT_FILE` alone.  Startup records
one line saying where verification will look, so the next report of "uploads
stopped" is answered outright.

### Fixed: components did not load in a packaged build

`core/plugin_loader.py` discovers components by globbing `components/*.py` and
loads each by file path, which gives every component its own module namespace
and a sandboxed `open()`.  In a one-file build the sources live in the compiled
archive rather than on disk, so the glob matched nothing and the dashboard came
up with every window permanently empty.

The component sources now ship as bundled data as well as compiled code, and
the loader looks under the extraction directory when frozen.  The loading
mechanism, including the sandbox, is unchanged.

### Fixed: the terminal dashboard would not start in a packaged build

`textual.widgets` resolves its widgets lazily through a module-level
`__getattr__` that imports by a name built at runtime.  Static analysis cannot
see through that, so the build bundled only the widgets something imported
directly and dropped the rest; `--tui` then died at startup with
`No module named 'textual.widgets._tab_pane'`.  All of Textual is now collected
explicitly.

### Fixed: a dashboard that failed to start said nothing

`--tui` and `--gui` route stdout and stderr to `/dev/null` before components
load, so terminal noise cannot corrupt the display.  Correct, but it also meant
an exception during dashboard startup vanished: the process exited non-zero
with no message anywhere, including the diagnostic log.

Both launch paths now record a failure in the diagnostic log and on the real
stderr, and `EDLD_KEEP_STDERR=1` leaves both streams attached for cases the log
cannot reach.

On Windows a startup crash was worse still: the windowed build rendered the
traceback in a modal dialog and waited for a click, so a crash presented as a
hang.  That dialog is disabled.

### Fixed: missing psutil stopped EDLD from starting

`core/journal.py` imported psutil at module scope, although the only use is one
fallback process-name scan already wrapped in `try`/`except`.  Since psutil is
documented as a distro-package install, a source install legitimately might not
have it — and then EDLD would not start at all.  The import is now guarded in
both `core/journal.py` and the session-management component, which reports the
reason instead of disappearing.  Binaries bundle psutil, so nothing is lost
there.

### Fixed: bracketed text was dropped from display strings

The dashboard blocks build their display strings with console markup, and the
desktop front end translates that markup into rich text.  Any bracketed token
that named no known tag was discarded — silently eating squadron tags rendering
as `[SOL]` and faction names of the form `[XYZ] Corporation`.  Unrecognized
bracketed tokens are now passed through as literal text.

### Changed: Crew / SLF header

A fighter's model and its variant are one designation — `GU-97 (Gelid G)` — and
they now appear together, on the right of the header row, in both front ends.
Previously the model sat on the header row and the variant was parked at the
end of the combat-rank line, so neither line read as a complete answer to what
the crew was flying.  The combat-rank line now shows only the rank.

### Licensing

The desktop interface adds Qt, so the project now carries an LGPL v3 obligation
alongside its own MIT license.  `docs/LICENSING.md` sets out how each condition
of LGPLv3 section 4 is met, `THIRD-PARTY-NOTICES.md` lists every dependency,
and the GPL and LGPL texts ship in `licenses/` inside every binary and every
release archive.  `docs/BUILDING.md` covers building from source and relinking
against your own Qt.

Qt is never statically linked and UPX stays disabled; both matter for the above
and both are enforced in `packaging/`.

The disclaimers and trademark notice have moved out of `LICENSE` and into the
README, so the file is now the MIT text alone and GitHub detects the license
correctly again.

### Support links

The desktop window carries a "Support EDLD Development" strip along the bottom
with Patreon, Ko-fi and PayPal icons, and the same links appear in Help →
About.  The destinations are read from `.github/FUNDING.yml` at runtime rather
than hard-coded, so there is one place to change them.  The strip can be hidden
from the View menu.

---

## Released in 20260809

### Session Summary: New window
Current-session activity has moved out of the Career block's Summary tab
into a Panel-classed window of its own.  Sharing one tab meant the session
view and the career view were each squeezed into half the height; both now
get a full window.

The new window also shows considerably more.  Where the Career tab inlined
each activity component's condensed summary rows, the Session window
renders their full detail: notable bodies and habitable zones from
Exploration, the in-progress scan with clonal distance from Exobiology,
per-commodity profit from Trade, limpet efficiency and per-commodity yield
from Mining, and per-system merits from PowerPlay.  Ctrl+R resets it as
before, and the window now repaints immediately on reset rather than
waiting for the next journal event.

### Career: Summary tab rebuilt
The Summary tab showed three wealth rows and little else — not much of a
career summary.  It now pulls the headline figures from every other tab
into one place: wealth and career scale, combat, exploration, exobiology,
mining, trade, missions, on-foot, PowerPlay, fleet carrier, and the top
earning and spending categories from the lifetime ledger.

Both windows are built from one shared model
(`core/summary_model.py`), which emits the same sections in the same order
for both scopes.  They are meant to show the same things — one scoped to
the current session, the other to the whole career — so they are generated
from a single source rather than two renderers that would drift apart as
either side is maintained.

Two smaller reporting errors surfaced while building it.  Zero-valued
entries no longer occupy a row rendering as an em dash.  And ship NPC crew
wages from Statistics are now labeled distinctly from the fleet carrier's
own crew upkeep, which appears separately in the spending ledger under a
near-identical name.

### PowerPlay: merits are now scoped to the current pledge
The lifetime scan accumulated merits across every allegiance the commander
had ever held.  A commander who has swapped powers a few times saw a merit
total belonging to nobody in particular — merits earned for a power they
had long since left, summed together with the current one.  Those merits
bought standing with a power that no longer counts them; carrying them
forward tells you nothing about where you stand now.

Every PowerPlay counter — merit total, merits by activity, and merits by
system — is now cleared at each pledge boundary, so what the Career block
reports belongs to the current allegiance alone.  The intended behavior
was described in a comment on the old code but only partly implemented:
`PowerplayLeave` cleared the system tally and total while leaving the
by-activity breakdown intact, and `PowerplayDefect` — the very case that
matters most — was matched but then did nothing at all.

Boundaries are now taken from `PowerplayJoin`, `PowerplayDefect` and
`PowerplayLeave`, and additionally from any observed change of power on a
`Powerplay` login snapshot or a `PowerplayMerits` grant, which recovers the
case where the pledge event itself falls outside the scanned journal range.
Where no Join event is available, `Powerplay.TimePledged` is used to date
the pledge.

The Career block's PowerPlay tab and the Summary tab now both show the
power pledged to and how long ago, merits earned this cycle (the server's
figure, which resets weekly), and merits earned since the pledge began —
labeled separately, because they count different things.

### Ship Health: New window
A new Panel-classed window for neutron hoppers, who need to know before
each leg whether anything wants repairing.  Hull sits in the first row and
shields in the second, then a rule, then every fitted module sorted by
power priority and — within each priority group — by health ascending, so
whatever most needs an AFM unit pointed at it floats to the top of its
group and cannot hide in the middle of a thirty-row list.  The Modules
header carries a count of anything below full health.

Per-module condition is tracked by a new `ship_health` component.  Nothing
else in EDLD carried it: `ModulesInfo.json` has `Priority` but no `Health`
at all, and the Assets component parses `Loadout` for value and engineering
rather than condition.  `Loadout` is the only source carrying both fields
together, so it provides the baseline and `AfmuRepairs`, `Repair`,
`RepairAll`, `RebootRepair` and `HullDamage` are applied incrementally on
top.  The component seeds itself from the most recent `Loadout` on disk at
startup, so the window has content before the first one of the session
fires.

Power priority is displayed 1-based to match the in-game power distribution
panel; the journal reports it 0-based.  Paint jobs, decals, nameplates,
ship kits, engine and weapon colors and voice packs are filtered out — all
report priority 1 and full health forever, and would otherwise pad the
first priority group with a dozen rows that can never need repair.

### Display
Both new windows are Panel class, so either can be assigned to any Panel
position from Preferences > Display.  The position layout itself is
unchanged — the left and right columns hold three Panel windows each, which
is what fits on screen at a readable height.  There are now eleven Panel
windows for seven positions, so placing Session or Ship Health means
choosing what it replaces, as it already did for the other windows.

---

## Released in 20260614

### Session Management: New
EDLD can now automatically quit Elite Dangerous when a condition you
configure is met — an optional safeguard that is off by default.  It is
hard-gated to Solo mode and will never act in Open or Private Group:
force-quitting in a shared mode is combat-logging under Frontier's rules,
so the gate is enforced at the moment of termination and even a manual
activation is refused outside Solo.

Triggers cover a destroyed ship-launched fighter, low hull, and low
main-tank fuel — a percentage threshold, optionally combined with
estimated burn-time remaining, and suppressed while in supercruise and
for a short grace period after exiting it.  A separate idle trigger quits
after a configurable number of minutes without an NPC kill while dropped
in a Resource Extraction Site of any tier; the RES requirement keeps it
from firing during ordinary idle time, since AFK kill-farming happens
nowhere else.

Termination runs locally by default, or on another machine over SSH for a
remote monitoring setup.  Press Ctrl+K to arm or disarm it at runtime —
the header shows ✕ when armed and □ when idle.  Settings live in a new
`[SessionMgmt]` section: a master `Enabled` switch plus per-trigger keys,
all scopable per profile like any other setting.  A new Session Management
guide and a configuration-reference section document every key.

### Configuration
Configuration now resolves through a single profile → global → default
path for every section.  The older profile-only lookup that some advanced
keys relied on has been retired, so any setting — including the new
Session Management keys — can be defined globally and overridden per
profile in the usual way.

---

## Released in 20260613

### GTK4 UI Discontinued
The GTK4 graphical interface has been removed.  EDLD now ships a single
interface — the Textual TUI dashboard — with a plain scrolling terminal
mode (`--mode terminal`) still available.  `--mode textual` is the default,
and any existing config carrying `Mode = "gtk4"` is treated as `textual`
automatically.  All GTK4 code, bundled fonts, theme stylesheets, and the
PyGObject / GTK4 dependencies are gone; `requirements.txt`, `install.sh`,
and the documentation no longer reference them.

### Dashboard Layout
The default arrangement is now Career / Cargo / Missions on the left,
Commander / Crew / Alerts / Exploration in the center, and Navigation /
Colonization / Exobiology on the right.  Every interchangeable window is a
single Panel size class — the former Tall class is gone — so any window can
occupy any non-fixed position.  Commander, Crew, and Alerts remain fixed:
Commander spans one Panel and Crew + Alerts together span one Panel, so the
rows line up across all three columns.

### Cargo
The manifest's quantity and credit columns are fixed-width, so the `|`
separator lands in the same column on every row.  The station · system
label in the title bar now uses a middle dot instead of a pipe so it no
longer collides with the body columns.

### cAPI OAuth
Frontier cAPI authentication now uses a fixed-port loopback redirect
(`http://127.0.0.1:28473/callback`, per RFC 8252) with CSRF state
validation, replacing the previous hosted callback page.

### Inara
Community-goal contributions are now submitted to Inara — the bare
`CommunityGoal` journal event is handled and the event field names were
corrected — so goal progress is reflected on your Inara profile.

---

## Released in 20260531

### Exploration Window: New
A dedicated Exploration block — selectable in any layout position and on
by default — summarizes every body the commander has scanned in the
current system.  For each body it shows the current scan value and the
full mapping value (the credits still on the table from a DSS map plus
the efficiency bonus), alongside markers for high-value bodies (`★`),
terraformable worlds (`T`), biological signal counts (`◆N`), mapped
status (`✓`), first discovery (`FD`), and first footfall (`FF`).

First discovery and first mapped come straight from the journal's
`WasDiscovered` / `WasMapped` flags, so they are authoritative; first
footfall is inferred from an undiscovered, landable body.  The header
tallies bodies scanned, the worth-mapping count, bodies with biology,
and how many are still undiscovered or awaiting a first footfall, plus
the running value-now / value-max for the system.  Available in both
GTK4 and the TUI.

### Exobiology Window: New
A dedicated Exobiology block tracks biological signals and sampling
progress per body and — the headline feature — predicts what is likely
to be present *before* a surface scan, so a commander can judge whether
a body is worth landing on.

- **Pre-landing prediction.** From a body's atmosphere, planet class,
  gravity, surface temperature, pressure, and volcanism, the block lists
  the genera that can occur and an estimated credit range for the signal
  count, with a `✦ first footfall ×9` flag on untouched bodies.  Species
  that need a location condition the dashboard cannot verify (region,
  nebula proximity, a specific star, an atmosphere component) are
  surfaced but marked *conditional*.
- **Post-DSS narrowing.** Once a surface scan reveals the genera, those
  become authoritative and the estimate narrows to them.
- **Sampling progress.** Each logged or in-progress species shows its
  stage (`1/3` → `✓`), value, and the genus clonal-distance requirement.

### On-Foot Clonal-Distance Aid
While on foot, the Exobiology block focuses the body you are standing on
(floated to the top and marked `▸`) and, for each species you are part
way through sampling, shows a live aid: a compass arrow toward your
nearest previous sample, the distance to it, the clonal-distance
requirement, and whether you have moved far enough yet (`clear ✓` /
`too close — move away`).  Sample positions are recorded from live
surface coordinates as you scan, and distances are computed as
great-circle arcs on the body's actual radius.  Live position is read
from `Status.json` on a throttled refresh while on foot.

### Species Prediction Engine
Prediction is driven by a species-level condition catalog
(`core/exobio_rules.py`, 115 species) written from first principles
against the game's body data, paired with a matcher
(`core/exobio_predict.py`) that tests each species' tolerated
atmospheres, body classes, gravity, temperature, pressure, and volcanism
against a body, plus a verified per-species value table.  Body pressure
is converted from pascals to atmospheres for the comparison, and any
property a body has not yet exposed never excludes a candidate.

### Configurable Window Layout
A shared, UI-agnostic layout model (`core/layout_model.py`) now defines
which blocks appear and where, across three columns, for both UIs from a
single source.  A new **Display** tab in Preferences (GTK4 and TUI) lets
you assign a block to each position — class-filtered so panel, tall, and
compact slots only offer blocks that fit — with the choice persisted per
commander.  The default layout now leads with Exploration and Exobiology;
Assets and Engineering remain fully available and can be re-enabled from
the Display tab.

### Shared Body Data Layer
Both windows read from a shared SQLite store of systems, bodies, signals,
and flora, fed from the commander's journal history and kept current
during play, with per-commander sampling status and recorded sample
waypoints.

---

## Released in 20260515

### Reports Feature: Removed
Reports menu, viewer, and registry have been removed entirely across all
UIs.  Nothing in the codebase invoked the report flow at runtime and the
feature wasn't in use — deleting it sheds ~1,700 lines and simplifies
the menu surface.  Removed: `core/reports.py`, `gui/reports_viewer.py`,
`tui/reports.py`, the Reports menu entry in the GTK4 menubar, the
`r → Reports` keybinding in the TUI, and `docs/REPORTS.md`.

### Career Block: Financial Ledger Rewrite
The Career block now carries a proper journal-derived earnings and
spending ledger.  In-game Statistics fields like `Trading.Goods_Sold`,
`Trading.Data_Sold`, and `Trading.Assets_Sold` sit at zero for many
commanders even after hundreds of tons sold, so journal events are
now the authoritative source for trade activity and credit flows.

The new ledger covers 27 credit-moving event types — `Bounty`,
`RedeemVoucher` (typed: bounty / combat bond / settlement / scannable /
trade), `FactionKillBond`, `MissionCompleted` (rewards and donations),
`MarketSell` (revenue + profit), `MarketBuy`, `MultiSellExplorationData`,
`SellOrganicData`, `SearchAndRescue`, `SellMicroResources`,
`CommunityGoalReward`, `ShipyardBuy/Sell/Transfer`, `ModuleBuy/Sell/
BuyAndStore/SellRemote`, `BuyAmmo/RefuelAll/Repair/RepairAll/RestockVehicle/
BuyDrones`, `BuySuit/BuyWeapon`, `PayBounties/PayFines/PayLegacyFines`,
`Resurrect`, `Donate`, `CarrierBuy`, `NpcCrewPaidWage`,
`CarrierTradeOrder`, `CarrierDepositFuel`, `CarrierBankTransfer`,
`CarrierFinance`, and `LoadGame.Credits`.

Tab structure (both GTK4 and TUI):
- **Summary**: live wealth breakdown — Net worth, Liquid credits,
  Carrier bank — sourced from `state.assets_balance`,
  `state.assets_carrier.balance`, and computed from ship/module values
  with `Statistics.Bank_Account.Current_Wealth` as a floor.
- **Combat**: kills, bounties, bonds, plus a Voucher status section
  showing issued vs redeemed and the unredeemed pending balance.
- **Explore**: journal-derived FSS and DSS counts, first-discovery
  counts, notable body counters (ELW, water world, ammonia, neutron,
  black hole, terraformable).
- **Exobio**: per-genus credits breakdown alongside Statistics totals.
- **Mining**: tonnage refined, profit, per-tonne yield.
- **Trade**: journal-derived `tonnes sold`, gross revenue, net profit,
  largest transaction, profit per ton — no longer trusts the broken
  `Statistics.Trading.Goods_Sold` field.
- **Credits**: lifetime earnings (every income category with %),
  lifetime spending (every spending category with %), carrier-bank
  flow (current balance + reserve + available + lifetime deposits/
  withdrawals), and voucher reconciliation.
- **Carrier**: identity, capacity, fuel, jump range, full bank section,
  lifetime travel, and services rendered.
- **PPlay**: merits by activity attribution and by-system top 20.

### Live State for Wealth Display
Liquid credits and Net worth now read from `state.assets_balance` and
the live state pieces maintained by the Assets plugin (CAPI snapshots +
`LoadGame` + `Commander` + `CarrierFinance` events).  The previous
implementation used `LoadGame.Credits` from the journal scan, which can
be stale by many millions when the most recent journal is hours old.
Net worth is now `max(Statistics.Bank_Account.Current_Wealth,
liquid + ships + modules + carrier_bank + at-risk_holdings)` — the
Statistics figure is the floor, not the ceiling, so credits earned
since the last `Statistics` event aren't hidden.

### Inara Uploader: Default-Enabled + Diagnostic Logging
The Inara plugin's `PLUGIN_DEFAULT_ENABLED` was `False`, which meant
that even with `[Inara] Enabled = true` in `config.toml` the plugin
loader's `plugin_states.json` gate kept it from instantiating unless
the user had also toggled it on in the Installed Plugins dialog.
Switched to `True` matching the other integration plugins (EDDN, EDSM,
EDAstro) — the `cfg["Enabled"]` check inside `on_load` is still the
final gate, so setting `Enabled = false` in config continues to
suppress uploads.

All 12 `print()` calls in `components/inara.py` migrated to
`debug.info()` / `debug.log()`.  Bare `print()` in GTK4 mode goes to
`/dev/null` after the fork-early restructure, which silently hid every
Inara error — including the API-key-rejected case that previously
looked like "nothing's happening at all".  Added sender-thread
lifecycle logging (entry banner with queue file path, per-minute
heartbeat with push count + batch size, per-batch POST log with event
count + commander, per-batch acceptance log with HTTP status and
`header_status`).

### EDSM Routing: User-Agent Header
The EDSM-based FSD router and carrier id64 resolver were returning
`HTTP 403 Forbidden` because the helper sent no `User-Agent` header.
EDSM blocks the default `Python-urllib/X.Y` UA.  Helper now sends
`User-Agent: EDLD/1.0 (+routing helper)`, matching the pattern used by
the rest of the codebase (EDDN, EDAstro, EDSM uploader).

### Carrier Routing: Marked UNFINISHED  ⚠ disabled
The Spansh fleet-carrier API integration was reverse-engineered from
sample JSON responses but result-endpoint discovery remains unresolved.
POSTs to `/api/fleetcarrier/route` return `HTTP 202` but the returned
job UUID doesn't surface at any documented results path.  Switched the
primary POST endpoint to `/api/fleetcarrier/search` and expanded the
polling candidate list to include both
hyphenated (`/api/fleet-carrier/results/<id>`) and no-hyphen variants,
but live testing still failed.  The carrier tab now displays an
UNFINISHED banner, all inputs and the plot button are disabled, and
the tab label is suffixed with `⚠` in both GTK4 and TUI.  FSD and
Neutron routing remain fully functional.

### Mission Stack: Renamed for Clarity
"Mission Stack" → "Massacre Mission Stack" everywhere — the block only
tracks massacre missions and the old name was misleading commanders
who expected courier / passenger / data deliveries to appear there.
GTK4 `gui/blocks/missions.py`, TUI `tui/blocks/missions.py`, GUI app
plugin registry, and Career block cross-references all updated.

### Journal History: Comprehensive Money-Flow Tracking
`components/journal_history.py` now publishes a `finance` section in
its results with `in` and `out` dicts (sorted by amount, descending),
a `market_sell` trio (count / revenue / profit), `vouchers` issued vs
redeemed, and `liquid_credits` from the latest `LoadGame`.  The
`carrier` section gained `bank_balance`, `bank_reserve`,
`bank_available`, `bank_deposits`, and `bank_withdrawals` from
`CarrierFinance` and `CarrierBankTransfer` events.  Frontier ships
`MissionAccepted.Donation` and `MissionCompleted.Donation` as JSON
strings — the new accumulators coerce safely with `_fin_in` / `_fin_out`
helpers.

### Spansh Routing: FSD + Neutron Confirmed Working
The Spansh route API behavior was reverse-engineered from real
session responses.  `HTTP 202` from the route POST means accepted, not
failed (the previous code treated it as an error).  Neutron routing
correctly distinguishes total waypoints (`total_jumps` for galaxy-map
plotting) from actual jumps (sum of per-waypoint `jumps` fields) —
validated end-to-end on a 129-waypoint / 165-jump Skogulumari → Colonia
plot.  The FSD tab now uses the EDSM system database for genuine
jump-by-jump routing (Spansh's `/api/route` is fundamentally a neutron
router and never made sense for vanilla-FSD plotting).

### Plugin Loader: Storage Layout Flattened
Per-plugin data moved from `<cmdr>/plugins/<X>/data.json` to
`<cmdr>/data/<X>.json` with sidecar files at `<cmdr>/data/<X>.<purpose>.{json,jsonl}`.
Cleaner layout, single directory per commander, simpler debugging.  A
one-shot migration runs at startup and moves any legacy files
automatically.

### Debug Log: File-Based Diagnostic Channel
New `core/debug.py` module providing `debug.info()` / `debug.log()`
sinks that write to `<data_dir>/logs/error[_<profile>]_<YYYYMMDD>.log`.
Necessary because GTK4 mode forks early and dups `stdout` / `stderr`
to `/dev/null` on the child, which silently discarded every `print()`.
Plugins migrated incrementally — Inara is fully migrated; others are
following.

### Session Stats Block: Removed
The standalone Session Stats block in both UIs has been deleted, its
content folded into the Career block's Summary tab.  Activity rows
from registered session providers now appear under a "Current session"
section in the Summary tab.  Reset is still on `Ctrl+R` (TUI) or the
↺ button (GTK4) — both call `session_stats.on_new_session(0)`.

### TUI/GTK4 Parity Pass
TUI Career block fully rewritten to mirror the GTK4 9-tab structure
with the financial ledger, voucher reconciliation, and live-state
wealth display.  TUI Missions block renamed to `MASSACRE MISSION
STACK`.  TUI app docstring refreshed.  Default block layout sync'd
(no more `session_stats` or `session_mgmt` entries).

---

## Released in 20260506

Fixes for CAPI and some initial math for total assets calculation.

---

## Released in 20260429

Initial fork from the previous indevlin/EDMD (project has been abandoned)

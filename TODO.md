# EDLD TODO

Last updated: 20261228

Open items first. When something is done it moves to **Fixed** with the
release it shipped in (Unreleased until grel names one), and its CHANGELOG
entry carries the detail.

---

## Planned features

_None open._

## Bugs to fix

_None open._

## Questions

- **Do failed missions take one of the 20 mission slots?** The header's
  Missions total counts active missions only until this is known. The game
  writes no event when it clears a failed mission; it is only missing from the
  next login's `Missions` snapshot, so the failed count can stay up until then.
  If failed missions do take a slot, accepting a mission while active plus
  failed is already 20 proves enough failed ones were cleared, and the count can
  drop then. To settle it: hold a failed mission, fill active missions to 20
  less the failed count, and try to accept one more. Refused: they count (add
  them to the total and use the acceptance rule). Accepted: they do not (the
  total stays active only).

## Watch

Not EDLD's to fix; noted so they are not chased again.

- **Kills the game does not log.** At an anarchy settlement only kills with a
  bounty write a `Bounty`; the rest write nothing, so on-foot massacre counts
  there are a floor (shown with a +). Legal assassinations often write neither
  a bounty nor a murder; only the redirect says the target is dead.
- **First footfall.** The game pays none in a populated system or on a body
  mapped before it was discovered, whatever `WasFootfalled` says; EDLD now
  leaves those out. Any other false positive is the game's.
- **EDSM 402 "Item unknown"** for the Copperhead (`mediumsmuggler01`) and the
  update's modules until EDSM adds them.
- **TLS handshake failures from internet addresses** in the server log are
  scanners probing the forwarded port; the server refuses them.

---

## Fixed

### Released in 20261213

- [x] Additional console themes, inspired by Firefly / Serenity, Tron (1982),
  Tron: Legacy, Tron: Ares, Terminator and a sealed helmet's view: DRIFTER,
  VECTOR, CIRCUIT, PULSE, HUNTER and VISOR, each with its theme, on the
  desktop, the terminal (themes) and EDAM.
- [x] `render glyph failed err=84 face=… glyph=2522`: fonts with SVG glyphs
  are hidden from Qt.
- [x] TUI crash on entering settings (Options): a saved Overlay Shows value
  not in its list.
- [x] On-foot mission criteria: assassinations name and count their target;
  item, contact, hack and sabotage missions say what to do; kill counts at
  anarchy settlements marked as a floor.
- [x] Faction recording for kills: bond kills carry the victim's faction;
  bounties valued at their total across paying factions.
- [x] Mode switching: on-foot Combat no longer always reports a conflict zone.
- [x] On foot: a parking pin for the ship where it landed, beside the SRV's.
- [x] First footfall false positives in populated systems and on hand-placed
  bodies.
- [x] Engineering rolls counted at engineer rank 5 (from ED Engineering Live's
  check of the same journals).
- [x] Window resizing itself every couple of seconds: section minimums
  larger than the tile, rows squeezed on each refresh, header figures
  changing width.
- [x] Credits behind the game's (109.3M shown, 112.7M in game): an older
  LoadGame replayed over Status.json's balance.
- [x] Options › Interface: console, theme and alerts as heading rows,
  Appearance folded in and removed, vibe tags and ordering in the pickers,
  Manual alignment note rewritten.
- [x] Survey page fields squeezed thin: component pages scroll.
- [x] EDAM paired to one commander profile refused by another's server
  (`SSLV3_ALERT_CERTIFICATE_UNKNOWN` in `error_EDP2_20261213.log`): EDAM
  keeps a pairing per profile; EDLD unchanged.
- [x] Theme and console applied without a restart, in the desktop window and
  Options; the terminal's theme likewise.
- [x] Squad Goals faction filter: answered. It matches the paying faction
  (bounty value), the awarding faction (bond value), either (kills) or the
  giving faction (missions), as the leader's form says; nothing filters by
  the victim's faction.
- [x] From the logs: CAPI fleet sent as a list (`'list' object has no
  attribute 'items'` / `'keys'`); overlay deposits `InterfaceError: bad
  parameter or other API misuse`; clipboard `xclip: TimeoutExpired`.

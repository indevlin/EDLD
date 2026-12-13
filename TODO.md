# EDLD TODO

Last updated: 20261213

Open items first. When something is done it moves to **Fixed** with the
release it shipped in (Unreleased until grel names one), and its CHANGELOG
entry carries the detail.

---

## Planned features

_None open._

## Bugs to fix

- [ ] **EDAM paired to one commander profile is refused by another's server.**
  `error_EDP2_20261213.log`: the phone's handshakes fail with
  `SSLV3_ALERT_CERTIFICATE_UNKNOWN` while EDLD runs as EDP2. Each profile
  keeps its own server identity (`server/EDP1`, `server/EDP2`), so a device
  paired with one does not trust the other. Decide: one server identity per
  install, or EDAM keeping a pairing per profile.

## Questions

- [ ] **Squad Goals faction filter: paying or victim faction?** EDCMDR
  (`lib/SquadJournal.php`, docs/PROTOCOL.md) tags `kills` and
  `bounty_value` by the faction that *pays* the bounty (and `bond_value` by
  the awarding faction), as redemption works. An event filtered to "Broke Gear
  Gang" therefore counts bounties paid by them, not kills of their members.
  If "against that faction" means the victim's faction, the server needs a
  victim-faction tag on kill rows (and, for bounty value, the victim carried
  through to redemption).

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

### Unreleased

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
- [x] From the logs: CAPI fleet sent as a list (`'list' object has no
  attribute 'items'` / `'keys'`); overlay deposits `InterfaceError: bad
  parameter or other API misuse`; clipboard `xclip: TimeoutExpired`.

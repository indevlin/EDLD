# Automation — auto honk, the next route stop, and the Helm panel

EDLD can press a few of the game's keys for you: the discovery scanner on
arriving somewhere new, the galaxy map's route to the next stop after a
supercharge, and the buttons on the Helm panel — on the desktop, in the
terminal and on EDAM. All of it is off until you turn it on, under
**Options → Automation**.

It presses keys the way a keyboard does, and mouse buttons the way a mouse
does, through your own bindings, and only while the game's window has the
focus. A key meant for the game never lands in
another program: if the game is not in front, nothing is pressed, and EDLD says
why.

<div align="center">
<img src="../images/options/gui-automation.png" alt="Options → Automation, desktop window" width="640"/>
<br><em>Options → Automation, desktop window</em>
</div>

<details>
<summary>The same in the terminal window</summary>
<p align="center"><img src="../images/options/tui-automation.png" alt="Options → Automation, terminal window" width="760"/></p>
</details>

## Setting up

### Bindings

EDLD reads the bindings you use from the game's own files, in
`Options/Bindings` under the game's local application data. On Windows that is
found by itself. Under Proton it is found beside your journals, when the
journal folder is the game's own Saved Games folder inside the prefix. If it is
not found, set **Bindings folder** to it, for example:

```
~/.local/share/Steam/steamapps/compatdata/359320/pfx/drive_c/users/steamuser/AppData/Local/Frontier Developments/Elite Dangerous/Options/Bindings
```

Keyboard keys and mouse buttons 1 to 5 can be pressed; where an action has
both, the key is used. A mouse button is pressed only while the pointer is
over the game's window as well, because a click goes to the window under the
pointer, not to the one in front. An action bound only to a controller or a
joystick cannot be pressed: the game names the particular device, and nothing
EDLD could make would pass for it. Such an action needs a key or a mouse
button in one of its two columns on the game's Controls page — usually the
empty one; where both are taken, as for a trigger on the pad and on the mouse,
the mouse one already works.

The game's own presets (Keyboard and Mouse, a stock controller) are not
stored there: save a custom copy under Options → Controls in the game, and
EDLD reads that.

**Check bindings** reports the folder read and whether keys can be pressed at
all, then every binding each automation presses — auto honk's trigger, and
Cycle Next Fire Group when you named a fire group; each step of the galaxy-map
sequence; the Helm panel's controls — with what it is bound to and, for one EDLD
cannot press, what to change:

```
Auto honk
  ✓ Secondary Fire: Mouse 2 — pressed only while the pointer is over the game
  ✗ Cycle Next Fire Group is bound only to controller X+RB — give it a key or
    mouse button in its empty column in the game's Controls
```

### Pressing keys on Linux

EDLD makes a virtual keyboard with the kernel's uinput, which the game reads
under Proton on X11 or Wayland like any keyboard, and — the first time a
mouse button is needed — a virtual mouse the same way, which never moves the
pointer. Your user needs write access
to `/dev/uinput`, once:

```sh
sudo tee /etc/udev/rules.d/60-edld-uinput.rules <<'EOF'
KERNEL=="uinput", GROUP="input", MODE="0660", OPTIONS+="static_node=uinput"
EOF
sudo usermod -aG input "$USER"
sudo udevadm control --reload-rules && sudo udevadm trigger
```

Log out and back in for the group to take effect. Some distributions load
uinput only on demand; `echo uinput | sudo tee /etc/modules-load.d/uinput.conf`
loads it at boot.

To know which window has the focus, EDLD asks the X server through `xdotool`
or `xprop`, and for a mouse button where the pointer is, through `xdotool`. A
pure Wayland desktop cannot be asked; there, **Assume the game has the focus**
lets automation run, and it is then up to you to keep the game in front, and
the pointer over it.

### Pressing keys on Windows

Nothing to set up: EDLD sends hardware scan codes, which the game reads where
it ignores ordinary key messages, and mouse buttons as mouse input. If the game runs as administrator, EDLD must
too, or Windows drops the keys.

Typing — a system name into the galaxy map's search — assumes a US keyboard
layout, the one the game's key names describe.

## Auto honk

**Honk on arrival** holds the discovery scanner's trigger after a jump into a
system you have never honked or mapped, by your own journals. It waits until
the ship is in supercruise with no panel open, selects the scanner's fire
group if you named one, holds the trigger for six and a half seconds, and
puts the fire group back. Selecting a fire group needs Cycle Next Fire Group
on a key or mouse button; with the scanner in the group you fly in, set its
fire group to 0 and that binding is never used.

It does nothing in a fight, while the drive is charging, with a panel or map
open, or once you have honked yourself; it gives up a minute after arriving.

| Setting | |
|---|---|
| Discovery scanner trigger | Primary or secondary fire |
| Its fire group | 1–8 as the game numbers them; 0 uses the group selected |

## The next stop after a supercharge

On a route EDLD plotted with stops several jumps apart — a neutron route —
**Plot to the next stop after a supercharge** opens the galaxy map after you
supercharge at a neutron star or white dwarf, types the next stop, plots to
it, closes the map, and checks that the game's route now ends there. If it
does not, it closes the map and says so.

The galaxy map is driven by a short script, because its layout has changed
between game versions. Blank uses the built-in one:

```
GalaxyMapOpen; focus 6; wait 1.5; UI_Up; UI_Select; wait 0.5; type;
Key_Enter; wait 2.5; UI_Right; UI_Select*1.5; route 8; GalaxyMapOpen
```

| Step | Does |
|---|---|
| `GalaxyMapOpen`, `UI_Select`, … | presses that binding |
| `UI_Select*1.5` | holds it for 1.5 s |
| `Key_Enter` | presses that key itself, bound or not |
| `wait 1.5` | waits |
| `focus 6` | waits for the game to report the galaxy map open (GuiFocus 6) |
| `type` | types the system's name |
| `route 8` | waits up to 8 s for the route to end at the system; fails otherwise |

Try it in a quiet moment with the game in a window you can watch; if the
search box is not where the script expects, change the steps before `type`.

## The Helm panel

The Helm panel puts the automations and the game's own controls on buttons,
grouped by what they are for, and follows you: it shows the controls for
where you are — the ship, a ship-launched fighter you are flying, an SRV
(Scarab, Scorpion, Nomad or Rhino), or on foot — and changes as you launch,
dock, embark or disembark. After a press, a line under the buttons says what
it came to, for a few seconds.

**Honk** and **Next stop** carry a small AUTO lamp in their top corner: green
while Options has EDLD do them on its own (auto honk on arriving, the next
stop after a supercharge), red while it does not.

The toggles and views the game reports light up while they are on: a green
wash and a bar along the button's foot, from Status.json as the game writes
it, so a key pressed in the game shows too. Landing gear down, cargo scoop
out, hardpoints deployed, silent running, lights, night vision, flight assist
on and the HUD in analysis mode; in an SRV its drive assist, handbrake,
headlights, night vision, cargo scoop and turret view; and the cockpit panel,
map, FSS or Codex in focus. Controls the game does not report (rotational
correction, reverse throttle, orbit lines, on-foot toggles) stay plain.

The groups are drawn in lines — in the ship Ship and Throttle; Targeting,
Wing and Fighter orders; Systems and Views; Combat and Power. A line is cut
wherever that makes the panel shorter, and its groups sit side by side, the
button columns going to whichever group they save the most rows in. Buttons
are as wide as the longest label needs. In EDCARS they grow taller to fill
the section, up to twice their height, so the panel fills the screen rather
than leaving it empty, and needs scrolling only when even the smallest
buttons do not fit.

Some groups are drawn their own way:

* **Bars.** The throttle, Systems and Power are upright bars side by side, as
  tall as the rest of their line and at least two rows: the throttle Reverse
  then 0% to 100%, left to right; Systems the cockpit's four panels in the
  order they sit; Power a bar for each pip and Reset.
* **Pairs.** A control and its opposite are one cell, ◀ and ▶ either side of
  its name: Target, Hostile and Subsystem cycle back on the left half and
  forward on the right; so does Fire group. With only one of the two bound,
  it is a button of its own ("Next target").
* **Fighter orders** read in pairs, two or four to a row: Engage at will and
  Defend, Attack target and Hold fire, Follow and Hold position, then
  Request dock.

In the ship:

| Group | Buttons |
|---|---|
| Ship | **Honk** — what auto honk does, now, in supercruise or normal space; **Next stop** — plot the galaxy map to the next stop of the route EDLD plotted; Supercruise, Jump, Hyperspace, Next system (target the next system in the route), Boost, Flight assist, Rotation correction, Landing gear, Cargo scoop, Lights, Night vision, Hardpoints, Silent running, Colonisation module |
| Throttle (bars) | Reverse, 0%, 25%, 50%, 75%, 100% |
| Targeting | Target ahead, Highest threat, Target's target, ◀ Target ▶, ◀ Hostile ▶, ◀ Subsystem ▶ |
| Wing | Wingman 1–3, Nav lock (wing nav lock) |
| Fighter orders | Engage at will, Defend, Attack target, Hold fire, Follow, Hold position, Request dock, Orders panel |
| Systems (bars) | Nav (the left panel), Comms, Deploy (the role panel underneath: the SRV and fighter bays, crew, disembarking), Ship (the right panel) |
| Views | Galaxy map, System map, FSS, Orbit lines, HUD mode, Codex, Camera suite |
| Combat | ◀ Fire group ▶, Heat sink, Chaff, Shield cell |
| Power (bars) | SYS, ENG, WEP (a pip each), Reset |

Flying a fighter, the panel keeps what a fighter can do — Boost, Flight
assist, the throttle, its lights and night vision, targeting, the fire
groups, the pips and the cockpit panels — and its orders, which go to the
ship's crew from there. Supercruise, the jump, the landing gear, the scoop,
heat sinks and the automations are left off.

In an SRV, with the SRV's own bindings, in lines of Vehicle and Power,
Targeting and Combat, then Systems and Views:

| Group | Buttons |
|---|---|
| Vehicle | Drive assist, Handbrake, Headlights, Night vision, Cargo scoop, Turret view, Recall ship |
| Targeting | Target ahead |
| Combat | ◀ Fire group ▶ |
| Power (bars) | SYS, ENG, WEP, Reset |
| Systems (bars) | Nav, Comms, Deploy, SRV |
| Views | Galaxy map, System map, HUD mode, Codex, Camera suite |

On foot, in lines of Suit and Tools, Weapons and Grenades, then Views:

| Group | Buttons |
|---|---|
| Suit | Flashlight, Night vision, Shields, Medkit, Energy cell, Recall ship |
| Tools | Energylink, Profile analyser, Suit tool, Tool mode |
| Weapons | Primary, Secondary, Sidearm, Switch weapon, Holster, Reload |
| Grenades | Frag, EMP, Shield, Next grenade, Throw |
| Views | Galaxy map, System map, Comms, Mission help, Ping, Camera suite |

A control whose binding is empty in the game's Controls — no key, no button,
nothing — is one you do not use, and is left off the panel. One bound only to
a controller, or with a controller button held with it, is shown grayed: EDLD
can press keys and mouse buttons, not a controller, and its tooltip says what
it is bound to and what to add. **Check bindings** goes through every
context: how many of its controls can be pressed, how many are left off, and
what each grayed one needs. Controls the game holds rather than presses — the
SRV's vertical thrusters, the item wheel, the access panel — and those that
need a charge, such as the ECM, are not on the panel; neither is jettisoning
all cargo, one tap from losing a hold.

<div align="center">
<img src="../images/edcars-helm.png" alt="EDCARS, Helm section" width="900"/>
<br><em>The Helm section of EDCARS; Night vision is bound to nothing EDLD can press</em>
</div>

Where it is:

- **EDCARS** gives it a section of its own, third on the rail (`Ctrl+3`),
  with the buttons as large as the section allows — on the desktop and in
  the terminal.
- **EDAM** has a Helm section in EDCARS, and a Helm page in its own
  Dashboard style's drawer — with **Allow paired devices to press keys** on as well. A device
  is sent only the controls bound to a key or a mouse button, and can press
  only those; it cannot type, hold or press anything else. With none, its
  Helm section says why. See [SERVER.md](SERVER.md) for the protocol.

On EDLD's own panel a control that cannot be pressed — automation off, or
bound only to a controller — is grayed, and its tooltip says what it is bound
to and what to change. A device is sent only the current context's controls
that can be pressed, with the context's name for its Helm section to show,
and a press from it for somewhere else — a ship's button tapped just as you
disembark — is refused and says why.

A button that cannot do its job now says why: Honk, for one, needs the ship
in flight — not docked, landed, in the SRV, on foot or at the main menu — and
names which of those it found.

A click in EDLD's window takes the focus from the game, so a button there
first brings the game to the front — on Windows directly, on an X11 desktop
with `xdotool` or `wmctrl` — waits for it to take the focus, and then
presses. Where the desktop cannot say which window is in front (pure
Wayland), EDLD does not press from its own window at all, **Assume the game
has the focus** notwithstanding: the key would land in EDLD. EDAM works
there. A control bound to a mouse button is pressed only with the pointer
over the game, which, after a click in EDLD's window, it usually is not.

## When something does not happen

Each time a sequence stops or is skipped, it says why, at the level set for `Automation` under
Notifications: the game not in front, the pointer elsewhere, a binding only a controller
can press — named, with what it is bound to — `/dev/uinput` not
writable, a panel open, a fight. The diagnostic log has the rest.

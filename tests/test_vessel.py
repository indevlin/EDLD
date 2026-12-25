"""
What the commander is in has one source (core/vessel.py), read by the EDCARS
header strip and the Command panel's title alike. Surface vehicles are named
for what they are: Scarab, Scorpion, Nomad, Rhino — the Nomad included, which
the game launches with LaunchVessel rather than LaunchSRV.
"""
from __future__ import annotations

import types

from core.state import MonitorState
from core import vessel as V
from core.windows import commander as W
from core import edcars as H
from tests.test_layout_windows import _commander_plugin


def _ev(plugin, state, **event):
    try:
        plugin.on_event(event, state)
    except Exception:
        pass


def _views(state):
    core = types.SimpleNamespace(state=state)
    state.pilot_name = "Merrick"
    return H.vessel_text(state), W.headers(core)[0]


def test_the_nomad_launch_is_named_nomad():
    plugin, state = _commander_plugin()
    _ev(plugin, state, event="LaunchVessel", VesselType="lander01",
        VesselType_Localised="Nomad", Loadout="advanced", ID=21, PlayerControlled=True)
    assert (state.vessel_mode, state.srv_type, state.srv_type_id) == ("srv", "Nomad", "lander01")
    assert _views(state) == ("Nomad", "CMDR Merrick - NOMAD")


def test_srvs_drop_the_games_srv_prefix():
    for raw, loc, name in (("testbuggy", "SRV Scarab", "Scarab"),
                           ("combat_multicrew_srv_01", "SRV Scorpion", "Scorpion"),
                           ("mev_rhino", "SRV Rhino", "Rhino")):
        plugin, state = _commander_plugin()
        _ev(plugin, state, event="LaunchSRV", SRVType=raw, SRVType_Localised=loc,
            ID=5, PlayerControlled=True)
        assert _views(state) == (name, f"CMDR Merrick - {name.upper()}")


def test_an_unknown_vehicle_keeps_its_own_name():
    plugin, state = _commander_plugin()
    _ev(plugin, state, event="LaunchSRV", SRVType="hover_tank_01",
        SRVType_Localised="SRV Hoverhog", ID=9, PlayerControlled=True)
    assert state.srv_type == "Hoverhog"


def test_walking_back_to_the_vehicle_names_it_by_its_id():
    plugin, state = _commander_plugin()
    _ev(plugin, state, event="LaunchVessel", VesselType="lander01",
        VesselType_Localised="Nomad", ID=21, PlayerControlled=True)
    _ev(plugin, state, event="Disembark", SRV=True, Taxi=False, OnPlanet=True, ID=21)
    assert state.vessel_mode == "on_foot"
    _ev(plugin, state, event="Embark", SRV=True, Taxi=False, OnPlanet=True, ID=21)
    assert (state.vessel_mode, state.srv_type) == ("srv", "Nomad")


def test_docking_returns_to_the_ship():
    plugin, state = _commander_plugin()
    _ev(plugin, state, event="LaunchVessel", VesselType="lander01",
        VesselType_Localised="Nomad", ID=21, PlayerControlled=True)
    _ev(plugin, state, event="DockSRV", SRVType="lander01", SRVType_Localised="Nomad", ID=21)
    assert (state.vessel_mode, state.srv_type, state.srv_type_id) == ("ship", "", "")
    assert _views(state) == ("FOSSOR (T11-FO) · Type-11 Prospector", "CMDR Merrick")


def test_resuming_in_the_nomad():
    plugin, state = _commander_plugin()
    _ev(plugin, state, event="LoadGame", Commander="Merrick", FID="F1",
        Ship="Lander01", Ship_Localised="Nomad", ShipID=21, ShipName="", ShipIdent="")
    assert (state.vessel_mode, state.srv_type) == ("srv", "Nomad")


def test_both_views_agree_on_foot_and_in_a_fighter():
    s = MonitorState()
    s.vessel_mode, s.suit_name, s.suit_loadout = "on_foot", "Artemis Suit", "Bio"
    assert _views(s) == ("Artemis Suit", "CMDR Merrick - BIO (ARTEMIS SUIT)")
    s = MonitorState()
    s.cmdr_in_slf, s.slf_type = True, "Taipan (AX1 F)"
    assert _views(s) == ("Taipan", "CMDR Merrick - TAIPAN")


def test_a_saved_old_style_name_still_reads():
    s = MonitorState()
    s.vessel_mode, s.srv_type = "srv", "SRV Rhino"
    assert V.strip_text(s) == "Rhino"
    from data.ships import srv_cargo_capacity
    assert srv_cargo_capacity("SRV Rhino") == srv_cargo_capacity("Rhino") == 72

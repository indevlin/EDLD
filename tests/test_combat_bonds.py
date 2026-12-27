"""tests/test_combat_bonds.py — combat zone kills in Recent kills, and the
system's Undiscovered line as the game reports it."""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from components.combat import CombatPlugin  # noqa: E402
from core.windows import combat as W  # noqa: E402


def _plugin():
    core = SimpleNamespace(
        app_settings={"WarnNoKills": 0, "WarnNoKillsInitial": 0, "WarnCooldown": 15, "WarnKillRate": 0,
                      "TruncateNames": 30},
        notify_levels={"InactiveAlert": 0, "RateAlert": 0, "RewardEvent": 0, "Died": 0},
        emitter=SimpleNamespace(emit=lambda **kw: None),
        load_setting=lambda *a, **k: {"Enabled": False, "QuitOnNoKillsMinutes": 0},
        gui_queue=None, register_block=lambda *a, **k: None, register_session_provider=lambda *a, **k: None)
    p = CombatPlugin()
    p.on_load(core)
    state = SimpleNamespace(in_game=True, in_preload=False, in_supercruise=False, pilot_body=None,
                            pilot_system="Bero", last_kill_mono=0.0, event_time=None)
    return p, state


def _feed(p, state, *events):
    for i, e in enumerate(events):
        t = datetime(2026, 12, 26, 20, 13, i, tzinfo=timezone.utc)
        p.on_event(dict(e, timestamp=t.isoformat(), _logtime=t), state)


def _cells(rows, title):
    out, on = [], False
    for r in rows:
        if r[0] == "hdr":
            on = r[1] == title
        elif on and r[0] == "cells":
            out.append((r[1], r[2]))
    return out


def test_combat_zone_kills_show_beside_bounty_kills():
    p, state = _plugin()
    _feed(p, state,
          {"event": "Bounty", "Target": "python", "TotalReward": 546050, "VictimFaction": "Uoluskas Gold"},
          {"event": "FactionKillBond", "Reward": 21503, "AwardingFaction": "Gold State Ltd",
           "VictimFaction": "Bero Confederation"},
          {"event": "FactionKillBond", "Reward": 862949, "AwardingFaction": "Archon Delaine",
           "VictimFaction": "Pranav Antal"})
    rows = W.recent(SimpleNamespace(_plugins={"combat": p})).rows
    assert [c[1][0] for c in _cells(rows, "Recent kills")] == ["Python"]
    bonds = _cells(rows, "Combat zone kills")
    assert [c[0] for c in bonds] == ["20:13:02", "20:13:01"], "newest first"
    assert bonds[0][1][1:] == ["Archon Delaine", "Pranav Antal"], "a Powerplay zone: power against power"
    assert bonds[1][1][1:] == ["Gold State Ltd", "Bero Confederation"]


def test_only_bonds_still_fill_recent_kills():
    p, state = _plugin()
    _feed(p, state, {"event": "FactionKillBond", "Reward": 100, "AwardingFaction": "A", "VictimFaction": "B"})
    rows = W.recent(SimpleNamespace(_plugins={"combat": p})).rows
    assert not _cells(rows, "Recent kills") and len(_cells(rows, "Combat zone kills")) == 1


def test_bonds_on_foot_are_kept_with_on_foot_combat():
    p, state = _plugin()
    _feed(p, state, {"event": "Disembark", "OnPlanet": True},
          {"event": "FactionKillBond", "Reward": 65000, "AwardingFaction": "The Nameless", "VictimFaction": "Likedeeler"},
          {"event": "Bounty", "Target": "assaultsuitai_class1", "TotalReward": 5000, "VictimFaction": "Gang"})
    assert p.by_mode["ship"]["bond_log"] == [] and len(p.by_mode["foot"]["bond_log"]) == 1
    assert p.by_mode["foot"]["kills"] == 1
    rows = W.surface_rows(SimpleNamespace(_plugins={"combat": p}), "foot")
    assert _cells(rows, "Combat zone kills")[0][1][1:] == ["The Nameless", "Likedeeler"]


# ── Undiscovered, as the game says ────────────────────────────────────────────

ADDR = 5253281760888


def _db(tmp_path, *scans, cid_name="CMDR A"):
    from core.bodies_db import BodyDB
    from core.body_ingest import Ingestor
    db = BodyDB(tmp_path / "explo.db")
    ing = Ingestor(db)
    ing.ingest({"event": "Commander", "FID": "F1", "Name": cid_name, "timestamp": "2026-12-26T00:00:00Z"})
    ing.ingest({"event": "FSDJump", "SystemAddress": ADDR, "StarSystem": "Oochost MU-O a74-0",
                "timestamp": "2026-12-26T00:00:01Z"})
    for s in scans:
        ing.ingest(dict(s, timestamp="2026-12-26T00:00:02Z"))
    return db, ing.commander_id


def _star(discovered, distance=0.0, body=0):
    return {"event": "Scan", "SystemAddress": ADDR, "BodyID": body, "BodyName": f"Oochost {body}",
            "StarType": "M", "StellarMass": 0.4, "DistanceFromArrivalLS": distance, "WasDiscovered": discovered}


def test_undiscovered_is_the_arrival_stars_scan(tmp_path):
    from core.explo_view import build_system_view
    db, cid = _db(tmp_path, _star(False))
    assert build_system_view(ADDR, cid, db)["system"]["undiscovered"] is True
    db, cid = _db(tmp_path / "b", _star(True), _star(False, 900.0, 2))
    v = build_system_view(ADDR, cid, db)
    assert v["system"]["undiscovered"] is False, "a far star undiscovered does not make the system so"
    assert v["totals"]["first_discovery"] == 1


def test_nothing_is_said_before_the_arrival_star_is_scanned(tmp_path):
    from core.explo_view import build_system_view
    db, cid = _db(tmp_path, _star(False, 900.0, 2))
    assert build_system_view(ADDR, cid, db)["system"]["undiscovered"] is False


def test_another_commanders_scan_is_not_this_ones(tmp_path):
    from core.explo_view import build_system_view
    db, cid = _db(tmp_path, _star(False))
    other = db.commander_id("F2") if hasattr(db, "commander_id") else cid + 1000
    v = build_system_view(ADDR, other, db)
    assert v["system"]["undiscovered"] is False and v["totals"]["first_discovery"] == 0


def test_on_foot_combat_shows_in_brief_on_the_session_tab():
    p, state = _plugin()
    core = SimpleNamespace(_plugins={"combat": p})
    assert "On foot this session" not in [r[1] for r in W.session(core).rows if r[0] == "hdr"]
    _feed(p, state, {"event": "Disembark", "OnPlanet": True},
          {"event": "Bounty", "Target": "assaultsuitai_class1", "Target_Localised": "Commando",
           "TotalReward": 5000, "VictimFaction": "Gang"},
          {"event": "FactionKillBond", "Reward": 65000, "AwardingFaction": "A", "VictimFaction": "B"},
          {"event": "Died", "KillerShip": "assaultsuitai_class2"},
          {"event": "Embark", "SRV": False})
    rows = W.session(core).rows
    i = [n for n, r in enumerate(rows) if r[0] == "hdr" and r[1] == "On foot this session"]
    assert i, "shown from the ship"
    kv = {r[1]: r[2] for r in rows[i[0]:] if r[0] == "kv"}
    assert kv["Kills"] == "2" and kv["Deaths"] == "1"
    assert kv["Combat bonds"].startswith("1")
    assert _cells(rows, "Kills on foot by type")

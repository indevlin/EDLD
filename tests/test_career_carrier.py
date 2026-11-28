"""The Career window's Carrier tab: the commander's fleet carrier, and the
squadron carrier beside it."""
import json
import threading
import types

from core.windows import career


def _ev(name, ts, **kw):
    return {"timestamp": ts, "event": name, **kw}


FLEET = _ev("CarrierStats", "2026-11-20T10:00:00Z", CarrierID=1, CarrierType="FleetCarrier",
            Callsign="N2Z-N8M", Name="VECTURA", FuelLevel=1000, JumpRangeCurr=500.0,
            SpaceUsage={"TotalCapacity": 25000, "FreeSpace": 15000})
SQUAD = _ev("CarrierStats", "2026-11-21T10:00:00Z", CarrierID=2, CarrierType="SquadronCarrier",
            Callsign="HOES", Name="TRITIUM", FuelLevel=493, JumpRangeCurr=500.0,
            SpaceUsage={"TotalCapacity": 60000, "FreeSpace": 47000},
            Finance={"CarrierBalance": 794_000_000, "AvailableBalance": 342_000_000})


def _scan(tmp_path, events):
    from components.journal_history import JournalHistoryPlugin, _Checkpoint
    d = tmp_path / "j"
    d.mkdir()
    with open(d / "Journal.2026-11-20T100000.01.log", "w", encoding="utf-8", newline="") as fh:
        for ev in [_ev("Fileheader", "2026-11-20T09:00:00Z")] + events:
            fh.write(json.dumps(ev) + "\r\n")
    p = JournalHistoryPlugin.__new__(JournalHistoryPlugin)
    p.core = types.SimpleNamespace(journal_dir=d, gui_queue=None)
    p.scan_done = threading.Event()
    p.results = {}
    p._checkpoint = _Checkpoint(d, path=None)
    p._scan()
    return p.results


def test_the_scan_keeps_each_carrier_apart(tmp_path, monkeypatch):
    monkeypatch.setenv("EDLD_JOURNAL_INDEX", "memory")
    r = _scan(tmp_path, [
        FLEET, SQUAD,
        _ev("CarrierBankTransfer", "2026-11-21T11:00:00Z", CarrierType="FleetCarrier", Deposit=5),
        _ev("CarrierBankTransfer", "2026-11-21T12:00:00Z", CarrierType="SquadronCarrier",
            Deposit=2_000_000_000),
        _ev("CarrierFinance", "2026-11-21T13:00:00Z", CarrierType="FleetCarrier",
            CarrierBalance=1_200, ReserveBalance=200, AvailableBalance=1_000),
    ])
    # The newer squadron carrier does not stand in for the commander's own.
    assert r["carrier"]["name"] == "VECTURA"
    assert r["carrier"]["bank_deposits"] == 5 and r["carrier"]["bank_balance"] == 1_200
    sq = r["squadron_carrier"]
    assert sq["name"] == "TRITIUM" and sq["bank_deposits"] == 2_000_000_000
    assert sq["bank_balance"] == 794_000_000        # from its CarrierStats


def test_no_squadron_carrier_is_an_empty_one(tmp_path, monkeypatch):
    monkeypatch.setenv("EDLD_JOURNAL_INDEX", "memory")
    r = _scan(tmp_path, [FLEET])
    assert r["carrier"]["name"] == "VECTURA" and r["squadron_carrier"]["stats"] == {}


def _carrier(name, **kw):
    return {"stats": {"SpaceUsage": {"TotalCapacity": 100, "FreeSpace": 40}}, "name": name,
            "callsign": name[:3], **kw}


def test_one_carrier_is_label_and_value():
    rows = career._carrier(None, _carrier("VECTURA", type="FleetCarrier"),
                           {"FLEETCARRIER_TOTAL_JUMPS": 3}, None, {})
    assert ("kv", "Name", "VECTURA", "val") in rows
    assert ("hdr", "Lifetime travel") in rows
    assert not any(r[0] == "cells" for r in rows)


def test_a_squadron_carrier_is_a_second_column_after_the_fleet_carrier():
    rows = career._carrier(None, _carrier("VECTURA", type="FleetCarrier"),
                           {"FLEETCARRIER_TOTAL_JUMPS": 3}, None,
                           _carrier("TRITIUM", type="SquadronCarrier"))
    tables = [r for r in rows if r[0] == "table"]
    assert [h for h, _w in tables[0][2]] == ["VECTURA", "TRITIUM"]
    cells = {r[1]: r[2] for r in rows if r[0] == "cells"}
    assert cells["Type"] == ["Fleet carrier", "Squadron carrier"]
    assert cells["Capacity used"] == ["60 / 100 t", "60 / 100 t"]
    # Frontier's carrier statistics are the fleet carrier's.
    assert cells["Total jumps"] == ["3", "—"]
    assert "Name" not in cells


def test_only_a_squadron_carrier_shows_alone():
    rows = career._carrier(None, {}, {}, None, _carrier("TRITIUM", type="SquadronCarrier"))
    assert ("kv", "Type", "Squadron carrier", "val") in rows


def test_no_carrier_at_all():
    assert career._carrier(None, {}, {}, None, {}) == [career.R.text("No fleet carrier data", "dim")]

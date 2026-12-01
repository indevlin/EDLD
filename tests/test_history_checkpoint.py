"""History readers carry on from a checkpoint and reach the full read's answer."""
from __future__ import annotations

import json
import threading
from types import SimpleNamespace

from core.history_checkpoint import Checkpoint, decode, encode
from core.state import MonitorState


def test_the_codec_keeps_sets_tuples_and_int_keys():
    state = {"n": 3, "carto": {"Sol": 5}, "pending": {7: {"system": "Sol"}},
             "seen_b": {("Sol", 7), ("Sol", None)}, "seen_x": {"2026"},
             "exobio": [{"species": "x", "value": 1, "ts": "t"}], "flag": True, "none": None}
    assert decode(encode(state)) == state


def test_a_checkpoint_needs_the_same_journals_and_key(tmp_path):
    ck = Checkpoint(tmp_path, "x", path=tmp_path / "ck.json")
    files = ["Journal.a.log", "Journal.b.log", "Journal.c.log"]
    sizes = {f: (10, 1) for f in files}
    assert ck.save(files[:-1], sizes, {"n": 1})
    assert ck.load(files, sizes) == ({"n": 1}, files[:-1])
    assert ck.load(files[:2], sizes) == (None, []), "nothing newer than it"
    assert ck.load(files, {**sizes, "Journal.a.log": (11, 1)}) == (None, []), "a journal grew"
    assert ck.load(["Journal.0.log"] + files, sizes) == (None, []), "an older one appeared"
    other = Checkpoint(tmp_path, "x", version=2, path=tmp_path / "ck.json")
    assert other.load(files, sizes) == (None, []), "another version of the reader"
    (tmp_path / "ck.json").write_text("not json")
    assert ck.load(files, sizes) == (None, [])


def _journal(path, events):
    path.write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")


def _day(d, extra=()):
    ts = f"2026-10-{d:02d}T10:00:00Z"
    return [{"timestamp": ts, "event": "Bounty", "TotalReward": 100 * d},
            {"timestamp": ts, "event": "Scan", "ScanType": "Detailed", "StarSystem": f"S{d}",
             "BodyID": d, "PlanetClass": "Water world", "MassEM": 1.0,
             "WasDiscovered": False, "WasMapped": False},
            {"timestamp": ts, "event": "ScanOrganic", "ScanType": "Analyse",
             "Species": "$Codex_Ent_Bacterial_01_Name;", "WasLogged": False},
            *extra]


def _holdings(jdir, ck):
    from components.holdings import HoldingsPlugin
    p = HoldingsPlugin.__new__(HoldingsPlugin)
    p.core = SimpleNamespace(journal_dir=jdir, state=MonitorState(), gui_queue=None,
                             plugin_call=lambda *a, **k: None)
    p._bootstrap_done = threading.Event()
    p._notify = lambda: None
    p._checkpoint = ck
    p._bootstrap_all()
    s = p.core.state
    return (s.holdings_bounties, s.holdings_cartography, s.holdings_exobiology,
            p._carto, p._seen_bodies, p._pending)


def test_holdings_resumed_is_holdings_read_whole(tmp_path):
    from core import journal_index
    jdir = tmp_path / "j"
    jdir.mkdir()
    for d in (1, 2, 3):
        _journal(jdir / f"Journal.2026-10-{d:02d}T100000.01.log", _day(d))
    ck = Checkpoint(jdir, "holdings", path=tmp_path / "ck.json")
    first = _holdings(jdir, ck)
    assert ck.path.exists()
    sold = {"timestamp": "2026-10-04T11:00:00Z", "event": "SellExplorationData",
            "System": "S1"}
    redeem = {"timestamp": "2026-10-04T11:00:01Z", "event": "RedeemVoucher",
              "Type": "bounty", "Amount": 100}
    _journal(jdir / "Journal.2026-10-04T100000.01.log", _day(4, (sold, redeem)))
    journal_index.forget()
    resumed = _holdings(jdir, ck)
    journal_index.forget()
    whole = _holdings(jdir, Checkpoint(jdir, "holdings", path=tmp_path / "other.json"))
    assert resumed == whole and resumed != first
    assert all(resumed[:3]), "bounties, cartography and exobiology all counted"
    from core.journal_index import index_for
    idx = index_for(jdir)
    assert len(ck.load(idx.files(), idx.file_stats())[1]) == 3

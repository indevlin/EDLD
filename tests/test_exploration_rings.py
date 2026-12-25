"""tests/test_exploration_rings.py — rings under their planet in the
Exploration window, with their class and hotspots."""
from __future__ import annotations

import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.bodies_db import BodyDB  # noqa: E402
from core.body_ingest import Ingestor  # noqa: E402

ADDR = 1458913153794
SYS = "Musca Dark Region CG-X c1-5"


def _view(tmp_path, monkeypatch, *events, hotspots=()):
    from core import explo_view, exobio_view, ring_hotspots as RH
    import core.windows.exploration as X
    db = BodyDB(tmp_path / "explo.db")
    ing = Ingestor(db)
    ing.ingest({"event": "LoadGame", "FID": "F1", "Commander": "Test"})
    ing.ingest({"event": "FSDJump", "SystemAddress": ADDR, "StarSystem": SYS,
                "StarPos": [1, 2, 3]})
    for e in events:
        ing.ingest(e)
    hs = RH.HotspotDB(tmp_path / "ring_hotspots.db")
    for body, ring, commodity, n in hotspots:
        hs.observe(system_name=SYS, body_name=body, ring=ring, commodity=commodity,
                   count=n, system_address=ADDR)
    monkeypatch.setattr(explo_view, "get_db", lambda: db)
    monkeypatch.setattr(exobio_view, "get_db", lambda: db)
    monkeypatch.setattr(RH, "get_db", lambda: hs)
    sync = types.SimpleNamespace(current_system_address=lambda: ADDR,
                                 current_commander_id=lambda: ing.commander_id)
    core = types.SimpleNamespace(_plugins={"explo_sync": sync}, state=None)
    return X.view(core)


def _gas_giant(body_id, n, cls, rings):
    return {"event": "Scan", "SystemAddress": ADDR, "BodyID": body_id,
            "BodyName": f"{SYS} {n}", "PlanetClass": cls,
            "WasDiscovered": True, "WasMapped": False,
            "Rings": [{"Name": f"{SYS} {n} {letter} Ring", "RingClass": rc,
                       "MassMT": 1, "InnerRad": 1, "OuterRad": 2} for letter, rc in rings]}


def test_rings_are_listed_under_their_planet_with_their_class(tmp_path, monkeypatch):
    v = _view(tmp_path, monkeypatch,
              _gas_giant(10, 4, "Gas giant with ammonia based life",
                         [("A", "eRingClass_MetalRich"), ("B", "eRingClass_Icy")]),
              _gas_giant(20, 5, "Sudarsky class III gas giant", [("A", "eRingClass_Metalic")]))
    keys = [r[1] for r in v["rows"] if r[0] == "kv"]
    i = next(n for n, k in enumerate(keys) if k.startswith("4 ") and "GGa" in k)
    assert keys[i + 1].startswith("    A Ring") and keys[i + 1].split()[:3] == ["A", "Ring", "Metal-Rich"]
    assert keys[i + 2].startswith("    B Ring") and keys[i + 2].split()[:3] == ["B", "Ring", "Icy"]
    j = next(n for n, k in enumerate(keys) if k.startswith("5 "))
    assert keys[j + 1].split()[:3] == ["A", "Ring", "Metallic"]
    assert "3 rings · 1 icy" in v["summary"]


def test_a_scanned_ring_is_one_row_with_its_class_not_a_question_mark(tmp_path, monkeypatch):
    v = _view(tmp_path, monkeypatch,
              _gas_giant(10, 4, "Gas giant with water based life", [("B", "eRingClass_Icy")]),
              {"event": "SAAScanComplete", "SystemAddress": ADDR, "BodyID": 11,
               "BodyName": f"{SYS} 4 B Ring", "ProbesUsed": 1, "EfficiencyTarget": 0})
    keys = [r[1] for r in v["rows"] if r[0] == "kv"]
    rings = [k for k in keys if "Ring" in k]
    assert len(rings) == 1 and rings[0].split()[2] == "Icy" and "?" not in rings[0]
    assert "✓" in rings[0]
    assert any("GGw" in k for k in keys)


def test_a_rings_hotspots_are_one_line_beneath_it(tmp_path, monkeypatch):
    v = _view(tmp_path, monkeypatch,
              _gas_giant(10, 4, "Sudarsky class I gas giant", [("B", "eRingClass_Icy")]),
              hotspots=[(f"{SYS} 4", "B", "Tritium", 2), (f"{SYS} 4", "B", "Bromellite", 1)])
    rows = v["rows"]
    i = next(n for n, r in enumerate(rows) if r[0] == "kv" and "B Ring" in r[1])
    assert rows[i + 1][0] == "text" and rows[i + 1][1].strip() == "Tritium ×2  ·  Bromellite ×1"
    assert rows[i + 1][1].startswith("        ") and rows[i][1].startswith("    B Ring")


def test_no_rings_no_ring_rows(tmp_path, monkeypatch):
    v = _view(tmp_path, monkeypatch,
              {"event": "Scan", "SystemAddress": ADDR, "BodyID": 3, "BodyName": f"{SYS} 1",
               "PlanetClass": "Icy body", "WasDiscovered": True, "WasMapped": False})
    assert "rings" not in v["summary"]
    assert not any("Ring" in r[1] for r in v["rows"] if r[0] == "kv")

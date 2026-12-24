"""
Reset player data: what EDLD built from the journals is moved aside, with
its paths, so every journal is read again; configuration, layouts, CAPI
caches, user-entered data and upload send state stay where they are.
"""
from __future__ import annotations

import json
import sqlite3

from core import player_reset as P


def _tree(root):
    files = {
        "config.toml": "x",
        "last_fid.json": "{}",
        "cache/journal-index-abc.sqlite3": "x",
        "cache/checkpoint-holdings-abc.json": "x",
        "cache/journal-history-abc.sqlite3": "x",
        "cache/combo-arrow-123.png": "x",
        "commanders/F1/last_session.pickle": "x",
        "commanders/F1/windows.json": "{}",
        "commanders/F1/dossier/md/index.md": "x",
        "commanders/F1/catalog/bodies.db": "x",
        "commanders/F1/data/missions.json": "{}",
        "commanders/F1/data/dossier.json": "{}",
        "commanders/F1/data/assets.json": "{}",
        "commanders/F1/data/colonisation.json":
            json.dumps({"sites": [{"id": 1}], "cleared": {"42": "2026-12-01T00:00:00Z"}}),
        "commanders/F1/data/edsm.sent.json": "{}",
        "commanders/F1/data/edcmdr.sync.json": "{}",
        "commanders/F1/data/onfoot.plans.json": "{}",
        "commanders/F1/data/engineering.builds.json": "{}",
        "commanders/F1/data/core.profile.json": "{}",
        "commanders/F1/data/cargo.sell_table.json": "{}",
        "commanders/F1/data/commander.json": "{}",
        "data/cargo.commodities.csv": "x",
    }
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    con = sqlite3.connect(str(root / "explo.db"))
    con.execute("CREATE TABLE journals (name TEXT PRIMARY KEY, imported_at TEXT)")
    con.execute("CREATE TABLE bodies (id INTEGER)")
    con.executemany("INSERT INTO journals VALUES (?, ?)", [("a", "t"), ("b", "t")])
    con.execute("INSERT INTO bodies VALUES (1)")
    con.commit()
    con.close()


def test_journal_built_data_is_moved_with_its_paths(tmp_path):
    _tree(tmp_path)
    result = P.reset(tmp_path)
    backup = result["backup"]
    for rel in ("cache/journal-index-abc.sqlite3", "cache/checkpoint-holdings-abc.json",
                "cache/journal-history-abc.sqlite3", "commanders/F1/last_session.pickle",
                "commanders/F1/dossier/md/index.md", "commanders/F1/data/missions.json",
                "commanders/F1/data/dossier.json", "commanders/F1/data/assets.json"):
        assert not (tmp_path / rel).exists(), rel
        assert (backup / rel).exists(), rel
    assert backup.parent == tmp_path / P.BACKUPS


def test_configuration_and_user_data_stay(tmp_path):
    _tree(tmp_path)
    P.reset(tmp_path)
    for rel in ("config.toml", "last_fid.json", "cache/combo-arrow-123.png",
                "commanders/F1/windows.json", "commanders/F1/catalog/bodies.db",
                "commanders/F1/data/edsm.sent.json", "commanders/F1/data/edcmdr.sync.json",
                "commanders/F1/data/onfoot.plans.json",
                "commanders/F1/data/engineering.builds.json",
                "commanders/F1/data/core.profile.json",
                "commanders/F1/data/cargo.sell_table.json",
                "commanders/F1/data/commander.json", "data/cargo.commodities.csv"):
        assert (tmp_path / rel).exists(), rel


def test_sites_cleared_by_hand_stay_cleared(tmp_path):
    _tree(tmp_path)
    P.reset(tmp_path)
    kept = json.loads((tmp_path / "commanders/F1/data/colonisation.json").read_text())
    assert kept == {"cleared": {"42": "2026-12-01T00:00:00Z"}}


def test_the_body_catalog_imports_every_journal_again_and_keeps_its_bodies(tmp_path):
    _tree(tmp_path)
    result = P.reset(tmp_path)
    assert result["journals"] == 2
    con = sqlite3.connect(str(tmp_path / "explo.db"))
    assert con.execute("SELECT COUNT(*) FROM journals").fetchone()[0] == 0
    assert con.execute("SELECT COUNT(*) FROM bodies").fetchone()[0] == 1
    con.close()


def test_a_reset_asked_for_while_running_happens_at_the_next_start(tmp_path):
    _tree(tmp_path)
    assert P.run_pending(tmp_path) is None
    assert (tmp_path / "commanders/F1/data/missions.json").exists()
    P.request(tmp_path)
    assert P.pending(tmp_path)
    result = P.run_pending(tmp_path)
    assert result is not None and result["moved"]
    assert not P.pending(tmp_path)
    assert not (tmp_path / "commanders/F1/data/missions.json").exists()


def test_an_empty_data_folder_resets_cleanly(tmp_path):
    result = P.reset(tmp_path)
    assert result == {"backup": None, "moved": [], "journals": 0}
    assert "nothing to move" in P.describe(result)

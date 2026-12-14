"""tests/test_balance.py — the credit balance keeps the newest report."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import balance as B  # noqa: E402


def test_an_older_load_game_does_not_replace_status():
    # 2026-12-14: Status.json 112,656,883 read at start, then the journal's
    # 21:59 LoadGame (109,297,244) replayed.
    s = SimpleNamespace()
    assert B.note(s, 112656883, B.epoch("2026-12-14T01:34:53Z"))
    assert not B.note(s, 109297244, B.epoch("2026-12-13T21:59:34Z"))
    assert s.assets_balance == 112656883


def test_a_newer_load_game_replaces_a_stale_status():
    s = SimpleNamespace()
    B.note(s, 5_000, B.epoch("2026-12-10T10:00:00Z"))
    assert B.note(s, 7_000, B.epoch("2026-12-13T21:59:34Z"))
    assert s.assets_balance == 7_000


def test_the_profile_only_fills_in():
    s = SimpleNamespace()
    assert B.note(s, 1_000, B.UNDATED)
    assert B.note(s, 2_000, B.epoch("2026-12-13T21:59:34Z"))
    assert not B.note(s, 3_000, B.UNDATED)
    assert s.assets_balance == 2_000
    assert not B.note(s, None, B.epoch("2026-12-14T00:00:00Z"))


def test_assets_start_up_then_replay(tmp_path):
    from components.assets import AssetsPlugin
    (tmp_path / "Status.json").write_text(json.dumps(
        {"timestamp": "2026-12-14T01:34:53Z", "event": "Status", "Balance": 112656883}))
    state = SimpleNamespace(assets_balance=None)
    plug = AssetsPlugin.__new__(AssetsPlugin)
    plug.core = SimpleNamespace(journal_dir=str(tmp_path), state=state, gui_queue=None)
    plug._read_status_json()
    plug.on_event({"timestamp": "2026-12-13T21:59:34Z", "event": "LoadGame",
                   "Credits": 109297244}, state)
    assert state.assets_balance == 112656883

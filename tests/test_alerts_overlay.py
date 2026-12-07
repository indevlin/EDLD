"""The alerts panel on the overlay: what it lists, its lines, stepping on hover."""
from __future__ import annotations

import queue
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _alerts():
    from components.alerts import AlertsPlugin
    from collections import deque
    p = AlertsPlugin.__new__(AlertsPlugin)
    p.core = SimpleNamespace(state=SimpleNamespace(in_preload=False), gui_queue=queue.Queue(),
                             notify_levels={}, _plugins={},
                             emitter=SimpleNamespace(emit=lambda **k: None))
    p.alert_queue, p.faults = deque(maxlen=5), []
    return p


def test_lists_raised_alerts_and_notices_not_the_ship_hud():
    p = _alerts()
    assert p.overlay_panel("alerts", None) is None
    p._push("🛡️", "Ship shields down!")
    assert p.overlay_panel("alerts", None) is None, "the game shows its own shields"
    p.push_external("⛽", "Route runs dry 3 jumps in", sigil="!  ROUT")
    p.push_notice("footfall", "👣", "First footfall open: 1, 4 a")
    p.OVERLAY_SCOPE = "3 lines"
    rows = p.overlay_panel("alerts", None).rows
    assert [r[1] for r in rows] == ["⛽ Route runs dry 3 jumps in", "👣 First footfall open: 1, 4 a"]
    p.alert_queue[0]["mono_time"] -= p.FADE_END + 1
    assert [r[1] for r in p.overlay_panel("alerts", None).rows] == ["👣 First footfall open: 1, 4 a"]


def test_one_line_steps_through_the_rest_while_hovered():
    p = _alerts()
    for n in range(3):
        p.push_notice(f"k{n}", "•", f"notice {n}")
    hover = SimpleNamespace(since=None)
    p.core._plugins["overlay"] = SimpleNamespace(
        hovered_since=lambda pid: hover.since if pid == "alerts" else None)
    p.OVERLAY_SCOPE = "1 line"
    assert p.overlay_panel("alerts", None).rows == [("", "• notice 0  (1/3)")]
    hover.since = time.monotonic() - p.OVERLAY_STEP_S * 1.5
    assert p.overlay_panel("alerts", None).rows == [("", "• notice 1  (2/3)")]
    p.OVERLAY_SCOPE = "3 lines"
    assert len(p.overlay_panel("alerts", None).rows) == 3

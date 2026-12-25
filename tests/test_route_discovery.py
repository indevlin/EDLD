"""
Route systems with no scans uploaded to Spansh are marked as likely
undiscovered; the lookup runs once per system, in the background.
"""
from __future__ import annotations

import time
import types

from core import route_view as RV
from tests.test_route_follower import plugin, write_navroute  # noqa: F401


class Spansh:
    def __init__(self):
        self.asked = []

    def systems_by_id64(self, ids):
        self.asked.append(list(ids))
        # 1 has a scanned star, 2 is known only by name, 3 is unknown
        return {1: {"id64": 1, "bodies": [{"type": "Star"}]}, 2: {"id64": 2, "name": "B"}}


def _wait(nav):
    for _ in range(100):
        if not nav.__dict__.get("_scan_lookup"):
            return
        time.sleep(0.01)


def test_unscanned_systems_are_marked(plugin):  # noqa: F811
    sp = Spansh()
    plugin.core._plugins = {"navigation": plugin, "spansh": sp}
    plugin.settings = lambda: {"MarkUndiscovered": True}
    write_navroute(plugin.core.journal_dir, ["Sol", "A", "B", "C"])
    assert RV.route_view(plugin.core)["ahead"][0]["undiscovered"] is False   # not looked up yet
    _wait(plugin)
    view = RV.route_view(plugin.core)
    marks = {leg["system"]: leg["undiscovered"] for leg in view["ahead"]}
    assert marks == {"A": False, "B": True, "C": True}
    rows = RV.route_rows(view)
    assert any("✧ undiscovered" in r[2] for r in rows if r[0] == "kv" and "B" in r[1])
    assert any("likely undiscovered" in r[1] for r in rows if r[0] == "text")
    RV.route_view(plugin.core)
    _wait(plugin)
    assert len(sp.asked) == 1                      # each system is looked up once


def test_switched_off_marks_nothing(plugin):  # noqa: F811
    plugin.core._plugins = {"navigation": plugin, "spansh": Spansh()}
    plugin.settings = lambda: {"MarkUndiscovered": False}
    write_navroute(plugin.core.journal_dir, ["Sol", "A", "B"])
    assert plugin.discovery([{"SystemAddress": 2}]) == {}

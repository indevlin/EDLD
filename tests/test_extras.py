"""core/extras.py: nothing without the optional module; its widgets with it."""
from __future__ import annotations

import types
import unittest

from core import extras


class T(unittest.TestCase):
    def setUp(self):
        self._was = extras._module

    def tearDown(self):
        extras._module = self._was

    def test_absent(self):
        extras._module = None
        self.assertIsNone(extras.qt_row(object(), "helm"))
        self.assertIsNone(extras.tui_row(object(), "helm"))

    def test_present(self):
        m = types.SimpleNamespace(qt_row=lambda core, where: ("qt", where))
        extras._module = m
        self.assertEqual(extras.qt_row(object(), "helm"), ("qt", "helm"))
        self.assertIsNone(extras.tui_row(object(), "helm"))

    def test_fault_is_contained(self):
        def boom(core, where):
            raise RuntimeError("x")
        extras._module = types.SimpleNamespace(qt_row=boom)
        core = types.SimpleNamespace()
        self.assertIsNone(extras.qt_row(core, "helm"))


    def test_controls_and_press_absent(self):
        extras._module = None
        self.assertEqual(extras.controls(object()), [])
        self.assertIsNone(extras.press(object(), "anything"))

    def test_device_listing_and_press_route_through(self):
        from tests.test_helm_panel import _auto
        p, _ = _auto({"Enabled": True, "AllowControl": True})
        took = []
        extras._module = types.SimpleNamespace(
            controls=lambda core: [{"id": "x-one", "label": "One", "group": "x"}],
            press=lambda core, cid: (took.append(cid), (True, ""))[1] if cid == "x-one" else None)
        self.assertEqual(p.controls()[-1], {"id": "x-one", "label": "One", "group": "x"})
        self.assertEqual(p.press_control("x-one"), (True, ""))
        self.assertEqual(p.press_control("x-two"), (False, "not a control"))
        self.assertEqual(took, ["x-one"])

    def test_device_gates_hold(self):
        from tests.test_helm_panel import _auto
        extras._module = types.SimpleNamespace(controls=lambda core: [{"id": "x-one"}],
                                               press=lambda core, cid: (True, ""))
        p, _ = _auto({"Enabled": True})
        self.assertEqual(p.controls(), [])
        self.assertEqual(p.press_control("x-one"), (False, "not a control"))
        self.assertEqual(p.press_control("x-one", here=True), (True, ""))
        p, _ = _auto({"Enabled": False, "AllowControl": True})
        self.assertEqual(p.press_control("x-one"), (False, "not a control"))

    def test_pins(self):
        from core.server.protocol import SnapshotBuilder
        extras._module = None
        self.assertEqual(extras.pins(object()), [])
        extras._module = types.SimpleNamespace(pins=lambda core: [
            {"id": "x", "controls": ["x-one", "x-two"], "sections": ["helm"], "groups": ["outlaw"]},
            {"id": "empty", "controls": []}])
        b = types.SimpleNamespace(core=object())
        self.assertEqual(SnapshotBuilder._pins(b), [
            {"id": "x", "controls": ["x-one", "x-two"], "sections": ["helm"], "groups": ["outlaw"]}])
        extras._module = types.SimpleNamespace(pins=lambda core: 1 / 0)
        self.assertEqual(extras.pins(object()), [], "a fault sends no rows")


if __name__ == "__main__":
    unittest.main()

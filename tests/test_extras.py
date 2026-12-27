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


if __name__ == "__main__":
    unittest.main()

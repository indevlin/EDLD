"""core/extras.py — an optional local devtools package, when one is present.

Without it every call here returns None and nothing is added.
"""
from __future__ import annotations

import importlib

_UNSET = object()
_module = _UNSET


def module():
    """The devtools package, or None."""
    global _module
    if _module is _UNSET:
        try:
            _module = importlib.import_module("devtools")
        except ModuleNotFoundError as exc:
            if exc.name != "devtools":
                raise
            _module = None
    return _module


def _call(name: str, core, where: str):
    m = module()
    fn = getattr(m, name, None) if m is not None else None
    if fn is None:
        return None
    try:
        return fn(core, where)
    except Exception as exc:
        from core.ui_helpers import report_block_fault
        report_block_fault(core, f"extras-{where}", exc, set())
        return None


def qt_row(core, where: str):
    """A Qt widget for the top of ``where``, or None."""
    return _call("qt_row", core, where)


def tui_row(core, where: str):
    """A Textual widget for the top of ``where``, or None."""
    return _call("tui_row", core, where)

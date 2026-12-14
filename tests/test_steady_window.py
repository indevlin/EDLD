"""tests/test_steady_window.py — the window keeps its size and its rows still."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture
def qt():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_no_page_sets_the_window_minimum(qt):
    # 2026-12-14: Helm (850 tall) and Engineering (1218 wide) made the window's
    # minimum 1422x1032; tiled at 1288x725 it asked to grow on every layout.
    from PySide6.QtWidgets import QApplication
    import test_edcars
    w, _stub = test_edcars._window()
    w.show()
    w.resize(1288, 725)
    QApplication.processEvents()
    assert (w.width(), w.height()) == (1288, 725)
    m = w.minimumSizeHint()
    assert m.width() <= 900 and m.height() <= 700
    w.close()


def test_a_changing_figure_keeps_its_width(qt):
    from PySide6.QtWidgets import QLabel
    from gui.edcars import _steady
    lbl = QLabel()
    widths = set()
    for text in ("100%", "99%", "11%", "88%", "47%"):
        lbl.setText(text)
        _steady(lbl)
        if len(text) == 3:
            widths.add(lbl.minimumWidth())
    assert len(widths) == 1

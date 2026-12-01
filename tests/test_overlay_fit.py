"""The overlay's rows fit their zone, and its lifetime rows are the short cut."""
from __future__ import annotations

import core.overlay_panels as op


def test_a_long_row_puts_its_value_under_its_label():
    rows = [("Tons refined", "31,365 t (Session: 120 t, 41.2 t/hr)"), ("Kills", "3,362"),
            ("", "a note that stands alone")]
    assert op.fit_rows(rows, 31) == [("Tons refined", ""),
                                     ("", "  31,365 t (Session: 120 t, 41.2 t/hr)"),
                                     ("Kills", "3,362"), ("", "a note that stands alone")]


def test_the_dock_is_measured_by_its_own_width():
    assert op.zone_chars("dock-left", 260, 2, 13) == 31
    assert op.zone_chars("left", 1024, 16, 13) < op.zone_chars("dock-left", 1024, 16, 13)


def test_layout_wraps_and_counts_the_extra_line():
    panel = op.Panel(id="mining", title="MINING",
                     rows=[("Mining profit", "5.20B cr (Session: 12.3M cr)")])
    els, heights = op.layout([op.PanelPlacement("mining", "dock-left", "on", 1)],
                             {"mining": panel}, 260, window="dock-left", pad_x=2)
    texts = [e["text"] for e in els]
    assert texts == ["MINING", "Mining profit", "  5.20B cr (Session: 12.3M cr)"]
    assert heights["mining"] == 3 * panel.line_h


def test_the_overlay_cut_of_the_lifetime_view(monkeypatch):
    import core.summary_model as SM
    R = SM._row
    blocks = [
        {"title": "Mining", "rows": [R("Tons refined", "31,365 t"), R("Materials collected", "8,726"),
                                     R("Mining profit", "5.20B cr", "165.6K cr/t")]},
        {"title": "Exploration", "rows": [R("Systems visited", "831"),
                                          R("Hyperspace jumps", "1,158", "60,741 ly"),
                                          R("Planets FSS-scanned", "1,288"),
                                          R("Planets DSS-mapped", "415")]},
        {"title": "On foot", "rows": [R("On-foot distance", "39,180 m"), R("First footfalls", "66"),
                                      R("Planet footfalls", "101"), R("Settlements visited", "8")]},
        {"title": "Exobiology", "rows": [R("Samples analyzed", "102"),
                                         R("Systems", "20", "36 planets")]},
    ]
    monkeypatch.setattr(SM, "career_sections", lambda core: blocks)
    pairs = lambda sec: [(r["label"], r["value"]) for r in SM.overlay_career(None, sec)]
    assert pairs("Mining") == [("Tons refined", "31,365 t"), ("Materials collected", "8,726"),
                               ("Mining profit", "5.20B cr")]
    assert pairs("Exploration") == [("Systems visited", "831"), ("Jumps", "1,158"),
                                    ("Distance jumped", "60,741 ly"),
                                    ("Planets FSS / DSS", "1,288 / 415"),
                                    ("First footfalls", "66 / 101"),
                                    ("Settlements visited", "8")]
    assert pairs("Exobiology") == [("Samples analyzed", "102"), ("Systems sampled", "20"),
                                   ("Planets sampled", "36")]
    assert all(r.get("rate") is None for r in SM.overlay_career(None, "Mining"))


def test_odyssey_offers_no_overlay_panel():
    from components.odyssey import ActivityOdysseyPlugin
    assert ActivityOdysseyPlugin.OVERLAY_PANELS == ()

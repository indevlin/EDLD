"""Where a launch spends its time: milestones, tasks and history passes."""
from __future__ import annotations

import json

from core import startup


def test_marks_tasks_and_history_passes_reach_the_summary(tmp_path):
    from core.journal_index import JournalIndex
    startup.reset()
    (tmp_path / "Journal.2026-11-30T182134.01.log").write_text(
        "".join(json.dumps({"timestamp": f"2026-11-30T18:2{i}:00Z", "event": "FSDJump",
                            "StarSystem": f"S{i}"}) + "\n" for i in range(5)))
    idx = JournalIndex(tmp_path, db_path=":memory:")
    startup.mark("window shown")
    with startup.task("assets scan"):
        pass

    def reader():
        return [e for _f, e in idx.events({"FSDJump"})]

    assert len(reader()) == 5
    for _ in idx.events({"FSDJump"}):
        break                                   # an abandoned pass still counts
    lines = startup.report()
    text = "\n".join(lines)
    assert "window shown" in text and "assets scan" in text
    who = next(l for l in lines if "reader" in l)
    assert "2×" not in who and "5 events" in who
    assert any("test_marks_tasks" in l and "1 events" in l for l in lines)
    assert any("journal index" in l for l in lines)
    assert startup.last_report == lines


def test_passes_after_the_window_are_not_counted(monkeypatch):
    startup.reset()
    monkeypatch.setattr(startup, "WINDOW", 0.0)
    assert not startup.counting()

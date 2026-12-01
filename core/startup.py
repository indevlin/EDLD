"""core/startup.py — how long a launch takes, and where it goes.

    from core import startup
    startup.mark("plugins loaded")            # a milestone, timed from launch
    with startup.task("assets scan"):         # a piece of work, timed
        ...

Every history pass over the journal index (core/journal_index.py) in the
first WINDOW seconds is added up by the function that made it. REPORT_AFTER
seconds after the window opens, report() writes the milestones, the tasks and
those passes to the debug log, and keeps them in last_report. Nothing is
written without --debug.
"""
from __future__ import annotations

import sys
import threading
import time
from contextlib import contextmanager

T0 = time.perf_counter()

#: History passes started this long after launch are counted.
WINDOW = 120.0
#: When the summary is written, after the window is shown.
REPORT_AFTER = 45.0

_lock = threading.Lock()
_marks: list[tuple[str, float]] = []
_tasks: list[tuple[str, float, float]] = []      # (name, began, took)
_reads: dict[str, list] = {}                     # caller → [passes, seconds, events]
last_report: list[str] = []


def elapsed() -> float:
    return time.perf_counter() - T0


def _log(line: str) -> None:
    try:
        from core import debug
        debug.info(line)
    except Exception:
        pass


def mark(name: str) -> None:
    """A milestone: logged at once with its time since launch."""
    t = elapsed()
    with _lock:
        _marks.append((name, t))
    _log(f"startup: {name} at {t:.2f}s")


@contextmanager
def task(name: str):
    began = elapsed()
    try:
        yield
    finally:
        took = elapsed() - began
        with _lock:
            _tasks.append((name, began, took))
        _log(f"startup: {name} took {took:.2f}s (from {began:.2f}s)")


def counting() -> bool:
    return elapsed() < WINDOW


def caller(skip_module: str) -> str:
    """"module.function" of the nearest frame outside ``skip_module``."""
    f = sys._getframe(1)
    while f is not None and f.f_globals.get("__name__") in (skip_module, __name__):
        f = f.f_back
    if f is None:
        return "?"
    return f"{f.f_globals.get('__name__', '?')}.{f.f_code.co_name}"


def note_read(who: str, seconds: float, events: int) -> None:
    """One history pass: who made it, how long it took, how many events."""
    with _lock:
        r = _reads.setdefault(who, [0, 0.0, 0])
        r[0] += 1
        r[1] += seconds
        r[2] += events


def report() -> list[str]:
    """The summary lines, logged and kept in last_report."""
    with _lock:
        marks, tasks = list(_marks), list(_tasks)
        reads = sorted(_reads.items(), key=lambda kv: -kv[1][1])
    lines = ["startup summary (seconds from launch):"]
    lines += [f"  {t:7.2f}  {name}" for name, t in marks]
    if tasks:
        lines.append("  tasks:")
        lines += [f"  {b:7.2f} +{took:.2f}  {name}"
                  for name, b, took in sorted(tasks, key=lambda x: x[1])]
    if reads:
        lines.append(f"  history passes in the first {WINDOW:.0f}s, by caller:")
        lines += [f"  {secs:7.2f}s  {n:3d}×  {ev:8,d} events  {who}"
                  for who, (n, secs, ev) in reads]
    for line in lines:
        _log(line)
    last_report[:] = lines
    return lines


def report_later(delay: float = REPORT_AFTER) -> None:
    t = threading.Timer(delay, report)
    t.daemon = True
    t.start()


def reset() -> None:
    """For tests."""
    global T0
    with _lock:
        _marks.clear()
        _tasks.clear()
        _reads.clear()
    last_report.clear()
    T0 = time.perf_counter()

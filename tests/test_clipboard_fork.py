"""A clipboard tool that leaves a child behind does not hold the copy up."""
import sys
import time

import pytest

from core import clipboard


@pytest.mark.skipif(sys.platform == "win32", reason="shell script")
def test_a_lingering_child_does_not_time_out(tmp_path):
    tool = tmp_path / "clip"
    tool.write_text("#!/bin/sh\ncat >/dev/null\n( sleep 20 ) &\nexit 0\n")
    tool.chmod(0o755)
    t = time.monotonic()
    assert clipboard._run([str(tool)], "text") == (True, str(tool))
    assert time.monotonic() - t < 3


@pytest.mark.skipif(sys.platform == "win32", reason="shell script")
def test_a_failure_reports_what_it_said(tmp_path):
    tool = tmp_path / "clip"
    tool.write_text("#!/bin/sh\necho 'no display' >&2\nexit 1\n")
    tool.chmod(0o755)
    assert clipboard._run([str(tool)], "text") == (False, f"{tool} exited 1: no display")

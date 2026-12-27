"""The options, defaults and bound C fields stay in step with OpenNest, whose repository holds the list of all interfaces."""

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
TEST = ROOT / "external" / "nest" / "tools" / "api_test" / "consistency_test.py"


@pytest.mark.skipif(
    not TEST.exists(), reason="OpenNest in external/nest is older than its list, or not checked out"
)
def test_options_are_in_step_with_opennest():
    """If it fails, change api_options.py in OpenNest too and write its list anew, as the text says."""
    p = subprocess.run(
        [sys.executable, "-B", str(TEST), "--compas", str(ROOT)],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert p.returncode == 0, p.stdout + p.stderr

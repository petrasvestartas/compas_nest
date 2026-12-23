"""Every script in the examples folder runs, without a viewer."""

import runpy
import time
from pathlib import Path

import pytest

import compas_nest.viewer

EXAMPLES = sorted((Path(__file__).parent.parent / "examples").glob("*.py"))


@pytest.mark.parametrize("script", EXAMPLES, ids=lambda path: path.stem)
def test_example(script, tmp_path, monkeypatch):
    if "compas_wood" in script.read_text(encoding="utf-8"):
        pytest.importorskip("compas_wood")
    shown = []

    def animate(handle, geo, sheets, **settings):
        time.sleep(0.5)  # until the engine has cleared the layout of the solve before
        while handle.is_running() and not handle.snapshot().placed:
            time.sleep(0.05)
        handle.cancel()
        assert handle.wait().placed
        shown.append(sheets)

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(compas_nest.viewer, "show", shown.append)
    monkeypatch.setattr(compas_nest.viewer, "animate", animate)
    runpy.run_path(str(script), run_name="__main__")
    assert len(shown) == 1


@pytest.mark.parametrize("script", EXAMPLES, ids=lambda path: path.stem)
def test_example_is_short(script):
    lines = script.read_text(encoding="utf-8").splitlines()
    assert len(lines) <= 60
    assert max(map(len, lines)) <= 72  # it is read on a phone

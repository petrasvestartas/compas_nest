import pytest

from compas_nest import opennest
from compas_nest import opennest_collision
from compas_nest import opennest_constructive


@pytest.fixture(autouse=True)
def short_solves(monkeypatch):
    """The search for fewer sheets takes about 15 seconds; the tests of it ask for it."""

    for solver in (opennest, opennest_collision, opennest_constructive):
        monkeypatch.setitem(solver.__init__.__kwdefaults__, "fewer_sheets", False)

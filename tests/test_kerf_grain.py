"""Room for the cut, the path of the tool, and the direction of the grain, with all three solvers."""

import itertools
import math
import warnings

import pytest
from compas.data import json_dumps
from compas.data import json_loads
from compas.geometry import Polyline
from shapely.geometry import LineString
from shapely.geometry import Polygon
from shapely.ops import unary_union

from compas_nest import cut_lines
from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import offset_geo
from compas_nest import offset_sheets
from compas_nest import opennest
from compas_nest import opennest_collision
from compas_nest import opennest_constructive

QUICK = {"verbose": False, "fewer_sheets": False}
SOLVERS = {
    "nfp": lambda **k: opennest(generations=2, attempts=1, **QUICK, **k),
    "collision": lambda **k: opennest_collision(iterations=600, **QUICK, **k),
    "constructive": lambda **k: opennest_constructive(time_budget_secs=0, restarts=2, **QUICK, **k),
}


def ring(*points):
    return Polyline([[x, y, 0] for x, y in [*points, points[0]]])


FLAG = ring((0, 0), (150, 0), (150, 40), (60, 40), (60, 95), (0, 80))
FRAME, HOLE = (
    ring((0, 0), (100, 0), (100, 60), (0, 60)),
    ring((20, 10), (70, 10), (70, 50), (20, 50)),
)


@pytest.mark.parametrize("name", SOLVERS)
def test_kerf(name):
    kerf = 2.0
    parts = nest_geo()
    parts.add_part(FLAG, copies=4)
    parts.add_part(FRAME, holes=[HOLE], copies=5)
    result = SOLVERS[name](kerf=kerf).solve(parts, nest_sheets.from_size(400, 300))
    assert not result.unplaced
    assert result.kerf == kerf
    assert any("spacing" in text for text in result.messages)

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        cut = cut_lines(result)

    for sheet in result.placed_polylines():
        shapes = [
            Polygon(
                [(p.x, p.y) for p in part["outline"].points],
                [[(p.x, p.y) for p in h.points] for h in part["holes"]],
            )
            for part in sheet["parts"]
        ]
        assert min(a.distance(b) for a, b in itertools.combinations(shapes, 2)) > kerf - 2e-3
        lines = unary_union(
            [
                LineString([(p.x, p.y) for p in line.points])
                for line, on in zip(cut.polylines, cut.sheet_ids)
                if on == sheet["sheet_id"]
            ]
        )
        assert all(
            abs(shape.distance(lines) - kerf / 2) < 1e-2 for shape in shapes
        )  # nobody loses material

    assert cut_lines(result, kerf=0).length_before < cut.length_before


def test_kerf_warnings():
    touching = [FRAME, FRAME.translated([100, 0, 0]), ring((10, 5), (11, 5), (11, 6), (10, 6))]

    with pytest.warns(UserWarning) as told:
        cut_lines(touching, kerf=2)

    texts = [str(w.message) for w in told]
    assert any("closer than the kerf" in t for t in texts) and any(
        "1 hole(s) not cut" in t for t in texts
    )

    with pytest.raises(ValueError, match="kerf"):
        opennest(kerf=-1, verbose=False).solve(
            nest_geo([{"outline": FRAME}]), nest_sheets.from_size(400, 300)
        )


@pytest.mark.parametrize("name", SOLVERS)
@pytest.mark.parametrize("not_opposite", [False, True])
def test_grain(name, not_opposite):
    parts, sheets = nest_geo(), nest_sheets()
    parts.add_part(FLAG, copies=12, grain=30, not_opposite=not_opposite)
    parts.add_part(FRAME, copies=6, rotations=4)
    sheets.add_sheet(ring((0, 0), (400, 0), (400, 300), (0, 300)), grain=10)
    sheets.add_sheet(ring((500, 0), (800, 0), (800, 400), (500, 400)), count=None, grain=100)
    result = SOLVERS[name](spacing=1).solve(parts, sheets)
    assert not result.unplaced
    assert len({p["sheet_id"] for p in result.placed}) > 1
    assert all(
        sheet.get("grain") == (10 if i == 0 else 100)
        for i, sheet in enumerate(result.sheets.sheets)
    )
    turn = 360 if not_opposite else 180

    for p in result.placed:
        if p["part_index"] == 0:
            off = (math.degrees(p["angle"]) + 30 - (10 if p["sheet_id"] == 0 else 100)) / turn
            assert abs(off - round(off)) < 1e-6


def test_grain_is_kept():
    parts, sheets = nest_geo(), nest_sheets.from_size(400, 300, grain=90)
    parts.add_part(FLAG, grain=0, not_opposite=True)
    parts.add_part(FRAME)

    for geo in (json_loads(json_dumps(parts)), offset_geo(parts, 1)):
        assert geo.parts[0]["grain"] == 0 and geo.parts[0]["not_opposite"] is True
        assert "grain" not in geo.parts[1]

    for copy in (json_loads(json_dumps(sheets)), offset_sheets(sheets, 1)):
        assert copy.sheets[0]["grain"] == 90

    with pytest.raises(ValueError, match="grain"):
        parts.add_part(FLAG, grain=math.nan)

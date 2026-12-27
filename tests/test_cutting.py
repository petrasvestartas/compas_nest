import pytest
from compas.data import json_dumps
from compas.data import json_loads
from compas.geometry import Line
from compas.geometry import Polyline
from compas.scene import Scene

from compas_nest import cut_lines
from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest import opennest_collision
from compas_nest import opennest_constructive
from compas_nest import pack


def rect(x, y, w, h, z=0):
    return Polyline([[x, y, z], [x + w, y, z], [x + w, y + h, z], [x, y + h, z], [x, y, z]])


def length(polylines):
    return sum(line.length for line in polylines)


@pytest.fixture
def row():
    return [rect(0, 0, 10, 10), rect(10, 0, 10, 10), rect(20, 0, 10, 10)]


@pytest.fixture
def layout():
    """Three squares in a row, touching."""
    geo = nest_geo()
    geo.add_part(rect(0, 0, 10, 10), copies=3)

    return pack(geo, columns=3, gap_x=0, gap_y=0)


def test_squares_in_a_row(row, layout):
    for cut in (cut_lines(row), cut_lines(layout)):
        assert (cut.length_before, cut.length_after) == pytest.approx((120, 100))
        assert (cut.starts_before, cut.starts_after) == (3, 2)
        assert cut.saved == pytest.approx(1 / 6)
        assert length(cut.polylines) == pytest.approx(100)
        assert length(cut.shared) == pytest.approx(20)
        assert cut.sheet_edge == 0

    assert cut.sheet_ids == [0, 0]


@pytest.mark.parametrize("width", [40, 30])  # the last end is on the edge of the short sheet
def test_sheet_edge_is_cut(row, layout, width):
    sheets = nest_sheets.from_size(width, 10)

    for parts in (row, layout):
        cut, alone = cut_lines(parts, sheets=sheets), cut_lines(parts)
        assert cut.length_after == pytest.approx(alone.length_after) == pytest.approx(100)
        assert cut.sheet_edge == 0
        assert cut.starts_after == alone.starts_after


def test_every_sheet_on_its_own():
    geo = nest_geo()
    geo.add_part(rect(0, 0, 10, 10), copies=4)
    sheets = nest_sheets.from_size(20, 10, count=2)
    cut = cut_lines(
        opennest(spacing=0, sheet_spacing=0, verbose=False).solve(geo, sheets), sheets=sheets
    )
    assert sorted(set(cut.sheet_ids)) == [0, 1]
    assert cut.length_after == pytest.approx(140, abs=0.05)
    assert all(
        (min(p.x for p in line.points) >= 19.9) == bool(i)
        for line, i in zip(cut.polylines, cut.sheet_ids)
    )


@pytest.mark.parametrize(
    "solver, tolerance",
    [
        (opennest(spacing=0, sheet_spacing=0, rotations=4, seed=1, verbose=False), None),
        (
            opennest_collision(
                spacing=0, sheet_spacing=0, time_budget_secs=2, seed=1, verbose=False
            ),
            0.5,
        ),
        (
            opennest_constructive(
                spacing=0, sheet_spacing=0, time_budget_secs=2, seed=1, verbose=False
            ),
            None,
        ),
    ],
)
def test_all_solvers(solver, tolerance):
    geo = nest_geo()
    geo.add_part(rect(0, 0, 40, 20), holes=[rect(5, 5, 4, 4)], copies=9)
    result = solver.solve(geo, nest_sheets.from_size(121, 61))
    assert len(result.placed) == 9
    cut = cut_lines(result, tolerance=tolerance)
    assert cut.length_before == pytest.approx(9 * (120 + 16), rel=1e-6)
    assert cut.saved > 0.2
    assert cut.starts_before == 18
    assert cut.starts_after < 18
    assert length(cut.polylines) == pytest.approx(cut.length_after)


def test_order_holes_and_open_lines(row):
    hole, mark = rect(23, 3, 2, 2), Polyline([[2, 2, 0], [4, 2, 0]])
    cut = cut_lines([rect(0, 0, 30, 10), hole, mark], order=False)
    assert [round(line.length, 6) for line in cut.polylines] == [
        8,
        2,
        80,
    ]  # what is inside comes first
    far = [rect(0, 0, 10, 10), rect(100, 0, 10, 10), rect(20, 0, 10, 10)]
    assert cut_lines(far).travel < cut_lines(far, order=False).travel


def test_tolerance():
    gap = [rect(0, 0, 10, 10), rect(10.2, 0, 10, 10)]
    assert cut_lines(gap).length_after == pytest.approx(80)
    cut = cut_lines(gap, tolerance=0.3)
    assert cut.length_after == pytest.approx(70, abs=0.5)
    assert cut.tolerance == 0.3

    for wrong in (0, -1, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="tolerance"):
            cut_lines(gap, tolerance=wrong)


def test_empty_and_height():
    cut = cut_lines([])
    assert (cut.polylines, cut.saved, cut.starts_after) == ([], 0, 0)
    cut = cut_lines([rect(0, 0, 10, 10, z=5)])
    assert {point.z for point in cut.polylines[0].points} == {5}


def test_data_round_trip(layout):
    cut = cut_lines(layout)

    for copy in (json_loads(json_dumps(cut)), cut.copy()):
        assert copy.polylines == cut.polylines
        assert isinstance(copy.shared[0], Line)
        assert json_dumps(copy.__data__) == json_dumps(cut.__data__)


def test_viewer(layout):
    from compas_nest.viewer import CUT_COLOR
    from compas_nest.viewer import PART_COLOR
    from compas_nest.viewer import add_cut_lines

    cut, sheets = cut_lines(layout), nest_sheets.from_size(30, 10, count=2)
    group = add_cut_lines(Scene("Test"), cut, result=layout, sheets=sheets)
    assert [child.name for child in group.children] == [
        "Sheets",
        "Parts on sheet 1",
        "Shared lines",
    ]
    assert group.children[1].children[0].color == PART_COLOR
    assert len(group.children[2].children) == len(cut.shared)
    assert all(node.color == CUT_COLOR for node in group.children[2].children)

    group = add_cut_lines(Scene("Test"), cut, sheets=sheets)
    assert [child.name for child in group.children] == ["Sheets", "Lines"]
    assert len(group.children[0].children) == 1  # only those in use
    assert len(group.children[1].children) == len(cut.polylines)
    assert len(add_cut_lines(Scene("Test"), cut_lines([])).children[0].children) == 0

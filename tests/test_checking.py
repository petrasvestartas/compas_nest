"""What would go wrong when a nest is cut."""

import math

import pytest
from compas.data import json_dumps
from compas.data import json_loads
from compas.geometry import Line
from compas.geometry import Polyline

from compas_nest import check_cuts
from compas_nest import cut_lines
from compas_nest import nest_geo
from compas_nest import nest_result
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest import pack

SQUARE = Polyline([[0, 0, 0], [100, 0, 0], [100, 100, 0], [0, 100, 0], [0, 0, 0]])


def layout(*places, sheet=0, copies=None, attributes=None, **grain):
    parts = nest_geo()
    parts.add_part(SQUARE, copies=copies or len(places), attributes=attributes, **grain)
    placements = [
        {"part_index": 0, "sheet_id": sheet, "angle": angle, "tx": x, "ty": y}
        for x, y, angle in places
    ]

    return nest_result(
        placements, parts, [(0.0, 0.0)], 1, sheets=nest_sheets.from_size(500, 300, count=1)
    )


def kinds(result, **options):
    return [f.kind for f in check_cuts(result, **options).findings]


def test_near():
    result = layout((10, 10, 0.0), (111, 10, 0.0))
    check = check_cuts(result, kerf=3, names=["plate"], first_number=1)
    assert [
        (f.kind, f.level, f.part_index, f.copy_index, f.other_copy, f.sheet_id, f.placed)
        for f in check.findings
    ] == [("near", 1, 0, 0, 1, 0, True)]
    assert check.findings[0].amount == pytest.approx(1)
    assert 110 <= check.findings[0].point.x <= 111
    assert "plate" in check.findings[0].text
    assert check.summary and check.to_change == check.findings
    assert kinds(result, kerf=0.5) == []


def test_sheet_grain_mark_and_left_out():
    assert kinds(layout((-5, 10, 0.0)), kerf=1) == ["sheet"]
    turned = check_cuts(layout((150, 10, math.pi / 2), grain=0)).findings
    assert [(f.kind, round(f.amount)) for f in turned] == [("grain", 90)]
    assert kinds(layout((10, 10, 0.0), attributes=[Line([50, 50, 0], [150, 50, 0])])) == ["mark"]
    missing = check_cuts(layout((0, 0, 0.0), sheet=-1)).findings
    assert [(f.kind, f.amount) for f in missing] == [("left_out", 1)]


def test_mirrored():
    result = layout((110, 10, 0.0))
    result.placements[0]["mirrored"] = True
    assert kinds(result, kerf=1) == []
    result.placements[0]["tx"] = 90
    assert kinds(result, kerf=1) == ["sheet"]


def test_solver_and_cut_lines():
    parts = nest_geo()
    parts.add_part(SQUARE, copies=6)
    result = opennest(kerf=2, generations=2, attempts=1, fewer_sheets=False, verbose=False).solve(
        parts, nest_sheets.from_size(500, 300)
    )
    path = cut_lines(result).polylines
    assert kinds(result, lines=path) == []
    assert "near" in kinds(result, kerf=5)


def test_kerf_set_twice_or_not_at_all():
    result = layout((50, 50, 0.0), (250, 50, 0.0))

    def told(kerf):
        return [
            (f.kind, f.level)
            for f in check_cuts(
                result, kerf=2, lines=cut_lines(result, kerf=kerf).polylines
            ).findings
        ]

    assert told(2) == []
    assert told(4) == [("twice", 1)]
    assert told(0) == [("twice", 2)]


def test_json():
    check = check_cuts(layout((10, 10, 0.0), (111, 10, 0.0)), kerf=3)
    again = json_loads(json_dumps(check))
    assert again.findings == check.findings
    assert str(again) == str(check)


def test_unusable_input():
    result = layout((10, 10, 0.0))

    for options in (
        {"kerf": -1},
        {"tolerance": math.nan},
        {"first_number": 2},
        {"names": ["a", "b"]},
    ):
        with pytest.raises(ValueError):
            check_cuts(result, **options)

    with pytest.raises(ValueError, match="no sheets"):
        check_cuts(pack(result.geo))

"""Labels lie inside the material of their part, measured with Shapely."""

import math

import pytest
from compas.geometry import Line
from compas.geometry import Polyline
from shapely.geometry import LineString
from shapely.geometry import Polygon

from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest import opennest_constructive
from compas_nest import part_labels


def ring(*points):
    return Polyline([[x, y, 0] for x, y in points + points[:1]])


def rect(w, h, x=0, y=0):
    return ring((x, y), (x + w, y), (x + w, y + h), (x, y + h))


def shape(part):
    return Polygon(
        [p[:2] for p in part["outline"]], [[p[:2] for p in hole] for hole in part["holes"]]
    )


@pytest.fixture
def result():
    geo = nest_geo()
    geo.add_part(rect(60, 60), holes=[rect(30, 30, 15, 15)], copies=2)
    geo.add_part(
        ring((2000, 0), (2050, 0), (2050, 12), (2012, 12), (2012, 40), (2000, 40)), copies=3
    )
    geo.add_part(rect(50, 40))

    return opennest_constructive(
        mirror=True, time_budget_secs=0, restarts=1, spacing=1, verbose=False
    ).solve(geo, nest_sheets.from_size(200, 150, count=2))


def owner(result, label):
    parts = [
        part
        for group in result.placed_polylines()
        if group["sheet_id"] == label["sheet_id"]
        for part in group["parts"]
        if part["part_index"] == label["part_index"]
    ]
    middle = Polygon([p[:2] for p in _box(label)])

    return [shape(part) for part in parts if shape(part).covers(middle)]


def _box(label):
    """Corners of the text on the sheet."""
    frame = label["frame"]
    local = [frame.to_local_coordinates(p) for stroke in label["polylines"] for p in stroke.points]
    (x0, x1), (y0, y1) = ((min(v), max(v)) for v in ([p.x for p in local], [p.y for p in local]))
    assert (x0 + x1, y0 + y1) == pytest.approx((0, 0), abs=1e-6)
    x1, y1 = max(x1, 0.01), max(y1, 0.01)  # a 1 may be a single line

    return [
        frame.point + frame.xaxis * u + frame.yaxis * v
        for u, v in ((-x1, -y1), (x1, -y1), (x1, y1), (-x1, y1))
    ]


def test_every_part_gets_its_number(result):
    labels = part_labels(result)
    assert [label["text"] for label in labels] == ["0.0", "0.1", "1.0", "1.1", "1.2", "2"]
    assert [(label["part_index"], label["sheet_id"]) for label in labels] == [
        (p["part_index"], p["sheet_id"]) for p in result.placed
    ]

    for label in labels:
        assert len(owner(result, label)) == 1, label["text"]
        assert label["height"] > 0
        assert label["frame"].xaxis.x == pytest.approx(math.cos(label["angle"]))
        assert label["frame"].xaxis.y == pytest.approx(math.sin(label["angle"]))
        assert label["frame"].zaxis.z == pytest.approx(1)  # not mirrored, although parts are


def test_names_and_heights(result):
    labels = part_labels(result, names=["FRAME", "", "PLATE"], height=5)
    assert [label["text"] for label in labels] == ["FRAME", "FRAME", "PLATE"]
    assert max(label["height"] for label in labels) == pytest.approx(5)

    for label in labels:
        assert len(owner(result, label)) == 1

    with pytest.raises(ValueError, match="2 names for 3 parts"):
        part_labels(result, names=["A", "B"])

    with pytest.raises(ValueError):
        part_labels(result, height=-1)


def test_parts_without_room(result):
    with pytest.warns(UserWarning, match="no room .* on: LONG NAME"):
        labels = part_labels(result, names=["LONG NAME", "B", "C"], height=20, min_height=20)

    assert {label["text"] for label in labels} <= {"B", "C"}


def test_parts_that_were_not_placed_get_no_label():
    geo = nest_geo()
    geo.add_part(rect(300, 300))
    geo.add_part(rect(30, 30), copies=2)
    result = opennest(generations=2, verbose=False).solve(geo, nest_sheets.from_size(100, 100))
    assert [label["text"] for label in part_labels(result)] == ["1.0", "1.1"]


def test_clear_of_attached_lines():
    geo = nest_geo()
    line = Line([0, 20, 0], [100, 20, 0])  # through the middle, where the label would be
    geo.add_part(rect(100, 40), attributes=[line])
    result = opennest(generations=2, verbose=False).solve(geo, nest_sheets.from_size(120, 120))
    label = part_labels(result, height=8)[0]
    drawn = result.placed_polylines()[0]["parts"][0]["attributes"][0]
    assert (
        LineString([drawn.start[:2], drawn.end[:2]]).distance(Polygon([p[:2] for p in _box(label)]))
        > 0
    )


def test_unit_of_the_model():
    labels = {}

    for unit in (1, 0.001):
        geo = nest_geo()
        geo.add_part(rect(100 * unit, 40 * unit))
        result = opennest(generations=2, verbose=False).solve(
            geo, nest_sheets.from_size(120 * unit, 120 * unit)
        )
        labels[unit] = part_labels(result)[0]["height"]

    assert labels[0.001] == pytest.approx(0.001 * labels[1])

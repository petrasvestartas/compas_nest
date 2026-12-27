"""Surfaces laid flat, compared with the exact sizes. Surfaces are given as data, so no geometry backend is needed."""

import json
import math
from pathlib import Path

import pytest
from compas.data import json_dumps
from compas.data import json_loads
from compas.geometry import PlanarRegion
from compas.geometry import Point
from compas.geometry import Polygon
from compas.geometry import Polyline
from shapely.geometry import LineString
from shapely.geometry import Polygon as Shape

from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest import unroll

VAULT = Path(__file__).parent.parent / "data" / "cross_vault.json"


def surface(rows, weights=None):
    """A surface with control points in rows along v, each row along u, quadratic along u if a row has three points."""
    degree_u, degree_v = len(rows[0]) - 1, len(rows) - 1

    return {
        "control_points": rows,
        "weights": weights or [[1.0] * len(row) for row in rows],
        "knots_u": [0.0, 1.0],
        "knots_v": [0.0, 1.0],
        "mults_u": [degree_u + 1] * 2,
        "mults_v": [degree_v + 1] * 2,
        "degree_u": degree_u,
        "degree_v": degree_v,
        "is_periodic_u": False,
        "is_periodic_v": False,
    }


ARC = [math.sqrt(0.5) if i == 1 else 1.0 for i in range(3)]  # weights of a quarter circle


def quarter(r, y0, y1):
    """A quarter of a cylinder round the y axis."""
    return surface([[[r, y, 0], [r, y, r], [0, y, r]] for y in (y0, y1)], [ARC, ARC])


def shape(part):
    return Shape(
        [p[:2] for p in part["outline"]], [[p[:2] for p in hole] for hole in part["holes"]]
    )


@pytest.mark.parametrize("unit", [1, 0.001])
def test_cylinder(unit):
    result = unroll([quarter(200 * unit, 0, 300 * unit)])
    assert len(result.parts) == 1 and result.parts[0]["faces"] == [0]
    assert len(result.parts[0]["outline"]) == 5  # a rectangle, closed
    exact = 100 * math.pi * 300 * unit**2
    assert shape(result.parts[0]).area == pytest.approx(exact, rel=1e-6)
    assert result.area == pytest.approx(exact, rel=1e-6)
    assert result.length_error < 1e-5 and result.area_error < 1e-5


def test_box_of_polygons():
    corners = [[x, y, z] for z in (0, 30) for x, y in ((0, 0), (50, 0), (50, 20), (0, 20))]
    faces = [
        Polygon([corners[i] for i in face])
        for face in (
            (0, 1, 2, 3),
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (1, 2, 6, 5),
            (2, 3, 7, 6),
            (3, 0, 4, 7),
        )
    ]
    whole = unroll(faces)
    assert len(whole.parts) == 1 and sorted(whole.parts[0]["faces"]) == list(range(6))
    assert len(whole.parts[0]["creases"]) == 5
    assert shape(whole.parts[0]).area == pytest.approx(2 * (50 * 20 + 50 * 30 + 20 * 30))
    alone = unroll(faces, joints=[])
    assert len(alone.parts) == 6 and not any(part["creases"] for part in alone.parts)
    pair = unroll(faces, joints=[(3, 0), (1, 1)])
    assert sorted(part["faces"] for part in pair.parts) == [[0, 3], [1], [2], [4], [5]]


def test_arch_on_a_floor():
    # the ends of the arc are also those of an edge of the floor: only the straight edge is a crease
    floor = Polyline([[200, 0, 0], [200, 300, 0], [500, 300, 0], [500, 0, 0], [200, 0, 0]])
    wall = Polygon([[0, 0, 200], [200, 0, 0], [200, 0, 200]])
    result = unroll([quarter(200, 0, 300), floor, wall])
    assert sorted(part["faces"] for part in result.parts) == [[0, 1], [2]]
    joined = next(part for part in result.parts if len(part["faces"]) == 2)
    assert [LineString([p[:2] for p in line]).length for line in joined["creases"]] == [
        pytest.approx(300)
    ]
    assert shape(joined).area == pytest.approx(100 * math.pi * 300 + 300 * 300, rel=1e-6)


def test_curved_crease():
    # a cylinder folded along the plane y = x / 2: what lies behind the plane is mirrored by it
    arc = [[200, 100, 0], [200, 100, 200], [0, 0, 200]]
    front = [[x, -300, z] for x, _, z in arc]
    mirrored = []

    for x, y, z in [[x, 400, z] for x, _, z in arc]:
        off = 2 * (0.5 * x - y) / 1.25  # across the plane
        mirrored.append([x - 0.5 * off, y + off, z])

    result = unroll([surface([arc, front], [ARC, ARC]), surface([arc, mirrored], [ARC, ARC])])
    assert [part["faces"] for part in result.parts] == [[0, 1]]
    crease = LineString([p[:2] for p in result.parts[0]["creases"][0]])
    ellipse = [
        (200 * math.cos(a), 100 * math.cos(a), 200 * math.sin(a))
        for a in [math.pi / 2 * i / 2000 for i in range(2001)]
    ]
    assert crease.length == pytest.approx(sum(map(math.dist, ellipse, ellipse[1:])), rel=1e-5)
    assert crease.length > 1.001 * math.dist(
        crease.coords[0], crease.coords[-1]
    )  # still curved when flat
    assert shape(result.parts[0]).area == pytest.approx(result.area, rel=1e-5)


def test_hole():
    square = [[0, 0, 0], [0, 100, 0], [0, 100, 100], [0, 0, 100]]
    hole = [[0, 40, 40], [0, 60, 40], [0, 60, 60], [0, 40, 60]]
    part = unroll([PlanarRegion(square, holes=[hole])]).parts[0]
    assert len(part["holes"]) == 1
    assert shape(part).area == pytest.approx(100 * 100 - 20 * 20)


@pytest.mark.skipif(not VAULT.exists(), reason="the source distribution has no data")
def test_vault_goes_on_a_sheet():
    vault = [item["data"] for item in json.loads(VAULT.read_text(encoding="utf-8"))]
    flat = unroll(vault)
    assert [len(part["faces"]) for part in flat.parts] == [1, 1, 1, 1]
    assert flat.area / 1e6 == pytest.approx(219.27, abs=0.01)
    assert sum(shape(part).area for part in flat.parts) == pytest.approx(
        flat.area, rel=5e-5
    )  # outlines are off by up to 1e-5 of the size of the model
    assert max(flat.length_error, flat.area_error) < 1e-5
    geo = nest_geo()

    for part in unroll(vault, tolerance=5).parts:
        geo.add_part(part["outline"], holes=part["holes"], attributes=[*part["creases"]])

    assert (
        len(
            opennest(generations=2, verbose=False)
            .solve(geo, nest_sheets.from_size(27000, 15000, count=2))
            .placed
        )
        == 4
    )


def test_surface_that_bends_in_two_directions():
    bowl = surface(
        [
            [[x, y, 0.004 * (x - 50) ** 2 + 0.004 * (y - 50) ** 2] for x in (0, 50, 100)]
            for y in (0, 50, 100)
        ]
    )

    with pytest.raises(ValueError, match="face 1 bends in two directions"):
        unroll([quarter(200, 0, 300), bowl])


def test_surface_that_is_nearly_flat():
    slight = surface(
        [
            [[0, y, 0], [100, y, 60 + bulge], [200, y, 0]]
            for y, bulge in ((0, 0), (100, 2), (200, 0))
        ]
    )

    with pytest.warns(UserWarning, match="face 0 bends a little"):
        result = unroll([slight])

    assert len(result.parts) == 1
    assert 0 < max(result.length_error, result.area_error) < 0.01


def test_unusable_input():
    with pytest.raises(ValueError, match="face 0 cannot be used"):
        unroll([Polygon([[0, 0, 0], [100, 0, 0], [100, 100, 40], [0, 100, 0]])])

    broken = quarter(200, 0, 300)
    broken["mults_u"] = [3, 2]

    with pytest.raises(ValueError):
        unroll([broken])

    with pytest.raises(ValueError, match="joints"):
        unroll([quarter(200, 0, 300)], joints=[(0, 1)])

    with pytest.raises(ValueError, match="tolerance"):
        unroll([quarter(200, 0, 300)], tolerance=0)

    assert unroll([]).parts == []


def test_tolerance_and_data():
    leaf = surface(
        [
            [[200, 0, 0], [200, 0, 200], [0, 0, 200]],
            [[200, 300, 0], [200, 100, 200], [0, 200, 200]],
        ],
        [ARC, ARC],
    )
    fine, coarse = unroll([leaf]), unroll([leaf], tolerance=0.5)
    assert len(coarse.parts[0]["outline"]) < len(fine.parts[0]["outline"])
    copy = json_loads(json_dumps(fine))
    assert copy.parts[0]["outline"] == fine.parts[0]["outline"] and copy.area == fine.area


def test_nurbs_surface_of_compas():
    pytest.importorskip("compas_occt")
    from compas.geometry import NurbsSurface

    data = quarter(200, 0, 300)
    points = [[Point(*point) for point in row] for row in data["control_points"]]
    result = unroll([NurbsSurface.from_parameters(points, *list(data.values())[1:])])
    assert result.parts[0]["outline"] == unroll([data]).parts[0]["outline"]

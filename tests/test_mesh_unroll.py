"""Meshes laid flat. The algorithm itself is tested in OpenNest, src/cpp/core/tests/mesh_unroll_test.py."""

from collections import Counter

import pytest
from compas.data import json_dumps
from compas.data import json_loads
from compas.datastructures import Mesh
from compas.geometry import Point
from compas.geometry import Polyline
from shapely.geometry import Point as Spot
from shapely.geometry import Polygon as Shape

from compas_nest import mesh_unroll
from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest


def area(piece):
    return Shape(piece["outline"].points, [hole.points for hole in piece["holes"]]).area


def test_solids_open_to_one_net():
    for faces in (4, 6, 8, 12, 20):
        mesh = Mesh.from_polyhedron(faces)
        flat = mesh_unroll(mesh)
        assert len(flat.pieces) == 1
        assert area(flat.pieces[0]) == pytest.approx(sum(mesh.face_area(k) for k in mesh.faces()))
        assert len(flat.pieces[0]["mountains"]) == faces - 1
        assert flat.length_error < 1e-9
        assert {k: flat.mesh.face_area(k) for k in mesh.faces()} == pytest.approx(
            {k: mesh.face_area(k) for k in mesh.faces()}
        )
        numbers = Counter(number for number, _ in flat.pieces[0]["labels"])
        assert set(numbers.values()) == {2} and len(numbers) == mesh.number_of_edges() - faces + 1


def test_limits_and_wishes():
    mesh = Mesh.from_polyhedron(12)
    edge = next(iter(mesh.edges()))
    assert max(len(p["faces"]) for p in mesh_unroll(mesh, max_faces=3).pieces) == 3
    assert len(mesh_unroll(mesh, max_angle=10).pieces) == 12
    assert len(mesh_unroll(mesh, cuts=list(mesh.edges())).pieces) == 12
    assert len(mesh_unroll(mesh, weights={edge: 0.0}).pieces) == 1
    side = mesh.edge_length(edge)
    assert all(p["fits"] for p in mesh_unroll(mesh, sheet=(3 * side, 2 * side)).pieces)


def test_flatten():
    mesh = Mesh.from_meshgrid(nx=10, dx=10)

    for vertex in mesh.vertices():
        x, y, _ = mesh.vertex_coordinates(vertex)
        mesh.vertex_attribute(vertex, "z", 0.05 * (x - 5) * (y - 5))

    soft = mesh_unroll(mesh, flatten=True)
    assert len(soft.pieces) == 1 and soft.length_error > 0.01
    limited = mesh_unroll(mesh, flatten=True, max_stretch=0.01)
    assert len(limited.pieces) > 1 and limited.length_error <= 0.01


def test_lines_and_points_go_along():
    mesh = Mesh.from_polyhedron(6)
    low, high = (sorted(mesh.vertices_attribute("x"))[k] for k in (0, -1))
    side = high - low
    ring = Polyline([[high, 0, 0], [0, high, 0], [low, 0, 0], [0, low, 0], [high, 0, 0]])
    flat = mesh_unroll(mesh, lines=[ring], points=[Point(0, 0, high)])
    lines = [line for piece in flat.pieces for line in piece["lines"]]
    points = [point for piece in flat.pieces for point in piece["points"]]
    assert sum(line.length for _, line in lines) == pytest.approx(4 * side, rel=1e-3)
    assert [number for number, _ in points] == [0]
    net = Shape(flat.pieces[0]["outline"].points)
    assert net.contains(Spot(points[0][1].x, points[0][1].y))


def test_pieces_can_be_nested_and_saved():
    flat = json_loads(json_dumps(mesh_unroll(Mesh.from_polyhedron(20), max_faces=5)))
    geo = nest_geo()

    for piece in flat.pieces:
        geo.add_part(piece["outline"], holes=piece["holes"], attributes=[*piece["mountains"]])

    result = opennest(generations=2, verbose=False).solve(geo, nest_sheets.from_size(20, 20))
    assert len(result.placed) == len(flat.pieces) >= 4


def test_shapes():
    mesh = Mesh.from_polyhedron(20).subdivided("tri")
    free = mesh_unroll(mesh)
    strips = mesh_unroll(mesh, shape="straight")
    assert len(strips.pieces) > len(free.pieces) and not strips.tries
    best = mesh_unroll(mesh, shape="best", sheet=(3, 2))
    taken = [t for t in best.tries if t["taken"]]
    assert len(best.tries) == 16 and len(taken) == 1
    assert taken[0]["pieces"] == len(best.pieces) and all(p["fits"] for p in best.pieces)


def test_wrong_input():
    mesh = Mesh.from_polyhedron(6)

    for options in (
        {"max_faces": 0},
        {"max_stretch": -1.0},
        {"sheet": (0, 1)},
        {"order": "first"},
        {"shape": "round"},
        {"shape": "best"},
        {"straightness": 2.0},
        {"cuts": [(0, 99)]},
        {"weights": {(0, 1): -1.0}},
    ):
        with pytest.raises(ValueError):
            mesh_unroll(mesh, **options)


def test_stripes_and_flaps():
    mesh = Mesh.from_meshgrid(nx=12, dx=10)

    for vertex in mesh.vertices():
        x, y, _ = mesh.vertex_coordinates(vertex)
        mesh.vertex_attribute(vertex, "z", 0.08 * (x - 5) * (y - 5))

    mesh_area = sum(mesh.face_area(key) for key in mesh.faces())

    for direction in ("best", "along", "across", "diagonal"):
        flat = mesh_unroll(mesh, shape="stripes", direction=direction, stripe_width=1.0)
        assert flat.length_error < 1e-6
        assert sorted(f for p in flat.pieces for f in p["faces"]) == list(flat.space.faces())
        assert min(len(p["faces"]) for p in flat.pieces) > 1
        assert sum(map(area, flat.pieces)) == pytest.approx(mesh_area, rel=0.03)

    guide = Polyline([[0, 5, 0], [10, 5, 0]])
    plain = mesh_unroll(mesh, shape="stripes", guides=[guide], stripe_width=1.0)
    glued = mesh_unroll(mesh, shape="stripes", guides=[guide], stripe_width=1.0, flaps="one")
    assert not any(p["flap_folds"] for p in plain.pieces)
    assert sum(map(area, glued.pieces)) > 1.1 * sum(map(area, plain.pieces))
    holes: dict = {}
    riveted = mesh_unroll(
        mesh, shape="stripes", guides=[guide], stripe_width=1.0, flaps="one", rivet_size=0.04
    )

    for piece in riveted.pieces:
        for number, point in piece["rivets"]:
            holes.setdefault(number, []).append(point)

    assert holes and all(len(pair) == 2 for pair in holes.values())
    assert not any(p["rivets"] for p in glued.pieces)
    assert json_loads(json_dumps(glued)).space.number_of_faces() == glued.space.number_of_faces()

    with pytest.raises(ValueError):
        mesh_unroll(mesh, direction="up")

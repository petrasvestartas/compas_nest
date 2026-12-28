"""The path of a leaning tool. The way itself is tested in OpenNest, src/cpp/core/tests/tool_path_test.py."""

import math

import pytest
from compas.geometry import Polyline
from compas.geometry import Rotation
from compas.geometry import Translation

from compas_nest import check_cuts
from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest_collision
from compas_nest import tool_path


def square(low, high):
    points = [[low, low, 0], [high, low, 0], [high, high, 0], [low, high, 0], [low, low, 0]]
    return {"name": "", "outline": Polyline(points), "holes": []}


LOW, HIGH = square(0, 200), square(30, 170)  # leans inwards by 30 on a thickness of 40


def test_leans_along_the_edges():
    moves = tool_path(LOW, HIGH, 40, 10).moves()
    lean = math.atan2(30, 40)
    frames = [frame for move in moves for frame in move.frames]
    assert all(move.ring == 0 for move in moves)
    assert max(math.acos(frame.zaxis.z) for frame in frames) >= lean - 1e-6
    assert min(frame.zaxis.z for frame in frames) > 0


def test_room_is_larger_where_the_tool_leans_out():
    room = tool_path(HIGH, LOW, 40, 10).room["outline"]
    assert room.is_closed
    assert max(p.x for p in room.points) > 200


def test_moves_with_the_plate():
    path = tool_path(LOW, HIGH, 40, 10)
    place = Translation.from_vector([500, 20, 0]) * Rotation.from_axis_and_angle([0, 0, 1], 0.7)

    for drawn, placed in zip(path.moves(), path.moves(place)):
        for a, b in zip(drawn.frames, placed.frames):
            assert a.point.transformed(place).distance_to_point(b.point) == pytest.approx(
                0, abs=1e-9
            )
            assert a.zaxis.transformed(place).dot(b.zaxis) == pytest.approx(1)


def test_check_with_both_faces():
    path = tool_path(LOW, HIGH, 40, 10)
    parts = nest_geo()
    parts.add_part(path.room["outline"], path.room["holes"], copies=2)
    solver = opennest_collision(kerf=10, sheet_spacing=10, iterations=300)
    result = solver.solve(parts, nest_sheets.from_size(500, 300))
    assert len(result.placed) == 2
    assert check_cuts(result, paths=[path]).to_change == []

    with pytest.raises(ValueError, match="2 paths for 1 parts"):
        check_cuts(result, paths=[path, path])


def test_faces_that_do_not_belong_together():
    triangle = {"outline": Polyline([[0, 0, 0], [9, 0, 0], [0, 9, 0], [0, 0, 0]]), "holes": []}

    with pytest.raises(ValueError, match="same number of points"):
        tool_path(LOW, triangle, 40, 10)

    with pytest.raises(ValueError):
        tool_path(LOW, HIGH, 0, 10)

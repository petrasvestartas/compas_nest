"""Parts and sheets out of files. The formats themselves are tested in OpenNest, src/cpp/core/tests/polygon_file_test.py."""

import json

import pytest
from compas.data import json_dump
from compas.geometry import Polygon
from compas.geometry import Polyline

from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest import read_polygons

CORNERS = [(0, 0), (10, 0), (10, 10), (0, 10), (2, 2), (4, 2), (4, 4), (2, 4)]
SQUARE, HOLE = [list(p) for p in CORNERS[:4]], [list(p) for p in CORNERS[4:]]
OBJ = (
    "o frame\n" + "".join("v {} {} 0\n".format(*p) for p in CORNERS) + "l 1 2 3 4 1\nl 5 6 7 8 5\n"
)
PLY = (
    "ply\nformat ascii 1.0\nelement vertex 8\nproperty float x\nproperty float y\nproperty float z\n"
    "element face 4\nproperty list uchar int vertex_indices\nend_header\n"
    + "".join("{} {} 0\n".format(*p) for p in CORNERS)
    + "4 0 1 5 4\n4 1 2 6 5\n4 2 3 7 6\n4 3 0 4 7\n"
)
JSON = json.dumps({"parts": [{"name": "frame", "outline": SQUARE, "holes": [HOLE]}]})


def area(polyline):
    return Polygon(polyline.points[:-1]).area


@pytest.mark.parametrize("name, text", [("a.obj", OBJ), ("a.ply", PLY), ("a.json", JSON)])
def test_outline_with_hole(name, text, tmp_path):
    path = tmp_path / name
    path.write_text(text)
    (polygon,) = read_polygons(path)
    assert polygon["name"] == ("" if name == "a.ply" else "frame")
    assert polygon["outline"].is_closed
    assert area(polygon["outline"]) == pytest.approx(100)
    assert [area(hole) for hole in polygon["holes"]] == pytest.approx([4])


def test_polylines_of_compas(tmp_path):
    path = tmp_path / "lines.json"
    json_dump([Polyline([[*p, 0] for p in SQUARE + SQUARE[:1]])] * 2, path)
    assert [area(p["outline"]) for p in read_polygons(path)] == pytest.approx([100, 100])


def test_nest_from_files(tmp_path):
    (tmp_path / "parts.obj").write_text(OBJ)
    (tmp_path / "sheet.json").write_text(json.dumps([[[0, 0], [20, 0], [20, 20], [0, 20]]]))
    parts = nest_geo.from_file(tmp_path / "parts.obj")
    sheets = nest_sheets.from_file(tmp_path / "sheet.json")
    assert len(parts.parts[0]["holes"]) == 1
    assert len(opennest(verbose=False).solve(parts, sheets).placements) == 1


def test_faults_have_a_reason(tmp_path):
    path = tmp_path / "open.obj"
    path.write_text(OBJ.replace("l 1 2 3 4 1", "l 1 2 3 4"))

    with pytest.raises(RuntimeError, match='"frame" has lines that cross or do not close'):
        read_polygons(path)

    with pytest.raises(RuntimeError, match="cannot be opened"):
        read_polygons(tmp_path / "none.obj")

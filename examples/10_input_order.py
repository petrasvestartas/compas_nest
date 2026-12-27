import json
from pathlib import Path

from compas.geometry import Polyline
from compas.geometry import Translation
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest import text_to_polylines
from compas_nest.viewer import add_result
from compas_nest.viewer import show

DATA = Path(__file__).parent.parent / "data"
job = json.loads((DATA / "fixed_order.json").read_text())


def polyline(points):
    return Polyline([[x, y, 0] for x, y in [*points, points[0]]])


# the holes of every part are its number in the list
parts = nest_geo()

for part in job["parts"]:
    holes = [polyline(hole) for hole in part["holes"]]
    parts.add_part(polyline(part["outline"]), holes=holes)

width, height = job["sheets"][0][2]
sheets = nest_sheets.from_size(width, height, count=4)

# one row for every way to treat the order
scene = Scene()

for i, order in enumerate(["off", "loose", "strict"]):
    solver = opennest(
        input_order=order,
        generations=20,
        smart_rotations=True,
        spacing=job["spacing"],
        sheet_spacing=job["edge"],
    )
    result = solver.solve(parts, sheets)
    group = add_result(scene, result, sheets)
    move = Translation.from_vector([0, -1.2 * height * i, 0])
    group.transformation = move

    for line in text_to_polylines(order, height=60):
        line = line.translated([-300, height / 2 - 30, 0])
        scene.add(line, parent=group, color=(0, 0, 0))

show(scene)

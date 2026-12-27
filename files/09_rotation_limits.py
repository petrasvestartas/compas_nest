import json
import math
from pathlib import Path

from compas.geometry import Polyline
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest.viewer import add_result
from compas_nest.viewer import show

DATA = Path(__file__).parent.parent / "data"
job = json.loads((DATA / "rotation_per_part.json").read_text())


def polyline(points):
    return Polyline([[x, y, 0] for x, y in [*points, points[0]]])


# 1 = as drawn, 4 = quarter turns, none = the setting of the solver
parts = nest_geo()

for part in job["parts"]:
    parts.add_part(
        polyline(part["outline"]),
        copies=part["copies"],
        rotations=part["rotations"] or 0,
    )

sheets = nest_sheets()
sheets.add_sheet(polyline(job["sheets"][0]))

solver = opennest(rotations=12, spacing=job["spacing"])
result = solver.solve(parts, sheets)

angles = {}

for place in result.placed:
    limit = parts.parts[place["part_index"]]["rotations"]
    angle = round(math.degrees(place["angle"])) % 360
    angles.setdefault(limit, set()).add(angle)

for limit in sorted(angles):
    print("rotations", limit, "->", sorted(angles[limit]))

scene = Scene()
add_result(scene, result, sheets)
show(scene)

import json
import math
from pathlib import Path

from compas.geometry import Frame
from compas.geometry import Polygon
from compas.geometry import Polyline
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_result
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest import text_to_polylines
from compas_nest.viewer import add_result
from compas_nest.viewer import show

DATA: Path = Path(__file__).parent.parent / "data"
OUTPUT: Path = DATA / "output" / "09_rotation_limits.json"
ROTATIONS: int = 12  # for the parts without their own limit: steps of 30 degrees

# 1. three groups of parts: "fixed" has rotations=1, "limited" has rotations=4, "free" has none and uses ROTATIONS.
# The limit is written on the part
job: dict = json.loads((DATA / "rotation_per_part.json").read_text())


def polyline(points: list) -> Polyline:
    return Polyline([[x, y, 0] for x, y in points + points[:1]])


geo: nest_geo = nest_geo()
for part in job["parts"]:
    outline = polyline(part["outline"])
    limit = part["rotations"] or 0
    center = Polygon(outline.points[:-1]).centroid
    number = text_to_polylines(str(limit), height=50.0, frame=Frame([center.x - 15, center.y - 25, 0], [1, 0, 0], [0, 1, 0]))
    geo.add_part(outline, copies=part["copies"], rotations=limit, attributes=number if limit else [])

sheets: nest_sheets = nest_sheets()
sheets.add_sheet(polyline(job["sheets"][0]))

# 2. nest
result: nest_result = opennest(
    generations=10,
    rotations=ROTATIONS,
    spacing=job["spacing"],
    sheet_spacing=job["edge"],
).solve(geo, sheets)

# 3. check the angle of every placed part
for placement in result.placed:
    part = job["parts"][placement["part_index"]]
    step = 360 / (part["rotations"] or ROTATIONS)
    angle = math.degrees(placement["angle"])
    assert abs(angle - step * round(angle / step)) < 1e-3, "part {part_index} has a wrong angle".format(**placement)

for name in ("fixed", "limited", "free"):
    angles = {round(math.degrees(p["angle"])) % 360 for p in result.placed if job["parts"][p["part_index"]]["group"] == name}
    print("{:8} angles in degrees: {}".format(name, sorted(angles)))

# 4. show the layout in COMPAS Desktop
scene: Scene = Scene("Rotation limits")
add_result(scene, result, sheets)
show(scene)

# 5. save the placed geometry to JSON (full result) and OBJ (outlines + holes)
result.to_json(OUTPUT)
result.to_obj(OUTPUT.with_suffix(".obj"))

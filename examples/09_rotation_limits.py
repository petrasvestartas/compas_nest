import json
import math
from pathlib import Path

from compas.colors import Color
from compas.geometry import Polyline
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_result
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest.viewer import add_result
from compas_nest.viewer import show

DATA: Path = Path(__file__).parent.parent / "data"
OUTPUT: Path = DATA / "output" / "09_rotation_limits.json"
COLORS: dict = {"fixed": Color.from_hex("#C0392B"), "limited": Color.from_hex("#0072B2"), "free": Color.from_hex("#7F7F7F")}
ROTATIONS: int = 12  # for the parts without their own limit: steps of 30 degrees

# 1. three groups of parts: "fixed" has rotations=1, "limited" has rotations=4, "free" has none and uses ROTATIONS
job: dict = json.loads((DATA / "rotation_per_part.json").read_text())


def polyline(points: list) -> Polyline:
    return Polyline([[x, y, 0] for x, y in points + points[:1]])


geo: nest_geo = nest_geo()
for part in job["parts"]:
    geo.add_part(polyline(part["outline"]), copies=part["copies"], rotations=part["rotations"] or 0)

sheets: nest_sheets = nest_sheets()
sheets.add_sheet(polyline(job["sheets"][0]))

# 2. nest. With smart rotations, parts without a limit could also have angles between the 30 degree steps
result: nest_result = opennest(
    generations=10,
    rotations=ROTATIONS,
    smart_rotations=False,
    spacing=job["spacing"],
    sheet_spacing=job["edge"],
).solve(geo, sheets)

# 3. check the angle of every placed part
for placement in result.placed:
    part = job["parts"][placement["part_index"]]
    step = 360 / (part["rotations"] or ROTATIONS)
    angle = math.degrees(placement["angle"])
    assert abs(angle - step * round(angle / step)) < 1e-3, "part {part_index} has a wrong angle".format(**placement)

for name in COLORS:
    angles = {round(math.degrees(p["angle"])) % 360 for p in result.placed if job["parts"][p["part_index"]]["group"] == name}
    print("{:8} angles in degrees: {}".format(name, sorted(angles)))

# 4. show the layout in COMPAS Desktop, one color per group
scene: Scene = Scene("Rotation limits")
add_result(scene, result, sheets, color=lambda placed: COLORS[job["parts"][placed["part_index"]]["group"]])
show(scene)

# 5. save the placed geometry to JSON (full result) and OBJ (outlines + holes)
result.to_json(OUTPUT)
result.to_obj(OUTPUT.with_suffix(".obj"))

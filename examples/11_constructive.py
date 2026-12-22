import math
from pathlib import Path

from compas.colors import Color
from compas.geometry import Polyline
from compas_viewer import Viewer

from compas_nest import nest_geo
from compas_nest import nest_result
from compas_nest import nest_sheets
from compas_nest import opennest_constructive

BLACK: Color = Color.from_hex("#000000")
BLUE: Color = Color.from_hex("#0072B2")
ORANGE: Color = Color.from_hex("#D55E00")
OUTPUT: Path = Path(__file__).parent.parent / "data" / "output" / "11_constructive.json"

# 1. L-shaped parts and trapezoids, two equal sheets
geo: nest_geo = nest_geo()
geo.add_part(
    Polyline([
        [0, 0, 0],
        [40, 0, 0],
        [40, 12, 0],
        [12, 12, 0],
        [12, 30, 0],
        [0, 30, 0],
        [0, 0, 0],
    ]),
    copies=10,
)
geo.add_part(
    Polyline([
        [0, 0, 0],
        [36, 0, 0],
        [22, 16, 0],
        [0, 16, 0],
        [0, 0, 0],
    ]),
    copies=10,
)

sheets: nest_sheets = nest_sheets.from_size(120, 90, count=2)

# 2. nest: parts lie as drawn or turned by 180 degrees, and may be mirrored
result: nest_result = opennest_constructive(
    time_budget_secs=10,
    angles=[0, 180],
    mirror=True,
    spacing=1.0,
    sheet_spacing=2.0,
).solve(geo, sheets)

print("angles in degrees:", sorted({round(math.degrees(p["angle"])) % 360 for p in result.placed}))
print("mirrored parts:", sum(p.get("mirrored", False) for p in result.placed))

# 3. view (mirrored parts orange)
viewer: Viewer = Viewer()
for sheet in sheets.sheets:
    viewer.scene.add(sheet["outline"], linecolor=BLACK, linewidth=2)
for group in result.placed_polylines():
    for part in group["parts"]:
        mirrored = part["transformation"].determinant < 0
        viewer.scene.add(part["outline"], linecolor=ORANGE if mirrored else BLUE, linewidth=2)
viewer.renderer.view = "top"
viewer.show()

# 4. save the placed geometry to JSON (full result) and OBJ (outlines + holes)
result.to_json(OUTPUT)
result.to_obj(OUTPUT.with_suffix(".obj"))

from pathlib import Path

from compas.geometry import Point
from compas.geometry import Polyline
from compas.geometry import centroid_points
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_result
from compas_nest import nest_sheets
from compas_nest import opennest_collision
from compas_nest.viewer import add_result
from compas_nest.viewer import show

OUTPUT: Path = Path(__file__).parent.parent / "data" / "output" / "05_attributes.json"


def centroid(polyline: Polyline) -> Point:
    return Point(*centroid_points(list(polyline.points)[:-1]))


# 1. parts, each carrying a point at its centroid as an attribute (moves with the part)
outlines = [
    Polyline([[0, 0, 0], [30, 0, 0], [30, 12, 0], [0, 12, 0], [0, 0, 0]]),
    Polyline([[0, 0, 0], [20, 0, 0], [20, 20, 0], [0, 20, 0], [0, 0, 0]]),
]

geo: nest_geo = nest_geo()
for outline in outlines:
    geo.add_part(outline, attributes=[centroid(outline)], copies=4)

sheets: nest_sheets = nest_sheets()
sheets.add_sheet(Polyline([[0, 0, 0], [120, 0, 0], [120, 120, 0], [0, 120, 0], [0, 0, 0]]))

# 2. nest
result: nest_result = opennest_collision().solve(geo, sheets)

# 3. show the layout in COMPAS Desktop
scene: Scene = Scene("Nest")
add_result(scene, result, sheets)
show(scene)

# 4. save to JSON (full result, incl. transformed attributes) and OBJ (outlines + holes)
result.to_json(OUTPUT)
result.to_obj(OUTPUT.with_suffix(".obj"))

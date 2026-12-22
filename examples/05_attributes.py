from pathlib import Path

from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Polyline
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_result
from compas_nest import nest_sheets
from compas_nest import opennest_collision
from compas_nest import text_to_polylines
from compas_nest.viewer import add_result
from compas_nest.viewer import show

OUTPUT: Path = Path(__file__).parent.parent / "data" / "output" / "05_attributes.json"


def label(text: str, x: float, y: float) -> list[Polyline]:
    return text_to_polylines(text, height=5.0, frame=Frame([x, y, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]))


# 1. four kinds of parts. Drill points and an engraved letter are attached to each, and move with it
plate: Polyline = Polyline([[0, 0, 0], [34, 0, 0], [34, 14, 0], [0, 14, 0], [0, 0, 0]])
square: Polyline = Polyline([[0, 0, 0], [22, 0, 0], [22, 22, 0], [0, 22, 0], [0, 0, 0]])
gusset: Polyline = Polyline([[0, 0, 0], [28, 0, 0], [28, 6, 0], [6, 28, 0], [0, 28, 0], [0, 0, 0]])
angle: Polyline = Polyline([[0, 0, 0], [30, 0, 0], [30, 10, 0], [10, 10, 0], [10, 26, 0], [0, 26, 0], [0, 0, 0]])

geo: nest_geo = nest_geo()
geo.add_part(plate, attributes=[Point(4, 7, 0), Point(30, 7, 0), *label("A", 15, 5)], copies=6)
geo.add_part(square, attributes=[Point(4, 4, 0), Point(18, 4, 0), Point(18, 18, 0), Point(4, 18, 0), *label("B", 9, 9)], copies=6)
geo.add_part(gusset, attributes=[Point(24, 4, 0), Point(4, 24, 0), *label("C", 6, 6)], copies=6)
geo.add_part(angle, attributes=[Point(26, 5, 0), Point(5, 22, 0), *label("D", 3, 3)], copies=6)

sheets: nest_sheets = nest_sheets.from_size(160, 100)

# 2. nest
result: nest_result = opennest_collision(spacing=1.5).solve(geo, sheets)

# 3. show the layout in COMPAS Desktop
scene: Scene = Scene("Nest")
add_result(scene, result, sheets)
show(scene)

# 4. save to JSON (full result, incl. transformed attributes) and OBJ (outlines + holes)
result.to_json(OUTPUT)
result.to_obj(OUTPUT.with_suffix(".obj"))

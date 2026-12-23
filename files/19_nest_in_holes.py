from compas.geometry import Circle
from compas.geometry import Polyline
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest.viewer import add_result
from compas_nest.viewer import show


def circle(radius):
    points = Circle(radius).to_polygon(n=48).points
    return Polyline([*points, points[0]])


# flanges leave a large hole, good for small parts
parts = nest_geo()
parts.add_part(circle(60), holes=[circle(44)], copies=3)
parts.add_part(circle(30), holes=[circle(20)], copies=5)
parts.add_part(circle(17), copies=9)
parts.add_part(circle(8), copies=24)
sheets = nest_sheets.from_size(280, 260)

result = opennest(spacing=2, verbose=False).solve(parts, sheets)
print(len(result.placed), "of", len(result.placements), "parts")

scene = Scene()
add_result(scene, result, sheets)
show(scene)

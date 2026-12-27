from compas.geometry import Point
from compas.geometry import Polyline
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest_collision
from compas_nest import text_to_polylines
from compas_nest.viewer import add_result
from compas_nest.viewer import show


def outline(*points):
    return Polyline([[x, y, 0] for x, y in [*points, points[0]]])


def marks(letter, x, y, *holes):
    """A letter to engrave, and points to drill."""
    text = text_to_polylines(letter, height=5)
    drill = [Point(*hole, 0) for hole in holes]

    return [*[line.translated([x, y, 0]) for line in text], *drill]


plate = outline((0, 0), (34, 0), (34, 14), (0, 14))
square = outline((0, 0), (22, 0), (22, 22), (0, 22))
gusset = outline((0, 0), (28, 0), (28, 6), (6, 28), (0, 28))

parts = nest_geo()
drill = marks("A", 15, 5, (4, 7), (30, 7))
parts.add_part(plate, attributes=drill, copies=8)
drill = marks("B", 9, 9, (4, 4), (18, 4), (18, 18), (4, 18))
parts.add_part(square, attributes=drill, copies=8)
drill = marks("C", 6, 6, (24, 4), (4, 24))
parts.add_part(gusset, attributes=drill, copies=8)
sheets = nest_sheets.from_size(160, 100)

result = opennest_collision(spacing=1.5).solve(parts, sheets)

scene = Scene()
add_result(scene, result, sheets)
show(scene)

from compas.geometry import Line
from compas.geometry import Polyline
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest.viewer import add_result
from compas_nest.viewer import show


def outline(*points):
    return Polyline([[x, y, 0] for x, y in [*points, points[0]]])


parts = nest_geo()

# the grain runs along x: these boards may only make half turns
for width, height, copies in [(230, 24, 4), (120, 45, 4), (32, 70, 6)]:
    board = outline((0, 0), (width, 0), (width, height), (0, height))
    lines = range(6, height - 4, 6)
    grain = [Line([5, y, 0], [width - 5, y, 0]) for y in lines]
    parts.add_part(board, attributes=grain, copies=copies, rotations=2)

# brackets turn freely
parts.add_part(outline((0, 0), (40, 0), (0, 25)), copies=12)
sheets = nest_sheets.from_size(320, 250)

result = opennest(spacing=2, generations=30).solve(parts, sheets)

scene = Scene()
add_result(scene, result, sheets)
show(scene)

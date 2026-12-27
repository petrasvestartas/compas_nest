import math

from compas.geometry import Polyline
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest.viewer import add_result
from compas_nest.viewer import show


def outline(*points):
    return Polyline([[x, y, 0] for x, y in [*points, points[0]]])


# 1250 long, and the sheet only 1200: it fits at 22 to 35 degrees
beam = outline((0, 0), (1250, 0), (1250, 100), (0, 100))
parts = nest_geo()
parts.add_part(beam)
parts.add_part(outline((0, 0), (300, 0), (0, 200)), copies=6)
sheets = nest_sheets.from_size(1200, 800)

result = opennest(spacing=10, smart_rotations=True).solve(parts, sheets)
print("beam at", round(math.degrees(result.placed[0]["angle"]), 1))

scene = Scene()
add_result(scene, result, sheets)
show(scene)

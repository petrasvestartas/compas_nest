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


def leaf(length, width):
    xy = [(i / 12, math.sin(math.pi * i / 12)) for i in range(13)]
    xy += [(x, -y) for x, y in xy[-2:0:-1]]

    return outline(*[(length * x, width * y) for x, y in xy])


parts = nest_geo()
parts.add_part(leaf(80, 12), copies=12)
parts.add_part(leaf(50, 14), copies=10)
parts.add_part(leaf(30, 8), copies=14)

# two offcuts first, then a new sheet
step = outline(
    (0, 0), (160, 0), (160, 60), (90, 60), (70, 140), (0, 140)
)
wedge = outline((180, 0), (290, 0), (265, 140), (200, 125))
new = outline((310, 0), (470, 0), (470, 140), (310, 140))
sheets = nest_sheets()

for sheet in (step, wedge, new):
    sheets.add_sheet(sheet)

result = opennest(spacing=2, generations=30).solve(parts, sheets)

scene = Scene()
add_result(scene, result, sheets)
show(scene)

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
parts.add_part(outline((0, 0), (30, 0), (30, 12), (0, 12)), copies=8)
parts.add_part(
    outline((0, 0), (20, 0), (20, 20), (0, 20)),
    holes=[outline((6, 6), (14, 6), (14, 14), (6, 14))],
    copies=6,
)
parts.add_part(outline((0, 0), (22, 0), (0, 22)), copies=10)
angle = outline((0, 0), (26, 0), (26, 8), (8, 8), (8, 22), (0, 22))
parts.add_part(angle, copies=8)

sheets = nest_sheets()
sheets.add_sheet(
    outline((0, 0), (160, 0), (160, 100), (0, 100)),
    holes=[outline((70, 40), (90, 40), (90, 60), (70, 60))],
)

solver = opennest(generations=20, rotations=8, spacing=1, seed=7)
result = solver.solve(parts, sheets)

scene = Scene()
add_result(scene, result, sheets)
show(scene)

from compas.geometry import Polyline
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest import part_labels
from compas_nest.viewer import add_result
from compas_nest.viewer import show


def outline(*points):
    return Polyline([[x, y, 0] for x, y in [*points, points[0]]])


parts = nest_geo()
parts.add_part(
    outline((0, 0), (70, 0), (70, 50), (0, 50)),
    holes=[outline((15, 12), (55, 12), (55, 38), (15, 38))],
    copies=2,
)
parts.add_part(outline((0, 0), (60, 0), (0, 40)), copies=6)
angle = outline((0, 0), (50, 0), (50, 14), (14, 14), (14, 45), (0, 45))
parts.add_part(angle, copies=5)
parts.add_part(outline((0, 0), (34, 0), (34, 12), (0, 12)), copies=6)
names = ["FRAME", "GUSSET", "ANGLE", "BAR"]
sheets = nest_sheets.from_size(220, 150)

result = opennest(spacing=2).solve(parts, sheets)
labels = part_labels(result, names=names)

scene = Scene()
add_result(scene, result, sheets, labels=labels)
show(scene)

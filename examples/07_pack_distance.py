from compas.geometry import Polyline
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import pack
from compas_nest.viewer import add_result
from compas_nest.viewer import show


def outline(*points):
    return Polyline([[x, y, 0] for x, y in [*points, points[0]]])


parts = nest_geo()
parts.add_part(outline((0, 0), (30, 0), (30, 12), (0, 12)), copies=8)
parts.add_part(
    outline((0, 0), (20, 0), (20, 20), (0, 20)),
    holes=[outline((6, 6), (14, 6), (14, 14), (6, 14))],
    copies=8,
)
parts.add_part(outline((0, 0), (22, 0), (0, 22)), copies=8)
angle = outline((0, 0), (26, 0), (26, 8), (8, 8), (8, 22), (0, 22))
parts.add_part(angle, copies=8)

result = pack(parts, max_width=200, gap_x=3, gap_y=3)

scene = Scene()
add_result(scene, result)
show(scene)

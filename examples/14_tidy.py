from compas.geometry import Polyline
from compas.geometry import Translation
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest.viewer import add_result
from compas_nest.viewer import show


def outline(*points):
    return Polyline([[x, y, 0] for x, y in [*points, points[0]]])


parts = nest_geo()
parts.add_part(outline((0, 0), (50, 0), (0, 35)), copies=12)
parts.add_part(outline((0, 0), (40, 0), (40, 20), (0, 20)), copies=6)
parts.add_part(outline((0, 0), (50, 0), (40, 20), (10, 20)), copies=6)
sheets = nest_sheets.from_size(200, 150)

loose = opennest(tidy=False).solve(parts, sheets)
tidy = opennest().solve(parts, sheets)

scene = Scene()
add_result(scene, loose, sheets, name="tidy=False")
below = add_result(scene, tidy, sheets, name="tidy=True")
below.transformation = Translation.from_vector([0, -165, 0])
show(scene)

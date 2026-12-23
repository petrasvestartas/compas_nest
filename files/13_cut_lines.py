from compas.geometry import Polyline
from compas.geometry import Translation
from compas.scene import Scene

from compas_nest import cut_lines
from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest.viewer import add_cut_lines
from compas_nest.viewer import show


def outline(*points):
    return Polyline([[x, y, 0] for x, y in [*points, points[0]]])


parts = nest_geo()
parts.add_part(outline((0, 0), (40, 0), (40, 20), (0, 20)), copies=8)
parts.add_part(outline((0, 0), (40, 0), (0, 30)), copies=6)
parts.add_part(outline((0, 0), (50, 0), (40, 20), (10, 20)), copies=4)
parts.add_part(outline((0, 0), (20, 0), (20, 20), (0, 20)), copies=4)
sheets = nest_sheets.from_size(130, 150)

# without a distance the parts touch
solver = opennest(generations=20, rotations=4, seed=2, verbose=False)
result = solver.solve(parts, sheets)

cuts = cut_lines(result, sheets=sheets)
print("{:.0%} less to cut".format(cuts.saved))
print("starts", cuts.starts_after, "instead of", cuts.starts_before)

scene = Scene()
add_cut_lines(scene, cuts, result=result, sheets=sheets)
right = add_cut_lines(scene, cuts, sheets=sheets)
right.transformation = Translation.from_vector([143, 0, 0])
show(scene)

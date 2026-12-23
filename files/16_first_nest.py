from compas.geometry import Polyline
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest.viewer import add_result
from compas_nest.viewer import show

gusset = Polyline([[0, 0, 0], [50, 0, 0], [0, 40, 0], [0, 0, 0]])
bar = Polyline(
    [[0, 0, 0], [60, 0, 0], [40, 25, 0], [0, 25, 0], [0, 0, 0]]
)

parts = nest_geo()
parts.add_part(gusset, copies=10)
parts.add_part(bar, copies=9)
sheets = nest_sheets.from_size(200, 160)

result = opennest(spacing=2).solve(parts, sheets)

scene = Scene()
add_result(scene, result, sheets)
show(scene)

from compas.geometry import Polyline
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest_constructive
from compas_nest import text_to_polylines
from compas_nest.viewer import add_result
from compas_nest.viewer import show


def outline(*points):
    return Polyline([[x, y, 0] for x, y in [*points, points[0]]])


# the letter R shows how a part lies
letter = text_to_polylines("R", height=7)
letter = [line.translated([4, 3, 0]) for line in letter]

angle = outline((0, 0), (40, 0), (40, 12), (12, 12), (12, 30), (0, 30))
wedge = outline((0, 0), (36, 0), (22, 16), (0, 16))
parts = nest_geo()
parts.add_part(angle, attributes=letter, copies=13)
parts.add_part(wedge, attributes=letter, copies=13)
sheets = nest_sheets.from_size(200, 120)

solver = opennest_constructive(
    time_budget_secs=10, angles=[0, 180], mirror=True, spacing=1
)
result = solver.solve(parts, sheets)
mirrored = [p for p in result.placed if p.get("mirrored")]
print(len(mirrored), "parts are mirrored")

scene = Scene()
add_result(scene, result, sheets)
show(scene)

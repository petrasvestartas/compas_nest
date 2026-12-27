from compas.geometry import Polyline
from compas.geometry import Translation
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest import opennest_collision
from compas_nest import opennest_constructive
from compas_nest import text_to_polylines
from compas_nest.viewer import add_result
from compas_nest.viewer import show


def outline(*points):
    return Polyline([[x, y, 0] for x, y in [*points, points[0]]])


hook = outline((0, 0), (60, 0), (60, 15), (15, 15), (15, 45), (0, 45))
shield = outline((0, 0), (40, 0), (50, 25), (20, 40), (-5, 20))
parts = nest_geo()
parts.add_part(hook, copies=9)
parts.add_part(shield, copies=7)
parts.add_part(outline((0, 0), (45, 0), (0, 30)), copies=10)
sheets = nest_sheets.from_size(150, 330)
settings = {"spacing": 2, "time_budget_secs": 10, "verbose": False}

scene = Scene()
solvers = [opennest, opennest_collision, opennest_constructive]

for i, solver in enumerate(solvers):
    result = solver(**settings).solve(parts, sheets)
    print(solver.__name__, "placed", len(result.placed), "parts")
    group = add_result(scene, result, sheets)
    group.transformation = Translation.from_vector([200 * i, 0, 0])

    for line in text_to_polylines(solver.__name__, height=9):
        scene.add(
            line.translated([0, 340, 0]), parent=group, color=(0, 0, 0)
        )

show(scene)

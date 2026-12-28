from pathlib import Path

from compas.data import json_dump
from compas.scene import Scene

from compas_nest import check_cuts
from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest_collision
from compas_nest import part_labels
from compas_nest import read_polygons
from compas_nest import tool_path
from compas_nest.viewer import add_result
from compas_nest.viewer import add_tool_moves
from compas_nest.viewer import show

DATA = Path(__file__).parent.parent / "data"
THICKNESS = 40  # mm
DIAMETER = 16  # mm, of the tool

# 1. both faces of the timber plates of the Annen arch (IBOIS, EPFL)
below = read_polygons(DATA / "annen_below.json")
above = read_polygons(DATA / "annen_above.json")

# 2. the way of the leaning tool, and the room it needs on the sheet
paths = [
    tool_path(low, high, THICKNESS, DIAMETER)
    for low, high in zip(below, above)
]
parts = nest_geo()

for path in paths:
    parts.add_part(path.room["outline"], path.room["holes"])

# 3. nest: a cut between two plates, both sheets at once
sheets = nest_sheets.from_size(5000, 2000)
solver = opennest_collision(
    kerf=DIAMETER, sheet_spacing=DIAMETER, fit_mode=2
)
result = solver.solve(parts, sheets)

# 4. the path on the sheets: tips of the tool, z axis to its holder
moves = []

for placement in result.placed:
    path = paths[placement["part_index"]]
    moves += path.moves(result.transformation(placement))

json_dump([move.frames for move in moves], "annen_path.json")

# 5. check: does the leaning tool damage a neighbour or leave material
print(check_cuts(result, paths=paths))

scene = Scene()
add_result(
    scene, result, sheets, labels=part_labels(result, height=150)
)
add_tool_moves(scene, moves)
show(scene)

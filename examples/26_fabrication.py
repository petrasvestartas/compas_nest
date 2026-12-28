from pathlib import Path

from compas.data import json_dump
from compas.geometry import Translation
from compas.scene import Scene

from compas_nest import check_cuts
from compas_nest import cut_lines
from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest_collision
from compas_nest import part_labels
from compas_nest.viewer import add_cut_lines
from compas_nest.viewer import add_result
from compas_nest.viewer import show

DATA = Path(__file__).parent.parent / "data"
TOOL = 16  # mm, the width of the cut

# 1. timber plates of the Annen arch. Research: IBOIS, EPFL
parts = nest_geo.from_file(DATA / "annen_plates.json")

# 2. nest: a cut between two plates, both sheets at once
sheets = nest_sheets.from_size(5000, 2000)
solver = opennest_collision(kerf=TOOL, sheet_spacing=10, fit_mode=2)
result = solver.solve(parts, sheets)

# 3. the path of the tool, and a number to engrave on every plate
cuts = cut_lines(result)
labels = part_labels(result, height=150)

# 4. check: damaged plates, corners the tool cannot reach
print(check_cuts(result, lines=cuts.polylines))

# 5. one list for each tool
engraving = [line for label in labels for line in label["polylines"]]
job = {"engrave": engraving, "cut": cuts.polylines}
json_dump(job, "annen_job.json")

scene = Scene()
add_result(scene, result, sheets, labels=labels)
path = add_cut_lines(scene, cuts, sheets=result.sheets)
path.transformation = Translation.from_vector([0, -2300, 0])
show(scene)

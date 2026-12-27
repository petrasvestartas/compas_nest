from pathlib import Path

from compas.data import json_dump
from compas.geometry import Translation
from compas.scene import Scene

from compas_nest import check_cuts
from compas_nest import cut_lines
from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest import part_labels
from compas_nest import read_polygons
from compas_nest.viewer import add_cut_lines
from compas_nest.viewer import add_result
from compas_nest.viewer import show

DATA = Path(__file__).parent.parent / "data"
TOOL = 8  # mm, the width of the cut

# 1. panels of a kitchen, with the grain along x
parts = nest_geo()

for panel in read_polygons(DATA / "kitchen.json"):
    parts.add_part(panel["outline"], panel["holes"], grain=0)

# 2. nest: one cut between two panels, 10 mm to the edge
boards = nest_sheets.from_size(2800, 2070, grain=0)
solver = opennest(kerf=TOOL, sheet_spacing=10, verbose=False)
result = solver.solve(parts, boards)

# 3. the path of the tool, and a number to engrave on every panel
cuts = cut_lines(result)
labels = part_labels(result, height=130)
print("{:.0%} less to cut".format(cuts.saved))

# 4. check before cutting
print(check_cuts(result, lines=cuts.polylines))

# 5. one list for each tool
engraving = [line for label in labels for line in label["polylines"]]
job = {"engrave": engraving, "cut": cuts.polylines}
json_dump(job, "kitchen_job.json")

scene = Scene()
add_result(scene, result, boards, labels=labels)
path = add_cut_lines(scene, cuts, sheets=result.sheets)
path.transformation = Translation.from_vector([0, -2400, 0])
show(scene)

from pathlib import Path

from compas.data import json_dump
from compas.geometry import Polyline
from compas.geometry import Translation
from compas.scene import Scene

from compas_nest import cut_lines
from compas_nest import cut_result
from compas_nest import nest_geo
from compas_nest import nest_result
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest.viewer import add_cut_lines
from compas_nest.viewer import show

OUTPUT: Path = Path(__file__).parent.parent / "data" / "output" / "13_cut_lines.json"
WIDTH, HEIGHT = 130.0, 150.0

# 1. parts with long straight edges: rectangles, triangles, trapezoids and squares
geo: nest_geo = nest_geo()
geo.add_part(Polyline([[0, 0, 0], [40, 0, 0], [40, 20, 0], [0, 20, 0], [0, 0, 0]]), copies=8)
geo.add_part(Polyline([[0, 0, 0], [40, 0, 0], [0, 30, 0], [0, 0, 0]]), copies=6)
geo.add_part(Polyline([[0, 0, 0], [50, 0, 0], [40, 20, 0], [10, 20, 0], [0, 0, 0]]), copies=4)
geo.add_part(Polyline([[0, 0, 0], [20, 0, 0], [20, 20, 0], [0, 20, 0], [0, 0, 0]]), copies=4)

sheets: nest_sheets = nest_sheets.from_size(WIDTH, HEIGHT)

# 2. nest without a distance, so that the parts touch
result: nest_result = opennest(generations=20, rotations=4, placement_type=1, spacing=0, sheet_spacing=0, seed=2).solve(geo, sheets)

# 3. every shared line once, and nothing on the edge of the sheet
cut: cut_result = cut_lines(result, sheets=sheets)
print("length: {:.0f} instead of {:.0f}, {:.0%} saved".format(cut.length_after, cut.length_before, cut.saved))
print("of that on the sheet edge: {:.0f}".format(cut.sheet_edge))
print("starts: {} instead of {}".format(cut.starts_after, cut.starts_before))

# 4. show in COMPAS Desktop: on the left the parts with the shared lines, on the right what is cut
scene: Scene = Scene("Cut lines")
add_cut_lines(scene, cut, result=result, sheets=sheets, name="Parts and shared lines")
alone = add_cut_lines(scene, cut, sheets=sheets, name="Cut lines alone")
alone.transformation = Translation.from_vector([WIDTH * 1.1, 0.0, 0.0])
show(scene)

# 5. save the cutting lines to a COMPAS JSON file
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
json_dump(cut, OUTPUT)

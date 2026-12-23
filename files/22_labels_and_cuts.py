from compas.data import json_dump
from compas.geometry import Polyline
from compas.geometry import Translation
from compas.scene import Scene

from compas_nest import cut_lines
from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest import part_labels
from compas_nest.viewer import add_cut_lines
from compas_nest.viewer import add_result
from compas_nest.viewer import show


def outline(*points):
    return Polyline([[x, y, 0] for x, y in [*points, points[0]]])


parts = nest_geo()
parts.add_part(outline((0, 0), (60, 0), (60, 30), (0, 30)), copies=5)
parts.add_part(outline((0, 0), (60, 0), (0, 40)), copies=6)
parts.add_part(outline((0, 0), (60, 0), (45, 30), (15, 30)), copies=4)
sheets = nest_sheets.from_size(160, 180)

# without a distance the parts touch, and a shared edge is cut once
result = opennest(rotations=4, verbose=False).solve(parts, sheets)
labels = part_labels(result, names=["BAR", "GUSSET", "FOOT"])
cuts = cut_lines(result)
print(cuts)

engraving = [line for label in labels for line in label["polylines"]]
json_dump({"engrave": engraving, "cut": cuts.polylines}, "job.json")

scene = Scene()
add_result(scene, result, sheets, labels=labels)
right = add_cut_lines(scene, cuts, sheets=sheets)
right.transformation = Translation.from_vector([175, 0, 0])
show(scene)

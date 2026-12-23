from pathlib import Path

from compas.data import json_dump
from compas.geometry import Polyline
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_result
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest import part_labels
from compas_nest.viewer import add_result
from compas_nest.viewer import show

OUTPUT: Path = Path(__file__).parent.parent / "data" / "output" / "15_labels.json"

# 1. parts and their names
geo: nest_geo = nest_geo()
geo.add_part(
    Polyline([[0, 0, 0], [70, 0, 0], [70, 50, 0], [0, 50, 0], [0, 0, 0]]),
    holes=[Polyline([[15, 12, 0], [55, 12, 0], [55, 38, 0], [15, 38, 0], [15, 12, 0]])],
    copies=2,
)
geo.add_part(Polyline([[0, 0, 0], [60, 0, 0], [0, 40, 0], [0, 0, 0]]), copies=6)
geo.add_part(Polyline([[0, 0, 0], [50, 0, 0], [50, 14, 0], [14, 14, 0], [14, 45, 0], [0, 45, 0], [0, 0, 0]]), copies=5)
geo.add_part(Polyline([[0, 0, 0], [34, 0, 0], [34, 12, 0], [0, 12, 0], [0, 0, 0]]), copies=6)
names: list[str] = ["FRAME", "GUSSET", "ANGLE", "BAR"]

sheets: nest_sheets = nest_sheets.from_size(200, 140)

# 2. nest, then find a place for every name
result: nest_result = opennest(spacing=2.0).solve(geo, sheets)
labels = part_labels(result, names=names)
for label in labels[:3]:
    print("{} at {:.1f}, {:.1f}, height {:.1f}".format(label["text"], label["frame"].point.x, label["frame"].point.y, label["height"]))

# 3. show the names on the parts in COMPAS Desktop
scene: Scene = Scene("Labels")
add_result(scene, result, sheets, labels=labels)
show(scene)

# 4. save the strokes for engraving
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
json_dump([stroke for label in labels for stroke in label["polylines"]], OUTPUT)

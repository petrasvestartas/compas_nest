from pathlib import Path

from compas.geometry import Polyline
from compas.geometry import Translation
from compas.scene import Scene

from compas_nest import cut_lines
from compas_nest import nest_geo
from compas_nest import nest_result
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest.viewer import add_result
from compas_nest.viewer import show

OUTPUT: Path = Path(__file__).parent.parent / "data" / "output" / "14_tidy.json"
WIDTH, HEIGHT = 200.0, 150.0

# 1. parts with straight edges
geo: nest_geo = nest_geo()
geo.add_part(Polyline([[0, 0, 0], [50, 0, 0], [0, 35, 0], [0, 0, 0]]), copies=12)
geo.add_part(Polyline([[0, 0, 0], [40, 0, 0], [40, 20, 0], [0, 20, 0], [0, 0, 0]]), copies=6)
geo.add_part(Polyline([[0, 0, 0], [50, 0, 0], [40, 20, 0], [10, 20, 0], [0, 0, 0]]), copies=6)

sheets: nest_sheets = nest_sheets.from_size(WIDTH, HEIGHT)

# 2. the same nest without and with the tidy finish
before: nest_result = opennest(tidy=False).solve(geo, sheets)
after: nest_result = opennest().solve(geo, sheets)
for name, result in (("before", before), ("after", after)):
    cut = cut_lines(result)
    print("{}: {:.0f} to cut, {:.0f} shared".format(name, cut.length_after, cut.length_before - cut.length_after))

# 3. show both in COMPAS Desktop, on the right the tidy one
scene: Scene = Scene("Tidy")
add_result(scene, before, sheets, name="tidy=False")
tidy = add_result(scene, after, sheets, name="tidy=True")
tidy.transformation = Translation.from_vector([WIDTH * 1.1, 0.0, 0.0])
show(scene)

# 4. save to JSON and OBJ
after.to_json(OUTPUT)
after.to_obj(OUTPUT.with_suffix(".obj"))

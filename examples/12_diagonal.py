import math
from pathlib import Path

from compas.geometry import Polyline
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_result
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest.viewer import add_result
from compas_nest.viewer import show

OUTPUT: Path = Path(__file__).parent.parent / "data" / "output" / "12_diagonal.json"

# 1. a part that is longer than the sheet: 1250 x 100 on 1200 x 800. It fits at about 22 to 35 degrees
geo: nest_geo = nest_geo()
geo.add_part(Polyline([[0, 0, 0], [1250, 0, 0], [1250, 100, 0], [0, 100, 0], [0, 0, 0]]))
sheets: nest_sheets = nest_sheets.from_size(1200, 800)

# 2. nest. No step of 45 degrees fits, so the solver looks for an angle that does
result: nest_result = opennest(rotations=8).solve(geo, sheets)
print("free part: {:.1f} degrees".format(math.degrees(result.placed[0]["angle"])))

# 3. a part with its own limit only gets the angles you allow: steps of 90, 45, 30 or 10 degrees
for rotations in (4, 8, 12, 36):
    geo.parts[0]["rotations"] = rotations
    limited: nest_result = opennest(verbose=False).solve(geo, sheets)
    angles = ["{:.0f} degrees".format(math.degrees(p["angle"])) for p in limited.placed]
    print("rotations={}: {}".format(rotations, angles[0] if angles else "fits at none of its steps"))

# 4. show the layout in COMPAS Desktop
scene: Scene = Scene("Diagonal")
add_result(scene, result, sheets)
show(scene)

# 5. save the placed geometry to JSON (full result) and OBJ (outlines + holes)
result.to_json(OUTPUT)
result.to_obj(OUTPUT.with_suffix(".obj"))

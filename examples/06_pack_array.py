from pathlib import Path

from compas.geometry import Polyline
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_result
from compas_nest import pack
from compas_nest.viewer import add_result
from compas_nest.viewer import show

OUTPUT: Path = Path(__file__).parent.parent / "data" / "output" / "06_pack_array.json"

# 1. four kinds of parts (one with a hole), eight copies each
geo: nest_geo = nest_geo()
geo.add_part(
    Polyline([[0, 0, 0], [30, 0, 0], [30, 12, 0], [0, 12, 0], [0, 0, 0]]),
    copies=8,
)
geo.add_part(
    Polyline([[0, 0, 0], [20, 0, 0], [20, 20, 0], [0, 20, 0], [0, 0, 0]]),
    holes=[Polyline([[6, 6, 0], [14, 6, 0], [14, 14, 0], [6, 14, 0], [6, 6, 0]])],
    copies=8,
)
geo.add_part(
    Polyline([[0, 0, 0], [22, 0, 0], [0, 22, 0], [0, 0, 0]]),
    copies=8,
)
geo.add_part(
    Polyline([[0, 0, 0], [26, 0, 0], [26, 8, 0], [8, 8, 0], [8, 22, 0], [0, 22, 0], [0, 0, 0]]),
    copies=8,
)

# 2. pack into an array: a fixed number of elements per row (6), wrapping to the next row
result: nest_result = pack(geo, columns=6, gap_x=3.0, gap_y=3.0)

# 3. show the layout in COMPAS Desktop
scene: Scene = Scene("Nest")
add_result(scene, result)
show(scene)

# 4. save the placed geometry to JSON (full result) and OBJ (outlines + holes)
result.to_json(OUTPUT)
result.to_obj(OUTPUT.with_suffix(".obj"))

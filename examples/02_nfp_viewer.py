from pathlib import Path

from compas.geometry import Polyline
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_result
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest.viewer import add_result
from compas_nest.viewer import show

OUTPUT: Path = Path(__file__).parent.parent / "data" / "output" / "02_nfp_viewer.json"

# 1. four kinds of parts (one with a hole) and a sheet with a hole
geo: nest_geo = nest_geo()
geo.add_part(
    Polyline([[0, 0, 0], [30, 0, 0], [30, 12, 0], [0, 12, 0], [0, 0, 0]]),
    copies=8,
)
geo.add_part(
    Polyline([[0, 0, 0], [20, 0, 0], [20, 20, 0], [0, 20, 0], [0, 0, 0]]),
    holes=[Polyline([[6, 6, 0], [14, 6, 0], [14, 14, 0], [6, 14, 0], [6, 6, 0]])],
    copies=6,
)
geo.add_part(
    Polyline([[0, 0, 0], [22, 0, 0], [0, 22, 0], [0, 0, 0]]),
    copies=10,
)
geo.add_part(
    Polyline([[0, 0, 0], [26, 0, 0], [26, 8, 0], [8, 8, 0], [8, 22, 0], [0, 22, 0], [0, 0, 0]]),
    copies=8,
)

sheets: nest_sheets = nest_sheets()
sheets.add_sheet(
    Polyline([[0, 0, 0], [160, 0, 0], [160, 100, 0], [0, 100, 0], [0, 0, 0]]),
    holes=[Polyline([[70, 40, 0], [90, 40, 0], [90, 60, 0], [70, 60, 0], [70, 40, 0]])],
)

# 2. nest with the NFP + genetic-algorithm engine
result: nest_result = opennest(generations=20, rotations=8, spacing=1.0, seed=7).solve(geo, sheets)

# 3. show the layout in COMPAS Desktop
scene: Scene = Scene("Nest")
add_result(scene, result, sheets)
show(scene)

# 4. save the placed geometry to JSON (full result) and OBJ (outlines + holes)
result.to_json(OUTPUT)
result.to_obj(OUTPUT.with_suffix(".obj"))

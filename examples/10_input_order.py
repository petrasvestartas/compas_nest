import json
from pathlib import Path

from compas.colors import Color
from compas.geometry import Polyline
from compas.geometry import Translation
from compas_viewer import Viewer

from compas_nest import nest_geo
from compas_nest import nest_result
from compas_nest import nest_sheets
from compas_nest import opennest

DATA: Path = Path(__file__).parent.parent / "data"
OUTPUT: Path = DATA / "output" / "10_input_order.json"
BLACK: Color = Color.from_hex("#000000")
BLUE: Color = Color.from_hex("#0072B2")

# 1. twelve parts. The number cut out of each part (its holes) is its place in the order
job: dict = json.loads((DATA / "fixed_order.json").read_text())


def polyline(points: list) -> Polyline:
    return Polyline([[x, y, 0] for x, y in points + points[:1]])


geo: nest_geo = nest_geo()
for part in job["parts"]:
    geo.add_part(polyline(part["outline"]), holes=[polyline(hole) for hole in part["holes"]])

width, height = job["sheets"][0][2]
sheets: nest_sheets = nest_sheets.from_size(width, height, count=4)

# 2. nest twice: the engine chooses the order, then the order of the list
settings: dict = {"generations": 20, "smart_rotations": True, "spacing": job["spacing"], "sheet_spacing": job["edge"]}
free: nest_result = opennest(**settings).solve(geo, sheets)
ordered: nest_result = opennest(input_order=True, **settings).solve(geo, sheets)

# 3. check the order: going through the list, a new sheet is always the next sheet. Later parts may go back to fill a gap
opened: int = -1
for placement in ordered.placements:
    assert 0 <= placement["sheet_id"] <= opened + 1, "part {part_index} is out of order".format(**placement)
    opened = max(opened, placement["sheet_id"])

for title, result in (("input_order=False", free), ("input_order=True", ordered)):
    print(title)
    for i in range(result.n_sheets):
        print("  sheet {}: parts {}".format(i + 1, [p["part_index"] + 1 for p in result.placed if p["sheet_id"] == i]))

# 4. view: free order above, input order below
viewer: Viewer = Viewer()
for result, y in ((free, height * 1.2), (ordered, 0.0)):
    move = Translation.from_vector([0.0, y, 0.0])
    for sheet in sheets.sheets[: result.n_sheets]:
        viewer.scene.add(sheet["outline"].transformed(move), linecolor=BLACK, linewidth=2)
    for group in result.placed_polylines():
        for part in group["parts"]:
            for i, ring in enumerate([part["outline"], *part["holes"]]):
                viewer.scene.add(ring.transformed(move), linecolor=BLUE, linewidth=1 if i else 2)
viewer.renderer.view = "top"
viewer.show()

# 5. save the placed geometry to JSON (full result) and OBJ (outlines + holes)
ordered.to_json(OUTPUT)
ordered.to_obj(OUTPUT.with_suffix(".obj"))

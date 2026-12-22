from pathlib import Path

from compas.data import json_load

from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import nfp_solve
from compas_nest import opennest
from compas_nest.viewer import animate

DATA: Path = Path(__file__).parent.parent / "data"
SPACING: float = 1.0  # between the parts and to the sheet edge

# 1. 48 parts and two sheets
geo: nest_geo = nest_geo()
for outline in json_load(str(DATA / "elements_strips.json")):
    geo.add_part(outline)

sheets: nest_sheets = nest_sheets.from_size(510, 635, count=2)

# 2. solve on a background thread. One angle per attempt makes the steps short, so there is more to watch
solver: opennest = opennest(generations=1000, rotations=8, spacing=SPACING, seed=7, try_all_rotations=False, stagnation=200, verbose=False)
handle: nfp_solve = solver.start(geo, sheets)

# 3. draw the best layout so far until the window is closed, then save it
animate(handle, geo, sheets, save=DATA / "output" / "03_nfp_animated.json", park=-635.0)

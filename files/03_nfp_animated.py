from pathlib import Path

from compas.data import json_load

from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest.viewer import animate

DATA = Path(__file__).parent.parent / "data"

parts = nest_geo()

for strip in json_load(DATA / "elements_strips.json"):
    parts.add_part(strip)

sheets = nest_sheets.from_size(510, 635, count=2)

# one angle per attempt makes the steps short: more to watch
solver = opennest(
    generations=1000,
    spacing=1,
    seed=1,
    try_all_rotations=False,
    stagnation=200,
)
handle = solver.start(parts, sheets)

# draw the best layout so far, until the window is closed
animate(handle, parts, sheets, park=-635)

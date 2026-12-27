import time
from pathlib import Path

from compas.data import json_load
from compas.geometry import Translation
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest_collision
from compas_nest.viewer import add_result
from compas_nest.viewer import show

DATA = Path(__file__).parent.parent / "data"

parts = nest_geo()

for strip in json_load(DATA / "elements_strips.json"):
    parts.add_part(strip)

sheets = nest_sheets.from_size(510, 635, count=2, gap=200)

# the solver works in the background: look at it now and then
solver = opennest_collision(spacing=1, time_budget_secs=20)
handle = solver.start(parts, sheets)
layouts = []

while handle.is_running():
    time.sleep(2)
    layouts.append(handle.snapshot())

layouts.append(handle.wait())

# the first look, one from the middle, and the last
scene = Scene()

for i in range(3):
    layout = layouts[i * (len(layouts) - 1) // 2]
    group = add_result(scene, layout, sheets)
    group.transformation = Translation.from_vector([0, -700 * i, 0])

show(scene)

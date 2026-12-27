from pathlib import Path

from compas.data import json_load
from compas.geometry import Rotation
from compas.geometry import Translation
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest import unroll
from compas_nest.viewer import PART_COLOR
from compas_nest.viewer import add_result
from compas_nest.viewer import show

DATA = Path(__file__).parent.parent / "data"

# four curved surfaces of a cross vault, in millimetres
# NurbsSurface needs compas_occt, it comes with COMPAS Desktop
vault = json_load(DATA / "cross_vault.json")

# lay them flat, and nest
flat = unroll(vault, tolerance=1)
print(flat)
parts = nest_geo()

for part in flat.parts:
    parts.add_part(part["outline"], holes=part["holes"])

sheets = nest_sheets.from_size(27000, 15000)
result = opennest(spacing=100).solve(parts, sheets)

# the vault beside its flat surfaces
scene = Scene()
add_result(scene, result, sheets)
tilt = Rotation.from_axis_and_angle([1, 0, 0], -1.0)
move = Translation.from_vector([13500, 23000, 0])
model = scene.add_group("Vault", transformation=move * tilt)

for surface in vault:
    scene.add(surface, parent=model, color=PART_COLOR)

show(scene)

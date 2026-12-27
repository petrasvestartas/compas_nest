from compas.scene import Scene

from compas_nest import text_to_polylines
from compas_nest.viewer import show

regular = text_to_polylines("compas nest\nABCDEFGHIJKLM\n0123456789")
bold = text_to_polylines("bold font", font="bold")

scene = Scene()

for line in regular + [line.translated([0, -4.5, 0]) for line in bold]:
    scene.add(line, color=(0, 0, 0), linewidth=3)

show(scene)

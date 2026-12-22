from pathlib import Path

from compas.colors import Color
from compas.data import json_dump
from compas.geometry import Frame
from compas.geometry import Polyline
from compas.scene import Scene

from compas_nest import text_to_polylines
from compas_nest.viewer import EDGE_COLOR
from compas_nest.viewer import show

OUTPUT: Path = Path(__file__).parent.parent / "data" / "output" / "08_text.json"

# 1. text as single lines, 10 units high. The frame places it: x is the reading direction
frame: Frame = Frame([0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0])
strokes: list[Polyline] = text_to_polylines("compas nest\nABCDEFGHIJKLM\n0123456789", height=10.0, frame=frame)

# 2. the bold font draws the outline of thick letters
below: Frame = Frame([0.0, -45.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0])
bold: list[Polyline] = text_to_polylines("bold font", height=10.0, font="bold", frame=below)

# 3. show the text in COMPAS Desktop
scene: Scene = Scene("Text")
text = scene.add_group("Text")
for name, lines, color in (("regular", strokes, EDGE_COLOR), ("bold", bold, Color.from_hex("#0072B2"))):
    group = scene.add_group(name, parent=text)
    for i, stroke in enumerate(lines):
        scene.add(stroke, parent=group, name="stroke {}".format(i + 1), color=color, linewidth=3)
show(scene)

# 4. save the polylines to JSON
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
json_dump(strokes + bold, OUTPUT)

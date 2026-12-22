"""Run the examples without opening a window and write their pictures to docs/images.

    python docs/make_images.py            # all examples
    python docs/make_images.py 02 09      # some of them

Needs compas_viewer and a display (or xvfb-run).
"""

import runpy
import sys
import time
from pathlib import Path

from compas_viewer import Viewer
from PIL import Image
from PIL import ImageChops
from PIL import ImageSequence

ROOT = Path(__file__).parent.parent
SIZE = (1800, 1200)
MARGIN = 30
FRAMES = 60  # of a GIF; the last ones show the final layout
SECONDS = {"03": 60, "04": 900}  # how long the solve of an animated example is recorded

target: Path
callback = None


def on(self, interval, frames=None):
    """Keep the callback of an animated example for `show`."""

    def decorator(function):
        global callback
        callback = function
        return function

    return decorator


def crop(path):
    """Cut the empty border off a picture, the same way for all frames of a GIF."""
    with Image.open(path) as image:
        frames = [frame.convert("RGB") for frame in ImageSequence.Iterator(image)]
        duration = image.info.get("duration", 0)
    boxes = [ImageChops.difference(f, Image.new("RGB", f.size, f.getpixel((0, 0)))).convert("L").point(lambda v: 255 * (v > 24)).getbbox() for f in frames]
    boxes = [box for box in boxes if box]
    x0, y0, x1, y1 = (pick(values) for pick, values in zip((min, min, max, max), zip(*boxes)))
    frames = [f.crop((max(0, x0 - MARGIN), max(0, y0 - MARGIN), min(f.width, x1 + MARGIN), min(f.height, y1 + MARGIN))) for f in frames]
    if len(frames) == 1:
        frames[0].save(path)
        return
    frames = [f.quantize(colors=32) for f in frames]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=duration, loop=0, optimize=True)


def show(self):
    self.config.renderer.show_grid = False
    if callback is None:
        self.renderer.view = "top" if "08" not in target.name else self.renderer.view
        self.save_image(target, *SIZE, zoom_extents=True)
        crop(target)
        return
    solved = FRAMES - 8
    pause = SECONDS[target.name[:2]] / solved

    def update(frame):
        if frame == solved:
            time.sleep(1)
        elif 0 < frame < solved:
            time.sleep(pause)
        callback(frame)

    self.record_animation(target, update, FRAMES, width=1500, height=1000, fps=8)
    crop(target)


Viewer.on = on
Viewer.show = show

if __name__ == "__main__":
    scripts = sorted((ROOT / "examples").glob("*.py"))
    names = sys.argv[1:] or [script.name[:2] for script in scripts]
    if len(names) > 1:  # Viewer is a singleton, so every example gets its own process
        import subprocess

        sys.exit(max(subprocess.call([sys.executable, __file__, name]) for name in names))
    script = next(script for script in scripts if script.name.startswith(names[0]))
    animated = names[0] in SECONDS
    target = ROOT / "docs" / "images" / (script.stem + (".gif" if animated else ".png"))
    sys.argv = [str(script)]
    runpy.run_path(str(script), run_name="__main__")
    print("wrote", target)

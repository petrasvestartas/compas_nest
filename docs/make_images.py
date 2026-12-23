"""Run the examples and take the pictures for their pages from the window of COMPAS Desktop.

    python docs/make_images.py            # all examples
    python docs/make_images.py 02 09      # some of them

Needs COMPAS Desktop (see docs/installation.md), Pillow and a display. The windows open and close by themselves.
"""

import io
import os
import runpy
import subprocess
import sys
import time
from pathlib import Path

os.environ["QT_SCALE_FACTOR"] = "2"  # sharp pictures: two pixels per point. Must be set before Qt starts

from compas_desktop import Viewer
from PIL import Image
from PIL import ImageChops
from PySide6.QtCore import QBuffer
from PySide6.QtCore import Qt
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QDockWidget
from PySide6.QtWidgets import QTreeWidget
from PySide6.QtWidgets import QWidget

import compas_nest.viewer

ROOT = Path(__file__).parent.parent
SIZE = (1600, 1000)
GIF_SIZE = (1440, 900)
SIDEBAR = 230  # width of the scene tree
ANIMATED = {"03": 120, "04": 300}  # recorded until the solve ends, or for this many seconds
FRAMES = 21  # of a recording

show = Viewer.show


def grab(viewer: Viewer) -> Image.Image:
    """Take a picture of the window."""
    buffer = QBuffer()
    buffer.open(QBuffer.OpenModeFlag.WriteOnly)
    viewer.window.grab().save(buffer, "PNG")
    return Image.open(io.BytesIO(buffer.data().data())).convert("RGB")


def arrange(viewer: Viewer) -> None:
    """Give the layout the room: a narrow sidebar with only the groups open that fit it."""
    viewer.window.resize(*SIZE)
    docks = [dock for dock in viewer.window.findChildren(QDockWidget) if dock.isVisible()]
    viewer.window.resizeDocks(docks, [SIDEBAR] * len(docks), Qt.Orientation.Horizontal)
    for axes in viewer.window.findChildren(QWidget, "viewport.worldOrientation"):
        axes.hide()  # it would cover a corner of the layout
    collapse(viewer)


def collapse(viewer: Viewer) -> None:
    """Close the groups in the scene tree, except the first level."""
    for tree in viewer.window.findChildren(QTreeWidget):
        if tree.topLevelItemCount():
            tree.collapseAll()
            tree.expandToDepth(0)


def show_and_save(viewer: Viewer) -> None:
    """Stand in for `Viewer.show`: open the window, save its picture, close it."""
    timer = QTimer()

    def step() -> None:
        timer.stop()
        picture = grab(viewer).quantize(colors=128, dither=Image.Dither.NONE)
        picture.save(target, optimize=True)
        viewer.window.close()

    QTimer.singleShot(0, lambda: arrange(viewer))
    timer.timeout.connect(step)
    timer.start(1500)
    show(viewer)


def show_and_record(viewer: Viewer) -> None:
    """Stand in for `Viewer.show`: open the window, record it until the solve has ended, close it."""
    frames: list[Image.Image] = []
    end = time.monotonic() + ANIMATED[target.name[:2]]
    timer = QTimer()

    def step() -> None:
        ended = not handles[0].is_running() or time.monotonic() > end
        if handles[0].snapshot().placed:
            collapse(viewer)  # a new layout opens them again
            frame = grab(viewer).resize(GIF_SIZE, Image.Resampling.LANCZOS)
            if not frames or ImageChops.difference(frame, frames[-1]).getbbox():
                frames.append(frame)
        if ended and time.monotonic() > start + 3:
            timer.stop()
            viewer.window.close()

    start = time.monotonic()
    QTimer.singleShot(0, lambda: arrange(viewer))
    timer.timeout.connect(step)
    timer.start(250)
    show(viewer)
    count = min(FRAMES, len(frames))
    chosen = [frames[round(i * (len(frames) - 1) / max(1, count - 1))] for i in range(count)]
    images = [frame.quantize(colors=64, dither=Image.Dither.NONE) for frame in chosen]
    pause = max(200, min(800, 8000 // count))
    images[0].save(target, save_all=True, append_images=images[1:], duration=[pause] * (count - 1) + [3000], loop=0, optimize=True)
    print("recorded", len(frames), "different frames")


if __name__ == "__main__":
    scripts = {script.name[:2]: script for script in sorted((ROOT / "examples").glob("*.py"))}
    names = sys.argv[1:] or list(scripts)
    if len(names) > 1:  # one process per window
        sys.exit(max(subprocess.call([sys.executable, __file__, name]) for name in names))
    script = scripts[names[0]]
    target = ROOT / "docs" / "images" / (script.stem + (".gif" if names[0] in ANIMATED else ".png"))
    Viewer.show = show_and_record if names[0] in ANIMATED else show_and_save
    handles: list = []
    animate = compas_nest.viewer.animate

    def animate_and_keep(handle, *args, **kwargs) -> None:
        """Remember the solve, to know when it ends."""
        handles.append(handle)
        animate(handle, *args, **kwargs)

    compas_nest.viewer.animate = animate_and_keep
    runpy.run_path(str(script), run_name="__main__")
    print("wrote", target)

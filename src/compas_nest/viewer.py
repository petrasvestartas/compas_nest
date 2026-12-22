"""Show layouts in COMPAS Desktop, the desktop viewer of COMPAS 3.

`compas_nest` nests without it. COMPAS Desktop is not on PyPI, see [Installation](../installation.md#the-viewer).
"""

import math
import os
from collections.abc import Callable
from typing import TYPE_CHECKING
from typing import Any

import compas.scene
from compas.colors import Color
from compas.geometry import Box
from compas.geometry import PlanarRegion
from compas.geometry import Polygon
from compas.geometry import Polyline
from compas.geometry import Translation
from compas.scene import Scene

from .datastructures import nest_geo
from .datastructures import nest_sheets
from .handle import live_handle
from .result import nest_result
from .types import PlacedPart

if TYPE_CHECKING:
    from compas_desktop import Viewer  # type: ignore

__all__ = ["EDGE_COLOR", "PART_COLORS", "SHEET_COLOR", "add_result", "animate", "show"]

PartColor = Color | Callable[[PlacedPart], Color] | None

PART_COLORS = [Color.from_hex(c) for c in ("#8ECAE6", "#F4978E", "#95D5B2", "#FFD166", "#B8B8FF", "#F7B267", "#A7C957")]
SHEET_COLOR = Color.from_hex("#EDEDED")
EDGE_COLOR = Color.from_hex("#2B2D42")


def _add_region(scene: Scene, parent: Any, name: str, outline: Polyline, holes: list[Polyline], color: Color, fill: bool, width: float) -> Any:
    if not fill:
        group = scene.add_group(name, parent=parent)
        for i, loop in enumerate([outline, *holes]):
            scene.add(loop, parent=group, name="hole {}".format(i) if i else "outline", color=color, linewidth=width)
        return group
    # COMPAS 3.0.0 on PyPI has no settings for the edges of a region, the version of COMPAS Desktop does
    edges = {"boundarycolor": EDGE_COLOR, "boundarywidth": width} if hasattr(compas.scene, "PlanarRegionObject") else {}
    loops = [hole.points[:-1] for hole in holes]
    region = PlanarRegion(outline.points[:-1], holes=loops)
    try:
        region.triangulated()
    except ValueError:  # holes that touch each other, for example cut-out digits: draw them on top
        face = scene.add(PlanarRegion(outline.points[:-1]), parent=parent, name=name, color=color, **edges)
        for i, loop in enumerate(loops):
            hole = scene.add(PlanarRegion(loop), parent=face, name="hole {}".format(i + 1), color=SHEET_COLOR, **edges)
            hole.transformation = Translation.from_vector([0.0, 0.0, 5e-4 * _size(outline)])
        return face
    return scene.add(region, parent=parent, name=name, color=color, **edges)


def _size(outline: Polyline) -> float:
    box = Box.from_points(outline.points)
    return max(box.xsize, box.ysize)


def _add_sheets(scene: Scene, parent: Any, sheets: nest_sheets, count: int | None, fill: bool) -> Any:
    group = scene.add_group("Sheets", parent=parent)
    for i, sheet in enumerate(sheets.sheets[:count]):
        region = _add_region(scene, group, "Sheet {}".format(i + 1), sheet["outline"], sheet.get("holes", []), SHEET_COLOR if fill else EDGE_COLOR, fill, 2.0)
        if fill:  # a little below the parts, or both faces would be drawn at the same depth
            region.transformation = Translation.from_vector([0.0, 0.0, -5e-4 * _size(sheet["outline"])])
    return group


def _part_color(color: PartColor, part: PlacedPart, fill: bool) -> Color:
    if color is None:
        if not fill:
            return EDGE_COLOR
        return PART_COLORS[part["part_index"] % len(PART_COLORS)]
    return color if isinstance(color, Color) else color(part)


def add_result(
    scene: Scene,
    result: nest_result,
    sheets: nest_sheets | None = None,
    name: str = "Nest",
    color: PartColor = None,
    fill: bool = True,
) -> Any:
    """Add a layout to a scene: one group for the sheets, and one group of parts per sheet.

    Every part is one face with its holes. Geometry attached to a part is below it in the scene tree.

    Parameters
    ----------
    scene
        The scene.
    result
        The layout.
    sheets
        The sheets to draw. Only those in use are drawn.
    name
        Name of the group around everything.
    color
        Color of the parts, or a function that gives the color of a placed part. None = one color per kind of part
        (`PART_COLORS`), or dark outlines without `fill`.
    fill
        Fill the parts and sheets. False = only outlines.

    Returns
    -------
    Group
        The group around everything. Set its `transformation` to move the layout.

    """
    nest = scene.add_group(name)
    placed = result.placed_polylines()
    if sheets is not None:
        _add_sheets(scene, nest, sheets, max((group["sheet_id"] for group in placed), default=-1) + 1, fill)
    for group in placed:
        parts = scene.add_group("Parts on sheet {}".format(group["sheet_id"] + 1), parent=nest)
        for part in group["parts"]:
            label = "Part {}".format(part["part_index"] + 1)
            region = _add_region(scene, parts, label, part["outline"], part["holes"], _part_color(color, part, fill), fill, 1.0)
            for attribute in part["attributes"]:
                scene.add(attribute, parent=region, name="{} attribute".format(label), color=EDGE_COLOR)
    return nest


def _viewer(scene: Scene, focus: Any = None) -> "Viewer":
    try:
        from compas_desktop import RenderMode  # type: ignore
        from compas_desktop import SceneDocument  # type: ignore
        from compas_desktop import View  # type: ignore
        from compas_desktop import Viewer  # type: ignore
        from compas_desktop import ViewerConfig  # type: ignore
        from compas_desktop import ViewportConfig  # type: ignore
        from compas_desktop import WindowConfig  # type: ignore
        from PySide6.QtCore import QTimer  # type: ignore
    except ImportError as error:
        raise ImportError("This needs COMPAS Desktop, see https://petrasvestartas.github.io/compas_nest/installation/#the-viewer") from error
    config = ViewerConfig(
        window=WindowConfig(1600, 1000),
        viewport=ViewportConfig(initial_view=View.TOP, show_grid=False, background=(1.0, 1.0, 1.0), initial_render_mode=RenderMode.FLAT),
        appearance="light",
    )
    viewer = Viewer(SceneDocument(scene), config=config)
    timer = QTimer(viewer.window)
    timer.setSingleShot(True)
    timer.timeout.connect(lambda: _frame(viewer, focus.descendants if focus else scene.objects))
    timer.start(300)  # when the window has its size
    return viewer


def _frame(viewer: "Viewer", nodes: Any) -> None:
    """Fill the view with these sheets and parts, seen from above."""
    points = []
    for node in nodes:
        item: Any = getattr(node, "item", None)
        loops = item.boundaries if isinstance(item, PlanarRegion) else [item] if isinstance(item, (Polyline, Polygon)) else []
        for loop in loops:
            points += Polyline(loop.points).transformed(node.worldtransformation).points
    if not points:
        return
    from PySide6.QtOpenGLWidgets import QOpenGLWidget  # type: ignore

    view = viewer.window.findChild(QOpenGLWidget)
    x0, x1 = min(p.x for p in points), max(p.x for p in points)
    y0, y1 = min(p.y for p in points), max(p.y for p in points)
    height = 1.08 * max(y1 - y0, (x1 - x0) * view.height() / view.width())
    target = [(x0 + x1) / 2, (y0 + y1) / 2, 0.0]
    distance = height / 2 / math.tan(math.radians(viewer.field_of_view / 2))
    viewer.set_camera_position([target[0], target[1], distance], target)


def show(scene: Scene) -> None:
    """Show a scene from above in COMPAS Desktop, until the window is closed.

    Parameters
    ----------
    scene
        The scene, for example with layouts from [add_result][compas_nest.viewer.add_result].

    """
    _viewer(scene).show()


def animate(
    handle: live_handle,
    geo: nest_geo,
    sheets: nest_sheets,
    save: str | os.PathLike[str] | None = None,
    park: float = -80.0,
) -> None:
    """Show a running solve in COMPAS Desktop until the window is closed. Closing the window ends the solve.

    Parameters
    ----------
    handle
        What [opennest.start][compas_nest.opennest.start] or
        [opennest_collision.start][compas_nest.opennest_collision.start] returned. The part-by-part engine has no
        intermediate layouts and cannot be shown.
    geo
        The parts to draw and save. They can differ from the parts that are nested, for example the original parts
        while the solve runs on parts from [offset_geo][compas_nest.offset_geo]. Order and copies must be the same.
    sheets
        The sheets to draw.
    save
        JSON file for the final layout, written when the window is closed. An OBJ file with the same name goes next
        to it.
    park
        Distance in y at which parts are drawn that have no place yet. The first view shows only the sheets.

    """
    scene = Scene("Nest")
    nest = scene.add_group("Nest")
    stock = _add_sheets(scene, nest, sheets, None, True)
    # one object per copy, drawn once: afterwards only its transformation changes
    parent = scene.add_group("Parts", parent=nest)
    parts = []
    for i, part in enumerate(geo.parts):
        for _ in range(max(1, int(part.get("copies", 1)))):
            color = PART_COLORS[i % len(PART_COLORS)]
            parts.append(_add_region(scene, parent, "Part {}".format(i + 1), part["outline"], part.get("holes", []), color, True, 1.0))
    parked = Translation.from_vector([0.0, park, 0.0])

    def update() -> None:
        running = handle.is_running()
        layout = handle.snapshot()
        for placement, part in zip(layout.placements, parts):
            part.transformation = layout.transformation(placement) if placement["sheet_id"] >= 0 else parked
        viewer.refresh_scene()
        if not running:
            timer.stop()

    viewer = _viewer(scene, focus=stock)

    from PySide6.QtCore import QTimer  # type: ignore

    timer = QTimer()
    timer.timeout.connect(update)
    timer.start(120)
    update()
    viewer.show()
    timer.stop()
    handle.cancel()
    result = handle.wait()
    if save:
        result.to_json(save, geo=geo)
        result.to_obj(os.path.splitext(os.fspath(save))[0] + ".obj", geo=geo)

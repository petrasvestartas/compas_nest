"""Show layouts in COMPAS Desktop, the desktop viewer of COMPAS 3.

`compas_nest` nests without it. COMPAS Desktop is not on PyPI, see [Installation](../installation.md#the-viewer).
"""

import math
import os
from collections.abc import Sequence
from typing import TYPE_CHECKING
from typing import Any

import compas.scene
from compas.colors import Color
from compas.geometry import Box
from compas.geometry import Line
from compas.geometry import PlanarRegion
from compas.geometry import Polygon
from compas.geometry import Polyline
from compas.geometry import Surface
from compas.geometry import Translation
from compas.scene import Scene

from .cutting import cut_result
from .datastructures import nest_geo
from .datastructures import nest_sheets
from .handle import live_handle
from .result import nest_result
from .toolpath import tool_move
from .types import Label

if TYPE_CHECKING:
    from compas_desktop import Viewer  # type: ignore

__all__ = [
    "CUT_COLOR",
    "EDGE_COLOR",
    "PART_COLOR",
    "SHEET_COLOR",
    "add_cut_lines",
    "add_result",
    "add_tool_moves",
    "animate",
    "show",
]

PART_COLOR = Color.from_hex("#010101")  # also for the edges of sheets
SHEET_COLOR = Color.from_hex("#F2F2F2")
EDGE_COLOR = Color.from_hex("#FFFFFF")  # edges of the parts, and geometry attached to them
CUT_COLOR = Color.from_hex("#D81B60")


def _add_region(
    scene: Scene,
    parent: Any,
    name: str,
    outline: Polyline,
    holes: list[Polyline],
    color: Color,
    fill: bool,
    width: float,
    edge: Color = EDGE_COLOR,
) -> Any:
    if not fill:
        group = scene.add_group(name, parent=parent)

        for i, loop in enumerate([outline, *holes]):
            scene.add(
                loop,
                parent=group,
                name="hole {}".format(i) if i else "outline",
                color=color,
                linecolor=color,
                linewidth=width,
            )

        return group

    # rounding leaves parts laid flat from 3D a hair uneven, and a region wants all points in one
    # plane
    height = outline.points[0].z
    border, *loops = [[[p.x, p.y, height] for p in loop.points[:-1]] for loop in [outline, *holes]]
    # COMPAS 3.0.0 on PyPI has no settings for the edges of a region, the version of COMPAS Desktop
    # does
    edges = (
        {"boundarycolor": edge, "boundarywidth": width}
        if hasattr(compas.scene, "PlanarRegionObject")
        else {}
    )
    region = PlanarRegion(border, holes=loops)

    try:
        region.triangulated()
    except ValueError:  # holes that touch each other, for example cut-out digits: draw them on top
        face = scene.add(PlanarRegion(border), parent=parent, name=name, color=color, **edges)

        for i, loop in enumerate(loops):
            hole = scene.add(
                PlanarRegion(loop),
                parent=face,
                name="hole {}".format(i + 1),
                color=SHEET_COLOR,
                **edges,
            )
            hole.transformation = Translation.from_vector([0.0, 0.0, 5e-4 * _size(outline)])

        return face

    return scene.add(region, parent=parent, name=name, color=color, **edges)


def _size(outline: Polyline) -> float:
    box = Box.from_points(outline.points)
    return max(box.xsize, box.ysize)


def _of_layout(sheets: nest_sheets | None, result: nest_result) -> nest_sheets | None:
    """The sheets to draw: with the copies the solver added, if there are as many as needed."""
    return (
        result.sheets
        if sheets is not None and sheets.as_needed and result.sheets is not None
        else sheets
    )


def _add_sheets(
    scene: Scene, parent: Any, sheets: nest_sheets, count: int | None, fill: bool
) -> Any:
    group = scene.add_group("Sheets", parent=parent)

    for i, sheet in enumerate(sheets.sheets[:count]):
        region = _add_region(
            scene,
            group,
            "Sheet {}".format(i + 1),
            sheet["outline"],
            sheet.get("holes", []),
            SHEET_COLOR if fill else PART_COLOR,
            fill,
            2.0,
            PART_COLOR,
        )

        if fill:  # a little below the parts, or both faces would be drawn at the same depth
            region.transformation = Translation.from_vector(
                [0.0, 0.0, -5e-4 * _size(sheet["outline"])]
            )

    return group


def add_result(
    scene: Scene,
    result: nest_result,
    sheets: nest_sheets | None = None,
    name: str = "Nest",
    color: Color | None = None,
    fill: bool = True,
    labels: Sequence[Label] | None = None,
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
        Color of all parts. None = black, `PART_COLOR`. Edges and attached geometry are white, `EDGE_COLOR`. Without
        `fill` everything has the color of the parts.
    fill
        Fill the parts and sheets. False = only outlines.
    labels
        Names or numbers to write on the parts, from [part_labels][compas_nest.part_labels]. White like the edges.

    Returns
    -------
    Group
        The group around everything. Set its `transformation` to move the layout.

    """
    color = color or PART_COLOR
    nest = scene.add_group(name)
    placed = result.placed_polylines()
    sheets = _of_layout(sheets, result)

    if sheets is not None:
        _add_sheets(
            scene, nest, sheets, max((group["sheet_id"] for group in placed), default=-1) + 1, fill
        )

    for group in placed:
        parts = scene.add_group("Parts on sheet {}".format(group["sheet_id"] + 1), parent=nest)

        for part in group["parts"]:
            label = "Part {}".format(part["part_index"] + 1)
            region = _add_region(
                scene, parts, label, part["outline"], part["holes"], color, fill, 1.0
            )

            for attribute in part["attributes"]:
                mark = EDGE_COLOR if fill else color
                line = (
                    {"linecolor": mark, "linewidth": 2.0}
                    if isinstance(attribute, (Line, Polyline))
                    else {}
                )
                scene.add(
                    attribute, parent=region, name="{} attribute".format(label), color=mark, **line
                )

    if labels:
        texts = scene.add_group("Labels", parent=nest)
        size = max(_size(part["outline"]) for group in placed for part in group["parts"])
        texts.transformation = Translation.from_vector(
            [0.0, 0.0, 1e-3 * size]
        )  # a little above the parts

        for text in labels:
            for stroke in text["polylines"]:
                mark = EDGE_COLOR if fill else color
                scene.add(
                    stroke,
                    parent=texts,
                    name=text["text"],
                    color=mark,
                    linecolor=mark,
                    linewidth=2.0,
                )

    return nest


def add_cut_lines(
    scene: Scene,
    cut: cut_result,
    result: nest_result | None = None,
    sheets: nest_sheets | None = None,
    name: str = "Cut lines",
) -> Any:
    """Add cutting lines to a scene: the shared lines on top of the parts, or the cutting lines alone.

    Parameters
    ----------
    scene
        The scene.
    cut
        What [cut_lines][compas_nest.cut_lines] returned.
    result
        The layout that was cut. The parts are drawn black, and the lines that they share pink, `CUT_COLOR`. None = no
        parts, and all cutting lines are drawn pink.
    sheets
        The sheets to draw. Only those in use are drawn.
    name
        Name of the group around everything.

    Returns
    -------
    Group
        The group around everything. Set its `transformation` to move it.

    """
    lines: list[Any] = list(cut.polylines)

    if result is not None:
        group = add_result(scene, result, sheets, name=name)
        lines = list(cut.shared)
    else:
        group = scene.add_group(name)

        if sheets is not None:
            _add_sheets(scene, group, sheets, max(cut.sheet_ids, default=-1) + 1, True)

    children = scene.add_group("Shared lines" if result is not None else "Lines", parent=group)
    points = [point for line in lines for point in (line.start, line.end)]

    if points:  # a little above the parts
        children.transformation = Translation.from_vector(
            [0.0, 0.0, 5e-4 * _size(Polyline(points))]
        )

    for i, line in enumerate(lines):
        scene.add(
            line,
            parent=children,
            name="Line {}".format(i + 1),
            color=CUT_COLOR,
            linecolor=CUT_COLOR,
            linewidth=3.0,
        )

    return group


def add_tool_moves(scene: Scene, moves: Sequence[tool_move], name: str = "Path of the tool") -> Any:
    """Add the way of a leaning tool to a scene, as pink lines along its tip, seen from above.

    Parameters
    ----------
    scene
        The scene.
    moves
        The moves of [tool_path][compas_nest.tool_path], where the plates lie.
    name
        Name of the group around everything.

    Returns
    -------
    Group
        The group around everything. Set its `transformation` to move it.

    """
    group = scene.add_group(name)
    # flat: the tip of a leaning tool is below the sheet, where the parts would cover it
    lines = [Polyline([[f.point.x, f.point.y, 0.0] for f in move.frames]) for move in moves]

    if lines:  # a little above the parts
        size = _size(Polyline([point for line in lines for point in line]))
        group.transformation = Translation.from_vector([0.0, 0.0, 5e-4 * size])

    for i, line in enumerate(lines):
        scene.add(
            line,
            parent=group,
            name="Move {}".format(i + 1),
            color=CUT_COLOR,
            linecolor=CUT_COLOR,
            linewidth=3.0,
        )

    return group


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
        raise ImportError(
            "This needs COMPAS Desktop, see https://petrasvestartas.github.io/compas_nest/installation/#the-viewer"
        ) from error

    config = ViewerConfig(
        window=WindowConfig(1600, 1000),
        viewport=ViewportConfig(
            initial_view=View.TOP,
            show_grid=False,
            background=(1.0, 1.0, 1.0),
            initial_render_mode=RenderMode.FLAT,
        ),
        appearance="light",
    )
    viewer = Viewer(SceneDocument(scene), config=config)
    seen: list[Any] = [None, None]  # size and camera of the last fit

    def fit() -> None:
        """Fill the view again when the window changes, until the user moves the view."""
        view = _view(viewer)
        size = view.width(), view.height()

        if seen[0] is None or (size != seen[0] and viewer.camera_settings == seen[1]):
            _frame(viewer, focus.descendants if focus else scene.objects)
            seen[:] = size, viewer.camera_settings

    timer = QTimer(viewer.window)
    timer.timeout.connect(fit)
    timer.start(250)

    return viewer


def _view(viewer: "Viewer") -> Any:
    from PySide6.QtOpenGLWidgets import QOpenGLWidget  # type: ignore

    return viewer.window.findChild(QOpenGLWidget)


def _frame(viewer: "Viewer", nodes: Any) -> None:
    """Fill the view with these sheets and parts, seen from above."""
    points = []

    for node in nodes:
        item: Any = getattr(node, "item", None)
        loops = (
            item.boundaries
            if isinstance(item, PlanarRegion)
            else [item]
            if isinstance(item, (Polyline, Polygon))
            else []
        )

        if isinstance(item, Surface) and hasattr(item, "aabb"):
            loops = [Polyline(item.aabb.points)]

        for loop in loops:
            points += Polyline(loop.points).transformed(node.worldtransformation).points

    if not points:
        return

    view = _view(viewer)
    x0, x1 = min(p.x for p in points), max(p.x for p in points)
    y0, y1 = min(p.y for p in points), max(p.y for p in points)
    scale, right, up = _place(view.width(), view.height(), x1 - x0, y1 - y0)
    target = [(x0 + x1) / 2 - right / scale, (y0 + y1) / 2 - up / scale, 0.0]
    size = min(view.width(), view.height()) / scale  # the field of view is that of the shorter side
    distance = size / 2 / math.tan(math.radians(viewer.field_of_view / 2))
    viewer.set_camera_position([target[0], target[1], distance], target)


def _place(
    width: float, height: float, dx: float, dy: float, axes: float = 100.0
) -> tuple[float, float, float]:
    """Pixels per unit for a layout of dx by dy, and how far its middle goes right and up to keep clear of the axes at the lower left."""

    def scale(w: float, h: float) -> float:
        return min(w / max(dx, 1e-9), h / max(dy, 1e-9)) / 1.08

    full = scale(width, height)

    if (width - dx * full) / 2 >= axes or (height - dy * full) / 2 >= axes:
        return full, 0.0, 0.0

    beside, above = scale(width - axes, height), scale(width, height - axes)

    return (beside, axes / 2, 0.0) if beside > above else (above, 0.0, axes / 2)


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
    color: Color | None = None,
) -> None:
    """Show a running solve in COMPAS Desktop until the window is closed. Closing the window ends the solve.

    Parameters
    ----------
    handle
        What [opennest.start][compas_nest.opennest.start],
        [opennest_collision.start][compas_nest.opennest_collision.start] or
        [opennest_constructive.start][compas_nest.opennest_constructive.start] returned.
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
    color
        Color of all parts. None = black, `PART_COLOR`.

    """
    scene = Scene("Nest")
    nest = scene.add_group("Nest")
    boxes = [
        Box.from_points(part["outline"].points)
        for part in geo.parts
        for _ in range(max(1, int(part.get("copies", 1))))
    ]
    room = [Box.from_points(sheet["outline"].points) for sheet in handle._sheets.sheets]
    shown = handle._given  # of the copies about as many as the parts need

    while shown < len(room) and sum(b.xsize * b.ysize for b in room[:shown]) < 1.2 * sum(
        b.xsize * b.ysize for b in boxes
    ):
        shown += 1

    stock = _add_sheets(scene, nest, handle._sheets if sheets.as_needed else sheets, shown, True)
    # one object per copy, drawn once: afterwards only its transformation changes
    parent = scene.add_group("Parts", parent=nest)
    parts = []

    for i, part in enumerate(geo.parts):
        for _ in range(max(1, int(part.get("copies", 1)))):
            parts.append(
                _add_region(
                    scene,
                    parent,
                    "Part {}".format(i + 1),
                    part["outline"],
                    part.get("holes", []),
                    color or PART_COLOR,
                    True,
                    1.0,
                )
            )

    parked = Translation.from_vector([0.0, park, 0.0])

    def update() -> None:
        running = handle.is_running()
        layout = handle.snapshot()

        for placement, part in zip(layout.placements, parts):
            part.transformation = (
                layout.transformation(placement) if placement["sheet_id"] >= 0 else parked
            )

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

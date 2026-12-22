"""Show layouts in COMPAS Desktop, the desktop viewer of COMPAS 3.

`compas_nest` nests without it. COMPAS Desktop is not on PyPI, see [Installation](../installation.md#the-viewer).
"""

import os
from collections.abc import Callable
from typing import TYPE_CHECKING
from typing import Any

from compas.colors import Color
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

__all__ = ["PART_COLOR", "SHEET_COLOR", "add_result", "animate", "show"]

SHEET_COLOR = Color.from_hex("#222222")
PART_COLOR = Color.from_hex("#0072B2")


def _add_region(scene: Scene, parent: Any, name: str, outline: Polyline, holes: list[Polyline], color: Color) -> Any:
    group = scene.add_group(name, parent=parent)
    scene.add(outline, parent=group, name="outline", color=color, linewidth=2)
    for i, hole in enumerate(holes):
        scene.add(hole, parent=group, name="hole {}".format(i + 1), color=color, linewidth=1)
    return group


def _add_sheets(scene: Scene, parent: Any, sheets: nest_sheets, count: int | None = None) -> None:
    group = scene.add_group("Sheets", parent=parent)
    for i, sheet in enumerate(sheets.sheets[:count]):
        _add_region(scene, group, "Sheet {}".format(i + 1), sheet["outline"], sheet.get("holes", []), SHEET_COLOR)


def add_result(
    scene: Scene,
    result: nest_result,
    sheets: nest_sheets | None = None,
    name: str = "Nest",
    color: Color | Callable[[PlacedPart], Color] = PART_COLOR,
) -> Any:
    """Add a layout to a scene: one group for the sheets, and one group of parts per sheet.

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
        Color of the parts, or a function that gives the color of a placed part.

    Returns
    -------
    Group
        The group around everything. Set its `transformation` to move the layout.

    """
    nest = scene.add_group(name)
    placed = result.placed_polylines()
    if sheets is not None:
        _add_sheets(scene, nest, sheets, max((group["sheet_id"] for group in placed), default=-1) + 1)
    for group in placed:
        parts = scene.add_group("Parts on sheet {}".format(group["sheet_id"] + 1), parent=nest)
        for part in group["parts"]:
            region = _add_region(scene, parts, "Part {}".format(part["part_index"] + 1), part["outline"], part["holes"], color(part) if callable(color) else color)
            for attribute in part["attributes"]:
                scene.add(attribute, parent=region, name="attribute")
    return nest


def _viewer(scene: Scene) -> "Viewer":
    try:
        from compas_desktop import SceneDocument  # type: ignore
        from compas_desktop import View  # type: ignore
        from compas_desktop import Viewer  # type: ignore
        from compas_desktop import ViewerConfig  # type: ignore
        from compas_desktop import ViewportConfig  # type: ignore
    except ImportError as error:
        raise ImportError("This needs COMPAS Desktop, see https://petrasvestartas.github.io/compas_nest/installation/#the-viewer") from error
    config = ViewerConfig(viewport=ViewportConfig(initial_view=View.TOP, show_grid=False), appearance="light")
    return Viewer(SceneDocument(scene), config=config)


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
        Distance in y at which parts are drawn that have no place yet.

    """
    scene = Scene("Nest")
    _add_sheets(scene, None, sheets)
    # one group per copy, drawn once: afterwards only its transformation changes
    parent = scene.add_group("Parts")
    copies = [(i, part) for i, part in enumerate(geo.parts) for _ in range(max(1, int(part.get("copies", 1))))]
    parts = [_add_region(scene, parent, "Part {}".format(i + 1), part["outline"], part.get("holes", []), PART_COLOR) for i, part in copies]
    parked = Translation.from_vector([0.0, park, 0.0])

    def update() -> None:
        running = handle.is_running()
        layout = handle.snapshot()
        for placement, part in zip(layout.placements, parts):
            part.transformation = layout.transformation(placement) if placement["sheet_id"] >= 0 else parked
        viewer.refresh_scene()
        if not running:
            timer.stop()

    viewer = _viewer(scene)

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

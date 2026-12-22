"""Watch a running solve in compas_viewer. Needs `pip install "compas_nest[viewer]"` and Python 3.12 or newer."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING
from typing import Any

from compas.colors import Color
from compas.geometry import Polyline
from compas.geometry import Translation

from .datastructures import nest_geo
from .datastructures import nest_sheets
from .handle import live_handle

if TYPE_CHECKING:
    from compas_viewer import Viewer  # type: ignore

SHEET_COLOR = Color.from_hex("#000000")
ELEMENT_COLOR = Color.from_hex("#0072B2")


def _add_region(viewer: Viewer, parent: Any, name: str, outline: Polyline, holes: list[Polyline], color: Color) -> list[Any]:
    group = viewer.scene.add_group(name=name, parent=parent)
    return [group.add(outline, linecolor=color, linewidth=2)] + [group.add(hole, linecolor=color) for hole in holes]


def animate(
    handle: live_handle,
    geo: nest_geo,
    sheets: nest_sheets,
    save: str | os.PathLike | None = None,
    park: float = -80.0,
) -> None:
    """Show a running solve from above until the window is closed. Closing the window ends the solve.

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
    from compas_viewer import Viewer  # type: ignore
    from compas_viewer.commands import zoom_extents  # type: ignore

    viewer = Viewer()
    sheet_group = viewer.scene.add_group(name="sheets")
    for i, sheet in enumerate(sheets.sheets):
        _add_region(viewer, sheet_group, "sheet_{}".format(i), sheet["outline"], sheet.get("holes", []), SHEET_COLOR)

    # one group per copy, drawn once: afterwards only its transformation changes
    copies = [part for part in geo.parts for _ in range(max(1, int(part.get("copies", 1))))]
    element_group = viewer.scene.add_group(name="elements")
    elements = [_add_region(viewer, element_group, "element_{}".format(i), part["outline"], part.get("holes", []), ELEMENT_COLOR) for i, part in enumerate(copies)]
    parked = Translation.from_vector([0.0, park, 0.0])

    @viewer.on(interval=120)
    def update(frame: int) -> None:
        running = handle.is_running()
        layout = handle.snapshot()
        for placement, objects in zip(layout.placements, elements):
            X = layout.transformation(placement) if placement["sheet_id"] >= 0 else parked
            for obj in objects:
                obj.transformation = X
        viewer.refresh_transform([obj for objects in elements for obj in objects])
        if frame == 0:
            viewer.renderer.view = "top"
            zoom_extents(viewer)
        if not running:
            viewer.timer.stop()

    viewer.show()
    handle.cancel()
    result = handle.wait()
    if save:
        result.to_json(save, geo=geo)
        result.to_obj(os.path.splitext(os.fspath(save))[0] + ".obj", geo=geo)

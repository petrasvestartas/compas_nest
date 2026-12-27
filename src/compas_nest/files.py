"""Outlines with holes out of files."""

import os

from compas.geometry import Polyline

from compas_nest import _files

from .types import FilePolygon

__all__ = ["read_polygons"]


def _polyline(ring: list[tuple[float, float]]) -> Polyline:
    return Polyline([[x, y, 0.0] for x, y in ring + ring[:1]])


def read_polygons(path: str | os.PathLike[str], tolerance: float = 0.0) -> list[FilePolygon]:
    """Read outlines with holes from an OBJ, PLY or JSON file.

    Flat objects keep their place: closed lines, or the border of their faces. Solids are laid on their largest flat side.
    [nest_geo.from_file][compas_nest.nest_geo.from_file] and [nest_sheets.from_file][compas_nest.nest_sheets.from_file] give parts and
    sheets in one step.

    Parameters
    ----------
    path
        The file. A JSON file holds a list of outlines, or an object with the list `parts`, `polygons` or `sheets`, of which the first
        one is read. An outline is a list of points, a `Polyline` or `Polygon` of COMPAS, or a dictionary with `outline`, `holes` and `copies`.
    tolerance
        A length: smaller differences do not count. 0 = 1 / 100000 of the size of the file.

    Returns
    -------
    list[FilePolygon]
        Name, outline and holes of every polygon.

    Raises
    ------
    RuntimeError
        If the file cannot be read, or an object in it has no closed outline. The message names it.

    """
    polygons = _files.read_polygons(os.fspath(path), tolerance)

    return [
        {"name": name, "outline": _polyline(outline), "holes": [_polyline(hole) for hole in holes]}
        for name, (outline, *holes) in polygons
    ]

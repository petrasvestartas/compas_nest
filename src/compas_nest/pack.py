"""Lay parts out in rows, without nesting."""

from compas_nest import _nfp_nest

from .datastructures import nest_geo
from .result import nest_result
from .types import Placement

__all__ = ["pack"]


def pack(
    geo: nest_geo,
    columns: int = 10,
    gap_x: float = 10.0,
    gap_y: float = 10.0,
    max_width: float | None = None,
) -> nest_result:
    """Lay parts out in rows from left to right, without nesting and without turning them.

    Every part takes the space of its bounding box. A row is as high as its highest part.

    Parameters
    ----------
    geo
        The parts.
    columns
        Number of parts per row.
    gap_x
        Distance between parts in a row.
    gap_y
        Distance between rows.
    max_width
        Start a new row when the next part would go beyond this width, in place of `columns`. A part wider than this
        gets its own row.

    Returns
    -------
    nest_result
        All copies on one sheet, with angle 0.

    """
    counts, xy, copies = [], [], []

    for part in geo.parts:
        points = part["outline"].points
        counts.append(len(points))

        for p in points:
            xy += [float(p[0]), float(p[1])]

        copies.append(max(1, int(part.get("copies", 1))))

    # the engine reads max_width <= 0 as "wrap by columns"; a width of 0 means one part per row
    width = 0.0 if max_width is None else max(float(max_width), 1e-300)
    tx, ty = _nfp_nest.pack(
        counts, xy, copies, max(1, int(columns)), float(gap_x), float(gap_y), width
    )

    indices = [i for i, n in enumerate(copies) for _ in range(n)]
    placements: list[Placement] = [
        {"part_index": i, "sheet_id": 0, "angle": 0.0, "tx": x, "ty": y}
        for i, x, y in zip(indices, tx, ty)
    ]

    return nest_result(placements, geo, [(0.0, 0.0)], 1 if placements else 0)

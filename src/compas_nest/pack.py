"""Pack elements into a simple grid (array) layout — a deterministic alternative to nesting.

Mirrors the OpenNest grasshopper "pack / array" behaviour: each part instance is dropped into a grid
cell sized by its bounding box, wrapping into rows, with gaps. The result is a
:class:`compas_nest.nest_result`, so it plugs into the same viewer / ``placed_polylines`` /
``to_json`` / ``to_obj`` as a real nest.
"""

from compas_nest import _nfp_nest  # type: ignore

from .result import nest_result


def pack(geo, columns=10, gap_x=10.0, gap_y=10.0, max_width=None):
    """Lay parts out in a simple row-major grid (no nesting).

    Each part instance (``copies`` expanded) is placed left to right; the x-advance uses each part's
    own width and the row height is the tallest part in that row. Two wrapping modes:

    * **array** (default) — start a new row every ``columns`` items.
    * **distance** — pass ``max_width`` and a row wraps once the next part would exceed that width
      (``columns`` is ignored). A part wider than ``max_width`` still gets its own row.

    Parameters
    ----------
    geo : :class:`compas_nest.nest_geo`
        The parts to arrange (holes and attributes are carried along).
    columns : int, optional
        Number of cells per row before wrapping (array mode).
    gap_x, gap_y : float, optional
        Gaps between cells horizontally and vertically.
    max_width : float, optional
        If set, wrap by row width instead of by ``columns`` (distance mode).

    Returns
    -------
    :class:`compas_nest.nest_result`
        All instances placed on a single sheet with rotation 0; use ``placed_polylines()`` /
        ``to_json()`` / ``to_obj()`` as usual.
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
    tx, ty = _nfp_nest.pack(counts, xy, copies, max(1, int(columns)), float(gap_x), float(gap_y), width)

    indices = [i for i, n in enumerate(copies) for _ in range(n)]
    placements = [{"part_index": i, "sheet_id": 0, "angle": 0.0, "tx": x, "ty": y} for i, x, y in zip(indices, tx, ty)]
    return nest_result(placements, geo, [(0.0, 0.0)], 1 if placements else 0)

"""Offset outlines of parts and sheets.

For a distance between parts, use `spacing` and `sheet_spacing` of the solvers. These functions are for other uses,
for example a cutting allowance.
"""

from compas.geometry import Polyline

from compas_nest import _nfp_nest

from .datastructures import _ring_xy
from .datastructures import nest_geo
from .datastructures import nest_sheets

__all__ = ["offset_geo", "offset_polyline", "offset_sheets"]


def offset_polyline(polyline: Polyline, distance: float) -> Polyline | None:
    """Offset a closed polyline in the XY plane. Corners stay sharp.

    Parameters
    ----------
    polyline
        The closed polyline, in either direction.
    distance
        Positive makes it larger, negative smaller.

    Returns
    -------
    Polyline | None
        The offset polyline, counter-clockwise. The largest one if it falls apart, None if nothing is left.

    """
    points = list(polyline.points)

    if len(points) >= 2 and points[0] == points[-1]:
        points = points[:-1]

    if len(points) < 3:
        return None

    xy = _nfp_nest.offset([float(v) for p in points for v in (p[0], p[1])], float(distance))

    if not xy:
        return None

    return _polyline(xy)


def _polyline(xy: list[float]) -> Polyline:
    ring = [[x, y, 0.0] for x, y in zip(xy[0::2], xy[1::2])]
    return Polyline(ring + ring[:1])


def offset_geo(geo: nest_geo, distance: float) -> nest_geo:
    """Copy parts with larger outlines and smaller holes.

    Parameters
    ----------
    geo
        The parts.
    distance
        Offset of outlines and holes. Holes that vanish are left out.

    Returns
    -------
    nest_geo

    """
    out = nest_geo(name=geo.name)

    for part in geo.parts:
        outline = offset_polyline(part["outline"], distance)

        if outline is None:
            continue

        holes = [offset_polyline(hole, -distance) for hole in part.get("holes", [])]
        out.add_part(
            outline,
            holes=[hole for hole in holes if hole is not None],
            copies=part.get("copies", 1),
            attributes=part.get("attributes"),
            rotations=part.get("rotations", 0),
            grain=part.get("grain"),
            not_opposite=part.get("not_opposite", False),
        )

    return out


def offset_sheets(sheets: nest_sheets, distance: float) -> nest_sheets:
    """Copy sheets with smaller outlines and larger holes.

    Parameters
    ----------
    sheets
        The sheets.
    distance
        Offset of outlines and holes. Sheets that vanish, or with a hole that cannot be made larger, are left out.
        Negative makes sheets larger, for parts that were made larger by more than their distance to the edge.

    Returns
    -------
    nest_sheets

    """
    out = nest_sheets(name=sheets.name)

    for sheet in sheets.sheets:
        outline = _nfp_nest.sheet_ring(_ring_xy(sheet["outline"])[1], float(distance), False)
        holes = [
            _nfp_nest.sheet_ring(_ring_xy(hole)[1], float(distance), True)
            for hole in sheet.get("holes", [])
        ]

        if not outline or not all(holes):
            continue

        out.add_sheet(_polyline(outline), holes=[_polyline(hole) for hole in holes])
        rest = {key: sheet[key] for key in ("count", "gap", "grain") if key in sheet}  # type: ignore
        out.sheets[-1].update(rest)  # type: ignore[typeddict-item]

    return out

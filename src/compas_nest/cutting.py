"""Cutting lines for parts that touch: every shared line is cut once."""

import math
import warnings
from collections.abc import Sequence
from typing import Any
from typing import Self

from compas.data import Data
from compas.geometry import Line
from compas.geometry import Point
from compas.geometry import Polyline

from compas_nest import _nfp_nest

from .datastructures import nest_sheets
from .result import nest_result

__all__ = ["cut_lines", "cut_result"]

RING, OPEN, SHEET = (
    0,
    1,
    3,
)  # kinds of polylines in the engine; a sheet only tells which lines belong together


class cut_result(Data):
    """Cutting lines, made by [cut_lines][compas_nest.cut_lines].

    Parameters
    ----------
    polylines
        The lines to cut, in cutting order. The machine starts once per polyline.
    sheet_ids
        Sheet of every polyline. -1 = on no sheet.
    shared
        The pieces that two or more parts have in common, for display. They are already in `polylines`.
    length_before
        Length of all outlines, holes and open lines that went in.
    length_after
        Length of `polylines`.
    sheet_edge
        Always 0, since parts are also cut on the edge of the sheet. Kept for older scripts.
    starts_before
        Number of outlines, holes and open lines that went in.
    travel
        Length of the moves between the polylines, without cutting.
    tolerance
        The tolerance that was used.
    name
        Name of the result.

    """

    def __init__(
        self,
        polylines: list[Polyline],
        sheet_ids: list[int],
        shared: list[Line],
        length_before: float,
        length_after: float,
        sheet_edge: float,
        starts_before: int,
        travel: float,
        tolerance: float,
        name: str | None = None,
    ) -> None:
        super().__init__(name=name)
        self.polylines = polylines
        self.sheet_ids = sheet_ids
        self.shared = shared
        self.length_before = length_before
        self.length_after = length_after
        self.sheet_edge = sheet_edge
        self.starts_before = starts_before
        self.travel = travel
        self.tolerance = tolerance

    @property
    def __data__(self) -> dict[str, Any]:
        return {
            "polylines": self.polylines,
            "sheet_ids": self.sheet_ids,
            "shared": self.shared,
            "length_before": self.length_before,
            "length_after": self.length_after,
            "sheet_edge": self.sheet_edge,
            "starts_before": self.starts_before,
            "travel": self.travel,
            "tolerance": self.tolerance,
        }

    @classmethod
    def __from_data__(cls, data: dict[str, Any]) -> Self:
        return cls(**data)

    @property
    def starts_after(self) -> int:
        """Number of polylines to cut."""
        return len(self.polylines)

    @property
    def saved(self) -> float:
        """Share of the length that is saved, from 0 to 1."""
        return 1.0 - self.length_after / self.length_before if self.length_before > 0 else 0.0

    def __repr__(self) -> str:
        return "cut_result(length={:.6g}/{:.6g}, starts={}/{})".format(
            self.length_after, self.length_before, self.starts_after, self.starts_before
        )


def cut_lines(
    layout: nest_result | Sequence[Polyline],
    tolerance: float | None = None,
    order: bool = True,
    sheets: nest_sheets | None = None,
    kerf: float | None = None,
) -> cut_result:
    """Turn parts that touch into cutting lines in which every shared line appears only once.

    The lines are joined to as few polylines as possible, so a laser cuts less and starts less often. Nest with
    the `kerf` of your machine, or with `spacing=0` if the width of the cut does not matter. [opennest][compas_nest.opennest] suits best, because its parts really touch.
    [opennest_collision][compas_nest.opennest_collision] leaves small gaps: use a tolerance of about 0.5 mm, in the unit
    of your outlines.

    Before you cut:

    - A cut has a width, the kerf. Without `kerf`, each part loses half of it on a shared line, and the machine cannot
      compensate for that, because there is a part on both sides.
    - Parts can move when they are cut loose, and a neighbour that uses the same line is then cut wrong. Use tabs, or
      hold the sheet down.
    - Lines that cross are not split. Do not use layouts with overlapping parts.

    Parameters
    ----------
    layout
        The result of a solver or of [pack][compas_nest.pack]. Outlines and holes of the placed parts are cut,
        geometry attached to parts is not. Or polylines in the XY plane: closed ones are outlines and holes, open ones
        are lines to cut.
    tolerance
        Lines closer than this count as one line. No line moves further than this. None = 1/10000 of the middle part
        size, enough for `opennest`.
    order
        Start every line near the end of the last one. False = keep the order of the parts. Lines inside a part always
        come before its outline, and sheets one after the other.
    sheets
        The sheets of the layout. They only give the lines of polylines their `sheet_ids`; a result knows its sheets.
        Parts are always cut all around, also on the edge of a sheet.
    kerf
        Full width of the cut, the same as in the solver. The lines become the path of the tool, so that parts keep the size they were
        drawn with. Set the kerf offset of the laser software to 0. None = the kerf of the result, and 0 for polylines.
        0 = the outlines themselves.

    Returns
    -------
    cut_result

    """

    if tolerance is not None and not (tolerance > 0 and math.isfinite(tolerance)):
        raise ValueError("tolerance must be greater than 0, or None, not {!r}".format(tolerance))

    if kerf is None:
        kerf = layout.kerf if isinstance(layout, nest_result) else 0.0

    if not (kerf >= 0 and math.isfinite(kerf)):
        raise ValueError("kerf must be 0 or more, not {!r}".format(kerf))

    polylines: list[Polyline] = []
    kinds: list[int] = []
    sheet_ids: list[int] = []

    if isinstance(layout, nest_result):
        for group in layout.placed_polylines():
            for part in group["parts"]:
                for ring in [part["outline"], *part["holes"]]:
                    polylines.append(ring)
                    kinds.append(RING)
                    sheet_ids.append(group["sheet_id"])
    else:
        polylines = list(layout)
        kinds = [
            RING if len(line.points) > 2 and line.points[0] == line.points[-1] else OPEN
            for line in polylines
        ]

    for i, sheet in enumerate(sheets.sheets if sheets else []):
        for ring in [sheet["outline"], *sheet.get("holes", [])]:
            polylines.append(ring)
            kinds.append(SHEET)

            if isinstance(layout, nest_result):
                sheet_ids.append(i)

    points: list[Point] = [point for line in polylines for point in line.points]
    xy = [float(value) for point in points for value in (point.x, point.y)]
    sizes = [len(line.points) for line in polylines]

    if kerf > 0:
        sizes, xy, sources, kinds, states, used, close = _nfp_nest.kerf_lines(
            sizes, xy, kinds, sheet_ids, float(kerf)
        )
        heights = [
            z
            for source, size in zip(sources, sizes)
            for z in [polylines[source].points[0].z] * size
        ]
        points = [Point(x, y, z) for x, y, z in zip(xy[::2], xy[1::2], heights)]
        sheet_ids = [sheet_ids[source] for source in sources] if sheet_ids else []
        tolerance = tolerance or used

        if close:
            warnings.warn(
                "Parts are closer than the kerf: set the same kerf in the solver.", stacklevel=2
            )

        closed = sum(1 for state in states if state & 1)

        if closed:
            warnings.warn(
                "{} hole(s) not cut: narrower than the kerf.".format(closed), stacklevel=2
            )

    counts, at, on_sheet, shared, report, starts = _nfp_nest.cut_lines(
        sizes, xy, kinds, sheet_ids, tolerance or 0.0, bool(order)
    )
    lines, first = [], 0

    for count in counts:
        lines.append(Polyline([points[i] for i in at[first : first + count]]))
        first += count

    before, after, sheet_edge, travel, used = report
    common = [Line(points[a], points[b]) for a, b in zip(shared[::2], shared[1::2])]

    return cut_result(lines, on_sheet, common, before, after, sheet_edge, starts, travel, used)

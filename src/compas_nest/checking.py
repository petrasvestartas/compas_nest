"""What would go wrong when a nest is cut."""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any
from typing import Self

from compas.data import Data
from compas.geometry import Line
from compas.geometry import Point
from compas.geometry import Polyline

from compas_nest import _nfp_nest

from .result import nest_result
from .toolpath import tool_path

__all__ = ["check_cuts", "check_result", "finding"]

KINDS = (
    "near",
    "slant",
    "reach",
    "corner",
    "sheet",
    "grain",
    "twice",
    "mark",
    "left_out",
)  # the engine counts them from 1


@dataclass(frozen=True)
class finding:
    """One place that would go wrong, made by [check_cuts][compas_nest.check_cuts]. A number that does not apply is -1."""

    kind: str
    """`near`: two copies overlap or are closer than the kerf. `reach`: an edge the tool cannot reach. `corner`: material stays in sharp
    inside corners. `sheet`: over the edge or a hole of the sheet. `grain`: against the grain. `twice`: the kerf is set twice, or not at all.
    `mark`: an engraving outside its part. `left_out`: copies on no sheet. `slant`: the leaning tool of a slanted part cuts into a neighbour."""
    level: int
    """1 = has to be changed, 2 = to be looked at."""
    part_index: int
    copy_index: int
    """Number of the copy within its part. -1 = every copy."""
    other_part: int
    """The neighbour."""
    other_copy: int
    sheet_id: int
    ring: int
    """Of the part: 0 = the outline, then the holes."""
    edge: int
    """From this point of the ring to the next one."""
    count: int
    """Number of places in `corner`, of which the largest one is given. Otherwise 1."""
    placed: bool
    """True = `point` lies on the sheet, for every copy on that of the first one. False = in the drawing of the part."""
    point: Point
    amount: float
    """Gap (below 0 = overlap), depth or length in your unit, degrees for `grain`, copies for `left_out`."""
    text: str
    """The finding in plain words."""


class check_result(Data):
    """What [check_cuts][compas_nest.check_cuts] found.

    Parameters
    ----------
    findings
        One [finding][compas_nest.finding] for each place, those that have to be changed first.
    summary
        Where nothing was found, and what was not looked at.
    name
        Name of the result.

    """

    def __init__(self, findings: list[finding], summary: str, name: str | None = None) -> None:
        super().__init__(name=name)
        self.findings = findings
        self.summary = summary

    @property
    def __data__(self) -> dict[str, Any]:
        return {"findings": [vars(f) for f in self.findings], "summary": self.summary}

    @classmethod
    def __from_data__(cls, data: dict[str, Any]) -> Self:
        return cls([finding(**f) for f in data["findings"]], data["summary"])

    @property
    def to_change(self) -> list[finding]:
        """The findings that have to be changed before you cut."""
        return [f for f in self.findings if f.level == 1]

    def __str__(self) -> str:
        return "\n".join([f.text for f in self.findings] + [self.summary])

    def __repr__(self) -> str:
        return "check_result(findings={}, to_change={})".format(
            len(self.findings), len(self.to_change)
        )


def check_cuts(
    result: nest_result,
    kerf: float | None = None,
    lines: Sequence[Polyline] | None = None,
    names: Sequence[str] | None = None,
    first_number: int = 0,
    tolerance: float = 0.0,
    paths: Sequence[tool_path] | None = None,
) -> check_result:
    """Look for what would go wrong when a nest is cut.

    Only the geometry is checked. Speed, clamps, tabs and the limits of your machine are not, so no finding never means that
    all is fine: read `summary` too.

    Parameters
    ----------
    result
        The layout, of any solver. Lines and polylines attached to its parts count as engravings.
    kerf
        Full width of the cut. None = the kerf of the result. 0 = not known: everything about the tool is left out.
    lines
        The lines you will cut, for example `cut_lines(result).polylines`. They show whether the kerf is set twice or not at all.
    names
        One name per part for the sentences, in the order you added them. None = their numbers.
    first_number
        First number of parts, copies, sheets and edges in the sentences, 0 or 1. The numbers in the findings always start at 0.
    tolerance
        How far the points may be from the true curves; smaller faults are not told. 0 = the points are exact.
    paths
        For slanted edges one [tool_path][compas_nest.tool_path] per part, nested by its `room`. None = all edges are upright.

    Returns
    -------
    check_result

    """
    parts = result.geo.parts

    if result.sheets is None:
        raise ValueError("the result has no sheets to check, as after pack")

    if names is not None and len(names) != len(parts):
        raise ValueError("{} names for {} parts".format(len(names), len(parts)))

    if paths is not None and len(paths) != len(parts):
        raise ValueError("{} paths for {} parts".format(len(paths), len(parts)))

    if first_number not in (0, 1):
        raise ValueError("first_number must be 0 or 1, not {!r}".format(first_number))

    kerf = result.kerf if kerf is None else kerf

    for key, value in (("kerf", kerf), ("tolerance", tolerance)):
        if not (value >= 0 and math.isfinite(value)):
            raise ValueError("{} must be 0 or more, not {!r}".format(key, value))

    sheets = [(_rings(sheet), float(sheet.get("grain", 0.0))) for sheet in result.sheets.sheets]
    drawn = []

    for i, part in enumerate(parts):
        grain = part.get("grain")
        marks = [
            _xy([a.start, a.end] if isinstance(a, Line) else a.points)
            for a in part.get("attributes", [])
            if isinstance(a, (Line, Polyline))
        ]
        drawn.append(
            (
                names[i] if names is not None else "",
                paths[i].below if paths else _rings(part),
                marks,
                math.nan if grain is None else float(grain),
                bool(part.get("not_opposite", False)),
                int(part.get("copies", 1)),
                paths[i].above if paths else [],
                paths[i].thickness if paths else 0.0,
            )
        )

    placed = []

    for placement in result.placements:
        matrix = (
            [[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]]
            if placement["sheet_id"] < 0
            else result.transformation(placement).matrix
        )
        at = [
            float(matrix[row][column])
            for row, column in ((0, 0), (0, 1), (1, 0), (1, 1), (0, 3), (1, 3))
        ]
        placed.append((placement["part_index"], max(placement["sheet_id"], -1), at))

    found, summary = _nfp_nest.check_cuts(
        sheets,
        drawn,
        placed,
        [_xy(line.points) for line in lines or []],
        float(kerf),
        float(tolerance),
        first_number,
    )
    z = result.sheets.sheets[0]["outline"].points[0].z if sheets else 0.0
    findings = [
        finding(
            KINDS[kind - 1], *numbers, on_sheet, Point(x, y, z if on_sheet else 0.0), amount, text
        )
        for kind, numbers, on_sheet, x, y, amount, text in found
    ]

    return check_result(findings, summary)


def _xy(points: Sequence[Point]) -> list[float]:
    return [float(value) for point in points for value in (point[0], point[1])]


def _rings(shape: Any) -> list[list[float]]:
    """The outline and the holes, without the point that closes them."""
    return [
        _xy(ring.points[:-1] if ring.points[0] == ring.points[-1] else ring.points)
        for ring in [shape["outline"], *shape.get("holes", [])]
    ]

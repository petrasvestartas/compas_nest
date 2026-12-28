"""The path of a leaning tool around plates with slanted edges."""

from collections.abc import Sequence
from dataclasses import dataclass

from compas.geometry import Frame
from compas.geometry import Plane
from compas.geometry import Point
from compas.geometry import Polyline
from compas.geometry import Transformation
from compas.geometry import Vector

from compas_nest import _nfp_nest

from .types import FilePolygon

__all__ = ["tool_move", "tool_path"]


@dataclass(frozen=True)
class tool_move:
    """One move of the tool without a stop, see [tool_path][compas_nest.tool_path]."""

    ring: int
    """Of the plate: 0 = the outline, then the holes."""
    joined: bool
    """True = it starts where the move before it ends."""
    frames: list[Frame]
    """The middle of the flat end of the tool; the z axis points to the holder."""


class tool_path:
    """The way of a round tool along the slanted edges of a flat plate, for a machine with five axes.

    Geometry only: no feeds, entries, tabs or limits of a machine.

    Parameters
    ----------
    below
        Outline and holes of the lower face, on z = 0.
    above
        Outline and holes of the upper face, seen from above. Its points are the other ends of the corner lines, in the same order.
    thickness
        Thickness of the plate.
    diameter
        Diameter of the tool.
    through
        So far below the sheet the highest point of the flat end of the tool is.
    tolerance
        A length, 0 = a thousandth of the diameter.

    Attributes
    ----------
    room
        Outline and holes to nest in place of the plate, with a spacing and a margin of one diameter: larger where the leaning tool goes
        further away from the plate.

    Raises
    ------
    ValueError
        If the two faces do not belong together or the tool finds no way.

    """

    def __init__(
        self,
        below: FilePolygon,
        above: FilePolygon,
        thickness: float,
        diameter: float,
        through: float = 0.0,
        tolerance: float = 0.0,
    ) -> None:
        self.below: list[list[float]] = _face(below)
        self.above: list[list[float]] = _face(above)
        self.thickness: float = float(thickness)

        if [len(ring) for ring in self.below] != [len(ring) for ring in self.above]:
            raise ValueError("both faces need the same number of points")

        self._path = _nfp_nest.ToolPath(
            self.below,
            self.above,
            self.thickness,
            float(diameter),
            float(through),
            float(tolerance),
        )
        outline, *holes = [_polyline(ring) for ring in self._path.room()]
        self.room: FilePolygon = {"name": below.get("name", ""), "outline": outline, "holes": holes}

    def moves(self, transformation: Transformation | None = None) -> list[tool_move]:
        """The moves of the tool, the holes first, with the plate on its left.

        Parameters
        ----------
        transformation
            Where the plate lies, for example `result.transformation(placement)`. None = as drawn.

        Returns
        -------
        list[tool_move]

        """
        m = (transformation or Transformation()).matrix
        at = [
            float(m[row][column])
            for row, column in ((0, 0), (0, 1), (1, 0), (1, 1), (0, 3), (1, 3), (2, 3))
        ]

        return [
            tool_move(ring, joined, [_frame(poses[i : i + 6]) for i in range(0, len(poses), 6)])
            for ring, joined, poses in self._path.moves(at)
        ]


def _face(face: FilePolygon) -> list[list[float]]:
    """The rings without the point that closes them."""
    rings = [face["outline"], *face.get("holes", [])]

    return [
        [
            float(v)
            for p in (r.points[:-1] if r.points[0] == r.points[-1] else r.points)
            for v in p[:2]
        ]
        for r in rings
    ]


def _polyline(ring: Sequence[float]) -> Polyline:
    points = [[x, y, 0.0] for x, y in zip(ring[::2], ring[1::2])]

    return Polyline(points + points[:1])


def _frame(pose: Sequence[float]) -> Frame:
    x, y, z, ax, ay, az = pose

    return Frame.from_plane(Plane(Point(x, y, z), Vector(ax, ay, az)))

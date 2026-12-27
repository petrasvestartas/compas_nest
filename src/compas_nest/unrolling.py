"""Curved surfaces laid flat, ready to be nested."""

import warnings
from collections.abc import Mapping
from collections.abc import Sequence
from typing import Any
from typing import Self

from compas.data import Data
from compas.geometry import NurbsSurface
from compas.geometry import PlanarRegion
from compas.geometry import Polygon
from compas.geometry import Polyline

from compas_nest import _unroll

from .types import FlatPart

__all__ = ["unroll", "unroll_result"]

OUTLINE, HOLE, CREASE = 0, 1, 2  # kinds of lines in the engine
BENT_TWICE, KINK, UNUSABLE, NEARLY = 1, 2, 3, 4  # states of a face; 0 = laid flat

Face = NurbsSurface | Mapping[str, Any] | PlanarRegion | Polygon | Polyline


class unroll_result(Data):
    """Flat parts, made by [unroll][compas_nest.unroll].

    Parameters
    ----------
    parts
        The flat parts, side by side along x: `outline`, `holes`, `creases` and the numbers of their `faces`.
    area
        Area of all faces in space.
    length_error
        Largest difference between the outline of a face when flat and in space, relative to its length: 0.001 = 0.1 %.
    area_error
        Largest difference between the area of a face when flat and in space, relative to its area.
    name
        Name of the result.

    """

    def __init__(
        self,
        parts: list[FlatPart],
        area: float,
        length_error: float,
        area_error: float,
        name: str | None = None,
    ) -> None:
        super().__init__(name=name)
        self.parts = parts
        self.area = area
        self.length_error = length_error
        self.area_error = area_error

    @property
    def __data__(self) -> dict[str, Any]:
        return {
            "parts": self.parts,
            "area": self.area,
            "length_error": self.length_error,
            "area_error": self.area_error,
        }

    @classmethod
    def __from_data__(cls, data: dict[str, Any]) -> Self:
        return cls(**data)

    def __repr__(self) -> str:
        return (
            "unroll_result(parts={}, area={:.6g}, length_error={:.2g}, area_error={:.2g})".format(
                len(self.parts), self.area, self.length_error, self.area_error
            )
        )


def unroll(
    faces: Sequence[Face],
    joints: Sequence[tuple[int, int]] | None = None,
    tolerance: float | None = None,
) -> unroll_result:
    """Lay curved surfaces and planar faces flat, without stretching them.

    Works for every surface that bends in one direction only: cylinders, cones, folded and rolled sheets. Faces that
    share an edge stay together where they can lie flat without overlap.

    Parameters
    ----------
    faces
        NURBS surfaces, whole and not trimmed, and planar faces as regions, polygons or closed polylines. A surface may
        also be its data, the dictionary `NurbsSurface.__data__`: that needs no geometry backend of COMPAS.
    joints
        Pairs of faces that may stay together, as positions in `faces`. None = all that share an edge. An empty list =
        every face becomes a part of its own. An edge is shared if both faces have its two end points. A surface has
        points in its corners and, on its edges, at its knots.
    tolerance
        Length the flat outlines may be off. Larger values give outlines with fewer points. None = 1/100000 of the
        size of the model.

    Returns
    -------
    unroll_result

    Raises
    ------
    ValueError
        If a surface bends in two directions, like a sphere, or a face cannot be used. A surface that is up to 1 % off
        is laid flat with a warning.

    """

    if tolerance is not None and not tolerance > 0:
        raise ValueError("tolerance must be greater than 0, or None, not {!r}".format(tolerance))

    degrees: list[int] = []
    counts: list[int] = []
    knots: list[float] = []
    points: list[float] = []
    loop_counts: list[int] = []
    loop_sizes: list[int] = []
    loop_xyz: list[float] = []

    for face in faces:
        if isinstance(face, (NurbsSurface, Mapping)):
            data = face if isinstance(face, Mapping) else face.__data__
            rows, weights = (
                data["control_points"],
                data["weights"],
            )  # rows along v, points in a row along u
            degrees += [int(data["degree_u"]), int(data["degree_v"])]
            counts += [len(rows[0]), len(rows)]

            for way in "uv":
                knots += [
                    float(knot)
                    for knot, times in zip(data["knots_" + way], data["mults_" + way])
                    for _ in range(times)
                ]

            points += [
                float(value)
                for u in range(len(rows[0]))
                for v in range(len(rows))
                for value in (*rows[v][u], weights[v][u])
            ]
            loop_counts.append(0)
            continue

        loops = (
            [face.outer.points, *(hole.points for hole in face.holes)]
            if isinstance(face, PlanarRegion)
            else [face.points]
        )
        loops = [loop[:-1] if len(loop) > 1 and loop[0] == loop[-1] else loop for loop in loops]
        degrees += [0, 0]
        counts += [0, 0]
        loop_counts.append(len(loops))
        loop_sizes += [len(loop) for loop in loops]
        loop_xyz += [float(value) for loop in loops for point in loop for value in point]

    if joints is not None and not all(0 <= i < len(faces) for pair in joints for i in pair):
        raise ValueError("joints must be pairs of positions in faces")

    pairs = None if joints is None else [int(i) for a, b in joints for i in (a, b)]
    lines, reports = _unroll.unroll(
        degrees,
        counts,
        knots,
        points,
        loop_counts,
        loop_sizes,
        loop_xyz,
        pairs,
        float(tolerance or 0),
    )

    for i, (state, _, size, _, closure, length_error, area_error) in enumerate(reports):
        if state == BENT_TWICE:
            raise ValueError(
                "face {} bends in two directions and cannot lie flat: {:.3g} off over {:.3g}".format(
                    i, closure, size
                )
            )

        if state == KINK:
            raise ValueError(
                "face {} has a kink, or a corner where its parameters break down: split it there".format(
                    i
                )
            )

        if state == UNUSABLE:
            raise ValueError(
                "face {} cannot be used: its outline has no area, or it is not flat".format(i)
            )

        if state == NEARLY:
            text = "face {} bends a little in two directions: laid flat, its length is {:.2g} % off and its area {:.2g} %"
            warnings.warn(text.format(i, 100 * length_error, 100 * area_error), stacklevel=2)

    parts: list[FlatPart] = []

    for i, part in enumerate(lines):
        found: dict[int, list[Polyline]] = {OUTLINE: [], HOLE: [], CREASE: []}

        for kind, xy in part:
            line = [[x, y, 0.0] for x, y in zip(xy[::2], xy[1::2])]
            found[kind].append(Polyline(line if kind == CREASE else [*line, line[0]]))

        parts.append(
            {
                "outline": found[OUTLINE][0],
                "holes": found[HOLE],
                "creases": found[CREASE],
                "faces": [f for f, report in enumerate(reports) if report[1] == i],
            }
        )

    return unroll_result(
        parts,
        area=sum(report[3] for report in reports),
        length_error=max((report[5] for report in reports), default=0.0),
        area_error=max((report[6] for report in reports), default=0.0),
    )

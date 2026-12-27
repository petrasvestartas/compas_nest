"""Containers for the parts to nest and the sheets to nest into."""

import math
import os
import warnings
from collections.abc import Sequence
from typing import Any
from typing import Self

from compas.data import Data
from compas.geometry import Geometry
from compas.geometry import Polyline

from compas_nest import _nfp_nest

from .files import read_polygons
from .types import Part
from .types import Sheet

__all__ = ["nest_geo", "nest_sheets"]


def _ring_xy(polyline: Polyline, ox: float = 0.0, oy: float = 0.0) -> tuple[int, list[float]]:
    """Number of points and flat coordinates of a ring relative to (ox, oy), without the closing point."""
    points = list(polyline.points)

    if len(points) >= 2 and points[0] == points[-1]:
        points = points[:-1]

    flat: list[float] = []

    for p in points:
        flat += [float(p[0]) - ox, float(p[1]) - oy]

    return len(points), flat


class nest_geo(Data):
    """The parts to nest.

    Parameters
    ----------
    parts
        Parts as dictionaries with `outline`, `holes`, `copies`, `rotations`, `grain`, `not_opposite` and `attributes`. Use
        [add_part][compas_nest.nest_geo.add_part] to add them one by one.
    name
        Name of the container.

    """

    def __init__(self, parts: list[Part] | None = None, name: str | None = None) -> None:
        super().__init__(name=name)
        self.parts: list[Part] = parts or []

    @property
    def __data__(self) -> dict[str, Any]:
        return {
            "parts": [
                {
                    "outline": part["outline"],
                    "holes": list(part.get("holes", [])),
                    "copies": int(part.get("copies", 1)),
                    "rotations": int(part.get("rotations", 0)),
                    "attributes": list(part.get("attributes", [])),
                    **(
                        {
                            "grain": float(part.get("grain", 0.0)),
                            "not_opposite": bool(part.get("not_opposite", False)),
                        }
                        if part.get("grain") is not None
                        else {}
                    ),
                }
                for part in self.parts
            ]
        }

    @classmethod
    def __from_data__(cls, data: dict[str, Any]) -> Self:
        return cls(parts=data["parts"])

    @classmethod
    def from_file(cls, path: str | os.PathLike[str], tolerance: float = 0.0) -> Self:
        """Read parts from an OBJ, PLY or JSON file, one of every polygon. See [read_polygons][compas_nest.read_polygons].

        Parameters
        ----------
        path
            The file.
        tolerance
            A length: smaller differences do not count. 0 = 1 / 100000 of the size of the file.

        Returns
        -------
        nest_geo

        """
        geo = cls()

        for polygon in read_polygons(path, tolerance):
            geo.add_part(polygon["outline"], polygon["holes"])

        return geo

    def add_part(
        self,
        outline: Polyline,
        holes: Sequence[Polyline] | None = None,
        copies: int = 1,
        attributes: Sequence[Geometry] | None = None,
        rotations: int = 0,
        grain: float | None = None,
        not_opposite: bool = False,
    ) -> int:
        """Add a part.

        Parameters
        ----------
        outline
            Closed outline in the XY plane.
        holes
            Closed outlines of the holes.
        copies
            Number of copies to nest.
        attributes
            Geometry that moves with the part, such as points, lines or text.
        rotations
            Angles this part may use. 0 = the setting of the solver. 1 = none, the part stays as drawn. 2 = 0 and 180 degrees. 4 = quarter turns. N = steps of 360 / N degrees.
        grain
            Direction of the grain of the part in the drawing, in degrees from x, counter-clockwise. The part lies with it along the
            grain of the sheet. None = no grain, the part turns as `rotations` allows.
        not_opposite
            True = the grain points the same way on every part, for patterns with a top and a bottom. False = parts may also be
            turned by 180 degrees.

        Returns
        -------
        int
            Index of the part.

        """
        self.parts.append(
            {
                "outline": outline,
                "holes": list(holes or []),
                "copies": int(copies),
                "rotations": max(0, int(rotations)),
                "attributes": list(attributes or []),
            }
        )

        if grain is not None:
            if not math.isfinite(grain):
                raise ValueError(
                    "grain must be an angle in degrees, or None, not {!r}".format(grain)
                )

            self.parts[-1]["grain"] = float(grain)
            self.parts[-1]["not_opposite"] = bool(not_opposite)

        return len(self.parts) - 1

    def _to_arrays(self) -> dict[str, Any]:
        """Flat arrays of all parts, in the coordinates they were drawn in, for the engine bindings."""
        arrays: dict[str, list] = {
            key: []
            for key in (
                "part_sizes",
                "part_xy",
                "copies",
                "rotations",
                "part_hole_counts",
                "part_hole_sizes",
                "part_hole_xy",
                "part_grain",
                "part_not_opposite",
            )
        }

        for part in self.parts:
            n, xy = _ring_xy(part["outline"])
            arrays["part_sizes"].append(n)
            arrays["part_xy"] += xy
            arrays["copies"].append(max(1, int(part.get("copies", 1))))
            arrays["rotations"].append(max(0, int(part.get("rotations", 0))))
            grain = part.get("grain")
            arrays["part_grain"].append(math.nan if grain is None else float(grain))
            arrays["part_not_opposite"].append(int(part.get("not_opposite", False)))
            holes = part.get("holes", [])
            arrays["part_hole_counts"].append(len(holes))

            for hole in holes:
                n, xy = _ring_xy(hole)
                arrays["part_hole_sizes"].append(n)
                arrays["part_hole_xy"] += xy

        return arrays


class nest_sheets(Data):
    """The sheets to nest into. They can have any outline.

    Parameters
    ----------
    sheets
        Sheets as dictionaries with `outline`, `holes` and `grain`. Use [add_sheet][compas_nest.nest_sheets.add_sheet] to add
        them one by one.
    name
        Name of the container.

    """

    def __init__(self, sheets: list[Sheet] | None = None, name: str | None = None) -> None:
        super().__init__(name=name)
        self.sheets: list[Sheet] = sheets or []

    @property
    def __data__(self) -> dict[str, Any]:
        return {"sheets": [{**s, "holes": list(s.get("holes", []))} for s in self.sheets]}

    @classmethod
    def __from_data__(cls, data: dict[str, Any]) -> Self:
        return cls(sheets=data["sheets"])

    def add_sheet(
        self,
        outline: Polyline,
        holes: Sequence[Polyline] | None = None,
        count: int | None = 1,
        grain: float = 0.0,
    ) -> int:
        """Add a sheet.

        Parameters
        ----------
        outline
            Closed outline in the XY plane.
        holes
            Closed outlines of areas that stay empty.
        count
            How many of this sheet you have, all in the same place. None or 0 = as many as the parts need: the first where
            it is drawn, the others to the right of everything. See `sheets` of [nest_result][compas_nest.nest_result].
        grain
            Direction of the grain of the sheet in the drawing, in degrees from x, counter-clockwise. Sheets of one nest may differ by
            90 degrees only. 0 = along x. Only counts for parts with a grain.

        Returns
        -------
        int
            Index of the sheet, the first one if there are more.

        """

        if count is not None and count < 0:
            raise ValueError("count must not be negative")

        if not math.isfinite(grain):
            raise ValueError("grain must be an angle in degrees, not {!r}".format(grain))

        first = len(self.sheets)

        for _ in range(count or 1):
            self.sheets.append({"outline": outline, "holes": list(holes or [])})

            if grain:
                self.sheets[-1]["grain"] = float(grain)

        if not count:
            self.sheets[-1]["count"] = 0

        return first

    @classmethod
    def from_file(cls, path: str | os.PathLike[str], tolerance: float = 0.0) -> Self:
        """Read sheets from an OBJ, PLY or JSON file, one of every polygon. See [read_polygons][compas_nest.read_polygons].

        Parameters
        ----------
        path
            The file.
        tolerance
            A length: smaller differences do not count. 0 = 1 / 100000 of the size of the file.

        Returns
        -------
        nest_sheets

        """
        sheets = cls()

        for polygon in read_polygons(path, tolerance):
            sheets.add_sheet(polygon["outline"], polygon["holes"])

        return sheets

    @classmethod
    def from_size(
        cls,
        width: float,
        height: float,
        count: int | None = None,
        gap: float | None = None,
        grain: float = 0.0,
    ) -> Self:
        """Make equal rectangular sheets, side by side.

        Parameters
        ----------
        width
            Width of a sheet.
        height
            Height of a sheet.
        count
            Number of sheets you have. None or 0 = as many as the parts need.
        gap
            Distance between sheets. None = a tenth of the width.
        grain
            Direction of the grain of the sheet in the drawing, in degrees from x, counter-clockwise. Sheets of one nest may differ by
            90 degrees only. 0 = along x. Only counts for parts with a grain.

        Returns
        -------
        nest_sheets

        """
        gap = 0.1 * width if gap is None else gap
        sheets = cls()

        for i in range(count or 1):
            x = i * (width + gap)
            sheets.add_sheet(
                Polyline(
                    [
                        [x, 0, 0],
                        [x + width, 0, 0],
                        [x + width, height, 0],
                        [x, height, 0],
                        [x, 0, 0],
                    ]
                ),
                count=1 if count else None,
                grain=grain,
            )

        if not count:
            sheets.sheets[0]["gap"] = float(gap)

        return sheets

    @property
    def as_needed(self) -> bool:
        """Whether there are as many as the parts need of at least one sheet."""
        return any(sheet.get("count") == 0 for sheet in self.sheets)

    def _for_nest(
        self, geo: nest_geo, spacing: float, sheet_spacing: float, strict: bool
    ) -> "tuple[nest_sheets, list[int]]":
        """These sheets, then enough copies of those without a number, and the indices of the ones a solver gets."""
        margin = max(0.0, sheet_spacing - 0.5 * spacing)
        rings = [
            [_ring_xy(ring)[1] for ring in (sheet["outline"], *sheet.get("holes", []))]
            for sheet in self.sheets
        ]
        problems = _nfp_nest.sheet_problems(rings, margin)

        if problems and all(problems):
            raise ValueError(
                "no sheet can be used: no area is left inside the edge spacing, or a hole cannot be grown by it"
            )

        for kind, reason in (
            (1, "no area is left inside the edge spacing"),
            (2, "a hole cannot be grown by the edge spacing"),
        ):
            numbers = [str(index) for index, problem in enumerate(problems) if problem == kind]

            if numbers:
                warnings.warn(
                    "sheet {} not used: {}".format(", ".join(numbers), reason),
                    skip_file_prefixes=(os.path.dirname(__file__),),
                )

        if not self.as_needed or not geo.parts:
            return self, [index for index, problem in enumerate(problems) if not problem]

        boxes: list[float] = []

        for part in geo.parts:
            for axis in (0, 1):
                values = [float(p[axis]) for p in part["outline"].points]
                boxes.append(max(values) - min(values) + spacing)

        open_ = [
            sheet.get("count") == 0 and not problem for sheet, problem in zip(self.sheets, problems)
        ]
        found = [(index, 0.0, 0.0) for index in range(len(self.sheets))]

        if any(open_):
            found = _nfp_nest.sheets_as_needed(
                rings,
                open_,
                [float(sheet.get("gap", -1.0)) for sheet in self.sheets],
                margin,
                boxes,
                [max(1, int(part.get("copies", 1))) for part in geo.parts],
                strict,
            )

        out = nest_sheets(name=self.name)

        for index, dx, dy in found:
            sheet = self.sheets[index]
            out.add_sheet(
                sheet["outline"].translated([dx, dy, 0]),
                [hole.translated([dx, dy, 0]) for hole in sheet.get("holes", [])],
                grain=sheet.get("grain", 0.0),
            )

        return out, [at for at, (index, _, _) in enumerate(found) if not problems[index]]

    def origins(self) -> list[tuple[float, float]]:
        """Lower left corner of the bounding box of every sheet. Placements are relative to it.

        Returns
        -------
        list[tuple[float, float]]

        """
        return [
            (
                min(float(p[0]) for p in sheet["outline"].points),
                min(float(p[1]) for p in sheet["outline"].points),
            )
            for sheet in self.sheets
        ]

    def _to_arrays(self, usable: Sequence[int]) -> dict[str, Any]:
        """Flat arrays of the sheets with these indices, each one relative to its origin, for the engine bindings."""
        arrays: dict[str, list] = {
            key: []
            for key in (
                "sheet_sizes",
                "sheet_xy",
                "sheet_hole_counts",
                "sheet_hole_sizes",
                "sheet_hole_xy",
                "sheet_grain",
            )
        }
        origins = self.origins()

        for index in usable:
            sheet, origin = self.sheets[index], origins[index]
            n, xy = _ring_xy(sheet["outline"], *origin)
            arrays["sheet_sizes"].append(n)
            arrays["sheet_xy"] += xy
            arrays["sheet_grain"].append(float(sheet.get("grain", 0.0)))
            holes = sheet.get("holes", [])
            arrays["sheet_hole_counts"].append(len(holes))

            for hole in holes:
                n, xy = _ring_xy(hole, *origin)
                arrays["sheet_hole_sizes"].append(n)
                arrays["sheet_hole_xy"] += xy

        return arrays

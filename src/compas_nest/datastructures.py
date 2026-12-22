"""Containers for the parts to nest and the sheets to nest into."""

from collections.abc import Sequence
from typing import Any
from typing import Self

from compas.data import Data
from compas.geometry import Geometry
from compas.geometry import Polyline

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
        Parts as dictionaries with `outline`, `holes`, `copies`, `rotations` and `attributes`. Use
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
                }
                for part in self.parts
            ]
        }

    @classmethod
    def __from_data__(cls, data: dict[str, Any]) -> Self:
        return cls(parts=data["parts"])

    def add_part(
        self,
        outline: Polyline,
        holes: Sequence[Polyline] | None = None,
        copies: int = 1,
        attributes: Sequence[Geometry] | None = None,
        rotations: int = 0,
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
            Angles this part may use. 0 = the setting of the solver. 1 = none, the part stays as drawn, for example
            because of the grain direction. 2 = 0 and 180 degrees. 4 = quarter turns. N = steps of 360 / N degrees.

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
        return len(self.parts) - 1

    def _to_arrays(self) -> dict[str, Any]:
        """Flat arrays of all parts, in the coordinates they were drawn in, for the engine bindings."""
        arrays: dict[str, list] = {key: [] for key in ("part_sizes", "part_xy", "copies", "rotations", "part_hole_counts", "part_hole_sizes", "part_hole_xy")}
        for part in self.parts:
            n, xy = _ring_xy(part["outline"])
            arrays["part_sizes"].append(n)
            arrays["part_xy"] += xy
            arrays["copies"].append(max(1, int(part.get("copies", 1))))
            arrays["rotations"].append(max(0, int(part.get("rotations", 0))))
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
        Sheets as dictionaries with `outline` and `holes`. Use [add_sheet][compas_nest.nest_sheets.add_sheet] to add
        them one by one.
    name
        Name of the container.

    """

    def __init__(self, sheets: list[Sheet] | None = None, name: str | None = None) -> None:
        super().__init__(name=name)
        self.sheets: list[Sheet] = sheets or []

    @property
    def __data__(self) -> dict[str, Any]:
        return {"sheets": [{"outline": sheet["outline"], "holes": list(sheet.get("holes", []))} for sheet in self.sheets]}

    @classmethod
    def __from_data__(cls, data: dict[str, Any]) -> Self:
        return cls(sheets=data["sheets"])

    def add_sheet(self, outline: Polyline, holes: Sequence[Polyline] | None = None) -> int:
        """Add a sheet.

        Parameters
        ----------
        outline
            Closed outline in the XY plane.
        holes
            Closed outlines of areas that stay empty.

        Returns
        -------
        int
            Index of the sheet.

        """
        self.sheets.append({"outline": outline, "holes": list(holes or [])})
        return len(self.sheets) - 1

    @classmethod
    def from_size(cls, width: float, height: float, count: int = 1, gap: float | None = None) -> Self:
        """Make equal rectangular sheets, side by side.

        Parameters
        ----------
        width
            Width of a sheet.
        height
            Height of a sheet.
        count
            Number of sheets.
        gap
            Distance between sheets. None = a tenth of the width.

        Returns
        -------
        nest_sheets

        """
        gap = 0.1 * width if gap is None else gap
        sheets = cls()
        for i in range(count):
            x = i * (width + gap)
            sheets.add_sheet(Polyline([[x, 0, 0], [x + width, 0, 0], [x + width, height, 0], [x, height, 0], [x, 0, 0]]))
        return sheets

    def origins(self) -> list[tuple[float, float]]:
        """Lower left corner of the bounding box of every sheet. Placements are relative to it.

        Returns
        -------
        list[tuple[float, float]]

        """
        return [(min(float(p[0]) for p in sheet["outline"].points), min(float(p[1]) for p in sheet["outline"].points)) for sheet in self.sheets]

    def _to_arrays(self) -> dict[str, Any]:
        """Flat arrays of all sheets, each one relative to its origin, for the engine bindings."""
        arrays: dict[str, list] = {key: [] for key in ("sheet_sizes", "sheet_xy", "sheet_hole_counts", "sheet_hole_sizes", "sheet_hole_xy")}
        for sheet, origin in zip(self.sheets, self.origins()):
            n, xy = _ring_xy(sheet["outline"], *origin)
            arrays["sheet_sizes"].append(n)
            arrays["sheet_xy"] += xy
            holes = sheet.get("holes", [])
            arrays["sheet_hole_counts"].append(len(holes))
            for hole in holes:
                n, xy = _ring_xy(hole, *origin)
                arrays["sheet_hole_sizes"].append(n)
                arrays["sheet_hole_xy"] += xy
        return arrays

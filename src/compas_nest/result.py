"""The result of a nest: where every part goes, and the placed geometry."""

import math
import os
from typing import Any
from typing import Self

from compas.data import Data
from compas.data import json_dump
from compas.geometry import Transformation

from .datastructures import nest_geo
from .datastructures import nest_sheets
from .types import PlacedSheet
from .types import Placement

__all__ = ["nest_result"]


class nest_result(Data):
    """Placements made by a solver, or by [pack][compas_nest.pack].

    A placement turns a part as you drew it into the placed part:

        placed = rotation(angle) * part + (tx, ty) + origin of the sheet

    The rotation is about the world origin and `angle` is in radians. If the placement is mirrored, x becomes -x
    before the rotation.

    Parameters
    ----------
    placements
        One entry per copy, copies of one part next to each other, parts in input order. `sheet_id` is -1 for copies
        that were not placed.
    geo
        The parts. `part_index` of a placement counts through them.
    sheet_origins
        Lower left corner of the bounding box of every sheet.
    n_sheets
        Number of sheets in use.
    fitness
        Fitness of the layout, from the NFP engine only.
    overlaps
        Pairs of parts that overlap, from the collision engine only. Do not cut a layout with overlaps.
    sheets
        The sheets of the layout: those that were given, then the copies in use of a sheet without a number.
    kerf
        Full width of the cut that the solver left room for. [cut_lines][compas_nest.cut_lines] uses it.
    messages
        What you should know about the layout, one sentence each: parts left out, a spacing raised to the kerf, holes and notches
        that are too narrow for it.
    name
        Name of the result.

    """

    def __init__(
        self,
        placements: list[Placement],
        geo: nest_geo,
        sheet_origins: list[tuple[float, float]],
        n_sheets: int,
        fitness: float | None = None,
        name: str | None = None,
        overlaps: int | None = None,
        sheets: nest_sheets | None = None,
        kerf: float = 0.0,
        messages: list[str] | None = None,
    ) -> None:
        super().__init__(name=name)
        self.placements = placements
        self.geo = geo
        self.sheet_origins = sheet_origins
        self.n_sheets = n_sheets
        self.fitness = fitness
        self.overlaps = overlaps
        self.sheets = sheets
        self.kerf = kerf
        self.messages: list[str] = messages or []

    @property
    def __data__(self) -> dict[str, Any]:
        return {
            "placements": [dict(p) for p in self.placements],
            "geo": self.geo,
            "sheet_origins": [[float(o[0]), float(o[1])] for o in self.sheet_origins],
            "n_sheets": int(self.n_sheets),
            "fitness": self.fitness,
            "overlaps": self.overlaps,
            "sheets": self.sheets,
            "kerf": self.kerf,
            "messages": self.messages,
        }

    @classmethod
    def __from_data__(cls, data: dict[str, Any]) -> Self:
        return cls(
            data["placements"],
            data["geo"],
            [tuple(o) for o in data["sheet_origins"]],
            data["n_sheets"],
            data.get("fitness"),
            overlaps=data.get("overlaps"),
            sheets=data.get("sheets"),
            kerf=data.get("kerf", 0.0),
            messages=data.get("messages"),
        )

    @property
    def placed(self) -> list[Placement]:
        """Placements of the copies that are on a sheet."""
        return [p for p in self.placements if p["sheet_id"] >= 0]

    @property
    def unplaced(self) -> list[Placement]:
        """Placements of the copies that found no place."""
        return [p for p in self.placements if p["sheet_id"] < 0]

    def transformation(self, placement: Placement) -> Transformation:
        """Transformation from the part as drawn to its place.

        Parameters
        ----------
        placement
            A placement with a sheet.

        Returns
        -------
        Transformation

        """
        ox, oy = self.sheet_origins[placement["sheet_id"]]
        c, s = math.cos(placement["angle"]), math.sin(placement["angle"])
        flip = -1.0 if placement.get("mirrored") else 1.0

        return Transformation(
            [
                [flip * c, -s, 0.0, ox + placement["tx"]],
                [flip * s, c, 0.0, oy + placement["ty"]],
                [0.0, 0.0, 1.0, 0.0],
                [0.0, 0.0, 0.0, 1.0],
            ]
        )

    def placed_polylines(self, geo: nest_geo | None = None) -> list[PlacedSheet]:
        """The placed geometry, sheet by sheet.

        Parameters
        ----------
        geo
            Other parts to place in the same way, for example the original parts after nesting parts from
            [offset_geo][compas_nest.offset_geo].

        Returns
        -------
        list[PlacedSheet]
            One dictionary per sheet in use, with `sheet_id` and `parts`. Every part has `part_index`,
            `transformation`, `outline`, `holes` and `attributes`.

        """
        source = (geo or self.geo).parts
        groups: dict[int, PlacedSheet] = {}

        for placement in self.placed:
            X = self.transformation(placement)
            part = source[placement["part_index"]]
            sheet = groups.setdefault(
                placement["sheet_id"], {"sheet_id": placement["sheet_id"], "parts": []}
            )
            sheet["parts"].append(
                {
                    "part_index": placement["part_index"],
                    "transformation": X,
                    "outline": part["outline"].transformed(X),
                    "holes": [h.transformed(X) for h in part.get("holes", [])],
                    "attributes": [a.transformed(X) for a in part.get("attributes", [])],
                }
            )

        return [groups[i] for i in sorted(groups)]

    def to_json(self, filepath: str | os.PathLike[str], geo: nest_geo | None = None) -> str:  # type: ignore[override]
        """Write the placed geometry and the transformations to a COMPAS JSON file.

        To save the result itself, use `compas.json_dump`.

        Parameters
        ----------
        filepath
            The file. Missing folders are created.
        geo
            Other parts to place in the same way, see [placed_polylines][compas_nest.nest_result.placed_polylines].

        Returns
        -------
        str
            The path of the file.

        """
        path = _prepare(filepath)
        json_dump({"n_sheets": self.n_sheets, "sheets": self.placed_polylines(geo=geo)}, path)

        return path

    def to_obj(self, filepath: str | os.PathLike[str], geo: nest_geo | None = None) -> str:  # type: ignore[override]
        """Write the placed outlines and holes to an OBJ file as closed polylines.

        Parameters
        ----------
        filepath
            The file. Missing folders are created.
        geo
            Other parts to place in the same way, see [placed_polylines][compas_nest.nest_result.placed_polylines].

        Returns
        -------
        str
            The path of the file.

        """
        path = _prepare(filepath)
        lines = ["# compas_nest placed geometry"]
        first = 1

        for group in self.placed_polylines(geo=geo):
            for part in group["parts"]:
                for ring in [part["outline"], *part["holes"]]:
                    points = list(ring.points)

                    if len(points) >= 2 and points[0] == points[-1]:
                        points = points[:-1]

                    lines += [
                        "v {} {} {}".format(float(p[0]), float(p[1]), float(p[2])) for p in points
                    ]
                    lines.append(
                        "l "
                        + " ".join(str(first + i % len(points)) for i in range(len(points) + 1))
                    )
                    first += len(points)

        with open(path, "w") as f:
            f.write("\n".join(lines) + "\n")

        return path

    @classmethod
    def _from_engine(
        cls,
        layout: tuple[Any, ...],
        geo: nest_geo,
        sheet_origins: list[tuple[float, float]],
        fitness: float | None = None,
        overlaps: int | None = None,
    ) -> Self:
        *columns, mirrored, n_sheets = layout
        placements: list[Placement] = []

        for i, (part, sheet, angle, tx, ty) in enumerate(zip(*columns)):
            placement: Placement = {
                "part_index": part,
                "sheet_id": sheet,
                "angle": angle,
                "tx": tx,
                "ty": ty,
            }

            if mirrored and mirrored[i]:
                placement["mirrored"] = True

            placements.append(placement)

        return cls(placements, geo, sheet_origins, n_sheets, fitness, overlaps=overlaps)

    def __repr__(self) -> str:
        return "nest_result(placed={}/{}, n_sheets={}, fitness={})".format(
            len(self.placed), len(self.placements), self.n_sheets, self.fitness
        )


def _prepare(filepath: str | os.PathLike[str]) -> str:
    path = os.fspath(filepath)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    return path

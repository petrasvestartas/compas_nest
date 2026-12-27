"""Dictionaries used for parts, sheets and placements."""

from typing import NotRequired
from typing import TypedDict

from compas.geometry import Frame
from compas.geometry import Geometry
from compas.geometry import Polyline
from compas.geometry import Transformation

__all__ = [
    "FilePolygon",
    "FlatPart",
    "Label",
    "Part",
    "PlacedPart",
    "PlacedSheet",
    "Placement",
    "Sheet",
]


class Part(TypedDict):
    """A part to nest. `rotations` limits its angles, see [nest_geo.add_part][compas_nest.nest_geo.add_part]. `grain` and `not_opposite` are only there when
    the part has a grain."""

    outline: Polyline
    holes: NotRequired[list[Polyline]]
    copies: NotRequired[int]
    rotations: NotRequired[int]
    attributes: NotRequired[list[Geometry]]
    grain: NotRequired[float]
    not_opposite: NotRequired[bool]


class Sheet(TypedDict):
    """A sheet to nest into. Parts stay out of the holes. `count` = 0: as many of it as the parts need, `gap` apart.
    `grain` in degrees, only there when it is not 0."""

    outline: Polyline
    holes: NotRequired[list[Polyline]]
    count: NotRequired[int]
    gap: NotRequired[float]
    grain: NotRequired[float]


class Placement(TypedDict):
    """Where one copy of a part goes, see [nest_result][compas_nest.nest_result]. `mirrored` is only there when true."""

    part_index: int
    sheet_id: int
    angle: float
    tx: float
    ty: float
    mirrored: NotRequired[bool]


class PlacedPart(TypedDict):
    """One placed copy of a part."""

    part_index: int
    transformation: Transformation
    outline: Polyline
    holes: list[Polyline]
    attributes: list[Geometry]


class PlacedSheet(TypedDict):
    """The placed parts of one sheet."""

    sheet_id: int
    parts: list[PlacedPart]


class Label(TypedDict):
    """A text on a nested part, see [part_labels][compas_nest.part_labels]."""

    part_index: int
    copy: int
    sheet_id: int
    text: str
    frame: Frame
    angle: float
    height: float
    polylines: list[Polyline]


class FilePolygon(TypedDict):
    """An outline with holes from a file, see [read_polygons][compas_nest.read_polygons]. `name` is that of its object, or empty."""

    name: str
    outline: Polyline
    holes: list[Polyline]


class FlatPart(TypedDict):
    """Faces laid flat as one part, see [unroll][compas_nest.unroll]. `creases` are the edges between them."""

    outline: Polyline
    holes: list[Polyline]
    creases: list[Polyline]
    faces: list[int]

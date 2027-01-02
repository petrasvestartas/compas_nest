"""Dictionaries used for parts, sheets and placements."""

from typing import NotRequired
from typing import TypedDict

from compas.geometry import Frame
from compas.geometry import Geometry
from compas.geometry import Line
from compas.geometry import Point
from compas.geometry import Polyline
from compas.geometry import Transformation

__all__ = [
    "FilePolygon",
    "FlatPart",
    "Label",
    "MeshPiece",
    "MeshTry",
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


class MeshPiece(TypedDict):
    """Faces of a mesh laid flat as one piece, see [mesh_unroll][compas_nest.mesh_unroll]."""

    outline: Polyline
    holes: list[Polyline]
    slits: list[Polyline]  # cuts inside the piece, without width
    mountains: list[Line]  # fold away from the viewer
    valleys: list[Line]  # fold towards the viewer
    flap_folds: list[Line]  # where flaps bend; the outline goes round them
    rivets: list[tuple[int, Point]]  # middles of holes; the two holes of a rivet have one number
    labels: list[tuple[int, Point]]  # a number per side to join, the same on both sides
    lines: list[tuple[int, Polyline]]  # drawn on the mesh: place in the list given, flat line
    points: list[tuple[int, Point]]  # the same for points
    faces: list[int]
    fits: bool  # on the sheet


class MeshTry(TypedDict):
    """One way to cut a mesh that `shape="best"` has tried, see [mesh_unroll][compas_nest.mesh_unroll]."""

    shape: str
    regular: float
    pieces: int
    sheets: float  # estimated, the last one by the share in use
    fill: float  # area of the pieces over that of their smallest rectangles
    taken: bool

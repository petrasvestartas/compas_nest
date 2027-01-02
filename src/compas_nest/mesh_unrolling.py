"""Meshes laid flat in pieces, ready to be nested."""

import math
from collections.abc import Sequence
from typing import Any
from typing import Literal
from typing import Self

from compas.data import Data
from compas.datastructures import Mesh
from compas.geometry import Line
from compas.geometry import Point
from compas.geometry import Polyline

from compas_nest import _mesh_unroll

from .types import MeshPiece
from .types import MeshTry

__all__ = ["mesh_unroll", "mesh_unroll_result"]

OUTLINE, HOLE, MOUNTAIN, VALLEY, FLAT, SLIT, CARRIED, FLAP, RIVET = range(
    9
)  # kinds of lines in the engine
CUT = 2  # state of an edge
SHAPES = ["free", "straight", "curved", "blocks", "best", "stripes"]
DIRECTIONS = ["best", "along", "across", "diagonal"]
FLAPS = [None, "one", "both", "all"]
ORDERS = {"best": 0, "length": 1, "angle": 2, "mixed": 3, "middle": 4, "size": 5}


class mesh_unroll_result(Data):
    """Flat pieces of a mesh, made by [mesh_unroll][compas_nest.mesh_unroll].

    Parameters
    ----------
    pieces
        The flat pieces, side by side along x, the largest first: `outline`, `holes`, `slits`, the folds `mountains`
        and `valleys`, the `flap_folds`, the `rivets`, the `labels` of the sides to join, the `lines` and `points` that went along, and the keys of their `faces`.
    mesh
        The flat mesh. Its faces have the keys of the mesh in space.
    space
        The mesh in space: the one that was given, or for `shape="stripes"` the new one made of stripes.
    length_error
        Largest change of a side of a face, relative to its length: 0.001 = 0.1 %.
    area_error
        Largest change of the area of a triangle, relative to it.
    tries
        What `shape="best"` has tried: shape, number of pieces, estimated sheets. Empty for other shapes.
    name
        Name of the result.

    """

    def __init__(
        self,
        pieces: list[MeshPiece],
        mesh: Mesh,
        length_error: float,
        area_error: float,
        tries: list[MeshTry] | None = None,
        space: Mesh | None = None,
        name: str | None = None,
    ) -> None:
        super().__init__(name=name)
        self.pieces = pieces
        self.mesh = mesh
        self.length_error = length_error
        self.area_error = area_error
        self.tries: list[MeshTry] = tries or []
        self.space = space

    @property
    def __data__(self) -> dict[str, Any]:
        return {
            "pieces": self.pieces,
            "mesh": self.mesh,
            "length_error": self.length_error,
            "area_error": self.area_error,
            "tries": self.tries,
            "space": self.space,
        }

    @classmethod
    def __from_data__(cls, data: dict[str, Any]) -> Self:
        return cls(**data)

    def __repr__(self) -> str:
        return "mesh_unroll_result(pieces={}, length_error={:.2g}, area_error={:.2g})".format(
            len(self.pieces), self.length_error, self.area_error
        )


def mesh_unroll(
    mesh: Mesh,
    flatten: bool = False,
    order: Literal["best", "length", "angle", "mixed", "middle", "size"] = "best",
    shape: Literal["free", "straight", "curved", "blocks", "best", "stripes"] = "free",
    regular: float | None = None,
    straightness: float = 0.0,
    cuts: Sequence[tuple[int, int]] = (),
    weights: dict[tuple[int, int], float] | None = None,
    max_faces: int | None = None,
    min_faces: int | None = None,
    max_angle: float | None = None,
    max_stretch: float | None = None,
    sheet: tuple[float, float] | None = None,
    lines: Sequence[Polyline] = (),
    points: Sequence[Point] = (),
    tolerance: float | None = None,
    gap: float | None = None,
    direction: Literal["best", "along", "across", "diagonal"] = "best",
    guides: Sequence[Polyline] = (),
    stripe_width: float | None = None,
    stripe_length: float | None = None,
    flaps: Literal["one", "both", "all"] | None = None,
    flap_width: float | None = None,
    flap_angle: float = 60.0,
    rivet_size: float | None = None,
    rivet_spacing: float | None = None,
) -> mesh_unroll_result:
    """Lay a mesh flat in pieces without overlaps: most edges fold, the others are cut.

    Kruskal's algorithm on the graph of the faces decides which edges fold. Faces may have any number of corners.

    Parameters
    ----------
    mesh
        The mesh. A face that is not flat is split into triangles.
    flatten
        True = smooth pieces are stretched flat as a whole (boundary first flattening): angles are kept, areas are not.
        False = every face keeps its shape.
    order
        What stays together first: long edges, flat edges, both alike (mixed), what is near the middle of the mesh, or
        large faces (size).
        best = all are tried, and the result with the fewest pieces is taken.
    shape
        free = whatever gives few pieces. straight = strips along a line, curved = also along an arc, blocks = groups that
        fill a rectangle. best = all these are tried on the `sheet` and the best one is taken, see `straightness`.
        stripes = even stripes that are cut through the mesh, not along its edges: a new mesh, `space` of the result.
        `cuts` and `weights` are not used then.
    regular
        How regular strips and blocks are: 0.95 nearly perfect, 0.6 loose. Not for the shapes free and best.
        None = 0.9, and 0.5 for stripes, which then bend by their width at most.
    straightness
        For the shape best: 0 = few sheets, 1 = pieces that fill their rectangles, or between.
    cuts
        Edges that are always cut, as pairs of vertices.
    weights
        Weights of edges, in place of those of `order`: 0 folds first, 1 last.
    max_faces
        Most faces in a piece.
    min_faces
        Pieces with fewer faces join a neighbour, whatever their shape. None = those with 1 or 2 faces or hardly any
        area, 1 = none.
    max_angle
        Edges that fold more than this, in degrees, are cut.
    max_stretch
        With `flatten`: no side of a face changes by a larger share of its length, 0.02 = 2 %. Pieces are cut in two
        until it holds.
    sheet
        Width and height of a sheet that every piece has to fit, turned if needed. A single face that is larger stays.
    lines
        Lines on the mesh that go along, as openings and engravings. They part at the cuts.
    points
        Points on the mesh that go along.
    tolerance
        Points this close are one, also in the flat pieces, and faces may be this far from flat. None = 1/100000 of the
        size of the mesh.
    gap
        Distance between the pieces in their row. None = a twentieth of the largest piece.
    direction
        The way stripes run: along tubes (where the mesh bends the least), across = round them, or diagonal. best = the
        one with the fewest and straightest pieces.
    guides
        Lines on the mesh that stripes follow, in place of `direction`.
    stripe_width
        None = a twelfth of the side of a square with the area of the mesh.
    stripe_length
        Longest piece of a stripe. None = the sheet, or 15 widths without one.
    flaps
        Flaps on one side of every cut, on both, or on all sides, also at the border of the mesh. Outlines go round
        them. Where there is no room a flap is lower or left out.
    flap_width
        None = a quarter of the stripe, or of a usual edge of the mesh.
    flap_angle
        Between a side and the end of its flap, in degrees.
    rivet_size
        Diameter of holes for rivets, in the flaps and in the pieces they lie on. Only where 1.5 diameters around the
        middle are free. Needs `flaps`.
    rivet_spacing
        About the distance from hole to hole on a flap. None = 10 diameters.

    Returns
    -------
    mesh_unroll_result

    Raises
    ------
    ValueError
        If a limit is not above 0, an edge has an unknown vertex, or a coordinate is not a number.

    """
    width, height = sheet or (None, None)

    for name, value in (
        ("max_faces", max_faces),
        ("min_faces", min_faces),
        ("stripe_width", stripe_width),
        ("stripe_length", stripe_length),
        ("flap_width", flap_width),
        ("flap_angle", flap_angle),
        ("rivet_size", rivet_size),
        ("rivet_spacing", rivet_spacing),
        ("max_angle", max_angle),
        ("regular", regular),
        ("max_stretch", max_stretch),
        ("sheet", width),
        ("sheet", height),
        ("tolerance", tolerance),
    ):
        if value is not None and not value > 0:
            raise ValueError("{} must be greater than 0, or None, not {!r}".format(name, value))

    if order not in ORDERS:
        raise ValueError("order must be one of {}, not {!r}".format(", ".join(ORDERS), order))

    if shape not in SHAPES:
        raise ValueError("shape must be one of {}, not {!r}".format(", ".join(SHAPES), shape))

    if direction not in DIRECTIONS:
        raise ValueError(
            "direction must be one of {}, not {!r}".format(", ".join(DIRECTIONS), direction)
        )

    if flaps not in FLAPS:
        raise ValueError("flaps must be one, both, all or None, not {!r}".format(flaps))

    if shape == "best" and sheet is None:
        raise ValueError("the shape best needs a sheet")

    if not 0 <= straightness <= 1:
        raise ValueError("straightness must be from 0 to 1, not {!r}".format(straightness))

    if any(weight < 0 for weight in (weights or {}).values()):
        raise ValueError("weights must be 0 or more; an edge that is always cut belongs in cuts")

    vertices = list(mesh.vertices())
    keys = list(mesh.faces())
    number = {vertex: i for i, vertex in enumerate(vertices)}
    wishes = [(*edge, weight) for edge, weight in (weights or {}).items()]
    wishes += [(*edge, -1.0) for edge in cuts]

    if not all(a in number and b in number for a, b, _ in wishes):
        raise ValueError("cuts and weights must be pairs of vertices of the mesh")

    found, edges, flat_points, faces, tried, space_points, space_faces = _mesh_unroll.mesh_unroll(
        [[float(value) for value in mesh.vertex_coordinates(vertex)] for vertex in vertices],
        [[number[vertex] for vertex in mesh.face_vertices(key)] for key in keys],
        [(number[a], number[b], float(weight)) for a, b, weight in wishes],
        [[[float(value) for value in point] for point in line] for line in lines]
        + [[[float(value) for value in point]] for point in points],
        [[[float(value) for value in point] for point in line] for line in guides],
        int(flatten),
        ORDERS[order],
        max_faces or 0,
        SHAPES.index(shape),
        float(regular or 0),
        float(straightness),
        math.radians(max_angle or 0),
        float(max_stretch or 0),
        float(width or 0),
        float(height or 0),
        float(tolerance or 0),
        -1.0 if gap is None else float(gap),
        min_faces or 0,
        DIRECTIONS.index(direction),
        float(stripe_width or 0),
        float(stripe_length or 0),
        FLAPS.index(flaps),
        float(flap_width or 0),
        math.radians(flap_angle),
        float(rivet_size or 0),
        float(rivet_spacing or 0),
    )
    space = mesh

    if space_faces:
        space = Mesh.from_vertices_and_faces(space_points, space_faces)
        keys = list(range(len(space_faces)))

    flat = Mesh()

    for i, (x, y) in enumerate(flat_points):
        flat.add_vertex(i, x=x, y=y, z=0.0)

    for key, corners in zip(keys, faces):
        if corners:  # empty = without area, or torn
            flat.add_face(list(dict.fromkeys(corners)), fkey=key)

    pieces = [_piece(piece[0], piece[1], piece[2], keys, len(lines)) for piece in found]
    _add_labels(pieces, edges, flat_points, faces, keys)

    return mesh_unroll_result(
        pieces,
        flat,
        length_error=max((piece[3] for piece in found), default=0.0),
        area_error=max((piece[4] for piece in found), default=0.0),
        space=space,
        tries=[
            {
                "shape": SHAPES[kind],
                "regular": share,
                "pieces": count,
                "sheets": sheets,
                "fill": fill,
                "taken": taken,
            }
            for kind, share, count, sheets, fill, taken in tried
        ],
    )


def _piece(
    faces: list[int],
    lines: list[tuple[int, list[list[float]], int]],
    fits: bool,
    keys: list[int],
    line_count: int,
) -> MeshPiece:
    """A piece without its labels."""
    sorted_lines: dict[int, list[list[list[float]]]] = {kind: [] for kind in range(8)}
    rivets: list[tuple[int, Point]] = []
    carried_lines: list[tuple[int, Polyline]] = []
    carried_points: list[tuple[int, Point]] = []

    for kind, points, carried in lines:
        line = [[x, y, 0.0] for x, y in points]

        if kind == RIVET:
            rivets.append((carried, Point(*line[0])))
        elif kind != CARRIED:
            sorted_lines[kind].append(line)
        elif carried < line_count:
            carried_lines.append((carried, Polyline(line)))
        else:
            carried_points.append((carried - line_count, Point(*line[0])))

    def closed(kind: int) -> list[Polyline]:
        return [Polyline([*ring, ring[0]]) for ring in sorted_lines[kind]]

    return {
        "outline": closed(OUTLINE)[0],
        "holes": closed(HOLE),
        "slits": closed(SLIT),
        "mountains": [Line(*ends) for ends in sorted_lines[MOUNTAIN]],
        "valleys": [Line(*ends) for ends in sorted_lines[VALLEY]],
        "flap_folds": [Line(*ends) for ends in sorted_lines[FLAP]],
        "rivets": rivets,
        "labels": [],
        "lines": carried_lines,
        "points": carried_points,
        "faces": [keys[face] for face in faces],
        "fits": fits,
    }


def _add_labels(
    pieces: list[MeshPiece],
    edges: list[tuple[int, int, int, int, int, float]],
    points: list[list[float]],
    faces: list[list[int]],
    keys: list[int],
) -> None:
    """Number the cut edges. The same number lies on both sides."""
    piece_of = {key: piece for piece in pieces for key in piece["faces"]}
    cuts = [edge for edge in edges if edge[4] == CUT and edge[2] >= 0]

    for number, (face_a, side_a, face_b, side_b, _, _) in enumerate(cuts):
        for face, side in ((face_a, side_a), (face_b, side_b)):
            corners = faces[face]

            if not corners:
                continue

            a, b = points[corners[side]], points[corners[(side + 1) % len(corners)]]
            middle = Point(0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]), 0.0)
            piece_of[keys[face]]["labels"].append((number, middle))

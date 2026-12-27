"""Names or numbers on nested parts, for engraving or for a drawing."""

import math
import warnings
from collections.abc import Sequence

from compas.geometry import Frame
from compas.geometry import Line
from compas.geometry import Polyline

from compas_nest import _nfp_nest

from .result import nest_result
from .text import text_to_polylines
from .types import Label

__all__ = ["part_labels"]

RING, LINE = 0, 1  # kinds of lines in the engine


def part_labels(
    result: nest_result,
    names: Sequence[str] | None = None,
    height: float = 0.0,
    min_height: float = 0.0,
) -> list[Label]:
    """Find a place for a name or number inside every nested part.

    The text lies clear of edges and holes, and where there is room also of lines attached to the part. It is never
    mirrored. A part with little room gets a smaller text.

    Parameters
    ----------
    result
        The layout.
    names
        One text per part, in the order you added them. An empty text = no label. None = the number of the part from 0,
        with several copies also the number of the copy: 12.3.
    height
        Height of the text. 0 = automatic, about 1/8 of the middle part size.
    min_height
        Smallest height. Parts without room for it get no label, and a warning names them. 0 = a quarter of `height`.

    Returns
    -------
    list[Label]
        One dictionary per label, with `part_index`, `copy`, `sheet_id`, `text`, `frame` (middle of the text, x-axis =
        reading direction), `angle` (of that direction, in radians), `height` and `polylines` (the strokes of the text).

    """
    parts = result.geo.parts

    if names is not None and len(names) != len(parts):
        raise ValueError("{} names for {} parts".format(len(names), len(parts)))

    if not (
        math.isfinite(height) and math.isfinite(min_height) and height >= 0 and min_height >= 0
    ):
        raise ValueError("height and min_height must not be negative")

    copies = [0] * len(parts)
    labels: list[Label] = []
    moves: list[float] = []
    written: dict[str, tuple[list[Polyline], float, float, float, float]] = {}
    boxes = [0.0, 0.0] * len(
        parts
    )  # all copies have their label at the same place, so the longest text counts

    for placement in result.placements:
        i = placement["part_index"]
        copy, copies[i] = copies[i], copies[i] + 1
        text = (
            names[i]
            if names is not None
            else "{}.{}".format(i, copy)
            if int(parts[i].get("copies", 1)) > 1
            else str(i)
        )

        if placement["sheet_id"] < 0 or not text.strip():
            continue

        if text not in written:
            strokes = text_to_polylines(text)
            x, y = zip(*(p[:2] for stroke in strokes for p in stroke.points))
            written[text] = (
                strokes,
                (min(x) + max(x)) / 2,
                (min(y) + max(y)) / 2,
                max(x) - min(x),
                max(y) - min(y),
            )

        boxes[2 * i] = max(boxes[2 * i], written[text][3], 0.1)  # an I is only a line
        boxes[2 * i + 1] = max(boxes[2 * i + 1], written[text][4], 0.1)
        matrix = result.transformation(placement).matrix
        moves += [
            float(matrix[row][column])
            for row, column in ((0, 0), (0, 1), (1, 0), (1, 1), (0, 3), (1, 3))
        ]
        labels.append(
            {
                "part_index": i,
                "copy": copy,
                "sheet_id": placement["sheet_id"],
                "text": text,
                "frame": Frame.worldXY(),
                "angle": 0.0,
                "height": 0.0,
                "polylines": [],
            }
        )

    line_counts: list[int] = []
    sizes: list[int] = []
    xy: list[float] = []
    kinds: list[int] = []

    for part in parts:
        lines: list[tuple[int, list]] = [
            (RING, ring.points) for ring in [part["outline"], *part.get("holes", [])]
        ]

        for attribute in part.get("attributes", []):
            if isinstance(attribute, (Line, Polyline)):
                lines.append(
                    (
                        LINE,
                        [attribute.start, attribute.end]
                        if isinstance(attribute, Line)
                        else attribute.points,
                    )
                )

        line_counts.append(len(lines))

        for kind, points in lines:
            kinds.append(kind)
            sizes.append(len(points))
            xy += [float(value) for point in points for value in (point[0], point[1])]

    places, _, smallest = _nfp_nest.place_labels(
        line_counts,
        sizes,
        xy,
        kinds,
        boxes,
        float(height),
        float(min_height),
        [label["part_index"] for label in labels],
        moves,
    )
    out, too_small = [], []

    for label, (x, y, angle, size) in zip(labels, places):
        if size <= 0:
            too_small.append(label["text"])
            continue

        strokes, mx, my, _, _ = written[label["text"]]
        c, s = math.cos(angle), math.sin(angle)
        z = parts[label["part_index"]]["outline"].points[0][2]
        label["frame"] = Frame([x, y, z], [c, s, 0.0], [-s, c, 0.0])
        label["angle"], label["height"] = angle, size

        for stroke in strokes:
            local = [((p[0] - mx) * size, (p[1] - my) * size) for p in stroke.points]
            label["polylines"].append(
                Polyline([[x + c * u - s * v, y + s * u + c * v, z] for u, v in local])
            )

        out.append(label)

    if too_small:
        warnings.warn(
            "no room for a label {:.3g} high on: {}".format(smallest, ", ".join(too_small)),
            stacklevel=2,
        )

    return out

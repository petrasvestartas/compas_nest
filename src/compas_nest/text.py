"""Text as single-stroke polylines, in the engraving fonts of OpenNest."""

from compas.geometry import Frame
from compas.geometry import Polyline
from compas.geometry import Transformation

from compas_nest import _nfp_nest

__all__ = ["text_to_polylines"]

H_SPACING = 0.1  # gap between letters as a fraction of the height, as in OpenNest


def text_to_polylines(
    text: str,
    height: float = 1.0,
    font: str = "regular",
    frame: Frame | None = None,
    spacing: float = H_SPACING,
) -> list[Polyline]:
    """Turn text into single-stroke polylines, for example for part numbers.

    Arcs are divided into straight segments.

    Parameters
    ----------
    text
        The text. It may have several lines. Characters that the font does not have are drawn as a box.
    height
        Height of capital letters.
    font
        "regular" or "bold".
    frame
        Position and direction of the text: the origin is the lower left corner of the first line, the x-axis is the
        reading direction. None = the world XY frame.
    spacing
        Gap between letters as a fraction of the height.

    Returns
    -------
    list[Polyline]
        One polyline per stroke.

    """

    if font not in ("regular", "bold"):
        raise ValueError("font must be 'regular' or 'bold', not {!r}".format(font))

    if spacing < 0:
        raise ValueError("spacing must not be negative")

    # the engine reads a zero-terminated string
    counts, xy = _nfp_nest.text_strokes(
        text.replace("\0", "\x01"), float(height), font == "bold", float(spacing)
    )
    out, start = [], 0

    for n in counts:
        out.append(Polyline([[xy[2 * i], xy[2 * i + 1], 0.0] for i in range(start, start + n)]))
        start += n

    if frame is not None:
        matrix = Transformation.from_frame(frame)
        out = [pl.transformed(matrix) for pl in out]

    return out

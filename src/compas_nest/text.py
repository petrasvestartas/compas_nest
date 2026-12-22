"""Text to single-stroke polylines, using the OpenNest engraving fonts.

The font and the layout are in the engine library: strokes are straight segments, arcs included, scaled by
``height`` and laid out left to right. Handy for sheet-number labels on a nested layout.
"""

from compas.geometry import Polyline

from compas_nest import _nfp_nest  # type: ignore

H_SPACING = 0.1  # gap between glyphs, in em (matches OpenNest)


def text_to_polylines(text, height=1.0, font="regular", frame=None, spacing=H_SPACING):
    """Render ``text`` to a list of single-stroke :class:`compas.geometry.Polyline`.

    The text is laid out on the XY plane with the first line's baseline-left at the origin, then
    oriented/placed onto ``frame`` — so you can drop a label anywhere (e.g. on a nested sheet) with
    any orientation. ``frame`` axes also scale: use a frame with unit axes to keep ``height`` as the
    cap height.

    Parameters
    ----------
    text : str
        The string (supports multiple lines separated by newlines).
    height : float, optional
        Cap height (em) the glyphs are scaled to.
    font : str, optional
        Packaged font name: ``"regular"`` or ``"bold"``.
    frame : :class:`compas.geometry.Frame`, optional
        Where to place/orient the text. Its origin is the text origin, its x-axis the reading
        direction and y-axis "up". Defaults to the world XY frame.
    spacing : float, optional
        Extra gap between glyphs, in em. Not negative.

    Returns
    -------
    list[:class:`compas.geometry.Polyline`]
        One polyline per stroke.
    """
    if font not in ("regular", "bold"):
        raise ValueError("font must be 'regular' or 'bold', not {!r}".format(font))
    if spacing < 0:
        raise ValueError("spacing must not be negative")
    # the engine reads a zero-terminated string
    counts, xy = _nfp_nest.text_strokes(text.replace("\0", "\x01"), float(height), font == "bold", float(spacing))
    out, start = [], 0
    for n in counts:
        out.append(Polyline([[xy[2 * i], xy[2 * i + 1], 0.0] for i in range(start, start + n)]))
        start += n

    if frame is not None:
        from compas.geometry import Transformation

        matrix = Transformation.from_frame(frame)
        out = [pl.transformed(matrix) for pl in out]
    return out

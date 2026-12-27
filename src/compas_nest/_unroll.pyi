"""Curved surfaces laid flat."""

from collections.abc import Sequence

def unroll(
    degrees: Sequence[int],
    counts: Sequence[int],
    knots: Sequence[float],
    points: Sequence[float],
    loop_counts: Sequence[int],
    loop_sizes: Sequence[int],
    loop_xyz: Sequence[float],
    pairs: Sequence[int] | None,
    tolerance: float,
) -> tuple[
    list[list[tuple[int, list[float]]]], list[tuple[int, int, float, float, float, float, float]]
]:
    """Lay faces flat. Kinds of lines: 0 outline, 1 hole, 2 joint between two faces."""

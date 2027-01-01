"""Meshes laid flat."""

from collections.abc import Sequence

def mesh_unroll(
    points: Sequence[Sequence[float]],
    faces: Sequence[Sequence[int]],
    wishes: Sequence[tuple[int, int, float]],
    carried: Sequence[Sequence[Sequence[float]]],
    method: int,
    weight: int,
    max_faces: int,
    shape: int,
    regular: float,
    straightness: float,
    max_angle: float,
    max_stretch: float,
    sheet_width: float,
    sheet_height: float,
    tolerance: float,
    gap: float,
) -> tuple[
    list[tuple[list[int], list[tuple[int, list[list[float]], int]], bool, float, float]],
    list[tuple[int, int, int, int, int, float]],
    list[list[float]],
    list[list[int]],
    list[tuple[int, float, int, float, float, bool]],
]:
    """Lay a mesh flat."""

"""Outlines with holes out of files."""

def read_polygons(path: str, tolerance: float) -> list[tuple[str, list[list[tuple[float, float]]]]]:
    """Name and rings of every polygon, the outline first, without closing points."""

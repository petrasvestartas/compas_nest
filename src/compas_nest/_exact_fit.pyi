"""Search for parts that fill a sheet exactly."""

from collections.abc import Callable
from collections.abc import Sequence

type Poses = tuple[list[int], list[int], list[float], list[float], list[float]]
type SecondSearch = Callable[[list[int], int, float], Poses | None]

class ExactFit:
    def __init__(
        self,
        part_sizes: Sequence[int],
        part_xy: Sequence[float],
        copies: Sequence[int],
        rotations: Sequence[int],
        part_hole_counts: Sequence[int],
        part_hole_sizes: Sequence[int],
        part_hole_xy: Sequence[float],
        sheet_sizes: Sequence[int],
        sheet_xy: Sequence[float],
        sheet_hole_counts: Sequence[int],
        sheet_hole_sizes: Sequence[int],
        sheet_hole_xy: Sequence[float],
        spacing: float,
        sheet_spacing: float,
        max_sheets: int,
        seed: int,
        order: int,
        fill_holes: bool,
    ) -> None: ...
    def run(self, sheet: Sequence[int], steps: int, seconds: float) -> Poses | None: ...
    def cancel(self) -> None:
        """End the search, or keep it from starting."""

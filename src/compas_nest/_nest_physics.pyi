"""Collision engine (np_nest)."""

from collections.abc import Sequence

class NpParams:
    def __init__(self) -> None: ...
    @property
    def num_rotations(self) -> int: ...
    @num_rotations.setter
    def num_rotations(self, arg: int, /) -> None: ...
    @property
    def simplify_tolerance(self) -> float: ...
    @simplify_tolerance.setter
    def simplify_tolerance(self, arg: float, /) -> None: ...
    @property
    def seed(self) -> int: ...
    @seed.setter
    def seed(self, arg: int, /) -> None: ...
    @property
    def time_budget_secs(self) -> float: ...
    @time_budget_secs.setter
    def time_budget_secs(self, arg: float, /) -> None: ...
    @property
    def iter_budget(self) -> int: ...
    @iter_budget.setter
    def iter_budget(self, arg: int, /) -> None: ...
    @property
    def iter_mode(self) -> int: ...
    @iter_mode.setter
    def iter_mode(self, arg: int, /) -> None: ...
    @property
    def n_starts(self) -> int: ...
    @n_starts.setter
    def n_starts(self, arg: int, /) -> None: ...
    @property
    def part_holes_mode(self) -> int: ...
    @part_holes_mode.setter
    def part_holes_mode(self, arg: int, /) -> None: ...
    @property
    def pole_max(self) -> int: ...
    @pole_max.setter
    def pole_max(self, arg: int, /) -> None: ...
    @property
    def final_compact(self) -> int: ...
    @final_compact.setter
    def final_compact(self, arg: int, /) -> None: ...
    @property
    def fit_mode(self) -> int: ...
    @fit_mode.setter
    def fit_mode(self, arg: int, /) -> None: ...
    @property
    def n_threads(self) -> int: ...
    @n_threads.setter
    def n_threads(self, arg: int, /) -> None: ...

class Job:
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
        part_grain: Sequence[float],
        part_not_opposite: Sequence[int],
        sheet_grain: Sequence[float],
        kerf: float,
    ) -> None: ...
    def run(
        self, params: NpParams, max_sheets: int, exact_fit: bool, tidy: bool, fewer_sheets: bool
    ) -> tuple[list[int], list[int], list[float], list[float], list[float], list[int], int]: ...
    def layout(
        self,
    ) -> tuple[list[int], list[int], list[float], list[float], list[float], list[int], int]:
        """Best layout of the running solve."""
    def messages(self) -> list[tuple[int, str]]:
        """What the user should know about the last run(): kind and sentence."""
    def cancel(self) -> None:
        """Ask the solve to stop soon."""
    def overlaps(self) -> int:
        """Pairs of parts that still overlap after run()."""

def progress() -> int:
    """Relaxation rounds completed so far."""

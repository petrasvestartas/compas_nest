"""Part-by-part engine (nc_solve)."""

from collections.abc import Sequence

class NcParams:
    def __init__(self) -> None: ...
    @property
    def beam_width(self) -> int: ...
    @beam_width.setter
    def beam_width(self, arg: int, /) -> None: ...
    @property
    def branch_parts(self) -> int: ...
    @branch_parts.setter
    def branch_parts(self, arg: int, /) -> None: ...
    @property
    def position_limit(self) -> int: ...
    @position_limit.setter
    def position_limit(self, arg: int, /) -> None: ...
    @property
    def restarts(self) -> int: ...
    @restarts.setter
    def restarts(self, arg: int, /) -> None: ...
    @property
    def workers(self) -> int: ...
    @workers.setter
    def workers(self, arg: int, /) -> None: ...
    @property
    def seed(self) -> int: ...
    @seed.setter
    def seed(self, arg: int, /) -> None: ...
    @property
    def rotations(self) -> int: ...
    @rotations.setter
    def rotations(self, arg: int, /) -> None: ...
    @property
    def flags(self) -> int: ...
    @flags.setter
    def flags(self, arg: int, /) -> None: ...
    @property
    def time_limit(self) -> float: ...
    @time_limit.setter
    def time_limit(self, arg: float, /) -> None: ...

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
        self,
        params: NcParams,
        max_sheets: int,
        angles: Sequence[float],
        align: bool,
        strip: int,
        order: int,
        mirror: bool,
        use_holes: bool,
        exact_fit: bool,
        tidy: bool,
        fewer_sheets: bool,
        time_is_limit: bool,
    ) -> tuple[list[int], list[int], list[float], list[float], list[float], list[int], int]: ...
    def layout(
        self,
    ) -> tuple[list[int], list[int], list[float], list[float], list[float], list[int], int]:
        """Best layout of the running solve."""
    def messages(self) -> list[tuple[int, str]]:
        """What the user should know about the last run(): kind and sentence."""
    def cancel(self) -> None:
        """Ask the solve to stop soon."""
    def placed(self) -> int:
        """Copies placed in the best layout of the running solve."""

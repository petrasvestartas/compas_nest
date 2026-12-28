"""NFP and genetic-algorithm engine (nfp_nest)."""

from collections.abc import Sequence

class NfpParams:
    def __init__(self) -> None: ...
    @property
    def placementType(self) -> int: ...
    @placementType.setter
    def placementType(self, arg: int, /) -> None: ...
    @property
    def rotations(self) -> int: ...
    @rotations.setter
    def rotations(self, arg: int, /) -> None: ...
    @property
    def mutationRate(self) -> int: ...
    @mutationRate.setter
    def mutationRate(self, arg: int, /) -> None: ...
    @property
    def populationSize(self) -> int: ...
    @populationSize.setter
    def populationSize(self, arg: int, /) -> None: ...
    @property
    def seed(self) -> int: ...
    @seed.setter
    def seed(self, arg: int, /) -> None: ...
    @property
    def curveTolerance(self) -> float: ...
    @curveTolerance.setter
    def curveTolerance(self, arg: float, /) -> None: ...
    @property
    def clipperScale(self) -> float: ...
    @clipperScale.setter
    def clipperScale(self, arg: float, /) -> None: ...
    @property
    def useHoles(self) -> int: ...
    @useHoles.setter
    def useHoles(self, arg: int, /) -> None: ...
    @property
    def mode(self) -> int: ...
    @mode.setter
    def mode(self, arg: int, /) -> None: ...
    @property
    def generations(self) -> int: ...
    @generations.setter
    def generations(self, arg: int, /) -> None: ...
    @property
    def numSeeds(self) -> int: ...
    @numSeeds.setter
    def numSeeds(self, arg: int, /) -> None: ...
    @property
    def useParallel(self) -> int: ...
    @useParallel.setter
    def useParallel(self, arg: int, /) -> None: ...
    @property
    def timeBudgetSecs(self) -> float: ...
    @timeBudgetSecs.setter
    def timeBudgetSecs(self, arg: float, /) -> None: ...
    @property
    def edgeSamples(self) -> int: ...
    @edgeSamples.setter
    def edgeSamples(self, arg: int, /) -> None: ...
    @property
    def compactionPasses(self) -> int: ...
    @compactionPasses.setter
    def compactionPasses(self, arg: int, /) -> None: ...
    @property
    def tryAllRotations(self) -> int: ...
    @tryAllRotations.setter
    def tryAllRotations(self, arg: int, /) -> None: ...
    @property
    def exactNfp(self) -> int: ...
    @exactNfp.setter
    def exactNfp(self, arg: int, /) -> None: ...
    @property
    def stagnationGens(self) -> int: ...
    @stagnationGens.setter
    def stagnationGens(self, arg: int, /) -> None: ...
    @property
    def exactVoids(self) -> int: ...
    @exactVoids.setter
    def exactVoids(self, arg: int, /) -> None: ...
    @property
    def smartRotations(self) -> int: ...
    @smartRotations.setter
    def smartRotations(self, arg: int, /) -> None: ...
    @property
    def rotationTiltDeg(self) -> float: ...
    @rotationTiltDeg.setter
    def rotationTiltDeg(self, arg: float, /) -> None: ...

class NfpOptions:
    def __init__(self) -> None: ...
    @property
    def inputOrder(self) -> int: ...
    @inputOrder.setter
    def inputOrder(self, arg: int, /) -> None: ...
    @property
    def simplifiedSearch(self) -> int: ...
    @simplifiedSearch.setter
    def simplifiedSearch(self, arg: int, /) -> None: ...
    @property
    def extendedSearch(self) -> int: ...
    @extendedSearch.setter
    def extendedSearch(self, arg: int, /) -> None: ...
    @property
    def skipHoles(self) -> int: ...
    @skipHoles.setter
    def skipHoles(self, arg: int, /) -> None: ...
    @property
    def tidy(self) -> int: ...
    @tidy.setter
    def tidy(self, arg: int, /) -> None: ...
    @property
    def blocks(self) -> int: ...
    @blocks.setter
    def blocks(self, arg: int, /) -> None: ...
    @property
    def thinOutlines(self) -> int: ...
    @thinOutlines.setter
    def thinOutlines(self, arg: int, /) -> None: ...
    @property
    def exactFit(self) -> int: ...
    @exactFit.setter
    def exactFit(self, arg: int, /) -> None: ...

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
        params: NfpParams,
        options: NfpOptions,
        max_sheets: int,
        attempts: int,
        any_sheet_order: bool,
        fewer_sheets: bool,
    ) -> tuple[
        tuple[list[int], list[int], list[float], list[float], list[float], list[int], int], float
    ]: ...
    def layout(
        self,
    ) -> tuple[list[int], list[int], list[float], list[float], list[float], list[int], int]:
        """Best layout of the running solve."""
    def messages(self) -> list[tuple[int, str]]:
        """What the user should know about the last run(): kind and sentence."""
    def cancel(self) -> None:
        """Ask the solve to stop soon."""

def progress() -> int:
    """Generation reached so far."""

def fitness() -> float:
    """Best fitness so far."""

def pack(
    part_vertex_counts: Sequence[int],
    part_xy: Sequence[float],
    part_quantities: Sequence[int],
    columns: int,
    gap_x: float,
    gap_y: float,
    max_width: float,
) -> tuple[list[float], list[float]]:
    """
    Lay part instances out in rows. max_width > 0 wraps by width, otherwise every `columns` parts.
    """

def offset(xy: Sequence[float], distance: float) -> list[float]:
    """
    Offset one closed ring (interleaved x, y): distance > 0 grows it, < 0 shrinks it. Mitred corners.
    """

def sheet_ring(xy: Sequence[float], distance: float, hole: bool) -> list[float]:
    """
    Outline or hole of a sheet with this margin, empty when nothing is left. Below 0 the sheet gets larger.
    """

def sheet_problems(sheets: Sequence[Sequence[Sequence[float]]], margin: float) -> list[int]:
    """
    Whether each sheet can be used with this margin: 0 yes, 1 nothing is left of the outline, 2 a hole cannot be grown.
    """

def sheets_as_needed(
    sheets: Sequence[Sequence[Sequence[float]]],
    open: Sequence[bool],
    gaps: Sequence[float],
    margin: float,
    part_boxes: Sequence[float],
    copies: Sequence[int],
    strict: bool,
) -> list[tuple[int, float, float]]:
    """
    The sheets as given, then copies of the open ones in turn, enough for all parts.
    """

def text_strokes(
    text: str, height: float, bold: bool, spacing: float
) -> tuple[list[int], list[float]]:
    """Single-stroke engraving text at the origin."""

def cut_lines(
    sizes: Sequence[int],
    xy: Sequence[float],
    kinds: Sequence[int],
    sheets: Sequence[int],
    tolerance: float,
    order: bool,
) -> tuple[
    list[int], list[int], list[int], list[int], tuple[float, float, float, float, float], int
]:
    """
    Cutting lines in which every shared line comes once. Kinds: 0 closed outline, 1 open line, 2 sheet.
    """

def kerf_room(kerf: float, spacing: float, margin: float) -> tuple[float, float]:
    """
    Spacing and margin with room for the tool: at least the kerf, and half of it.
    """

def kerf_lines(
    sizes: Sequence[int],
    xy: Sequence[float],
    kinds: Sequence[int],
    sheets: Sequence[int],
    kerf: float,
) -> tuple[list[int], list[float], list[int], list[int], list[int], float, int]:
    """The path of a tool as wide as the kerf around the outlines and in the holes."""

def place_labels(
    line_counts: Sequence[int],
    sizes: Sequence[int],
    xy: Sequence[float],
    kinds: Sequence[int],
    boxes: Sequence[float],
    height: float,
    min_height: float,
    moved_parts: Sequence[int],
    moves: Sequence[float],
) -> tuple[list[tuple[float, float, float, float]], float, float]:
    """
    A place for a text inside every part, moved with its copies. Kinds: 0 outline or hole, 1 line to keep clear of.
    """

def check_cuts(
    sheets: Sequence[tuple[Sequence[Sequence[float]], float]],
    parts: Sequence[
        tuple[
            str,
            Sequence[Sequence[float]],
            Sequence[Sequence[float]],
            float,
            bool,
            int,
            Sequence[Sequence[float]],
            float,
        ]
    ],
    placed: Sequence[tuple[int, int, Sequence[float]]],
    lines: Sequence[Sequence[float]],
    kerf: float,
    tolerance: float,
    first_number: int,
) -> tuple[
    list[
        tuple[
            int, tuple[int, int, int, int, int, int, int, int, int], bool, float, float, float, str
        ]
    ],
    str,
]:
    """What would go wrong when a nest is cut."""

class ToolPath:
    """The way of a leaning tool around a plate."""

    def __init__(
        self,
        below: Sequence[Sequence[float]],
        above: Sequence[Sequence[float]],
        thickness: float,
        diameter: float,
        through: float,
        tolerance: float,
    ) -> None: ...
    def room(self) -> list[list[float]]:
        """The rings to nest."""

    def moves(self, at: Sequence[float]) -> list[tuple[int, bool, list[float]]]:
        """Per move its ring, joined, and six numbers a pose."""

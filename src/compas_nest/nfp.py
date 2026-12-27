"""The NFP engine: no-fit polygons and a genetic algorithm."""

import threading
from typing import Any

from compas_nest import _nfp_nest

from .datastructures import nest_geo
from .datastructures import nest_sheets
from .handle import edge_spacing
from .handle import live_handle
from .handle import part_order
from .handle import run_to_end
from .result import nest_result

__all__ = ["nfp_solve", "opennest"]


class nfp_solve(live_handle):
    """A running solve of the NFP engine, from [opennest.start][compas_nest.opennest.start]."""

    _engine = _nfp_nest
    _busy = threading.Lock()

    def fitness(self) -> float:
        """Fitness of the best layout so far. Lower is better.

        Returns
        -------
        float

        """
        return _nfp_nest.fitness()


class opennest:
    """Nest parts into sheets with the NFP engine.

    The engine computes for each pair of parts where they touch, places the parts one after another at such
    positions, and improves order and rotations with a genetic algorithm. Placed parts do not overlap. If all parts
    and sheets are upright rectangles, a rectangle packer is used in its place. The Grasshopper component of the same
    engine is OpenNest2.

    Parameters
    ----------
    generations
        Generations of the genetic algorithm.
    rotations
        Number of angles per part, in steps of 360 / `rotations` degrees. An exact limit, except with `smart_rotations`: a part
        that fits at none of them is left out. 1 = parts stay as drawn. 0 = no limit: steps of 45 degrees, and any angle in the search of
        `fewer_sheets`. `rotations` of [nest_geo.add_part][compas_nest.nest_geo.add_part] goes first.
    placement_type
        How parts are pulled together. 0 = smallest bounding rectangle, 1 = compact towards one side (gravity), 2 = smallest
        convex hull (squeeze), 3 = bottom left: as far left as possible, then as low as possible.
    spacing
        Smallest distance between two parts.
    seed
        Random seed. -1 = a different one each time.
    mutation_rate
        Mutation rate of the genetic algorithm in percent.
    population_size
        Layouts evaluated per generation.
    use_holes
        Allow small parts inside the holes of larger ones.
    try_all_rotations
        Try several angles, at most 8 of the steps, at every placement. Slower, usually tighter.
    exact_nfp
        Use the outlines as drawn. False = simplified, slightly larger outlines: faster, with small gaps.
    mode
        0 = one thread, as in the first version. 1 = default. 2 = several independent runs with different seeds.
    num_seeds
        Number of runs for `mode=2`.
    use_parallel
        Use several threads.
    curve_tolerance
        Tolerance for the simplified outlines of `exact_nfp=False`.
    clipper_scale
        The engine computes in whole numbers of 1 / `clipper_scale` units.
    sheet_spacing
        Smallest distance from parts to the edge and the holes of a sheet. None = the same as `spacing`. A sheet that
        is too small for it, or has a hole that cannot be grown by it, is not used, and a warning names it.
    rotation_limit
        Has no effect. Kept so that older calls still work.
    time_budget_secs
        Time limit in seconds for all `attempts` together, in place of `generations`. 0 = no limit.
    max_sheets
        Use at most this many sheets. 0 = all sheets.
    verbose
        Print the progress.
    input_order
        Place parts in the order you added them, all copies of one part together. "off" or False = the engine
        chooses the order. "loose" or True = a later part may still fill a gap on an earlier sheet. "strict" = no
        part goes to an earlier sheet than the part before it. A part that fits nowhere is left out and the next one
        is tried. Usually packs less tightly.
    stagnation
        Stop when all parts are placed and this many generations brought no improvement. 0 = never.
    smart_rotations
        Also try angles that line up a part's longest edge and its smallest bounding rectangle. These need not be
        steps of 360 / `rotations`. Much slower, and packs tighter in some jobs only. Not used with `rotations=1` and
        for parts with their own limit.
    rotation_tilt
        With `smart_rotations`, also try those angles plus and minus this many degrees.
    exact_voids
        Follow the exact shape of concave holes in sheets and parts, not their convex hull. Slightly slower.
    simplified_search
        Search on simpler outlines that enclose the parts, then place the best order once more with the outlines as
        drawn. Meant for parts with many points; it does not help with simple parts.
    extended_search
        Wider genetic search: each part also carries its own placement rule, and whole parts are moved in the order. Always
        on with `placement_type=1`; True = with the other types too. No effect with `input_order="strict"` and `mode=0`.
    tidy
        When the search is done, lay loose parts edge to edge and equal parts in pairs, and fill free places with parts of
        the emptiest sheet and parts left out. Never needs more material for the same parts, and never leaves out more.
        False = the layout as the search left it.
        Here some equal parts are also joined in pairs before the search, which takes about 10 % more time. Not used
        with `input_order` and `mode=0`.
    exact_fit
        When parts are left out, or more sheets are used than their area asks for, search once more for parts that fill
        a sheet exactly. The layout is taken only if it places more parts or needs fewer sheets. Not used with
        `input_order="loose"` and `mode=0`.
    thin_outlines
        Search with fewer points on circles and free curves, as the Grasshopper components do: faster for parts with many
        points. An outline never gets smaller, so parts cannot overlap; curved parts may lie up to 0.1 % of their diagonal
        further apart, and never more than `curve_tolerance`. Corners and straight edges stay.
    attempts
        Complete searches from different orders of the parts. The best layout is kept: more parts placed, then less sheet area,
        then the larger rest of a sheet. 0 = 3, and 1 for more than 1000 parts or with another `mode` than 1.
    any_sheet_order
        The sheets may be used in any order: the largest ones first are tried as well. False = in the order you added them.
        No effect with `input_order`.
    fewer_sheets
        For equal sheets that hold up to about 13 parts each: when the solve is done, search which parts share a sheet, turned edge
        against edge in the steps of `rotations`. 0, or more than 2 with `smart_rotations`, = any angle. Takes about 40
        seconds more, at most 120; the same seed gives the same layout. Not used with `input_order` and another `mode` than 1.
        `time_budget_secs` holds for this search too.
    kerf
        Full width of the cut. `spacing` is at least the kerf and `sheet_spacing` at least half of it. [cut_lines][compas_nest.cut_lines]
        then gives the path of the tool, so that parts keep the size they were drawn with. 0 = no room for the cut.

    """

    def __init__(
        self,
        generations: int = 10,
        rotations: int = 0,
        placement_type: int = 1,
        spacing: float = 0.0,
        seed: int = 30,
        mutation_rate: int = 10,
        population_size: int = 10,
        use_holes: bool = True,
        try_all_rotations: bool = True,
        exact_nfp: bool = True,
        mode: int = 1,
        num_seeds: int = 4,
        use_parallel: bool = True,
        curve_tolerance: float = 0.3,
        clipper_scale: float = 1e5,
        sheet_spacing: float | None = None,
        rotation_limit: float = 360.0,
        time_budget_secs: float = 0.0,
        max_sheets: int = 0,
        verbose: bool = True,
        *,
        input_order: bool | str = False,
        stagnation: int = 30,
        smart_rotations: bool = False,
        rotation_tilt: float = 0.0,
        exact_voids: bool = False,
        simplified_search: bool = False,
        extended_search: bool = False,
        tidy: bool = True,
        exact_fit: bool = True,
        thin_outlines: bool = False,
        attempts: int = 0,
        any_sheet_order: bool = False,
        fewer_sheets: bool = True,
        kerf: float = 0.0,
    ) -> None:
        self.generations = generations
        self.rotations = rotations
        self.placement_type = placement_type
        self.spacing = spacing
        self.seed = seed
        self.mutation_rate = mutation_rate
        self.population_size = population_size
        self.use_holes = use_holes
        self.try_all_rotations = try_all_rotations
        self.exact_nfp = exact_nfp
        self.mode = mode
        self.num_seeds = num_seeds
        self.use_parallel = use_parallel
        self.curve_tolerance = curve_tolerance
        self.clipper_scale = clipper_scale
        self.sheet_spacing = sheet_spacing
        self.rotation_limit = rotation_limit
        self.time_budget_secs = time_budget_secs
        self.max_sheets = max_sheets
        self.verbose = verbose
        self.input_order = input_order
        self.stagnation = stagnation
        self.smart_rotations = smart_rotations
        self.rotation_tilt = rotation_tilt
        self.exact_voids = exact_voids
        self.simplified_search = simplified_search
        self.extended_search = extended_search
        self.tidy = tidy
        self.exact_fit = exact_fit
        self.thin_outlines = thin_outlines
        self.attempts = attempts
        self.any_sheet_order = any_sheet_order
        self.fewer_sheets = fewer_sheets
        self.kerf = kerf

    def _params(self) -> Any:
        if self.placement_type not in (0, 1, 2, 3):
            raise ValueError(
                "placement_type must be 0, 1, 2 or 3, not {!r}".format(self.placement_type)
            )

        p = _nfp_nest.NfpParams()
        p.placementType = int(self.placement_type)
        p.rotations = max(0, int(self.rotations))
        p.mutationRate = int(self.mutation_rate)
        p.populationSize = max(1, int(self.population_size))
        p.seed = int(self.seed)
        p.curveTolerance = float(self.curve_tolerance)
        p.clipperScale = float(self.clipper_scale)
        p.mode = int(self.mode)
        p.generations = max(1, int(self.generations))
        p.numSeeds = int(self.num_seeds)
        p.useParallel = int(bool(self.use_parallel))
        p.timeBudgetSecs = max(0.0, float(self.time_budget_secs))
        p.edgeSamples = -1  # the engine's own setting
        p.compactionPasses = 0
        p.tryAllRotations = int(bool(self.try_all_rotations))
        p.exactNfp = int(bool(self.exact_nfp))
        p.stagnationGens = int(self.stagnation) if self.stagnation > 0 else -1
        p.exactVoids = int(bool(self.exact_voids))
        p.smartRotations = int(bool(self.smart_rotations) and p.rotations != 1)
        p.rotationTiltDeg = float(self.rotation_tilt)

        return p

    def _options(self) -> Any:
        o = _nfp_nest.NfpOptions()
        o.inputOrder = part_order(self.input_order)
        o.simplifiedSearch = int(bool(self.simplified_search))
        o.extendedSearch = int(bool(self.extended_search))
        o.skipHoles = int(not self.use_holes)
        o.tidy = o.blocks = int(bool(self.tidy))
        o.exactFit = int(bool(self.exact_fit))
        o.thinOutlines = int(bool(self.thin_outlines))

        return o

    def start(self, geo: nest_geo, sheets: nest_sheets) -> nfp_solve:
        """Start the solve on a background thread and return at once.

        Parameters
        ----------
        geo
            Parts to nest.
        sheets
            Sheets to nest into.

        Returns
        -------
        nfp_solve

        """
        params, options = self._params(), self._options()
        gaps, room = edge_spacing(self.spacing, self.sheet_spacing, self.kerf)
        given, (sheets, usable) = (
            len(sheets.sheets),
            sheets._for_nest(geo, strict=options.inputOrder == 2, **room),
        )
        job = _nfp_nest.Job(
            **geo._to_arrays(), **sheets._to_arrays(usable), **gaps, kerf=float(self.kerf)
        )

        fewer = bool(self.fewer_sheets) and params.mode == 1
        attempts = max(0, int(self.attempts)) or int(params.mode != 1)

        def run() -> dict[str, Any]:
            layout, fitness = job.run(
                params,
                options,
                max(0, int(self.max_sheets)),
                attempts,
                bool(self.any_sheet_order),
                fewer,
            )
            return {"layout": layout, "fitness": fitness}

        return nfp_solve(geo, sheets, job, run, given, usable, float(self.kerf))

    def solve(self, geo: nest_geo, sheets: nest_sheets) -> nest_result:
        """Nest and wait for the result. Ctrl-C stops the solve and keeps the best layout so far.

        Parameters
        ----------
        geo
            Parts to nest.
        sheets
            Sheets to nest into.

        Returns
        -------
        nest_result

        """
        handle = self.start(geo, sheets)
        limit = (
            "{} s".format(self.time_budget_secs) if self.time_budget_secs > 0 else self.generations
        )

        return run_to_end(
            handle,
            "opennest",
            (
                lambda: "generation {} of {}, fitness {:.3f}".format(
                    handle.progress(), limit, handle.fitness()
                )
            )
            if self.verbose
            else None,
        )

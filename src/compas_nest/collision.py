"""The collision engine: parts may overlap at first and are pushed apart until they fit."""

import threading
import warnings
from typing import Any

from compas_nest import _nest_physics

from .datastructures import nest_geo
from .datastructures import nest_sheets
from .handle import edge_spacing
from .handle import live_handle
from .handle import run_to_end
from .result import nest_result

__all__ = ["collision_solve", "opennest_collision"]


class collision_solve(live_handle):
    """A running solve of the collision engine, from [opennest_collision.start][compas_nest.opennest_collision.start]."""

    _engine = _nest_physics
    _busy = threading.Lock()


class opennest_collision:
    """Nest parts into sheets with the collision engine.

    The engine lets parts overlap and pushes them apart until they fit. It turns parts to any angle, fills holes in
    parts, and works with irregular sheets and sheets with holes. The Grasshopper component of the same engine is
    OpenNestCollision.

    Parameters
    ----------
    iterations
        Rounds of pushing parts apart. About 4000 packs tightly, 1 gives a rough preview. The same number and seed
        give the same layout.
    num_rotations
        Number of start angles; parts end at any angle. 1 = parts are not turned, 0 = the default. To limit the angles of a part, use
        `rotations` of [nest_geo.add_part][compas_nest.nest_geo.add_part].
    spacing
        Smallest distance between two parts.
    seed
        Random seed. Another seed gives another layout.
    n_starts
        Number of runs with different seeds. The densest layout is kept.
    part_holes_mode
        0 = leave holes in parts empty, 1 = put small parts into them after the nest, 2 = before the nest.
    pole_max
        Circles inscribed in each part for the collision tests. More is more accurate, fewer is faster.
    final_compact
        Last step that moves parts closer together: 0 = off, 1 = down and left, 2 = in several directions.
    fit_mode
        0 = all parts on as few sheets as possible, one sheet after the other. 1 = fill one sheet, the other parts
        stay unplaced. 2 = all parts, all sheets at once to save one; needs equal sheets and at least 500
        iterations. 3 = all parts, first decide which large parts share a sheet; slower, uses `n_threads`.
    max_sheets
        Use at most this many sheets. 0 = all sheets.
    time_budget_secs
        Time limit in seconds, in place of `iterations`. 0 = no limit. Layouts then differ from run to run.
    simplify_tolerance
        Tolerance for simplifying outlines. 0 = the engine decides.
    verbose
        Print the progress.
    sheet_spacing
        Smallest distance from parts to the edge and the holes of a sheet. None = the same as `spacing`. A sheet that
        is too small for it, or has a hole that cannot be grown by it, is not used, and a warning names it.
    n_threads
        Threads for `fit_mode=3`. 0 = 4 threads.
    tidy
        When the search is done, lay loose parts edge to edge and equal parts in pairs, and fill free places with parts of
        the emptiest sheet and parts left out. Never needs more material for the same parts, and never leaves out more.
        False = the layout as the search left it.
    exact_fit
        When parts are left out, or more sheets are used than their area asks for, search once more for parts that fill
        a sheet exactly, in quarter turns at most. The layout is taken only if it places more parts, needs less sheet area, or
        leaves a larger rest. The search is the one of `opennest`; it takes typically a few seconds,
        up to about 23 seconds for a large job on a busy computer, and at most as long again as a `time_budget_secs` that you give.
        Not used with `fit_mode=1`.
    fewer_sheets
        For equal sheets that hold up to about 13 parts each: when the solve is done, search which parts share a sheet, turned edge
        against edge. Takes about 40 seconds more, at most two minutes; the same seed gives the same layout. Not used with
        `fit_mode` 1 and 2. `time_budget_secs` holds for this search too.
    kerf
        Full width of the cut. `spacing` is at least the kerf and `sheet_spacing` at least half of it. [cut_lines][compas_nest.cut_lines]
        then gives the path of the tool, so that parts keep the size they were drawn with. 0 = no room for the cut.

    """

    def __init__(
        self,
        iterations: int = 4000,
        num_rotations: int = 3600,
        spacing: float = 0.0,
        seed: int = 100,
        n_starts: int = 1,
        part_holes_mode: int = 1,
        pole_max: int = 16,
        final_compact: int = 2,
        fit_mode: int = 0,
        max_sheets: int = 0,
        time_budget_secs: float = 0.0,
        simplify_tolerance: float = 0.0,
        verbose: bool = True,
        *,
        sheet_spacing: float | None = None,
        n_threads: int = 0,
        tidy: bool = True,
        exact_fit: bool = True,
        fewer_sheets: bool = True,
        kerf: float = 0.0,
    ) -> None:
        self.iterations = iterations
        self.num_rotations = num_rotations
        self.spacing = spacing
        self.seed = seed
        self.n_starts = n_starts
        self.part_holes_mode = part_holes_mode
        self.pole_max = pole_max
        self.final_compact = final_compact
        self.fit_mode = fit_mode
        self.max_sheets = max_sheets
        self.time_budget_secs = time_budget_secs
        self.simplify_tolerance = simplify_tolerance
        self.verbose = verbose
        self.sheet_spacing = sheet_spacing
        self.n_threads = n_threads
        self.tidy = tidy
        self.exact_fit = exact_fit
        self.fewer_sheets = fewer_sheets
        self.kerf = kerf

    def _params(self) -> Any:
        p = _nest_physics.NpParams()
        p.num_rotations = (
            int(self.num_rotations) if self.num_rotations > 0 else 3600
        )  # 0 leaves the angles to the solver
        p.simplify_tolerance = float(self.simplify_tolerance)
        p.seed = int(self.seed)
        p.n_starts = int(self.n_starts)
        p.part_holes_mode = int(self.part_holes_mode)
        p.pole_max = int(self.pole_max)
        p.final_compact = int(self.final_compact)
        p.fit_mode = int(self.fit_mode)
        p.n_threads = int(self.n_threads)
        p.iter_mode = 0 if self.time_budget_secs > 0 else 1
        p.time_budget_secs = max(0.0, float(self.time_budget_secs))
        p.iter_budget = max(1, int(self.iterations)) if p.iter_mode else 0

        return p

    def start(self, geo: nest_geo, sheets: nest_sheets) -> collision_solve:
        """Start the solve on a background thread and return at once.

        Parameters
        ----------
        geo
            Parts to nest.
        sheets
            Sheets to nest into.

        Returns
        -------
        collision_solve

        """
        gaps, room = edge_spacing(self.spacing, self.sheet_spacing, self.kerf)
        given, (sheets, usable) = len(sheets.sheets), sheets._for_nest(geo, strict=False, **room)
        job = _nest_physics.Job(
            **geo._to_arrays(), **sheets._to_arrays(usable), **gaps, kerf=float(self.kerf)
        )
        params, max_sheets = self._params(), max(0, int(self.max_sheets))
        steps = bool(self.exact_fit), bool(self.tidy), bool(self.fewer_sheets)

        def run() -> dict[str, Any]:
            return {"layout": job.run(params, max_sheets, *steps), "overlaps": job.overlaps()}

        return collision_solve(geo, sheets, job, run, given, usable, float(self.kerf))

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
            "{} s".format(self.time_budget_secs)
            if self.time_budget_secs > 0
            else "~{}".format(self.iterations)
        )
        result = run_to_end(
            handle,
            "opennest_collision",
            (lambda: "{} rounds of {}".format(handle.progress(), limit)) if self.verbose else None,
        )

        if result.overlaps:
            warnings.warn(
                "{} pair(s) of parts overlap in this layout. Use more iterations, or opennest.".format(
                    result.overlaps
                ),
                stacklevel=2,
            )

        return result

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
        Start angles tried per part. A part without its own limit can end at any angle in between. To limit the
        angles, use `rotations` of [nest_geo.add_part][compas_nest.nest_geo.add_part].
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
        Smallest distance from parts to the edge and the holes of a sheet. None = the same as `spacing`.
    n_threads
        Threads for `fit_mode=3`. 0 = 4 threads.
    tidy
        When the search is done, lay loose parts edge to edge and equal parts in pairs. Never uses more sheets, and never
        leaves out more parts. False = the layout as the search left it.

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

    def _params(self) -> Any:
        p = _nest_physics.NpParams()
        p.num_rotations = max(1, int(self.num_rotations))
        p.simplify_tolerance = float(self.simplify_tolerance)
        p.seed = int(self.seed)
        p.n_starts = int(self.n_starts)
        p.part_holes_mode = int(self.part_holes_mode)
        p.pole_max = int(self.pole_max)
        p.final_compact = int(self.final_compact)
        p.fit_mode = int(self.fit_mode)
        p.max_sheets = int(self.max_sheets)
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
        job = _nest_physics.Job(**geo._to_arrays(), **sheets._to_arrays(), **edge_spacing(self.spacing, self.sheet_spacing))
        params, tidy = self._params(), bool(self.tidy)

        def run() -> dict[str, Any]:
            layout = job.run(params, tidy)
            overlaps, _, _ = _nest_physics.quality()
            return {"layout": layout, "overlaps": overlaps}

        handle = collision_solve(geo, sheets, run)
        handle._job = job
        return handle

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
        limit = "{} s".format(self.time_budget_secs) if self.time_budget_secs > 0 else "~{}".format(self.iterations)
        result = run_to_end(handle, "opennest_collision", (lambda: "{} rounds of {}".format(handle.progress(), limit)) if self.verbose else None)
        if result.overlaps:
            warnings.warn("{} pair(s) of parts overlap in this layout. Use more iterations, or opennest.".format(result.overlaps), stacklevel=2)
        return result

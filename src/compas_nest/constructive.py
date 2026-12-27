"""The part-by-part engine: parts are placed one after another, only at the angles you allow."""

import threading
from collections.abc import Sequence
from typing import Any

from compas_nest import _constructive

from .datastructures import nest_geo
from .datastructures import nest_sheets
from .handle import edge_spacing
from .handle import live_handle
from .handle import part_order
from .handle import run_to_end
from .result import nest_result

__all__ = ["constructive_solve", "opennest_constructive"]

STRIP: dict[str | None, int] = {None: 0, "x": 1, "y": 2}
ORDER = (0, 131072, 262144)  # off, loose, strict
LAYOUT_SEARCH = 8192
ALIGN_ROTATIONS = 16384
SIMPLE_CONTACTS = (
    32768  # searches with simplified outlines, checks with the exact ones: about 3 times faster
)


class constructive_solve(live_handle):
    """A running solve of the part-by-part engine, from [opennest_constructive.start][compas_nest.opennest_constructive.start]."""

    _engine = _constructive
    _busy = threading.Lock()

    def progress(self) -> int:
        """Copies placed in the best layout so far. The engine does not count rounds.

        Returns
        -------
        int

        """
        return self._job.placed() if self.is_running() else len(self.wait().placed)


class opennest_constructive:
    """Nest parts one after another.

    The engine tries many orders and keeps the best layout. Use it when parts may only turn to a few fixed angles, or
    may be mirrored. Sheets can have any shape and holes. Different ones are filled in their order. The Grasshopper
    component of the same engine is OpenNestConstructive.

    Parameters
    ----------
    time_budget_secs
        Time limit in seconds. None = 10, and the search of `fewer_sheets` on top. The solve takes all of it, also for
        a small job, unless `restarts` ends it. If the time is too short to place everything once, parts stay
        unplaced. 0 = no limit, then the same input gives the same layout as long as `workers` is 1.
    rotations
        Number of angles per part, in steps of 360 / `rotations` degrees. An exact limit, except with `align_rotations`: a part
        that fits at none of them is left out. 1 = parts stay as drawn. 0 = no limit: steps of 45 degrees, and any angle in the search of
        `fewer_sheets`. `rotations` of [nest_geo.add_part][compas_nest.nest_geo.add_part] goes first.
    angles
        Allowed angles in degrees, in place of `rotations`.
    mirror
        Allow parts to be mirrored. Leave it off if the material has a good side.
    spacing
        Smallest distance between two parts.
    sheet_spacing
        Smallest distance from parts to the edge and the holes of a sheet. None = the same as `spacing`. A sheet that
        is too small for it, or has a hole that cannot be grown by it, is not used, and a warning names it.
    max_sheets
        Use at most this many sheets. 0 = all sheets.
    seed
        Random seed.
    restarts
        Number of constructions per worker. 0 = until the time is over, or 4 without a time limit. A number ends the solve
        early only without a time limit, with `layout_search=False` or with `input_order`.
    workers
        Threads that search independently.
    layout_search
        Spend most of the time on improving whole layouts. With a time limit, a first plain layout comes at once; get it
        with [snapshot][compas_nest.handle.live_handle.snapshot] of the handle from `start`.
    strip
        For one long sheet of which only the used length counts: "x" or "y", the direction to save. None = off.
    align_rotations
        Parts drawn at an angle also get the rotations that make them upright. Not used together with `angles`, and
        not for parts with their own limit.
    verbose
        Print the result.
    tidy
        When the search is done, lay loose parts edge to edge and equal parts in pairs, and fill free places with parts of
        the emptiest sheet and parts left out. Never needs more material for the same parts, and never leaves out more.
        False = the layout as the search left it.
        With `input_order="loose"` parts only go to earlier sheets, with "strict" and with `strip` none changes its sheet.
    input_order
        Place parts in the order you added them, all copies of one part together. "off" or False = the engine
        chooses the order. "loose" or True = a later part may still fill a gap on an earlier sheet. "strict" = no
        part goes to an earlier sheet than the part before it. `layout_search` has no effect then.
    exact_fit
        When parts are left out, or more sheets are used than their area asks for, search once more for parts that fill
        a sheet exactly, in quarter turns at most. The layout is taken only if it places more parts, needs less sheet area, or
        leaves a larger rest. The search is the one of `opennest`; it takes typically a few seconds,
        up to about 23 seconds for a large job on a busy computer, and at most as long again as a `time_budget_secs` that you give.
        Not used if `angles` leave out 0.
    use_holes
        Allow small parts inside the holes of larger ones.
    fewer_sheets
        For equal sheets that hold up to about 13 parts each: when the solve is done, search which parts share a sheet, turned edge
        against edge in the steps of `rotations`. 0, or more than 2 with `align_rotations`, = any angle. Takes about 40
        seconds more, at most 120; the same seed gives the same layout. Not used with `input_order` and `angles`. A
        `time_budget_secs` that you give holds for this search too.
    kerf
        Full width of the cut. `spacing` is at least the kerf and `sheet_spacing` at least half of it. [cut_lines][compas_nest.cut_lines]
        then gives the path of the tool, so that parts keep the size they were drawn with. 0 = no room for the cut.

    """

    def __init__(
        self,
        time_budget_secs: float | None = None,
        rotations: int = 0,
        angles: Sequence[float] | None = None,
        mirror: bool = False,
        spacing: float = 0.0,
        sheet_spacing: float | None = None,
        max_sheets: int = 0,
        seed: int = 100,
        restarts: int = 0,
        workers: int = 1,
        layout_search: bool = True,
        strip: str | None = None,
        align_rotations: bool = False,
        verbose: bool = True,
        *,
        tidy: bool = True,
        input_order: bool | str = False,
        exact_fit: bool = True,
        use_holes: bool = True,
        fewer_sheets: bool = True,
        kerf: float = 0.0,
    ) -> None:
        self.time_budget_secs = time_budget_secs
        self.rotations = rotations
        self.angles = angles
        self.mirror = mirror
        self.spacing = spacing
        self.sheet_spacing = sheet_spacing
        self.max_sheets = max_sheets
        self.seed = seed
        self.restarts = restarts
        self.workers = workers
        self.layout_search = layout_search
        self.strip = strip
        self.align_rotations = align_rotations
        self.verbose = verbose
        self.tidy = tidy
        self.input_order = input_order
        self.exact_fit = exact_fit
        self.use_holes = use_holes
        self.fewer_sheets = fewer_sheets
        self.kerf = kerf

    def _params(self) -> Any:
        if self.strip not in STRIP:
            raise ValueError("strip must be 'x', 'y' or None, not {!r}".format(self.strip))

        p = _constructive.NcParams()
        p.beam_width, p.branch_parts, p.position_limit = 8, 4, 32
        p.workers = int(self.workers)
        p.seed = int(self.seed)
        p.rotations = max(0, int(self.rotations))
        p.time_limit = max(
            0.0, 10.0 if self.time_budget_secs is None else float(self.time_budget_secs)
        )
        p.restarts = int(self.restarts) or (1000000 if p.time_limit > 0 else 4)
        p.flags = (
            SIMPLE_CONTACTS
            | ORDER[part_order(self.input_order)]
            | (LAYOUT_SEARCH if self.layout_search else 0)
            | (ALIGN_ROTATIONS if self.align_rotations else 0)
        )

        return p

    def start(self, geo: nest_geo, sheets: nest_sheets) -> constructive_solve:
        """Start the solve on a background thread and return at once.

        Parameters
        ----------
        geo
            Parts to nest.
        sheets
            Sheets to nest into.

        Returns
        -------
        constructive_solve

        Raises
        ------
        ValueError
            If the parts, sheets or settings cannot be used.

        """
        gaps, room = edge_spacing(self.spacing, self.sheet_spacing, self.kerf)
        given, (sheets, usable) = (
            len(sheets.sheets),
            sheets._for_nest(geo, strict=part_order(self.input_order) == 2, **room),
        )
        job = _constructive.Job(
            **geo._to_arrays(), **sheets._to_arrays(usable), **gaps, kerf=float(self.kerf)
        )
        params = self._params()
        angles = [float(a) for a in self.angles or []]

        def run() -> dict[str, Any]:
            layout = job.run(
                params,
                max_sheets=max(0, int(self.max_sheets)),
                angles=angles,
                align=bool(self.align_rotations),
                strip=STRIP[self.strip],
                order=part_order(self.input_order),
                mirror=bool(self.mirror),
                use_holes=bool(self.use_holes),
                exact_fit=bool(self.exact_fit),
                tidy=bool(self.tidy),
                fewer_sheets=bool(self.fewer_sheets),
                time_is_limit=self.time_budget_secs is not None,
            )
            return {"layout": layout}

        return constructive_solve(geo, sheets, job, run, given, usable, float(self.kerf))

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

        return run_to_end(
            handle,
            "opennest_constructive",
            (lambda: "{} parts placed".format(handle.progress())) if self.verbose else None,
        )

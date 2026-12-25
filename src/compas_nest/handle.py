"""What the three solvers share: a solve running on a background thread."""

import sys
import threading
import time
from collections.abc import Callable
from types import ModuleType
from typing import Any

from ._exact_fit import ExactFit
from .datastructures import nest_geo
from .datastructures import nest_sheets
from .result import nest_result

__all__ = ["edge_spacing", "live_handle", "part_order", "run_to_end", "solve_handle"]

ORDERS = {"off": 0, "loose": 1, "strict": 2}


class solve_handle:
    """A solve running on a background thread.

    You get one from the `start` method of a solver. An engine runs one solve at a time: starting a second one
    before the first has ended raises a `RuntimeError`.

    """

    _engine: ModuleType
    _busy: threading.Lock
    _again: ExactFit | None = None  # second search, runs after the engine

    def __init__(self, geo: nest_geo, sheets: nest_sheets, run: Callable[[], dict[str, Any]], given: int, usable: list[int]) -> None:
        self.geo = geo
        self._sheets, self._given = sheets, given  # so many of the sheets were given, the others are copies
        self._usable = usable  # indices of the sheets the engine knows
        self.sheet_origins: list[tuple[float, float]] = sheets.origins()
        self._output: dict[str, Any] = {}
        self._error: BaseException | None = None
        self._cancelled = False
        if not self._busy.acquire(blocking=False):
            raise RuntimeError("This engine is still busy with another solve. Call wait() on it first.")

        def work() -> None:
            try:
                self._output = run()
            except BaseException as error:  # handed over to the thread that calls wait()
                self._error = error
            finally:
                self._busy.release()

        self._thread = threading.Thread(target=work, daemon=True)
        self._thread.start()

    def is_running(self) -> bool:
        """Whether the solve is still running.

        Returns
        -------
        bool

        """
        running = self._thread.is_alive()
        if running and self._cancelled:
            self._engine.cancel()  # engines clear the request when they start, so repeat it
            if self._again:
                self._again.cancel()
        return running

    def cancel(self) -> None:
        """Ask the solve to stop soon. `wait` then returns the best layout found so far."""
        self._cancelled = True
        self.is_running()

    def wait(self) -> nest_result:
        """Block until the solve has ended.

        Returns
        -------
        nest_result

        Raises
        ------
        ValueError
            If the engine cannot use the parts, sheets or settings.

        """
        while self.is_running():
            self._thread.join(0.05)
        if self._error is not None:
            raise self._error
        return self._result(**self._output)

    def _result(self, layout: tuple[Any, ...], **more: Any) -> nest_result:
        part, sheet, *pose = layout
        layout = (part, [self._usable[s] if s >= 0 else -1 for s in sheet], *pose)
        result = nest_result._from_engine(layout, geo=self.geo, sheet_origins=self.sheet_origins, **more)
        shown = max([self._given, *(p["sheet_id"] + 1 for p in result.placements)])
        result.sheets, result.sheet_origins = nest_sheets(self._sheets.sheets[:shown]), self.sheet_origins[:shown]
        return result


class live_handle(solve_handle):
    """A running solve that can show its best layout so far."""

    _job: Any

    def progress(self) -> int:
        """Rounds (collision engine) or generations (NFP engine) completed so far.

        Returns
        -------
        int

        """
        return self._engine.progress()

    def snapshot(self) -> nest_result:
        """The best layout so far, or the final one once the solve has ended.

        Returns
        -------
        nest_result

        """
        if not self.is_running():
            return self.wait()
        return self._result(self._job.layout())


def run_to_end(handle: solve_handle, name: str, status: Callable[[], str] | None) -> nest_result:
    """Wait for a solve. Ctrl-C stops it and keeps the best layout. With `status`, print one line of progress."""
    try:
        while handle.is_running():
            if status:
                sys.stdout.write("\r[{}] {}  (Ctrl-C = stop)".format(name, status()))
                sys.stdout.flush()
            time.sleep(0.05)
    except KeyboardInterrupt:
        handle.cancel()
    result = handle.wait()
    if status:
        print("\n[{}] placed {} of {} parts on {} sheet(s).".format(name, len(result.placed), len(result.placements), result.n_sheets))
    return result


def part_order(value: bool | str) -> int:
    """`input_order` of a solver as the number the engines use: 0 = off, 1 = loose, 2 = strict."""
    if isinstance(value, bool):
        return int(value)
    if value not in ORDERS:
        raise ValueError("input_order must be 'off', 'loose', 'strict', True or False, not {!r}".format(value))
    return ORDERS[value]


def edge_spacing(spacing: float, sheet_spacing: float | None) -> dict[str, Any]:
    """Checked spacing and sheet spacing. Without a sheet spacing, the edge gets the same distance as the parts."""
    edge = spacing if sheet_spacing is None else sheet_spacing
    if not (spacing >= 0 and edge >= 0):
        raise ValueError("spacing and sheet_spacing must not be negative")
    return {"spacing": float(spacing), "sheet_spacing": float(edge)}

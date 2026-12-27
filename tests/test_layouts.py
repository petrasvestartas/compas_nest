"""Layouts of all three engines, measured with Shapely on the outlines as drawn."""

import math
import random
import threading
import time

import pytest
from compas.data import json_dumps
from compas.data import json_loads
from compas.geometry import Polyline
from shapely.geometry import Polygon

from compas_nest import cut_lines
from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import offset_geo
from compas_nest import offset_polyline
from compas_nest import opennest
from compas_nest import opennest_collision
from compas_nest import opennest_constructive


def ring(*points, at=(0, 0)):
    points = [[x + at[0], y + at[1], 0] for x, y in points]
    return Polyline(points + points[:1])


def rect(w, h, x=0, y=0):
    return ring((0, 0), (w, 0), (w, h), (0, h), at=(x, y))


def polygon(outline, holes=()):
    return Polygon([p[:2] for p in outline], [[p[:2] for p in hole] for hole in holes])


L_SHAPE = ((0, 0), (40, 0), (40, 12), (12, 12), (12, 30), (0, 30))
TRIANGLE = ((0, 0), (30, 4), (8, 26))


def blob(seed, size, points=60):
    rnd = random.Random(seed)
    a, b = rnd.uniform(0.1, 0.3), rnd.uniform(0, 6)
    angles = [2 * math.pi * i / points for i in range(points)]

    return ring(
        *[
            (
                size * (1 + a * math.sin(3 * t + b)) * math.cos(t),
                size * (1 + a * math.sin(3 * t + b)) * math.sin(t),
            )
            for t in angles
        ]
    )


@pytest.fixture
def parts():
    geo = nest_geo()
    geo.add_part(ring(*L_SHAPE), copies=4)
    geo.add_part(ring(*TRIANGLE, at=(300, -50)), copies=4)
    geo.add_part(rect(36, 36), holes=[rect(22, 22, 7, 7)], copies=2)
    geo.add_part(rect(9, 6), copies=4)
    geo.add_part(blob(1, 10), copies=2)

    return geo


@pytest.fixture
def stock():
    sheets = nest_sheets()

    for x in (500, 700):
        sheets.add_sheet(rect(150, 110, x, 20), holes=[rect(20, 14, x + 60, 60)])

    return sheets


def solvers(**options):
    return [
        pytest.param(
            lambda **more: opennest(**{"generations": 3, "verbose": False, **options, **more}),
            id="nfp",
        ),
        pytest.param(
            lambda **more: opennest_collision(
                **{"iterations": 600, "num_rotations": 64, "verbose": False, **options, **more}
            ),
            id="collision",
        ),
        pytest.param(
            lambda **more: opennest_constructive(
                **{"time_budget_secs": 0, "restarts": 1, "verbose": False, **options, **more}
            ),
            id="constructive",
        ),
    ]


def check(
    result, sheets, spacing=0.0, edge=None, tolerance=1.1e-3
):  # opennest_collision: 1e-3 and rounding
    """No overlaps, distances kept, everything on its sheet."""
    edge = spacing if edge is None else edge

    for group in result.placed_polylines():
        sheet = sheets.sheets[group["sheet_id"]]
        free = polygon(sheet["outline"], sheet["holes"])
        shapes = [polygon(part["outline"], part["holes"]) for part in group["parts"]]

        for i, shape in enumerate(shapes):
            assert shape.difference(free).area <= tolerance * shape.length, "part outside the sheet"

            if edge:
                assert free.boundary.distance(shape) >= edge - tolerance, "too close to the edge"

            for other in shapes[:i]:
                assert shape.intersection(other, grid_size=1e-7).area <= tolerance * min(
                    shape.length, other.length
                ), "parts overlap"

                if spacing:
                    assert shape.distance(other) >= spacing - tolerance, "parts too close"


def turned_by(result, part_index):
    return [math.degrees(p["angle"]) % 360 for p in result.placed if p["part_index"] == part_index]


def is_step(angle, n):
    step = 360 / n
    return min(angle % step, step - angle % step) < 1e-3


@pytest.mark.parametrize("solver", solvers())
@pytest.mark.parametrize("spacing, edge", [(0, None), (2, None), (2, 5), (4, 0), (4, 1), (0, 3)])
def test_spacing(solver, parts, stock, spacing, edge):
    result = solver(spacing=spacing, sheet_spacing=edge).solve(parts, stock)
    assert len(result.placed) == len(result.placements) == 16
    assert not result.overlaps
    check(result, stock, spacing, edge)


def star(rnd, size, x=0.0, y=0.0):
    """A random outline with sharp corners, some of them inward."""
    n = rnd.randint(3, 7)
    turns = [2 * math.pi * (i + rnd.uniform(-0.3, 0.3)) / n for i in range(n)]

    return ring(
        *[
            (size * r * math.cos(a), size * r * math.sin(a))
            for a in turns
            for r in [rnd.uniform(0.35, 1)]
        ],
        at=(x, y),
    )


def small_margin_job(seed):
    """Sharp parts, sheets with inward corners and with sharp holes."""
    rnd = random.Random(seed)
    geo, sheets = nest_geo(), nest_sheets()

    for _ in range(6):
        geo.add_part(star(rnd, rnd.uniform(12, 30)), copies=3)

    for x in (0, 300, 600):
        w, h = rnd.uniform(90, 130), rnd.uniform(70, 100)
        corner = (rnd.uniform(0.4, 0.7) * w, rnd.uniform(0.4, 0.7) * h)
        outline = ring((0, 0), (w, 0), (w, 0.4 * h), corner, (0.5 * w, h), (0, h), at=(x, 0))
        sheets.add_sheet(outline, holes=[star(rnd, 12, x + 0.25 * w, 0.4 * h)])

    return geo, sheets


def check_strictly(result, sheets, spacing, margin, tolerance=2e-3):
    """Depth and distance of every part, not the area it covers beyond the edge."""

    for group in result.placed_polylines():
        sheet = sheets.sheets[group["sheet_id"]]
        free = polygon(sheet["outline"], sheet["holes"])
        shapes = [polygon(part["outline"], part["holes"]) for part in group["parts"]]

        for i, shape in enumerate(shapes):
            assert shape.buffer(-tolerance).within(free), (
                "part outside the sheet or in a hole of it"
            )
            assert free.boundary.distance(shape) >= margin - tolerance, "too close to the edge"

            for other in shapes[:i]:
                assert shape.distance(other) >= spacing - tolerance, "parts too close"


@pytest.mark.parametrize("solver", solvers())
@pytest.mark.parametrize("margin", [0.0, 2.0, 4.0])  # none, a quarter and half of the spacing
@pytest.mark.parametrize("seed", range(3))
def test_edge_distance_below_half_the_spacing(solver, margin, seed):
    geo, sheets = small_margin_job(seed)
    result = solver(spacing=8.0, sheet_spacing=margin).solve(geo, sheets)
    assert len(result.placed) >= 6
    check_strictly(result, sheets, 8.0, margin)


@pytest.mark.parametrize("solver", solvers())
@pytest.mark.parametrize("unit", [0.001, 1 / 25.4])
def test_metres_and_inches(solver, unit):
    """The engines have fixed tolerances for millimetres; they must not cost clearance in other units."""
    geo, sheets = nest_geo(), nest_sheets()

    for outline, copies in (
        (ring(*L_SHAPE), 6),
        (ring(*TRIANGLE), 6),
        (blob(1, 14), 4),
        (blob(2, 11), 4),
    ):
        geo.add_part(outline.scaled(6 * unit), copies=copies)

    for x in (0, 1200):
        sheets.add_sheet(rect(1000, 600, x).scaled(unit))

    result = solver(spacing=2 * unit).solve(geo, sheets)
    assert len(result.placed) == 20
    check(result, sheets, 2 * unit, tolerance=2e-3 * unit)


@pytest.mark.parametrize("solver", solvers())
@pytest.mark.parametrize("spacing, edge", [(0, None), (3, None), (4, 1)])
def test_irregular_sheet(solver, parts, spacing, edge):
    sheets = nest_sheets()
    sheets.add_sheet(
        ring((0, 0), (220, 0), (180, 70), (90, 80), (90, 190), (20, 170), at=(-40, 1000)),
        holes=[blob(3, 12).translated([40, 1050, 0])],
    )
    result = solver(spacing=spacing, sheet_spacing=edge).solve(parts, sheets)
    assert len(result.placed) >= 14
    check(result, sheets, spacing, edge)


@pytest.mark.parametrize("solver", solvers(spacing=2.0, sheet_spacing=6.0))
def test_rectangles(solver):
    geo = nest_geo()
    geo.add_part(rect(30, 20), copies=6)
    geo.add_part(rect(12, 9), copies=6)
    sheets = nest_sheets()
    sheets.add_sheet(rect(120, 90), holes=[rect(10, 10, 50, 40)])
    result = solver().solve(geo, sheets)
    assert len(result.placed) == 12
    check(result, sheets, 2.0, 6.0)


@pytest.mark.parametrize("solver", solvers(spacing=1.0))
def test_rotation_limits(solver, stock):
    geo = nest_geo()
    limits = (1, 2, 4, 3, 0)

    for limit in limits:
        geo.add_part(ring(*L_SHAPE), copies=2, rotations=limit)

    geo.add_part(rect(9, 6), copies=4, rotations=1)
    result = solver().solve(geo, stock)
    assert len(result.placed) == 14

    for i, limit in enumerate(limits):
        assert all(is_step(angle, limit) for angle in turned_by(result, i) if limit)

    assert all(is_step(angle, 1) for angle in turned_by(result, 5))
    check(result, stock, 1.0)


def test_rotation_limits_survive_offset():
    geo = nest_geo()
    geo.add_part(rect(10, 5), rotations=2)
    assert offset_geo(geo, 1).parts[0]["rotations"] == 2


@pytest.mark.parametrize(
    "solver",
    [
        lambda: opennest(
            generations=15,
            rotations=8,
            smart_rotations=True,
            spacing=0,
            sheet_spacing=0,
            seed=30,
            verbose=False,
        ),  # as in the report
        lambda: opennest(smart_rotations=True, verbose=False),
        lambda: opennest(rotations=12, verbose=False),
        lambda: opennest(rotations=72, verbose=False),
        lambda: opennest_collision(verbose=False),
        lambda: opennest_constructive(rotations=12, time_budget_secs=5, verbose=False),
    ],
)
def test_part_that_only_fits_diagonally(solver):
    # https://github.com/petrasvestartas/OpenNest/issues/11: fits at about 22 to 35 degrees only
    geo = nest_geo()
    geo.add_part(rect(1250, 100))
    sheets = nest_sheets()
    sheets.add_sheet(rect(1200, 800))
    result = solver().solve(geo, sheets)
    assert len(result.placed) == 1
    assert 20 < turned_by(result, 0)[0] % 90 < 70
    check(result, sheets)


@pytest.mark.parametrize("limit", [12, 16, 36, 72])
def test_part_that_only_fits_diagonally_with_its_own_limit(limit):
    geo = nest_geo()
    geo.add_part(rect(1250, 100), rotations=limit)
    sheets = nest_sheets.from_size(1200, 800)
    result = opennest(verbose=False).solve(geo, sheets)
    assert [is_step(angle, limit) for angle in turned_by(result, 0)] == [True]
    check(result, sheets)


@pytest.mark.parametrize("limit", [1, 4, 8])
def test_part_with_a_limit_that_never_fits_is_left_out(limit):
    geo = nest_geo()
    geo.add_part(rect(1250, 100), rotations=limit)
    geo.add_part(rect(300, 200))
    result = opennest(verbose=False).solve(geo, nest_sheets.from_size(1200, 800))
    assert [p["part_index"] for p in result.placed] == [1]


@pytest.mark.parametrize("smart", [False, True])
def test_only_smart_rotations_leave_the_steps(smart):
    geo = nest_geo()
    geo.add_part(rect(1250, 100))
    geo.add_part(ring((0, 0), (300, 20), (120, 200)), copies=4)
    result = opennest(generations=3, rotations=4, smart_rotations=smart, verbose=False).solve(
        geo, nest_sheets.from_size(1200, 800, count=2)
    )
    assert len(result.placed) == (5 if smart else 4)

    if smart:
        assert not is_step(turned_by(result, 0)[0], 4)
    else:
        assert all(is_step(angle, 4) for angle in turned_by(result, 1))


def test_any_sheet_order_starts_with_the_largest_sheet():
    geo = nest_geo()
    geo.add_part(rect(200, 100), copies=8)
    sheets = nest_sheets()

    for width, height in ((420, 210), (820, 210)):
        sheets.add_sheet(rect(width, height))

    given, free = (
        opennest(any_sheet_order=on, verbose=False).solve(geo, sheets) for on in (False, True)
    )
    assert {p["sheet_id"] for p in given.placed} == {0, 1}
    assert {p["sheet_id"] for p in free.placed} == {1}
    assert len(given.placed) == len(free.placed) == 8


def test_one_rotation_keeps_parts_as_drawn(parts, stock):
    result = opennest(generations=2, rotations=1, verbose=False).solve(parts, stock)
    assert {p["angle"] for p in result.placed} == {0.0}


@pytest.mark.parametrize("rotations", [4, 12, 36])
def test_all_angles_are_steps_without_smart_rotations(parts, stock, rotations):
    result = opennest(generations=3, rotations=rotations, verbose=False).solve(parts, stock)
    assert all(is_step(math.degrees(p["angle"]), rotations) for p in result.placed)


def test_input_order():
    # On each strip only one large part fits. In input order the small ones come first and take the
    # first sheet.
    geo = nest_geo()
    geo.add_part(ring((0, 0), (50, 0), (50, 18), (0, 20)), copies=2, rotations=1)
    geo.add_part(ring((0, 0), (90, 0), (90, 18), (0, 20)), copies=1, rotations=1)
    sheets = nest_sheets.from_size(105, 21, count=2)
    ordered = opennest(input_order=True, verbose=False).solve(geo, sheets)
    assert [p["sheet_id"] for p in ordered.placements] == [0, 0, 1]
    free = opennest(verbose=False).solve(geo, sheets)
    assert len(free.placed) == 3

    for result in (ordered, free):
        check(result, sheets)


def test_input_order_goes_on_after_a_part_that_does_not_fit():
    geo = nest_geo()
    geo.add_part(rect(200, 200))
    geo.add_part(ring(*TRIANGLE), copies=2)
    result = opennest(input_order=True, verbose=False).solve(geo, nest_sheets.from_size(80, 80))
    assert [p["sheet_id"] for p in result.placements] == [-1, 0, 0]


@pytest.mark.parametrize("solver", [opennest, opennest_constructive])
@pytest.mark.parametrize(
    "order, sheet_ids", [("loose", [0, 1, 0]), (True, [0, 1, 0]), ("strict", [0, 1, 1])]
)
def test_input_order_loose_and_strict(solver, order, sheet_ids):
    # The second part needs a new sheet. The third one fits beside the first: loose goes back,
    # strict does not.
    geo = nest_geo()

    for width in (60, 70, 30):
        geo.add_part(ring((0, 0), (width, 0), (width, 18), (0, 20)), rotations=1)

    sheets = nest_sheets.from_size(105, 21, count=3)
    result = solver(input_order=order, time_budget_secs=2, verbose=False).solve(geo, sheets)
    assert [p["sheet_id"] for p in result.placements] == sheet_ids
    check(result, sheets)


@pytest.mark.parametrize("solver", [opennest, opennest_constructive])
def test_input_order_strict_never_goes_back(solver, parts):
    sheets = nest_sheets.from_size(70, 60, count=12)
    result = solver(input_order="strict", spacing=1, time_budget_secs=2, verbose=False).solve(
        parts, sheets
    )
    sheet_ids = [p["sheet_id"] for p in result.placements]
    assert sheet_ids == sorted(sheet_ids) and -1 not in sheet_ids
    check(result, sheets, 1.0)


@pytest.mark.parametrize("solver", [opennest, opennest_constructive])
@pytest.mark.parametrize("order", ["Strict", "keep", 2, None])
def test_input_order_rejects_other_words(solver, order, parts, stock):
    with pytest.raises(ValueError, match="input_order must be"):
        solver(input_order=order, verbose=False).solve(parts, nest_sheets.from_size(150, 110))


@pytest.mark.parametrize("placement_type", [0, 1, 2, 3])
def test_placement_types(parts, stock, placement_type):
    result = opennest(generations=2, placement_type=placement_type, spacing=1, verbose=False).solve(
        parts, stock
    )
    assert len(result.placed) == 16
    check(result, stock, 1.0)


def test_bottom_left_starts_at_the_left_edge(parts, stock):
    result = opennest(generations=2, placement_type=3, verbose=False).solve(parts, stock)
    outlines = [part["outline"] for part in result.placed_polylines()[0]["parts"]]
    assert min(p[0] for outline in outlines for p in outline) == pytest.approx(500, abs=1e-3)


def test_unknown_placement_type(parts, stock):
    with pytest.raises(ValueError):
        opennest(placement_type=4).solve(parts, stock)


@pytest.mark.parametrize(
    "option",
    [
        "exact_voids",
        "simplified_search",
        "extended_search",
        "smart_rotations",
        "try_all_rotations",
        "exact_nfp",
        "use_holes",
    ],
)
@pytest.mark.parametrize("value", [False, True])
def test_nfp_switches(parts, stock, option, value):
    result = opennest(generations=2, spacing=1.0, verbose=False, **{option: value}).solve(
        parts, stock
    )
    assert len(result.placed) == 16
    check(result, stock, 1.0)


@pytest.mark.parametrize(
    "fit_mode, equal", [(0, True), (1, True), (2, True), (3, True), (0, False), (3, False)]
)
def test_fit_modes(parts, stock, fit_mode, equal):
    if not equal:
        stock.sheets[0] = nest_sheets.from_size(70, 60).sheets[0]

    result = opennest_collision(
        iterations=600, num_rotations=32, fit_mode=fit_mode, spacing=1.0, n_threads=2, verbose=False
    ).solve(parts, stock)
    assert len(result.placed) >= (12 if fit_mode == 1 else 16)
    check(result, stock, 1.0)


@pytest.mark.parametrize("solver", solvers())
def test_max_sheets(solver, parts):
    sheets = nest_sheets.from_size(80, 60, count=5)
    result = solver(max_sheets=2).solve(parts, sheets)
    assert result.n_sheets == 2
    assert {p["sheet_id"] for p in result.placed} <= {0, 1}
    check(result, sheets)


@pytest.mark.parametrize("solver", solvers())
def test_far_from_the_origin(solver, stock):
    geo = nest_geo()
    geo.add_part(ring(*L_SHAPE, at=(2.5e6, -1.2e6)), copies=6)
    result = solver(spacing=1.0).solve(geo, stock)
    assert len(result.placed) == 6
    check(result, stock, 1.0)


@pytest.mark.parametrize("solver", solvers())
def test_metres(solver):
    geo = nest_geo()

    for points, copies in ((L_SHAPE, 4), (TRIANGLE, 4)):
        geo.add_part(ring(*[(x / 100, y / 100) for x, y in points]), copies=copies)

    geo.add_part(blob(2, 0.1), copies=4)
    sheets = nest_sheets.from_size(1.5, 1.0)
    result = solver(spacing=0.02).solve(geo, sheets)
    assert len(result.placed) == 12
    check(result, sheets, 0.02, tolerance=3e-5)  # opennest computes in steps of 1e-5


@pytest.mark.parametrize(
    "solver",
    [
        lambda: opennest(generations=100000, stagnation=0, time_budget_secs=2, verbose=False),
        lambda: opennest_collision(time_budget_secs=2, verbose=False),
        lambda: opennest_constructive(time_budget_secs=2, restarts=100000, verbose=False),
    ],
)
def test_time_limit(solver, parts, stock):
    began = time.time()
    result = solver().solve(parts, stock)
    assert time.time() - began < 15
    check(result, stock)


@pytest.mark.parametrize(
    "solver",
    [
        lambda: opennest(generations=1000000, stagnation=0, verbose=False),
        lambda: opennest_collision(iterations=10000000, n_starts=100, verbose=False),
        lambda: opennest_constructive(time_budget_secs=600, restarts=1000000, verbose=False),
    ],
)
@pytest.mark.parametrize("delay", [0, 1])
def test_cancel(solver, parts, stock, delay):
    handle = solver().start(parts, stock)

    with pytest.raises(RuntimeError):
        solver().start(parts, stock)

    time.sleep(delay)

    if delay and hasattr(handle, "snapshot"):
        assert len(handle.snapshot().placements) == 16
        assert handle.progress() > 0

    handle.cancel()
    began = time.time()
    result = handle.wait()
    assert time.time() - began < 20
    assert not handle.is_running()
    check(result, stock)


@pytest.mark.parametrize("delay", [0.05, 0.3, 1])
def test_cancel_ends_every_search_of_opennest(straight_parts, delay):
    # with pairs the engine searches several times in a row; the parts need more sheets than there
    # are, so none ends early
    handle = opennest(generations=1000000, tidy=True, verbose=False).start(
        straight_parts, nest_sheets.from_size(160, 120)
    )
    time.sleep(delay)
    handle.cancel()
    began = time.time()
    handle.wait()
    assert time.time() - began < 5


def test_constructive_first_layout(parts, stock):
    handle = opennest_constructive(
        time_budget_secs=20, restarts=1000000, spacing=1.0, layout_search=True, verbose=False
    ).start(parts, stock)
    began = time.time()

    while handle.progress() < 16 and time.time() - began < 10:
        time.sleep(0.01)

    result = handle.snapshot()
    assert len(result.placed) == 16
    check(result, stock, 1.0)
    handle.cancel()
    assert len(handle.wait().placed) == handle.progress() == 16


@pytest.mark.parametrize("solver", solvers())
def test_same_seed_same_layout(solver, parts, stock):
    assert (
        solver(seed=5).solve(parts, stock).placements
        == solver(seed=5).solve(parts, stock).placements
    )


@pytest.mark.parametrize("solver", solvers())
def test_unusable_input(solver, stock):
    with pytest.raises(ValueError, match="no parts"):
        solver().solve(nest_geo(), stock)

    geo = nest_geo()
    geo.add_part(Polyline([[0, 0, 0], [1, 0, 0]]))

    with pytest.raises(ValueError, match="part 0"):
        solver().solve(geo, stock)

    geo = nest_geo()
    geo.add_part(rect(10, 10))

    with pytest.raises(ValueError, match="no sheets"):
        solver().solve(geo, nest_sheets())

    with pytest.raises(ValueError, match="edge spacing"):
        solver(sheet_spacing=70).solve(geo, stock)

    with pytest.raises(ValueError):
        solver(spacing=-1).solve(geo, stock)


def test_engines_run_side_by_side(parts, stock):
    handles = [solver.values[0]().start(parts, stock) for solver in solvers()]

    for handle in handles:
        check(handle.wait(), stock)

    assert threading.active_count() < 20


@pytest.fixture
def mixed_stock():
    """Four sheets of three shapes, too small for all parts of `straight_parts` on fewer."""
    sheets = nest_sheets()
    sheets.add_sheet(ring((0, 0), (130, 0), (130, 60), (70, 110), (0, 110), at=(-300, 40)))
    sheets.add_sheet(rect(150, 90, 500, 20), holes=[rect(20, 14, 560, 60)])
    sheets.add_sheet(rect(150, 90, 700, 20), holes=[rect(20, 14, 760, 60)])
    sheets.add_sheet(blob(3, 80).translated([1000, 100, 0]))

    for x in (1200, 1400, 1600):
        sheets.add_sheet(rect(160, 120, x))

    return sheets


CONSTRUCTIVE = {"time_budget_secs": 0, "restarts": 1, "verbose": False}


def test_constructive_takes_its_time():
    """The whole time by default, as in Grasshopper and C#; a number of constructions ends the solve early."""
    params = opennest_constructive()._params()
    assert params.time_limit == 10 and params.restarts == 1000000
    assert opennest_constructive(time_budget_secs=0)._params().restarts == 4

    geo = nest_geo()
    geo.add_part(rect(20, 10), copies=3)

    for option, ends_early in (({}, False), ({"restarts": 4, "layout_search": False}, True)):
        began = time.perf_counter()
        result = opennest_constructive(time_budget_secs=2, verbose=False, **option).solve(
            geo, nest_sheets.from_size(100, 50)
        )
        assert not result.unplaced and (time.perf_counter() - began < 1.5) is ends_early


@pytest.mark.parametrize(
    "option",
    [
        {},
        {"spacing": 2.0, "sheet_spacing": 5.0},
        {"input_order": "loose"},
        {"input_order": "strict"},
        {"mirror": True},
        {"layout_search": True, "time_budget_secs": 4},
    ],
)
def test_constructive_sheets_of_different_shapes(straight_parts, mixed_stock, option):
    result = opennest_constructive(**{**CONSTRUCTIVE, **option}).solve(straight_parts, mixed_stock)
    assert len(result.placed) == len(result.placements) == 34
    assert [p["part_index"] for p in result.placements] == [
        i for i, part in enumerate(straight_parts.parts) for _ in range(part["copies"])
    ]
    assert {0, 1, 2} <= {p["sheet_id"] for p in result.placed}  # filled in their order

    if option.get("input_order") == "strict":
        sheet_ids = [p["sheet_id"] for p in result.placements]
        assert sheet_ids == sorted(sheet_ids)

    check(result, mixed_stock, option.get("spacing", 0.0), option.get("sheet_spacing"))


def test_constructive_different_sheets_keep_angles_and_limits(straight_parts, mixed_stock):
    straight_parts.parts[1]["rotations"] = 2
    result = opennest_constructive(angles=[0, 30], **CONSTRUCTIVE).solve(
        straight_parts, mixed_stock
    )
    assert len({p["sheet_id"] for p in result.placed}) > 2
    assert {round(a) % 360 for i in (0, 2, 3) for a in turned_by(result, i)} <= {0, 30}
    assert all(is_step(a, 2) for a in turned_by(result, 1))
    check(result, mixed_stock)


def test_constructive_max_sheets_of_different_shapes(straight_parts, mixed_stock):
    result = opennest_constructive(max_sheets=2, **CONSTRUCTIVE).solve(straight_parts, mixed_stock)
    assert {p["sheet_id"] for p in result.placed} == {0, 1}
    assert len(result.placements) == 34
    check(result, mixed_stock)


def test_constructive_snapshots_on_different_sheets(straight_parts, mixed_stock):
    handle = opennest_constructive(time_budget_secs=3, restarts=1000000, verbose=False).start(
        straight_parts, mixed_stock
    )
    seen = []

    while handle.is_running():
        layout = handle.snapshot()
        assert len(layout.placements) == 34
        check(layout, mixed_stock)
        seen.append(len(layout.placed))

    # parts of finished sheets stay in the picture while the next one is filled
    assert 0 not in seen[seen.index(max(seen)) :]
    assert len(handle.wait().placed) == 34


def test_constructive_cancel_between_different_sheets(straight_parts, mixed_stock):
    handle = opennest_constructive(time_budget_secs=600, restarts=1000000, verbose=False).start(
        straight_parts, mixed_stock
    )
    time.sleep(0.5)
    handle.cancel()
    began = time.time()
    result = handle.wait()
    assert time.time() - began < 5
    assert 0 < len(result.placed) and len(result.placements) == 34
    check(result, mixed_stock)


def test_constructive_angles_and_mirror(stock):
    geo = nest_geo()
    geo.add_part(ring(*L_SHAPE, at=(70, 30)), copies=8)
    geo.add_part(ring(*TRIANGLE), copies=4)
    options = {"time_budget_secs": 0, "restarts": 2, "spacing": 1.0, "verbose": False}
    result = opennest_constructive(angles=[10, 190], **options).solve(geo, stock)
    assert {round(a) for i in (0, 1) for a in turned_by(result, i)} <= {10, 190}
    assert not any(p.get("mirrored") for p in result.placements)
    check(result, stock, 1.0)
    result = opennest_constructive(rotations=1, mirror=True, **options).solve(geo, stock)
    assert {round(a) for i in (0, 1) for a in turned_by(result, i)} == {0}
    assert any(p.get("mirrored") for p in result.placed)
    check(result, stock, 1.0)


@pytest.mark.parametrize(
    "option",
    [
        {"layout_search": True, "time_budget_secs": 5},
        {"strip": "x"},
        {"strip": "y"},
        {"align_rotations": True},
        {"workers": 2},
    ],
)
def test_constructive_switches(parts, stock, option):
    result = opennest_constructive(
        **{"time_budget_secs": 0, "restarts": 1, "spacing": 1.0, "verbose": False, **option}
    ).solve(parts, stock)
    assert len(result.placed) >= 15
    check(result, stock, 1.0)


def test_round_parts():
    """Outlines and holes with many points: the engine does not try every pair of points."""

    def circle(radius, points=1000):
        return ring(
            *[
                (
                    radius * math.cos(2 * math.pi * i / points),
                    radius * math.sin(2 * math.pi * i / points),
                )
                for i in range(points)
            ]
        )

    geo = nest_geo()
    geo.add_part(circle(120), holes=[circle(82)], copies=3)  # rings
    geo.add_part(rect(200, 160), holes=[circle(60).translated([100, 80, 0])], copies=2)  # frames
    geo.add_part(circle(38), copies=12)
    sheets = nest_sheets()

    for x in (0, 1000):
        sheets.add_sheet(
            ring(
                (0, 0),
                (900, 0),
                (900, 420),
                (520, 420),
                (450, 300),
                (380, 420),
                (0, 420),
                at=(x, 0),
            )
        )

    start = time.monotonic()
    result = opennest(generations=2, rotations=8, seed=7, verbose=False).solve(geo, sheets)
    assert time.monotonic() - start < 30
    assert len(result.placed) == 17
    check(result, sheets)
    parts = [
        (part["part_index"], polygon(part["outline"]))
        for group in result.placed_polylines()
        for part in group["parts"]
    ]
    assert any(disc.within(outer) for i, disc in parts if i == 2 for k, outer in parts if k < 2), (
        "no disc in a hole"
    )


def test_use_holes_off_keeps_holes_free():
    """The disc fits into the hole of the frame; `use_holes=False` puts it beside the frame."""

    for use_holes in (True, False):
        geo = nest_geo()
        geo.add_part(rect(100, 100), holes=[rect(70, 70, 15, 15)])
        geo.add_part(rect(40, 40))
        sheets = nest_sheets()
        sheets.add_sheet(rect(400, 110))
        result = opennest(spacing=2, seed=1, generations=3, use_holes=use_holes).solve(geo, sheets)
        frame, small = sorted(
            (polygon(p["outline"]) for g in result.placed_polylines() for p in g["parts"]),
            key=lambda x: -x.area,
        )
        assert small.within(frame) == use_holes


@pytest.mark.parametrize("solver", solvers())
def test_parts_go_into_the_holes_of_others(solver):
    """Four frames fill the sheet; the sixteen squares have no room but in their holes."""
    geo = nest_geo()
    geo.add_part(
        rect(220, 220), holes=[rect(100, 100, x, y) for x in (5, 115) for y in (5, 115)], copies=4
    )
    geo.add_part(rect(90, 90), copies=16)
    sheets = nest_sheets.from_size(460, 460, count=2)
    result = solver().solve(geo, sheets)
    assert len(result.placed) == 20 and result.n_sheets == 1
    check(result, sheets)


@pytest.mark.parametrize("exact_fit", [False, True])
def test_constructive_keeps_holes_empty_when_asked(exact_fit):
    geo = nest_geo()
    geo.add_part(rect(100, 100), holes=[rect(70, 70, 15, 15)])
    geo.add_part(rect(30, 20), copies=5)

    for use_holes in (True, False):
        result = opennest_constructive(
            use_holes=use_holes, exact_fit=exact_fit, **CONSTRUCTIVE
        ).solve(geo, nest_sheets.from_size(110, 110, count=2))
        assert len(result.placed) == 6
        assert result.n_sheets == (1 if use_holes else 2)


def shared_length(result):
    """Length of the edges that placed parts have in common."""
    cut = cut_lines(result, tolerance=0.02)

    return cut.length_before - cut.length_after


@pytest.fixture
def straight_parts():
    """Parts with straight edges on several sheets."""
    geo = nest_geo()
    geo.add_part(ring((0, 0), (60, 0), (0, 40)), copies=14)  # right triangles
    geo.add_part(ring(*L_SHAPE), copies=8)
    geo.add_part(ring((0, 0), (50, 0), (40, 20), (10, 20), at=(900, 40)), copies=6)
    geo.add_part(rect(30, 18), copies=6)

    return geo


@pytest.mark.parametrize(
    "shape",
    [rect(100, 50), ring((0, 0), (100, 0), (100, 20), (30, 20), (30, 50), (0, 50))],
    ids=["rectangle", "L"],
)
@pytest.mark.parametrize("options", [{}, {"mode": 0}, {"smart_rotations": True}])
def test_one_rotation_is_never_turned(shape, options):
    """Also when a quarter turn is the only way onto the sheet. Two steps are half turns; four have the quarter turn."""
    geo, sheets = nest_geo(), nest_sheets.from_size(60, 120, count=1)
    geo.add_part(shape)
    assert (
        not opennest(rotations=1, generations=2, verbose=False, **options).solve(geo, sheets).placed
    )
    assert opennest(rotations=4, generations=2, verbose=False, **options).solve(geo, sheets).placed
    geo.parts[0]["rotations"] = 2  # the limit of a part is strict
    assert (
        not opennest(rotations=4, generations=2, verbose=False, **options).solve(geo, sheets).placed
    )


@pytest.mark.parametrize("solver", solvers())
@pytest.mark.parametrize("unit", [1, 0.001])
@pytest.mark.parametrize("spacing, edge", [(0, None), (2, None), (2, 5), (4, 0), (6, 0), (0, 3)])
def test_tidy(solver, straight_parts, spacing, edge, unit):
    geo, sheets = nest_geo(), nest_sheets()

    for part in straight_parts.parts:
        geo.add_part(part["outline"].scaled(unit), copies=part["copies"])

    for x in (0, 250, 500, 750, 1000):
        sheets.add_sheet(
            rect(160, 120, x, 30).scaled(unit), holes=[rect(20, 14, x + 60, 90).scaled(unit)]
        )

    edge = edge if edge is None else edge * unit
    # without exact_fit: its time limit can end one of the two solves earlier
    tidy, plain = (
        solver(spacing=spacing * unit, sheet_spacing=edge, tidy=on, exact_fit=False).solve(
            geo, sheets
        )
        for on in (True, False)
    )

    for result in (tidy, plain):
        check(result, sheets, spacing * unit, edge, tolerance=2e-3 * unit)

    assert len(tidy.placed) >= len(plain.placed)
    assert tidy.n_sheets <= plain.n_sheets
    assert tidy.placements != plain.placements


@pytest.mark.parametrize("solver", solvers()[1:])
def test_tidy_parts_share_more_edges(solver, straight_parts):
    sheets = nest_sheets.from_size(160, 120, count=5)
    tidy, plain = (
        solver(tidy=on, exact_fit=False).solve(straight_parts, sheets) for on in (True, False)
    )
    assert shared_length(tidy) > shared_length(plain)
    assert len(tidy.placed) == len(plain.placed) and tidy.n_sheets <= plain.n_sheets


def quick(solver, **options):
    """A short search that leaves free places."""
    work = {
        opennest: {"generations": 1},
        opennest_collision: {"iterations": 30},
        opennest_constructive: {"time_budget_secs": 0, "restarts": 1, "layout_search": False},
    }

    return solver(**{"spacing": 1.0, "exact_fit": False, "verbose": False} | work[solver] | options)


def filled(solver, geo, sheets, **options):
    """Sheet of every copy without and with the finish. The layout with it is checked."""
    plain, tidy = (quick(solver, tidy=on, **options).solve(geo, sheets) for on in (False, True))
    check(tidy, sheets, options.get("spacing", 1.0))

    return [[p["sheet_id"] for p in result.placements] for result in (plain, tidy)]


FREE_PLACES = [
    (opennest, {}),
    (opennest_collision, {}),
    (opennest_constructive, {}),
    (opennest_constructive, {"input_order": "loose"}),
]


@pytest.mark.parametrize("solver, options", FREE_PLACES)
def test_parts_left_out_fill_free_places(solver, options, straight_parts):
    plain, tidy = filled(
        solver, straight_parts, nest_sheets.from_size(170, 115, count=2), spacing=0, **options
    )
    assert tidy.count(-1) < plain.count(-1)


@pytest.mark.parametrize("solver, options", FREE_PLACES[1:])
def test_parts_of_the_last_sheet_fill_free_places(solver, options, straight_parts):
    plain, tidy = filled(
        solver, straight_parts, nest_sheets.from_size(170, 115, count=5), spacing=0, **options
    )
    assert max(plain) == 2 and tidy.count(2) < plain.count(2)

    if options:  # the order is loose
        assert all(after <= before for before, after in zip(plain, tidy))


@pytest.mark.parametrize("count", [2, 5])
@pytest.mark.parametrize("options", [{"input_order": "strict"}, {"strip": "x"}])
def test_free_places_stay_with_a_strict_order_and_strip(options, straight_parts, count):
    plain, tidy = filled(
        opennest_constructive,
        straight_parts,
        nest_sheets.from_size(160, 120, count=count),
        **options,
    )
    assert tidy == plain


def test_one_sheet_to_fill_stays_one_sheet(straight_parts):
    plain, tidy = filled(
        opennest_collision,
        straight_parts,
        nest_sheets.from_size(160, 120, count=5),
        fit_mode=1,
        seed=2,
    )
    assert set(tidy) == set(plain) == {-1, 0} and tidy.count(-1) < plain.count(-1)


@pytest.mark.parametrize("solver", solvers())
def test_free_places_keep_max_sheets(solver, straight_parts):
    result = solver(max_sheets=2, spacing=1.0).solve(
        straight_parts, nest_sheets.from_size(160, 120, count=5)
    )
    assert {p["sheet_id"] for p in result.placements} == {-1, 0, 1}


@pytest.mark.parametrize("solver", solvers())
@pytest.mark.parametrize("limit", [1, 2, 4, 6])
def test_tidy_keeps_rotation_limits(solver, straight_parts, limit):
    for part in straight_parts.parts:
        part["rotations"] = limit

    sheets = nest_sheets.from_size(160, 120, count=5)
    result = solver(spacing=1.0).solve(straight_parts, sheets)
    assert all(is_step(math.degrees(p["angle"]), limit) for p in result.placed)
    check(result, sheets, 1.0)


@pytest.mark.parametrize("angles", [[10, 190], [0, 30], [5, 95, 185, 275]])
@pytest.mark.parametrize("mirror", [False, True])
@pytest.mark.parametrize(
    "count", [2, 6]
)  # with 2, parts that are left out may get a place at the end
def test_tidy_keeps_given_angles(straight_parts, angles, mirror, count):
    sheets = nest_sheets.from_size(160, 120, count=count)
    result = opennest_constructive(
        angles=angles, mirror=mirror, time_budget_secs=0, restarts=1, verbose=False
    ).solve(straight_parts, sheets)
    assert {round(math.degrees(p["angle"]), 4) % 360 for p in result.placed} <= set(angles)
    check(result, sheets)


@pytest.mark.parametrize("order", ["loose", "strict"])
def test_input_order_is_not_tidied(straight_parts, order):
    sheets = nest_sheets.from_size(160, 120, count=5)
    tidy, plain = (
        opennest(input_order=order, generations=2, tidy=on, verbose=False).solve(
            straight_parts, sheets
        )
        for on in (True, False)
    )
    assert tidy.placements == plain.placements


def test_tidy_keeps_holes_empty_when_asked():
    geo = nest_geo()
    geo.add_part(rect(100, 100), holes=[rect(70, 70, 15, 15)])
    geo.add_part(rect(30, 20), copies=5)
    result = opennest_collision(iterations=600, part_holes_mode=0, verbose=False).solve(
        geo, nest_sheets.from_size(400, 110)
    )
    frame, *others = sorted(
        (polygon(p["outline"]) for p in result.placed_polylines()[0]["parts"]),
        key=lambda shape: -shape.area,
    )
    assert not any(other.within(frame) for other in others)


SOLVERS = [opennest, opennest_collision, opennest_constructive]


@pytest.mark.parametrize("solver", solvers())
def test_layout_does_not_disappear_while_it_is_tidied(solver, straight_parts):
    handle = solver(spacing=1.0).start(straight_parts, nest_sheets.from_size(160, 120, count=5))
    seen = []

    while handle.is_running():
        seen.append(len(handle.snapshot().placed))
        time.sleep(0.001)

    seen = (
        seen[seen.index(0) :] if 0 in seen else seen
    )  # a moment earlier it may be the layout of the solve before
    first = next((i for i, placed in enumerate(seen) if placed), len(seen))
    assert 0 not in seen[first:]
    assert handle.wait().placed


@pytest.mark.parametrize("solver", SOLVERS)
def test_layout_does_not_disappear_when_the_engine_ends(solver):
    geo = nest_geo()
    geo.add_part(rect(30, 20), copies=12)
    settings = {
        opennest: {"generations": 2},
        opennest_collision: {"iterations": 60},
        opennest_constructive: {"time_budget_secs": 1},
    }[solver]

    for _ in range(60):
        handle = solver(verbose=False, **settings).start(
            geo, nest_sheets.from_size(100, 100, count=2)
        )
        shown = False

        while handle.is_running():  # no pause: the moment is short
            placed = any(sheet >= 0 for sheet in handle._job.layout()[1])
            assert placed or not shown
            shown = placed

        assert handle.wait().placed


# ---- parts that fill a sheet exactly -------------------------------------------------------------------


def rounded(w, h, r=20, points=8):
    corners = [(w - r, r, -90), (w - r, h - r, 0), (r, h - r, 90), (r, r, 180)]
    steps = [90 * i / points for i in range(points + 1)]

    return ring(
        *[
            (x + r * math.cos(math.radians(a + s)), y + r * math.sin(math.radians(a + s)))
            for x, y, a in corners
            for s in steps
        ]
    )


def quarter_turns(solver):
    return {"rotations": 4} if solver is opennest else {}


@pytest.mark.parametrize("solver", [opennest_collision, opennest_constructive])
@pytest.mark.parametrize("spacing", [0, 4])
def test_exact_fit(solver, spacing):
    # four parts in two rows and columns: nothing is left of the sheet but the spacing between them
    geo = nest_geo()
    geo.add_part(rounded(300, 200), copies=4)
    sheets = nest_sheets.from_size(600 + spacing, 400 + spacing, count=2)
    result = solver(spacing=spacing, sheet_spacing=0, time_budget_secs=3, verbose=False).solve(
        geo, sheets
    )
    assert [p["sheet_id"] for p in result.placements] == [0, 0, 0, 0]
    check(result, sheets, spacing, 0)


@pytest.mark.parametrize("solver", SOLVERS)
def test_exact_fit_on_offset_sheet(solver):
    geo = nest_geo()
    geo.add_part(rounded(300, 200).translated([5000, -900, 0]), copies=4)
    sheets = nest_sheets()
    sheets.add_sheet(rect(600, 400, 1200, 70))
    result = solver(time_budget_secs=3, verbose=False, **quarter_turns(solver)).solve(geo, sheets)
    assert len(result.placed) == 4
    check(result, sheets)


@pytest.mark.parametrize("solver", [opennest_collision, opennest_constructive])
@pytest.mark.parametrize("limit", [1, 2])
def test_exact_fit_keeps_rotation_limits(solver, limit):
    # only upright would they fill the sheet
    geo = nest_geo()
    geo.add_part(rounded(300, 200), copies=4, rotations=limit)
    result = solver(time_budget_secs=2, verbose=False).solve(
        geo, nest_sheets.from_size(400, 600, count=4)
    )
    assert all(is_step(math.degrees(p["angle"]), limit) for p in result.placed)
    assert result.n_sheets == 2


@pytest.mark.parametrize("angles", [[10, 190], [0, 180], [0, 30]])
def test_exact_fit_keeps_given_angles(angles):
    geo = nest_geo()
    geo.add_part(rounded(300, 200), copies=6)
    result = opennest_constructive(angles=angles, time_budget_secs=2, verbose=False).solve(
        geo, nest_sheets.from_size(600, 400)
    )
    assert {round(math.degrees(p["angle"]), 4) % 360 for p in result.placed} <= set(angles)


@pytest.mark.parametrize("solver", [opennest_collision, opennest_constructive])
def test_exact_fit_uses_no_more_sheets_than_allowed(solver):
    geo = nest_geo()
    geo.add_part(rounded(300, 200), copies=9)
    result = solver(max_sheets=1, time_budget_secs=2, verbose=False).solve(
        geo, nest_sheets.from_size(600, 400, count=3)
    )
    assert len(result.placed) == 4 and result.n_sheets == 1


def test_exact_fit_keeps_the_order():
    geo = nest_geo()

    for width in (300, 600, 300, 300):
        geo.add_part(rounded(width, 400))

    sheets = nest_sheets.from_size(600, 400, count=5)
    result = opennest_constructive(input_order="strict", time_budget_secs=2, verbose=False).solve(
        geo, sheets
    )
    assert [p["sheet_id"] for p in result.placements] == [0, 1, 2, 2]
    check(result, sheets)


@pytest.mark.parametrize("solver", [opennest_collision, opennest_constructive])
def test_cancel_ends_the_exact_fit(solver):
    # far more parts than fit, so the second search always follows; it would take 3 seconds
    geo = nest_geo()

    for i in range(30):
        geo.add_part(blob(i, 20 + i), copies=6)

    handle = solver(time_budget_secs=30, verbose=False).start(geo, nest_sheets.from_size(400, 300))
    time.sleep(2)
    handle.cancel()
    began = time.time()
    handle.wait()
    assert time.time() - began < 2


@pytest.mark.parametrize("exact_fit", [False, True])
def test_collision_without_rotations(straight_parts, exact_fit):
    solver = opennest_collision(num_rotations=1, iterations=600, exact_fit=exact_fit, verbose=False)
    sheets = nest_sheets.from_size(160, 120, count=8)
    result = solver.solve(straight_parts, sheets)
    assert result.placed and all(is_step(math.degrees(p["angle"]), 1) for p in result.placed)
    check(result, sheets)


@pytest.mark.parametrize("solver", [opennest_collision, opennest_constructive])
def test_exact_fit_saves_one_of_many_sheets(solver):
    geo = nest_geo()
    geo.add_part(rounded(300, 200), copies=12)
    sheets = nest_sheets.from_size(600, 400, count=6)
    result = solver(time_budget_secs=3, verbose=False).solve(geo, sheets)
    plain = solver(time_budget_secs=3, exact_fit=False, verbose=False).solve(geo, sheets)
    assert len(result.placed) == len(plain.placed) == 12
    assert result.n_sheets == 3 < plain.n_sheets
    check(result, sheets)


def test_snapshot_is_not_the_one_of_the_solve_before(parts, stock):
    before = opennest(generations=2, verbose=False).solve(parts, stock)
    assert len(before.placed) == 16
    geo = nest_geo()

    for i in range(16):
        geo.add_part(blob(i, 400))  # no part fits

    for _ in range(5):
        handle = opennest(generations=2, verbose=False).start(geo, stock)

        while handle.is_running():
            assert not handle.snapshot().placed

        assert not handle.wait().placed


def test_snapshot_of_collision_keeps_earlier_sheets(straight_parts):
    handle = opennest_collision(iterations=4000, verbose=False).start(
        straight_parts, nest_sheets.from_size(160, 120, count=8)
    )
    last = 0

    while handle.is_running():
        used = {p["sheet_id"] for p in handle.snapshot().placed}
        assert not used or 0 in used
        last = max(last, *used, 0)
        time.sleep(0.02)

    assert last >= 2


# ---- opennest_collision: sheets that are nearly full, and errors on its threads ---------------------------


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_collision_nearly_full_sheet(seed):
    # 14 parts with 80 % of the area of one sheet
    rnd = random.Random(seed)
    geo = nest_geo()

    for _ in range(14):
        a, b, c, d = (rnd.uniform(0, 0.35) for _ in range(4))
        w, h = rnd.uniform(60, 140), rnd.uniform(50, 110)
        geo.add_part(ring((a * w, 0), (w, b * h), (w - c * w, h), (0, h - d * h)))

    area = sum(polygon(part["outline"]).area for part in geo.parts)
    side = math.sqrt(area / 0.8)
    sheets = nest_sheets.from_size(side, side, count=3)
    result = opennest_collision(iterations=6000, verbose=False).solve(geo, sheets)
    assert len(result.placed) == 14 and result.n_sheets == 1
    check(result, sheets)


def test_collision_part_without_room_does_not_end_python():
    # the bar is smaller than the sheet, but has no room between the holes; group & fill tests this
    # on its own threads. Protects the behaviour: older engines pass it too
    geo = nest_geo()
    geo.add_part(rect(90, 60))
    geo.add_part(rect(30, 20), copies=4)
    sheets = nest_sheets()

    for x in (0, 200):
        sheets.add_sheet(
            rect(100, 100, x), holes=[rect(10, 10, x + 25, 45), rect(10, 10, x + 65, 45)]
        )

    result = opennest_collision(
        iterations=600, num_rotations=4, fit_mode=3, n_threads=2, verbose=False
    ).solve(geo, sheets)
    assert [p["part_index"] for p in result.placed] == [1, 1, 1, 1]
    check(result, sheets)


def test_viewer_takes_parts_laid_flat_from_3d():
    from compas.scene import Scene

    from compas_nest.viewer import add_result

    corners = [[0, 0, 0], [900, 100, 0], [1000, 700, 1e-7], [300, 900, 0], [0, 0, 0]]
    hole = [[300, 300, 0], [500, 300, 1e-7], [500, 500, 0], [300, 500, -1e-7], [300, 300, 0]]
    parts = nest_geo()
    parts.add_part(Polyline(corners), holes=[Polyline(hole)])
    sheets = nest_sheets.from_size(1200, 1200)
    result = opennest(generations=2).solve(parts, sheets)
    add_result(Scene(), result, sheets)


def test_collision_places_what_fits_on_curved_sheets():
    def blob(size, waves):
        angles = [2 * math.pi * i / 150 for i in range(150)]
        return ring(
            *[
                (
                    size * (1 + 0.2 * math.sin(waves * a)) * math.cos(a),
                    size * (1 + 0.2 * math.sin(waves * a)) * math.sin(a),
                )
                for a in angles
            ]
        )

    parts = nest_geo()
    parts.add_part(ring((0, 0), (600, 0), (540, 500), (60, 450)), copies=40)
    sheets = nest_sheets()
    sheets.add_sheet(blob(1500, 3))
    sheets.add_sheet(blob(1200, 4))
    result = opennest_collision(spacing=8, seed=1, iterations=100, verbose=False).solve(
        parts, sheets
    )
    assert 0 < len(result.placed) < 40
    assert result.overlaps == 0


@pytest.mark.parametrize("solver", solvers())
def test_as_many_sheets_as_needed(solver):
    """Without a number every part finds a place; the copies lie to the right, none on another sheet. A number is a limit."""
    geo = nest_geo()
    geo.add_part(rect(60, 40), copies=9)
    geo.add_part(ring(*TRIANGLE), copies=5)
    stock = nest_sheets()
    stock.add_sheet(rect(70, 60, 200, 10), count=1)
    stock.add_sheet(rect(100, 90, 0, 5), count=None)
    stock.add_sheet(rect(120, 80, 0, 5), holes=[rect(10, 10, 100, 20)], count=0)
    result = solver(spacing=2.0).solve(geo, stock)
    used = [polygon(s["outline"], s.get("holes", [])) for s in result.sheets.sheets]
    assert (
        not result.unplaced
        and len(stock.sheets) == 3
        and stock.as_needed
        and not result.sheets.as_needed
    )
    assert (
        len(used)
        == 1 + max(p["sheet_id"] for p in result.placements)
        == len(result.sheet_origins)
        > 3
    )
    assert used[0].equals(polygon(rect(70, 60, 200, 10))) and used[1].equals(
        polygon(rect(100, 90, 0, 5))
    )
    assert all(
        a.intersection(b, grid_size=1e-7).area == 0 for i, a in enumerate(used) for b in used[:i]
    )

    for sheet in result.placed_polylines():
        for part in sheet["parts"]:
            assert (
                polygon(part["outline"])
                .difference(used[sheet["sheet_id"]].buffer(-2.0 + 1e-2))
                .area
                < 1e-6
            )

    copy = json_loads(json_dumps(result))
    assert copy.sheets.sheets[-1]["outline"] == result.sheets.sheets[-1]["outline"]
    limited = solver().solve(geo, nest_sheets.from_size(100, 90, count=2))
    assert len(limited.unplaced) > 0 and len(limited.sheets.sheets) == 2
    side_by_side = solver().solve(geo, nest_sheets.from_size(100, 90, gap=7))
    assert not side_by_side.unplaced and [
        o[0] for o in side_by_side.sheet_origins[:3]
    ] == pytest.approx([0, 107, 214])


@pytest.mark.parametrize("solver", solvers())
def test_large_distances_are_kept_exactly(solver):
    """Arcs of an offset are chords: with a coarse tolerance parts come up to 0.2 % too close, here 0.1 units. Round and sharp parts, large distances."""
    geo = nest_geo()
    circle = [
        [40 * math.cos(math.radians(3 * k)), 40 * math.sin(math.radians(3 * k)), 0]
        for k in range(120)
    ]
    geo.add_part(Polyline(circle + circle[:1]), copies=6)
    geo.add_part(ring((0, 0), (90, 12), (24, 78)), copies=6)
    sheets = nest_sheets()
    sheets.add_sheet(rect(700, 600), holes=[rect(40, 40, 330, 280)], count=None)

    for spacing, edge in ((50.0, 50.0), (20.0, 50.0), (50.0, 20.0)):
        result = solver(spacing=spacing, sheet_spacing=edge).solve(geo, sheets)
        assert not result.unplaced

        for group in result.placed_polylines():
            free = polygon(
                result.sheets.sheets[group["sheet_id"]]["outline"],
                result.sheets.sheets[group["sheet_id"]]["holes"],
            )
            shapes = [polygon(part["outline"]) for part in group["parts"]]

            for i, shape in enumerate(shapes):
                assert free.covers(shape) and shape.distance(free.boundary) >= edge - 0.01
                assert all(shape.distance(other) >= spacing - 0.01 for other in shapes[:i])


def test_round_ring_smaller_than_the_offset_vanishes():
    for radius in (3, 7.5, 9.9):
        points = [
            [radius * math.cos(math.radians(5 * k)), radius * math.sin(math.radians(5 * k)), 0]
            for k in range(72)
        ]
        assert offset_polyline(Polyline(points + points[:1]), -10) is None


@pytest.mark.parametrize("solver", solvers())
def test_sheets_that_are_too_small_are_left_out(solver):
    """The others keep their numbers, a warning names those that are left out, and only without any other sheet it is an error."""
    geo = nest_geo()
    geo.add_part(rect(60, 40), copies=6)
    line = Polyline([[340, 10, 0], [345, 10, 0], [350, 10, 0], [340, 10, 0]])
    stock = nest_sheets()
    stock.add_sheet(rect(15, 15, -50))
    stock.add_sheet(rect(100, 90))
    stock.add_sheet(rect(100, 90, 300), holes=[line])
    stock.add_sheet(rect(100, 90, 600))

    with pytest.warns(UserWarning, match="edge") as told:
        result = solver(spacing=2.0, sheet_spacing=9.0).solve(geo, stock)

    assert [str(w.message).split(":")[0] for w in told] == ["sheet 0 not used", "sheet 2 not used"]
    assert {w.filename for w in told} == {__file__}
    assert {p["sheet_id"] for p in result.placements} == {1, 3, -1} and result.n_sheets == 2
    assert len(result.sheets.sheets) == len(result.sheet_origins) == 4
    good = nest_sheets([stock.sheets[1], stock.sheets[3]])
    alone = solver(spacing=2.0, sheet_spacing=9.0).solve(geo, good)
    assert [
        p | {"sheet_id": {0: 1, 1: 3, -1: -1}[p["sheet_id"]]} for p in alone.placements
    ] == result.placements

    stock.sheets[1]["count"] = stock.sheets[0]["count"] = 0

    with pytest.warns(UserWarning, match="sheet 0 not used"):
        result = solver(spacing=2.0, sheet_spacing=9.0).solve(geo, stock)

    assert not result.unplaced and {p["sheet_id"] for p in result.placements}.isdisjoint({0, 2})
    assert (
        len(result.sheets.sheets) == 1 + max(p["sheet_id"] for p in result.placements)
        and not result.sheets.as_needed
    )
    check(result, result.sheets, 2.0, 9.0)
    stock.sheets[1].pop("count")

    with pytest.warns(UserWarning, match="sheet 0 not used"):
        assert not solver(spacing=2.0, sheet_spacing=9.0).solve(geo, stock).sheets.as_needed

    with pytest.raises(ValueError, match="no sheet can be used"):
        solver(sheet_spacing=9.0).solve(geo, nest_sheets([stock.sheets[0], stock.sheets[2]]))


@pytest.mark.parametrize("solver", solvers())
def test_angles_of_parts_with_a_limit_are_exact(solver):
    """The engines count angles in single precision, which is some 1e-5 degrees."""
    geo = nest_geo()

    for limit in (3, 7, 12, 1):
        geo.add_part(
            ring((10, 5), (70 + limit, 8), (60, 40), (25, 30 + limit)), copies=4, rotations=limit
        )

    result = solver().solve(geo, nest_sheets.from_size(200, 150))
    assert not result.unplaced
    check(result, result.sheets)

    for p in result.placements:
        steps = p["angle"] * geo.parts[p["part_index"]]["rotations"] / math.tau
        assert abs(steps - round(steps)) < 1e-13


@pytest.mark.parametrize(
    "solver, option, steps",
    [
        (opennest, {"rotations": 7, "generations": 3}, 7),
        (opennest_collision, {"num_rotations": 1, "iterations": 300}, 1),
    ],
)
def test_angles_of_a_general_limit_are_exact(solver, option, steps, straight_parts, stock):
    result = solver(verbose=False, **option).solve(straight_parts, stock)
    assert result.placed

    for p in result.placed:
        turns = p["angle"] * steps / math.tau
        assert abs(turns - round(turns)) < 1e-13


@pytest.mark.parametrize(
    "option, same",
    [
        ({}, True),
        ({"input_order": "loose"}, True),
        ({"input_order": "strict"}, True),
        ({"placement_type": 0}, False),
    ],
)
def test_extended_search_as_in_the_other_interfaces(option, same, straight_parts, stock):
    """Always on with the gravity placement, and without effect with a strict order: there the option changes nothing."""
    layouts = [
        [
            opennest(generations=4, seed=seed, verbose=False, extended_search=on, **option)
            .solve(straight_parts, stock)
            .placements
            for seed in (1, 2, 3)
        ]
        for on in (False, True)
    ]
    assert (layouts[0] == layouts[1]) == same


# ---- few parts on a sheet --------------------------------------------------------------------------------


def quarters(count, seed=1):
    """Four convex parts of every full sheet of 600 x 400, each at another angle."""
    rng = random.Random(seed)

    for _ in range(count):
        a, b, c, d = (rng.uniform(0.3, 0.7) for _ in range(4))
        x, y = 300 * (a + c), 200 * (b + d)

        for corners in (
            [(0, 0), (600 * a, 0), (x, y), (0, 400 * d)],
            [(600 * a, 0), (600, 0), (600, 400 * b), (x, y)],
            [(x, y), (600, 400 * b), (600, 400), (600 * c, 400)],
            [(0, 400 * d), (x, y), (600 * c, 400), (0, 400)],
        ):
            t = rng.uniform(0, 2 * math.pi)
            yield ring(
                *[
                    (
                        0.998 * (u * math.cos(t) - v * math.sin(t)),
                        0.998 * (u * math.sin(t) + v * math.cos(t)),
                    )
                    for u, v in corners
                ]
            )


@pytest.mark.parametrize("solver", SOLVERS)
def test_fewer_sheets(solver):
    options = {
        opennest: {"rotations": 0, "generations": 3},
        opennest_collision: {"iterations": 600},
        opennest_constructive: {"rotations": 0, "time_budget_secs": 0},
    }[solver]
    sheets, layouts = nest_sheets.from_size(600, 400, count=8), []

    for search in (False, True, True):
        geo = nest_geo()

        for part in quarters(3):
            geo.add_part(part)

        layouts.append(solver(verbose=False, fewer_sheets=search, **options).solve(geo, sheets))
        check(layouts[-1], sheets, 0.0)

    assert not layouts[1].unplaced
    assert layouts[1].n_sheets < layouts[0].n_sheets
    assert layouts[1].placements == layouts[2].placements


def test_a_given_time_holds_for_the_search_too():
    geo = nest_geo()

    for part in quarters(4):
        geo.add_part(part)

    started = time.monotonic()
    result = opennest_constructive(4, rotations=0, fewer_sheets=True, verbose=False).solve(
        geo, nest_sheets.from_size(600, 400, count=12)
    )
    assert not result.unplaced
    assert time.monotonic() - started < 10

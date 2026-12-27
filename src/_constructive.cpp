// nanobind binding of the part-by-part solver: on_core::NestJob with the engine of
// nest_constructive.h.
//
// run() releases the GIL, so that other Python threads can call placed(), layout() and cancel().
#include "job.hpp"

using namespace nb::literals;

// angles: allowed angles of parts without their own limit in degrees, empty = engine.rotations
// equal steps. strip: 0 off, 1 in x, 2 in y. time_is_limit: engine.time_limit holds for the search
// of fewer_sheets too
static solve::Layout run(
    solve::Job& job,
    const NcParams& engine,
    int max_sheets,
    const std::vector<double>& angles,
    bool align,
    int strip,
    int order,
    bool mirror,
    bool use_holes,
    bool exact_fit,
    bool tidy,
    bool fewer_sheets,
    bool time_is_limit
) {
    on_nest_options o = job.options(ON_SOLVER_CONSTRUCTIVE);
    NcParams own = engine;

    if (own.rotations <= 0)
        own.rotations = 8; // 0: the solver chooses, and the search of fewer_sheets takes any angle

    o.rotations = std::max(0, engine.rotations);
    o.edge_angles = align;
    o.angle_count = static_cast<int>(angles.size());
    o.angles = rings::ptr(angles);
    o.strip = strip;
    o.order = order;
    o.mirror = mirror;
    o.seed = engine.seed;
    o.use_holes = use_holes;
    o.max_sheets = max_sheets;
    o.exact_fit = exact_fit;
    o.tidy = tidy;
    o.fewer_sheets = fewer_sheets;

    if (time_is_limit)
        o.seconds = engine.time_limit;
    else
        o.seconds = 0.0;

    if (engine.time_limit > 0)
        o.restarts = 0;
    else
        o.restarts = std::max(1, engine.restarts);

    job.nest.engine_own = {};
    job.nest.engine_own.constructive = &own;

    return job.run(o);
}

NB_MODULE(_constructive, m) {
    m.doc() = "Part-by-part engine (nc_solve).";

    on_core::set_engines(solve::engines());

    nb::class_<NcParams>(m, "NcParams")
        .def(nb::init<>())
        .def_rw("beam_width", &NcParams::beam_width)
        .def_rw("branch_parts", &NcParams::branch_parts)
        .def_rw("position_limit", &NcParams::position_limit)
        .def_rw("restarts", &NcParams::restarts)
        .def_rw("workers", &NcParams::workers)
        .def_rw("seed", &NcParams::seed)
        .def_rw("rotations", &NcParams::rotations)
        .def_rw("flags", &NcParams::flags)
        .def_rw("time_limit", &NcParams::time_limit);

    solve::bind(m)
        .def(
            "run",
            &run,
            "params"_a,
            "max_sheets"_a,
            "angles"_a,
            "align"_a,
            "strip"_a,
            "order"_a,
            "mirror"_a,
            "use_holes"_a,
            "exact_fit"_a,
            "tidy"_a,
            "fewer_sheets"_a,
            "time_is_limit"_a,
            nb::call_guard<nb::gil_scoped_release>()
        )
        .def(
            "placed",
            &solve::Job::placed,
            nb::call_guard<nb::gil_scoped_release>(),
            "Copies placed in the best layout of the running solve."
        );
}

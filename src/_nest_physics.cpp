// nanobind binding of the collision solver: on_core::NestJob with the engine of
// nest_physics_capi.h.
//
// run() releases the GIL, so that other Python threads can call progress(), layout() and cancel().
#include "job.hpp"

#include "nest_physics_capi.h"

using namespace nb::literals;

static solve::Layout run(
    solve::Job& job,
    const NpParams& engine,
    int max_sheets,
    bool exact_fit,
    bool tidy,
    bool fewer_sheets
) {
    on_nest_options o = job.options(ON_SOLVER_COLLISION);

    // the engine turns parts to any angle, or not at all
    if (engine.num_rotations == 1)
        o.rotations = 1;
    else
        o.rotations = 0;

    o.seed = engine.seed;
    o.use_holes = engine.part_holes_mode != 0;
    o.fit = engine.fit_mode;
    o.max_sheets = max_sheets;
    o.exact_fit = exact_fit;
    o.tidy = tidy;
    o.fewer_sheets = fewer_sheets;
    o.time_limit = engine.time_budget_secs;
    job.nest.engine_own = {};
    job.nest.engine_own.collision = &engine;

    return job.run(o);
}

NB_MODULE(_nest_physics, m) {
    m.doc() = "Collision engine (np_nest).";

    on_engines engines = solve::engines();
    engines.np_nest = reinterpret_cast<void*>(&np_nest);
    engines.np_cancel = reinterpret_cast<void*>(&np_cancel);
    engines.np_last_quality = reinterpret_cast<void*>(&np_last_quality);
    engines.np_poll_layout = reinterpret_cast<void*>(&np_poll_layout);
    engines.np_progress = reinterpret_cast<void*>(&np_progress);
    on_core::set_engines(engines);

    nb::class_<NpParams>(m, "NpParams")
        .def(nb::init<>())
        .def_rw("num_rotations", &NpParams::num_rotations)
        .def_rw("simplify_tolerance", &NpParams::simplify_tolerance)
        .def_rw("seed", &NpParams::seed)
        .def_rw("time_budget_secs", &NpParams::time_budget_secs)
        .def_rw("iter_budget", &NpParams::iter_budget)
        .def_rw("iter_mode", &NpParams::iter_mode)
        .def_rw("n_starts", &NpParams::n_starts)
        .def_rw("part_holes_mode", &NpParams::part_holes_mode)
        .def_rw("pole_max", &NpParams::pole_max)
        .def_rw("final_compact", &NpParams::final_compact)
        .def_rw("fit_mode", &NpParams::fit_mode)
        .def_rw("n_threads", &NpParams::n_threads);

    solve::bind(m)
        .def(
            "run",
            &run,
            "params"_a,
            "max_sheets"_a,
            "exact_fit"_a,
            "tidy"_a,
            "fewer_sheets"_a,
            nb::call_guard<nb::gil_scoped_release>()
        )
        .def(
            "overlaps",
            [](const solve::Job& job) {
                return job.nest.verdict.overlaps;
            },
            "Pairs of parts that still overlap after run()."
        );

    m.def("progress", &np_progress, "Relaxation rounds completed so far.");
}

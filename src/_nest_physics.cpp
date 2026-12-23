// nanobind binding of the collision engine (external/nest/src/nest_physics_cpp/nest_physics_capi.h).
//
// The engine ignores NpParams.spacing and packs into the bounding box of a sheet. The clearance and the keep-outs
// that cut a sheet to its outline are therefore added here. run() releases the GIL, so that other Python threads
// can call progress(), layout() and cancel().
#include <nanobind/nanobind.h>
#include <nanobind/stl/tuple.h>
#include <nanobind/stl/vector.h>

#include <algorithm>
#include <stdexcept>
#include <vector>

#include "nest_physics_capi.h"
#include "regions.hpp"

namespace nb = nanobind;
using namespace nb::literals;
using regions::ptr;

class CollisionJob
{
public:
    CollisionJob(const std::vector<int> &part_sizes, const std::vector<double> &part_xy, const std::vector<int> &copies,
                 const std::vector<int> &rotations, const std::vector<int> &part_hole_counts,
                 const std::vector<int> &part_hole_sizes, const std::vector<double> &part_hole_xy,
                 const std::vector<int> &sheet_sizes, const std::vector<double> &sheet_xy,
                 const std::vector<int> &sheet_hole_counts, const std::vector<int> &sheet_hole_sizes,
                 const std::vector<double> &sheet_hole_xy, double spacing, double sheet_spacing)
        : job({part_sizes, part_xy, part_hole_counts, part_hole_sizes, part_hole_xy}, copies, rotations,
              {sheet_sizes, sheet_xy, sheet_hole_counts, sheet_hole_sizes, sheet_hole_xy})
    {
        job.apply_clearance(spacing, sheet_spacing);
        job.localise();
        for (size_t i = 0; i < job.parts.size(); i++)
            for (int c = 0; c < job.copies[i]; c++)
            {
                parts.add(job.parts[i]);
                part_of.push_back(static_cast<int>(i));
                limits.push_back(job.rotations[i]);
            }
        for (regions::Region sheet : job.sheets)
        {
            for (auto &piece : on_core::frame_keepouts(static_cast<int>(sheet.outer.size() / 2), sheet.outer.data()))
                sheet.holes.push_back(std::move(piece));
            sheets.add(sheet);
        }
        enlarged = regions::enlarge(parts, sheets);
    }

    auto run(NpParams p)
    {
        const int n = static_cast<int>(part_of.size()), sheet_count = static_cast<int>(sheets.counts.size());
        // 0 means six sheets to the engine, and more than there are would give sheets that do not exist
        p.max_sheets = p.max_sheets > 0 ? std::min(p.max_sheets, sheet_count) : sheet_count;
        p.simplify_tolerance *= enlarged;
        std::vector<double> tx(n), ty(n), angle(n);
        std::vector<int> sheet(n, -1);
        int used = 0;
        const int code = np_nest(n, ptr(parts.counts), ptr(parts.xy), ptr(limits), sheet_count, ptr(sheets.counts),
                                 ptr(sheets.xy), ptr(sheets.hole_counts), ptr(sheets.hole_sizes), ptr(sheets.hole_xy),
                                 ptr(parts.hole_counts), ptr(parts.hole_sizes), ptr(parts.hole_xy), &p,
                                 tx.data(), ty.data(), angle.data(), sheet.data(), &used);
        if (code != 0) throw std::runtime_error("the collision engine could not use the outlines (code " + std::to_string(code) + ")");
        return read(tx, ty, angle, sheet);
    }

    auto layout() const
    {
        const int n = static_cast<int>(part_of.size());
        std::vector<double> tx(n), ty(n), angle(n);
        std::vector<int> sheet(n, -1);
        int used = 0;
        if (np_poll_layout(n, tx.data(), ty.data(), angle.data(), sheet.data(), &used) <= 0)
            std::fill(sheet.begin(), sheet.end(), -1);
        return read(tx, ty, angle, sheet);
    }

private:
    decltype(regions::Layout().tuple()) read(const std::vector<double> &tx, const std::vector<double> &ty,
                                             const std::vector<double> &angle, const std::vector<int> &sheet) const
    {
        regions::Layout out;
        for (size_t i = 0; i < part_of.size(); i++) job.place(out, part_of[i], sheet[i], angle[i], tx[i] / enlarged, ty[i] / enlarged);
        return out.tuple();
    }

    regions::Job job;
    regions::Flat parts, sheets;        // parts: one entry per copy
    std::vector<int> part_of, limits;   // per copy
    double enlarged = 1.0;
};

NB_MODULE(_nest_physics, m)
{
    m.doc() = "Collision engine (np_nest).";

    nb::class_<NpParams>(m, "NpParams")
        .def(nb::init<>())
        .def_rw("num_rotations", &NpParams::num_rotations)
        .def_rw("simplify_tolerance", &NpParams::simplify_tolerance)
        .def_rw("seed", &NpParams::seed)
        .def_rw("time_budget_secs", &NpParams::time_budget_secs)
        .def_rw("iter_budget", &NpParams::iter_budget)
        .def_rw("iter_mode", &NpParams::iter_mode)
        .def_rw("max_sheets", &NpParams::max_sheets)
        .def_rw("n_starts", &NpParams::n_starts)
        .def_rw("part_holes_mode", &NpParams::part_holes_mode)
        .def_rw("pole_max", &NpParams::pole_max)
        .def_rw("final_compact", &NpParams::final_compact)
        .def_rw("fit_mode", &NpParams::fit_mode)
        .def_rw("n_threads", &NpParams::n_threads);

    // run() and layout() return (part, sheet, angle, tx, ty, mirrored, n_sheets), one entry per copy.
    nb::class_<CollisionJob>(m, "Job")
        .def(nb::init<const std::vector<int> &, const std::vector<double> &, const std::vector<int> &, const std::vector<int> &,
                      const std::vector<int> &, const std::vector<int> &, const std::vector<double> &,
                      const std::vector<int> &, const std::vector<double> &, const std::vector<int> &,
                      const std::vector<int> &, const std::vector<double> &, double, double>(),
             "part_sizes"_a, "part_xy"_a, "copies"_a, "rotations"_a, "part_hole_counts"_a, "part_hole_sizes"_a, "part_hole_xy"_a,
             "sheet_sizes"_a, "sheet_xy"_a, "sheet_hole_counts"_a, "sheet_hole_sizes"_a, "sheet_hole_xy"_a,
             "spacing"_a, "sheet_spacing"_a)
        .def("run", &CollisionJob::run, "params"_a, nb::call_guard<nb::gil_scoped_release>())
        .def("layout", &CollisionJob::layout, "Best layout of the running solve.");

    m.def("progress", &np_progress, "Relaxation rounds completed so far.");
    m.def("cancel", &np_cancel, "Ask the running solve to stop at the next round.");
    m.def("quality", [] {
        int overlaps = 0, outside = 0, unplaced = 0, cancelled = 0, demoted = 0;
        np_last_quality(&overlaps, &outside, &unplaced, &cancelled, &demoted);
        return std::make_tuple(overlaps, demoted, cancelled != 0);
    }, "Check of the last finished solve: (overlapping pairs, parts taken off a sheet again, stopped early).");
}

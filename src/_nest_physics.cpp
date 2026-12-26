// nanobind binding of the collision engine (external/nest/src/nest_physics_cpp/nest_physics_capi.h).
//
// The engine ignores NpParams.spacing and packs into the bounding box of a sheet. The clearance and the keep-outs
// that cut a sheet to its outline are therefore added here. run() releases the GIL, so that other Python threads
// can call progress(), layout() and cancel().
#include <nanobind/nanobind.h>
#include <nanobind/stl/function.h>
#include <nanobind/stl/optional.h>
#include <nanobind/stl/tuple.h>
#include <nanobind/stl/vector.h>

#include <algorithm>
#include <atomic>
#include <stdexcept>
#include <vector>

#include "nest_physics_capi.h"
#include "regions.hpp"

namespace nb = nanobind;
using namespace nb::literals;
using regions::ptr;

static std::atomic<bool> stop{false};   // cancel() ends the tidy finish too
static std::atomic<bool> replaced{false};   // the last layout comes from the second search: nothing overlaps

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

    auto run(NpParams p, const regions::SecondSearch &again, bool tidy)
    {
        stop = replaced = false;
        as_drawn = p.num_rotations == 1;
        shown.set({});
        const auto started = std::chrono::steady_clock::now();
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
        std::vector<regions::Pose> at = poses(tx, ty, angle, sheet);
        finished.set(at);
        if (again && !stop && regions::search_again(again, at, regions::quarter_steps(p.num_rotations), started))
        {
            replaced = true;
            finished.set(at);
        }
        if (tidy && !stop)
        {
            // with fit_mode 1 one sheet is to be filled, the parts left out open no other
            job.tidy(at, p.num_rotations == 1 ? 1 : 0, p.part_holes_mode != 0, regions::free_places(0), p.fit_mode != 1, p.max_sheets, stop);
        }
        return read(at);
    }

    auto layout() const
    {
        const int n = static_cast<int>(part_of.size());
        std::vector<double> tx(n), ty(n), angle(n);
        std::vector<int> sheet(n, -1);
        int used = 0;
        if (np_poll_layout(n, tx.data(), ty.data(), angle.data(), sheet.data(), &used) > 0)
        {
            const std::vector<regions::Pose> at = poses(tx, ty, angle, sheet);
            shown.set(at);
            return read(at);
        }
        for (const std::vector<regions::Pose> &at : {finished.get(), shown.get()})
            if (!at.empty()) return read(at);
        std::fill(sheet.begin(), sheet.end(), -1);
        return read(poses(tx, ty, angle, sheet));
    }

private:
    std::vector<regions::Pose> poses(const std::vector<double> &tx, const std::vector<double> &ty,
                                     const std::vector<double> &angle, const std::vector<int> &sheet) const
    {
        std::vector<regions::Pose> at;
        for (size_t i = 0; i < part_of.size(); i++) at.push_back({part_of[i], sheet[i], false, angle[i], tx[i] / enlarged, ty[i] / enlarged});
        return at;
    }

    decltype(regions::Layout().tuple()) read(const std::vector<regions::Pose> &at) const
    {
        regions::Layout out;
        for (const regions::Pose &pose : at) job.place(out, pose, as_drawn ? 1 : 0);
        return out.tuple();
    }

    regions::Job job;
    regions::Flat parts, sheets;        // parts: one entry per copy
    std::vector<int> part_of, limits;   // per copy
    double enlarged = 1.0;
    std::atomic<bool> as_drawn{false};  // no part turns
    regions::Shared finished;           // of the engine or the second search, while the tidy finish works on it
    mutable regions::Shared shown;      // last one with parts that layout() gave: the engine ends before `finished` is set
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
        .def("run", &CollisionJob::run, "params"_a, "again"_a.none(), "tidy"_a, nb::call_guard<nb::gil_scoped_release>())
        .def("layout", &CollisionJob::layout, "Best layout of the running solve.");

    m.def("progress", &np_progress, "Relaxation rounds completed so far.");
    m.def("cancel", [] { stop = true; np_cancel(); }, "Ask the running solve to stop at the next round.");
    m.def("quality", [] {
        int overlaps = 0, outside = 0, unplaced = 0, cancelled = 0, demoted = 0;
        np_last_quality(&overlaps, &outside, &unplaced, &cancelled, &demoted);
        if (replaced) overlaps = demoted = 0;
        return std::make_tuple(overlaps, demoted, cancelled != 0);
    }, "Check of the last finished solve: (overlapping pairs, parts taken off a sheet again, stopped early).");
}

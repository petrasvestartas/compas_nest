// nanobind binding of the part-by-part engine (external/nest/src/nest_constructive_cpp/include/nest_constructive.h).
//
// The engine knows one rectangular sheet size with common keep-outs, and no clearance. Both are dealt with here.
#include <nanobind/nanobind.h>
#include <nanobind/stl/function.h>
#include <nanobind/stl/optional.h>
#include <nanobind/stl/string.h>
#include <nanobind/stl/tuple.h>
#include <nanobind/stl/vector.h>

#include <algorithm>
#include <atomic>
#include <cmath>
#include <stdexcept>
#include <vector>

#include "nest_constructive.h"
#include "regions.hpp"

namespace nb = nanobind;
using namespace nb::literals;
using regions::ptr;

static std::atomic<bool> stop{false};   // cancel() ends the tidy finish too
constexpr double TURN = 2.0 * 3.14159265358979323846;

// The most equal steps of a full turn that lead from every allowed angle to an allowed angle. 1 = no turn does.
static int equal_steps(const std::vector<double> &angles)
{
    const auto allowed = [&angles](double a) {
        return std::any_of(angles.begin(), angles.end(), [a](double b) { return std::fabs(std::remainder(a - b, TURN)) < 1e-9; });
    };
    for (int n = static_cast<int>(angles.size()); n > 1; n--)
        if (std::all_of(angles.begin(), angles.end(), [&](double a) { return allowed(a + TURN / n); })) return n;
    return 1;
}

// The finest of quarter turns, half turns and none, counted from 0 degrees, that are all allowed. 0 = not even 0 degrees is.
static int quarter_steps(const std::vector<double> &angles)
{
    const auto allowed = [&angles](double a) {
        return std::any_of(angles.begin(), angles.end(), [a](double b) { return std::fabs(std::remainder(a - b, TURN)) < 1e-9; });
    };
    if (!allowed(0.0)) return 0;
    if (!allowed(TURN / 2)) return 1;
    return allowed(TURN / 4) && allowed(3 * TURN / 4) ? 4 : 2;
}

class ConstructiveJob
{
public:
    ConstructiveJob(const std::vector<int> &part_sizes, const std::vector<double> &part_xy, const std::vector<int> &copies,
                    const std::vector<int> &rotations, const std::vector<int> &part_hole_counts,
                    const std::vector<int> &part_hole_sizes, const std::vector<double> &part_hole_xy,
                    const std::vector<int> &sheet_sizes, const std::vector<double> &sheet_xy,
                    const std::vector<int> &sheet_hole_counts, const std::vector<int> &sheet_hole_sizes,
                    const std::vector<double> &sheet_hole_xy, double spacing, double sheet_spacing)
        : job({part_sizes, part_xy, part_hole_counts, part_hole_sizes, part_hole_xy}, copies, rotations,
              {sheet_sizes, sheet_xy, sheet_hole_counts, sheet_hole_sizes, sheet_hole_xy})
    {
        require_equal_rectangles();
        job.apply_clearance(spacing, sheet_spacing);
        job.localise();
        for (size_t i = 0; i < job.parts.size(); i++)
        {
            add_ring(job.parts[i].outer, static_cast<int>(i), 0);
            for (const regions::Ring &h : job.parts[i].holes) add_ring(h, static_cast<int>(i), 1);
        }
        for (const regions::Ring &h : job.sheets[0].holes) add_ring(h, -1, 0);
    }

    // angles: allowed angles of parts without their own limit, radians; empty = p.rotations equal steps
    auto run(NcParams p, const std::vector<double> &angles, bool mirror,
             const regions::SecondSearch &again, bool tidy)
    {
        stop = false;
        shown.set({});
        const auto started = std::chrono::steady_clock::now();
        const int part_count = static_cast<int>(job.parts.size()), n = job.instance_count();
        std::vector<double> allowed;
        std::vector<int> starts, counts;
        for (int limit : job.rotations)
        {
            starts.push_back(static_cast<int>(allowed.size()));
            if (limit > 0) for (int k = 0; k < limit; k++) allowed.push_back(TURN * k / limit);
            else allowed.insert(allowed.end(), angles.begin(), angles.end());
            counts.push_back(static_cast<int>(allowed.size()) - starts.back());
        }
        const regions::Point hi = regions::box(job.sheets[0].outer).second;
        const int sheet_count = static_cast<int>(job.sheets.size());
        p.struct_size = static_cast<int>(sizeof p);
        p.max_sheets = p.max_sheets > 0 ? std::min(p.max_sheets, sheet_count) : sheet_count;
        p.scan_step = std::max(hi.x, hi.y) / 30.0;
        // whole numbers up to 1e12 must cover the sheet and all part coordinates
        double reach = std::max(hi.x, hi.y);
        for (double v : xy) reach = std::max(reach, std::fabs(v));
        p.scale = std::clamp(1e8 / reach, 100.0, 1e7);

        const std::vector<int> mirrors(part_count, mirror ? 1 : 0);
        std::vector<NcPlacement> at(n);
        NcStats stats{};
        stats.struct_size = static_cast<int>(sizeof stats);
        const int code = nc_solve(xy.data(), static_cast<int>(xy.size() / 2), ptr(ring_starts), ptr(ring_sizes),
                                  ptr(ring_parts), ptr(ring_holes), static_cast<int>(ring_sizes.size()), ptr(job.copies),
                                  ptr(mirrors), part_count, ptr(allowed), ptr(starts), ptr(counts),
                                  static_cast<int>(allowed.size()), hi.x, hi.y, &p, at.data(), n, &stats);
        if (code < 0) throw std::invalid_argument(nc_last_error());

        std::vector<regions::Pose> found = poses(at);
        finished.set(found);
        const int steps = angles.empty() ? regions::quarter_steps(std::max(1, p.rotations)) : quarter_steps(angles);
        if (again && !stop && regions::search_again(again, found, steps, started)) finished.set(found);
        if (tidy && !stop)
        {
            job.tidy(found, angles.empty() ? std::max(1, p.rotations) : equal_steps(angles), true, stop);
        }
        return read(found);
    }

    // best layout of the running solve; before the first one every copy is without a sheet
    auto layout() const { return read(current()); }

    int placed() const
    {
        const std::vector<regions::Pose> at = current();
        return static_cast<int>(std::count_if(at.begin(), at.end(), [](const regions::Pose &pose) { return pose.sheet >= 0; }));
    }

private:
    std::vector<regions::Pose> current() const
    {
        std::vector<NcPlacement> at(job.instance_count());
        size_t k = 0;
        for (size_t i = 0; i < job.copies.size(); i++)
            for (int c = 0; c < job.copies[i]; c++, k++)
            {
                at[k].part = static_cast<int>(i);
                at[k].copy = c;
                at[k].sheet = -1;
            }
        if (nc_poll(at.data(), static_cast<int>(at.size()), nullptr) > 0)
        {
            shown.set(poses(at));
            return poses(at);
        }
        for (const std::vector<regions::Pose> &last : {finished.get(), shown.get()})
            if (!last.empty()) return last;
        return poses(at);
    }

    static std::vector<regions::Pose> poses(const std::vector<NcPlacement> &at)
    {
        std::vector<regions::Pose> out;
        for (const NcPlacement &q : at) out.push_back({q.part, q.sheet, q.mirrored != 0, q.angle, q.tx, q.ty});
        return out;
    }

    decltype(regions::Layout().tuple()) read(const std::vector<regions::Pose> &at) const
    {
        regions::Layout out;
        for (const regions::Pose &pose : at)
        {
            job.place(out, pose);
            out.mirrored.push_back(pose.mirrored ? 1 : 0);
        }
        return out.tuple();
    }

    void require_equal_rectangles() const
    {
        const regions::Region &first = job.sheets[0];
        const auto [lo, hi] = regions::box(first.outer);
        const double same = 1e-6 * std::max(hi.x - lo.x, hi.y - lo.y);
        const auto equal = [same](const regions::Ring &a, const regions::Ring &b) {
            return a.size() == b.size() && std::equal(a.begin(), a.end(), b.begin(), [same](double u, double v) { return std::fabs(u - v) <= same; });
        };
        for (const regions::Region &s : job.sheets)
        {
            const auto [slo, shi] = regions::box(s.outer);
            if (!on_core::frame_keepouts(static_cast<int>(s.outer.size() / 2), s.outer.data()).empty() ||
                std::fabs(shi.x - slo.x - hi.x + lo.x) > same || std::fabs(shi.y - slo.y - hi.y + lo.y) > same)
                throw std::invalid_argument("all sheets must be the same upright rectangle");
            if (!std::equal(s.holes.begin(), s.holes.end(), first.holes.begin(), first.holes.end(), equal))
                throw std::invalid_argument("all sheets must have the same holes");
        }
    }

    void add_ring(const regions::Ring &ring, int part, int hole)
    {
        ring_starts.push_back(static_cast<int>(xy.size() / 2));
        ring_sizes.push_back(static_cast<int>(ring.size() / 2));
        ring_parts.push_back(part);
        ring_holes.push_back(hole);
        xy.insert(xy.end(), ring.begin(), ring.end());
    }

    regions::Job job;
    std::vector<double> xy;
    std::vector<int> ring_starts, ring_sizes, ring_parts, ring_holes;
    regions::Shared finished;           // of the engine or the second search, while the tidy finish works on it
    mutable regions::Shared shown;      // last one with parts that layout() gave: the engine ends before `finished` is set
};

NB_MODULE(_constructive, m)
{
    m.doc() = "Part-by-part engine (nc_solve).";

    nb::class_<NcParams>(m, "NcParams")
        .def(nb::init<>())
        .def_rw("max_sheets", &NcParams::max_sheets)
        .def_rw("beam_width", &NcParams::beam_width)
        .def_rw("branch_parts", &NcParams::branch_parts)
        .def_rw("position_limit", &NcParams::position_limit)
        .def_rw("restarts", &NcParams::restarts)
        .def_rw("workers", &NcParams::workers)
        .def_rw("seed", &NcParams::seed)
        .def_rw("rotations", &NcParams::rotations)
        .def_rw("flags", &NcParams::flags)
        .def_rw("time_limit", &NcParams::time_limit);

    // run() and layout() return (part, sheet, angle, tx, ty, mirrored, n_sheets), one entry per copy.
    nb::class_<ConstructiveJob>(m, "Job")
        .def(nb::init<const std::vector<int> &, const std::vector<double> &, const std::vector<int> &, const std::vector<int> &,
                      const std::vector<int> &, const std::vector<int> &, const std::vector<double> &,
                      const std::vector<int> &, const std::vector<double> &, const std::vector<int> &,
                      const std::vector<int> &, const std::vector<double> &, double, double>(),
             "part_sizes"_a, "part_xy"_a, "copies"_a, "rotations"_a, "part_hole_counts"_a, "part_hole_sizes"_a, "part_hole_xy"_a,
             "sheet_sizes"_a, "sheet_xy"_a, "sheet_hole_counts"_a, "sheet_hole_sizes"_a, "sheet_hole_xy"_a,
             "spacing"_a, "sheet_spacing"_a)
        .def("run", &ConstructiveJob::run, "params"_a, "angles"_a, "mirror"_a, "again"_a.none(), "tidy"_a, nb::call_guard<nb::gil_scoped_release>())
        .def("layout", &ConstructiveJob::layout, "Best layout of the running solve.")
        .def("placed", &ConstructiveJob::placed, "Copies placed in the best layout of the running solve.");

    m.def("cancel", [] { stop = true; nc_cancel(); }, "Ask the running solve to stop.");
}

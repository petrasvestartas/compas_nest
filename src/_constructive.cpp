// nanobind binding of the part-by-part engine (external/nest/src/nest_constructive_cpp/include/nest_constructive.h).
//
// The engine knows one rectangular sheet size with common keep-outs, and no clearance. The clearance is dealt with
// here, sheets of other and of different shapes by the OpenNest core (on_core::NestJob::constructive_run).
#include <nanobind/nanobind.h>
#include <nanobind/stl/function.h>
#include <nanobind/stl/optional.h>
#include <nanobind/stl/string.h>
#include <nanobind/stl/tuple.h>
#include <nanobind/stl/vector.h>

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <mutex>
#include <optional>
#include <stdexcept>
#include <vector>

#include "nest_constructive.h"
#include "regions.hpp"

namespace nb = nanobind;
using namespace nb::literals;
using regions::ptr;

static std::atomic<bool> stop{false};   // cancel() ends the tidy finish too
constexpr int LOOSE_ORDER = 131072, STRICT_ORDER = 262144, AREA_FIRST = 512, STRIP = 2048 | 4096;   // NcParams.flags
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
        job.apply_clearance(spacing, sheet_spacing);
        job.localise();
    }

    // angles: allowed angles of parts without their own limit, radians; empty = p.rotations equal steps
    auto run(NcParams p, const std::vector<double> &angles, bool mirror, bool fill_holes,
             const regions::SecondSearch &again, bool tidy)
    {
        stop = false;
        const auto started = std::chrono::steady_clock::now();
        const int steps = std::max(1, p.rotations);
        std::vector<regions::Pose> found = place_parts(p, angles, mirror, fill_holes);
        const int quarters = angles.empty() ? regions::quarter_steps(steps) : quarter_steps(angles);
        if (again && !stop && regions::search_again(again, found, quarters, started)) keep(found);
        if (tidy && !stop)
        {
            if (!angles.empty())   // the finish turns a part from where it stands, and those left out may get a place
                for (regions::Pose &pose : found) if (pose.sheet < 0 && job.rotations[pose.group] <= 0) pose.angle = angles.front();
            const int order = part_order(p), limit = sheet_limit(p);
            // a strip saves length in one direction, the finish would choose the direction of the rest itself
            const on_core::TidyFill fill = p.flags & STRIP ? on_core::TidyFill::none : regions::free_places(order);
            job.tidy(found, angles.empty() ? steps : equal_steps(angles), fill_holes, fill, order == 0, limit, stop);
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
    static int part_order(const NcParams &p) { return p.flags & STRICT_ORDER ? 2 : p.flags & LOOSE_ORDER ? 1 : 0; }

    int sheet_limit(const NcParams &p) const
    {
        const int count = static_cast<int>(job.sheets.size());
        return p.max_sheets > 0 ? std::min(p.max_sheets, count) : count;
    }

    // The engine knows one rectangle with keep-outs. The core gives it one run of equal sheets after the other, each
    // with the parts that are left, and any other outline as a rectangle with keep-outs.
    std::vector<regions::Pose> place_parts(NcParams p, const std::vector<double> &angles, bool mirror, bool fill_holes)
    {
        const int order = part_order(p), usable = sheet_limit(p);
        {
            const std::lock_guard<std::mutex> lock(mutex);
            shown.clear();
            finished.clear();
            copies = 0;
            nest.emplace();
            for (int i = 0; i < usable; i++) nest->add_sheet({regions::closed_rings(job.sheets[i]), 0});
            for (int i = 0; i < static_cast<int>(job.parts.size()); i++)
                nest->add_group({regions::closed_rings(job.parts[i], fill_holes), 0, job.copies[i], job.rotations[i], i});
        }
        on_constructive_settings settings{};
        settings.struct_size = static_cast<int>(sizeof settings);
        settings.rotations = std::max(1, p.rotations);
        settings.mirror = mirror ? 1 : 0;
        settings.use_holes = fill_holes ? 1 : 0;
        settings.input_order = order;
        p.struct_size = static_cast<int>(sizeof p);
        double left = p.time_limit;   // for all runs; one that ends early leaves its time to the others
        std::vector<regions::Pose> found;
        do
        {
            on_constructive_batch batch{};
            {
                const std::lock_guard<std::mutex> lock(mutex);
                copies = nest->constructive_run(0, settings, batch);
            }
            if (copies == 0) break;
            NcParams now = p;
            const on_constructive_input &in = batch.input;
            const Angles own = angles.empty() ? Angles{} : given_angles(angles);
            const bool given = !own.counts.empty();
            now.max_sheets = in.sheet_limit;
            now.scan_step = batch.scan_step;
            now.scale = batch.scale;
            if (p.time_limit > 0.0) now.time_limit = std::max(std::min(1.0, left), left / std::max(1, batch.reserved));
            if (batch.reserved > 1 && order == 0) now.flags |= AREA_FIRST;
            std::vector<NcPlacement> at(copies);
            NcStats stats{};
            stats.struct_size = static_cast<int>(sizeof stats);
            const int code = nc_solve(in.xy, in.point_count, in.ring_starts, in.ring_sizes, in.ring_groups, in.ring_holes, in.ring_count,
                                      in.quantities, in.mirrors, in.group_count, given ? ptr(own.values) : in.angles,
                                      given ? ptr(own.starts) : in.angle_starts, given ? ptr(own.counts) : in.angle_counts,
                                      given ? static_cast<int>(own.values.size()) : in.angle_count,
                                      in.width, in.height, &now, at.data(), copies, &stats);
            if (code < 0) throw std::invalid_argument(nc_last_error());
            left = std::max(0.1, left - stats.elapsed);
            const Columns c(at);
            const std::lock_guard<std::mutex> lock(mutex);
            nest->set_run(0, c.tx.data(), c.ty.data(), c.angle.data(), c.sheet.data(), c.mirrored.data());
            copies = 0;
            nest->assemble();
            found = poses(nest->result(), &nest->used_sheets());
            finished = found;
            shown.clear();
        } while (!stop);
        return found;
    }

    struct Angles { std::vector<double> values; std::vector<int> starts, counts; };

    // The allowed angles of the parts in this run.
    Angles given_angles(const std::vector<double> &angles) const
    {
        const std::vector<double> zero(copies, 0.0);
        const std::vector<int> nowhere(copies, -1);
        Angles out;
        int last = -1;
        for (const on_core::Instance &i : nest->place(0, zero.data(), zero.data(), zero.data(), nowhere.data()))
        {
            if (i.sheet >= 0 || i.group == last) continue;   // of an earlier run, or one more copy
            last = i.group;
            out.starts.push_back(static_cast<int>(out.values.size()));
            const int limit = job.rotations[last];
            if (limit > 0) for (int k = 0; k < limit; k++) out.values.push_back(TURN * k / limit);
            else out.values.insert(out.values.end(), angles.begin(), angles.end());
            out.counts.push_back(static_cast<int>(out.values.size()) - out.starts.back());
        }
        return out;
    }

    struct Columns   // the output of the engine as the core takes it
    {
        explicit Columns(const std::vector<NcPlacement> &at)
        {
            for (const NcPlacement &q : at)
            {
                tx.push_back(q.tx);
                ty.push_back(q.ty);
                angle.push_back(q.angle);
                sheet.push_back(q.sheet);
                mirrored.push_back(q.mirrored);
            }
        }
        std::vector<double> tx, ty, angle;
        std::vector<int> sheet, mirrored;
    };

    // One pose per copy. at: part after part; copies that are not in it have no sheet. sheets: what its sheet numbers
    // mean, null = the sheets as they were given.
    std::vector<regions::Pose> poses(const std::vector<on_core::Instance> &at, const std::vector<on_core::SheetRef> *sheets) const
    {
        std::vector<regions::Pose> out;
        size_t k = 0;
        for (int i = 0; i < static_cast<int>(job.copies.size()); i++)
            for (int c = 0; c < job.copies[i]; c++)
            {
                regions::Pose pose{i, -1, false, 0.0, 0.0, 0.0};
                if (k < at.size() && at[k].group == i)
                {
                    const on_core::Instance &q = at[k++];
                    const on_placement &m = q.at;
                    if (q.sheet >= 0)
                        pose = {i, sheets ? (*sheets)[q.sheet].index : q.sheet, m.m00 * m.m11 - m.m01 * m.m10 < 0.0,
                                std::atan2(-m.m01, m.m11) + 0.0, m.tx, m.ty};
                }
                out.push_back(pose);
            }
        return out;
    }

    std::vector<regions::Pose> current() const
    {
        const std::lock_guard<std::mutex> lock(mutex);
        std::vector<NcPlacement> at(copies);
        if (copies > 0 && nc_poll(at.data(), copies, nullptr) > 0)
        {
            const Columns c(at);
            shown = poses(nest->place(0, c.tx.data(), c.ty.data(), c.angle.data(), c.sheet.data(), c.mirrored.data()), nullptr);
        }
        if (!shown.empty()) return shown;
        return finished.empty() ? poses({}, nullptr) : finished;
    }

    void keep(const std::vector<regions::Pose> &at)
    {
        const std::lock_guard<std::mutex> lock(mutex);
        finished = at;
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

    regions::Job job;
    mutable std::mutex mutex;   // guards the five below: the solve goes on to the next run while others look at the layout
    std::optional<on_core::NestJob> nest;
    int copies = 0;                                // that the engine is placing now, 0 between two runs
    std::vector<regions::Pose> finished;           // all runs so far, or the second search
    mutable std::vector<regions::Pose> shown;      // last one of this run that layout() gave: the engine ends before `finished` is set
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
        .def("run", &ConstructiveJob::run, "params"_a, "angles"_a, "mirror"_a, "fill_holes"_a, "again"_a.none(), "tidy"_a, nb::call_guard<nb::gil_scoped_release>())
        .def("layout", &ConstructiveJob::layout, "Best layout of the running solve.")
        .def("placed", &ConstructiveJob::placed, "Copies placed in the best layout of the running solve.");

    m.def("cancel", [] { stop = true; nc_cancel(); }, "Ask the running solve to stop.");
}

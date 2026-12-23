// nanobind binding of the search for parts that fill a sheet exactly (on_core::NestJob::exact_fit).
//
// Such parts have no room to spare, and the solvers often miss them. When copies are left out, or more sheets are used
// than the area of the parts asks for, the NFP engine nests the same job in quarter turns. Its layout counts only if it
// places more copies or needs fewer sheets.
//
// A module of its own, because it may run at the same time as a solve of _nfp_nest, and the engine holds one solve only.
#include <nanobind/nanobind.h>
#include <nanobind/stl/optional.h>
#include <nanobind/stl/string.h>
#include <nanobind/stl/tuple.h>
#include <nanobind/stl/vector.h>

#include <algorithm>
#include <atomic>
#include <cmath>
#include <mutex>
#include <numeric>
#include <optional>
#include <vector>

#include "nest_job.h"
#include "regions.hpp"

namespace nb = nanobind;
using namespace nb::literals;

static std::mutex one_search;   // the NFP engine runs one solve at a time

class ExactFit
{
public:
    ExactFit(const std::vector<int> &part_sizes, const std::vector<double> &part_xy, const std::vector<int> &copies,
             const std::vector<int> &rotations, const std::vector<int> &part_hole_counts,
             const std::vector<int> &part_hole_sizes, const std::vector<double> &part_hole_xy,
             const std::vector<int> &sheet_sizes, const std::vector<double> &sheet_xy,
             const std::vector<int> &sheet_hole_counts, const std::vector<int> &sheet_hole_sizes,
             const std::vector<double> &sheet_hole_xy, double spacing, double sheet_spacing,
             int max_sheets, int seed, int order, bool fill_holes)
        : job({part_sizes, part_xy, part_hole_counts, part_hole_sizes, part_hole_xy}, copies, rotations,
              {sheet_sizes, sheet_xy, sheet_hole_counts, sheet_hole_sizes, sheet_hole_xy}),
          sheet_count(static_cast<int>(sheet_sizes.size())), seed(seed), order(order), fill_holes(fill_holes)
    {
        if (max_sheets > 0) sheet_count = std::min(sheet_count, max_sheets);
        job.apply_clearance(spacing, sheet_spacing);
        job.localise();
    }

    // sheet: where the solver put every copy, -1 = nowhere. steps: equal steps of a full turn from 0 degrees that parts
    // without their own limit may take. Returns the poses of all copies, or nothing if the layout stays.
    std::optional<regions::Poses> run(const std::vector<int> &sheet, int steps, double seconds)
    {
        if (cancelled || steps < 1) return std::nullopt;
        if (static_cast<int>(sheet.size()) != job.instance_count()) throw std::invalid_argument("one sheet number per copy is needed");
        // With copies left out, all sheets are offered. With all copies placed, the question is whether one sheet less is
        // enough: the search looks for exact rows only while copies are left out.
        std::vector<int> offered(sheet_count), given = sheet;
        std::iota(offered.begin(), offered.end(), 0);
        const bool complete = std::find(sheet.begin(), sheet.end(), -1) == sheet.end();
        if (complete)
        {
            offered = sheet;
            std::sort(offered.begin(), offered.end());
            offered.erase(std::unique(offered.begin(), offered.end()), offered.end());
            const int spare = offered.back();
            offered.pop_back();
            if (!holds(offered)) return std::nullopt;
            for (int &on : given) on = on == spare ? -1 : static_cast<int>(std::find(offered.begin(), offered.end(), on) - offered.begin());
        }

        const std::lock_guard<std::mutex> alone(one_search);
        on_core::NestJob nest;
        for (int i : offered) nest.add_sheet({rings(job.sheets[i]), 0});
        for (size_t i = 0; i < job.parts.size(); i++)
        {
            // a number for every part, so that none is turned to an angle outside its steps
            const int own = job.rotations[i] > 0 ? job.rotations[i] : steps;
            nest.add_group({rings(job.parts[i]), 0, job.copies[i], own, static_cast<int>(i)});
        }
        on_flat flat{};
        nest.flatten(0, flat);
        const std::vector<double> zero(given.size(), 0.0);   // only the sheets of the first layout are looked at
        nest.set_result(0, zero.data(), zero.data(), zero.data(), given.data(), static_cast<int>(offered.size()));

        on_nfp_settings p{};
        p.struct_size = static_cast<int>(sizeof p);
        p.rotations = steps;
        p.placement = 1;
        p.seed = seed;
        p.mutation = p.population = 10;
        p.generations = 20;
        p.attempts = 1;
        p.all_rotations = p.exact_nfp = 1;
        p.use_holes = fill_holes ? 1 : 0;
        p.input_order = order;
        p.tidy = order ? 0 : 2;
        p.rotation_limit = 360.0;
        {
            const Running running(*this, nest);
            if (cancelled || !nest.exact_fit(0, p, seconds)) return std::nullopt;
        }
        nest.assemble();
        regions::Poses out;
        auto &[part, on, angle, tx, ty] = out;
        for (const on_core::Instance &i : nest.result())
        {
            if (complete && i.sheet < 0) return std::nullopt;
            part.push_back(i.group);
            on.push_back(i.sheet < 0 ? -1 : offered[nest.used_sheets()[i.sheet].index]);
            angle.push_back(std::atan2(i.at.m10, i.at.m00));
            tx.push_back(i.at.tx);
            ty.push_back(i.at.ty);
        }
        return out;
    }

    // From another thread: ends the search at once, or keeps it from starting.
    void cancel()
    {
        cancelled = true;
        const std::lock_guard<std::mutex> lock(mutex);
        if (nest) nest->stop();
    }

private:
    struct Running   // also ends when the search throws
    {
        Running(ExactFit &fit_, on_core::NestJob &nest) : fit(fit_) { set(&nest); }
        ~Running() { set(nullptr); }
        void set(on_core::NestJob *nest) { const std::lock_guard<std::mutex> lock(fit.mutex); fit.nest = nest; }
        ExactFit &fit;
    };

    static double area(const regions::Ring &ring)
    {
        double twice = 0.0;
        for (size_t i = 0, k = ring.size() - 2; i < ring.size(); k = i, i += 2) twice += ring[k] * ring[i + 1] - ring[i] * ring[k + 1];
        return 0.5 * std::fabs(twice);
    }

    // Whether the parts have less area than these sheets. Parts in holes of parts are counted, as the core does it.
    bool holds(const std::vector<int> &sheets) const
    {
        double need = 0.0, room = 0.0;
        for (size_t i = 0; i < job.parts.size(); i++) need += job.copies[i] * area(job.parts[i].outer);
        for (int s : sheets)
        {
            room += area(job.sheets[s].outer);
            for (const regions::Ring &hole : job.sheets[s].holes) room -= area(hole);
        }
        return need <= room * (1.0 + 1e-9);
    }

    static std::vector<std::vector<on_core::Point3>> rings(const regions::Region &region)
    {
        const auto closed = [](const regions::Ring &ring) {
            std::vector<on_core::Point3> out;
            for (size_t i = 0; i < ring.size(); i += 2) out.push_back({ring[i], ring[i + 1], 0.0});
            out.push_back(out.front());
            return out;
        };
        std::vector<std::vector<on_core::Point3>> out{closed(region.outer)};
        for (const regions::Ring &hole : region.holes) out.push_back(closed(hole));
        return out;
    }

    regions::Job job;
    int sheet_count, seed, order;
    bool fill_holes;
    std::atomic<bool> cancelled{false};
    std::mutex mutex;
    on_core::NestJob *nest = nullptr;
};

NB_MODULE(_exact_fit, m)
{
    m.doc() = "Search for parts that fill a sheet exactly.";

    nb::class_<ExactFit>(m, "ExactFit")
        .def(nb::init<const std::vector<int> &, const std::vector<double> &, const std::vector<int> &, const std::vector<int> &,
                      const std::vector<int> &, const std::vector<int> &, const std::vector<double> &,
                      const std::vector<int> &, const std::vector<double> &, const std::vector<int> &,
                      const std::vector<int> &, const std::vector<double> &, double, double, int, int, int, bool>(),
             "part_sizes"_a, "part_xy"_a, "copies"_a, "rotations"_a, "part_hole_counts"_a, "part_hole_sizes"_a, "part_hole_xy"_a,
             "sheet_sizes"_a, "sheet_xy"_a, "sheet_hole_counts"_a, "sheet_hole_sizes"_a, "sheet_hole_xy"_a,
             "spacing"_a, "sheet_spacing"_a, "max_sheets"_a, "seed"_a, "order"_a, "fill_holes"_a)
        .def("run", &ExactFit::run, "sheet"_a, "steps"_a, "seconds"_a, nb::call_guard<nb::gil_scoped_release>())
        .def("cancel", &ExactFit::cancel, "End the search, or keep it from starting.");
}

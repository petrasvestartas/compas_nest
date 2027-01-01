// One solve of the OpenNest core (on_core::NestJob), shared by the bindings of the three solvers.
//
// Python hands over flat arrays: rings as interleaved x, y, parts in world coordinates, sheets
// relative to the lower left corner of their bounding box. Everything from there to the layout is
// the core: spacing, sheets of any shape, the engine, the search for parts left over and the
// finish. Every module has the core and the engines in itself, so solves of different solvers can
// run side by side.
#pragma once

#include <nanobind/nanobind.h>
#include <nanobind/stl/pair.h>
#include <nanobind/stl/string.h>
#include <nanobind/stl/tuple.h>
#include <nanobind/stl/vector.h>

#include <algorithm>
#include <cmath>
#include <set>
#include <stdexcept>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

#include "job/engines.h"
#include "nest_constructive.h"
#include "job/nest_job.h"
#include "rings.hpp"

namespace nb = nanobind;

namespace solve {

struct Flat // all parts or all sheets
{
    const std::vector<int>& counts;
    const std::vector<double>& xy;
    const std::vector<int>&hole_counts, &hole_sizes;
    const std::vector<double>& hole_xy;
};

inline std::vector<on_core::Rings> rings_of(const Flat& in, const std::string& what) {
    if (in.counts.empty())
        throw std::invalid_argument("there are no " + what + "s");

    if (in.hole_counts.size() != in.counts.size())
        throw std::invalid_argument(what + ": one hole count per outline is needed");

    size_t at = 0;
    size_t hole = 0;
    size_t hole_at = 0;
    const auto take = [](const std::vector<double>& xy,
                          size_t& from,
                          int n,
                          const std::string& name) {
        if (n < 3)
            throw std::invalid_argument(name + " needs at least three points");

        const size_t to = from + 2 * static_cast<size_t>(n);

        if (to > xy.size())
            throw std::invalid_argument(name + ": coordinates are missing");

        const std::vector<double> flat(xy.begin() + from, xy.begin() + to);
        rings::check(flat, name);
        std::vector<on_core::Point3> ring;

        for (; from < to; from += 2)
            ring.push_back({xy[from], xy[from + 1], 0.0});

        return ring;
    };
    std::vector<on_core::Rings> out;

    for (size_t i = 0; i < in.counts.size(); i++) {
        const std::string name = what + " " + std::to_string(i);
        on_core::Rings r{{take(
            in.xy,
            at,
            in.counts[i],
            name + ": outline"
        )}};

        for (int h = 0; h < in.hole_counts[i]; h++, hole++) {
            if (hole >= in.hole_sizes.size())
                throw std::invalid_argument(name + ": hole sizes are missing");

            r.rings.push_back(take(
                in.hole_xy,
                hole_at,
                in.hole_sizes[hole],
                name + ": hole " + std::to_string(h)
            ));
        }

        out.push_back(std::move(r));
    }

    return out;
}

// (part, sheet, angle, tx, ty, mirrored, sheets used), one entry per copy, copies of a part next to
// each other. Sheet -1 = not placed, radians, relative to the lower left corner of the sheet.
using Layout = std::tuple<
    std::vector<int>, std::vector<int>, std::vector<double>, std::vector<double>,
    std::vector<double>, std::vector<int>, int>;

class Job {
public:
    Job(const std::vector<int>& part_sizes,
        const std::vector<double>& part_xy,
        const std::vector<int>& copies,
        const std::vector<int>& rotations,
        const std::vector<int>& part_hole_counts,
        const std::vector<int>& part_hole_sizes,
        const std::vector<double>& part_hole_xy,
        const std::vector<int>& sheet_sizes,
        const std::vector<double>& sheet_xy,
        const std::vector<int>& sheet_hole_counts,
        const std::vector<int>& sheet_hole_sizes,
        const std::vector<double>& sheet_hole_xy,
        double spacing,
        double sheet_spacing,
        const std::vector<double>& part_grain,
        const std::vector<int>& part_not_opposite,
        const std::vector<double>& sheet_grain,
        double kerf)
        : copies(copies), spacing(spacing), sheet_spacing(sheet_spacing), kerf(kerf) {
        const std::vector<on_core::Rings> parts = rings_of(
            {part_sizes,
                part_xy,
                part_hole_counts,
                part_hole_sizes,
                part_hole_xy},
            "part"
        );
        const std::vector<on_core::Rings> sheets = rings_of(
            {sheet_sizes,
                sheet_xy,
                sheet_hole_counts,
                sheet_hole_sizes,
                sheet_hole_xy},
            "sheet"
        );

        if (copies.size() != parts.size() || rotations.size() != parts.size())
            throw std::invalid_argument(
                "one number of copies and one rotation limit per part are needed"
            );

        for (const on_core::Rings& sheet : sheets)
            nest.add_drawn_sheet({sheet, 0}, 1);

        for (size_t i = 0; i < parts.size(); i++)
            nest.add_drawn_part(
                {parts[i],
                    0,
                    copies[i],
                    rotations[i],
                    static_cast<int>(i)}
            );

        // NaN = no grain
        if (part_grain.size() != parts.size() || part_not_opposite.size() != parts.size() ||
            sheet_grain.size() != sheets.size())
            throw std::invalid_argument("one grain per part and per sheet is needed");

        for (size_t i = 0; i < sheets.size(); i++)
            if (sheet_grain[i] != 0)
                nest.set_sheet_grain(static_cast<int>(i), sheet_grain[i]);

        for (size_t i = 0; i < parts.size(); i++)
            if (!std::isnan(part_grain[i]))
                nest.set_part_grain(static_cast<int>(i), part_grain[i], part_not_opposite[i] != 0);
    }

    Layout layout() {
        return read(nest.live_drawn());
    } // the best one of the running solve

    void cancel() {
        nest.stop();
    }

    int placed() {
        return static_cast<int>(nest.live_drawn().size());
    }

    on_nest_options options(int solver) const {
        on_nest_options o = on_core::default_options(solver);
        o.spacing = spacing;
        o.margin = sheet_spacing;
        o.kerf = kerf;

        return o;
    }

    Layout run(const on_nest_options& o) {
        nest.solve(o);
        return read(nest.drawn_result().parts);
    }

    std::vector<std::pair<int, std::string>>
    messages() const // of the last run(): ON_MESSAGE_ code and one sentence
    {
        std::vector<std::pair<int, std::string>> out;

        for (const on_core::NestJob::Message& m : nest.messages)
            out.emplace_back(m.code, m.text);

        return out;
    }

    on_core::NestJob nest;

private:
    Layout read(const std::vector<on_core::Instance>& at) const {
        Layout out;
        auto& [part, sheet, angle, tx, ty, mirrored, used] = out;
        std::vector<std::vector<const on_core::Instance*>> of(copies.size());

        for (const on_core::Instance& i : at)
            of[i.group].push_back(&i);

        std::set<int> on;

        for (size_t p = 0; p < copies.size(); p++)
            for (int c = 0; c < copies[p]; c++) {
                const on_core::Instance* i;

                if (c < static_cast<int>(of[p].size()) && of[p][c]->sheet >= 0)
                    i = of[p][c];
                else
                    i = nullptr;

                on_placement m;

                if (i)
                    m = i->at;
                else
                    m = on_placement{1,
                        0,
                        0,
                        1,
                        0,
                        0,
                        0};

                part.push_back(static_cast<int>(p));
                sheet.push_back(i ? i->sheet : -1);
                angle.push_back(std::atan2(-m.m01, m.m11) + 0.0);
                tx.push_back(m.tx);
                ty.push_back(m.ty);
                mirrored.push_back(m.m00 * m.m11 - m.m01 * m.m10 < 0.0);

                if (i)
                    on.insert(i->sheet);
            }

        used = static_cast<int>(on.size());

        return out;
    }

    std::vector<int> copies;
    double spacing;
    double sheet_spacing;
    double kerf;
};

// The class Job of a module, without its run().
inline nb::class_<Job> bind(nb::module_& m) {
    using namespace nb::literals;
    using Ints = const std::vector<int>&;
    using Numbers = const std::vector<double>&;

    return nb::class_<Job>(m, "Job")
        .def(
            nb::init<
                Ints, Numbers, Ints, Ints, Ints, Ints, Numbers, Ints, Numbers, Ints, Ints, Numbers,
                double, double, Numbers, Ints, Numbers, double>(),
            "part_sizes"_a,
            "part_xy"_a,
            "copies"_a,
            "rotations"_a,
            "part_hole_counts"_a,
            "part_hole_sizes"_a,
            "part_hole_xy"_a,
            "sheet_sizes"_a,
            "sheet_xy"_a,
            "sheet_hole_counts"_a,
            "sheet_hole_sizes"_a,
            "sheet_hole_xy"_a,
            "spacing"_a,
            "sheet_spacing"_a,
            "part_grain"_a,
            "part_not_opposite"_a,
            "sheet_grain"_a,
            "kerf"_a
        )
        .def(
            "layout",
            &Job::layout,
            nb::call_guard<nb::gil_scoped_release>(),
            "Best layout of the running solve."
        )
        .def(
            "messages", &Job::messages,
            "What the user should know about the last run(): kind and sentence."
        )
        .def("cancel", &Job::cancel, "Ask the solve to stop soon.");
}

// The part-by-part engine fills single sheets in the search of fewer_sheets, whatever the solver.
inline on_engines engines() {
    on_engines e{};
    e.struct_size = static_cast<int>(sizeof e);
    e.nc_solve = reinterpret_cast<void*>(&nc_solve);
    e.nc_cancel = reinterpret_cast<void*>(&nc_cancel);
    e.nc_last_error = reinterpret_cast<void*>(&nc_last_error);
    e.nc_poll = reinterpret_cast<void*>(&nc_poll);

    return e;
}

} // namespace solve

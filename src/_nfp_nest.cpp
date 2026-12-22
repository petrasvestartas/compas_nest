// nanobind binding of the NFP engine (external/nest/src/opennest_cpp/src/capi/nfp_nest_capi.h), and of the
// geometry helpers in the same library: grid layout, offset, engraving text.
//
// run() releases the GIL, so that other Python threads can call progress(), fitness(), layout() and cancel().
#include <nanobind/nanobind.h>
#include <nanobind/stl/pair.h>
#include <nanobind/stl/string.h>
#include <nanobind/stl/tuple.h>
#include <nanobind/stl/vector.h>

#include <algorithm>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

#include "capi/nfp_nest_capi.h"
#include "regions.hpp"

namespace nb = nanobind;
using namespace nb::literals;
using regions::ptr;

class NfpJob
{
public:
    NfpJob(const std::vector<int> &part_sizes, const std::vector<double> &part_xy, const std::vector<int> &copies,
           const std::vector<int> &rotations, const std::vector<int> &part_hole_counts,
           const std::vector<int> &part_hole_sizes, const std::vector<double> &part_hole_xy,
           const std::vector<int> &sheet_sizes, const std::vector<double> &sheet_xy,
           const std::vector<int> &sheet_hole_counts, const std::vector<int> &sheet_hole_sizes,
           const std::vector<double> &sheet_hole_xy, double spacing, double sheet_spacing)
        : job({part_sizes, part_xy, part_hole_counts, part_hole_sizes, part_hole_xy}, copies, rotations,
              {sheet_sizes, sheet_xy, sheet_hole_counts, sheet_hole_sizes, sheet_hole_xy}),
          spacing(spacing), engine_sheet_spacing(std::min(spacing, sheet_spacing))
    {
        // The engine's rectangle packer keeps `spacing`, not the sheet spacing, from sheet holes. What the sheet
        // spacing asks for beyond that is taken off the sheet here, which is right for both of its solvers.
        if (sheet_spacing > spacing)
            for (size_t i = 0; i < job.sheets.size(); i++)
                regions::inset_sheet(job.sheets[i], 0.0, sheet_spacing - spacing, "sheet " + std::to_string(i));
        job.localise();
        for (const regions::Region &p : job.parts) parts.add(p);
        for (const regions::Region &s : job.sheets) sheets.add(s);
    }

    auto run(NfpParams p, NfpOptions options)
    {
        p.spacing = spacing;
        p.sheetSpacing = engine_sheet_spacing;
        options.structSize = static_cast<int>(sizeof options);
        // With exact outlines the engine only uses the curve tolerance to drop points closer than 1 % of it to a
        // straight line. That is a fixed length, too much for parts drawn in metres, so tie it to the smallest part.
        if (p.exactNfp)
            for (const regions::Region &part : job.parts)
                p.curveTolerance = std::min(p.curveTolerance, 1e-3 * regions::extent(part.outer));
        // only the engine's rectangle packer reads maxSheets
        const int sheet_count = static_cast<int>(job.sheets.size());
        const int usable = p.maxSheets > 0 ? std::min(p.maxSheets, sheet_count) : sheet_count;
        // With tryAllRotations the engine leaves the 360 / rotations steps for parts without their own limit. Only the
        // smart rotations are meant to do that, so without them every part gets the general limit as its own.
        std::vector<int> rotations = job.rotations;
        if (!p.smartRotations)
            for (int &limit : rotations)
                if (limit <= 0) limit = p.rotations;
        const regions::Flat outlines = without_rectangle_packer(rotations) ? with_extra_point() : parts;
        const int n = job.instance_count();
        std::vector<double> tx(n), ty(n), angle(n);
        std::vector<int> sheet(n, -1), part(n, -1);
        int used = 0;
        double fitness = 0.0;
        const int code = nfp_nest_ex(static_cast<int>(job.parts.size()), ptr(outlines.counts), ptr(outlines.xy), ptr(job.copies),
                                     ptr(rotations), ptr(parts.hole_counts), ptr(parts.hole_sizes), ptr(parts.hole_xy),
                                     usable, ptr(sheets.counts), ptr(sheets.xy),
                                     ptr(sheets.hole_counts), ptr(sheets.hole_sizes), ptr(sheets.hole_xy), &p, &options,
                                     tx.data(), ty.data(), angle.data(), sheet.data(), part.data(), &used, &fitness);
        if (code < 0) throw std::runtime_error("the NFP engine could not use the input (code " + std::to_string(code) + ")");
        return std::make_pair(read(tx, ty, angle, sheet), fitness);
    }

    auto layout() const
    {
        const int n = job.instance_count();
        std::vector<double> tx(n), ty(n), angle(n);
        std::vector<int> sheet(n, -1), part(n, -1);
        int used = 0;
        if (nfp_poll_layout(n, tx.data(), ty.data(), angle.data(), sheet.data(), part.data(), &used) <= 0)
            std::fill(sheet.begin(), sheet.end(), -1);
        return read(tx, ty, angle, sheet);
    }

private:
    // For jobs of rectangles only, the engine has a packer that knows 0 and 90 degrees. It leaves the job to the
    // general solver when a part fits only at another angle, but not when that part has its own rotation limit.
    bool without_rectangle_packer(const std::vector<int> &rotations) const
    {
        const auto fits = [&](const regions::Ring &ring, double degrees) {
            const auto [w, h] = regions::size(ring, degrees);
            return std::any_of(job.sheets.begin(), job.sheets.end(), [&, w = w, h = h](const regions::Region &sheet) {
                const auto [sheet_w, sheet_h] = regions::size(sheet.outer, 0.0);
                return w <= sheet_w - 2 * engine_sheet_spacing && h <= sheet_h - 2 * engine_sheet_spacing;
            });
        };
        for (size_t i = 0; i < job.parts.size(); i++)
        {
            const int limit = rotations[i];
            if (limit < 3 || limit == 4 || fits(job.parts[i].outer, 0.0) || fits(job.parts[i].outer, 90.0)) continue;
            for (int k = 1; k < limit; k++)
                if (fits(job.parts[i].outer, 360.0 * k / limit)) return true;
        }
        return false;
    }

    // The packer only takes outlines of four points, so a fifth one in the middle of an edge keeps it out.
    regions::Flat with_extra_point() const
    {
        regions::Flat out;
        for (regions::Region part : job.parts)
        {
            regions::Ring &r = part.outer;
            const double x = 0.5 * (r[0] + r[2]), y = 0.5 * (r[1] + r[3]);
            r.insert(r.begin() + 2, {x, y});
            out.add(part);
        }
        return out;
    }

    // The engine returns the copies in input order: part 0 with all its copies, then part 1, ...
    decltype(regions::Layout().tuple()) read(const std::vector<double> &tx, const std::vector<double> &ty,
                                             const std::vector<double> &degrees, const std::vector<int> &sheet) const
    {
        constexpr double radians = 3.14159265358979323846 / 180.0;
        regions::Layout out;
        size_t k = 0;
        for (size_t i = 0; i < job.parts.size(); i++)
            for (int c = 0; c < job.copies[i]; c++, k++)
                job.place(out, static_cast<int>(i), sheet[k], degrees[k] * radians, tx[k], ty[k]);
        return out.tuple();
    }

    regions::Job job;
    regions::Flat parts, sheets;
    double spacing, engine_sheet_spacing;
};

NB_MODULE(_nfp_nest, m)
{
    m.doc() = "NFP and genetic-algorithm engine (nfp_nest).";

    nb::class_<NfpParams>(m, "NfpParams")
        .def(nb::init<>())
        .def_rw("placementType", &NfpParams::placementType)
        .def_rw("rotations", &NfpParams::rotations)
        .def_rw("mutationRate", &NfpParams::mutationRate)
        .def_rw("populationSize", &NfpParams::populationSize)
        .def_rw("seed", &NfpParams::seed)
        .def_rw("curveTolerance", &NfpParams::curveTolerance)
        .def_rw("clipperScale", &NfpParams::clipperScale)
        .def_rw("useHoles", &NfpParams::useHoles)
        .def_rw("mode", &NfpParams::mode)
        .def_rw("generations", &NfpParams::generations)
        .def_rw("numSeeds", &NfpParams::numSeeds)
        .def_rw("useParallel", &NfpParams::useParallel)
        .def_rw("timeBudgetSecs", &NfpParams::timeBudgetSecs)
        .def_rw("maxSheets", &NfpParams::maxSheets)
        .def_rw("edgeSamples", &NfpParams::edgeSamples)
        .def_rw("compactionPasses", &NfpParams::compactionPasses)
        .def_rw("tryAllRotations", &NfpParams::tryAllRotations)
        .def_rw("exactNfp", &NfpParams::exactNfp)
        .def_rw("stagnationGens", &NfpParams::stagnationGens)
        .def_rw("exactVoids", &NfpParams::exactVoids)
        .def_rw("smartRotations", &NfpParams::smartRotations)
        .def_rw("rotationTiltDeg", &NfpParams::rotationTiltDeg);

    nb::class_<NfpOptions>(m, "NfpOptions")
        .def(nb::init<>())
        .def_rw("inputOrder", &NfpOptions::inputOrder)
        .def_rw("simplifiedSearch", &NfpOptions::simplifiedSearch)
        .def_rw("extendedSearch", &NfpOptions::extendedSearch);

    // layout() returns (part, sheet, angle, tx, ty, mirrored, n_sheets), one entry per copy; run() that and the fitness.
    nb::class_<NfpJob>(m, "Job")
        .def(nb::init<const std::vector<int> &, const std::vector<double> &, const std::vector<int> &, const std::vector<int> &,
                      const std::vector<int> &, const std::vector<int> &, const std::vector<double> &,
                      const std::vector<int> &, const std::vector<double> &, const std::vector<int> &,
                      const std::vector<int> &, const std::vector<double> &, double, double>(),
             "part_sizes"_a, "part_xy"_a, "copies"_a, "rotations"_a, "part_hole_counts"_a, "part_hole_sizes"_a, "part_hole_xy"_a,
             "sheet_sizes"_a, "sheet_xy"_a, "sheet_hole_counts"_a, "sheet_hole_sizes"_a, "sheet_hole_xy"_a,
             "spacing"_a, "sheet_spacing"_a)
        .def("run", &NfpJob::run, "params"_a, "options"_a, nb::call_guard<nb::gil_scoped_release>())
        .def("layout", &NfpJob::layout, "Best layout of the running solve.");

    m.def("progress", &nfp_progress, "Generation reached so far.");
    m.def("fitness", &nfp_fitness, "Best fitness so far.");
    m.def("cancel", &nfp_cancel, "Ask the running solve to stop.");

    // pack(...) -> (tx, ty), one entry per part instance
    m.def(
        "pack",
        [](const std::vector<int> &part_vertex_counts, const std::vector<double> &part_xy,
           const std::vector<int> &part_quantities, int columns, double gap_x, double gap_y, double max_width)
        {
            size_t n = 0;
            for (int q : part_quantities) n += static_cast<size_t>(std::max(1, q));
            std::vector<double> tx(n), ty(n), angle(n);
            std::vector<int> sheet_id(n);
            if (n > 0 && nfp_pack(static_cast<int>(part_vertex_counts.size()), ptr(part_vertex_counts), ptr(part_xy),
                                  ptr(part_quantities), columns, gap_x, gap_y, max_width,
                                  tx.data(), ty.data(), angle.data(), sheet_id.data()) < 0)
                throw std::invalid_argument("pack: unusable input");
            return std::make_pair(std::move(tx), std::move(ty));
        },
        "part_vertex_counts"_a, "part_xy"_a, "part_quantities"_a, "columns"_a, "gap_x"_a, "gap_y"_a,
        "max_width"_a,
        "Lay part instances out in rows. max_width > 0 wraps by width, otherwise every `columns` parts.");

    // offset(xy, distance) -> xy of the largest loop, empty when nothing is left
    m.def(
        "offset",
        [](std::vector<double> xy, double distance)
        {
            const int n = static_cast<int>(xy.size() / 2);
            double area = 0.0;
            for (int i = 0; i < n; i++)
            {
                const int j = (i + 1) % n;
                area += xy[2 * i] * xy[2 * j + 1] - xy[2 * j] * xy[2 * i + 1];
            }
            if (area < 0)   // counter-clockwise in, counter-clockwise out
            {
                for (int i = 0; i < n / 2; i++)
                {
                    std::swap(xy[2 * i], xy[2 * (n - 1 - i)]);
                    std::swap(xy[2 * i + 1], xy[2 * (n - 1 - i) + 1]);
                }
            }
            std::vector<double> out(4 * static_cast<size_t>(n) + 16);
            int count = nfp_offset_polygon(n, xy.data(), distance, 2.0, static_cast<int>(out.size() / 2), out.data());
            if (count < -1)
            {
                out.resize(2 * static_cast<size_t>(-count));
                count = nfp_offset_polygon(n, xy.data(), distance, 2.0, -count, out.data());
            }
            out.resize(count > 0 ? 2 * static_cast<size_t>(count) : 0);
            return out;
        },
        "xy"_a, "distance"_a,
        "Offset one closed ring (interleaved x, y): distance > 0 grows it, < 0 shrinks it. Mitred corners.");

    // text_strokes(...) -> (points per stroke, interleaved x,y)
    m.def(
        "text_strokes",
        [](const std::string &text, double height, bool bold, double spacing)
        {
            int points = 0;
            const int strokes = nfp_text_to_polylines(text.c_str(), height, bold ? 1 : 0, spacing, 0, nullptr, 0, nullptr, &points);
            std::vector<int> counts(strokes);
            std::vector<double> xy(2 * static_cast<size_t>(points));
            nfp_text_to_polylines(text.c_str(), height, bold ? 1 : 0, spacing, strokes, counts.data(), points, xy.data(), &points);
            return std::make_pair(std::move(counts), std::move(xy));
        },
        "text"_a, "height"_a, "bold"_a, "spacing"_a,
        "Single-stroke engraving text at the origin.");
}

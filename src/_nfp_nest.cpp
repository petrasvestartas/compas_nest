// nanobind binding of the NFP engine (external/nest/src/opennest_cpp/src/capi/nfp_nest_capi.h), and of the
// geometry helpers in the same library: grid layout, offset, engraving text, cutting lines, labels.
//
// run() releases the GIL, so that other Python threads can call progress(), fitness(), layout() and cancel().
#include <nanobind/nanobind.h>
#include <nanobind/stl/pair.h>
#include <nanobind/stl/string.h>
#include <nanobind/stl/tuple.h>
#include <nanobind/stl/vector.h>

#include <algorithm>
#include <atomic>
#include <cmath>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

#include "capi/nfp_nest_capi.h"
#include "cut_lines.h"
#include "part_labels.h"
#include "regions.hpp"
#include "sheet_layout.h"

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
        enlarged = regions::enlarge(parts, sheets);
    }

    auto run(NfpParams p, NfpOptions options)
    {
        // The engine keeps the layout of the solve before until the next one begins. A call without parts drops it.
        nfp_nest_ex(0, nullptr, nullptr, nullptr, nullptr, nullptr, nullptr, nullptr, 0, nullptr, nullptr, nullptr, nullptr,
                    nullptr, nullptr, nullptr, nullptr, nullptr, nullptr, nullptr, nullptr, nullptr, nullptr);
        // With tryAllRotations the engine leaves the 360 / rotations steps for parts without their own limit. Only the
        // smart rotations are meant to do that, so without them every part gets the general limit as its own. A part
        // that fits no sheet at any of these steps stays free: the engine then looks for an angle at which it fits.
        rotations = job.rotations;
        if (!p.smartRotations)
            for (size_t i = 0; i < rotations.size(); i++)
                if (rotations[i] <= 0 && (p.rotations < 2 || fits_at_a_step(job.parts[i].outer, p.rotations))) rotations[i] = p.rotations;
        begun = true;
        p.spacing = enlarged * spacing;
        p.sheetSpacing = enlarged * engine_sheet_spacing;
        options.structSize = static_cast<int>(sizeof options);
        // the rule of on_core::NestJob, for the layouts of the other interfaces; the engine leaves it out with a strict order
        if (std::clamp(p.placementType, 0, 3) == 1) options.extendedSearch = 1;
        // With exact outlines the engine only uses the curve tolerance to drop points closer than 1 % of it to a
        // straight line. That is a fixed length, too much for parts drawn in metres, so tie it to the smallest part.
        if (p.exactNfp)
            for (const regions::Region &part : job.parts)
                p.curveTolerance = std::min(p.curveTolerance, 1e-3 * regions::extent(part.outer));
        p.curveTolerance *= enlarged;
        // only the engine's rectangle packer reads maxSheets
        const int sheet_count = static_cast<int>(job.sheets.size());
        const int usable = p.maxSheets > 0 ? std::min(p.maxSheets, sheet_count) : sheet_count;
        const int n = job.instance_count();
        std::vector<double> tx(n), ty(n), angle(n);
        std::vector<int> sheet(n, -1), part(n, -1);
        int used = 0;
        double fitness = 0.0;
        const int code = nfp_nest_ex(static_cast<int>(job.parts.size()), ptr(parts.counts), ptr(parts.xy), ptr(job.copies),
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
        if (!begun || nfp_poll_layout(n, tx.data(), ty.data(), angle.data(), sheet.data(), part.data(), &used) <= 0)
            std::fill(sheet.begin(), sheet.end(), -1);
        return read(tx, ty, angle, sheet);
    }

private:
    bool fits_at_a_step(const regions::Ring &ring, int steps) const
    {
        for (int k = 0; k < steps; k++)
        {
            const auto [w, h] = regions::size(ring, 360.0 * k / steps);
            for (const regions::Region &sheet : job.sheets)
            {
                const auto [sheet_w, sheet_h] = regions::size(sheet.outer, 0.0);
                const double room = 1e-6 * std::max(sheet_w, sheet_h) - 2 * engine_sheet_spacing;
                if (w <= sheet_w + room && h <= sheet_h + room) return true;
            }
        }
        return false;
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
                job.place(out, static_cast<int>(i), sheet[k], degrees[k] * radians, tx[k] / enlarged, ty[k] / enlarged, false,
                          begun ? rotations[i] : 0);
        return out.tuple();
    }

    regions::Job job;
    regions::Flat parts, sheets;
    double spacing, engine_sheet_spacing, enlarged = 1.0;
    std::vector<int> rotations;        // steps of every part, 0 = any angle; read() needs them only after `begun`
    std::atomic<bool> begun{false};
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
        .def_rw("extendedSearch", &NfpOptions::extendedSearch)
        .def_rw("skipHoles", &NfpOptions::skipHoles)
        .def_rw("tidy", &NfpOptions::tidy)
        .def_rw("blocks", &NfpOptions::blocks)
        .def_rw("thinOutlines", &NfpOptions::thinOutlines)
        .def_rw("exactFit", &NfpOptions::exactFit);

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

    m.def(
        "sheet_ring",
        [](const std::vector<double> &xy, double distance, bool hole)
        {
            regions::check_ring(xy, "sheet");
            return on_core::sheet_ring(regions::view(xy), distance, hole);
        },
        "xy"_a, "distance"_a, "hole"_a,
        "Outline or hole of a sheet with this margin, empty when nothing is left. Below 0 the sheet gets larger.");

    // sheet_problems(...) -> per sheet 0 usable, 1 nothing is left of the outline, 2 a hole cannot be grown
    m.def(
        "sheet_problems",
        [](const std::vector<std::vector<std::vector<double>>> &sheets, double margin)
        {
            std::vector<int> out;
            for (size_t i = 0; i < sheets.size(); i++)
            {
                for (size_t r = 0; r < sheets[i].size(); r++)
                    regions::check_ring(sheets[i][r], "sheet " + std::to_string(i) + (r ? ": hole " + std::to_string(r - 1) : ": outline"));
                out.push_back(on_core::sheet_problem(sheets[i], margin));
            }
            return out;
        },
        "sheets"_a, "margin"_a,
        "Whether each sheet can be used with this margin: 0 yes, 1 nothing is left of the outline, 2 a hole cannot be grown.");

    // sheets_as_needed(...) -> (sheet it is a copy of, dx, dy) for every sheet
    m.def(
        "sheets_as_needed",
        [](const std::vector<std::vector<std::vector<double>>> &sheets, const std::vector<bool> &open, const std::vector<double> &gaps, double margin,
           const std::vector<double> &part_boxes, const std::vector<int> &copies, bool strict)
        {
            if (sheets.empty() || copies.empty() || open.size() != sheets.size() || gaps.size() != sheets.size() || part_boxes.size() != 2 * copies.size())
                throw std::invalid_argument("sheets_as_needed: unusable input");
            std::vector<std::tuple<int, double, double>> out;
            for (const on_core::SheetCopy &c : on_core::sheets_as_needed(sheets, std::vector<char>(open.begin(), open.end()), gaps, margin,
                                                                         static_cast<int>(copies.size()), part_boxes.data(), copies.data(), strict))
                out.emplace_back(c.sheet, c.dx, c.dy);
            return out;
        },
        "sheets"_a, "open"_a, "gaps"_a, "margin"_a, "part_boxes"_a, "copies"_a, "strict"_a,
        "The sheets as given, then copies of the open ones in turn, enough for all parts.");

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

    // cut_lines(...) -> (points per line, positions of the points in the input, sheet per line, shared pairs,
    //                    (length before, length after, on the sheet edge, travel, tolerance), starts before)
    m.def(
        "cut_lines",
        [](const std::vector<int> &sizes, const std::vector<double> &xy, const std::vector<int> &kinds,
           const std::vector<int> &sheets, double tolerance, bool order)
        {
            size_t points = 0;
            for (int n : sizes) points += static_cast<size_t>(std::max(n, 0));
            if (xy.size() != 2 * points || kinds.size() != sizes.size() || (!sheets.empty() && sheets.size() != sizes.size()))
                throw std::invalid_argument("cut_lines: array sizes do not match");
            on_core::CutReport report;
            const std::vector<on_core::CutLine> lines = on_core::cut_lines(
                static_cast<int>(sizes.size()), sizes.data(), xy.data(), kinds.data(), ptr(sheets), tolerance,
                order ? on_core::CutOrder::Travel : on_core::CutOrder::Input, report);
            std::vector<int> counts, at, on_sheet;
            for (const on_core::CutLine &line : lines)
            {
                counts.push_back(static_cast<int>(line.points.size()));
                at.insert(at.end(), line.points.begin(), line.points.end());
                on_sheet.push_back(line.sheet);
            }
            return std::make_tuple(counts, at, on_sheet, report.shared,
                                   std::make_tuple(report.length_before, report.length_after, report.sheet_edge, report.travel, report.tolerance),
                                   report.starts_before);
        },
        "sizes"_a, "xy"_a, "kinds"_a, "sheets"_a, "tolerance"_a, "order"_a, nb::call_guard<nb::gil_scoped_release>(),
        "Cutting lines in which every shared line comes once. Kinds: 0 closed outline, 1 open line, 2 sheet.");

    // place_labels(...) -> per move (x, y, angle, height): middle of the text box, reading direction in radians, text
    // height; height 0 = no room. Then the text height that was wanted and the smallest one.
    m.def(
        "place_labels",
        [](const std::vector<int> &line_counts, const std::vector<int> &sizes, const std::vector<double> &xy, const std::vector<int> &kinds,
           const std::vector<double> &boxes, double height, double min_height, const std::vector<int> &moved_parts, const std::vector<double> &moves)
        {
            size_t lines = 0, points = 0;
            for (int n : line_counts) lines += static_cast<size_t>(std::max(n, 0));
            for (int n : sizes) points += static_cast<size_t>(std::max(n, 0));
            if (lines != sizes.size() || kinds.size() != sizes.size() || xy.size() != 2 * points || boxes.size() != 2 * line_counts.size() ||
                moves.size() != 6 * moved_parts.size())
                throw std::invalid_argument("place_labels: array sizes do not match");
            std::vector<on_core::LabelPart> parts(line_counts.size());
            size_t line = 0, at = 0;
            for (size_t i = 0; i < parts.size(); i++)
                for (int k = 0; k < line_counts[i]; k++, line++)
                {
                    const size_t to = at + 2 * static_cast<size_t>(std::max(sizes[line], 0));
                    (kinds[line] == 0 ? parts[i].rings : parts[i].markings).emplace_back(xy.begin() + at, xy.begin() + to);
                    at = to;
                }
            if (!(height > 0.0)) height = on_core::label_height(parts);
            min_height = min_height > 0.0 ? std::min(min_height, height) : height / 4;
            std::vector<on_core::Label> labels;
            for (size_t i = 0; i < parts.size(); i++)
                labels.push_back(on_core::place_label(parts[i], {boxes[2 * i], boxes[2 * i + 1]}, height, min_height));
            std::vector<std::tuple<double, double, double, double>> out;
            for (size_t k = 0; k < moved_parts.size(); k++)
            {
                const double *m = &moves[6 * k];
                const on_core::Label l = on_core::move_label(labels.at(moved_parts[k]), m[0], m[1], m[2], m[3], m[4], m[5]);
                out.emplace_back(l.x, l.y, std::atan2(l.dy, l.dx), l.state == on_core::LabelState::Inside ? l.height : 0.0);
            }
            return std::make_tuple(out, height, min_height);
        },
        "line_counts"_a, "sizes"_a, "xy"_a, "kinds"_a, "boxes"_a, "height"_a, "min_height"_a, "moved_parts"_a, "moves"_a,
        "A place for a text inside every part, moved with its copies. Kinds: 0 outline or hole, 1 line to keep clear of.");
}

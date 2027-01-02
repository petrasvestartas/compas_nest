// nanobind binding of the NFP engine (external/nest/src/cpp/nfp/capi/nfp_nest_capi.h), and of the
// geometry helpers in the same library: grid layout, offset, engraving text, cutting lines, labels.
//
// run() releases the GIL, so that other Python threads can call progress(), fitness(), layout() and
// cancel().
#include "job.hpp"

#include <nanobind/stl/array.h>
#include <nanobind/stl/pair.h>
#include <nanobind/stl/string.h>
#include <nanobind/stl/tuple.h>
#include <nanobind/stl/vector.h>

#include <algorithm>
#include <array>
#include <cmath>
#include <memory>
#include <stdexcept>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

#include "capi/nfp_nest_capi.h"
#include "cutting/check_cuts.h"
#include "cutting/cut_lines.h"
#include "cutting/kerf.h"
#include "on_core_capi.h"
#include "cutting/part_labels.h"
#include "geometry/ring_math.h"
#include "job/sheet_layout.h"

using namespace nb::literals;
using rings::ptr;

// attempts: complete searches, 0 = the core decides. any_sheet_order: the largest sheets first are
// tried as well.
static std::pair<solve::Layout, double> run(
    solve::Job& job,
    const NfpParams& engine,
    const NfpOptions& options,
    int max_sheets,
    int attempts,
    bool any_sheet_order,
    bool fewer_sheets
) {
    on_nest_options o = job.options(ON_SOLVER_NFP);
    NfpParams own = engine;

    if (own.rotations <= 0)
        own.rotations = 8; // 0: the solver chooses, and the search of fewer_sheets takes any angle

    o.rotations = std::max(0, engine.rotations);
    o.edge_angles = engine.smartRotations;
    o.placement = std::clamp(engine.placementType, 0, 3);
    o.seed = engine.seed;
    o.use_holes = !options.skipHoles;
    o.order = options.inputOrder;
    o.tidy = options.tidy;
    o.max_sheets = max_sheets;
    o.attempts = attempts;
    o.sheet_order = any_sheet_order;
    o.fewer_sheets = fewer_sheets;
    o.time_limit = engine.timeBudgetSecs;
    job.nest.engine_own = {};
    job.nest.engine_own.nfp = &own;
    job.nest.engine_own.nfp_options = &options;
    solve::Layout layout = job.run(o);

    return {std::move(layout), job.nest.fitness()};
}

static std::vector<std::vector<on_core::Point2a>> points_of(
    const std::vector<std::vector<double>>& rings
) {
    std::vector<std::vector<on_core::Point2a>> out;

    for (const std::vector<double>& ring : rings) {
        out.emplace_back();

        for (size_t i = 0; i + 1 < ring.size(); i += 2)
            out.back().push_back({ring[i], ring[i + 1]});
    }

    return out;
}

// The way of a leaning tool around a plate, through the C functions of the core.
class ToolPath {
public:
    using Rings = std::vector<std::vector<double>>;
    using Move = std::tuple<int, bool, std::vector<double>>;

    ToolPath(
        const Rings& below,
        const Rings& above,
        double thickness,
        double diameter,
        double through,
        double tolerance
    ) {
        std::vector<int> sizes;
        std::vector<double> low;
        std::vector<double> high;

        for (const std::vector<double>& ring : below) {
            sizes.push_back(static_cast<int>(ring.size() / 2));
            low.insert(low.end(), ring.begin(), ring.end());
        }

        for (const std::vector<double>& ring : above)
            high.insert(high.end(), ring.begin(), ring.end());

        if (low.size() != high.size())
            throw std::invalid_argument("both faces need the same number of points");

        path_.reset(on_tool_path_create(
            static_cast<int>(sizes.size()),
            sizes.data(),
            low.data(),
            high.data(),
            thickness,
            diameter,
            through,
            tolerance
        ));
        const std::string error = on_tool_path_error(path_.get());

        if (!error.empty())
            throw std::invalid_argument(error);

        on_tool_path_counts(path_.get(), counts_);
    }

    Rings room() const {
        std::vector<int> sizes(counts_[2]);
        std::vector<double> xy(2 * static_cast<size_t>(counts_[3]));
        on_tool_path_room(path_.get(), sizes.data(), xy.data());
        Rings out;
        std::vector<double>::const_iterator from = xy.begin();

        for (int size : sizes) {
            out.emplace_back(from, from + 2 * size);
            from += 2 * size;
        }

        return out;
    }

    // at: the matrix and the move of the plate, m00 m01 m10 m11 x y z. Six numbers for a pose.
    std::vector<Move> moves(const std::array<double, 7>& at) const {
        const on_placement place{at[0],
            at[1],
            at[2],
            at[3],
            at[4],
            at[5],
            at[6]};
        std::vector<int> rings(counts_[0]);
        std::vector<int> joined(counts_[0]);
        std::vector<int> sizes(counts_[0]);
        std::vector<double> poses(6 * static_cast<size_t>(counts_[1]));
        on_tool_path_moves(
            path_.get(),
            &place,
            rings.data(),
            joined.data(),
            sizes.data(),
            poses.data()
        );
        std::vector<Move> out;
        std::vector<double>::const_iterator from = poses.begin();

        for (size_t i = 0; i < rings.size(); ++i) {
            out.emplace_back(
                rings[i], joined[i] != 0, std::vector<double>(from, from + 6 * sizes[i])
            );
            from += 6 * sizes[i];
        }

        return out;
    }

private:
    struct Destroy {
        void operator()(on_tool_path* path) const {
            on_tool_path_destroy(path);
        }
    };

    std::unique_ptr<on_tool_path, Destroy> path_;
    int counts_[4] = {}; // moves, poses, rings and points of the room
};

NB_MODULE(_nfp_nest, m) {
    m.doc() = "NFP and genetic-algorithm engine (nfp_nest).";
    on_core::set_engines(solve::engines());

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

    solve::bind(m).def(
        "run",
        &run,
        "params"_a,
        "options"_a,
        "max_sheets"_a,
        "attempts"_a,
        "any_sheet_order"_a,
        "fewer_sheets"_a,
        nb::call_guard<nb::gil_scoped_release>()
    );

    m.def("progress", &nfp_progress, "Generation reached so far.");
    m.def("fitness", &nfp_fitness, "Best fitness so far.");

    // pack(...) -> (tx, ty), one entry per part instance
    m.def(
        "pack",
        [](const std::vector<int>& part_vertex_counts,
            const std::vector<double>& part_xy,
            const std::vector<int>& part_quantities,
            int columns,
            double gap_x,
            double gap_y,
            double max_width) {
            size_t n = 0;

            for (int q : part_quantities)
                n += static_cast<size_t>(std::max(1, q));

            std::vector<double> tx(n), ty(n), angle(n);
            std::vector<int> sheet_id(n);

            if (n > 0 && nfp_pack(
                             static_cast<int>(part_vertex_counts.size()),
                             ptr(part_vertex_counts),
                             ptr(part_xy),
                             ptr(part_quantities),
                             columns,
                             gap_x,
                             gap_y,
                             max_width,
                             tx.data(),
                             ty.data(),
                             angle.data(),
                             sheet_id.data()
                         ) < 0)
                throw std::invalid_argument("pack: unusable input");

            return std::make_pair(std::move(tx), std::move(ty));
        },
        "part_vertex_counts"_a,
        "part_xy"_a,
        "part_quantities"_a,
        "columns"_a,
        "gap_x"_a,
        "gap_y"_a,
        "max_width"_a,
        "Lay part instances out in rows. max_width > 0 wraps by width, otherwise every `columns` parts."
    );

    // offset(xy, distance) -> xy of the largest loop, empty when nothing is left
    m.def(
        "offset",
        [](std::vector<double> xy, double distance) {
            const int n = static_cast<int>(xy.size() / 2);
            double area = 0.0;

            for (int i = 0; i < n; i++) {
                const int j = (i + 1) % n;
                area += xy[2 * i] * xy[2 * j + 1] - xy[2 * j] * xy[2 * i + 1];
            }

            if (area < 0) // counter-clockwise in, counter-clockwise out
            {
                for (int i = 0; i < n / 2; i++) {
                    std::swap(xy[2 * i], xy[2 * (n - 1 - i)]);
                    std::swap(xy[2 * i + 1], xy[2 * (n - 1 - i) + 1]);
                }
            }

            std::vector<double> out(4 * static_cast<size_t>(n) + 16);
            int count = nfp_offset_polygon(
                n,
                xy.data(),
                distance,
                2.0,
                static_cast<int>(out.size() / 2),
                out.data()
            );

            if (count < -1) {
                out.resize(2 * static_cast<size_t>(-count));
                count = nfp_offset_polygon(
                    n,
                    xy.data(),
                    distance,
                    2.0,
                    -count,
                    out.data()
                );
            }

            out.resize(count > 0 ? 2 * static_cast<size_t>(count) : 0);

            return out;
        },
        "xy"_a,
        "distance"_a,
        "Offset one closed ring (interleaved x, y): distance > 0 grows it, < 0 shrinks it. Mitred corners."
    );

    m.def(
        "sheet_ring",
        [](const std::vector<double>& xy, double distance, bool hole) {
            rings::check(xy, "sheet");
            return on_core::sheet_ring(
                {static_cast<int>(xy.size() / 2), xy.data()}, distance, hole
            );
        },
        "xy"_a,
        "distance"_a,
        "hole"_a,
        "Outline or hole of a sheet with this margin, empty when nothing is left. Below 0 the sheet gets larger."
    );

    // sheet_problems(...) -> per sheet 0 usable, 1 nothing is left of the outline, 2 a hole cannot
    // be grown
    m.def(
        "sheet_problems",
        [](const std::vector<std::vector<std::vector<double>>>& sheets, double margin) {
            std::vector<int> out;

            for (size_t i = 0; i < sheets.size(); i++) {
                for (size_t r = 0; r < sheets[i].size(); r++)
                    rings::check(
                        sheets[i][r], "sheet " + std::to_string(i) +
                                          (r ? ": hole " + std::to_string(r - 1) : ": outline")
                    );

                out.push_back(on_core::sheet_problem(sheets[i], margin));
            }

            return out;
        },
        "sheets"_a,
        "margin"_a,
        "Whether each sheet can be used with this margin: 0 yes, 1 nothing is left of the outline, 2 a hole cannot be grown."
    );

    // sheets_as_needed(...) -> (sheet it is a copy of, dx, dy) for every sheet
    m.def(
        "sheets_as_needed",
        [](const std::vector<std::vector<std::vector<double>>>& sheets,
            const std::vector<bool>& open,
            const std::vector<double>& gaps,
            double margin,
            const std::vector<double>& part_boxes,
            const std::vector<int>& copies,
            bool strict) {
            if (sheets.empty() || copies.empty() || open.size() != sheets.size() ||
                gaps.size() != sheets.size() || part_boxes.size() != 2 * copies.size())
                throw std::invalid_argument("sheets_as_needed: unusable input");

            std::vector<std::tuple<int, double, double>> out;

            for (const on_core::SheetCopy& c : on_core::sheets_as_needed(
                     sheets,
                     std::vector<char>(open.begin(), open.end()),
                     gaps,
                     margin,
                     static_cast<int>(copies.size()),
                     part_boxes.data(),
                     copies.data(),
                     strict
                 ))
                out.emplace_back(c.sheet, c.dx, c.dy);

            return out;
        },
        "sheets"_a,
        "open"_a,
        "gaps"_a,
        "margin"_a,
        "part_boxes"_a,
        "copies"_a,
        "strict"_a,
        "The sheets as given, then copies of the open ones in turn, enough for all parts."
    );

    // text_strokes(...) -> (points per stroke, interleaved x,y)
    m.def(
        "text_strokes",
        [](const std::string& text,
            double height,
            bool bold,
            double spacing) {
            int points = 0;
            const int strokes = nfp_text_to_polylines(
                text.c_str(),
                height,
                bold ? 1 : 0,
                spacing,
                0,
                nullptr,
                0,
                nullptr,
                &points
            );
            std::vector<int> counts(strokes);
            std::vector<double> xy(2 * static_cast<size_t>(points));
            nfp_text_to_polylines(
                text.c_str(),
                height,
                bold ? 1 : 0,
                spacing,
                strokes,
                counts.data(),
                points,
                xy.data(),
                &points
            );

            return std::make_pair(std::move(counts), std::move(xy));
        },
        "text"_a,
        "height"_a,
        "bold"_a,
        "spacing"_a,
        "Single-stroke engraving text at the origin."
    );

    // cut_lines(...) -> (points per line, positions of the points in the input, sheet per line,
    // shared pairs,
    //                    (length before, length after, on the sheet edge, travel, tolerance), starts before)
    m.def(
        "cut_lines",
        [](const std::vector<int>& sizes,
            const std::vector<double>& xy,
            const std::vector<int>& kinds,
            const std::vector<int>& sheets,
            double tolerance,
            bool order) {
            size_t points = 0;

            for (int n : sizes)
                points += static_cast<size_t>(std::max(n, 0));

            if (xy.size() != 2 * points || kinds.size() != sizes.size() ||
                (!sheets.empty() && sheets.size() != sizes.size()))
                throw std::invalid_argument("cut_lines: array sizes do not match");

            on_core::CutReport report;
            const std::vector<on_core::CutLine> lines = on_core::cut_lines(
                static_cast<int>(sizes.size()),
                sizes.data(),
                xy.data(),
                kinds.data(),
                ptr(sheets),
                tolerance,
                order ? on_core::CutOrder::Travel : on_core::CutOrder::Input,
                report
            );
            std::vector<int> counts, at, on_sheet;

            for (const on_core::CutLine& line : lines) {
                counts.push_back(static_cast<int>(line.points.size()));
                at.insert(at.end(), line.points.begin(), line.points.end());
                on_sheet.push_back(line.sheet);
            }

            return std::make_tuple(
                counts,
                at,
                on_sheet,
                report.shared,
                std::make_tuple(
                    report.length_before,
                    report.length_after,
                    report.sheet_edge,
                    report.travel,
                    report.tolerance
                ),
                report.starts_before
            );
        },
        "sizes"_a,
        "xy"_a,
        "kinds"_a,
        "sheets"_a,
        "tolerance"_a,
        "order"_a,
        nb::call_guard<nb::gil_scoped_release>(),
        "Cutting lines in which every shared line comes once. Kinds: 0 closed outline, 1 open line, 2 sheet."
    );

    // kerf_room(kerf, spacing, margin) -> spacing and margin with room for the tool
    m.def(
        "kerf_room",
        [](double kerf, double spacing, double margin) {
            std::string text;

            if (kerf > 0)
                on_core::kerf_room(
                    kerf,
                    spacing,
                    margin,
                    text
                );

            return std::make_pair(spacing, margin);
        },
        "kerf"_a,
        "spacing"_a,
        "margin"_a,
        "Spacing and margin with room for the tool: at least the kerf, and half of it."
    );

    // kerf_lines(...) -> (points per line, xy, polyline each line comes from, kinds, state per
    // polyline, tolerance for cut_lines, places too close)
    m.def(
        "kerf_lines",
        [](const std::vector<int>& sizes,
            const std::vector<double>& xy,
            const std::vector<int>& kinds,
            const std::vector<int>& sheets,
            double kerf) {
            size_t points = 0;

            for (int n : sizes)
                points += static_cast<size_t>(std::max(n, 0));

            if (xy.size() != 2 * points || kinds.size() != sizes.size() ||
                (!sheets.empty() && sheets.size() != sizes.size()))
                throw std::invalid_argument("kerf_lines: array sizes do not match");

            on_core::KerfReport report;
            std::vector<int> counts, sources, kind;
            std::vector<double> path;

            for (const on_core::KerfPolyline& line : on_core::kerf_polylines(
                     static_cast<int>(sizes.size()),
                     sizes.data(),
                     xy.data(),
                     kinds.data(),
                     ptr(sheets),
                     kerf,
                     report
                 )) {
                counts.push_back(static_cast<int>(line.xy.size() / 2));
                sources.push_back(line.source);
                kind.push_back(static_cast<int>(line.kind));
                path.insert(path.end(), line.xy.begin(), line.xy.end());
            }

            int close = 0;

            for (const on_core::KerfGap& gap : report.gaps)
                close += gap.tight(kerf);

            return std::make_tuple(
                counts,
                path,
                sources,
                kind,
                report.states,
                report.tolerance,
                close
            );
        },
        "sizes"_a,
        "xy"_a,
        "kinds"_a,
        "sheets"_a,
        "kerf"_a,
        nb::call_guard<nb::gil_scoped_release>(),
        "The path of a tool as wide as the kerf around the outlines and in the holes."
    );

    // place_labels(...) -> per move (x, y, angle, height): middle of the text box, reading
    // direction in radians, text height; height 0 = no room. Then the text height that was wanted
    // and the smallest one.
    m.def(
        "place_labels",
        [](const std::vector<int>& line_counts,
            const std::vector<int>& sizes,
            const std::vector<double>& xy,
            const std::vector<int>& kinds,
            const std::vector<double>& boxes,
            double height,
            double min_height,
            const std::vector<int>& moved_parts,
            const std::vector<double>& moves) {
            size_t lines = 0;
            size_t points = 0;

            for (int n : line_counts)
                lines += static_cast<size_t>(std::max(n, 0));

            for (int n : sizes)
                points += static_cast<size_t>(std::max(n, 0));

            if (lines != sizes.size() || kinds.size() != sizes.size() || xy.size() != 2 * points ||
                boxes.size() != 2 * line_counts.size() || moves.size() != 6 * moved_parts.size())
                throw std::invalid_argument("place_labels: array sizes do not match");

            std::vector<on_core::LabelPart> parts(line_counts.size());
            size_t line = 0;
            size_t at = 0;

            for (size_t i = 0; i < parts.size(); i++)
                for (int k = 0; k < line_counts[i]; k++, line++) {
                    const size_t to = at + 2 * static_cast<size_t>(std::max(sizes[line], 0));
                    (kinds[line] == 0 ? parts[i].rings : parts[i].markings)
                        .emplace_back(xy.begin() + at, xy.begin() + to);
                    at = to;
                }

            if (!(height > 0.0))
                height = on_core::label_height(parts);

            if (min_height > 0.0)
                min_height = std::min(min_height, height);
            else
                min_height = height / 4;

            std::vector<on_core::Label> labels;

            for (size_t i = 0; i < parts.size(); i++)
                labels.push_back(
                    on_core::place_label(
                        parts[i], {boxes[2 * i], boxes[2 * i + 1]},
                        height,
                        min_height
                    )
                );

            std::vector<std::tuple<double, double, double, double>> out;

            for (size_t k = 0; k < moved_parts.size(); k++) {
                const double* m = &moves[6 * k];
                const on_core::Label l = on_core::move_label(
                    labels.at(moved_parts[k]),
                    m[0],
                    m[1],
                    m[2],
                    m[3],
                    m[4],
                    m[5]
                );
                out.emplace_back(
                    l.x,
                    l.y,
                    std::atan2(l.dy, l.dx),
                    l.state == on_core::LabelState::Inside ? l.height : 0.0
                );
            }

            return std::make_tuple(out, height, min_height);
        },
        "line_counts"_a,
        "sizes"_a,
        "xy"_a,
        "kinds"_a,
        "boxes"_a,
        "height"_a,
        "min_height"_a,
        "moved_parts"_a,
        "moves"_a,
        "A place for a text inside every part, moved with its copies. Kinds: 0 outline or hole, 1 line to keep clear of."
    );

    // check_cuts(...) -> per finding (kind, (level, part, copy, other part, other copy, sheet,
    // ring, edge, count), on the sheet, x, y, amount, text), summary
    using Rings = std::vector<std::vector<double>>;
    // name, rings, engravings, grain, one way, copies, rings of the upper face, thickness
    using Drawn = std::tuple<std::string, Rings, Rings, double, bool, int, Rings, double>;
    using Numbers = std::tuple<int, int, int, int, int, int, int, int, int>;
    m.def(
        "check_cuts",
        [](const std::vector<std::pair<Rings, double>>& sheets,
            const std::vector<Drawn>& parts,
            const std::vector<std::tuple<int, int, std::vector<double>>>& placed,
            const Rings& lines,
            double kerf,
            double tolerance,
            int first_number) {
            on_core::CheckInput in;
            in.lines = lines;
            in.kerf = kerf;
            in.tolerance = tolerance;
            in.first_number = first_number;

            for (const auto& [rings, grain] : sheets)
                in.sheets.push_back({rings, grain});

            for (const auto& [name, rings, marks, grain, one_way, copies, above, thickness] :
                parts) {
                on_core::CheckPart part;
                part.name = name;
                part.rings = rings;
                part.marks = marks;
                part.grain = grain;
                part.one_way = one_way;
                part.copies = copies;

                if (!above.empty()) {
                    part.below = points_of(rings);
                    part.above = points_of(above);
                    part.thickness = thickness;
                }

                in.parts.push_back(std::move(part));
            }

            for (const auto& [part, sheet, m] : placed) {
                if (part < 0 || part >= static_cast<int>(parts.size()) ||
                    sheet >= static_cast<int>(sheets.size()) || m.size() != 6)
                    throw std::invalid_argument(
                        "check_cuts: a placement names a part or sheet that is not there"
                    );

                in.placed.push_back(
                    {part, sheet,
                        {m[0],
                            m[1],
                            m[2],
                            m[3],
                            m[4],
                            m[5],
                            0.0}}
                );
            }

            const on_core::CheckResult result = on_core::check_cuts(in);
            std::vector<std::tuple<int, Numbers, bool, double, double, double, std::string>> out;

            for (const on_core::Finding& f : result.findings)
                out.emplace_back(
                    f.kind,
                    Numbers{f.level,
                        f.part,
                        f.copy,
                        f.other_part,
                        f.other_copy,
                        f.sheet,
                        f.ring,
                        f.edge,
                        f.count},
                    f.placed,
                    f.x,
                    f.y,
                    f.amount,
                    f.text
                );

            return std::make_pair(std::move(out), result.summary);
        },
        "sheets"_a,
        "parts"_a,
        "placed"_a,
        "lines"_a,
        "kerf"_a,
        "tolerance"_a,
        "first_number"_a,
        nb::call_guard<nb::gil_scoped_release>(),
        "What would go wrong when a nest is cut."
    );

    nb::class_<ToolPath>(m, "ToolPath", "The way of a leaning tool around a plate.")
        .def(
            nb::init<const Rings&, const Rings&, double, double, double, double>(),
            "below"_a,
            "above"_a,
            "thickness"_a,
            "diameter"_a,
            "through"_a,
            "tolerance"_a
        )
        .def("room", &ToolPath::room, "The rings to nest.")
        .def(
            "moves",
            &ToolPath::moves,
            "at"_a,
            "Per move its ring, joined, and six numbers a pose."
        );
}

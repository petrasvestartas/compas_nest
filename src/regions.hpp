// Parts and sheets on their way into an engine and back, shared by the solver bindings.
//
// Python hands over flat arrays: rings as interleaved x, y, parts in world coordinates, sheets relative to the
// lower left corner of their bounding box. Here the clearances are applied, and every ring is moved close to the
// origin, because the engines lose precision far away from it (the collision engine computes in 32-bit floats).
#pragma once

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <functional>
#include <limits>
#include <mutex>
#include <optional>
#include <set>
#include <stdexcept>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

#include "clearance.h"
#include "nest_job.h"
#include "ring_math.h"
#include "sheet_layout.h"
#include "tidy_layout.h"

namespace regions {

using Ring = std::vector<double>;
struct Region { Ring outer; std::vector<Ring> holes; };
struct Point { double x = 0.0, y = 0.0; };
using Pose = on_core::TidyCopy;   // where the engine puts a copy of a moved part on a moved sheet; group = part

inline const int *ptr(const std::vector<int> &v) { return v.empty() ? nullptr : v.data(); }
inline const double *ptr(const std::vector<double> &v) { return v.empty() ? nullptr : v.data(); }

// The flat arrays of all parts or all sheets.
struct Flat
{
    std::vector<int> counts;
    std::vector<double> xy;
    std::vector<int> hole_counts, hole_sizes;
    std::vector<double> hole_xy;

    void add(const Region &r)
    {
        counts.push_back(static_cast<int>(r.outer.size() / 2));
        xy.insert(xy.end(), r.outer.begin(), r.outer.end());
        hole_counts.push_back(static_cast<int>(r.holes.size()));
        for (const Ring &h : r.holes)
        {
            hole_sizes.push_back(static_cast<int>(h.size() / 2));
            hole_xy.insert(hole_xy.end(), h.begin(), h.end());
        }
    }
};

// These engines have tolerances meant for millimetres, so they see a model drawn in metres or inches larger.
// Returns how many times; sheets must lie in their own corners.
inline double enlarge(Flat &parts, Flat &sheets)
{
    const double times = on_core::nfp_enlargement(sheets.xy);
    for (auto *xy : {&parts.xy, &parts.hole_xy, &sheets.xy, &sheets.hole_xy})
        for (double &v : *xy) v *= times;
    return times;
}

inline void check_ring(const Ring &r, const std::string &name)
{
    if (r.size() < 6) throw std::invalid_argument(name + " needs at least three points");
    if (!std::all_of(r.begin(), r.end(), [](double v) { return std::isfinite(v); }))
        throw std::invalid_argument(name + " has a coordinate that is not a number");
}

inline std::vector<Region> read(const Flat &in, const std::string &what)
{
    if (in.hole_counts.size() != in.counts.size()) throw std::invalid_argument(what + ": one hole count per outline is needed");
    size_t at = 0, hole = 0, hole_at = 0;
    const auto take = [&](const std::vector<double> &xy, size_t &from, int n, const std::string &name) {
        if (n < 3) throw std::invalid_argument(name + " needs at least three points");
        const size_t to = from + 2 * static_cast<size_t>(n);
        if (to > xy.size()) throw std::invalid_argument(name + ": coordinates are missing");
        Ring r(xy.begin() + from, xy.begin() + to);
        from = to;
        check_ring(r, name);
        return r;
    };
    std::vector<Region> out;
    for (size_t i = 0; i < in.counts.size(); i++)
    {
        const std::string name = what + " " + std::to_string(i);
        Region r{take(in.xy, at, in.counts[i], name + ": outline"), {}};
        for (int h = 0; h < in.hole_counts[i]; h++, hole++)
        {
            if (hole >= in.hole_sizes.size()) throw std::invalid_argument(name + ": hole sizes are missing");
            r.holes.push_back(take(in.hole_xy, hole_at, in.hole_sizes[hole], name + ": hole " + std::to_string(h)));
        }
        out.push_back(std::move(r));
    }
    return out;
}

// Width and height of the bounding box after a rotation
inline std::pair<double, double> size(const Ring &r, double degrees)
{
    const double a = degrees * 3.14159265358979323846 / 180.0, c = std::cos(a), s = std::sin(a);
    double x0 = std::numeric_limits<double>::max(), x1 = -x0, y0 = x0, y1 = -x0;
    for (size_t i = 0; i < r.size(); i += 2)
    {
        const double x = r[i] * c - r[i + 1] * s, y = r[i] * s + r[i + 1] * c;
        x0 = std::min(x0, x), x1 = std::max(x1, x);
        y0 = std::min(y0, y), y1 = std::max(y1, y);
    }
    return {x1 - x0, y1 - y0};
}

// Diagonal of the bounding box
inline double extent(const Ring &r)
{
    const auto [w, h] = size(r, 0.0);
    return std::hypot(w, h);
}

inline on_core::RingView view(const Ring &r) { return {static_cast<int>(r.size() / 2), r.data()}; }

inline std::pair<Point, Point> box(const Ring &r)
{
    Point lo{r[0], r[1]}, hi = lo;
    for (size_t i = 0; i < r.size(); i += 2)
    {
        lo = {std::min(lo.x, r[i]), std::min(lo.y, r[i + 1])};
        hi = {std::max(hi.x, r[i]), std::max(hi.y, r[i + 1])};
    }
    return {lo, hi};
}

inline void move(Region &r, Point by)
{
    const auto shift = [by](Ring &ring) { for (size_t i = 0; i < ring.size(); i += 2) { ring[i] += by.x; ring[i + 1] += by.y; } };
    shift(r.outer);
    for (Ring &h : r.holes) shift(h);
}

// ---- clearance ---------------------------------------------------------------------------------------

// Parts grow by half the spacing, holes shrink by it: parts end up between 1 and 1.02 times the spacing apart.
inline void grow_part(Region &part, double spacing, const std::string &what)
{
    if (!(spacing > 0.0)) return;
    part.outer = on_core::clearance_ring(view(part.outer), 0.5 * spacing, false);
    if (part.outer.empty()) throw std::invalid_argument(what + ": outline has no area");
    std::vector<Ring> holes;
    for (const Ring &h : part.holes)
    {
        Ring smaller = on_core::clearance_ring(view(h), 0.5 * spacing, true);
        if (!smaller.empty()) holes.push_back(std::move(smaller));   // otherwise nothing fits into it
    }
    part.holes = std::move(holes);
}

// Moves a ring towards the parts by e, or less: where the ring has a corner that points at the parts, moving both
// sides by e would let a grown part come closer to the corner than the clearance. The step is reduced until every
// old corner is within e of the new ring.
inline Ring approach(const Ring &ring, double e, bool shrink)
{
    for (double f = 1.0; f > 0.01; f *= 0.95)
    {
        Ring moved = on_core::offset_ring(view(ring), f * e, shrink, 0.0);
        if (moved.empty()) continue;
        double worst = 0.0, edge = 0.0;
        for (size_t i = 0; i < ring.size(); i += 2)
            worst = std::max(worst, on_core::dist_to_ring(view(moved), ring[i], ring[i + 1], edge));
        if (worst <= e * (1.0 + 1e-6)) return moved;
    }
    return ring;
}

// Sheets keep parts that have already grown by half the spacing `edge` away from outline and holes.
inline void inset_sheet(Region &sheet, double spacing, double edge, const std::string &what)
{
    const double d = edge - 0.5 * spacing;
    if (std::fabs(d) <= 1e-9 * std::max(edge, spacing)) return;
    if (d < 0.0)
    {
        sheet.outer = approach(sheet.outer, -d, false);
        for (Ring &h : sheet.holes) h = approach(h, -d, true);
        return;
    }
    sheet.outer = on_core::offset_ring(view(sheet.outer), d, true, 0.0);
    if (sheet.outer.empty()) throw std::invalid_argument(what + ": no area is left inside the edge spacing");
    for (Ring &h : sheet.holes)
    {
        h = on_core::offset_ring(view(h), d, false, 0.0);
        if (h.empty()) throw std::invalid_argument(what + ": a hole has no area");
    }
}

// The free places the finish may fill with this order of the parts: 0 off, 1 loose, 2 strict. The rule of C# and C++.
inline on_core::TidyFill free_places(int order)
{
    return order == 0 ? on_core::TidyFill::any : order == 1 ? on_core::TidyFill::earlier : on_core::TidyFill::own;
}

// ---- parts and sheets of one solve -------------------------------------------------------------------

// The engines count angles in single precision. A part with a limit gets the multiple of its step that is meant, any part the
// quarter turn it is next to, as in on_core::NestJob.
inline double exact_angle(double angle, int steps)
{
    const double turn = 2.0 * 3.14159265358979323846;
    const auto snap = [&](int n, double reach) {
        const double meant = std::round(angle * n / turn) * turn / n, off = std::fabs(meant - angle);
        if (off > 1e-13 && off < reach) angle = meant + 0.0;
    };
    if (steps > 0) snap(steps, 1e-5);
    else snap(4, 1.4e-8);
    return angle;
}

struct Layout   // one entry per copy, copies of a part next to each other; sheet -1 = not placed
{
    std::vector<int> part, sheet;
    std::vector<double> angle, tx, ty;   // radians; relative to the lower left corner of the sheet
    std::vector<int> mirrored;           // empty = none

    int sheets_used() const
    {
        std::set<int> used(sheet.begin(), sheet.end());
        used.erase(-1);
        return static_cast<int>(used.size());
    }
    auto tuple() const { return std::make_tuple(part, sheet, angle, tx, ty, mirrored, sheets_used()); }
};

class Job
{
public:
    std::vector<Region> parts, sheets;
    std::vector<int> copies, rotations;

    Job(const Flat &part_rings, std::vector<int> copies_, std::vector<int> rotations_, const Flat &sheet_rings)
        : parts(read(part_rings, "part")), sheets(read(sheet_rings, "sheet")),
          copies(std::move(copies_)), rotations(std::move(rotations_))
    {
        if (parts.empty()) throw std::invalid_argument("there are no parts");
        if (sheets.empty()) throw std::invalid_argument("there are no sheets");
        if (copies.size() != parts.size() || rotations.size() != parts.size())
            throw std::invalid_argument("one number of copies and one rotation limit per part are needed");
        for (const Region &p : parts) firsts.push_back({p.outer[0], p.outer[1]});
        corners.assign(sheets.size(), {});
        drawn = parts;
    }

    // Clearance of the engines that do not know spacing themselves.
    void apply_clearance(double spacing, double edge)
    {
        gap = spacing;
        for (size_t i = 0; i < parts.size(); i++) grow_part(parts[i], spacing, "part " + std::to_string(i));
        for (size_t i = 0; i < sheets.size(); i++) inset_sheet(sheets[i], spacing, edge, "sheet " + std::to_string(i));
    }

    // Moves every part to its first point and every sheet to its lower left corner.
    void localise()
    {
        for (size_t i = 0; i < parts.size(); i++)
            for (Region *r : {&parts[i], &drawn[i]}) move(*r, {-firsts[i].x, -firsts[i].y});
        for (size_t i = 0; i < sheets.size(); i++)
        {
            corners[i] = box(sheets[i].outer).first;
            move(sheets[i], {-corners[i].x, -corners[i].y});
        }
    }

    int instance_count() const
    {
        int n = 0;
        for (int c : copies) n += c;
        return n;
    }

    // Puts a pose found for the moved part and sheet in terms of the geometry as it was given. steps: equal steps by which
    // a part without its own limit may turn, 0 = any angle.
    void place(Layout &out, int part, int sheet, double angle, double tx, double ty, bool mirrored = false, int steps = 0) const
    {
        out.part.push_back(part);
        if (sheet < 0 || sheet >= static_cast<int>(sheets.size()))
        {
            out.sheet.push_back(-1);
            for (auto *v : {&out.angle, &out.tx, &out.ty}) v->push_back(0.0);
            return;
        }
        angle = exact_angle(angle, rotations[part] > 0 ? rotations[part] : steps);
        const double c = std::cos(angle), s = std::sin(angle);
        const Point f{mirrored ? -firsts[part].x : firsts[part].x, firsts[part].y};
        out.sheet.push_back(sheet);
        out.angle.push_back(angle);
        out.tx.push_back(tx + corners[sheet].x - (c * f.x - s * f.y));
        out.ty.push_back(ty + corners[sheet].y - (s * f.x + c * f.y));
    }

    void place(Layout &out, const Pose &at, int steps = 0) const { place(out, at.group, at.sheet, at.angle, at.tx, at.ty, at.mirrored, steps); }

    // The tidy finish of the OpenNest core for engines that have none: loose parts edge to edge, equal parts in pairs.
    // steps: equal steps by which parts without their own limit may turn, 0 = any angle. fill_holes: parts may move
    // into the holes of others. fill: which free places of other sheets parts may take, see free_places(). free_sheets: parts
    // left out may also go to sheets nothing lies on. sheet_limit: so many sheets may be used. As on_core::NestJob::tidy.
    void tidy(std::vector<Pose> &at, int steps, bool fill_holes, on_core::TidyFill fill, bool free_sheets, int sheet_limit,
              const std::atomic<bool> &stop) const
    {
        const auto rings = [](const Region &r, bool holes) {
            std::vector<Ring> all{r.outer};
            if (holes) all.insert(all.end(), r.holes.begin(), r.holes.end());
            return all;
        };
        std::vector<on_core::TidyGroup> shapes;
        for (size_t i = 0; i < drawn.size(); i++)
            shapes.push_back({rings(drawn[i], fill_holes), rotations[i] > 0 ? rotations[i] : steps});
        std::vector<on_core::TidySheet> on;
        int last = 0;
        for (const Pose &pose : at) last = std::max(last, pose.sheet);
        const bool open = free_sheets && std::any_of(at.begin(), at.end(), [](const Pose &pose) { return pose.sheet < 0; });
        for (int i = 0; i < (open ? sheet_limit : last + 1); i++) on.push_back({rings(sheets[i], true)});
        on_core::TidySettings settings;
        settings.gap = gap;
        settings.edge_gap = 0.5 * gap;   // the sheets already have the rest of the edge distance taken off
        settings.fill = fill;
        settings.stopped = [&stop] { return stop.load(); };
        on_core::tidy_layout(shapes, on, at, settings);
    }

private:
    std::vector<Point> firsts, corners;
    std::vector<Region> drawn;   // the parts without clearance
    double gap = 0.0;
};

// ---- the job of the OpenNest core --------------------------------------------------------------------

// Outline and holes as on_core::NestJob takes them.
inline std::vector<std::vector<on_core::Point3>> closed_rings(const Region &region, bool holes = true)
{
    const auto closed = [](const Ring &ring) {
        std::vector<on_core::Point3> out;
        for (size_t i = 0; i < ring.size(); i += 2) out.push_back({ring[i], ring[i + 1], 0.0});
        out.push_back(out.front());
        return out;
    };
    std::vector<std::vector<on_core::Point3>> out{closed(region.outer)};
    if (holes) for (const Ring &hole : region.holes) out.push_back(closed(hole));
    return out;
}

// Poses of all copies as columns: part, sheet, angle, tx, ty. This is how they go from one module to another.
using Poses = std::tuple<std::vector<int>, std::vector<int>, std::vector<double>, std::vector<double>, std::vector<double>>;

// ExactFit.run of the module _exact_fit: sheet of every copy, steps of a turn, seconds. Empty = not wanted.
using SecondSearch = std::function<std::optional<Poses>(const std::vector<int> &, int, double)>;

// The finest of quarter turns, half turns and none that `steps` equal steps contain
inline int quarter_steps(int steps) { return steps % 4 == 0 ? 4 : steps % 2 == 0 ? 2 : 1; }

// Replaces `at` and returns true if the second search has a better layout, and then tries to better that one. It gets a
// tenth of the time since `started`, between 0.25 and 3 seconds in all.
inline bool search_again(const SecondSearch &search, std::vector<Pose> &at, int steps, std::chrono::steady_clock::time_point started)
{
    using Seconds = std::chrono::duration<double>;
    const auto began = std::chrono::steady_clock::now();
    const double limit = std::clamp(0.1 * Seconds(began - started).count(), 0.25, 3.0);
    for (bool better = false;; better = true)
    {
        const double rest = limit - Seconds(std::chrono::steady_clock::now() - began).count();
        if (rest <= 0.0) return better;
        std::vector<int> sheets;
        for (const Pose &pose : at) sheets.push_back(pose.sheet);
        const std::optional<Poses> found = search(sheets, steps, rest);
        if (!found) return better;
        const auto &[part, sheet, angle, tx, ty] = *found;
        if (part.size() != at.size()) return better;
        for (size_t i = 0; i < at.size(); i++) at[i] = {part[i], sheet[i], false, angle[i], tx[i], ty[i]};
    }
}

// A layout that the solving thread and the threads that look at it share.
class Shared
{
public:
    void set(std::vector<Pose> poses) { const std::lock_guard<std::mutex> lock(mutex); at = std::move(poses); }
    std::vector<Pose> get() const { const std::lock_guard<std::mutex> lock(mutex); return at; }

private:
    mutable std::mutex mutex;
    std::vector<Pose> at;
};

} // namespace regions

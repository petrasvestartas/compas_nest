// nanobind binding of the unroller of the OpenNest core (on_core::unroll): curved surfaces laid
// flat.
//
// The core wants to be told which edges two faces share. They are found here: two edges are the
// same when their end points are. Where such edges differ in between, their flat lines do too, and
// the core does not join the faces.
#include <nanobind/nanobind.h>
#include <nanobind/stl/optional.h>
#include <nanobind/stl/tuple.h>
#include <nanobind/stl/vector.h>

#include <algorithm>
#include <cmath>
#include <optional>
#include <set>
#include <stdexcept>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

#include "prepare/unroll.h"

namespace nb = nanobind;
using namespace nb::literals;

using on_core::V3;

using Corners = std::vector<std::vector<V3>>; // of every loop of a face, in space

// The whole surface. Its edges get a point at every knot, where the edge of a neighbour may end.
static std::vector<on_core::Point3a> border(const on_core::NurbsSurface& s) {
    const auto knots = [](const std::vector<double>& all, double from, double to) {
        std::vector<double> out{from};

        for (double k : all)
            if (k > out.back() && k < to)
                out.push_back(k);

        return out;
    };
    const std::vector<double> u = knots(s.knots_u, s.u0(), s.u1()),
                              v = knots(s.knots_v, s.v0(), s.v1());
    std::vector<on_core::Point3a> out;

    for (double k : u)
        out.push_back({k, s.v0(), 0.0});

    for (double k : v)
        out.push_back({s.u1(), k, 0.0});

    out.push_back({s.u1(), s.v1(), 0.0});

    for (size_t i = u.size() - 1; i > 0; i--)
        out.push_back({u[i], s.v1(), 0.0});

    out.push_back({s.u0(), s.v1(), 0.0});

    for (size_t i = v.size() - 1; i > 0; i--)
        out.push_back({s.u0(), v[i], 0.0});

    return out;
}

// Appends the edges that loop a of one face and loop b of another have in common, neighbouring ones
// as one joint.
static void add_joints(
    int face_a,
    int loop_a,
    const std::vector<V3>& a,
    int face_b,
    int loop_b,
    const std::vector<V3>& b,
    double same,
    std::vector<on_core::UnrollJoint>& joints
) {
    const int n = static_cast<int>(a.size()), m = static_cast<int>(b.size());
    const auto meet = [same](const V3& p, const V3& q) {
        return norm(p - q) <= same;
    };
    // The edge of b that is edge i of a, and whether it runs the other way. -1 = none.
    std::vector<std::pair<int, bool>> partner(n, {-1, false});

    for (int i = 0; i < n; i++) {
        const V3 &p = a[i], &q = a[(i + 1) % n];

        if (meet(p, q))
            continue; // the tip of a cone

        for (int j = 0; j < m && partner[i].first < 0; j++) {
            const V3 &r = b[j], &s = b[(j + 1) % m];

            if (meet(p, s) && meet(q, r))
                partner[i] = {j, true};
            else if (meet(p, r) && meet(q, s))
                partner[i] = {j, false};
        }
    }

    const auto goes_on = [&](int i) { // edge i + 1 continues the joint of edge i
        const auto [j, back] = partner[i];
        const auto [k, too] = partner[(i + 1) % n];

        return j >= 0 && k >= 0 && back == too && k == (back ? j + m - 1 : j + 1) % m;
    };
    int first = 0;

    while (first < n && goes_on((first + n - 1) % n))
        first++;

    if (first == n)
        first = 0; // the whole loop

    for (int done = 0; done < n;) {
        const int i = (first + done) % n;
        int edges = 1;

        if (partner[i].first >= 0) {
            while (done + edges < n && goes_on((i + edges - 1) % n))
                edges++;

            const auto [j, back] = partner[i];
            joints.push_back(
                {face_a,
                    loop_a,
                    i,
                    edges + 1,
                    face_b,
                    loop_b,
                    back ? (j - edges + 1 + m) % m : j,
                    edges + 1}
            );
        }

        done += edges;
    }
}

// degrees, counts: 2 per face, in u and in v; degree 0 = a planar face. knots: u, then v. points:
// x, y, z, w, index i * count_v + j. loop_counts: per face, 0 = the whole surface. loop_xyz: u, v,
// 0 on a surface, x, y, z on a planar face. pairs: 2 faces each that may stay together, empty = all
// that share an edge.
// Returns the lines of every part (kind, points), and per face
// (state, part, size, area, closure, length_error, area_error).
static std::tuple<
    std::vector<std::vector<std::tuple<int, std::vector<double>>>>,
    std::vector<std::tuple<int, int, double, double, double, double, double>>>
unroll(
    const std::vector<int>& degrees,
    const std::vector<int>& counts,
    const std::vector<double>& knots,
    const std::vector<double>& points,
    const std::vector<int>& loop_counts,
    const std::vector<int>& loop_sizes,
    const std::vector<double>& loop_xyz,
    const std::optional<std::vector<int>>& pairs,
    double tolerance
) {
    const size_t n = loop_counts.size();

    if (degrees.size() != 2 * n || counts.size() != 2 * n)
        throw std::invalid_argument("unroll: array sizes do not match");

    size_t knot = 0;
    size_t point = 0;
    size_t loop = 0;
    size_t at = 0;
    const auto take = [](const std::vector<double>& from, size_t& begin, long long size) {
        if (size < 0 || begin + static_cast<size_t>(size) > from.size())
            throw std::invalid_argument("unroll: numbers are missing");

        const auto first = from.begin() + static_cast<std::ptrdiff_t>(begin);
        const auto last = first + static_cast<std::ptrdiff_t>(size);
        begin += static_cast<size_t>(size);

        if (!std::all_of(first, last, [](double x) {
                return std::isfinite(x);
            }))
            throw std::invalid_argument("unroll: a coordinate is not a number");

        return std::vector<double>(first, last);
    };
    std::vector<on_core::UnrollFace> faces(n);
    std::vector<Corners> corners(n);

    for (size_t f = 0; f < n; f++) {
        on_core::UnrollFace& face = faces[f];
        on_core::NurbsSurface& s = face.surface;
        face.planar = degrees[2 * f] == 0;

        if (!face.planar) {
            s.degree_u = degrees[2 * f], s.degree_v = degrees[2 * f + 1];
            s.count_u = counts[2 * f], s.count_v = counts[2 * f + 1];
            s.knots_u = take(knots, knot, static_cast<long long>(s.count_u) + s.degree_u + 1);
            s.knots_v = take(knots, knot, static_cast<long long>(s.count_v) + s.degree_v + 1);
            s.points = take(points, point, 4LL * s.count_u * s.count_v);

            if (!s.valid())
                throw std::invalid_argument(
                    "face " + std::to_string(f) +
                    ": the surface has unusable degrees, knots or weights"
                );

            if (loop_counts[f] == 0)
                face.loops.push_back(border(s));
        }

        for (int k = 0; k < loop_counts[f]; k++, loop++) {
            if (loop >= loop_sizes.size())
                throw std::invalid_argument("unroll: loop sizes are missing");

            const std::vector<double> xyz = take(loop_xyz, at, 3LL * loop_sizes[loop]);
            std::vector<on_core::Point3a> ring;

            for (size_t i = 0; i < xyz.size(); i += 3)
                ring.push_back({xyz[i], xyz[i + 1], xyz[i + 2]});

            face.loops.push_back(std::move(ring));
        }

        for (const std::vector<on_core::Point3a>& ring : face.loops) {
            corners[f].emplace_back();

            for (const on_core::Point3a& p : ring)
                corners[f].back().push_back(
                    face.planar ? V3{p[0], p[1], p[2]} : s.at(p[0], p[1]).s
                );
        }
    }

    V3 lo{INFINITY, INFINITY, INFINITY}, hi{-INFINITY, -INFINITY, -INFINITY};

    for (const Corners& loops : corners)
        for (const std::vector<V3>& ring : loops)
            for (const V3& p : ring) {
                lo = {std::min(lo.x, p.x), std::min(lo.y, p.y), std::min(lo.z, p.z)};
                hi = {std::max(hi.x, p.x), std::max(hi.y, p.y), std::max(hi.z, p.z)};
            }

    double same;

    if (tolerance > 0.0)
        same = tolerance;
    else
        same = 1e-5 * norm(hi - lo);

    std::set<std::pair<int, int>> wanted;

    if (pairs)
        for (size_t k = 0; k + 1 < pairs->size(); k += 2)
            wanted.insert(std::minmax((*pairs)[k], (*pairs)[k + 1]));

    std::vector<on_core::UnrollJoint> joints;

    for (int a = 0; a < static_cast<int>(n); a++)
        for (int b = a + 1; b < static_cast<int>(n); b++)
            if (!pairs || wanted.count({a, b}))
                for (size_t i = 0; i < corners[a].size(); i++)
                    for (size_t j = 0; j < corners[b].size(); j++)
                        add_joints(
                            a,
                            static_cast<int>(i),
                            corners[a][i],
                            b,
                            static_cast<int>(j),
                            corners[b][j],
                            same,
                            joints
                        );

    on_core::UnrollSettings settings;
    settings.tolerance = tolerance;
    const on_core::Unrolled flat = on_core::unroll(
        faces,
        joints, {},
        settings
    );
    std::vector<std::vector<std::tuple<int, std::vector<double>>>> parts;

    for (const on_core::UnrollPart& part : flat.parts) {
        parts.emplace_back();

        for (const on_core::UnrollPolyline& line : part.lines) {
            std::vector<double> xy;

            for (const on_core::Point2a& p : line.points)
                xy.insert(xy.end(), p.begin(), p.end());

            parts.back().emplace_back(line.kind, std::move(xy));
        }
    }

    std::vector<std::tuple<int, int, double, double, double, double, double>> reports;

    for (const on_core::UnrollFaceReport& r : flat.faces)
        reports.emplace_back(
            r.state,
            r.part,
            r.size,
            r.area,
            r.closure,
            r.length_error,
            r.area_error
        );

    return {std::move(parts), std::move(reports)};
}

NB_MODULE(_unroll, m) {
    m.doc() = "Curved surfaces laid flat.";

    m.def(
        "unroll",
        &unroll,
        "degrees"_a,
        "counts"_a,
        "knots"_a,
        "points"_a,
        "loop_counts"_a,
        "loop_sizes"_a,
        "loop_xyz"_a,
        "pairs"_a.none(),
        "tolerance"_a,
        nb::call_guard<nb::gil_scoped_release>(),
        "Lay faces flat. Kinds of lines: 0 outline, 1 hole, 2 joint between two faces."
    );
}

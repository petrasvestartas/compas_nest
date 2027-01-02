// nanobind binding of the mesh unroller of the OpenNest core (on_core::mesh_unroll).
#include <nanobind/nanobind.h>
#include <nanobind/stl/array.h>
#include <nanobind/stl/string.h>
#include <nanobind/stl/tuple.h>
#include <nanobind/stl/vector.h>

#include <array>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

#include "prepare/mesh_unroll.h"

namespace nb = nanobind;
using namespace nb::literals;

using Line = std::tuple<int, std::vector<on_core::Point2a>, int>;
using Piece = std::tuple<std::vector<int>, std::vector<Line>, bool, double, double>;
using Try = std::tuple<int, double, int, double, double, bool>;
using Edge = std::tuple<int, int, int, int, int, double>;

// Returns the pieces (faces, lines as kind, points and number of
// the carried line, fits, length_error, area_error), the edges
// (face_a, side_a, face_b, side_b, state, angle), the points of the flat mesh, its
// faces, the shapes tried (shape, regular, pieces, sheets, fill, taken), and the points and
// triangles of the stripes.
static std::tuple<
    std::vector<Piece>,
    std::vector<Edge>,
    std::vector<on_core::Point2a>,
    std::vector<std::vector<int>>,
    std::vector<Try>,
    std::vector<on_core::Point3a>,
    std::vector<std::vector<int>>>
mesh_unroll(
    const std::vector<on_core::Point3a>& points,
    const std::vector<std::vector<int>>& faces,
    const std::vector<std::tuple<int, int, double>>& wishes,
    const std::vector<std::vector<on_core::Point3a>>& carried,
    const std::vector<std::vector<on_core::Point3a>>& guides,
    int method,
    int weight,
    int max_faces,
    int shape,
    double regular,
    double straightness,
    double max_angle,
    double max_stretch,
    double sheet_width,
    double sheet_height,
    double tolerance,
    double gap,
    int min_faces,
    int stripe_direction,
    double stripe_width,
    double stripe_length,
    int flaps,
    double flap_width,
    double flap_angle,
    double rivet_size,
    double rivet_spacing
) {
    std::vector<on_core::MeshEdgeWish> edge_wishes;

    for (const auto& [a, b, wish] : wishes)
        edge_wishes.push_back({a, b, wish});

    on_core::MeshUnrollSettings settings;
    settings.method = method;
    settings.weight = weight;
    settings.max_faces = max_faces;
    settings.shape = shape;
    settings.regular = regular;
    settings.straightness = straightness;
    settings.max_angle = max_angle;
    settings.max_stretch = max_stretch;
    settings.sheet_width = sheet_width;
    settings.sheet_height = sheet_height;
    settings.tolerance = tolerance;
    settings.gap = gap;
    settings.min_faces = min_faces;
    settings.stripe_direction = stripe_direction;
    settings.stripe_width = stripe_width;
    settings.stripe_length = stripe_length;
    settings.flaps = flaps;
    settings.flap_width = flap_width;
    settings.flap_angle = flap_angle;
    settings.rivet_size = rivet_size;
    settings.rivet_spacing = rivet_spacing;
    on_core::MeshUnrolled flat;

    {
        nb::gil_scoped_release release;
        flat = on_core::mesh_unroll({points, faces}, edge_wishes, carried, guides, settings);
    }

    std::vector<Piece> pieces;

    for (on_core::MeshPiece& piece : flat.pieces) {
        std::vector<Line> lines;

        for (on_core::MeshLine& line : piece.lines)
            lines.emplace_back(line.kind, std::move(line.points), line.carried);

        pieces.emplace_back(
            std::move(piece.faces),
            std::move(lines),
            piece.fits,
            piece.length_error,
            piece.area_error
        );
    }

    std::vector<Edge> edges;

    for (const on_core::MeshUnrollEdge& e : flat.edges)
        edges.emplace_back(e.face_a, e.side_a, e.face_b, e.side_b, e.state, e.angle);

    std::vector<Try> tries;

    for (const on_core::MeshTry& t : flat.tries)
        tries.emplace_back(t.shape, t.regular, t.pieces, t.sheets, t.fill, t.taken);

    return {
        std::move(pieces),
        std::move(edges),
        std::move(flat.points),
        std::move(flat.face_points),
        std::move(tries),
        std::move(flat.stripes.points),
        std::move(flat.stripes.faces)
    };
}

NB_MODULE(_mesh_unroll, m) {
    m.doc() = "Meshes laid flat.";
    m.def(
        "mesh_unroll",
        &mesh_unroll,
        "points"_a,
        "faces"_a,
        "wishes"_a,
        "carried"_a,
        "guides"_a,
        "method"_a,
        "weight"_a,
        "max_faces"_a,
        "shape"_a,
        "regular"_a,
        "straightness"_a,
        "max_angle"_a,
        "max_stretch"_a,
        "sheet_width"_a,
        "sheet_height"_a,
        "tolerance"_a,
        "gap"_a,
        "min_faces"_a,
        "stripe_direction"_a,
        "stripe_width"_a,
        "stripe_length"_a,
        "flaps"_a,
        "flap_width"_a,
        "flap_angle"_a,
        "rivet_size"_a,
        "rivet_spacing"_a,
        "Lay a mesh flat."
    );
}

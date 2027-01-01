// nanobind binding of on_core::read_polygons: outlines with holes out of OBJ, PLY and JSON files.
#include <nanobind/nanobind.h>
#include <nanobind/stl/string.h>
#include <nanobind/stl/tuple.h>
#include <nanobind/stl/vector.h>

#include <string>
#include <tuple>
#include <utility>
#include <vector>

#include "prepare/polygon_file.h"

namespace nb = nanobind;
using namespace nb::literals;

using Rings = std::vector<std::vector<std::tuple<double, double>>>;

static std::vector<std::tuple<std::string, Rings>> read_polygons(
    const std::string& path, double tolerance
) {
    std::vector<std::tuple<std::string, Rings>> out;

    for (const on_core::FilePolygon& polygon : on_core::read_polygons(path, tolerance)) {
        Rings rings;

        for (const std::vector<on_core::Pt>& ring : polygon.rings) {
            rings.emplace_back();

            for (const on_core::Pt& p : ring)
                rings.back().emplace_back(p.x, p.y);
        }

        out.emplace_back(polygon.name, std::move(rings));
    }

    return out;
}

NB_MODULE(_files, m) {
    m.doc() = "Outlines with holes out of files.";

    m.def(
        "read_polygons",
        &read_polygons,
        "path"_a,
        "tolerance"_a,
        nb::call_guard<nb::gil_scoped_release>(),
        "Name and rings of every polygon, the outline first, without closing points."
    );
}

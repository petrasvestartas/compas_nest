// Flat rings on their way from Python: interleaved x, y.
#pragma once

#include <algorithm>
#include <cmath>
#include <stdexcept>
#include <string>
#include <vector>

namespace rings {

inline const int* ptr(const std::vector<int>& v) {
    if (v.empty())
        return nullptr;

    return v.data();
}

inline const double* ptr(const std::vector<double>& v) {
    if (v.empty())
        return nullptr;

    return v.data();
}

inline void check(const std::vector<double>& ring, const std::string& name) {
    if (ring.size() < 6)
        throw std::invalid_argument(name + " needs at least three points");

    if (!std::all_of(ring.begin(), ring.end(), [](double v) {
            return std::isfinite(v);
        }))
        throw std::invalid_argument(name + " has a coordinate that is not a number");
}

} // namespace rings

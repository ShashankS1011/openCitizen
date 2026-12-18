#pragma once

#include <algorithm>
#include <cmath>
#include <string_view>

namespace planet {

// The source kit mixes hand-built canopy meshes with much smaller scanned timber.
// Cache the profile alongside the bounds so scatter jobs need no UObject access.
enum class Timber { Standard, CanopyFir, Pine, ScannedFir, YoungFir };

inline Timber timberForMesh(std::string_view name) {
    if (name == "sm_fir_a" || name == "sm_fir_b") { return Timber::CanopyFir; }
    if (name == "sm_pine_a" || name == "sm_pine_b") { return Timber::Pine; }
    if (name.starts_with("sm_fir_sapling_")) { return Timber::YoungFir; }
    if (name.starts_with("sm_fir_tree_01_")) { return Timber::ScannedFir; }
    return Timber::Standard;
}

struct TreeShape {
    double radial;
    double vertical;
    double leanRad;
    double sinkM;
    double trunkDiameterM;
    double postHeightM;
};

// scale includes the original scatter's tendency to produce shorter trees on
// marginal sites. Variation is fixed per tree, independent of the streaming cell.
inline TreeShape shapeTree(Timber timber, double meshHeightM, double scale, double variation) {
    const double age = std::clamp((scale - 0.54) / 0.81, 0., 1.);
    const double bias = std::clamp(2. * variation - 1., -1., 1.);
    double width = 1.30 * scale;
    double height = width;
    double lean = 0.;
    double sink = 0.15;
    double trunk = 0.42 * std::clamp(meshHeightM / 14., 0.22, 1.45);

    // Trunk widths around chest height measured from the source LOD0s. A
    // scanned root flare is much wider than the narrow stem just above it.
    switch (timber) {
    case Timber::CanopyFir:
        height = 0.43 + 0.47 * age;
        width = (0.237 + 0.195 * age) * (1. + bias * 0.085);
        lean = bias * 0.036;
        trunk = 2.22;
        sink = width * 0.65;
        break;
    case Timber::Pine:
        height = 0.55 + 0.56 * age;
        width = (0.39 + 0.34 * age) * (1. + bias * 0.10);
        lean = bias * 0.057;
        trunk = 0.97;
        sink = width * 0.37;
        break;
    case Timber::ScannedFir:
        height = 0.85 + 0.64 * age;
        width = height * (1. + 0.126 * bias);
        lean = bias * 0.041;
        trunk = 0.265;
        sink = width * 0.118;
        break;
    case Timber::YoungFir:
        height = 0.47 + 0.61 * age;
        width = height * (1. + 0.167 * bias);
        lean = bias * 0.085;
        trunk = 0.104;
        sink = 0.245 * height;
        break;
    default: break;
    }
    return {width, height, lean, sink, trunk * width, std::min(6., meshHeightM * height * 0.70)};
}

} // namespace planet

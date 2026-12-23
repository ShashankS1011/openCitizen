#pragma once

#include <cstdint>
#include <functional>
#include <memory>

#include "PlanetCubeSphere.h"

namespace planet {

// Channels that branch as real ones do, asked for at any single place: after Gaillard, Benes, Guerin, Galin, Rohmer, Cani,
// "Dendry: A Procedural Model for Dendritic Patterns" (2019). Scattered points each drain to the lowest of their neighbours; finer
// points, step by step, join the nearest channel there is, slanting downstream. So a creek has a mouth, forks upward and ends, and
// never closes into a ring as the zero lines of a noise do. The answer depends on the place alone, never on who asked before.
class PLANET_API CreekTree {
public:
    // level: how high the broad ground lies at a place, metres; spacingM: between the largest creeks.
    CreekTree(double radiusM, uint32_t seed, double spacingM, std::function<double(const Vec3d&)> level);

    // How deep the channels are cut at a place, 0 to 1. `narrow` scales their width (they open toward the sea); channels too fine for a
    // mesh of `minWavelengthM` are left out, and those of step i only cut ground below `topM(i)` (2.0 - 0.28 i metres at heightM).
    double cutAt(const Vec3d& unitDir, double heightM, double narrow, double minWavelengthM) const;

    static constexpr int kSteps = 4;
    double halfWidthM(int step) const;

private:
    struct Block;
    const Block& blockAt(int face, int x, int y, int steps) const;
    void build(Block& block) const;

    double SpacingM, ScaleM; // (ScaleM: metres to one unit of a face's own u and v)
    uint32_t Seed;
    uint64_t Serial;
    std::function<double(const Vec3d&)> Level;
};

} // namespace planet

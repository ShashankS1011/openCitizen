#pragma once

// What of the ground an eye can see from where it is, and what lies behind a ridge. Only for the order of loading: nothing is
// ever left out by it, what is hidden just comes last.

#include <vector>

#include "PlanetQuadtree.h"
#include "PlanetTerrain.h"

namespace planet {

class PLANET_API Outlook {
public:
    // Looks over the land in rays from the eye out to its horizon. Some ten thousand coarse heights: a few hundredths of a second, for a worker.
    // growthM: what may stand on the ground and be seen over a ridge.
    void look(const TerrainModel& terrain, const Vec3d& eyeM, double growthM);
    bool ready() const { return !Seen.empty(); }
    const Vec3d& eye() const { return Eye; }
    // True when no part of the patch is seen. In doubt it is seen; so is everything within a hundred metres and beyond the last ring.
    bool hides(const NodeId& node) const;

private:
    static constexpr int Rays = 240;
    static constexpr int Rings = 56;
    Vec3d Eye, Up, North, East;
    double RadiusM = 0.0, FirstM = 0.0, Growth = 1.0; // the rings' distances: FirstM * Growth^k
    std::vector<uint8_t> Seen;                      // Rays x Rings
};

} // namespace planet

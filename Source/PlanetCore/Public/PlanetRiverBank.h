#pragma once

#include "PlanetTypes.h"

namespace planet {

class TerrainModel;

struct RiverBank {
    Vec3d dry;
    Vec3d towardWater;
    Vec3d flowMps;
    double waterHeightM = 0.;
    double slopeDeg = 0.;
};

// Find a walkable bank on an actual flowing reach. Inland lakes share
// the freshwater flag, so confirm motion on the wet side of the strand.
PLANET_API bool findFlowingBank(const TerrainModel& terrain, const Vec3d& from, RiverBank& out,
                                double maxTravelM = 38000.);

} // namespace planet

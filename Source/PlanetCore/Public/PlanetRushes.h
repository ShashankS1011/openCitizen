// Clonal bands of emergent plants around the freshwater line.
#pragma once

#include "PlanetScatter.h"

namespace planet {

struct BankPlant {
    ScatterInstance form;  // 0..1 tall rush, 2..4 short sedge
    float dry;
    float shade;
    float phase;
    float age;
};

// Appends colonies. Each offspring is owned by its original germination
// point's node even when the rhizome crosses a cell or cube-face boundary.
PLANET_API void scatterRushes(const TerrainModel& terrain, const NodeId& node,
                              std::vector<BankPlant>& out);

} // namespace planet

// Full-detail native forest placement for visual cells and their matching trunk colliders.
#pragma once

#include "PlanetScatter.h"

namespace planet {

// Appends the same ordered instances as scatterNode, evaluating each accepted root's
// full-detail centre once. Pass the corresponding ScatterGround to biome resolution
// to avoid resampling the same point for each tree. Safe on independent worker threads.
PLANET_API void scatterForestNode(const TerrainModel& terrain, const NodeId& node, const ScatterLayer& layer,
                                  std::vector<ScatterInstance>& outInstances,
                                  std::vector<ScatterGround>* outGround = nullptr);

} // namespace planet

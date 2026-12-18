#pragma once

#include "PlanetScatter.h"

namespace planet {

// Natural gravel, shingle, scree and the low tufts sheltered among them.
enum class PavementKind : uint8_t { Chip, Stone, Block, DryGrass, Count };

struct PavementItem {
    // Contact on the drawn triangle in planet-local metres. The up axis
    // follows that triangle, except dry grass grows almost vertically.
    // Scale is desired width in metres, variant a uniform 32-bit mesh draw.
    ScatterInstance form;
    PavementKind kind;
    float depthScale;  // additional local Y scale
    float heightScale; // additional local Z scale
    float sink;        // fraction of scaled height to bury, measured from mesh bottom
    uint16_t facet;    // zero-based triangle within the chunk's surface index range
};

// Append the debris on one walking-surface leaf, using buildChunkMesh's
// tessellation and wavelength. Apply building and landing masks at upload.
PLANET_API void scatterPavement(const TerrainModel& terrain, const NodeId& node,
                               std::vector<PavementItem>& out, bool riverStones = false);

} // namespace planet

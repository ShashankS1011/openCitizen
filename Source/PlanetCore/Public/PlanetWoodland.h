#pragma once

#include "PlanetScatter.h"

namespace planet {

// A small, curled group of needles or leaves, a cone, sorrel, or a fruiting body.
// The normal and position refer to the actual rendered ground triangle.
struct ForestFloorItem {
    ScatterInstance form;
    uint16_t facet;
    float dryness;
    float shade;
    float phase;
    float age;
};

enum FloorSpecies : uint32_t { Needles, FallenCone, OakLeaves, MapleLeaves, Sorrel, FloorSpeciesCount };

// Reduce competing grass under a closed canopy. Use the same colony
// field as the fallen leaves and sorrel even across streaming rings.
PLANET_API void shelterForestFloor(GroundGrowth& growth, const Vec3d& surfaceM, uint32_t seed, double cover);

// The three interleaved grass strata share the same earthlike scatter
// and substrate rules on both sides of the mesh-to-texture transition.
class BiomeRegistry;
PLANET_API ScatterLayer meadowLayer(uint32_t layerId);
PLANET_API double meadowSiteCorrection(const Vec3d& unitDir, double radius, double height);
// Expected candidate sites before local growth and shelter. Keep this count
// separate from the projected coverage of a leaf with variable width.
struct MeadowSite {
    double density = 0.;
    double pasture = 0.;
};
PLANET_API MeadowSite meadowSiteAt(const TerrainModel& terrain, const BiomeRegistry* biomes,
    const Vec3d& unitDir, const TerrainSample& sample, double slopeDeg);
struct MeadowFootprint {
    double projectedDensity = 0.;  // accepted fraction times squared horizontal scale
    double pasture = 0.;           // share of the blades coming from tall farmland
    double aspect = 0.;            // relative height / width for the oblique path
};
PLANET_API MeadowFootprint meadowFootprintAt(const TerrainModel& terrain, const BiomeRegistry* biomes,
    const Vec3d& unitDir, const TerrainSample& sample, double slopeDeg, double forest,
    double gridM, bool shelter = true);
// The physical page and its optical fallback must use the same raw sites.
PLANET_API MeadowFootprint meadowFootprintForSite(const TerrainModel& terrain, const MeadowSite& sites,
    const Vec3d& unitDir, const TerrainSample& sample, double forest, double gridM, bool shelter = true);

// Pass the same leaf level and resolution as the walking surface.
// With stands, what lies in the open country fell from the trees that stand there (PlanetStands.h); conifers is not asked.
PLANET_API void scatterForestFloor(const TerrainModel& terrain, const NodeId& node, bool conifers,
                                   std::vector<ForestFloorItem>& out, bool stands = false);

// The scale of each sapling here is its desired height in metres.
PLANET_API void scatterSaplings(const TerrainModel& terrain, const NodeId& node, bool conifers,
                               std::vector<ScatterInstance>& out);

} // namespace planet

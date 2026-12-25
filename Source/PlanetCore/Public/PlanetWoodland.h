#pragma once

#include "PlanetScatter.h"

#include <memory>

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
    double fresh = 0.;            // 0: the kind's own straw .. 1: as green as the lush fern and sedge it stands among
};
PLANET_API MeadowSite meadowSiteAt(const TerrainModel& terrain, const BiomeRegistry* biomes,
    const Vec3d& unitDir, const TerrainSample& sample, double slopeDeg, double fineM = 0.); // (fineM: as for groundMixAt)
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

// What grows on the floor of the open country's woods, from ankle to over one's head. The crowns that really stand there make its light:
// thick at a wood's edge and in its gaps, thin under a closed roof, and nothing where no tree is near.
// Litter, Moss and Twigs lie: the litter closes the floor under the crowns, over the feet of the trees, and thins out where light comes in.
enum class WoodPlant : uint8_t { Fern, Tuft, Herb, Shrub, Young, Litter, Moss, Twigs, Foot, Count }; // Foot: the roots and the earth they lift, one to each trunk
inline bool isLying(WoodPlant plant) { return plant >= WoodPlant::Litter && plant <= WoodPlant::Foot; }
struct WoodPlantHabit {
    const char* layer; // name of its layer in the game
    double spacingM, nodeEdgeM, rangeM, sinkM;
    float lowM, highM; // how high it grows
};
PLANET_API const WoodPlantHabit& habitOf(WoodPlant plant);
// The mesh of a trunk's foot is made for a trunk half a metre thick; an instance's scale is trunk times this, and the game holds the mesh to be a metre high.
inline constexpr double kFootOfM = 2.0;
struct FloorLight { double light = 1.0; double wood = 0.0; double trunkM = 1.0e9; double needles = 0.5; double closed = 0.0; double full = 0.0; }; // light 0..1 at the floor; 1: a tree is near; the nearest trunk; how much of what falls is needles; NatureParams::oldWoods and fullFloor
PLANET_API FloorLight floorLightAt(const TerrainModel& terrain, const Vec3d& unitDir);
// The same light for many points of one node: the crowns over it are found once.
class PLANET_API FloorRoof {
public:
    FloorRoof(const TerrainModel& terrain, const NodeId& node);
    FloorLight under(const Vec3d& unitDir) const;
private:
    std::shared_ptr<const void> Crowns;
    double R = 0.0, Closed = 0.0;
};
// How much cover the grass feels: the map's, a mean over the wood, where the roof is closed, and little in the gaps between the trees that really stand.
PLANET_API double coverOnGrass(double cover, const FloorLight& light);
PLANET_API double woodPlantShare(WoodPlant plant, const FloorLight& light, const Climate& air, double flow, const Vec3d& surfaceM, uint32_t seed);
// The plants of one kind in one scatter node. The scale of each is its height in metres, variant a free draw for the mesh (0..4095).
PLANET_API void scatterWoodFloor(const TerrainModel& terrain, const NodeId& node, WoodPlant plant, std::vector<ScatterInstance>& out);

// The scale of each sapling here is its desired height in metres.
PLANET_API void scatterSaplings(const TerrainModel& terrain, const NodeId& node, bool conifers,
                               std::vector<ScatterInstance>& out);

} // namespace planet

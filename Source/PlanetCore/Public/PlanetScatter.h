// Deterministic placement of trees, rocks and ground cover.
//
// Instances are a pure function of (planet seed, layer, quadtree node), so nothing is stored:
// a node regenerates exactly the same forest every time it streams in, whatever level of
// detail the terrain around it is drawn at.
#pragma once

#include <vector>

#include "PlanetQuadtree.h"
#include "PlanetTerrain.h"
#include "PlanetTypes.h"

namespace planet {

struct ScatterLayer {
    uint32_t layerId = 0;
    double spacingM = 7.0; // average distance between candidates; one candidate per grid cell

    // Where the layer grows.
    double minAltitudeM = 1.5; // above sea level
    double maxAltitudeM = 1.0e9;
    double maxSlopeDeg = 38.0;
    double minTempC = 3.0;
    double maxTempC = 40.0;
    double minMoisture = 0.25;
    double maxMoisture = 2.0;  // below 1 for things of dry country
    double minSlopeDeg = 0.0;  // above 0 for things that belong on steep ground (crags)

    double densityScale = 1.0;         // 0..1 share of suitable candidates that are kept
    double clusterWavelengthM = 160.0; // size of clearings and thickets; 0 disables

    // Trees. Their density is the forest cover (forestCoverAt) instead of the rules above, and
    // they are smaller where the forest thins out.
    bool forest = false;

    float scaleMin = 0.8f;
    float scaleMax = 1.35f;
    uint32_t variantCount = 1; // number of mesh variants to choose between
    bool snowSensitive = false; // low vegetation buried by settled snow
    bool yields = false; // trees that stand where the stands grow (standsRule) are left out before their ground is measured
    double jitterScale = 1.; // fraction of the usual +/-40% cell jitter, for wide rooted stands
};

struct ScatterInstance {
    Vec3d position; // planet-local, on the full-detail terrain surface
    Vec3f up;       // unit, away from the planet centre
    float yawRad = 0.0f;
    float scale = 1.0f;
    uint32_t variant = 0;
};

// The layer every tree belongs to. Everything that needs to know where the woods are (the
// trees themselves, the plants under and between them, the colour of the ground) uses this one.
PLANET_API ScatterLayer forestLayer();

// Height of the ground above the water standing or running at a point (the sea where there is
// no river or lake); negative under water.
PLANET_API double heightAboveWaterM(const TerrainSample& sample);

// Tree cover, 0 open ground .. 1 closed forest. Woods follow the climate (wet and mild), keep
// to gentler slopes and line the rivers in dry country. Their extent is patchy at every size
// from kilometres down to single glades, and the cover falls away gradually at the edges, so
// a wood thins into scattered trees instead of stopping at a line.
// The woods of the open country alone (TerrainModel::wildAt), as fine as fineM can show.
// (lean: the bare number behind it, without the clearings: a wood from -0.10 upward, land where one nearly stands a little below.)
PLANET_API double wildWoods(const TerrainModel& terrain, const Vec3d& unitDir, const TerrainSample& sample, double slopeDeg,
                            const Climate& climate, double fineM, double* lean = nullptr);
PLANET_API double forestCoverAt(const TerrainModel& terrain, const Vec3d& unitDir, const TerrainSample& sample,
                                double slopeDeg);
// The vertex blend already has the climate and biome at this height and slope.
PLANET_API double forestCoverAt(const TerrainModel& terrain, const Vec3d& unitDir, const TerrainSample& sample,
                                double slopeDeg, const Climate& climate, const BiomeSample& biome, double fineM = 0.0);

// Settled fraction of the ground. Pass the already sampled climate so the
// material, distant preview and scatter agree, including on sheltered slopes.
PLANET_API double snowCoverAt(const TerrainModel& terrain, const Vec3d& unitDir, double heightM, double slopeDeg,
                              const Climate& climate);

// The same in the open country alone: drifts in the hollows and on the shaded side, bare ribs where the wind has been.
// shade: how far the ground leans towards the near pole, away from the noon sun, -1..1 (0: unknown); fineM: the finest patch worth drawing.
PLANET_API double wildSnow(const TerrainModel& terrain, const Vec3d& unitDir, const TerrainSample& sample, double slopeDeg,
                           const Climate& climate, double shade, double fineM);

// Share of candidates kept at a point, 0..1, before the per-candidate random test.
PLANET_API double scatterDensityAt(const TerrainModel& terrain, const ScatterLayer& layer, const Vec3d& unitDir,
                                   const TerrainSample& sample, double slopeDeg);

// The same for callers that only know the direction; samples the terrain itself.
PLANET_API double scatterDensityAt(const TerrainModel& terrain, const ScatterLayer& layer, const Vec3d& unitDir,
                                   double slopeDeg);

// Optional terrain data for an accepted candidate. The renderer needs exactly the sample
// that passed the density test, especially near banks and sharp changes of biome.
struct ScatterGround {
    TerrainSample sample;
    double slopeDeg = 0.;
    // Planet-space contact normal from the same two samples as slopeDeg.
    // Individual stems remain radial. A metre-wide patch needs this plane.
    Vec3f normal{};
};

// Shared by every grass distance band, flowering plants and forest understory. Sampling
// in metres on the sphere keeps patch boundaries continuous through cube seams and LODs.
struct GroundGrowth {
    double grassChance = 1.;
    double grassHeight = 1.;
    double grassSpread = 1.;
    double fronds = 0.;
    double litter = 0.;
    double shade = 0.;
    double phase = 0.; // gust phase in radians, shared across cell boundaries
    double senescence = 0.; // late-season, straw-tipped patches
};

PLANET_API GroundGrowth groundGrowthAt(const Vec3d& surfaceM, uint32_t seed, double canopy, double flow);

// Appends accepted candidates and, when requested, their terrain samples in the same order.
PLANET_API void scatterNode(const TerrainModel& terrain, const NodeId& node, const ScatterLayer& layer,
                            std::vector<ScatterInstance>& outInstances, std::vector<ScatterGround>* outGround = nullptr);

// The quadtree level whose nodes are closest to targetEdgeM across; use it to pick the node
// size that owns a layer's instances (for example ~200 m for trees).
PLANET_API int levelForEdgeLength(double radiusM, double targetEdgeM);

} // namespace planet

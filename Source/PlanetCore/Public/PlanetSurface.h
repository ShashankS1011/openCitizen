// The colour of natural ground, worked out once for every distance.
//
// What a world looks like from orbit has to be the sum of what lies on it, so one function answers
// for both: rock by its kind and its layers, gravel and silt where water left them, sand, soil and
// plants by rain and warmth. Patches of the planet store it as a picture of their own fineness; the
// ground material shades far ground from it and draws near ground towards it.
#pragma once

#include <cstdint>
#include <vector>

#include "PlanetQuadtree.h"
#include "PlanetTerrain.h"
#include "PlanetTypes.h"

namespace planet {

struct SurfaceColour {
    Vec3d albedo;      // linear, as seen from straight above, snow left out
    Vec3d ground;      // the same without the trees: what a walker under them stands on
    double canopy = 0; // how much of the ground the trees hide from above
    double tone = 0;   // 0 conifers .. 0.5 broadleaf .. 1 rain forest
    double rock = 0, stones = 0, sand = 0, plants = 0; // shares of the ground; what is left over is bare soil
    double share = 0;  // 0: built country, shaped by the older rules .. 1: open country
};

// fineM: the smallest thing the asker can show, as for the terrain's minWavelengthM.
PLANET_API SurfaceColour surfaceColourAt(const TerrainModel& terrain, const Vec3d& unitDir, const TerrainSample& sample,
                                         double slopeDeg, double fineM);

// Where the wind of a place mostly blows to, along the ground: with the weather's own mean wind, wandering over tens of kilometres.
// How near the heart of a field of stones a place of the open desert is: below .4 none, from .7 the thick of it. Gravel, stones
// and boulders all ask this, so that they lie together.
PLANET_API double stoneHerdAt(const Vec3d& positionM, uint32_t seed);

PLANET_API Vec3d prevailingWind(const Vec3d& unitDir, double radiusM, uint32_t seed);

// What grows in the open country where no tree shades it, as shares of the ground; the rest is bare. One answer for the
// colour from the air and for the plants that a walker meets.
struct Flora {
    double turf = 0, straw = 0, heath = 0, bracken = 0, sedge = 0; // short grass, tall dry grass, dwarf shrubs, fern, rushes and wet grass
    double scuff = 0;  // soil laid bare inside them
    double grass() const { return turf + straw + 0.75 * sedge + 0.30 * heath + 0.18 * bracken; }
    double tall() const { return straw + sedge; }
    double rise = 0.0; // -1 where water stands between the swells and old beds of a plain .. 1 on their dry backs
};
// The old beds of a river in its valley floor, one beside the other along it and fewer farther off: 1 on a dry bank between two of
// them, -1 in the bed, where water stands longest. slope: rise over run.
PLANET_API double valleyBeds(const TerrainModel& terrain, const Vec3d& unitDir, const TerrainSample& sample, double slope, double fineM);
PLANET_API Flora wildFlora(const TerrainModel& terrain, const Vec3d& unitDir, const TerrainSample& sample, double slopeDeg,
                           const Climate& climate, double flow, double fineM);

// The trees from above, by their tone (above) and by how open the stand is, 0..1.
PLANET_API double canopyToneAt(const TerrainModel& terrain, const Vec3d& unitDir, double heightM);
PLANET_API Vec3d canopyColour(double tone, double stand);

// A picture of one patch's ground: first and last texels lie on its edges, so neighbours agree there.
struct ChunkCountry {
    int size = 0;                // 0: this world has no such picture
    std::vector<uint8_t> colour; // square roots of the ground's colour, then the canopy's share
    std::vector<uint8_t> layers; // rock, stones, sand, plants
};
struct ChunkMesh;
struct ChunkDetail;
PLANET_API void buildChunkCountry(const TerrainModel& terrain, const NodeId& node, int size, ChunkCountry& out, const ChunkMesh* drawn = nullptr, // (drawn: see buildChunkDetail)
                                  const ChunkDetail* known = nullptr); // (known: this patch's finer picture, if it kept its ground)

} // namespace planet

#pragma once

#include "PlanetScatter.h"

#include <vector>

// What stands between and above the grass of the open country, in layers from ankle to overhead: a meadow is never grass alone, and dry land bears few
// plants but many kinds. Nothing is sprinkled: tussocks and rank herbs in the hollows that hold water, flowers in drifts of one kind, shrubs and young trees
// from a wood's edge outward, desert bushes on the heaps they have caught and along the lines a storm fills (wildFlora, bumpsAt, plainsMarks).
namespace planet {

enum class MeadowPlant : uint8_t { Tussock, LowHerb, Forb, Blossom, Stalk, Shrub, Young, DryTuft, DryShrub, DryHerb, Stick,
    Lone, // juniper and thorn standing by themselves on open slopes, thinly and as far as they can be seen
    Count };

struct MeadowPlantHabit {
    const char* layer; // name of its layer in the game
    double spacingM, nodeEdgeM, rangeM, sinkM;
    float lowM, highM; // how high it grows
    bool living, desert; // on which worlds
};
inline constexpr uint32_t kMeadowLayer = 100u; // the first layer number
PLANET_API const MeadowPlantHabit& habitOf(MeadowPlant plant);

// What a plant finds at a place of the open country.
struct MeadowGround {
    double turf = 0, straw = 0, heath = 0, bracken = 0, sedge = 0, scrub = 0; // the community there (Flora)
    double fresh = 0, wet = 0, dry = 0, warm = 0; // enough water for green leaves; standing water; too dry for a meadow; not frozen
    double hollow = 0, back = 0; // of the ground's own swells
    double mound = 0, run = 0;   // earth caught by a bush; a line that a storm fills
    double wood = 0, edge = 0;   // under trees; where a wood thins out
    double lee = 0;              // beside an outcrop, whose walls keep the wind off, give back the sun's warmth and shed their rain
    double tilt = 0;             // how steeply the land falls, metres a metre
    double open = 0;             // 0: rock, lava, moving sand, built land
};
PLANET_API MeadowGround meadowGroundAt(const TerrainModel& terrain, const Vec3d& unitDir);
// Chance that a place of its spacing bears one.
PLANET_API double meadowShare(MeadowPlant plant, const MeadowGround& ground, const Vec3d& surfaceM, uint32_t seed);

// The plants of one kind in one scatter node. The scale of each is its height in metres; variant is a draw for the mesh (0..4095) that neighbours share.
PLANET_API void scatterMeadow(const TerrainModel& terrain, const NodeId& node, MeadowPlant plant, std::vector<ScatterInstance>& out);

} // namespace planet

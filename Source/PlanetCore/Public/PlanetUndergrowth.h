#pragma once

#include "PlanetScatter.h"

#include <string_view>
#include <vector>

// The low plants that carry the colour of a heath, a fern slope or a desert wash. Each stands where its own community lies
// (wildFlora on living worlds; sand, washes and gravel on dry ones), so what is seen from the air is what is met on foot.
namespace planet {

enum class LowPlant : uint8_t { Heather, Bilberry, Bracken, Greasewood, Verbena, Count };

struct LowPlantHabit { // (desert: of a dry world; Greasewood also grows on the dry plains of a living one: growsOn)
    const char* layer;     // name of its layer in the game
    const char* mesh;      // part of its meshes' names, in small letters
    bool desert;
    double spacingM, nodeEdgeM, rangeM, sinkM;
    float scaleMin, scaleMax;
};
PLANET_API const LowPlantHabit& habitOf(LowPlant plant);
inline bool growsOn(LowPlant plant, bool desertWorld) { return habitOf(plant).desert == desertWorld || plant == LowPlant::Greasewood; }

// The plants of one kind in one scatter node of the open country; variant is a free draw for the mesh (0..4095).
PLANET_API void scatterLowPlants(const TerrainModel& terrain, const NodeId& node, LowPlant plant, std::vector<ScatterInstance>& out);

} // namespace planet

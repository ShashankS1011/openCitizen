#pragma once

#include "PlanetScatter.h"

#include <string_view>
#include <vector>

// Woods of the open country as natural communities. What grows follows warmth, damp and rock; neighbours share an age, as
// after a storm or a fire; old stands open into gaps with young growth; and a tree under a bigger crown mostly dies.
// (Plants competing for a field of neighbourhood: Deussen et al. 1998, Berger & Hildenbrandt 2000; here in one pass from the
// tallest down, which gives the same answer whichever tile asks.)
namespace planet {

enum class Wood : uint8_t { Spruce, Oak, Hornbeam, Hazel, Juniper, Count };

struct WoodHabit {
    double tallestM;     // on the best ground
    double crownShare;   // radius of the crown to height, grown among others
    double shade;        // 0..1 how well the young bear the shade of others
};

PLANET_API const WoodHabit& habitOf(Wood wood);

struct StandTree {
    ScatterInstance at;      // scale is 1: the height says how big it is
    Wood wood = Wood::Spruce;
    float heightM = 10.0f;
    float age = 0.5f;        // 0 seedling .. 1 veteran
    bool dead = false;       // still standing, without leaves
};

// How well each kind does here, before chance; and how high its trees get, as a share of the tallest.
struct Habitat { double fit[static_cast<int>(Wood::Count)] = {}; double vigour = 1.0; };
PLANET_API Habitat habitatAt(double temperatureC, double moisture, double slopeDeg, double bankM);

// The trees of one scatter node that stand in the open country (TerrainModel::wildAt), the same every time.
PLANET_API void scatterStands(const TerrainModel& terrain, const NodeId& node, std::vector<StandTree>& out);

// Whether a tree of the older kind at this place gives way to the stands. Both sides draw the same lot.
PLANET_API bool standsRule(const TerrainModel& terrain, const Vec3d& unitDir);

// Which of the kinds a mesh name stands for (sm_tree_norway_spruce_01_a), or Count.
inline Wood woodForMesh(std::string_view name) {
    const auto has = [name](std::string_view part) { return name.find(part) != std::string_view::npos; };
    return has("spruce") ? Wood::Spruce : has("oak") ? Wood::Oak : has("hornbeam") ? Wood::Hornbeam : has("hazel") ? Wood::Hazel
         : has("juniper") ? Wood::Juniper : Wood::Count;
}

} // namespace planet

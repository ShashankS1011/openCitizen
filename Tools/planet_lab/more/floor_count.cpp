// floor_count <lat> <lon>: plants of the wood's floor on 100 square metres within 60 m of a place, as it is and with NatureParams::fullFloor.
#include "PlanetNature.h"
#include "PlanetQuadtree.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include "PlanetWoodland.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 3) { return 2; }
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    const double r = p.radiusM, deg = 3.14159265358979 / 180, la = std::atof(argv[1]) * deg, lo = std::atof(argv[2]) * deg, reach = 60.0;
    const Vec3d c(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la));
    for (int full = 0; full < 2; ++full) {
        TerrainModel t(p); NatureParams rules = ardenNature(); rules.fullFloor = full; t.setNature(map, rules);
        std::printf("%s", full ? "full " : "now  ");
        for (int k = 0; k < static_cast<int>(WoodPlant::Count); ++k) {
            const WoodPlant plant = static_cast<WoodPlant>(k); std::vector<NodeId> nodes; nodesWithinRange(c, r, levelForEdgeLength(r, habitOf(plant).nodeEdgeM), reach, nodes);
            std::vector<ScatterInstance> all; for (const NodeId& n : nodes) { scatterWoodFloor(t, n, plant, all); }
            int in = 0; for (const ScatterInstance& one : all) { in += length(normalized(one.position) - c) * r < reach; }
            std::printf(" %s %.1f", habitOf(plant).layer + 5, in * 100.0 / (3.14159265 * reach * reach));
        }
        std::printf("\n");
    }
    return 0;
}

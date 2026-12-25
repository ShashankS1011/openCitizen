// what_grows <lat> <lon> <heading>: how many of each low plant and meadow plant stand on a square metre along a line ahead, 20 m squares at 20, 60, 100 ... 300 m.
#include "PlanetMeadow.h"
#include "PlanetNature.h"
#include "PlanetQuadtree.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include "PlanetUndergrowth.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 4) { return 2; }
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    t.setNature(map, ardenNature()); const double r = p.radiusM, deg = 3.14159265358979 / 180;
    const double la = std::atof(argv[1]) * deg, lo = std::atof(argv[2]) * deg, h = std::atof(argv[3]) * deg;
    const Vec3d c(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e0 = normalized(cross(Vec3d(0, 0, 1), c)), n0 = cross(c, e0), way = n0 * std::cos(h) + e0 * std::sin(h);
    const auto count = [&](const char* name, double edge, const auto& make) { std::printf("%-16s", name); for (double s = 20; s <= 300; s += 40) { const Vec3d d = normalized(c * r + way * s), e = normalized(cross(Vec3d(0, 0, 1), d)), n = cross(d, e);
        std::vector<NodeId> nodes; nodesWithinRange(d, r, levelForEdgeLength(r, edge), 16.0, nodes); std::vector<ScatterInstance> all; for (const NodeId& q : nodes) { make(q, all); }
        int in = 0; for (const ScatterInstance& i : all) { in += std::fabs(dot(i.position, e)) < 10 && std::fabs(dot(i.position, n)) < 10; } std::printf(" %6.2f", in / 400.0); } std::puts(""); };
    for (int k = 0; k < static_cast<int>(LowPlant::Count); ++k) { const LowPlant q = static_cast<LowPlant>(k); count(habitOf(q).layer, habitOf(q).nodeEdgeM, [&](const NodeId& at, std::vector<ScatterInstance>& out) { scatterLowPlants(t, at, q, out); }); }
    for (int k = 0; k < static_cast<int>(MeadowPlant::Count); ++k) { const MeadowPlant q = static_cast<MeadowPlant>(k); count(habitOf(q).layer, habitOf(q).nodeEdgeM, [&](const NodeId& at, std::vector<ScatterInstance>& out) { scatterMeadow(t, at, q, out); }); }
}

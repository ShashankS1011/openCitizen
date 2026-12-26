// stand_dump <how many>: real woods as lists, for the far clumps (Tools/planet/make_far_woods.py): a line "node <needle share> <edge m>" for each square of
// 200 m, then for each tree: kind, place on the square in metres, height, crown radius, turn, lot, 1 if dead. Fallen trees are left out: nobody sees them from afar.
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetStands.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <random>
using namespace planet;
int main(int argc, char** argv) {
    const int wanted = argc > 1 ? std::atoi(argv[1]) : 40;
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42);
    auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    NatureParams q; natureOf("arden", q); t.setNature(map, q);
    std::mt19937 rng(11); std::normal_distribution<double> gauss; int kept[3] = {};
    for (int tries = 0; tries < 600000 && kept[0] + kept[1] + kept[2] < 3 * wanted; ++tries) {
        const Vec3d d = normalized(Vec3d(gauss(rng), gauss(rng), gauss(rng)));
        if (t.wildAt(d) < 1.0) { continue; }
        const TerrainSample s = t.sampleAt(d, 6.0); if (s.underWater() || s.heightM < 5) { continue; }
        if (wildWoods(t, d, s, t.slopeDegAt(d, 6.0), t.climateAt(d, s.heightM), 0.0) < 0.6) { continue; }
        const NodeId node = nodeContaining(d, levelForEdgeLength(p.radiusM, kStandNodeM));
        std::vector<StandTree> trees; scatterStands(t, node, trees); if (trees.size() < 300) { continue; }
        double needles = 0, all = 0; for (const StandTree& x : trees) { const double a = double(x.crownM) * double(x.crownM); all += a; needles += x.wood == Wood::Spruce || x.wood == Wood::Juniper ? a : 0; }
        const int kind = needles > 0.75 * all ? 0 : needles < 0.2 * all ? 2 : 1; if (kept[kind] >= wanted) { continue; } ++kept[kind];
        const double edge = nodeEdgeLengthM(node, p.radiusM); const Vec3d mid = nodeCenterDirection(node), e = normalized(cross(Vec3d(0, 0, 1), mid)), n = cross(mid, e);
        std::printf("node %.3f %.1f\n", needles / all, edge);
        for (const StandTree& x : trees) { if (x.fallen) { continue; } const Vec3d f = normalized(x.at.position) * p.radiusM - mid * p.radiusM; std::printf("%d %.2f %.2f %.2f %.2f %.3f %u %d\n", int(x.wood), dot(f, e), dot(f, n), double(x.heightM), double(x.crownM), double(x.at.yawRad), x.at.variant, int(x.dead)); }
    }
}

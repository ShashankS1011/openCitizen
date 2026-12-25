// How the woods of Arden are built: stand_stats [places, 40] [prior]: stems a hectare by thickness, roof, storeys, veterans, dead and fallen ones, and how
// much of the floor (within eyesight of a walker) its plants cover. A grown mixed wood in Europe: 250-450 stems, 10-30 of them thicker than 60 cm, roof 75-95 %.
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetStands.h"
#include "PlanetTerrain.h"
#include "PlanetUndergrowth.h"
#include "PlanetWoodland.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
using namespace planet;
int main(int argc, char** argv) {
    const int wanted = argc > 1 ? std::atoi(argv[1]) : 40;
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42);
    auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p);
    auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    NatureParams q; natureOf("arden", q); if (argc > 2 && !std::strcmp(argv[2], "prior")) { q.oldWoods = 0.0; }
    t.setNature(map, q);
    std::vector<double> roofs; std::mt19937 rng(5); std::normal_distribution<double> gauss; std::uniform_real_distribution<double> flat;
    static constexpr double Stem[] = {0.0165, 0.027, 0.027, 0.02, 0.05, 0.022};
    double area = 0, thick[5] = {}, kinds[6] = {}, dead = 0, fallen = 0, wide = 0, roofSum = 0, fully = 0, plants[8] = {}, low[5] = {}, floorArea = 0; int places = 0;
    for (int tries = 0; tries < 400000 && places < wanted; ++tries) {
        const Vec3d d = normalized(Vec3d(gauss(rng), gauss(rng), gauss(rng)));
        if (t.wildAt(d) < 1.0) { continue; }
        const TerrainSample s = t.sampleAt(d, 6.0); if (s.underWater() || s.heightM < 5) { continue; }
        if (wildWoods(t, d, s, t.slopeDegAt(d, 6.0), t.climateAt(d, s.heightM), 0.0) < 0.6) { continue; }
        const NodeId node = nodeContaining(d, levelForEdgeLength(p.radiusM, kStandNodeM));
        std::vector<StandTree> trees; scatterStands(t, node, trees); if (trees.size() < 60) { continue; }
        const double edge = nodeEdgeLengthM(node, p.radiusM); ++places; area += edge * edge / 1.0e4;
        for (const StandTree& x : trees) {
            const double cm = 100 * Stem[int(x.wood)] * x.heightM;
            if (x.fallen) { ++fallen; continue; }
            if (x.dead) { ++dead; continue; }
            ++thick[cm < 10 ? 0 : cm < 25 ? 1 : cm < 45 ? 2 : cm < 60 ? 3 : 4]; ++kinds[int(x.wood)]; wide += x.crownM > 6.0f;
        }
        const Vec3d mid = nodeCenterDirection(node), e = normalized(cross(Vec3d(0, 0, 1), mid)), n = cross(mid, e); int in = 0, two = 0;
        for (int k = 0; k < 2000; ++k) {
            const Vec3d at = normalized(mid + (e * (flat(rng) - .5) + n * (flat(rng) - .5)) * (0.6 * edge / p.radiusM)) * p.radiusM; int over = 0;
            for (const StandTree& x : trees) { if (x.dead) { continue; } const Vec3d f = normalized(x.at.position) * p.radiusM - at; over += dot(f, f) < double(x.crownM) * double(x.crownM); }
            in += over > 0; two += over > 1;
        }
        roofs.push_back(in / 2000.0); roofSum += in / 2000.0; fully += two / 2000.0;
        const NodeId tile = nodeContaining(d, levelForEdgeLength(p.radiusM, 32.0)); const double te = nodeEdgeLengthM(tile, p.radiusM); floorArea += te * te / 100.0;
        for (int k = 0; k < 8; ++k) { std::vector<ScatterInstance> got; scatterWoodFloor(t, tile, WoodPlant(k), got); plants[k] += double(got.size()); }
        for (int k = 0; k < 3; ++k) { std::vector<ScatterInstance> got; scatterLowPlants(t, tile, LowPlant(k), got); low[k] += double(got.size()); }
    }
    std::printf("%d woods, %.0f ha. Stems a hectare by thickness <10|25|45|60|more cm: %.0f %.0f %.0f %.0f %.1f; wide crowns %.1f; dead standing %.1f, fallen %.1f\n", places, area, thick[0] / area, thick[1] / area, thick[2] / area, thick[3] / area, thick[4] / area, wide / area, dead / area, fallen / area);
    std::printf("spruce %.0f oak %.0f hornbeam %.0f hazel %.0f juniper %.0f beech %.0f a hectare; roof %.0f %%, in two storeys %.0f %%\n", kinds[0] / area, kinds[1] / area, kinds[2] / area, kinds[3] / area, kinds[4] / area, kinds[5] / area, 100 * roofSum / places, 100 * fully / places);
    std::sort(roofs.begin(), roofs.end()); std::printf("roof of the most open, a quarter, half, three quarters, the closest: %.0f %.0f %.0f %.0f %.0f %%\n", 100 * roofs[0], 100 * roofs[roofs.size() / 4], 100 * roofs[roofs.size() / 2], 100 * roofs[roofs.size() * 3 / 4], 100 * roofs.back());
    std::printf("on 100 m2: fern %.1f tuft %.1f herb %.1f shrub %.2f young %.2f litter %.1f moss %.1f twigs %.1f | heather %.1f bilberry %.1f bracken %.1f\n", plants[0] / floorArea, plants[1] / floorArea, plants[2] / floorArea, plants[3] / floorArea, plants[4] / floorArea, plants[5] / floorArea, plants[6] / floorArea, plants[7] / floorArea, low[0] / floorArea, low[1] / floorArea, low[2] / floorArea);
}

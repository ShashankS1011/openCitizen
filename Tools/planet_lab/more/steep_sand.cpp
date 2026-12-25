// How much of a world's sand lies steeper than sand can? steep_sand [points] (Kharis): share over 36, 42, 50 degrees where sand is over 5 m deep, what stands beside the steepest, mean dune height
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
using namespace planet;
int main(int argc, char** argv) {
    const int count = argc > 1 ? std::atoi(argv[1]) : 40000;
    TerrainParams p = makeDesertParams(kKharisGroundM, 73); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/kharis/kharis_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/kharis/" + std::string(natureFile("kharis")))) { return 1; }
    NatureParams q; natureOf("kharis", q); q.greatDunes = 1.0; q.stoneHerds = 1.0; t.setNature(map, q);
    if (argc > 2) { std::printf("cell %.0f m\n", map->cellM()); } int sand = 0, over[3] = {}, shown = 0, thinned = 0, by[4] = {}; double deep = 0.0;
    for (int i = 0; i < count; ++i) {
        const double z = 1.0 - 2.0 * (i + 0.5) / count, a = 2.399963229728653 * i; const Vec3d d(std::sqrt(1 - z * z) * std::cos(a), std::sqrt(1 - z * z) * std::sin(a), z);
        if (t.wildAt(d) < 1.0) { continue; } const NatureSample m = t.natureAt(d, 0.0); if (m.sandM < 8.0) { continue; } const Landform f = t.landformAt(d, 4.0); const double left = m.sandM * (1.0 - f.aside); thinned += left < 0.5 * m.sandM; if (left < 5.0) { continue; }
        ++sand; deep += left; const double s = t.slopeDegAt(d, 8.0); over[0] += s > 36; over[1] += s > 42; over[2] += s > 50; if (s > 42) { ++by[f.aside > 0.02 && f.aside < 0.98 ? 0 : f.crater > 0.05 ? 1 : f.canyon > 0.01 ? 2 : 3]; if (shown++ < 10) { std::printf("  %.0f deg at %.4f %.4f sand %.0f (%.0f) aside %.2f crater %.2f canyon %.2f uphill %.2f\n", s, std::asin(d.z) * 180 / kPi, std::atan2(d.y, d.x) * 180 / kPi, m.sandM, left, f.aside, f.crater, f.canyon, length(m.uphill)); } }
    }
    std::printf("sand %d of %d points, mean %.0f m deep, thinned by half or more %d; over 36: %.2f %%, 42: %.2f %%, 50: %.2f %%; of those over 42: at an edge %d, crater %d, canyon %d, open %d\n", sand, count, deep / sand, thinned, 100. * over[0] / sand, 100. * over[1] / sand, 100. * over[2] / sand, by[0], by[1], by[2], by[3]);
}

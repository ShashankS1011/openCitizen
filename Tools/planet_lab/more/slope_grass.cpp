// How much of a full sward the field grass keeps where the ground is steep, as the wild country has it: slope_grass <lat> <lon> [reach m]
// Per ten metres of a grid: slope, rain, density of the pages, and what it is made of.
#include "PlanetNature.h"
#include "PlanetPreview.h"
#include "PlanetScatter.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include "PlanetWoodland.h"
#include <cstdio>
#include <cstdlib>
#include <memory>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 3) { return 2; }
    const std::string root = "Content/Terrain/Stamps/arden/"; TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest(root + "arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load(root + natureFile("arden"))) { return 1; } NatureParams q; natureOf("arden", q); if (const char* v = std::getenv("HEATH")) { q.heathTurf = std::atof(v); } t.setNature(map, q);
    const double la = std::atof(argv[1]) * kPi / 180, lo = std::atof(argv[2]) * kPi / 180, reach = argc > 3 ? std::atof(argv[3]) : 30.;
    const Vec3d up(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), east = normalized(cross({0., 0., 1.}, up)), north = cross(up, east);
    std::printf("  north   east  slope2 slope6  rain  turf straw sedge  bare  density tall  growth\n");
    for (int y = 2; y >= -2; --y) { for (int x = -2; x <= 2; ++x) {
        const Vec3d d = normalized(up * p.radiusM + north * (y * reach / 2) + east * (x * reach / 2)); const TerrainSample s = t.sampleAt(d, 0.); const double steep = t.slopeDegAt(d, 2.); const Climate c = t.climateAt(d, s.heightM);
        const Flora f = wildFlora(t, d, s, steep, c, t.natureAt(d, 0.).flow, 0.); const auto site = meadowSiteAt(t, nullptr, d, s, steep, 0.); const auto mix = groundMixAt(t, d, s, steep, 1.); auto g = groundGrowthAt(d * p.radiusM, p.seed, mix.forest, s.flowMask); shelterForestFloor(g, d * p.radiusM, p.seed, mix.forest);
        std::printf("%7.0f%7.0f%8.1f%7.1f%6.2f%6.2f%6.2f%6.2f%6.2f%8.2f%6.2f%6.2f x %.2f, wood %.2f\n", y * reach / 2, x * reach / 2, steep, t.slopeDegAt(d, 6.), c.moisture, f.turf, f.straw, f.sedge, f.scuff, site.density, site.pasture, g.grassChance, g.grassSpread, mix.forest); } }
    return 0;
}

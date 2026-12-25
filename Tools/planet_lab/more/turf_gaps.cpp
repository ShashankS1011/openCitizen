// How much of the ground the turf covers around a place, and why it is thin where it is: turf_gaps <lat> <lon> <heading> <metres ahead> (THICK= HAY=)
#include "PlanetChunkMesh.h"
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetPreview.h"
#include "PlanetScatter.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include "PlanetWoodland.h"
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 5) { return 2; }
    const std::string root = "Content/Terrain/Stamps/arden/"; TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest(root + "arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load(root + natureFile("arden"))) { return 1; } NatureParams q; natureOf("arden", q);
    if (const char* v = std::getenv("THICK")) { q.thickTurf = std::atof(v); } if (const char* v = std::getenv("HAY")) { q.tallMeadow = std::atof(v); } if (const char* v = std::getenv("HEATH")) { q.heathTurf = std::atof(v); } t.setNature(map, q);
    const double la = std::atof(argv[1]) * kPi / 180, lo = std::atof(argv[2]) * kPi / 180, h = std::atof(argv[3]) * kPi / 180, reach = std::atof(argv[4]);
    const Vec3d up(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), east = normalized(cross({0., 0., 1.}, up)), north = cross(up, east), f = north * std::cos(h) + east * std::sin(h), r = east * std::cos(h) - north * std::sin(h);
    for (const char* what : {"plants .", "tall", "growth", "spread"}) { std::printf("%s, 0..9 (far row first, %g m a step)\n", what, reach / 24.);
        for (int y = 24; y >= 0; --y) { for (int x = -30; x <= 30; ++x) { const Vec3d d = normalized(up * p.radiusM + f * (y * reach / 24.) + r * (x * reach / 24.)); const TerrainSample s = t.sampleAt(d, 0.); const double steep = t.slopeDegAt(d, 2.);
            const auto site = meadowSiteAt(t, nullptr, d, s, steep, 0.); const auto mix = groundMixAt(t, d, s, steep, 1.); auto g = groundGrowthAt(d * p.radiusM, p.seed, mix.forest, s.flowMask); shelterForestFloor(g, d * p.radiusM, p.seed, mix.forest);
            const double v = what[0] == 'p' ? site.density : what[0] == 't' ? site.pasture : what[0] == 'g' ? g.grassChance : g.grassSpread - .3; std::putchar('0' + int(clampd(v * 9.99, 0., 9.))); } std::putchar('\n'); } }
    return 0;
}

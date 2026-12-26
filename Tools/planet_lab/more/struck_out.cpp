// Along a line of sight: how much of the wood the old map of biomes struck out. Arguments: planet_biomes.json lat lon heading.
#include "PlanetBiomes.h"
#include "PlanetNature.h"
#include "PlanetScatter.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
using namespace planet;
int main(int, char** a) {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load(std::string("Content/Terrain/Stamps/arden/") + natureFile("arden"))) { return 1; } t.setNature(map, ardenNature());
    BiomeRegistry reg; std::printf("json %d\n", reg.loadFromJsonFile(a[1]));
    const double g = kPi / 180.0, la = std::atof(a[2]) * g, lo = std::atof(a[3]) * g, he = std::atof(a[4]) * g; const Vec3d up(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), east = normalized(cross(Vec3d(0, 0, 1), up)), north = cross(up, east), way = north * std::cos(he) + east * std::sin(he), side = east * std::cos(he) - north * std::sin(he);
    for (int k = 0; k < 8; ++k) { double c = 0, gone = 0; int n = 0; for (int i = 0; i < 400; ++i) { const double f = (500. * k + 1.25 * i), q = f * .7 * (std::fmod(i * .618, 1.) - .5) * 2.; const Vec3d d = normalized(up + (way * f + side * q) * (1 / t.radiusM())); const auto s = t.sampleAt(d, 0.); const double sl = t.slopeDegAt(d), w = wildWoods(t, d, s, sl, t.climateAt(d, s.heightM), 0.); const ResolvedBiome b = reg.resolveAt(t, d, s, sl);
            for (int m = 0; m < 2; ++m) { const auto* def = reg.findBiome(m ? b.secondary : b.primary); if (def && !def->slot(EBiomeScatterSlot::Trees).enabled) { gone += w * (m ? 1 - b.primaryWeight : b.primaryWeight); } } c += w; ++n; }
        std::printf("%4d-%4d m: cover %.2f, struck out %.0f %%\n", 500 * k, 500 * k + 500, c / n, 100 * gone / std::max(c, 1e-9)); }
}

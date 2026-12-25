// rock_damp: what the ground shader can read of the climate on bare rock (its green over its red, the plants beside it), by the air's moisture there.
#include <algorithm>
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include "PlanetForest.h"
#include "PlanetScatter.h"
#include "PlanetWoodland.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
using namespace planet;
int main(int argc, char** argv) {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    NatureParams rules; natureOf("arden", rules); t.setNature(map, rules); 
    const int n = argc > 1 ? std::atoi(argv[1]) : 60000;
    double hue[10] = {}, green[10] = {}, count[10] = {}, low[10], high[10]; std::fill(low, low + 10, 9.0); std::fill(high, high + 10, 0.0);
    for (int i = 0; i < n; ++i) {
        const double z = 1.0 - 2.0 * (i + 0.5) / n, a = 2.399963 * i, q = std::sqrt(1.0 - z * z); const Vec3d d(q * std::cos(a), q * std::sin(a), z);
        const TerrainSample s = t.sampleAt(d, 30.0); if (s.underWater() || s.heightM > 1500.0) { continue; }
        const double slope = t.slopeDegAt(d, 30.0); if (slope < 34.0) { continue; }
        const SurfaceColour k = surfaceColourAt(t, d, s, slope, 30.0); if (k.rock < 0.6) { continue; }
        const Climate air = t.climateAt(d, s.heightM); const int b = std::min(9, static_cast<int>(air.moisture * 10.0)); const double h = k.ground.y / k.ground.x;
        hue[b] += h; low[b] = std::min(low[b], h); high[b] = std::max(high[b], h); green[b] += k.plants; count[b] += 1.0;
    }
    for (int b = 0; b < 10; ++b) { if (count[b] > 0.0) { std::printf("moisture %.1f: %4.0f places, green/red %.3f (%.3f to %.3f), plants %.3f\n", b * 0.1, count[b], hue[b] / count[b], low[b], high[b], green[b] / count[b]); } }
}

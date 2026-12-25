// Woods of Arden under the plain rule and with glades (NatureParams::mosaic): how much there is, and where it moves.
#include "PlanetNature.h"
#include "PlanetScatter.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
using namespace planet;
int main() {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p), u(p); auto map = std::make_shared<NatureMap>(); if (!map->load(std::string("Content/Terrain/Stamps/arden/") + natureFile("arden"))) { return 1; } t.setNature(map, ardenNature()); NatureParams open = ardenNature(); open.mosaic = 1.0; u.setNature(map, open);
    double was = 0, is = 0, land = 0, lost = 0, won = 0; int thick[2] = {}, bare[2] = {}; const int N = 24000;
    for (int i = 0; i < N; ++i) { const double z = 1 - (2. * i + 1) / N, r = std::sqrt(1 - z * z), w = i * 2.399963229728653; const Vec3d d(r * std::cos(w), r * std::sin(w), z);
        const auto s = t.sampleAt(d, 0.); if (s.heightM < 1.5 || heightAboveWaterM(s) < .3 || t.wildAt(d) < 1) { continue; }
        const double slope = t.slopeDegAt(d), a = wildWoods(t, d, s, slope, t.climateAt(d, s.heightM), 0.), b = wildWoods(u, d, u.sampleAt(d, 0.), slope, u.climateAt(d, s.heightM), 0.);
        ++land; was += a; is += b; lost += std::max(0., a - b); won += std::max(0., b - a); thick[0] += a > .5; thick[1] += b > .5; bare[0] += a < .02; bare[1] += b < .02; }
    std::printf("land points %.0f: mean wood plain %.4f, with glades %.4f; lost %.4f, won %.4f; closed wood %.1f -> %.1f %%, no wood %.1f -> %.1f %%\n", land, was / land, is / land, lost / land, won / land, 100. * thick[0] / land, 100. * thick[1] / land, 100. * bare[0] / land, 100. * bare[1] / land);
}

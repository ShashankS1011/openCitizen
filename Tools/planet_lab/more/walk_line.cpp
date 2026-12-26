// What stands along a line over Arden: height, height over the water, slope, how thick the wood, the nearest river. Arguments: lat lon heading step_m steps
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
    const double g = kPi / 180.0, la = std::atof(a[1]) * g, lo = std::atof(a[2]) * g, he = std::atof(a[3]) * g, step = std::atof(a[4]); const int n = std::atoi(a[5]);
    const Vec3d up(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), east = normalized(cross(Vec3d(0, 0, 1), up)), north = cross(up, east), way = north * std::cos(he) + east * std::sin(he);
    for (int i = 0; i <= n; ++i) { const double w = i * step / t.radiusM(); const Vec3d d = normalized(up * std::cos(w) + way * std::sin(w)); const auto s = t.sampleAt(d, 0.); const double slope = t.slopeDegAt(d);
        std::printf("%6.0f m  lat %.5f lon %.5f  height %7.1f  over water %7.1f  slope %4.1f  wood %.2f  river %6.0f m (half %.0f)\n", i * step, std::asin(d.z) / g, std::atan2(d.y, d.x) / g, s.heightM, std::min(heightAboveWaterM(s), 9999.), slope, wildWoods(t, d, s, slope, t.climateAt(d, s.heightM), 0.), std::min(s.riverMiddleM, 99999.), s.riverHalfM); }
}

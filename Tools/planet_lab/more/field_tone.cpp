// What colour the open fields have from above (country map, before the ground shader): field_tone [lat lon ...]; then the mean of many meadows.
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
using namespace planet;
int main(int argc, char** argv) {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42);
    auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank; TerrainModel t(p);
    auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    NatureParams q; natureOf("arden", q); t.setNature(map, q);
    const auto of = [&](const Vec3d& d, double fine) { return surfaceColourAt(t, d, t.sampleAt(d, fine), t.slopeDegAt(d, 10.0), fine); };
    for (int i = 1; i + 1 < argc; i += 2) {
        const double la = std::atof(argv[i]) * kPi / 180, lo = std::atof(argv[i + 1]) * kPi / 180; const Vec3d d(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la));
        const SurfaceColour s = of(d, 10.0); std::printf("%9.4f %9.4f ground %.3f %.3f %.3f plants %.2f trees %.2f\n", la * 180 / kPi, lo * 180 / kPi, s.ground.x, s.ground.y, s.ground.z, s.plants, s.canopy);
    }
    double sum[4][5] = {};
    for (int i = 0; i < 30000; ++i) {
        const double z = -1 + 2 * (i + 0.5) / 30000, a = 2.399963 * i, f = std::sqrt(1 - z * z); const Vec3d d(f * std::cos(a), f * std::sin(a), z);
        const TerrainSample at = t.sampleAt(d, 50.0); if (at.underWater() || at.heightM < 2) { continue; }
        const SurfaceColour s = of(d, 50.0); const int k = s.canopy > 0.4 ? 3 : s.plants > 0.7 ? 2 : s.plants > 0.35 ? 1 : 0;
        const Vec3d c = k == 3 ? s.albedo : s.ground; sum[k][0] += c.x; sum[k][1] += c.y; sum[k][2] += c.z; sum[k][3] += s.plants; sum[k][4] += 1;
    }
    const char* what[] = {"bare", "thin green", "meadow", "wood"};
    for (int k = 0; k < 4; ++k) { const double n = std::max(1.0, sum[k][4]); std::printf("%-10s %6.0f places  %.3f %.3f %.3f  plants %.2f\n", what[k], sum[k][4], sum[k][0] / n, sum[k][1] / n, sum[k][2] / n, sum[k][3] / n); }
}

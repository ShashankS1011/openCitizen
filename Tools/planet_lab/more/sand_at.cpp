// The sand's numbers along a line from a camera: sand_at lat lon heading eye_m first_m last_m (Kharis)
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
    if (argc < 7) { return 1; } TerrainParams p = makeDesertParams(kKharisGroundM, 73); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/kharis/kharis_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/kharis/" + std::string(natureFile("kharis")))) { return 1; } t.setNature(map, kharisNature()); std::printf("dunes %s\n", t.lacksDunes() ? "MISSING" : "loaded");
    const double la = std::atof(argv[1]) * kPi / 180, lo = std::atof(argv[2]) * kPi / 180, az = std::atof(argv[3]) * kPi / 180, a = std::atof(argv[5]), b = std::atof(argv[6]); const Vec3d up(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e = normalized(cross(Vec3d(0, 0, 1), up)), n = cross(up, e), way = n * std::cos(az) + e * std::sin(az), side = e * std::cos(az) - n * std::sin(az);
    for (int k = 0; k < 24; ++k) { const double x = a + (b - a) * k / 23.; std::printf("%6.0f m:", x); for (const double off : {-.5, 0., .5}) { const Vec3d d = normalized(up + (way * x + side * (off * x)) * (1 / p.radiusM)); const NatureSample s = t.natureAt(d, 4.); const DuneLie l = t.dunesLieAt(d, s.sandM, 4.); const TerrainSample q = t.sampleAt(d, 4.); std::printf("  h %6.1f sand %5.1f lie %5.1f of %5.1f thin %.2f wild %.1f", q.heightM, s.sandM, l.sandM, l.levelM, l.thin, t.wildAt(d));
        for (const double fine : {4., 40., 290., 310.}) { const SurfaceColour c = surfaceColourAt(t, d, q, 3., fine); std::printf(" %.2f", c.sand); } std::printf(" |"); } std::printf("\n"); }
}

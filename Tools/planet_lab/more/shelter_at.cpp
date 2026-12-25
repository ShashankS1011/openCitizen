// How sheltered the water is round a place, and how deep: shelter_at lat lon edge_m (one figure a cell: first how sheltered, then openWaterAt, '.' land)
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 4) { return 1; } TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    const double lat = std::atof(argv[1]) * kPi / 180, lon = std::atof(argv[2]) * kPi / 180, edge = std::atof(argv[3]); const Vec3d up(std::cos(lat) * std::cos(lon), std::cos(lat) * std::sin(lon), std::sin(lat)), e = normalized(cross(Vec3d(0, 0, 1), up)), n = cross(up, e);
    for (const double shores : {0., 1.}) { NatureParams q = ardenNature(); q.shores = shores; t.setNature(map, q); std::printf("shores %.0f\n", shores); for (int j = 15; j >= -15; --j) { for (int i = -30; i <= 30; ++i) { const Vec3d d = normalized(up + (e * (i * edge / 60) + n * (j * edge / 30)) * (1 / p.radiusM)); std::putchar(t.heightAt(d, 90.) > 0 ? '.' : '0' + int(9.99 * (shores > 0 ? t.openWaterAt(d) : t.shelterAt(d)))); } std::putchar('\n'); } }
}

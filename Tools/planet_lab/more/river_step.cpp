// river_step <world> <lat> <lon> <heading> <half width m>: what the rivers and the lakes say on a short line across a step of the land.
#include "PlanetHydrology.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <string>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 6) { return 2; }
    const bool dry = !std::strcmp(argv[1], "kharis");
    TerrainParams p = dry ? makeDesertParams(kKharisGroundM, 73) : makeEarthlikeParams(kArdenRadiusM, 42);
    const std::string home = std::string("Content/Terrain/Stamps/") + argv[1] + "/"; auto bank = std::make_shared<StampBank>(); bank->loadManifest(home + argv[1] + "_stamps_manifest.json"); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load(home + std::string(natureFile(argv[1])))) { return 1; }
    const double r = p.radiusM, deg = 3.14159265358979 / 180, la = std::atof(argv[2]) * deg, lo = std::atof(argv[3]) * deg, h = std::atof(argv[4]) * deg;
    const Vec3d c(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e0 = normalized(cross(Vec3d(0, 0, 1), c)), n0 = cross(c, e0), way = n0 * std::cos(h) + e0 * std::sin(h);
    TerrainModel t(p); t.setNature(map, dry ? kharisNature() : ardenNature());
    for (int i = -6; i <= 6; ++i) {
        const Vec3d d = normalized(c * r + way * (i * std::atof(argv[5]) / 6)); const TerrainSample s = t.sampleAt(d, 1.0);
        const RiverSample q = t.riverAt(d);
        std::printf("floor %9.1f off %7.1f half %5.1f level %8.1f | ", std::max(q.floorM, -9999.0), std::min(q.distanceM, 9999.0), q.halfWidthM, q.waterHeightM);
        std::printf("%7.1f m: %8.2f water %8.1f middle %9.0f half %5.1f | bake lake %8.1f\n", i * std::atof(argv[5]) / 6, s.heightM, s.waterHeightM, std::min(s.riverMiddleM, 1e6), s.riverHalfM, map->lakeAt(d));
    }
}

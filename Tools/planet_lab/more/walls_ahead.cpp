// walls_ahead <world> <lat> <lon> <heading> <from km> <to km>: every place on a straight line ahead where the land rises more than 8 m in a metre, what stands there and how high the wall is.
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
    if (argc < 7) { return 2; }
    const bool dry = !std::strcmp(argv[1], "kharis");
    TerrainParams p = dry ? makeDesertParams(kKharisGroundM, 73) : makeEarthlikeParams(kArdenRadiusM, 42);
    const std::string home = std::string("Content/Terrain/Stamps/") + argv[1] + "/"; auto bank = std::make_shared<StampBank>(); bank->loadManifest(home + argv[1] + "_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load(home + std::string(natureFile(argv[1])))) { return 1; }
    t.setNature(map, dry ? kharisNature() : ardenNature()); const double r = p.radiusM, deg = 3.14159265358979 / 180;
    const double la = std::atof(argv[2]) * deg, lo = std::atof(argv[3]) * deg, h = std::atof(argv[4]) * deg;
    const Vec3d c(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e0 = normalized(cross(Vec3d(0, 0, 1), c)), n0 = cross(c, e0), way = n0 * std::cos(h) + e0 * std::sin(h);
    double last = -1e9, low = 0; int run = 0;
    for (double s = std::atof(argv[5]) * 1000; s < std::atof(argv[6]) * 1000; s += 1) {
        const Vec3d d = normalized(c * std::cos(s / r) + way * std::sin(s / r)); const double here = t.heightAt(d, 1.0);
        if (last > -1e8 && std::fabs(here - last) > 4) { if (!run++) { low = last; const TerrainSample q = t.sampleAt(d, 1.0); std::printf("%.0f m: %.5f %.5f  from %.1f", s, std::asin(d.z) / deg, std::atan2(d.y, d.x) / deg, low); std::printf(" river %.0f m off, half %.0f", q.riverMiddleM, q.riverHalfM); } }
        else if (run) { std::printf(" to %.1f in %d m\n", last, run); run = 0; }
        last = here;
    }
}

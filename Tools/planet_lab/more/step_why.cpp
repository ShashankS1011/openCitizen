// step_why <world> <lat> <lon> <heading> <half width m> <step m>: the land's parts on a short line across a step, with each of the big forms left out in turn.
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
    auto map = std::make_shared<NatureMap>(); if (!map->load(home + std::string(natureFile(argv[1])))) { return 1; }
    const double r = p.radiusM, deg = 3.14159265358979 / 180, la = std::atof(argv[2]) * deg, lo = std::atof(argv[3]) * deg, h = std::atof(argv[4]) * deg;
    const Vec3d c(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e0 = normalized(cross(Vec3d(0, 0, 1), c)), n0 = cross(c, e0), way = n0 * std::cos(h) + e0 * std::sin(h);
    const char* names[] = {"all", "gorges", "hills", "outcrops", "strata", "terraces", "crest", "shores", "loops", "wild"};
    for (int k = 0; k < 10; ++k) {
        NatureParams n = dry ? kharisNature() : ardenNature();
        double* off[] = {nullptr, &n.gorges, &n.hills, &n.outcrops, &n.strata, &n.terraces, &n.crestM, &n.shores, &n.riverLoops, nullptr}; if (off[k]) { *off[k] = 0; }
        TerrainModel t(p); t.setNature(map, n);
        std::printf("%-9s", names[k]);
        for (int i = -4; i <= 4; ++i) { const Vec3d d = normalized(c * r + way * (i * std::atof(argv[5]) / 4)); if (k == 9) { std::printf(" %8.3f", t.wildAt(d)); } else { std::printf(" %8.2f", t.heightAt(d, std::atof(argv[6]))); } } std::puts("");
    }
}

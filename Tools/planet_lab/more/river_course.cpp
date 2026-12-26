// The course of the rivers: river_course arden|kharis. How many pieces and how sharply they turn, with the corners cut and as the map lays them; how far
// the water moved; time to lay them, and time to ask.
#include "PlanetHydrology.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>
#include <random>
#include <string>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    const bool dry = argc > 1 && !std::strcmp(argv[1], "kharis"); const std::string world = dry ? "kharis" : "arden", root = "Content/Terrain/Stamps/" + world + "/";
    TerrainParams p = dry ? makeDesertParams(kKharisGroundM, 73) : makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest((root + world + "_stamps_manifest.json").c_str()); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load(root + natureFile(world.c_str()))) { std::printf("no map\n"); return 1; }
    const auto now = [] { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); };
    TerrainModel t[2] = {TerrainModel(p), TerrainModel(p)}; NatureParams q = dry ? kharisNature() : ardenNature(); const bool loops = argc > 2 && !std::strcmp(argv[2], "loops"); const double most = q.riverLoops;
    for (int n = 0; n < 4; ++n) { const int k = 1 - n % 2; q.priorRivers = !loops && k == 1; q.riverLoops = loops && k == 1 ? 0.0 : most; const double from = now(); t[k].setNature(map, q); std::printf("%s: laid in %.2f s, %zu pieces in the map\n", k ? "cornered" : "rounded", now() - from, map->reaches().size()); }
    // Places on rivers: how far apart the two middles are, whether the water agrees, what a question costs.
    std::mt19937_64 r(4); std::normal_distribution<double> g; std::vector<Vec3d> places; 
    while (places.size() < 4000) { const Vec3d d = normalized(Vec3d(g(r), g(r), g(r))); if (t[1].wildAt(d) >= 1.0 && t[1].sampleAt(d, 0.0).riverMiddleM < 200.0) { places.push_back(d); } }
    double worst = 0.0, sum = 0.0, water = 0.0, land = 0.0; int lost = 0, moved = 0;
    for (const Vec3d& d : places) { const TerrainSample a = t[0].sampleAt(d, 0.0), b = t[1].sampleAt(d, 0.0); if (a.riverHalfM <= 0.0) { ++lost; continue; }
        const double x = std::fabs(a.riverMiddleM - b.riverMiddleM); worst = std::max(worst, x); sum += x; water = std::max(water, std::fabs(a.waterHeightM - b.waterHeightM)); const double h = std::fabs(a.heightM - b.heightM); land += h; moved += h > 5.0; }
    std::printf("beside rivers: middle moved %.1f m on the average, %.0f at most; %d rivers gone; ground moved %.2f m on the average, %d of 4000 places by more than 5 m\n", sum / 4000, worst, lost, land / 4000, moved);
    for (int k = 0; k < 2; ++k) { const double from = now(); double s = 0.0; for (int n = 0; n < 10; ++n) { for (const Vec3d& d : places) { s += t[k].sampleAt(d, 2.0).heightM; } } std::printf("%s: %.2f microseconds a question beside a river (%.0f)\n", k ? "cornered" : "rounded", (now() - from) / 4e4 * 1e6, s / 1e6); }
}

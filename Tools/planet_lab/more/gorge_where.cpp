// Where rivers have sawn gorges, and in what country: gorge_where arden|kharis. The land with gorges against the land without, at random places on
// rivers, sorted by how hilly the map says it is there; then the same at the fixed views.
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <algorithm>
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
    TerrainModel with(p), without(p); NatureParams q = dry ? kharisNature() : ardenNature(); with.setNature(map, q); q.gorges = 0.0; without.setNature(map, q);
    const auto line = [&](const char* name, const Vec3d& d) {
        const TerrainSample a = with.sampleAt(d, 2.0), b = without.sampleAt(d, 2.0); const NatureSample n = with.natureAt(d, 2.0);
        std::printf("%-16s height %7.1f, without %7.1f, water %7.1f | rugged %.3f hard %.2f alluvium %.2f flow %.2f rock %.2f\n", name, a.heightM, b.heightM, a.waterHeightM, n.rugged, n.hard, n.alluvium, n.flow, n.rock); };
    const auto at = [](double la, double lo) { const double k = std::acos(-1.0) / 180.0; return Vec3d(std::cos(la * k) * std::cos(lo * k), std::cos(la * k) * std::sin(lo * k), std::sin(la * k)); };
    if (!dry) {
        const struct { const char* name; double la, lo; } views[] = {{"plain 300 m", 28.79476, 100.71912}, {"plain 300 m b", 28.83152, 100.72782}, {"ravine", -9.54537, -80.33434}, {"river wall", 22.06425, -60.885}, {"river dome", 34.8324, -161.4856}, {"fast flight", 22.01, -60.96}, {"forest wall", 22.01119, 55.97909}};
        for (const auto& v : views) { line(v.name, at(v.la, v.lo)); }
    }
    std::mt19937_64 r(9); std::normal_distribution<double> g; const double edge[] = {0, .01, .02, .03, .045, .06, .08, .12, .2, 9}; int all[9] = {}, cut[9] = {}; double deep[9] = {};
    for (int k = 0; k < 400000; ++k) {
        const Vec3d d = normalized(Vec3d(g(r), g(r), g(r))); if (with.wildAt(d) < 1.0) { continue; }
        const NatureSample n = with.natureAt(d, 2.0); const TerrainSample a = with.sampleAt(d, 2.0); if (a.riverHalfM < 4.0 || a.riverMiddleM > 60.0 + a.riverHalfM || a.heightM < 3.0) { continue; }
        const double lift = a.heightM - without.sampleAt(d, 2.0).heightM; int b = 0; while (b < 8 && n.rugged >= edge[b + 1]) { ++b; } ++all[b]; if (lift > 3.0) { ++cut[b]; deep[b] += lift; }
    }
    for (int b = 0; b < 9; ++b) { std::printf("rugged %.3f to %.3f: %5d river places, %4.1f %% in a gorge, its floor lifted by %.0f m on the average\n", edge[b], edge[b + 1], all[b], all[b] ? 100.0 * cut[b] / all[b] : 0.0, cut[b] ? deep[b] / cut[b] : 0.0); }
    // Before 24 December one river place in fourteen of the level country lay in a trench 30 m deep with walls of bare rock.
    if (cut[0] + cut[1] > 0) { std::printf("FAILED: %d gorges in level country\n", cut[0] + cut[1]); return 1; }
    std::printf("rivers of the level country lie in their meadows\n");
}

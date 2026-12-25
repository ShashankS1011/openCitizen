// relief_stats [places, 300] [kharis]: height range within 50, 200 and 1000 m at random places of the low open country: a tenth, a quarter, half, three quarters
// and nine tenths of them have less. Without hills and draws, without draws, and as it is. (Real country the same way: ../relief_real.py.)
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    const int wanted = argc > 1 ? std::atoi(argv[1]) : 300; const bool desert = argc > 2 && !std::strcmp(argv[2], "kharis"); const std::string world = desert ? "kharis" : "arden";
    TerrainParams p = desert ? makeDesertParams(kKharisGroundM, 73) : makeEarthlikeParams(kArdenRadiusM, 42);
    auto bank = std::make_shared<StampBank>(); bank->loadManifest(("Content/Terrain/Stamps/" + world + "/" + world + "_stamps_manifest.json").c_str()); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/" + world + "/" + std::string(natureFile(world.c_str())))) { return 1; }
    TerrainModel lands[3] = {TerrainModel(p), TerrainModel(p), TerrainModel(p)}; NatureParams q; natureOf(world.c_str(), q);
    lands[2].setNature(map, q); q.draws = 0.0; lands[1].setNature(map, q); q.hills = 0.0; lands[0].setNature(map, q);
    std::mt19937 rng(9); std::normal_distribution<double> gauss; std::vector<double> got[3][3]; int n = 0;
    while (n < wanted) {
        const Vec3d at = normalized(Vec3d(gauss(rng), gauss(rng), gauss(rng))); if (lands[0].wildAt(at) < 1.0) { continue; }
        const NatureSample m = lands[0].natureAt(at, 0.0); if ((!desert && m.heightM < 25.0) || m.rugged > 0.10 || m.sandM > 4.0) { continue; }
        ++n; const Vec3d e = normalized(cross(Vec3d(0, 0, 1), at)), s = cross(at, e); const double r[] = {50.0, 200.0, 1000.0};
        for (int t = 0; t < 3; ++t) { for (int w = 0; w < 3; ++w) { double low = 1e9, high = -1e9; constexpr int N = 14;
            for (int j = -N; j <= N; ++j) { for (int i = -N; i <= N; ++i) { if (i * i + j * j > N * N) { continue; } const double h = lands[t].heightAt(normalized(at + (e * double(i) + s * double(j)) * (r[w] / N / p.radiusM)), 1.0); low = std::min(low, h); high = std::max(high, h); } }
            got[t][w].push_back(high - low); } }
    }
    const char* names[] = {"plain", "+ hills", "+ draws"};
    for (int t = 0; t < 3; ++t) { std::printf("%-8s", names[t]); for (int w = 0; w < 3; ++w) { auto& v = got[t][w]; std::sort(v.begin(), v.end()); std::printf(" |"); for (double f : {.1, .25, .5, .75, .9}) { std::printf(" %6.1f", v[size_t(f * double(v.size()))]); } } std::printf("\n"); }
}

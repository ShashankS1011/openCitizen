// What a height costs with the bumps of the open country and without, and a near patch of the mesh: bump_cost arden|kharis
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <chrono>
#include <cmath>
#include <cstdio>
#include <memory>
#include <string>
using namespace planet;
int main(int argc, char** argv) {
    const std::string w = argc > 1 ? argv[1] : "arden", root = "Content/Terrain/Stamps/" + w + "/"; const bool dry = w == "kharis";
    TerrainParams p = dry ? makeDesertParams(kKharisGroundM, 73) : makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest(root + w + "_stamps_manifest.json"); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load(root + natureFile(w.c_str()))) { return 1; }
    for (int k = 0; k < 2; ++k) { TerrainModel t(p); NatureParams q; natureOf(w.c_str(), q); q.bumps = k; t.setNature(map, q); double sum = 0; int n = 0; double took = 0;
        for (int i = 0; i < 400; ++i) { const double z = 1 - 2 * (i + .5) / 400, a = i * 2.399963, f = std::sqrt(1 - z * z); const Vec3d d(f * std::cos(a), f * std::sin(a), z); if (t.wildAt(d) < 1 || t.sampleAt(d, 0).underWater()) { continue; }
            const Vec3d e = normalized(cross(Vec3d(.1, .2, .97), d)); const auto s = std::chrono::steady_clock::now(); for (int j = 0; j < 400; ++j) { sum += t.heightAt(normalized(d + e * (j / t.radiusM())), 0.0); ++n; } took += std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - s).count(); }
        std::printf("%s bumps %d: %.2f us a height (%d, %.0f)\n", w.c_str(), k, took / n, n, sum / n); }
}

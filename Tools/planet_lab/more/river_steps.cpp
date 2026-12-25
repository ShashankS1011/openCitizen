// Has the ground beside looping rivers a step anywhere? river_steps <lat> <lon> <span m>: heights on a grid of 1.5 m; how many neighbours differ by more than a cut
// bank may (45 degrees and a half metre), with the loops and without them.
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + natureFile("arden"))) { return 1; }
    const double span = argc > 3 ? std::atof(argv[3]) : 1500.0, cell = 1.5; const int n = static_cast<int>(span / cell);
    for (int k = 0; k < 2; ++k) { TerrainModel t(p); NatureParams q = ardenNature(); if (k) { q.riverLoops = 0.0; } t.setNature(map, q);
        for (int at = 1; at + 1 < argc; at += 3) { const double la = std::atof(argv[at]) * kPi / 180.0, lo = std::atof(argv[at + 1]) * kPi / 180.0;
            const Vec3d up(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), east = normalized(Vec3d(-up.y, up.x, 0.0)), north = cross(up, east); const double r = t.radiusM();
            std::vector<float> h(static_cast<size_t>(n * n)); for (int j = 0; j < n; ++j) { for (int i = 0; i < n; ++i) { h[static_cast<size_t>(j * n + i)] = static_cast<float>(t.heightAt(normalized(up + east * ((i - n / 2) * cell / r) + north * ((j - n / 2) * cell / r)), 1.0)); } }
            int over = 0, wet = 0; double worst = 0.0; int wi = 0, wj = 0; for (int j = 0; j + 1 < n; ++j) { for (int i = 0; i + 1 < n; ++i) { const size_t o = static_cast<size_t>(j * n + i); const double d = std::max(std::fabs(h[o + 1] - h[o]), std::fabs(h[o + static_cast<size_t>(n)] - h[o])); over += d > 2.0; ++wet; if (d > worst) { worst = d; wi = i; wj = j; } } }
            std::printf("%s %.4f %.4f: %d of %d neighbours differ by more than 2 m, the most %.2f m at %.0f m east %.0f m north\n", k ? "straight" : "loops   ", la * 180 / kPi, lo * 180 / kPi, over, wet, worst, (wi - n / 2) * cell, (wj - n / 2) * cell); } }
}

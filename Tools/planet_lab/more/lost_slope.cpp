// How much of the ground's steepness a coarse picture loses: over 1.2 km squares, the mean square of the slope at every fineness, by how steep the map says the country is.
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <mutex>
#include <thread>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    for (const bool arden : {true, false}) { const std::string name = arden ? "arden" : "kharis"; TerrainParams p = arden ? makeEarthlikeParams(kArdenRadiusM, 42) : makeDesertParams(kKharisGroundM, 73);
        auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/" + name + "/" + name + "_stamps_manifest.json"); p.stampBank = bank;
        TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/" + name + "/" + natureFile(name))) { return 1; } t.setNature(map, arden ? ardenNature() : kharisNature());
        constexpr int kSteps = 7; struct Row { double map2, rugged, hard, sand; std::array<double, kSteps> g2; double tail; }; std::vector<Row> rows; std::mutex mine; std::vector<std::thread> hands; const int many = argc > 1 ? 4000 : 1400;
        for (int w = 0; w < 14; ++w) { hands.emplace_back([&, w] { for (int k = w; k < many; k += 14) { const double z = 1 - (2. * k + 1) / many, q = std::sqrt(1 - z * z), a = k * 2.399963; const Vec3d d(q * std::cos(a), q * std::sin(a), z); if (t.wildAt(d) < 1 || t.sampleAt(d, 0.).heightM < 20) { continue; }
            const Vec3d e = normalized(cross(Vec3d(0, 0, 1), d)), n = cross(d, e); Row row{}; int count = 0; std::array<int, kSteps> c{};
            for (int s = 0; s < kSteps; ++s) { const double step = 5. * (1 << s); const int side = std::min(24, static_cast<int>(1280 / step)); // (scattered over the square where all of it would be too much)
                for (int j = 0; j < side; ++j) { for (int i = 0; i < side; ++i) { const double x = (i + .5) / side * 1280 - 640, y = (j + .5) / side * 1280 - 640; const auto h = [&](double dx, double dy) { return t.sampleAt(normalized(d + e * ((x + dx) / p.radiusM) + n * ((y + dy) / p.radiusM)), 1.2 * step).heightM; };
                    const double gx = (h(step, 0) - h(-step, 0)) / (2 * step), gy = (h(0, step) - h(0, -step)) / (2 * step), g = gx * gx + gy * gy; row.g2[s] += std::min(g, 4.); ++c[s];
                    if (s == 0) { const NatureSample m = t.natureAt(normalized(d + e * (x / p.radiusM) + n * (y / p.radiusM)), 5.); row.map2 += dot(m.uphill, m.uphill); row.rugged += m.rugged; row.hard += m.hard; row.sand += m.sandM > 4; ++count; } } } }
            for (int s = 0; s < kSteps; ++s) { row.g2[s] /= c[s]; } row.map2 /= count; row.rugged /= count; row.hard /= count; row.sand /= count; std::lock_guard<std::mutex> hold(mine); rows.push_back(row); } }); }
        for (auto& h : hands) { h.join(); }
        std::printf("%s: rms slope at 5 10 20 40 80 160 320 m, by the map's own slope (sand seas left out)\n", name.c_str()); const double cuts[] = {0, .02, .04, .07, .11, .16, .22, .30, .45, 9};
        for (int hard = 0; hard < 2; ++hard) { for (int b = 0; b < 9; ++b) { std::array<double, kSteps> sum{}; double m2 = 0, rug = 0; int c = 0; for (const Row& r : rows) { const double m = std::sqrt(r.map2); if (r.sand > .2 || (r.hard > .3) != (hard == 1) || m < cuts[b] || m >= cuts[b + 1]) { continue; } ++c; m2 += r.map2; rug += r.rugged; for (int s = 0; s < kSteps; ++s) { sum[s] += r.g2[s]; } } if (c < 6) { continue; }
            std::printf("  %s map slope %.3f rugged %.3f (%4d):", hard ? "bedded" : "plain ", std::sqrt(m2 / c), rug / c, c); for (double v : sum) { std::printf(" %.3f", std::sqrt(v / c)); } std::printf("   lost^2/map^2:"); for (double v : sum) { std::printf(" %.2f", (sum[0] - v) / m2); } std::printf("\n"); } } }
}

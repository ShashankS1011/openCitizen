// Sea water that stands in hollows behind the shore: pools [<lat> <lon> <span km>]: share of the ground lying below the sea where the land about it lies above;
// all of it and without one kind of relief at a time.
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <memory>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    const double r = p.radiusM, deg = 3.14159265358979 / 180, la = (argc > 1 ? std::atof(argv[1]) : -42.39933) * deg, lo = (argc > 2 ? std::atof(argv[2]) : -119.32287) * deg, span = 1000 * (argc > 3 ? std::atof(argv[3]) : 4.5);
    const Vec3d c(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e = normalized(cross(Vec3d(0, 0, 1), c)), n = cross(c, e);
    const std::vector<std::pair<const char*, std::function<void(NatureParams&)>>> ways = {{"as it is", [](NatureParams&) {}}, {"no bumps", [](NatureParams& q) { q.bumps = 0; }}, {"no plains", [](NatureParams& q) { q.plains = 0; }}, {"no hills", [](NatureParams& q) { q.hills = 0; }},
        {"no strand", [](NatureParams& q) { q.strand = 0; }}, {"true shores", [](NatureParams& q) { q.shores = 1; }}, {"no outcrops", [](NatureParams& q) { q.outcropM = 0; }}, {"no roll", [](NatureParams& q) { q.rollM = 0; }}, {"no stacks", [](NatureParams& q) { q.stacks = 0; }}, {"no gullies", [](NatureParams& q) { q.gullyWavelengthM = 1e9; }}};
    for (const auto& [name, change] : ways) {
        TerrainModel t(p); NatureParams q; natureOf("arden", q); change(q); t.setNature(map, q); const int w = 400; std::vector<double> h(static_cast<size_t>(w * w));
        for (int y = 0; y < w; ++y) { for (int x = 0; x < w; ++x) { h[static_cast<size_t>(y * w + x)] = t.heightAt(normalized(c * r + e * ((x + .5) / w - .5) * span - n * ((y + .5) / w - .5) * span)); } }
        std::vector<int> seen(h.size()); int pools = 0, wet = 0, land = 0; // (a water that does not reach the picture's edge is a pool)
        for (size_t k = 0; k < h.size(); ++k) { land += h[k] >= 0; if (h[k] >= 0 || seen[k]) { continue; } std::vector<size_t> open{k}; seen[k] = 1; bool sea = false; for (size_t i = 0; i < open.size(); ++i) { const int x = static_cast<int>(open[i]) % w, y = static_cast<int>(open[i]) / w; if (x == 0 || y == 0 || x == w - 1 || y == w - 1) { sea = true; continue; }
                for (const int o : {-1, 1, -w, w}) { const size_t j = static_cast<size_t>(static_cast<int>(open[i]) + o); if (h[j] < 0 && !seen[j]) { seen[j] = 1; open.push_back(j); } } } if (!sea) { ++pools; wet += static_cast<int>(open.size()); } }
        std::printf("%-12s %4d pools, %.2f %% of the land\n", name, pools, 100.0 * wet / std::max(1, land));
        if (&change == &ways[0].second) { double worst = 0, sum = 0; int k2 = 0, shown = 0; for (int y = 2; y < w - 2; ++y) { for (int x = 2; x < w - 2; ++x) { const size_t k = static_cast<size_t>(y * w + x); if (h[k] >= 0) { continue; } const Vec3d d = normalized(c * r + e * ((x + .5) / w - .5) * span - n * ((y + .5) / w - .5) * span); const NatureSample m = t.natureAt(d); if (m.heightM < .5) { continue; } worst = std::min(worst, h[k]); sum += h[k]; ++k2; if (shown < 8 && (x * 7 + y) % 97 == 0) { ++shown; std::printf("  %.5f %.5f ground %.2f, map %.2f, rugged %.3f\n", std::asin(d.z) / deg, std::atan2(d.y, d.x) / deg, h[k], m.heightM, m.rugged); } } } std::printf("  under the sea where the map has land: %d of the squares, %.2f m on average, %.2f at the worst\n", k2, k2 ? sum / k2 : 0, worst); }
    }
}

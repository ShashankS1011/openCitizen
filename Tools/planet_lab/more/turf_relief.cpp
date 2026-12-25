// turf_relief: how much the turf rises and falls within a stride or two: greatest less least height in windows 3 m across, on the ground as it is walked on
// (sampleAt without a fineness). Round the cameras of meadow, pasture and steppe within 15 m and within 300 m, and on open land taken by lot. Sand and mud do not count.
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
#include <vector>
using namespace planet;
int main(int argc, char** argv) { // [strength] [1: less the slope itself] [strength of the small valleys] [what to leave out: hills gully roll bumps strata rock outcrops]
    const bool round = std::getenv("ROUND") != nullptr; // (a circle 3 m across in place of the square, whose corners are 4.2 m apart)
    const bool flat = argc > 2 && std::atoi(argv[2]) > 0;
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); const std::string home = "Content/Terrain/Stamps/arden/"; auto bank = std::make_shared<StampBank>(); bank->loadManifest(home + "arden_stamps_manifest.json"); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load(home + std::string(natureFile("arden")))) { return 1; }
    TerrainModel t(p); NatureParams nature = ardenNature(); if (argc > 1) { nature.turf = std::atof(argv[1]); } if (argc > 3) { nature.draws = std::atof(argv[3]); }
    for (int q = 4; q < argc; ++q) { const std::string s = argv[q]; if (s == "hills") { nature.hills = 0; } if (s == "gully") { nature.gullyDepth = 0; } if (s == "roll") { nature.rollM = 0; } if (s == "bumps") { nature.bumps = 0; } if (s == "strata") { nature.strata = 0; } if (s == "rock") { nature.outcropM = 0; } if (s == "outcrops") { nature.outcrops = 0; } } t.setNature(map, nature); const double r = p.radiusM, deg = kPi / 180;
    uint64_t state = 5; const auto lot = [&] { state = state * 6364136223846793005ull + 1442695040888963407ull; return static_cast<double>(state >> 11) / 9007199254740992.0; };
    const auto window = [&](const Vec3d& c, double east, double north) { const Vec3d e = normalized(cross(Vec3d(0, 0, 1), c)), n = cross(c, e); double low = 1e9, high = -1e9, h[49], mean = 0, x1 = 0, y1 = 0; int k = 0;
        for (int j = -3; j <= 3; ++j) { for (int i = -3; i <= 3; ++i) { const double z = t.sampleAt(normalized(c * r + e * (east + i * .5) + n * (north + j * .5))).heightM; h[k++] = z; mean += z / 49; x1 += z * i / 196; y1 += z * j / 196; } }
        k = 0; for (int j = -3; j <= 3; ++j) { for (int i = -3; i <= 3; ++i) { const double z = h[k++] - (flat ? mean + x1 * i + y1 * j : 0.0); if (round && i * i + j * j > 9) { continue; } low = std::min(low, z); high = std::max(high, z); } } return high - low; };
    const auto say = [](const char* name, const char* where, std::vector<double> v) { std::sort(v.begin(), v.end()); const auto at = [&](double q) { return 100 * v[static_cast<size_t>(q * static_cast<double>(v.size() - 1))]; }; size_t flat = 0, much = 0; for (double x : v) { flat += x < .10; much += x > .50; }
        std::printf("%-8s %-12s in 3 m: least %3.0f  tenth %3.0f  half %3.0f  nine tenths %3.0f  most %3.0f cm | over 50: %4.1f %%, under 10: %4.1f %%\n", name, where, at(0), at(.1), at(.5), at(.9), at(1), 100. * double(much) / double(v.size()), 100. * double(flat) / double(v.size())); };
    struct K { const char* name; double lat, lon; } kinds[] = {{"meadow", 45.9995, 76.6305}, {"pasture", 31.8255, 77.7485}, {"steppe", 31.89, -141.42}};
    for (const K& k : kinds) { const Vec3d c(std::cos(k.lat * deg) * std::cos(k.lon * deg), std::cos(k.lat * deg) * std::sin(k.lon * deg), std::sin(k.lat * deg)); std::vector<double> near, wide; const NatureSample k0 = t.natureAt(c, 0.); std::printf("%s: rain %.3f alluvium %.2f rugged %.3f flow %.2f slope %.3f trees %.2f\n", k.name, k0.rain, k0.alluvium, k0.rugged, k0.flow, length(k0.uphill), t.woodedAt(c, k0));
        for (int j = -7; j <= 7; ++j) { for (int i = -7; i <= 7; ++i) { if (i * i + j * j <= 49) { near.push_back(window(c, i * 2.1, j * 2.1)); } } }
        for (int q = 0; q < 1500; ++q) { const double x = 600 * (lot() - .5), y = 600 * (lot() - .5); wide.push_back(window(c, x, y)); } say(k.name, "within 15 m", near); say(k.name, "300 m", wide); }
    // By lot over the whole world, open low country without steep land: wet meadow and pasture, dry steppe.
    std::vector<double> green, dry, wood; for (int q = 0; q < 400000 && (green.size() < 1500 || dry.size() < 1500 || wood.size() < 1500); ++q) { const double z = 1 - 2 * lot(), a = 2 * kPi * lot(), f = std::sqrt(1 - z * z); const Vec3d d(f * std::cos(a), f * std::sin(a), z); const NatureSample m = t.natureAt(d, 0.); if (std::fabs(z) > .8 || m.heightM < 20 || m.rugged > .05 || m.sandM > 1) { continue; } const double trees = t.woodedAt(d, m); auto& into = trees > .5 ? wood : m.rain > .48 ? green : dry; if (&into != &wood && trees > .05) { continue; } if ((&into != &wood && m.rain > .30 && m.rain <= .48) || into.size() >= 1500 || t.wildAt(d) < 1 || t.sampleAt(d).underWater()) { continue; } into.push_back(window(d, 0, 0)); }
    say("green", "by lot", green); say("dry", "by lot", dry); say("wood", "by lot", wood);
}

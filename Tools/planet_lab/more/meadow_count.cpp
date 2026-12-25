// How many plants of each kind stand on a square metre of the open country, by kind of land, how much of the ground they hide from above and what planting costs:
// meadow_count arden|kharis [places]
#include "PlanetMeadow.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include "PlanetWoodland.h"
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <mutex>
#include <string>
#include <thread>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    const std::string world = argc > 1 ? argv[1] : "arden"; const int places = argc > 2 ? std::atoi(argv[2]) : 600; const bool dry = world == "kharis";
    TerrainParams p = dry ? makeDesertParams(kKharisGroundM, 73) : makeEarthlikeParams(kArdenRadiusM, 42);
    auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/" + world + "/" + world + "_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/" + world + "/" + std::string(natureFile(world.c_str())))) { return 1; }
    NatureParams q; natureOf(world.c_str(), q); t.setNature(map, q);
    constexpr int K = static_cast<int>(MeadowPlant::Count);
    struct Sum { int n = 0; double count[K] = {}, hidden = 0; }; std::map<std::string, Sum> all; std::mutex lock; std::atomic<int> next{0}; std::vector<std::thread> hands; double ms[K] = {}; int nodes = 0;
    for (int w = 0; w < 8; ++w) { hands.emplace_back([&] { for (int k; (k = next++) < places;) {
        const double z = 1.0 - 2.0 * (k + 0.5) / places, a = k * 2.399963229728653; const Vec3d d(std::sqrt(1 - z * z) * std::cos(a), std::sqrt(1 - z * z) * std::sin(a), z);
        if (t.sampleAt(d, 0.0).underWater() || t.wildAt(d) < 1.0) { continue; }
        const TerrainSample s = t.sampleAt(d, 0.0); const NatureSample m = t.natureAt(d, 0.0); const Climate c = t.climateAt(d, s.heightM); const double slope = t.slopeDegAt(d, 30.0);
        const std::string kind = slope > 20 ? "steep" : dry ? (m.sandM > 4.0 ? "sand" : m.flow > 0.35 ? "wash" : "stony plain") : c.temperatureC < 0.0 ? "snow" : c.moisture < 0.34 ? "dry steppe" : scatterDensityAt(t, forestLayer(), d, s, slope) > 0.35 ? "wood" : c.moisture > 0.55 ? "wet meadow" : "meadow";
        const NodeId node = nodeContaining(d, levelForEdgeLength(t.radiusM(), 32.0)); const double area = std::pow(nodeEdgeLengthM(node, t.radiusM()), 2.0);
        double n[K], took[K], bare = 1.0;
        for (int i = 0; i < K; ++i) { std::vector<ScatterInstance> o; const auto then = std::chrono::steady_clock::now(); scatterMeadow(t, node, static_cast<MeadowPlant>(i), o);
            took[i] = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - then).count(); n[i] = static_cast<double>(o.size()) / area; double shade = 0; for (const auto& one : o) { shade += 0.35 * one.scale * one.scale; } bare *= std::exp(-shade / area); }
        if (std::getenv("LIST")) { double sum = 0; for (double v : n) { sum += v; } std::printf("%s %.4f %.4f  %.2f a m2, flow %.2f, height %.0f\n", kind.c_str(), std::asin(d.z) * 57.29578, std::atan2(d.y, d.x) * 57.29578, sum, m.flow, s.heightM); }
        const std::lock_guard<std::mutex> hold(lock); Sum& x = all[kind]; ++x.n; ++nodes; x.hidden += 1.0 - bare; for (int i = 0; i < K; ++i) { x.count[i] += n[i]; ms[i] += took[i]; }
    } }); }
    for (auto& h : hands) { h.join(); }
    std::printf("%-12s", "per 100 m2"); for (int i = 0; i < K; ++i) { std::printf("%9s", habitOf(static_cast<MeadowPlant>(i)).layer + 5); } std::printf("   hidden\n");
    for (auto& [name, x] : all) { std::printf("%-12s", name.c_str()); for (double v : x.count) { std::printf("%9.1f", 100.0 * v / x.n); } std::printf("   %3.0f %%  (%d)\n", 100.0 * x.hidden / x.n, x.n); }
    std::printf("%-12s", "ms a node"); for (double v : ms) { std::printf("%9.2f", v / nodes); } std::printf("\n");
}

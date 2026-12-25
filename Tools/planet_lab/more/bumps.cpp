// How bumpy is the ground to somebody on it? Spread of height about the plane through squares of 5, 25 and 100 m, by kind of land (the same measure as for real
// lidar ground: Tools/planet_lab/lidar.py). bumps arden|kharis [places] ; settlements and slopes over 12 degrees are left out.
#include "PlanetNature.h"
#include "PlanetScatter.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <mutex>
#include <string>
#include <thread>
#include <vector>
using namespace planet;
namespace {
double spread(const TerrainModel& t, const Vec3d& up, double edge, double& slope) {
    constexpr int n = 11; const double r = t.radiusM();
    const Vec3d e = normalized(cross(std::fabs(up.z) < 0.9 ? Vec3d(0, 0, 1) : Vec3d(1, 0, 0), up)), no = cross(up, e);
    double h[n][n], mean = 0, a = 0, b = 0, xx = 0;
    for (int j = 0; j < n; ++j) { for (int i = 0; i < n; ++i) { const double x = (i - (n - 1) * 0.5) * edge / (n - 1), y = (j - (n - 1) * 0.5) * edge / (n - 1); h[j][i] = t.heightAt(normalized(up + e * (x / r) + no * (y / r)), 0.0); mean += h[j][i]; a += h[j][i] * x; b += h[j][i] * y; xx += x * x; } }
    mean /= n * n; a /= xx; b /= xx; slope = std::hypot(a, b); double sum = 0;
    for (int j = 0; j < n; ++j) { for (int i = 0; i < n; ++i) { const double x = (i - (n - 1) * 0.5) * edge / (n - 1), y = (j - (n - 1) * 0.5) * edge / (n - 1), off = h[j][i] - mean - a * x - b * y; sum += off * off; } }
    return std::sqrt(sum / (n * n)) * 100.0;
}
}
int main(int argc, char** argv) {
    const std::string world = argc > 1 ? argv[1] : "arden"; const int places = argc > 2 ? std::atoi(argv[2]) : 3000; const bool dry = world == "kharis";
    TerrainParams p = dry ? makeDesertParams(kKharisGroundM, 73) : makeEarthlikeParams(kArdenRadiusM, 42);
    auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/" + world + "/" + world + "_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/" + world + "/" + std::string(natureFile(world.c_str())))) { return 1; }
    NatureParams q; natureOf(world.c_str(), q); if (std::getenv("PRIOR")) { q.bumps = 0.0; } t.setNature(map, q);
    std::map<std::string, std::vector<double>> all[3]; std::mutex lock; std::atomic<int> next{0}; std::vector<std::thread> hands;
    for (int w = 0; w < 12; ++w) { hands.emplace_back([&] { for (int k; (k = next++) < places;) {
        const double z = 1.0 - 2.0 * (k + 0.5) / places, a = k * 2.399963229728653; const Vec3d d(std::sqrt(1 - z * z) * std::cos(a), std::sqrt(1 - z * z) * std::sin(a), z);
        const TerrainSample s = t.sampleAt(d, 0.0); if (s.underWater() || t.wildAt(d) < 1.0) { continue; }
        const NatureSample m = t.natureAt(d, 0.0); const Climate c = t.climateAt(d, s.heightM); double slope = 0.0; const double far = spread(t, d, 100.0, slope); if (slope > 0.21) { continue; }

        std::string kind;
        if (dry) { kind = m.sandM > 7.0 ? "sand" : m.flow > 0.35 ? "wash" : "stony plain"; }
        else { kind = c.temperatureC < -1.0 ? "snow" : m.flow > 0.42 ? "by a river" : c.moisture < 0.32 ? "dry steppe" : scatterDensityAt(t, forestLayer(), d, s, 0.0) > 0.35 ? "wood" : "meadow"; }
        if (std::getenv("LIST") && !dry && c.temperatureC > 7.0 && far > 40.0) { std::printf("%s %.4f %.4f  %.0f C moist %.2f  h %.0f\n", kind.c_str(), std::asin(d.z) * 57.29578, std::atan2(d.y, d.x) * 57.29578, c.temperatureC, c.moisture, s.heightM); }
        double x; const double near = spread(t, d, 5.0, x), mid = spread(t, d, 25.0, x);
        const std::lock_guard<std::mutex> hold(lock); all[0][kind].push_back(near); all[1][kind].push_back(mid); all[2][kind].push_back(far);
    } }); }
    for (auto& h : hands) { h.join(); }
    for (auto& [kind, v] : all[0]) {
        std::printf("%-14s %5zu places  cm  ", kind.c_str(), v.size());
        for (int k = 0; k < 3; ++k) { auto& s = all[k][kind]; std::sort(s.begin(), s.end()); const auto at = [&](double f) { return s[static_cast<size_t>(f * static_cast<double>(s.size() - 1))]; }; std::printf("%3d m: %5.1f (%4.1f..%5.1f)  ", k == 0 ? 5 : k == 1 ? 25 : 100, at(.5), at(.1), at(.9)); }
        std::printf("\n");
    }
}

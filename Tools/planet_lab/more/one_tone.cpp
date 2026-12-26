// How plain is the land from the air? one_tone arden|kharis [places]: at random places the colour every 62 m over 8 km across, by rainfall: the spread of
// light and dark (percent of the mean) within squares of 500 m and among squares of 1 km within 4 km, and how many places have next to none of both.
#include "PlanetPreview.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <random>
#include <string>
#include <thread>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    const bool dry = argc > 1 && !std::strcmp(argv[1], "kharis"); const std::string world = dry ? "kharis" : "arden", root = "Content/Terrain/Stamps/" + world + "/"; const int most = argc > 2 ? std::atoi(argv[2]) : 160;
    TerrainParams p = dry ? makeDesertParams(kKharisGroundM, 73) : makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest((root + world + "_stamps_manifest.json").c_str()); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load(root + natureFile(world.c_str()))) { std::printf("no map\n"); return 1; }
    TerrainModel t(p); NatureParams q; natureOf(world, q); if (dry) { q.greatDunes = q.stoneHerds = 1.0; } t.setNature(map, q);
    struct Row { double la, lo, rain, warm, fine, broad, light, slope; int kind; }; std::vector<Vec3d> at; std::mt19937_64 r(11); std::normal_distribution<double> g;
    while (static_cast<int>(at.size()) < most) { const Vec3d d = normalized(Vec3d(g(r), g(r), g(r))); if (t.wildAt(d) >= 1.0 && t.heightAt(d) > 8.0) { at.push_back(d); } }
    std::vector<Row> rows(at.size()); std::vector<std::thread> threads; const double R = t.radiusM(); constexpr int N = 128; constexpr double step = 62.5;
    const auto one = [&](size_t i) {
        const Vec3d d = at[i], e = normalized(cross(Vec3d(0, 0, 1), d)), n = cross(d, e); std::vector<double> v(N * N); double mean = 0, part[7] = {}, steep = 0;
        for (int y = 0; y < N; ++y) { for (int x = 0; x < N; ++x) { const Vec3d c = normalized(d + e * ((x - N / 2) * step / R) + n * ((y - N / 2) * step / R)); const TerrainSample s = t.sampleAt(c, step); const double sl = t.slopeDegAt(c, step); const SurfaceColour u = surfaceColourAt(t, c, s, sl, step); const double snow = groundDetailAt(t, c, s, sl, 0.0, step * 2.0).snow; const Vec3d a = u.albedo * (1.0 - snow) + Vec3d(0.8, 0.8, 0.8) * snow;
            steep += sl / (N * N); const double left = (1.0 - snow) / (N * N); part[0] += snow / (N * N); part[1] += left * u.canopy; const double open = left * (1.0 - u.canopy); part[2] += open * u.rock; part[3] += open * u.stones; part[4] += open * u.sand; part[5] += open * u.plants; part[6] += open * (1.0 - u.rock - u.stones - u.sand - u.plants);
            const double l = 0.25 * static_cast<double>(a.x) + 0.65 * static_cast<double>(a.y) + 0.10 * static_cast<double>(a.z); v[static_cast<size_t>(y * N + x)] = l; mean += l / (N * N); } }
        const auto boxes = [&](int m) { std::vector<double> o; for (int y = 0; y < N; y += m) { for (int x = 0; x < N; x += m) { double s = 0; for (int j = 0; j < m; ++j) { for (int c = 0; c < m; ++c) { s += v[static_cast<size_t>((y + j) * N + x + c)]; } } o.push_back(s / (m * m)); } } return o; };
        const auto spread = [&](int small, int big) { const auto a = boxes(small), b = boxes(big); const int A = N / small, B = N / big, f = big / small; double s = 0; for (int y = 0; y < A; ++y) { for (int x = 0; x < A; ++x) { const double u = a[static_cast<size_t>(y * A + x)] - b[static_cast<size_t>(y / f * B + x / f)]; s += u * u; } } return 100.0 * std::sqrt(s / (A * A)) / mean; };
        const TerrainSample s = t.sampleAt(d, 100.0); const Climate c = t.climateAt(d, s.heightM); rows[i] = {std::asin(d.z) * 57.29578, std::atan2(d.y, d.x) * 57.29578, c.moisture, c.temperatureC, spread(1, 8), spread(16, 64), mean, steep, static_cast<int>(std::max_element(part, part + 7) - part)}; };
    for (size_t k = 0; k < 8; ++k) { threads.emplace_back([&, k] { for (size_t i = k; i < at.size(); i += 8) { one(i); } }); }
    for (auto& w : threads) { w.join(); }
    const double edge[] = {0, .2, .3, .4, .55, .7, 1.01}; int plain = 0; const double all = static_cast<double>(rows.size());
    for (int b = 0; b < 6; ++b) { int n = 0, flat = 0; double f = 0, w = 0; for (const Row& o : rows) { if (o.rain >= edge[b] && o.rain < edge[b + 1]) { ++n; f += o.fine; w += o.broad; flat += o.fine < 6.0 && o.broad < 6.0; } } plain += flat;
        if (n) { std::printf("moisture %.2f to %.2f: %4.1f %% of the land; spread %4.1f %% within 500 m, %4.1f %% within 4 km; %d of %d places of one tone\n", edge[b], edge[b + 1], 100.0 * n / all, f / n, w / n, flat, n); } }
    std::printf("%s: %.0f %% of the land of one tone\n", world.c_str(), 100.0 * plain / all);
    static const char* const kinds[] = {"snow", "wood", "rock", "stones", "sand", "plants", "soil"}; struct Kind { int kind, n, flat; double f, w; }; std::vector<Kind> list;
    for (int k = 0; k < 14; ++k) { Kind o{k, 0, 0, 0, 0}; for (const Row& q2 : rows) { if (q2.kind == k / 2 && (q2.slope > 5.0) == (k % 2 == 1)) { ++o.n; o.f += q2.fine; o.w += q2.broad; o.flat += q2.fine < 6.0 && q2.broad < 6.0; } } if (o.n) { list.push_back(o); } }
    std::sort(list.begin(), list.end(), [](const Kind& a, const Kind& b) { return a.flat > b.flat; });
    for (const Kind& o : list) { std::printf("  mostly %-7s %-5s %4.1f %% of the land; of one tone %4.1f %%; spread %4.1f %% and %4.1f %%\n", kinds[o.kind / 2], o.kind % 2 ? "hills" : "level", 100.0 * o.n / all, 100.0 * o.flat / all, o.f / o.n, o.w / o.n); }
    std::sort(rows.begin(), rows.end(), [](const Row& a, const Row& b) { return a.fine + a.broad < b.fine + b.broad; });
    for (size_t i = 0; i < std::min<size_t>(10, rows.size()); ++i) { const Row& o = rows[i]; std::printf("  %8.3f %9.3f  %s, moisture %.2f, %4.1f C, within 500 m %.1f, within 4 km %.1f, light %.3f\n", o.la, o.lo, kinds[o.kind], o.rain, o.warm, o.fine, o.broad, o.light); }
}

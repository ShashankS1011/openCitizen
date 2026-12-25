// Where on Kharis would a town stand? Room for 2.5 x 2 km with a level core of 1 km, a rock wall within reach, dry bed or canyon floor beside it, and
// one side open to the sky for ships. Prints the best, far apart; with a folder: a height field of each, 1201 x 1201 float32, 5 m apart, rows from
// south to north, metres over the datum. Argument: [folder].
#include "PlanetNature.h"
#include "PlanetCubeSphere.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <memory>
#include <random>
#include <string>
#include <thread>
#include <vector>
using namespace planet;
namespace {
constexpr double kTurn = 3.14159265358979323846;
struct Spot { Vec3d up; double score = -1, level = 0, wall = 0, away = 0, wallTurn = 0, bed = 0, open = 0, openTurn = 0, high = 0; };
struct Frame { Vec3d up, east, north; };
Frame frameAt(const Vec3d& u) { const Vec3d e = normalized(cross(Vec3d(0, 0, 1), u)); return {u, e, cross(u, e)}; }
Spot look(const TerrainModel& t, const Vec3d& up, double step) {
    Spot s; s.up = up; const Frame f = frameAt(up); const double r = t.radiusM(); const int n = static_cast<int>(3600. / step), w = 2 * n + 1; std::vector<double> h(size_t(w) * w);
    const auto at = [&](double e, double q) { return normalized(up + (f.east * e + f.north * q) * (1. / r)); };
    for (int j = -n; j <= n; ++j) { for (int i = -n; i <= n; ++i) { h[size_t(j + n) * w + (i + n)] = t.heightAt(at(i * step, j * step), step * 1.5); } }
    const auto H = [&](int i, int j) { return h[size_t(j + n) * w + (i + n)]; };
    double sum = 0, sq = 0, many = 0, easy = 0, all = 0;
    for (int j = -n + 1; j < n; ++j) { for (int i = -n + 1; i < n; ++i) { const double d = std::hypot(i, j) * step, sl = std::hypot(H(i + 1, j) - H(i - 1, j), H(i, j + 1) - H(i, j - 1)) / (2 * step);
        if (d < 520) { sum += H(i, j); sq += H(i, j) * H(i, j); ++many; } if (d < 1250) { ++all; easy += sl < .2; } } }
    s.high = sum / many; s.level = std::sqrt(std::max(sq / many - s.high * s.high, 0.)); if (s.level > 14 || easy / all < .72) { return s; }
    // The wall: the greatest rise within 250 m, not under the town but near enough to be its edge.
    for (int j = -n + 1; j < n; ++j) { for (int i = -n + 1; i < n; ++i) { const double d = std::hypot(i, j) * step; if (d < 900 || d > 2300) { continue; } const int k = std::max(1, int(250 / step)); double lift = 0;
        for (const auto& [a, b] : {std::pair{k, 0}, {0, k}, {-k, 0}, {0, -k}}) { if (std::abs(i + a) <= n && std::abs(j + b) <= n) { lift = std::max(lift, H(i + a, j + b) - H(i, j)); } }
        if (H(i, j) < s.high + 60 && lift > s.wall) { s.wall = lift; s.away = d; s.wallTurn = std::atan2(double(i), double(j)); } } }
    if (s.wall < 90) { return s; }
    for (int k = 0; k < 60; ++k) { const double a = k * 2.399963, d = 1500. * std::sqrt((k + .5) / 60.); const Vec3d q = at(d * std::sin(a), d * std::cos(a)); const Landform l = t.landformAt(q, 60.); s.bed += std::max({l.floor, l.wash, double(t.sampleAt(q, 60.).flowMask)}) / 60.; }
    double best = 1e9; for (int k = 0; k < 16; ++k) { const double a = k * kTurn / 8.; double most = -1e9; for (double d = 1500; d < 7000; d += 250) { for (const double side : {-.12, 0., .12}) { most = std::max(most, (t.heightAt(at(d * std::sin(a + side), d * std::cos(a + side)), 200.) - s.high) / d); } } if (most < best) { best = most; s.openTurn = a; } }
    s.open = best; if (best > .06) { return s; }
    s.score = std::min(s.wall, 320.) / 320. + .8 * std::min(s.bed * 3., 1.) + .5 * (1. - s.level / 14.) + .3 * (1. - std::max(best, 0.) / .06); return s;
}
}
int main(int argc, char** argv) {
    TerrainParams p = makeDesertParams(kKharisGroundM, 73); auto bank = std::make_shared<StampBank>(); if (!bank->loadManifest("Content/Terrain/Stamps/kharis/kharis_stamps_manifest.json")) { return 1; } p.stampBank = bank; TerrainModel t(p); auto wild = std::make_shared<NatureMap>(); if (!wild->load(std::string("Content/Terrain/Stamps/kharis/") + natureFile("kharis"))) { std::printf("no natural country\n"); return 1; } t.setNature(wild, kharisNature());
    std::printf("radius %.0f m, natural country %s\n", t.radiusM(), t.nature() ? "loaded" : "MISSING"); std::mt19937_64 r(11); std::normal_distribution<double> g; std::vector<Vec3d> at; while (at.size() < 60000) { const Vec3d d = normalized(Vec3d(g(r), g(r), g(r))); if (std::fabs(d.z) < .77 && t.wildAt(d) >= 1.) { at.push_back(d); } }
    std::vector<Spot> found(at.size()); std::atomic<size_t> next{0}; std::vector<std::thread> hands; for (int k = 0; k < 8; ++k) { hands.emplace_back([&] { for (size_t i; (i = next++) < at.size();) { found[i] = look(t, at[i], 240.); } }); } for (auto& h : hands) { h.join(); }
    std::sort(found.begin(), found.end(), [](const Spot& a, const Spot& b) { return a.score > b.score; }); std::vector<Spot> keep;
    for (size_t i = 0; i < 400 && found[i].score > 0; ++i) { const Spot s = look(t, found[i].up, 80.); if (s.score > 0) { keep.push_back(s); } }
    std::sort(keep.begin(), keep.end(), [](const Spot& a, const Spot& b) { return a.score > b.score; }); std::vector<Spot> apart; for (const Spot& s : keep) { bool near = false; for (const Spot& o : apart) { near = near || length(s.up - o.up) * t.radiusM() < 60000.; } if (!near && apart.size() < 10) { apart.push_back(s); } }
    for (size_t k = 0; k < apart.size(); ++k) { const Spot& s = apart[k]; const double deg = 180. / kTurn;
        std::printf("%zu  lat %.4f lon %.4f  score %.2f  ground %.0f m, core uneven by %.1f m  wall %.0f m high, %.0f m away at %.0f deg  dry bed or floor %.0f %%  open toward %.0f deg (skyline %.1f deg)\n", k + 1, std::asin(s.up.z) * deg, std::atan2(s.up.y, s.up.x) * deg, s.score, s.high, s.level, s.wall, s.away, std::fmod(s.wallTurn * deg + 360, 360), 100 * s.bed, std::fmod(s.openTurn * deg + 360, 360), std::atan(s.open) * deg);
        if (argc > 1) { const Frame f = frameAt(s.up); std::vector<float> h(1201 * 1201); std::atomic<int> row{0}; std::vector<std::thread> more; for (int q = 0; q < 8; ++q) { more.emplace_back([&] { for (int j; (j = row++) < 1201;) { for (int i = 0; i < 1201; ++i) { h[size_t(j) * 1201 + i] = float(t.heightAt(normalized(s.up + (f.east * ((i - 600) * 5.) + f.north * ((j - 600) * 5.)) * (1. / t.radiusM())), 5.)); } } }); } for (auto& m : more) { m.join(); }
            const std::string name = std::string(argv[1]) + "/site_" + std::to_string(k + 1) + ".f32"; if (std::FILE* o = std::fopen(name.c_str(), "wb")) { std::fwrite(h.data(), 4, h.size(), o); std::fclose(o); } } }
}

// Where to stand to see Kharis' dunes: on a low crest, the ground falling away in front, and beyond it a high one that cuts the sky. crest_view [great dunes 0|1]
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <mutex>
#include <thread>
#include <vector>
using namespace planet;
struct Found { double score, lat, lon, head, rise, fall, vary, sand, tall; };
int main(int argc, char** argv) {
    TerrainParams p = makeDesertParams(kKharisGroundM, 73); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/kharis/kharis_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/kharis/" + std::string(natureFile("kharis")))) { return 1; } NatureParams np = kharisNature(); np.greatDunes = argc > 1 ? std::atof(argv[1]) : 1.0; t.setNature(map, np);
    const double r = p.radiusM; std::vector<Found> all; std::mutex one; std::atomic<int> next{0}; std::vector<std::thread> hands;
    for (int w = 0; w < 12; ++w) { hands.emplace_back([&] { for (int k; (k = next++) < 24000;) {
        const double z = 1.0 - 2.0 * (k + 0.5) / 24000.0, a = k * 2.399963229728653; if (std::fabs(z) > 0.93) { continue; } const double q = std::sqrt(1 - z * z); Vec3d up(q * std::cos(a), q * std::sin(a), z);
        if (t.wildAt(up) < 1.0 || t.natureAt(up, 0.0).sandM < 8.0) { continue; }
        Vec3d e = normalized(cross(Vec3d(0, 0, 1), up)), n = cross(up, e);
        // Up to the top of the nearest rise first.
        double high = t.heightAt(up, 3.0); for (double step : {40., 40., 20., 20., 10., 10., 5., 5., 2.}) { Vec3d best = up; for (int c = 0; c < 8; ++c) { const double b = c * kPi / 4; const Vec3d at = normalized(up + (n * std::cos(b) + e * std::sin(b)) * (step / r)); const double h = t.heightAt(at, 3.0); if (h > high) { high = h; best = at; } } up = best; }
        e = normalized(cross(Vec3d(0, 0, 1), up)); n = cross(up, e); double sky[36], far[36], drop[36];
        for (int c = 0; c < 36; ++c) { const double b = c * kPi / 18; const Vec3d d = n * std::cos(b) + e * std::sin(b); sky[c] = -9; far[c] = 0; double low = high; for (double m = 12; m < 3500; m *= 1.13) { const double h = t.heightAt(normalized(up + d * (m / r)), std::max(2.0, m * 0.01)), up1 = std::atan2(h - high - 1.72 - m * m / (2 * r), m) * 180 / kPi; if (up1 > sky[c]) { sky[c] = up1; far[c] = m; } if (m < 220) { low = std::min(low, h); } } drop[c] = high - low; }
        Found best{-1e9, 0, 0, 0, 0, 0, 0, 0, 0};
        for (int c = 0; c < 36; ++c) { double mean = 0, most = -9, least = 90, fall = 0, mid = 0; for (int s = -3; s <= 3; ++s) { const int i = (c + s + 36) % 36; mean += sky[i] / 7; most = std::max(most, sky[i]); least = std::min(least, sky[i]); fall += drop[i] / 7; mid += (far[i] > 90 && far[i] < 1600) / 7.; }
            const double score = std::min(most, 16.) + 0.6 * std::min(most - least, 12.) + 0.25 * std::min(fall, 30.) + 5 * mid; if (score > best.score) { best = {score, std::asin(up.z) * 180 / kPi, std::atan2(up.y, up.x) * 180 / kPi, c * 10., most, fall, most - least, t.natureAt(up, 0.0).sandM, mid}; } }
        std::lock_guard<std::mutex> hold(one); all.push_back(best); } }); } for (auto& h : hands) { h.join(); }
    std::sort(all.begin(), all.end(), [](const Found& a, const Found& b) { return a.score > b.score; }); std::printf("%zu places on deep sand\n", all.size());
    for (size_t k = 0; k < all.size() && k < 12; ++k) { const Found& f = all[k]; std::printf("%.5f %.5f %.0f  score %.1f  crest %.1f deg over the eye, skyline varies %.1f, ground falls %.0f m, sand %.0f m, middle %.2f\n", f.lat, f.lon, f.head, f.score, f.rise, f.vary, f.fall, f.sand, f.tall); }
    if (!all.empty()) { std::printf("the middle one of all: score %.1f, crest %.1f deg\n", all[all.size() / 2].score, all[all.size() / 2].rise); }
}

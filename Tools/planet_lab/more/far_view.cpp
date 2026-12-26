// Places from which the far woods are seen flat, as somebody on foot sees them (eye 1.7 m): far_view [places] [eye m]
//   valley: a wooded slope across open land; plain: woods one behind another out to the horizon; edge: where a wood ends 1 to 5 km off; crest: a wood against the sky.
// Lat, lon, heading, then degrees of the picture filled by wood nearer than 2.5 km, to 6, to 9 and beyond.
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetStands.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <mutex>
#include <string>
#include <thread>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    const std::string root = "Content/Terrain/Stamps/arden/"; const int many = argc > 1 ? std::atoi(argv[1]) : 6000; const double eyeM = argc > 2 ? std::atof(argv[2]) : 1.7;
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest(root + "arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load(root + natureFile("arden"))) { return 1; } NatureParams q; natureOf("arden", q); t.setNature(map, q);
    const double r = p.radiusM; constexpr int kRays = 36; struct Hit { double score; char text[200]; }; std::vector<Hit> hits[4]; std::mutex one; std::vector<std::thread> hands; const char* names[] = {"valley", "plain", "edge", "crest"};
    const auto wood = [&](const Vec3d& d, double fine) { const TerrainSample s = t.sampleAt(d, fine); return s.underWater() || s.heightM < 3 ? 0. : wildWoods(t, d, s, t.slopeDegAt(d, fine), t.climateAt(d, s.heightM), 0.0); };
    for (int h = 0; h < 8; ++h) { hands.emplace_back([&, h] { for (int k = h; k < many; k += 8) {
        const double z = 1 - 2 * (k + .5) / many, a = k * 2.399963, fl = std::sqrt(1 - z * z); const Vec3d up(fl * std::cos(a), fl * std::sin(a), z); if (std::fabs(z) > .8 || t.wildAt(up) < 1) { continue; }
        const TerrainSample s = t.sampleAt(up); if (s.underWater() || s.heightM < 6 || t.slopeDegAt(up, 6.) > 14 || wood(up, 4.) > .05) { continue; }
        const Vec3d e = normalized(cross(Vec3d(0, 0, 1), up)), n = cross(up, e); const double eye = r + s.heightM + eyeM;
        struct Ray { double seen[4] = {}, first = 0, top = 0; int turns = 0; bool topWood = false; double topM = 0; } rays[kRays];
        for (int i = 0; i < kRays; ++i) { Ray& o = rays[i]; const double c = 2 * kPi * i / kRays; double top = -9; bool was = false; for (double x = 25; x < 26000; x *= 1.05) {
            const Vec3d d = normalized(up * r + (e * std::sin(c) + n * std::cos(c)) * x); const double fine = std::max(2., x * .012), g = std::max(0., t.heightAt(d, fine)); const Vec3d at = d * (r + g) - up * eye; const double flat = std::sqrt(std::max(1., dot(at, at) - dot(at, up) * dot(at, up)));
            double line = std::atan(dot(at, up) / flat) * 57.2958; if (line <= top) { continue; } const double w = wood(d, std::max(4., fine)); if (w > .3) { line = std::atan((dot(at, up) + 14) / flat) * 57.2958; if (o.first <= 0) { o.first = x; } }
            if (w > .3) { o.seen[x < 2500 ? 0 : x < 6000 ? 1 : x < 9000 ? 2 : 3] += line - std::max(top, -9.); } if (x > 1000 && x < 5000 && (w > .3) != was) { ++o.turns; } was = w > .3; top = line; o.topWood = w > .3; o.topM = x; } o.top = top; }
        double best[4] = {}; char text[4][200];
        for (int i = 0; i < kRays; ++i) { double seen[4] = {}, first = 1e9, crest = 0, turns = 0, high = -9; for (int j = -3; j <= 3; ++j) { const Ray& o = rays[(i + j + kRays) % kRays]; for (int m = 0; m < 4; ++m) { seen[m] += o.seen[m] / 7; } if (o.first > 0) { first = std::min(first, o.first); } turns += o.turns; high = std::max(high, o.top); if (o.topWood && o.topM > 2500 && o.topM < 12000) { crest += std::min(o.top, 5.); } }
            if (first < 300) { continue; } // (a wood close by would hide what this is about)
            const double score[4] = {seen[1] + seen[2] - .6 * seen[0], high < 1.6 ? 4 * seen[3] + 2 * seen[2] + seen[1] - seen[0] : -1, turns * std::min(1., seen[0] + seen[1]), crest - 3 * seen[0]};
            for (int m = 0; m < 4; ++m) { if (score[m] > best[m]) { best[m] = score[m]; std::snprintf(text[m], 200, "%.4f, %.4f, %d.   seen %.2f %.2f %.2f %.2f  first wood %.0f m, skyline %.1f", std::asin(z) * 57.29578, std::atan2(up.y, up.x) * 57.29578, i * 360 / kRays, seen[0], seen[1], seen[2], seen[3], first, high); } } }
        std::lock_guard<std::mutex> hold(one); for (int m = 0; m < 4; ++m) { if (best[m] > 0) { Hit x; x.score = best[m]; std::snprintf(x.text, 200, "%s", text[m]); hits[m].push_back(x); } }
    } }); }
    for (std::thread& x : hands) { x.join(); }
    for (int m = 0; m < 4; ++m) { std::sort(hits[m].begin(), hits[m].end(), [](const Hit& a, const Hit& b) { return a.score > b.score; }); for (size_t k = 0; k < hits[m].size() && k < 6; ++k) { std::printf("%s %6.2f  %s\n", names[m], hits[m][k].score, hits[m][k].text); } }
}

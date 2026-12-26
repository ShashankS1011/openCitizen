// Finds sheer steps in the land along a line and says what changes there: steps arden|kharis lat lon metres(eastward) [least step]
#include "PlanetHydrology.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <memory>
#include <mutex>
#include <string>
#include <thread>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 5) { return 1; }
    const std::string name = argv[1]; const bool arden = name == "arden"; const double lat = std::atof(argv[2]) * kPi / 180, lon = std::atof(argv[3]) * kPi / 180, run = std::atof(argv[4]), least = argc > 5 ? std::atof(argv[5]) : 1.;
    TerrainParams p = arden ? makeEarthlikeParams(kArdenRadiusM, 42) : makeDesertParams(kKharisGroundM, 73);
    auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/" + name + "/" + name + "_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/" + name + "/" + natureFile(name))) { return 1; } t.setNature(map, arden ? ardenNature() : kharisNature());
    const Vec3d up(std::cos(lat) * std::cos(lon), std::cos(lat) * std::sin(lon), std::sin(lat)), e = normalized(cross(Vec3d(0, 0, 1), up));
    const auto at = [&](double x) { return normalized(up + e * (x / p.radiusM)); };
    // Which part of the land makes a step: each part taken away by itself, and the one without which it is gone is the cause.
    struct Part { const char* name; void (*off)(NatureParams&); };
    static const Part parts[] = {{"gorges", [](NatureParams& n) { n.gorges = 0; }}, {"surveyed rock", [](NatureParams& n) { n.outcropM = 0; }}, {"gullies", [](NatureParams& n) { n.gullyDepth = 0; }}, {"beds", [](NatureParams& n) { n.strataFinest = 1.e9; }},
        {"crests", [](NatureParams& n) { n.crestM = 0; }}, {"craters", [](NatureParams& n) { n.craters = 0; }}, {"lava", [](NatureParams& n) { n.lava = 0; }}, {"cones", [](NatureParams& n) { n.cones = 0; }}, {"yardangs", [](NatureParams& n) { n.yardangs = 0; }}, {"tors", [](NatureParams& n) { n.tors = 0; }},
        {"canyons", [](NatureParams& n) { n.canyons = 0; }}, {"terraces", [](NatureParams& n) { n.terraces = 0; }}, {"coast", [](NatureParams& n) { n.stacks = n.strand = n.shores = 0; }}, {"washes", [](NatureParams& n) { n.washes = n.hummocks = 0; }}, {"sand", [](NatureParams& n) { n.tiledDunes = false; n.duneM = n.draaM = 0; }}};
    constexpr int kParts = sizeof(parts) / sizeof(parts[0]); std::vector<std::unique_ptr<TerrainModel>> without;
    for (const Part& part : parts) { NatureParams n = arden ? ardenNature() : kharisNature(); part.off(n); without.push_back(std::make_unique<TerrainModel>(p)); without.back()->setNature(map, n); }
    const auto cause = [&](const Vec3d& a, const Vec3d& b, double sheer) { std::string all; for (int k = 0; k < kParts; ++k) { if (std::fabs(without[k]->sampleAt(a, 0.).heightM - without[k]->sampleAt(b, 0.).heightM) < .15 * sheer) { all += all.empty() ? parts[k].name : std::string("+") + parts[k].name; } } return all.empty() ? std::string("none of them") : all; };
    if (run < 0) { // over the whole world: how many sheer steps there are in the wild land (lines of 1 km, a point every 2 m)
        const int lines = static_cast<int>(-run); std::vector<std::thread> hands; std::mutex mine; double km = 0; struct Step { double sheer, lat, lon, river; std::string why; }; std::vector<Step> found;
        for (int w = 0; w < 14; ++w) { hands.emplace_back([&, w] { for (int k = w; k < lines; k += 14) {
            const double z = 1 - (2. * k + 1) / lines, q = std::sqrt(1 - z * z), turn = k * 2.399963229728653; const Vec3d d(q * std::cos(turn), q * std::sin(turn), z), side = normalized(cross(Vec3d(.3, .2, .93), d));
            if (t.wildAt(d) < 1 || t.sampleAt(d, 0.).heightM < 5) { continue; }
            const auto on = [&](double x) { return normalized(d + side * (x / p.radiusM)); }; double was = t.sampleAt(on(0), 0.).heightM;
            for (double x = 2; x <= 1000; x += 2) { const double h = t.sampleAt(on(x), 0.).heightM;
                if (std::fabs(h - was) > least) { double a = x - 2, b = x, ha = was, hb = h; for (int i = 0; i < 20; ++i) { const double m = (a + b) / 2, hm = t.sampleAt(on(m), 0.).heightM; if (std::fabs(hm - ha) > std::fabs(hb - hm)) { b = m; hb = hm; } else { a = m; ha = hm; } }
                    if (const double sheer = std::fabs(hb - ha); sheer > least) { const Vec3d g = on(b); const std::string why = cause(on(a), g, sheer); std::lock_guard<std::mutex> hold(mine); found.push_back({sheer, std::asin(g.z) * 180 / kPi, std::atan2(g.y, g.x) * 180 / kPi, t.riverAt(g).distanceM, why}); } }
                was = h; }
            std::lock_guard<std::mutex> hold(mine); km += 1; } }); }
        for (auto& hand : hands) { hand.join(); }
        std::sort(found.begin(), found.end(), [](const Step& a, const Step& b) { return a.sheer > b.sheer; }); std::map<std::string, std::vector<const Step*>> by; for (const Step& f : found) { by[f.why].push_back(&f); }
        std::printf("%s: %.0f km of lines, %zu sheer steps over %.1f m\n", name.c_str(), km, found.size(), least);
        for (const auto& [why, all] : by) { std::printf("  %5zu  %-34s", all.size(), why.c_str()); for (size_t k = 0; k < all.size() && k < 4; ++k) { std::printf("  %.1f m at %.5f %.5f", all[k]->sheer, all[k]->lat, all[k]->lon); } std::printf("\n"); }
        return 0; }
    const auto tell = [&](double x) { const Vec3d d = at(x); const TerrainSample s = t.sampleAt(d, 0.); const RiverSample r = t.riverAt(d);
        std::printf("  x %.4f height %.3f water %.2f middle %.2f half %.2f | found %d dist %.2f half %.2f level %.2f floor %.2f rim %.2f slot %.3f gorge %.3f bench %.2f x %.2f\n", x, s.heightM, s.waterHeightM, s.riverMiddleM, s.riverHalfM, int(r.found), r.distanceM, r.halfWidthM, r.waterHeightM, r.floorM, r.rimM, r.slot, r.gorge, r.benchAt, r.benchShare); };
    double before = t.sampleAt(at(-run / 2), 0.).heightM;
    for (double x = -run / 2 + .5; x < run / 2; x += .5) { const double h = t.sampleAt(at(x), 0.).heightM;
        if (std::fabs(h - before) > least) { double a = x - .5, b = x, ha = before; for (int k = 0; k < 24; ++k) { const double m = (a + b) / 2, hm = t.sampleAt(at(m), 0.).heightM; if (std::fabs(hm - ha) > std::fabs(h - before) / 2) { b = m; } else { a = m; } }
            const double left = std::fabs(t.sampleAt(at(b), 0.).heightM - t.sampleAt(at(a), 0.).heightM); std::printf("step %.2f m at x %.2f, of it sheer %.2f, cause: %s\n", h - before, x, left, left > .3 ? cause(at(a), at(b), left).c_str() : "-"); if (left > .3) { tell(a); tell(b); std::printf("  without:"); for (int k = 0; k < kParts; ++k) { std::printf(" %s %.1f", parts[k].name, std::fabs(without[k]->sampleAt(at(a), 0.).heightM - without[k]->sampleAt(at(b), 0.).heightM)); } std::printf("\n"); } }
        before = h; }
}

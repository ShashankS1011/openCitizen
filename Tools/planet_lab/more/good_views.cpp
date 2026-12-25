// Places that show what they are for: good_views spruce|coast|range : lat lon heading and what stands in the picture, best first.
#include "PlanetNature.h"
#include "PlanetQuadtree.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetStands.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <memory>
#include <mutex>
#include <string>
#include <thread>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    const std::string what = argc > 1 ? argv[1] : "spruce", root = "Content/Terrain/Stamps/arden/";
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest(root + "arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load(root + natureFile("arden"))) { return 1; } t.setNature(map, ardenNature());
    const double r = p.radiusM; std::mutex one; std::vector<std::thread> hands; struct Hit { double score; char text[240]; }; std::vector<Hit> hits;
    const int many = what == "spruce" ? 9000 : 160000;
    for (int h = 0; h < 8; ++h) { hands.emplace_back([&, h] { for (int k = h; k < many; k += 8) {
        const double z = 1 - 2 * (k + .5) / many, a = k * 2.399963, fl = std::sqrt(1 - z * z); const Vec3d up(fl * std::cos(a), fl * std::sin(a), z); if (std::fabs(z) > .85) { continue; }
        const double here = t.heightAt(up, 30.); if (here < 8) { continue; }
        const Vec3d e = normalized(cross(Vec3d(0, 0, 1), up)), n = cross(up, e); const auto at = [&](double x, double y) { return normalized(up * r + e * x + n * y); };
        Hit best{-1, {}};
        if (what == "spruce") {
            if (t.wildAt(up) < 1) { continue; } std::vector<NodeId> nodes; nodesWithinRange(up, r, levelForEdgeLength(r, kStandNodeM), 90., nodes); std::vector<StandTree> trees; for (const NodeId& q : nodes) { scatterStands(t, q, trees); }
            int spruce = 0, all = 0, old = 0; double nearest = 1e9; for (const StandTree& q : trees) { const double d = std::hypot(dot(q.at.position, e), dot(q.at.position, n)); if (d > 90) { continue; } ++all; nearest = std::min(nearest, d); if (static_cast<int>(q.wood) == 0) { ++spruce; old += q.heightM > 14; } }
            if (all < 60 || spruce < .8 * all || nearest < 1.6) { continue; } double high = -1; int way = 0; for (int w = 0; w < 12; ++w) { const double g = t.heightAt(at(60 * std::sin(w * kPi / 6), 60 * std::cos(w * kPi / 6)), 2.) - here; if (g > high && g < 12) { high = g; way = w; } }
            best.score = old + .2 * spruce; std::snprintf(best.text, 240, "%.5f,%.5f,%d  %d trees in 90 m, %d spruce, %d tall, rises %.1f m", std::asin(z) * 57.29578, std::atan2(up.y, up.x) * 57.29578, way * 30, all, spruce, old, high);
        } else {
            const bool coast = what == "coast"; if (!coast && here < 300) { continue; }
            for (int w = 0; w < 12; ++w) { const double c = w * kPi / 6; double land = 0, water = 0, high = -1e9, low = 1e9; int turns = 0; bool was = false;
                for (int j = -3; j <= 3; ++j) { for (const double m : {400., 900., 1600., 2600., 4200., 6500., 9500.}) { const double b = c + j * .19, x = m * std::sin(b), y = m * std::cos(b), g = t.heightAt(at(x, y), 60.); const bool wet = g < 0; land += !wet; water += wet; high = std::max(high, g); low = std::min(low, g); if (m > 400 && wet != was) { ++turns; } was = wet; } }
                const double share = land / (land + water); double score = coast ? (share > .35 && share < .72 ? turns + .012 * std::min(high, 600.) : -1) : (high < 4200 ? (high - low) * .001 * (high > 1500) * (share > .95) : -1);
                if (score > best.score) { best.score = score; std::snprintf(best.text, 240, "%.5f,%.5f,%d  eye on %.0f m, land %.2f, from %.0f to %.0f m, shore crossed %d times", std::asin(z) * 57.29578, std::atan2(up.y, up.x) * 57.29578, w * 30, here, share, low, high, turns); } }
            if (best.score < 0) { continue; }
        }
        std::lock_guard<std::mutex> hold(one); hits.push_back(best);
    } }); }
    for (std::thread& q : hands) { q.join(); } std::sort(hits.begin(), hits.end(), [](const Hit& a, const Hit& b) { return a.score > b.score; });
    for (size_t k = 0; k < hits.size() && k < 8; ++k) { std::printf("%6.2f  %s\n", hits[k].score, hits[k].text); } return 0;
}

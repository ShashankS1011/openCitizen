// The baked country: never touches ground that has been built on, joins it without a step, and is
// the same wherever it is asked for.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>

#include "PlanetCrags.h"
#include "PlanetCubeSphere.h"
#include "PlanetStands.h"
#include "PlanetUndergrowth.h"
#include "PlanetWoodland.h"
#include "PlanetNature.h"
#include "PlanetNoise.h"
#include "PlanetOutlook.h"
#include "PlanetTerrain.h"
#include "TestHarness.h"

using namespace planet;

namespace {

std::shared_ptr<const NatureMap> smallMap(NatureParams p) {
    const int n = 128;
    p.cells = n;
    std::vector<float> height(static_cast<size_t>(6 * n * n));
    std::vector<uint8_t> marks(height.size() * 7, 90);
    for (int f = 0; f < 6; ++f) {
        for (int j = 0; j < n; ++j) {
            for (int i = 0; i < n; ++i) {
                const Vec3d d = NatureMap::cellDirection(n, f, i + 0.5, j + 0.5);
                height[static_cast<size_t>((f * n + j) * n + i)] = static_cast<float>(900.0 + 1500.0 * gradientNoise3(d * 6.0, 5u));
            }
        }
    }
    std::vector<RiverReach> reaches;
    const char* path = "Intermediate/Standalone/nature_test.pnat";
    CHECK(NatureMap::save(path, p, height, marks, n, reaches));
    auto map = std::make_shared<NatureMap>();
    CHECK(map->load(path));
    std::remove(path);
    return map;
}

bool same(const TerrainSample& a, const TerrainSample& b) {
    return a.heightM == b.heightM && a.waterHeightM == b.waterHeightM && a.mountain == b.mountain && a.landness == b.landness &&
           a.flowMask == b.flowMask && a.talusMask == b.talusMask && a.stampWeight == b.stampWeight;
}

} // namespace

TEST(nature_leaves_built_ground_alone) {
    NatureParams p = kharisNature();
    TerrainModel before(makeDesertParams(p.radiusM, p.seed));
    const Vec3d home = normalized(Vec3d(0.3, 0.7, 0.2));
    before.addSite(home, 440.0, 600.0);
    TerrainModel after(before);
    after.setNature(smallMap(p), p);
    CHECK(after.nature() != nullptr);
    const Vec3d east = normalized(cross(Vec3d(0.0, 0.0, 1.0), home)), north = cross(home, east);
    for (int k = 0; k < 400; ++k) {
        const double a = k * 2.399963, q = 5100.0 * std::sqrt(k / 400.0);
        const Vec3d d = normalized(home + (east * std::cos(a) + north * std::sin(a)) * (q / p.radiusM));
        for (const double fine : {0.0, 3.0, 200.0}) { CHECK(same(before.sampleAt(d, fine), after.sampleAt(d, fine))); }
        CHECK(before.climateAt(d, 900.0).moisture == after.climateAt(d, 900.0).moisture);
    }
    CHECK(after.wildAt(normalized(home * -1.0)) == 1.0);
}

TEST(nature_joins_without_a_step) {
    NatureParams p = kharisNature();
    TerrainModel t(makeDesertParams(p.radiusM, p.seed));
    const Vec3d home = normalized(Vec3d(-0.5, 0.4, 0.6));
    t.addSite(home, 200.0, 300.0);
    t.setNature(smallMap(p), p);
    const Vec3d east = normalized(cross(Vec3d(0.0, 0.0, 1.0), home));
    double last = t.heightAt(home), worst = 0.0;
    for (double q = 1.0; q < 40000.0; q += 1.0) {
        const double h = t.heightAt(normalized(home + east * (q / p.radiusM)));
        worst = std::max(worst, std::fabs(h - last));
        last = h;
    }
    CHECK(worst < 14.0); // a cliff may be this steep; a seam would be tens or hundreds of metres
}

TEST(nature_grades_sites_added_later) {
    NatureParams p = kharisNature();
    TerrainModel t(makeDesertParams(p.radiusM, p.seed));
    t.setNature(smallMap(p), p);
    const Vec3d spot = normalized(Vec3d(0.1, -0.9, 0.2));
    const double level = t.heightAt(spot);
    t.addSite(spot, 200.0, 150.0);
    const Vec3d east = normalized(cross(Vec3d(0.0, 0.0, 1.0), spot));
    for (double q = 0.0; q < 200.0; q += 20.0) { CHECK_NEAR(t.heightAt(normalized(spot + east * (q / p.radiusM))), level, 0.2); }
}

TEST(nature_lakes_are_level_and_found_again) {
    NatureParams p = ardenNature();
    const int n = 128;
    p.cells = n;
    std::vector<float> height(static_cast<size_t>(6 * n * n), 120.0f);
    std::vector<uint8_t> marks(height.size() * 7, 60);
    std::vector<LakeCell> lakes;
    // A bowl four cells wide in the middle of the first face, its level known one cell further out.
    for (int j = 60; j < 66; ++j) {
        for (int i = 60; i < 66; ++i) {
            const bool wet = i > 60 && j > 60 && i < 65 && j < 65;
            if (wet) { height[static_cast<size_t>(j * n + i)] = 60.0f; }
            lakes.push_back({static_cast<uint32_t>(j * n + i), 100.0f});
        }
    }
    const char* path = "Intermediate/Standalone/nature_lakes.pnat";
    CHECK(NatureMap::save(path, p, height, marks, n, {}, lakes));
    auto map = std::make_shared<NatureMap>();
    CHECK(map->load(path));
    std::remove(path);
    CHECK(map->lakes().size() == lakes.size());
    CHECK(map->lakeAt(NatureMap::cellDirection(n, 0, 62.5, 62.5)) == 100.0);
    CHECK(map->lakeAt(NatureMap::cellDirection(n, 0, 60.5, 65.5)) == 100.0);
    CHECK(map->lakeAt(NatureMap::cellDirection(n, 0, 58.5, 62.5)) == kNoWaterM);
    CHECK(map->lakeAt(NatureMap::cellDirection(n, 3, 62.5, 62.5)) == kNoWaterM);
    TerrainModel t(makeEarthlikeParams(p.radiusM, p.seed));
    t.setNature(map, p);
    const TerrainSample middle = t.sampleAt(NatureMap::cellDirection(n, 0, 63.0, 63.0));
    CHECK(middle.waterHeightM == 100.0);
    CHECK(middle.underWater());
}

// Trees, low plants and wall rocks: the same whenever they are asked for, none on built ground, none in the water.
TEST(nature_plants_and_rocks_keep_to_the_wild) {
    for (const bool desert : {false, true}) {
        NatureParams p = desert ? kharisNature() : ardenNature();
        TerrainModel t(desert ? makeDesertParams(p.radiusM, p.seed) : makeEarthlikeParams(p.radiusM, p.seed));
        const Vec3d home = normalized(Vec3d(-0.5, 0.4, 0.6));
        t.addSite(home, 200.0, 300.0);
        t.setNature(smallMap(p), p);
        const Vec3d east = normalized(cross(Vec3d(0.0, 0.0, 1.0), home)), north = cross(home, east);
        size_t plants = 0, fallen = 0, astray = 0, hiddenPatches = 0, hiddenYetSeen = 0;
        const auto lies = [&](const Vec3d& position) {
            const Vec3d dir = normalized(position);
            CHECK(t.wildAt(dir) > 0.0);
            CHECK(length(position - home * length(position)) > 300.0);
        };
        const int level = levelForEdgeLength(p.radiusM, 64.0);
        for (int i = 0; i < 60; ++i) {
            const double far = i < 12 ? 60.0 * i : 900.0 * i, turn = 2.4 * i; // the site itself, then the country round it
            const Vec3d dir = normalized(home + (east * std::cos(turn) + north * std::sin(turn)) * (far / p.radiusM));
            const NodeId node = nodeContaining(dir, level);
            for (int k = 0; k < static_cast<int>(LowPlant::Count); ++k) {
                std::vector<ScatterInstance> a, b;
                scatterLowPlants(t, node, static_cast<LowPlant>(k), a);
                scatterLowPlants(t, node, static_cast<LowPlant>(k), b);
                CHECK(a.size() == b.size());
                CHECK(habitOf(static_cast<LowPlant>(k)).desert == desert || a.empty());
                for (size_t n = 0; n < a.size(); ++n) {
                    CHECK(length(a[n].position - b[n].position) == 0.0);
                    lies(a[n].position);
                    CHECK(!t.sampleAt(normalized(a[n].position)).underWater());
                }
                plants += a.size();
            }
            std::vector<CragPiece> rocks, again;
            scatterCrags(t, node, rocks);
            scatterCrags(t, node, again);
            CHECK(rocks.size() == again.size());
            for (size_t n = 0; n < rocks.size(); ++n) { CHECK(length(rocks[n].position - again[n].position) == 0.0); lies(rocks[n].position); }
            // The high walls and the open slopes in the nodes of their own; no ledge shows its open back from above.
            const auto over = [&](double edgeM) { return nodeContaining(dir, levelForEdgeLength(p.radiusM, edgeM)); };
            if (i % 4 == 0) {
                rocks.clear(); again.clear();
                scatterCrags(t, over(kGreatCragNodeM), rocks, true);
                scatterCrags(t, over(kGreatCragNodeM), again, true);
                CHECK(rocks.size() == again.size());
                for (size_t n = 0; n < rocks.size(); ++n) { CHECK(length(rocks[n].position - again[n].position) == 0.0); lies(rocks[n].position); }
                for (const FieldSize size : {FieldSize::Great, FieldSize::Middle, FieldSize::Small}) {
                    rocks.clear(); again.clear();
                    scatterFieldRocks(t, over(fieldNodeEdgeM(size)), size, rocks);
                    scatterFieldRocks(t, over(fieldNodeEdgeM(size)), size, again);
                    CHECK(rocks.size() == again.size());
                    for (size_t n = 0; n < rocks.size(); ++n) {
                        const CragPiece& q = rocks[n];
                        CHECK(length(q.position - again[n].position) == 0.0);
                        lies(q.position);
                        const FieldForm& f = fieldForms(desert)[static_cast<size_t>(q.form)];
                        // What the wind laid behind it lies on the ground: no rim higher over it than the skirt below reaches down.
                        if (DriftPiece d, twice; size != FieldSize::Small && driftBehind(t, q, d)) {
                            CHECK(driftBehind(t, q, twice) && length(twice.position - d.position) == 0.0 && twice.heightM == d.heightM);
                            CHECK(std::fabs(dot(d.up, d.along)) < 1e-9 && dot(d.up, normalized(q.position)) > 0.8 && d.heightM > 0.0 && d.lengthM <= 16.0);
                            const Vec3d tip = d.position + d.along * (0.7 * d.lengthM);
                            CHECK(length(tip) - p.radiusM < t.heightAt(normalized(tip), 1.0) + 1.0 * d.heightM + 0.4);
                        }
                        for (int s = 0; f.kind == FieldRock::Ledge && s < 5; ++s) {
                            const Vec3d rim = q.position + (cross(q.up, q.out) * ((0.21 * s - 0.42) * f.widthM) + q.up * f.rimM[s] + q.out * f.rimAtM[s]) * q.scale;
                            CHECK(length(rim) - p.radiusM < t.heightAt(normalized(rim), 2.0) + 0.35 * q.scale);
                        }
                    }
                }
            }
            // What a ridge is said to hide is hidden: hardly a point of it can be seen, and nothing close by is ever said to be.
            if (i % 8 == 0) {
                const auto top = [&](const Vec3d& d, double fine) { const double h = t.heightAt(d, fine); return p.radiusM + (desert ? h : std::max(h, 0.0)); }; // (the sea hides its bed)
                const Vec3d eye = dir * (top(dir, 0.0) + 1.72);
                Outlook out;
                out.look(t, eye, desert ? 3.0 : 22.0);
                for (const double edgeM : {40.0, 300.0, 1500.0}) {
                    std::vector<NodeId> around;
                    nodesWithinRange(dir, p.radiusM, levelForEdgeLength(p.radiusM, edgeM), 4.0 * edgeM, around);
                    for (const NodeId& n : around) {
                        if (!out.hides(n)) { continue; }
                        const Vec3d mid = nodeCenterDirection(n), at = mid * top(mid, 0.0);
                        CHECK(length(at - eye) > 60.0);
                        bool clear = true;
                        for (int s = 1; s < 200 && clear; ++s) { const Vec3d on = eye + (at - eye) * (s / 200.0); clear = length(on) > top(normalized(on), 6.0) - 0.3; }
                        ++hiddenPatches; hiddenYetSeen += clear;
                    }
                }
            }
            if (!desert) {
                std::vector<StandTree> trees, twice;
                scatterStands(t, node, trees);
                scatterStands(t, node, twice);
                CHECK(trees.size() == twice.size());
                for (const StandTree& tree : trees) { lies(tree.at.position); }
                // What lies on the forest floor fell from a tree nearby, needles under conifers only, and the same every time.
                std::vector<ForestFloorItem> floor, lain;
                NodeId patch = node;
                const int finest = levelForEdgeLength(p.radiusM, 19.0);
                while (patch.level < finest) { patch = {patch.face, static_cast<uint8_t>(patch.level + 1), patch.x * 2 + 1, patch.y * 2}; }
                scatterForestFloor(t, patch, false, floor, true);
                scatterForestFloor(t, patch, false, lain, true);
                CHECK(floor.size() == lain.size());
                const Vec3d middle = nodeCenterDirection(patch), e = normalized(cross(Vec3d(0.0, 0.0, 1.0), middle)), u = cross(middle, e);
                std::vector<StandTree> around;
                std::vector<uint64_t> asked;
                for (int k = 0; k < 25; ++k) {
                    const NodeId next = nodeContaining(normalized(middle + (e * (k % 5 - 2) + u * (k / 5 - 2)) * (18.0 / p.radiusM)), level);
                    if (std::find(asked.begin(), asked.end(), packNodeId(next)) != asked.end()) { continue; }
                    asked.push_back(packNodeId(next));
                    scatterStands(t, next, around);
                }
                if (t.wildAt(nodeCenterDirection(patch)) >= 1.0) {
                    for (size_t n = 0; n < std::min(floor.size(), lain.size()); ++n) {
                        CHECK(length(floor[n].form.position - lain[n].form.position) == 0.0);
                        const bool needles = floor[n].form.variant == Needles || floor[n].form.variant == FallenCone;
                        const bool leaves = floor[n].form.variant == OakLeaves || floor[n].form.variant == MapleLeaves;
                        bool under = !needles && !leaves;
                        for (const StandTree& tree : around) {
                            const bool conifer = tree.wood == Wood::Spruce || tree.wood == Wood::Juniper;
                            under |= (conifer ? needles : leaves) && length(tree.at.position - floor[n].form.position) < 26.0;
                        }
                        fallen += under; astray += !under;
                    }
                }
            }
        }
        CHECK(desert || (fallen > 0 && astray == 0));
        if (!desert) { std::printf("forest floor: %zu pieces under their own trees, %zu astray\n", fallen, astray); }
        std::printf("behind ridges: %zu patches, %zu of them to be seen after all\n", hiddenPatches, hiddenYetSeen);
        CHECK(hiddenPatches > 0 && hiddenYetSeen * 50 <= hiddenPatches);
        CHECK(plants > 0 || desert); // (the small desert is deep sand everywhere, where nothing grows)
    }
}

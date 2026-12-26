// The baked country: never touches ground that has been built on, joins it without a step, and is
// the same wherever it is asked for.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <vector>

#include "PlanetChunkMesh.h"
#include "PlanetCliff.h"
#include "PlanetCrags.h"
#include "PlanetCubeSphere.h"
#include "PlanetGrassPages.h"
#include "PlanetMeadow.h"
#include "PlanetStands.h"
#include "PlanetUndergrowth.h"
#include "PlanetWoodland.h"
#include "PlanetNature.h"
#include "PlanetQuadtree.h"
#include "PlanetNoise.h"
#include "PlanetPreview.h"
#include "PlanetSurface.h"
#include "PlanetOutlook.h"
#include "PlanetTerrain.h"
#include "TestHarness.h"

using namespace planet;

namespace {

// (The land under every form is the same rolling one; calm: marked as lowland without sand, where hills are laid.)
std::shared_ptr<const NatureMap> smallMap(NatureParams p, bool calm = false, uint8_t rain = 90) {
    const int n = 128;
    p.cells = n;
    std::vector<float> height(static_cast<size_t>(6 * n * n));
    std::vector<uint8_t> marks(height.size() * 7, 90);
    for (size_t i = 3; i < marks.size(); i += 7) { marks[i] = rain; }
    for (size_t i = 0; calm && i < height.size(); ++i) { marks[i * 7 + 1] = 0; marks[i * 7 + 6] = 8; }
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
        double strict = 0.0;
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
                CHECK(growsOn(static_cast<LowPlant>(k), desert) || a.empty());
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
                for (int k = 0; k < 81; ++k) { // (all trees within 26 m of any corner of the patch)
                    const NodeId next = nodeContaining(normalized(middle + (e * (k % 9 - 4) + u * (k / 9 - 4)) * (14.0 / p.radiusM)), levelForEdgeLength(p.radiusM, kStandNodeM)); // (the trees one sees: another size of cell has another wood)
                    if (std::find(asked.begin(), asked.end(), packNodeId(next)) != asked.end()) { continue; }
                    asked.push_back(packNodeId(next));
                    scatterStands(t, next, around);
                }
                const double strewn = 0.71 * nodeEdgeLengthM(patch, p.radiusM) / 4.0 + 1.0; // (asked in the middle of a quarter of the patch's side, and lying uphill or down)
                if (t.wildAt(nodeCenterDirection(patch)) >= 1.0) {
                    for (size_t n = 0; n < std::min(floor.size(), lain.size()); ++n) {
                        CHECK(length(floor[n].form.position - lain[n].form.position) == 0.0);
                        const bool needles = floor[n].form.variant == Needles || floor[n].form.variant == FallenCone;
                        const bool leaves = floor[n].form.variant == OakLeaves || floor[n].form.variant == MapleLeaves;
                        bool under = !needles && !leaves;
                        for (const StandTree& tree : around) {
                            const bool conifer = tree.wood == Wood::Spruce || tree.wood == Wood::Juniper;
                            // (As far as leaves drift from a crown of that size, as crownsOver has it, and the grid they are strewn by.)
                            const double reach = std::max(static_cast<double>(tree.crownM), habitOf(tree.wood).crownShare * static_cast<double>(tree.heightM)) * (conifer ? 1.25 : 1.7) + strewn;
                            under |= (conifer ? needles : leaves) && length(tree.at.position - floor[n].form.position) < std::max(reach, 4.0);
                            strict = std::max(strict, (conifer ? needles : leaves) ? reach : 0.0);
                        }
                        if (!under && astray < 6) {
                            double least = 1.0e9; const StandTree* own = nullptr;
                            for (const StandTree& tree : around) { if ((tree.wood == Wood::Spruce || tree.wood == Wood::Juniper) != needles) { continue; } const double d = length(tree.at.position - floor[n].form.position); if (d < least) { least = d; own = &tree; } }
                            std::printf("astray: a %s, number %d of view %d, the nearest of its kind among %zu trees %.1f m off, wood %d, %.1f m tall, crown %.1f, strewn %.1f\n", needles ? "needle" : "leaf", static_cast<int>(n), i, around.size(), least, own ? static_cast<int>(own->wood) : -1, own ? static_cast<double>(own->heightM) : 0.0, own ? static_cast<double>(own->crownM) : 0.0, strewn);
                        }
                        fallen += under; astray += !under;
                    }
                }
            }
        }
        CHECK(desert || (fallen > 0 && astray == 0));
        if (!desert) { std::printf("forest floor: %zu pieces under their own trees, %zu astray; the widest reach %.0f m\n", fallen, astray, strict); }
        std::printf("behind ridges: %zu patches, %zu of them to be seen after all\n", hiddenPatches, hiddenYetSeen);
        CHECK(hiddenPatches > 0 && hiddenYetSeen * 50 <= hiddenPatches);
        CHECK(plants > 0 || desert); // (the small desert is deep sand everywhere, where nothing grows)
    }
}

// The wood's floor: the same whoever asks, only under and about standing trees, never in a trunk, and more of it where light falls in.
TEST(wood_floor_grows_by_the_light_of_the_trees_that_stand) {
    const NatureParams p = ardenNature();
    TerrainModel t(makeEarthlikeParams(p.radiusM, p.seed));
    t.setNature(smallMap(p), p);
    size_t plants = 0, woods = 0, brightSpots = 0, darkSpots = 0;
    double bright = 0.0, dark = 0.0;
    for (int i = 0; i < 400 && woods < 12; ++i) {
        const double z = -0.95 + 1.9 * (i + 0.5) / 400.0, turn = 2.399963 * i, flat = std::sqrt(1.0 - z * z);
        const Vec3d dir(flat * std::cos(turn), flat * std::sin(turn), z);
        std::vector<StandTree> trees;
        scatterStands(t, nodeContaining(dir, levelForEdgeLength(p.radiusM, kStandNodeM)), trees);
        if (trees.size() < 60) { continue; }
        ++woods;
        const Vec3d under = normalized(trees[trees.size() / 2].at.position);
        CHECK(floorLightAt(t, under).wood > 0.0);
        CHECK(floorLightAt(t, under).trunkM < 1.0);
        for (int k = 0; k < static_cast<int>(WoodPlant::Count); ++k) {
            const WoodPlant kind = static_cast<WoodPlant>(k);
            const NodeId node = nodeContaining(under, levelForEdgeLength(p.radiusM, habitOf(kind).nodeEdgeM));
            std::vector<ScatterInstance> a, b;
            scatterWoodFloor(t, node, kind, a);
            scatterWoodFloor(t, node, kind, b);
            CHECK(a.size() == b.size());
            for (size_t n = 0; n < a.size(); ++n) {
                CHECK(length(a[n].position - b[n].position) == 0.0);
                CHECK(a[n].scale >= habitOf(kind).lowM && a[n].scale <= habitOf(kind).highM);
                const Vec3d d = normalized(a[n].position);
                CHECK(!t.sampleAt(d).underWater());
                if (n % 8 == 0) {
                    // (Another node, asked from this very spot, sees the same roof.)
                    const FloorLight light = floorLightAt(t, d);
                    CHECK(light.wood > 0.0);
                    // (Litter lies up to the foot of a tree; the foot itself is where the tree stands.)
                    if (kind == WoodPlant::Foot) { CHECK(light.trunkM < 0.05); } else { CHECK(light.trunkM > (isLying(kind) ? 0.2 : 0.5)); }
                }
            }
            plants += a.size();
        }
        for (int n = 0; n < 64; ++n) {
            const Vec3d east = normalized(cross(Vec3d(0.0, 0.0, 1.0), under)), north = cross(under, east);
            const Vec3d d = normalized(under + (east * (n % 8 * 5.0) + north * (n / 8 * 5.0)) * (1.0 / p.radiusM));
            const FloorLight light = floorLightAt(t, d);
            if (light.wood < 0.99) { continue; }
            const double share = woodPlantShare(WoodPlant::Tuft, light, t.climateAt(d, t.heightAt(d)), 0.0, d * p.radiusM, p.seed);
            if (light.light > 0.55) { bright += share; ++brightSpots; } else if (light.light < 0.25) { dark += share; ++darkSpots; }
        }
    }
    std::printf("wood floor: %zu woods, %zu plants, tufts %.2f in the light (%zu), %.2f in the dark (%zu)\n", woods, plants, brightSpots ? bright / static_cast<double>(brightSpots) : 0.0, brightSpots,
                darkSpots ? dark / static_cast<double>(darkSpots) : 0.0, darkSpots);
    CHECK(woods == 0 || plants > 0);
    if (brightSpots > 8 && darkSpots > 8) { CHECK(bright / static_cast<double>(brightSpots) > 2.0 * dark / static_cast<double>(darkSpots)); }
}

TEST(bumps_lie_in_open_country_only_and_are_walked_on) {
    for (const bool dry : {false, true}) {
        NatureParams p = dry ? kharisNature() : ardenNature();
        const TerrainParams world = dry ? makeDesertParams(p.radiusM, p.seed) : makeEarthlikeParams(p.radiusM, p.seed);
        TerrainModel with(world), without(world);
        const Vec3d home = normalized(Vec3d(0.4, 0.7, 0.3));
        with.addSite(home, 200.0, 300.0); without.addSite(home, 200.0, 300.0);
        const auto map = smallMap(p);
        p.bumps = 1.0; with.setNature(map, p);
        p.bumps = 0.0; without.setNature(map, p);
        const Vec3d side = normalized(cross(Vec3d(0.0, 0.0, 1.0), home));
        for (double q = 0.0; q < 200.0; q += 10.0) { const Vec3d d = normalized(home + side * (q / p.radiusM)); CHECK(with.heightAt(d) == without.heightAt(d)); }
        double steepest = 0.0, most = 0.0; int moved = 0, steps = 0, steep = 0;
        TestRandom rng(4431);
        for (int k = 0; k < 160; ++k) {
            const Vec3d up = rng.direction(), east = normalized(cross(Vec3d(0.0, 0.0, 1.0), up));
            double last = 1.0e9;
            for (int i = 0; i < 60; ++i) {
                const Vec3d d = normalized(up + east * (i / p.radiusM));
                const double more = with.heightAt(d) - without.heightAt(d);
                if (i > 0) { const double rise = std::fabs(more - last); steepest = std::max(steepest, rise); ++steps; steep += rise > 0.45; }
                moved += std::fabs(more) > 0.05; most = std::max(most, std::fabs(more)); last = more;
            }
        }
        std::printf("bumps, %s: %d of %d places moved, at most %.1f m; steepest step %.2f, over 0.45: %d\n", dry ? "dry" : "green", moved, steps, most, steepest, steep);
        CHECK(moved > 500);
        CHECK(most < 14.0);
        CHECK(steep < steps / 200); // (here and there a bank; nowhere a wall)
    }
}

TEST(hills_leave_settlements_and_waters_alone) {
    for (const bool dry : {false, true}) {
        NatureParams p = dry ? kharisNature() : ardenNature();
        const TerrainParams world = dry ? makeDesertParams(p.radiusM, p.seed) : makeEarthlikeParams(p.radiusM, p.seed);
        TerrainModel with(world), without(world);
        const Vec3d home = normalized(Vec3d(0.4, 0.7, 0.3));
        with.addSite(home, 200.0, 300.0); without.addSite(home, 200.0, 300.0);
        const auto map = smallMap(p, true);
        const double hills = p.hills; CHECK(hills > 0.0);
        with.setNature(map, p);
        p.hills = 0.0; without.setNature(map, p);
        const Vec3d side = normalized(cross(Vec3d(0.0, 0.0, 1.0), home));
        for (double q = 0.0; q < 200.0; q += 10.0) { const Vec3d d = normalized(home + side * (q / p.radiusM)); CHECK(with.heightAt(d) == without.heightAt(d)); }
        double most = 0.0; int moved = 0, wet = 0;
        TestRandom rng(5519);
        for (int k = 0; k < 6000; ++k) {
            const Vec3d d = rng.direction();
            const TerrainSample a = with.sampleAt(d), b = without.sampleAt(d);
            CHECK(a.heightM > b.heightM - 12.0); // (a ridge has a shallow foot before it, and gullies start elsewhere on a slope)
            most = std::max(most, a.heightM - b.heightM); moved += a.heightM > b.heightM + 5.0;
            if (b.underWater() && b.riverHalfM > 2.0 && b.riverMiddleM < 0.8 * b.riverHalfM) { ++wet; CHECK(a.underWater()); }
        }
        std::printf("hills, %s: %d of 6000 places higher, at most %.0f m; %d places in rivers\n", dry ? "dry" : "green", moved, most, wet);
        CHECK(moved > 60); CHECK(most < 230.0);
    }
}

TEST(outcrops_stand_in_their_band_and_no_tree_in_them) {
    const NatureParams p = ardenNature();
    TerrainModel t(makeEarthlikeParams(p.radiusM, p.seed));
    const Vec3d home = normalized(Vec3d(0.4, 0.7, 0.3));
    t.addSite(home, 300.0, 300.0);
    t.setNature(smallMap(p, true), p);
    const std::vector<FieldForm>& forms = fieldForms(false);
    int bodies = 0, blocks = 0, banks = 0, free = 0, trees = 0, between = 0, looked = 0;
    TestRandom rng(7331);
    const auto gather = [&](const Vec3d& d, FieldSize size, double reach) {
        // Every node keeps its own, so that neighbours together have each rock once.
        std::vector<NodeId> nodes; std::vector<CragPiece> all;
        nodesWithinRange(d, p.radiusM, levelForEdgeLength(p.radiusM, fieldNodeEdgeM(size)), reach, nodes);
        for (const NodeId& n : nodes) {
            std::vector<CragPiece> found; scatterFieldRocks(t, n, size, found);
            for (const CragPiece& q : found) { if (forms[static_cast<size_t>(q.form)].kind >= FieldRock::Pillar) { all.push_back(q); } }
        }
        return all;
    };
    for (int k = 0; k < 40000 && looked < 10; ++k) {
        const Vec3d d = rng.direction(); double line = 1.0;
        if (outcropBandAt(p, d, line) < 0.8 || std::fabs(line) > 0.02 || t.wildAt(d) < 1.0) { continue; }
        const std::vector<CragPiece> all = gather(d, FieldSize::Body, 200.0);
        if (all.empty()) { continue; }
        ++looked;
        for (size_t i = 0; i < all.size(); ++i) {
            const CragPiece& q = all[i];
            const FieldForm& f = forms[static_cast<size_t>(q.form)];
            CHECK(f.kind == FieldRock::Body); ++bodies;
            for (size_t j = i + 1; j < all.size(); ++j) { CHECK(length(q.position - all[j].position) > 1.0 || q.form != all[j].form); }
            const Vec3d up = normalized(q.position), side = cross(q.up, q.out);
            CHECK(dot(q.up, up) > 0.96); CHECK(std::fabs(dot(q.up, q.out)) < 1e-9);
            // It goes on seven metres below its foot: nowhere along that foot may one look under it.
            for (double x = -0.4; x <= 0.4; x += 0.2) {
                const Vec3d foot = q.position + side * (x * f.widthM * q.scale) + q.out * (0.9 * f.frontM * q.scale) - q.up * (7.0 * q.scale);
                CHECK(length(foot) - p.radiusM < t.heightAt(normalized(foot), 4.0) + 1.5);
            }
            // The highest third of it is no place for a tree.
            std::vector<StandTree> stand; scatterStands(t, nodeContaining(up, levelForEdgeLength(p.radiusM, kStandNodeM)), stand);
            for (const StandTree& tree : stand) {
                const Vec3d off = tree.at.position - q.position; ++trees;
                between += std::fabs(dot(off, side)) < 0.25 * f.widthM * q.scale && std::fabs(dot(off, q.out)) < 0.4 * f.frontM * q.scale;
            }
        }
        for (const CragPiece& q : gather(d, FieldSize::Great, 200.0)) {
            const FieldForm& f = forms[static_cast<size_t>(q.form)];
            CHECK(length(q.asks) > 0.99); // (one rock, one colour)
            if (f.kind == FieldRock::Bank) {
                // It goes on 0.6 m under itself: its rim is in the ground all round, or nearly.
                const Vec3d side = cross(q.up, q.out); ++banks;
                for (const double x : {-0.4, 0.0, 0.4}) {
                    const Vec3d rim = q.position + side * (x * f.widthM * q.scale) + q.out * (0.8 * f.frontM * q.scale) - q.up * (0.6 * q.scale);
                    free += length(rim) - p.radiusM > t.heightAt(normalized(rim), 2.0);
                }
                continue;
            }
            CHECK(f.kind == FieldRock::Pillar && f.widthM * q.scale < 9.1); ++blocks;
        }
    }
    std::printf("outcrops: %d places, %d of them, %d great blocks and %d banks at their feet (%d corners of these free); of %d trees near by %d stand in the rock\n", looked, bodies, blocks, banks, free, trees, between);
    CHECK(looked == 10); CHECK(blocks > 5); CHECK(banks > 60); CHECK(free * 50 < banks * 3); CHECK(between <= trees / 100);
}

TEST(meadow_plants_stand_on_open_ground_by_their_kind) {
    for (const bool dry : {false, true}) {
        const NatureParams p = dry ? kharisNature() : ardenNature();
        TerrainModel t(dry ? makeDesertParams(p.radiusM, p.seed) : makeEarthlikeParams(p.radiusM, p.seed));
        const Vec3d home = normalized(Vec3d(0.4, 0.7, 0.3));
        t.addSite(home, 300.0, 300.0);
        t.setNature(smallMap(p), p);
        TestRandom rng(977);
        size_t plants = 0;
        for (int k = 0; k < static_cast<int>(MeadowPlant::Count); ++k) {
            const MeadowPlant kind = static_cast<MeadowPlant>(k);
            const MeadowPlantHabit& habit = habitOf(kind);
            const int level = levelForEdgeLength(p.radiusM, habit.nodeEdgeM);
            std::vector<ScatterInstance> built;
            scatterMeadow(t, nodeContaining(home, level), kind, built);
            for (const ScatterInstance& one : built) { CHECK(t.wildAt(normalized(one.position)) >= 1.0); }
            for (int i = 0; i < 24; ++i) {
                const NodeId node = nodeContaining(rng.direction(), level);
                std::vector<ScatterInstance> a, b;
                scatterMeadow(t, node, kind, a);
                scatterMeadow(t, node, kind, b);
                CHECK(a.size() == b.size());
                CHECK((dry ? habit.desert : habit.living) || a.empty());
                for (size_t n = 0; n < a.size() && n < b.size(); ++n) {
                    CHECK(length(a[n].position - b[n].position) == 0.0);
                    CHECK(a[n].scale >= habit.lowM - 1.0e-4f && a[n].scale <= habit.highM + 1.0e-4f);
                    CHECK(a[n].variant < 4096u);
                    if (n % 16 == 0) {
                        const Vec3d d = normalized(a[n].position);
                        CHECK(nodeContaining(d, level) == node);
                        CHECK(!t.sampleAt(d).underWater());
                        // (On the ground as it is drawn. A lone bush, planted out to two kilometres, asks the land itself, and sits deeper than it can be off.)
                        const bool lone = kind == MeadowPlant::Lone;
                        CHECK_NEAR(length(a[n].position) - p.radiusM, drawnGroundAt(t, d).heightM, lone ? 0.12 : 0.001);
                        if (lone) { CHECK(drawnGroundAt(t, d).heightM - (length(a[n].position) - p.radiusM - habit.sinkM * static_cast<double>(a[n].scale)) > 0.0); }
                    }
                }
                plants += a.size();
            }
        }
        std::printf("open country, %s: %zu plants\n", dry ? "dry" : "green", plants);
        CHECK(plants > 1000);
    }
}

// Everything the game works out for one patch of land, step by step, from the ground at one's feet to a sixth of the globe. In December the
// plains' drainage was asked for at every point of the great patches as finely as underfoot; they took a hundred times as long, and no land came.
TEST(patches_cost_alike_near_and_far) {
    const auto now = [] { return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now().time_since_epoch()).count(); };
    const char* steps[] = {"mesh", "grass", "woods", "tone", "wall", "facing", "colour"};
    for (const bool dry : {false, true}) {
        NatureParams p = dry ? kharisNature() : ardenNature();
        TerrainModel t(dry ? makeDesertParams(p.radiusM, p.seed) : makeEarthlikeParams(p.radiusM, p.seed));
        t.setNature(smallMap(p, true), p);
        double near[7] = {};
        for (const double edge : {40.0, 300.0, 2500.0, 20000.0, 60000.0, 160000.0}) {
            double took[7] = {};
            const int many = 3;
            volatile double sink = 0.0;
            for (int k = 0; k < many; ++k) {
                const double z = 0.7 - 0.6 * k, a = k * 2.399963, flat = std::sqrt(1.0 - z * z);
                const NodeId node = nodeContaining(Vec3d(flat * std::cos(a), flat * std::sin(a), z), levelForEdgeLength(p.radiusM, edge));
                ChunkMeshParams how;
                how.resolution = 64;
                ChunkMesh m;
                ChunkDetail detail;
                detail.keepGround = true;
                ChunkCountry country;
                CliffSkin skin;
                double from = now();
                const auto done = [&](int step) { const double at = now(); took[step] += at - from; from = at; };
                const auto each = [&](auto&& ask) {
                    for (size_t v = 0; v < m.positions.size(); ++v) {
                        const Vec3d d = normalized(m.origin + toDouble(m.positions[v]));
                        TerrainSample s;
                        s.heightM = static_cast<double>(m.heights[v]);
                        s.waterHeightM = static_cast<double>(m.waters[v]);
                        m.masks[v].applyToGround(s);
                        sink = sink + ask(d, s, std::acos(clampd(dot(toDouble(m.normals[v]), d), -1.0, 1.0)) * (180.0 / kPi));
                    }
                };
                buildChunkMesh(t, node, how, m); done(0);
                each([&](const Vec3d& d, const TerrainSample& s, double slope) { return meadowSiteAt(t, nullptr, d, s, slope, askedFineM(m)).density; }); done(1);
                each([&](const Vec3d& d, const TerrainSample& s, double slope) { return groundMixAt(t, d, s, slope, askedFineM(m)).forest; }); done(2);
                each([&](const Vec3d& d, const TerrainSample& s, double) { return canopyToneAt(t, d, s.heightM); }); done(3);
                buildCliffSkin(t, node, m, skin); done(4);
                buildChunkDetail(t, node, 65, detail, &m, true); done(5);
                buildChunkCountry(t, node, 65, country, &m, &detail); done(6);
            }
            double all = 0.0, first = 0.0;
            std::printf("a patch of %.0f m, %s:", edge, dry ? "dry" : "green");
            for (int s = 0; s < 7; ++s) { std::printf(" %s %.0f", steps[s], took[s] / many); if (edge < 50.0) { near[s] = took[s]; } all += took[s]; first += near[s]; }
            std::printf(" ms\n");
            // (Against the patch underfoot on the same machine, not against a clock: a busy machine is slow with both.)
            CHECK(all < 5.0 * first + 60.0);
            for (int s = 0; s < 7; ++s) { if (s != 4) { CHECK(took[s] < 9.0 * near[s] + 90.0); } }
        }
    }
}

TEST(lava_grows_over_only_where_it_rains_and_its_heights_stay) {
    NatureParams bare = ardenNature(); bare.lava = 1.0; bare.lavaGrowth = 0.0;
    NatureParams grown = bare; grown.lavaGrowth = 1.0;
    for (const double rain : {0.30, 0.0}) { // (the little map rains 0.35 everywhere, too little for a root to hold in rock)
        TerrainParams land = makeEarthlikeParams(bare.radiusM, bare.seed); land.moistureBias = rain;
        TerrainModel a(land), b(land);
        a.setNature(smallMap(bare), bare); b.setNature(smallMap(grown), grown);
        TestRandom rng(4711);
        int sheets = 0, held = 0;
        for (int i = 0; i < 4000; ++i) {
            const Vec3d d = rng.direction();
            const TerrainSample s = b.sampleAt(d, 0.0);
            CHECK(a.sampleAt(d, 0.0).heightM == s.heightM);
            const Landform form = b.landformAt(d, 2.0);
            CHECK(form.pocket >= 0.0 && form.pocket <= 1.0);
            const Climate air = b.climateAt(d, s.heightM);
            const double soil = lavaSoil(b, form, air);
            CHECK(soil >= 0.0 && soil <= 1.0); CHECK(lavaSoil(a, form, air) == 0.0);
            if (form.lava <= 0.0 || air.moisture < 0.40 || air.temperatureC < -2.0) { CHECK(soil == 0.0); }
            if (form.lava > 0.5) { ++sheets; held += soil > 0.5; }
        }
        CHECK(sheets > 20); CHECK(rain > 0.0 ? held * 20 > sheets && held * 2 < sheets : held * 100 < sheets);
        std::printf("    lava, rain %+.2f: %d places on sheets, %d of them hold soil\n", rain, sheets, held);
    }
}

TEST(tall_stands_and_short_turf_change_the_grasses_and_not_how_closely_they_grow) {
    const NatureParams turf = ardenNature();
    NatureParams hay = turf; hay.tallMeadow = 0.6;
    TerrainParams land = makeEarthlikeParams(turf.radiusM, turf.seed); land.moistureBias = 0.15;
    TerrainModel a(land), b(land);
    a.setNature(smallMap(turf), turf); b.setNature(smallMap(hay), hay);
    TestRandom rng(7031);
    int fields = 0, more = 0, tall = 0, flat = 0; double low = 0.0, high = 0.0;
    for (int i = 0; i < 6000; ++i) {
        const Vec3d d = rng.direction();
        const TerrainSample s = b.sampleAt(d, 0.0);
        CHECK(a.sampleAt(d, 0.0).heightM == s.heightM);
        const double steep = b.slopeDegAt(d, 4.0);
        const MeadowSite before = meadowSiteAt(a, nullptr, d, s, steep, 0.0), after = meadowSiteAt(b, nullptr, d, s, steep, 0.0), again = meadowSiteAt(b, nullptr, d, s, steep, 0.0);
        CHECK(after.density == before.density); CHECK(after.pasture == again.pasture);
        CHECK(after.pasture >= 0.0 && after.pasture <= 1.0);
        if (after.density > 0.3) { ++fields; more += std::fabs(after.pasture - before.pasture) > 0.2; tall += after.pasture > 0.75; flat += after.pasture < 0.25; low += before.pasture; high += after.pasture; }
    }
    CHECK(fields > 100); CHECK(tall > fields / 5); CHECK(flat > fields / 8);
    std::printf("    hay: %d places in grass, tall share %.2f before, %.2f after, %d of them clearly changed\n", fields, low / std::max(1, fields), high / std::max(1, fields), more);
}

TEST(turf_fills_the_heaths_and_stays_out_of_the_woods) {
    const NatureParams was = ardenNature(); NatureParams now = was; now.heathTurf = 1.0;
    TerrainModel a(makeEarthlikeParams(was.radiusM, was.seed)), b(makeEarthlikeParams(was.radiusM, was.seed)); a.setNature(smallMap(was), was); b.setNature(smallMap(now), now);
    int heaths = 0, woods = 0; double before = 0, after = 0;
    for (int i = 0; i < 6000; ++i) {
        const double z = 1 - 2 * (i + .5) / 6000, s = std::sqrt(1 - z * z); const Vec3d d(s * std::cos(i * 2.399963), s * std::sin(i * 2.399963), z);
        const TerrainSample at = a.sampleAt(d); if (at.underWater() || a.wildAt(d) < 1) { continue; }
        const double slope = a.slopeDegAt(d, 2.0); const Flora f = wildFlora(a, d, at, slope, a.climateAt(d, at.heightM), a.natureAt(d, 0.0).flow, 0.0);
        const auto x = meadowSiteAt(a, nullptr, d, at, slope, 0.0), y = meadowSiteAt(b, nullptr, d, at, slope, 0.0);
        CHECK(b.sampleAt(d).heightM == at.heightM); CHECK(y.density >= x.density); CHECK(y.pasture >= -1e-12 && y.pasture <= 1.0 + 1e-12);
        CHECK(y.density * f.grass() <= x.density * 1.0001); // never more than a meadow has
        if (f.heath + f.bracken < 1e-9) { CHECK(y.density == x.density && y.pasture == x.pasture); }
        if (f.heath + f.bracken > .8 && x.density > 0) { static const ScatterLayer wood = forestLayer(); if (scatterDensityAt(a, wood, d, at, slope) >= .45) { ++woods; CHECK(y.density == x.density); } else { ++heaths; before += x.density; after += y.density; } }
    }
    CHECK(heaths > 5); CHECK(after > before * 1.6);
    std::printf("    heaths: %d places, turf %.2f before, %.2f now; %d in woods unchanged\n", heaths, before / std::max(1, heaths), after / std::max(1, heaths), woods);
}

TEST(grass_is_green_among_fern_and_keeps_to_the_cracks_of_bare_rock) {
    const NatureParams was = ardenNature(); NatureParams now = was; now.freshGrass = 1.0; now.rockTufts = .05;
    for (const uint8_t rain : {uint8_t(90), uint8_t(165)}) { // (dry land has the bare rock and no fresh grass at all, wet land the fern)
    TerrainModel a(makeEarthlikeParams(was.radiusM, was.seed)), b(makeEarthlikeParams(was.radiusM, was.seed)); a.setNature(smallMap(was, false, rain), was); b.setNature(smallMap(now, false, rain), now);
    int green = 0, plain = 0, rocks = 0, bare = 0, held = 0;
    for (int i = 0; i < 8000; ++i) {
        const double z = 1 - 2 * (i + .5) / 8000, s = std::sqrt(1 - z * z); const Vec3d d(s * std::cos(i * 2.399963), s * std::sin(i * 2.399963), z);
        const TerrainSample at = a.sampleAt(d); if (at.underWater() || a.wildAt(d) < 1) { continue; }
        const double slope = a.slopeDegAt(d, 2.0); const Flora f = wildFlora(a, d, at, slope, a.climateAt(d, at.heightM), a.natureAt(d, 0.0).flow, 0.0);
        const auto x = meadowSiteAt(a, nullptr, d, at, slope, 0.0), y = meadowSiteAt(b, nullptr, d, at, slope, 0.0);
        CHECK(b.sampleAt(d).heightM == at.heightM); CHECK(x.fresh == 0.0); CHECK(y.fresh >= 0.0 && y.fresh <= 1.0); CHECK(y.density <= x.density);
        if (y.density > 0) { ++(y.fresh > .5 ? green : plain); if (f.bracken + .8 * f.sedge < .05) { CHECK(y.fresh == 0.0); } }
        const double rock = x.density > .02 ? surfaceColourAt(a, d, at, slope, .25).rock : 0.0;
        if (slope <= 14.0 || (x.density > .02 && rock < .15)) { CHECK(y.density == x.density && y.pasture == x.pasture); }
        if (rock > .7 && slope > 14.0) { ++rocks; bare += y.density < .1 * x.density; held += y.density > .9 * x.density; }
    }
    if (rain > 128) { CHECK(green > 20); CHECK(plain > green / 4); } else { CHECK(green == 0); CHECK(rocks > 10); CHECK(bare > rocks / 3); CHECK(held < rocks / 2); }
    std::printf("    grass: %d places green among fern, %d not; %d on rock: %d bare, %d in a crack\n", green, plain, rocks, bare, held);
    }
}

TEST(thicker_turf_fills_the_lean_patches_and_leaves_the_woods_floor) {
    const NodeId id = nodeContaining(kArdenValley, uint8_t(grass::pageLevel));
    double asked[2][4] = {};
    for (int wood = 0; wood < 2; ++wood) {
        for (int i = 0; i < 4; ++i) {
            NatureParams p = ardenNature(); p.thickTurf = i == 3 ? 2.0 : double(i); // (the last one twice: the same page both times)
            TerrainModel t(makeEarthlikeParams(p.radiusM, p.seed));
            t.setNature(smallMap(p), p);
            grass::PagePatch patch{id, nodeCenterDirection(id) * (p.radiusM + 170.0), 8, {}};
            const NodeBounds b = nodeBounds(id);
            for (int y = 0; y <= 8; ++y) { for (int x = 0; x <= 8; ++x) {
                const Vec3d d = faceUvToDirection(id.face, b.u0 + b.size * x / 8.0, b.v0 + b.size * y / 8.0);
                patch.vertices.push_back({toFloat(d * (p.radiusM + 170.0) - patch.origin), 1.0f, 0.0f, wood ? 0.9f : 0.0f, 0.25f});
            } }
            grass::Page page;
            CHECK(grass::buildPage(t, id, grass::PageSource::whole(patch), page));
            asked[wood][i] = page.requested;
        }
        CHECK(asked[wood][1] > asked[wood][0] * 1.5); CHECK(asked[wood][2] == asked[wood][3]);
    }
    CHECK(asked[0][2] > asked[0][1] * 1.05); CHECK(asked[0][2] < asked[0][1] * 1.9); // never more than where the turf is already full
    CHECK(asked[1][2] == asked[1][1]);
    std::printf("    turf: %.0f tufts a page, %.0f thicker, %.0f with the lean patches filled\n", asked[0][0], asked[0][1], asked[0][2]);
}

#include "PlanetHydrology.h"
#include "PlanetScatter.h"
#include "PlanetTerrain.h"
#include "TestHarness.h"
#include <thread>

using namespace planet;

namespace {

constexpr double kRiverTestRadius = 200000.0;

const TerrainModel& riverTestTerrain() {
    static const TerrainModel terrain(makeEarthlikeParams(kRiverTestRadius, 42));
    return terrain;
}

} // namespace

TEST(drainage_in_disjoint_batches_keeps_every_river) {
    const auto& serial = riverTestTerrain();
    auto jobs = [](int batches, const std::function<void(int)>& sample) {
        const auto run = [&](int lane) {
            for (int i = batches - 1 - lane; i >= 0; i -= 3) { sample(i); }
        };
        std::thread a(run, 1);
        std::thread b(run, 2);
        run(0);
        a.join();
        b.join();
    };
    const TerrainModel parallel(serial.params(), jobs);
    const auto& a = serial.hydrology();
    const auto& b = parallel.hydrology();
    CHECK(a.cellCount()==b.cellCount());
    CHECK(a.riverSegmentCount()==b.riverSegmentCount());
    CHECK(a.filledCellCount()==b.filledCellCount());
    for (int i=0; i<a.riverSegmentCount() && i<b.riverSegmentCount(); ++i) {
        double p=0.,q=0.,l=0.,x=0.,y=0.,d=0.;
        a.riverSegment(i,p,q,l);
        b.riverSegment(i,x,y,d);
        CHECK(p==x && q==y && l==d);
    }
    for (int i=0; i<a.cellCount(); i+=23) {
        const auto v=a.cellCenter(i);
        CHECK(parallel.heightAt(v)==serial.heightAt(v));
    }
}

TEST(rivers_exist_and_every_stretch_runs_downhill) {
    const Hydrology& water = riverTestTerrain().hydrology();
    CHECK(water.isBuilt());
    const int count = water.riverSegmentCount();
    std::printf("    %d river stretches on a %.0f km planet, %d of %d cells levelled\n", count, kRiverTestRadius / 1000.0,
                water.filledCellCount(), water.cellCount());
    CHECK(count > 200);
    for (int i = 0; i < count; ++i) {
        double up = 0.0;
        double down = 0.0;
        double lengthM = 0.0;
        water.riverSegment(i, up, down, lengthM);
        CHECK(up > down);  // never level, never uphill
        CHECK(down >= 0.0); // and never below the sea it runs to
        CHECK(lengthM > 0.0 && lengthM < water.cellSizeM() * 3.0);
    }
}

TEST(river_channels_hold_water_and_their_banks_are_dry) {
    const TerrainModel& terrain = riverTestTerrain();
    TestRandom rng(81);
    int inChannel = 0;
    int onBank = 0;
    int inMountains = 0;
    for (int i = 0; i < 3000000 && inChannel < 150; ++i) {
        const Vec3d dir = rng.direction();
        const RiverSample river = terrain.hydrology().riverAt(dir);
        if (!river.found) {
            continue;
        }
        const TerrainSample sample = terrain.sampleAt(dir);
        if (sample.landness <= 0.0) {
            continue;
        }
        // Inside mountain belts rivers are not cut: nothing there is under river water.
        const double presence = terrain.riverPresenceAt(dir);
        if (presence <= 0.0) {
            ++inMountains;
            CHECK(!sample.underWater() || sample.waterHeightM <= 0.0);
            continue;
        }
        if (presence < 1.0) {
            continue; // the foothills, where a river fades in
        }
        if (river.distanceM < river.halfWidthM * 0.8) {
            ++inChannel;
            Vec3d drift, surface;
            const RiverSample flowing = terrain.hydrology().riverAt(dir,&drift,&surface);
            CHECK_NEAR(length(surface),1.,1.e-11);
            CHECK(dot(surface,dir) > .75);
            CHECK(dot(surface,drift) >= -1.e-7);
            CHECK(flowing.distanceM == river.distanceM && flowing.waterHeightM == river.waterHeightM);
            CHECK(std::abs(dot(dir,drift)) < 1.e-9);
            CHECK(length(drift) > .04 && length(drift) <= 2.19);
            const Vec3d ahead = normalized(dir + normalized(drift) * (1./terrain.radiusM()));
            const auto downstream = terrain.hydrology().riverAt(ahead);
            // At bends, motion must chiefly follow the bank, not cross it.
            if (downstream.found && std::abs(flowing.halfWidthM-downstream.halfWidthM)<.03) {
                CHECK(std::abs(flowing.distanceM-downstream.distanceM) < .24);
            }
            CHECK(sample.underWater());
            CHECK(sample.riverDistanceM == 0.0);
            CHECK(sample.waterHeightM - sample.heightM < river.depthM + 1.0);
        } else if (river.distanceM > river.halfWidthM + 3.0 && river.distanceM < river.corridorM * 0.6) {
            ++onBank;
            Vec3d drift(7.,3.,2.);
            terrain.hydrology().riverAt(dir,&drift);
            CHECK(length(drift) == 0.);
            // The river's level reaches under the bank, and the bank stands clear of it.
            CHECK(sample.waterHeightM > kNoWaterM * 0.5);
            CHECK(sample.heightM > sample.waterHeightM || sample.waterHeightM <= 0.0);
        }
    }
    std::printf("    checked %d points in channels, %d on banks and %d by rivers planned through mountains\n", inChannel, onBank, inMountains);
    CHECK(inChannel >= 150);
    CHECK(onBank > 1000);
}

TEST(terrain_without_rivers_matches_where_nothing_was_levelled_or_cut) {
    TerrainParams params = makeEarthlikeParams(kRiverTestRadius, 42);
    params.rivers = false;
    const TerrainModel dry(params);
    const TerrainModel& wet = riverTestTerrain();
    CHECK(!dry.hydrology().isBuilt());
    TestRandom rng(91);
    int same = 0;
    int raised = 0;
    for (int i = 0; i < 6000; ++i) {
        const Vec3d dir = rng.direction();
        if (wet.hydrology().riverAt(dir).found) {
            continue;
        }
        const double fill = wet.hydrology().fillAt(dir);
        CHECK(fill >= 0.0);
        const auto basin = wet.hydrology().lakeAt(dir);
        const double expected = dry.heightAt(dir) + fill;
        const double margin = std::min(basin.insideM, (27.+expected-basin.levelM)*13.);
        if (basin.levelM > 0. && margin > -205. && margin < 260. && expected < basin.levelM+18.) {
            // A raised shore is the only additional source of relief.
            const auto sample = wet.sampleAt(dir);
            CHECK(sample.heightM >= expected - 1.e-6);
            CHECK(sample.heightM - expected < 55.);
            if (sample.underWater() && sample.waterHeightM > 0.) CHECK_NEAR(sample.waterHeightM,basin.levelM,1.e-6);
        } else if (fill > 0.0) {
            CHECK_NEAR(wet.heightAt(dir), dry.heightAt(dir) + fill, 1e-6); // a levelled basin: raised, never lowered
            ++raised;
        } else {
            CHECK_NEAR(wet.heightAt(dir), dry.heightAt(dir), 1e-9);
            ++same;
        }
    }
    std::printf("    %d points untouched, %d in levelled basins\n", same, raised);
    CHECK(same > 2000);
}

TEST(inland_lakes_exist_on_earthlike_and_alpine_with_flat_water_surfaces) {
    const TerrainModel& earth = riverTestTerrain();
    const Hydrology& earthWater = earth.hydrology();
    CHECK(earthWater.lakeBasinCount() > 10);
    CHECK(earthWater.lakeCellCount() > 20);

    // Sample lake cells directly and verify submerged bowls, flat water surface inside each cell,
    // dry land at surrounding non-lake elevations, and zero trees underwater.
    int verifiedEarthLakes = 0;
    double deepestEarthLake = 0.0;
    const int earthCells = earthWater.cellCount();
    for (int c = 0; c < earthCells && verifiedEarthLakes < 60; ++c) {
        const Vec3d dir = earthWater.cellCenter(c);
        const double lakeLevel = earthWater.lakeWaterAt(dir);
        if (lakeLevel <= kNoWaterM * 0.5) {
            continue;
        }
        if (earthWater.riverAt(dir).found) {
            continue;
        }
        const TerrainSample s = earth.sampleAt(dir);
        if (!s.underWater() || s.waterHeightM <= 2.0) {
            continue;
        }
        const double depth = s.waterHeightM - s.heightM;
        CHECK(depth > 0.0);
        CHECK(s.riverDistanceM == 0.0);
        CHECK(forestCoverAt(earth, dir, s, earth.slopeDegAt(dir)) == 0.0);
        // Nearby point 200 m away inside the same lake cell shares the exact flat water level.
        const Vec3d helper = std::fabs(dir.z) < 0.9 ? Vec3d(0.0, 0.0, 1.0) : Vec3d(1.0, 0.0, 0.0);
        const Vec3d east = normalized(cross(helper, dir));
        const Vec3d nearby = normalized(dir + east * (200.0 / earth.radiusM()));
        if (earthWater.cellIndex(nearby) == c && !earthWater.riverAt(nearby).found) {
            CHECK_NEAR(earthWater.lakeWaterAt(nearby), lakeLevel, 1e-6);
        }
        if (depth > deepestEarthLake) {
            deepestEarthLake = depth;
        }
        ++verifiedEarthLakes;
    }

    const TerrainModel alpine(makeAlpineParams(180000.0, 37));
    const Hydrology& alpineWater = alpine.hydrology();
    CHECK(alpineWater.lakeBasinCount() > 10);
    CHECK(alpineWater.lakeCellCount() > 20);
    int verifiedAlpineLakes = 0;
    for (int c = 0; c < alpineWater.cellCount() && verifiedAlpineLakes < 40; ++c) {
        const Vec3d dir = alpineWater.cellCenter(c);
        if (alpineWater.lakeWaterAt(dir) <= kNoWaterM * 0.5 || alpineWater.riverAt(dir).found) {
            continue;
        }
        const TerrainSample s = alpine.sampleAt(dir);
        if (s.underWater() && s.waterHeightM > 2.0) {
            CHECK(forestCoverAt(alpine, dir, s, alpine.slopeDegAt(dir)) == 0.0);
            ++verifiedAlpineLakes;
        }
    }

    std::printf("    earthlike: %d lake basins (%d cells, deepest %.1f m); alpine: %d lake basins (%d cells)\n",
                earthWater.lakeBasinCount(), earthWater.lakeCellCount(), deepestEarthLake,
                alpineWater.lakeBasinCount(), alpineWater.lakeCellCount());
    CHECK(verifiedEarthLakes >= 20);
    CHECK(deepestEarthLake > 5.0);
    CHECK(verifiedAlpineLakes >= 15);
}

TEST(vesper_shot6_and_filled_basins_have_no_vertical_shore_cliff) {
    // Regression test for Pass 4 Vesper Shot 6 (6_high_panorama): previously sampleAt() gated
    // height += Water.fillAt(unitDir) on land.landness > 0.0, so enclosed inland basins whose
    // fine coastline dipped slightly below shoreStart dropped vertically by ~805..830 m in 1 mm
    // into a sea-level pit. Verify Shot 6's entire foreground & valley stay continuous and smooth.
    const TerrainModel vesper(makeAlpineParams(210000.0, 79u));
    const double r = vesper.radiusM();
    const Vec3d cam = normalized(Vec3d(-0.71168975631843223, 0.18959587633193684, 0.67642523195792703));
    const Vec3d look = normalized(Vec3d(-0.25742425742748953, -0.96629847960550252, 0.0));
    const Vec3d right = normalized(cross(look, cam));

    double prevH = vesper.heightAt(cam);
    double maxRayStep10m = 0.0;
    for (int dist = 10; dist <= 2800; dist += 10) {
        const Vec3d dir = normalized(cam + look * (static_cast<double>(dist) / r));
        const double h = vesper.heightAt(dir);
        const double dh = std::fabs(h - prevH);
        if (dh > maxRayStep10m) {
            maxRayStep10m = dh;
        }
        // Across the former landness==0 contour (200..600 m), terrain stays smoothly on the ~785 m floor.
        if (dist >= 200 && dist <= 600) {
            CHECK(h > 770.0 && h < 810.0);
        }
        prevH = h;
    }

    double maxGridStep40m = 0.0;
    int steepOver50 = 0;
    for (int fwd = -200; fwd <= 2400; fwd += 40) {
        for (int side = -1400; side <= 1400; side += 40) {
            const Vec3d d = normalized(cam + look * (static_cast<double>(fwd) / r) + right * (static_cast<double>(side) / r));
            const Vec3d dF = normalized(cam + look * (static_cast<double>(fwd + 40) / r) + right * (static_cast<double>(side) / r));
            const Vec3d dS = normalized(cam + look * (static_cast<double>(fwd) / r) + right * (static_cast<double>(side + 40) / r));
            const double h0 = vesper.heightAt(d);
            const double jF = std::fabs(vesper.heightAt(dF) - h0);
            const double jS = std::fabs(vesper.heightAt(dS) - h0);
            const double j = jF > jS ? jF : jS;
            if (j > maxGridStep40m) {
                maxGridStep40m = j;
            }
            if (std::atan(j / 40.0) * (180.0 / kPi) > 50.0) {
                ++steepOver50;
            }
        }
    }

    // Also verify planet-wide across Vesper & Arden that no hydrology cell with fill>1m & landness==0
    // produces a step discontinuity when crossing out of it.
    const TerrainModel& arden = riverTestTerrain();
    const TerrainModel* worlds[2] = {&vesper, &arden};
    double maxBisectedJumpM = 0.0;
    for (const TerrainModel* world : worlds) {
        const Hydrology& hydro = world->hydrology();
        const double wr = world->radiusM();
        for (int c = 0; c < hydro.cellCount(); ++c) {
            const Vec3d center = hydro.cellCenter(c);
            if (hydro.fillAt(center) <= 1.0) {
                continue;
            }
            const TerrainSample sc = world->sampleAt(center);
            if (sc.landness > 0.0) {
                continue;
            }
            const Vec3d helper = std::fabs(center.z) < 0.9 ? Vec3d(0.0, 0.0, 1.0) : Vec3d(1.0, 0.0, 0.0);
            const Vec3d t1 = normalized(cross(helper, center));
            const Vec3d t2 = cross(center, t1);
            const Vec3d dirs[4] = {t1, t1 * -1.0, t2, t2 * -1.0};
            for (const Vec3d& tang : dirs) {
                Vec3d a = center;
                Vec3d b = normalized(center + tang * (400.0 / wr));
                for (int it = 0; it < 13; ++it) {
                    const Vec3d m = normalized(a + b);
                    const double ha = world->heightAt(a);
                    const double hm = world->heightAt(m);
                    const double hb = world->heightAt(b);
                    if (std::fabs(hm - ha) >= std::fabs(hb - hm)) {
                        b = m;
                    } else {
                        a = m;
                    }
                }
                const double bd = std::fabs(world->heightAt(b) - world->heightAt(a));
                if (bd > maxBisectedJumpM) {
                    maxBisectedJumpM = bd;
                }
            }
        }
    }

    std::printf("    Vesper Shot 6: max 10m ray step %.2f m, max 40m grid step %.2f m (>50d: %d); filled-basin bisected jump %.3f m\n",
                maxRayStep10m, maxGridStep40m, steepOver50, maxBisectedJumpM);
    CHECK(maxRayStep10m < 8.0);
    CHECK(maxGridStep40m < 35.0);
    CHECK(steepOver50 == 0);
    CHECK(maxBisectedJumpM < 0.5);
}

// A baked river comes in straight pieces. Its corners are cut when it is laid, a brook ends in the river and not beside it, and the water falls all the way.
TEST(a_baked_river_has_no_corners) {
    HydrologyParams p; p.radiusM = 640000.0; p.cellsPerFace = 512; p.naturalCellM = 327.0;
    const auto at = [&](double x, double y) { return normalized(Vec3d(p.radiusM, x, y)); };
    const auto reach = [&](const Vec3d& a, const Vec3d& b, float wa, float wb, float h) { RiverReach q{}; q.a[0] = static_cast<float>(a.x); q.a[1] = static_cast<float>(a.y); q.a[2] = static_cast<float>(a.z);
        q.b[0] = static_cast<float>(b.x); q.b[1] = static_cast<float>(b.y); q.b[2] = static_cast<float>(b.z); q.waterA = wa; q.waterB = wb; q.halfWidthA = q.halfWidthB = h; return q; };
    const Vec3d a = at(20000, 20000), n = at(20400, 20000), d = at(20400, 20400); // a right angle
    const std::vector<RiverReach> bed{reach(a, n, 50.f, 48.f, 12.f), reach(n, d, 48.f, 46.f, 12.f), reach(at(20700, 19700), n, 60.f, 48.f, 1.f)};
    Hydrology rounded, square; rounded.configure(p); rounded.restore(bed); p.squareCourse = true; square.configure(p); square.restore(bed);
    CHECK(square.riverAtBent(n, n).distanceM < 0.5);
    const double off = rounded.riverAtBent(n, n).distanceM; CHECK(off > 40.0 && off < 90.0);
    double last = 1e9, worst = 0.0;
    for (int k = 0; k <= 100; ++k) { const double x = k / 100.0; const Vec3d c = normalized(at(20200, 20000) * ((1 - x) * (1 - x)) + n * (2 * x * (1 - x)) + at(20400, 20200) * (x * x)); // the curve itself
        const RiverSample s = rounded.riverAtBent(c, c); CHECK(s.found); worst = std::max(worst, s.distanceM); CHECK(s.waterHeightM <= last + 0.05); last = s.waterHeightM; }
    CHECK(worst < 4.0);
    const Vec3d brook = at(20550, 19850); const RiverSample b = rounded.riverAtBent(brook, brook); CHECK(b.found && b.distanceM < 1.0 && b.halfWidthM < 2.0);
}

// On level land a river swings from side to side. However it swings, its water stays one body from the head to the mouth, the brook still ends in it, and it falls all the way.
TEST(a_river_in_loops_is_never_cut) {
    HydrologyParams p; p.radiusM = 640000.0; p.cellsPerFace = 512; p.naturalCellM = 327.0;
    const auto at = [&](double x, double y) { return normalized(Vec3d(p.radiusM, x, y)); };
    const auto reach = [&](const Vec3d& a, const Vec3d& b, float wa, float wb, float h) { RiverReach q{}; q.a[0] = static_cast<float>(a.x); q.a[1] = static_cast<float>(a.y); q.a[2] = static_cast<float>(a.z);
        q.b[0] = static_cast<float>(b.x); q.b[1] = static_cast<float>(b.y); q.b[2] = static_cast<float>(b.z); q.waterA = wa; q.waterB = wb; q.halfWidthA = q.halfWidthB = h; return q; };
    const int n = 14; const double step = 330.0; std::vector<RiverReach> bed; std::vector<double> bend{0};
    for (int k = 1; k <= n; ++k) { bend.push_back(bend.back() + (k % 3 == 0 ? 120.0 : -40.0)); }
    for (int k = 0; k < n; ++k) { bed.push_back(reach(at(20000 + k * step, 20000 + bend[static_cast<size_t>(k)]), at(20000 + (k + 1) * step, 20000 + bend[static_cast<size_t>(k + 1)]), 50.f - 0.2f * static_cast<float>(k), 49.8f - 0.2f * static_cast<float>(k), 12.f)); }
    bed.push_back(reach(at(20000 + 7 * step, 20000 + bend[7] + 400.0), at(20000 + 7 * step, 20000 + bend[7]), 60.f, 48.6f, 3.f)); // the brook
    Hydrology calm, swung; calm.configure(p); calm.restore(bed); p.loops = 1.0; swung.configure(p); swung.restore(bed);
    const int wide = 1200, high = 340; const double cell = 4.0; std::vector<char> wet(static_cast<size_t>(wide * high), 0); std::vector<float> top(wet.size(), 0.f); double most = 0.0; int count = 0;
    for (int j = 0; j < high; ++j) { for (int i = 0; i < wide; ++i) { const Vec3d d = at(19900 + i * cell, 19360 + j * cell); const RiverSample s = swung.riverAtBent(d, d);
        if (!s.found || s.distanceM > s.halfWidthM) { continue; } const size_t k = static_cast<size_t>(j * wide + i); wet[k] = 1; top[k] = static_cast<float>(s.waterHeightM); ++count;
        if (s.halfWidthM > 8.0) { const RiverSample c = calm.riverAtBent(d, d); if (c.found) { most = std::max(most, c.distanceM); } } } }
    size_t seed = 0; while (seed < wet.size() && !(wet[seed] && seed % static_cast<size_t>(wide) < 40)) { ++seed; }
    CHECK(seed < wet.size()); std::vector<size_t> open{seed}; wet[seed] = 2; int body = 1, last = 0; double jump = 0.0; bool brook = false;
    while (!open.empty()) { const size_t k = open.back(); open.pop_back(); const int i = static_cast<int>(k) % wide, j = static_cast<int>(k) / wide; last = std::max(last, i); brook = brook || (std::abs(i * cell - 100.0 - 7 * step) < 12.0 && j * cell - 640.0 > bend[7] + 100.0);
        for (const auto& [a, b] : {std::pair{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) { const int x = i + a, y = j + b; if (x < 0 || y < 0 || x >= wide || y >= high) { continue; } const size_t m = static_cast<size_t>(y * wide + x);
            if (wet[m] == 1) { wet[m] = 2; ++body; open.push_back(m); } } }
    // (Down the river: the mean height of the water in strips across it.)
    double before = 1e9; for (int i = 40; i + 25 < 100 / 4 + static_cast<int>(6.5 * step / cell); i += 25) { double sum = 0.0; int all = 0; for (int j = 0; j < high; ++j) { for (int x = i; x < i + 25; ++x) { const size_t k = static_cast<size_t>(j * wide + x); if (wet[k]) { sum += static_cast<double>(top[k]); ++all; } } }
        CHECK(all > 0); jump = std::max(jump, sum / std::max(all, 1) - before); before = sum / std::max(all, 1); }
    std::printf("    a river in loops: %d wet cells, %d of them one body to cell %d; it swings %.0f m out; the water rises %.3f m at most\n", count, body, last, most, jump);
    CHECK(body == count); CHECK(last * cell - 100.0 > n * step - 40.0); CHECK(brook); CHECK(most > 25.0); CHECK(jump < 0.02);
}

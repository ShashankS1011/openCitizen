#include "PlanetChunkMesh.h"
#include "PlanetCubeSphere.h"
#include "PlanetNoise.h"
#include "PlanetQuadtree.h"
#include "PlanetTerrain.h"
#include "TestHarness.h"

using namespace planet;

namespace {

const double kTestRadius = 50000.0;

TerrainModel makeTestTerrain() {
    return TerrainModel(makeEarthlikeParams(kTestRadius, 42));
}

LodParams makeTestLod(const TerrainModel& terrain, bool cull) {
    LodParams lod;
    lod.radiusM = terrain.radiusM();
    lod.minHeightM = 0.0; // sea level is the lowest visible surface
    lod.maxHeightM = terrain.maxHeightM();
    lod.minLevel = 1;
    lod.maxLevel = 12;
    lod.horizonCulling = cull;
    return lod;
}

bool nodeContains(const NodeId& node, const Vec3d& dir) {
    const FaceUv fuv = directionToFaceUv(dir);
    if (fuv.face != node.face) {
        return false;
    }
    const NodeBounds b = nodeBounds(node);
    const double eps = 1e-12; // rounding at patch borders
    return fuv.u >= b.u0 - eps && fuv.u <= b.u0 + b.size + eps && fuv.v >= b.v0 - eps &&
           fuv.v <= b.v0 + b.size + eps;
}

} // namespace

TEST(terrain_height_stays_within_its_declared_bounds) {
    const TerrainModel terrain = makeTestTerrain();
    TestRandom rng(21);
    for (int i = 0; i < 50000; ++i) {
        const double h = terrain.heightAt(rng.direction());
        CHECK(h >= terrain.minHeightM() && h <= terrain.maxHeightM());
    }
}

TEST(terrain_is_deterministic) {
    const TerrainModel a = makeTestTerrain();
    const TerrainModel b = makeTestTerrain();
    const TerrainModel other(makeEarthlikeParams(kTestRadius, 43));
    TestRandom rng(22);
    int differing = 0;
    for (int i = 0; i < 2000; ++i) {
        const Vec3d dir = rng.direction();
        CHECK(a.heightAt(dir) == b.heightAt(dir));
        differing += a.heightAt(dir) != other.heightAt(dir) ? 1 : 0;
    }
    CHECK(differing > 1900);
}

TEST(terrain_has_both_land_and_ocean) {
    const TerrainModel terrain = makeTestTerrain();
    TestRandom rng(23);
    int land = 0;
    double highest = 0.0;
    const int count = 50000;
    for (int i = 0; i < count; ++i) {
        const double h = terrain.heightAt(rng.direction());
        land += h > 0.0 ? 1 : 0;
        highest = h > highest ? h : highest;
    }
    const double landShare = static_cast<double>(land) / count;
    std::printf("    land share %.2f, highest sampled point %.0f m\n", landShare, highest);
    CHECK(landShare > 0.2 && landShare < 0.8);
    CHECK(highest > 600.0); // there are real mountains
}

TEST(terrain_detail_fades_out_smoothly_with_min_wavelength) {
    const TerrainModel terrain = makeTestTerrain();
    TestRandom rng(24);
    for (int i = 0; i < 3000; ++i) {
        const Vec3d dir = rng.direction();
        const double full = terrain.heightAt(dir);
        // Finer than every octave in the model: identical to full detail.
        CHECK(terrain.heightAt(dir, 0.01) == full);
        // Just past the finest octave: only that octave's amplitude can be missing.
        CHECK(std::fabs(terrain.heightAt(dir, 8.0) - full) < 2.0);
        // Very coarse: still bounded.
        const double coarse = terrain.heightAt(dir, 5000.0);
        CHECK(coarse >= terrain.minHeightM() && coarse <= terrain.maxHeightM());
    }
}

TEST(terrain_slope_and_climate_are_plausible) {
    const TerrainModel terrain = makeTestTerrain();
    TestRandom rng(25);
    double slopeSum = 0.0;
    int landCount = 0;
    for (int i = 0; i < 4000; ++i) {
        const Vec3d dir = rng.direction();
        if (terrain.heightAt(dir) <= 0.0) {
            continue;
        }
        const double slope = terrain.slopeDegAt(dir);
        CHECK(slope >= 0.0 && slope < 90.0);
        slopeSum += slope;
        ++landCount;
    }
    CHECK(landCount > 500);
    const double meanSlope = slopeSum / landCount;
    std::printf("    mean land slope %.1f degrees\n", meanSlope);
    CHECK(meanSlope > 1.0 && meanSlope < 35.0);

    const Climate equator = terrain.climateAt(Vec3d(1.0, 0.0, 0.0), 0.0);
    const Climate pole = terrain.climateAt(Vec3d(0.0, 0.0, 1.0), 0.0);
    const Climate peak = terrain.climateAt(Vec3d(1.0, 0.0, 0.0), 2000.0);
    CHECK(equator.temperatureC > pole.temperatureC + 25.0);
    CHECK_NEAR(equator.temperatureC - peak.temperatureC, 13.0, 1e-9);
    CHECK(equator.moisture >= 0.0 && equator.moisture <= 1.0);
}

TEST(quadtree_node_keys_round_trip) {
    TestRandom rng(31);
    for (int i = 0; i < 5000; ++i) {
        NodeId node;
        node.face = static_cast<uint8_t>(static_cast<int>(rng.unit() * 6.0) % 6);
        node.level = static_cast<uint8_t>(static_cast<int>(rng.unit() * 29.0) % 29);
        const double cells = static_cast<double>(1ull << node.level);
        node.x = static_cast<uint32_t>(rng.unit() * cells);
        node.y = static_cast<uint32_t>(rng.unit() * cells);
        CHECK(unpackNodeId(packNodeId(node)) == node);
    }
}

TEST(quadtree_node_containing_matches_its_bounds) {
    TestRandom rng(32);
    for (int i = 0; i < 5000; ++i) {
        const Vec3d dir = rng.direction();
        const int level = static_cast<int>(rng.unit() * 16.0);
        const NodeId node = nodeContaining(dir, level);
        CHECK(node.level == level);
        CHECK(nodeContains(node, dir));
    }
}

TEST(quadtree_leaves_cover_every_face_exactly_once) {
    const TerrainModel terrain = makeTestTerrain();
    const LodParams lod = makeTestLod(terrain, false);
    TestRandom rng(33);
    std::vector<NodeId> leaves;
    for (int i = 0; i < 12; ++i) {
        const Vec3d dir = rng.direction();
        const double altitude = i < 6 ? 2.0 : rng.range(100.0, 200000.0);
        selectLeaves(dir * (kTestRadius + altitude), 0.0, lod, leaves);

        double area[kFaceCount] = {0.0, 0.0, 0.0, 0.0, 0.0, 0.0};
        for (const NodeId& leaf : leaves) {
            CHECK(leaf.level >= lod.minLevel && leaf.level <= lod.maxLevel);
            area[leaf.face] += 1.0 / static_cast<double>(1ull << (2 * leaf.level));
        }
        for (int face = 0; face < kFaceCount; ++face) {
            CHECK_NEAR(area[face], 1.0, 1e-12);
        }
    }
}

TEST(quadtree_draws_a_coast_finer_from_afar_and_nothing_else) {
    // A coast that runs straight across one face, on a map of 1024 cells.
    CoastMarks coast;
    for (int l = 0; l < 11; ++l) { coast.levels.push_back(std::vector<uint64_t>(((size_t{6} << (2 * l)) + 63) / 64, 0)); }
    for (uint32_t x = 0; x < 1024; ++x) { for (int l = 0; l < 11; ++l) { coast.set(0, l, (x << l) >> 10, (300u << l) >> 10); } }
    LodParams lod; lod.radiusM = 640000.0; lod.minLevel = 4; lod.maxLevel = 16; lod.splitDistanceFactor = 1.3; lod.horizonCulling = false;
    const Vec3d eye = faceUvToDirection(0, 0.1, -0.4) * (lod.radiusM + 40000.0);
    std::vector<NodeId> plain, fine;
    selectLeaves(eye, 0.0, lod, plain);
    lod.coast = &coast;
    selectLeaves(eye, 0.0, lod, fine);
    CHECK(fine.size() > plain.size() && fine.size() < 3 * plain.size());
    double area = 0.0;
    for (const NodeId& n : fine) {
        area += std::pow(4.0, -static_cast<double>(n.level));
        bool was = false, inside = false;
        for (const NodeId& p : plain) {
            was = was || p == n;
            inside = inside || (n.level >= p.level && n.face == p.face && (n.x >> (n.level - p.level)) == p.x && (n.y >> (n.level - p.level)) == p.y);
        }
        CHECK(was || inside);                                // finer than before or the same, never coarser
        if (!was) {                                          // and finer only beside the coast, down to the size that was asked for
            NodeId up = n; --up.level; up.x >>= 1; up.y >>= 1;
            CHECK(coast.has(up));
            CHECK(nodeEdgeLengthM(up, lod.radiusM) > lod.coastFinestM);
        }
    }
    CHECK(std::fabs(area - 6.0) < 1.0e-9);                   // the whole world, once
}

// A city's ground, level to its quay, 6 m down every 16 m to a sea floor 20 m deep; along the quay the drawn tiles must meet the water in a line.
TEST(quays_of_a_city_are_a_line_and_not_teeth_from_3_and_12_km) {
    TerrainParams p = makeEarthlikeParams(1000000.0, 42);
    TerrainModel t(p);
    Vec3d at = normalized(Vec3d(0.86, 0.05, -0.5));
    for (int i = 0; i < 4000 && std::fabs(t.heightAt(at) - 1.0) > 3.0; ++i) { const double z = 1 - 2 * (i + .5) / 4000, s = std::sqrt(1 - z * z); at = Vec3d(s * std::cos(i * 2.399963), s * std::sin(i * 2.399963), z); }
    TerrainModel::SiteTerraceField f;
    f.gridW = f.gridH = 257; f.gridResM = 16.0; f.originEastM = f.originNorthM = -2048.0; f.innerRadiusM = 4000.0; f.blendM = 600.0;
    const double shift = t.heightAt(at), lean = 0.35; // (a quay that runs neither along the tiles nor across them)
    for (int j = 0; j < 257; ++j) { for (int i = 0; i < 257; ++i) { const double out = (i * 16.0 - 2048.0) * std::cos(lean) + (j * 16.0 - 2048.0) * std::sin(lean); f.heightsM.push_back(static_cast<float>(std::max(-20.0, out < 0 ? 3.0 : 3.0 - 0.38 * out) - shift)); } }
    f.weights.assign(f.heightsM.size(), 255);
    const TerrainModel::Site site = t.addTerracedCitySite(at, normalized(cross(at, cross(Vec3d(0, 0, 1), at))), f);
    CHECK(!t.steepShores().nodes.empty() && t.steepShores().nodes.size() < 400);
    for (const double up : {3000.0, 12000.0}) {
        double spread[2] = {}; size_t tiles[2] = {};
        for (int now = 0; now < 2; ++now) {
            LodParams lod; lod.radiusM = p.radiusM; lod.minLevel = 4; lod.maxLevel = 16; lod.splitDistanceFactor = 1.3; lod.quays = now ? &t.steepShores() : nullptr;
            std::vector<NodeId> leaves; selectLeaves(at * (p.radiusM + up), 0.0, lod, leaves); tiles[now] = leaves.size();
            std::vector<ChunkMesh> mesh(leaves.size()); double sum = 0, square = 0; int seen = 0;
            for (double along = -1200.0; along <= 1200.0; along += 7.0) {
                for (double out = -90.0; out < 90.0; out += 1.0) { // (from the land outward: where the drawn ground goes under)
                    const double e = out * std::cos(lean) - along * std::sin(lean), n = out * std::sin(lean) + along * std::cos(lean);
                    const Vec3d d = normalized(site.dir * (p.radiusM + site.heightM) + site.east * e + site.north * n);
                    size_t k = 0; while (!nodeContains(leaves[k], d)) { ++k; }
                    if (mesh[k].positions.empty()) { ChunkMeshParams q; q.heightsOnly = true; q.skirts = false; q.resolution = landscapeResolution(t, leaves[k]); buildChunkMesh(t, leaves[k], q, mesh[k]); }
                    const NodeBounds b = nodeBounds(leaves[k]); const FaceUv uv = directionToFaceUv(d); const int res = landscapeResolution(t, leaves[k]), side = res + 1;
                    const double u = clampd((uv.u - b.u0) / b.size, 0, .99999) * res, v = clampd((uv.v - b.v0) / b.size, 0, .99999) * res; const int i = static_cast<int>(u), j = static_cast<int>(v); const double a = u - i, c = v - j;
                    const auto high = [&](int g, int h) { return static_cast<double>(mesh[k].heights[static_cast<size_t>((j + h) * side + i + g)]); };
                    const double h = a + c < 1 ? high(0, 0) + a * (high(1, 0) - high(0, 0)) + c * (high(0, 1) - high(0, 0)) : high(1, 1) + (1 - a) * (high(0, 1) - high(1, 1)) + (1 - c) * (high(1, 0) - high(1, 1));
                    if (h < 0.0) { sum += out; square += out * out; ++seen; break; }
                }
            }
            CHECK(seen > 300); spread[now] = std::sqrt(std::max(0.0, square / seen - sum / seen * (sum / seen)));
        }
        std::printf("    quay from %2.0f km: its waterline strays by %.1f m with %zu tiles, %.1f m with %zu\n", up / 1000, spread[0], tiles[0], spread[1], tiles[1]);
        CHECK(spread[1] < spread[0] / 3.0);         // today, without the quays named: 5 m from 3 km, 17 m from 12 km
        CHECK(spread[1] < (up < 5000 ? 2.5 : 4.5)); // a line, to a picture point or two
        CHECK(tiles[1] < tiles[0] + 200);
    }
}

TEST(quadtree_puts_full_detail_under_a_camera_on_the_ground) {
    const TerrainModel terrain = makeTestTerrain();
    const LodParams lod = makeTestLod(terrain, true);
    TestRandom rng(34);
    std::vector<NodeId> leaves;
    for (int i = 0; i < 20; ++i) {
        const Vec3d dir = rng.direction();
        // Standing 2 m above the terrain, wherever that is, including on mountains.
        const double ground = terrain.heightAt(dir);
        const double standing = (ground > 0.0 ? ground : 0.0) + 2.0;
        selectLeaves(dir * (kTestRadius + standing), standing - 2.0, lod, leaves);

        int under = 0;
        for (const NodeId& leaf : leaves) {
            if (nodeContains(leaf, dir)) {
                CHECK(leaf.level == lod.maxLevel);
                ++under;
            }
        }
        CHECK(under >= 1);
        CHECK(leaves.size() > 20 && leaves.size() < 1500);
        if (i == 0) {
            std::printf("    %zu leaves standing on the ground\n", leaves.size());
        }
    }
}

TEST(quadtree_far_camera_uses_few_coarse_leaves) {
    const TerrainModel terrain = makeTestTerrain();
    const LodParams lod = makeTestLod(terrain, true);
    std::vector<NodeId> leaves;
    selectLeaves(Vec3d(kTestRadius * 30.0, 0.0, 0.0), 0.0, lod, leaves);
    CHECK(!leaves.empty() && leaves.size() <= 24);
    for (const NodeId& leaf : leaves) {
        CHECK(leaf.level == lod.minLevel);
    }
}

TEST(quadtree_horizon_culling_only_removes_hidden_leaves) {
    const TerrainModel terrain = makeTestTerrain();
    const LodParams culled = makeTestLod(terrain, true);
    const LodParams full = makeTestLod(terrain, false);
    TestRandom rng(35);
    std::vector<NodeId> withCull;
    std::vector<NodeId> without;
    for (int i = 0; i < 10; ++i) {
        const Vec3d dir = rng.direction();
        const double altitude = rng.range(2.0, 30000.0);
        const Vec3d camera = dir * (kTestRadius + altitude);
        selectLeaves(camera, 0.0, culled, withCull);
        selectLeaves(camera, 0.0, full, without);
        CHECK(withCull.size() < without.size());

        // Anything culling dropped must be geometrically hidden: its centre, raised to the
        // highest possible terrain, lies below the sea-level horizon as seen from the camera.
        const double horizon = std::acos(kTestRadius / (kTestRadius + altitude)) +
                               std::acos(kTestRadius / (kTestRadius + terrain.maxHeightM()));
        for (const NodeId& leaf : without) {
            bool kept = false;
            for (const NodeId& other : withCull) {
                if (other == leaf) {
                    kept = true;
                    break;
                }
            }
            if (!kept) {
                const double angle = std::acos(clampd(dot(dir, nodeCenterDirection(leaf)), -1.0, 1.0));
                CHECK(angle > horizon);
            }
        }
    }
}


TEST(moon_terrain_is_cratered_dry_and_above_the_datum) {
    const planet::TerrainModel moon(planet::makeMoonParams(174000.0, 7));
    double lowest = 1.0e9;
    double highest = -1.0e9;
    int wet = 0;
    uint64_t dice = 99;
    for (int i = 0; i < 6000; ++i) {
        dice = planet::mix64(dice);
        const double z = planet::hashToUnit(dice) * 2.0 - 1.0;
        dice = planet::mix64(dice);
        const double a = planet::hashToUnit(dice) * 6.283185307179586;
        const double s = std::sqrt(1.0 - z * z);
        const planet::Vec3d dir{s * std::cos(a), s * std::sin(a), z};
        const planet::TerrainSample sample = moon.sampleAt(dir);
        lowest = sample.heightM < lowest ? sample.heightM : lowest;
        highest = sample.heightM > highest ? sample.heightM : highest;
        wet += sample.underWater() ? 1 : 0;
        // The same point asked twice is the same ground.
        CHECK(moon.heightAt(dir) == sample.heightM);
    }
    CHECK(wet == 0);
    CHECK(lowest > 0.0);
    // Craters and their rims: well over a kilometre between the lowest ground and the highest.
    CHECK(highest - lowest > 1200.0);
    CHECK(highest < 12000.0);
}

TEST(cinder_terrain_is_dry_above_the_datum_and_rougher_than_the_moon) {
    const planet::TerrainModel cinder(planet::makeCinderParams(257400.0, 11));
    const planet::TerrainModel moon(planet::makeMoonParams(257400.0, 11));
    CHECK(!cinder.params().living);
    double lowest = 1.0e9;
    double highest = -1.0e9;
    double lowestMoon = 1.0e9;
    double highestMoon = -1.0e9;
    int dry = 0;
    for (int index = 0; index < 4000; ++index) {
        // (Points spread evenly over the ball.)
        const double z = 1.0 - 2.0 * (index + 0.5) / 4000.0;
        const double r = std::sqrt(1.0 - z * z);
        const double a = index * 2.399963229728653;
        const planet::Vec3d dir{r * std::cos(a), r * std::sin(a), z};
        const planet::TerrainSample sample = cinder.sampleAt(dir);
        dry += sample.heightM > 0.0 && !sample.underWater() ? 1 : 0;
        lowest = sample.heightM < lowest ? sample.heightM : lowest;
        highest = sample.heightM > highest ? sample.heightM : highest;
        const double other = moon.heightAt(dir);
        lowestMoon = other < lowestMoon ? other : lowestMoon;
        highestMoon = other > highestMoon ? other : highestMoon;
    }
    CHECK(dry == 4000);
    CHECK(lowest > 400.0);
    // Ranges, not only crater rims: its peaks stand further above its low ground than the moon's do.
    CHECK(highest - lowest > highestMoon - lowestMoon);
    CHECK(highest - lowest > 2500.0);
}

TEST(a_crater_has_a_bowl_and_a_rim) {
    // Walk outward from the lowest of many samples: the ground rises to a rim and falls away beyond it.
    const planet::TerrainModel moon(planet::makeMoonParams(174000.0, 7));
    const planet::TerrainModel smooth([] {
        planet::TerrainParams p = planet::makeMoonParams(174000.0, 7);
        p.craterDensity = 0.0;
        return p;
    }());
    int dug = 0;
    int raised = 0;
    uint64_t dice = 5;
    for (int i = 0; i < 4000; ++i) {
        dice = planet::mix64(dice);
        const double z = planet::hashToUnit(dice) * 2.0 - 1.0;
        dice = planet::mix64(dice);
        const double a = planet::hashToUnit(dice) * 6.283185307179586;
        const double s = std::sqrt(1.0 - z * z);
        const planet::Vec3d dir{s * std::cos(a), s * std::sin(a), z};
        const double change = moon.heightAt(dir) - smooth.heightAt(dir);
        dug += change < -40.0 ? 1 : 0;
        raised += change > 15.0 ? 1 : 0;
    }
    // A good share of the ground lies inside some crater, and some of it on a rim.
    CHECK(dug > 600);
    CHECK(raised > 150);
}

TEST(all_planet_archetypes_stay_within_bounds_and_match_character) {
    const double desertR = 380000.0;
    const TerrainModel desert(makeDesertParams(desertR, 31));
    CHECK(desert.params().terrainKind == EPlanetTerrainKind::Desert);
    CHECK(desert.params().living);

    const double alpineR = 210000.0;
    const TerrainModel alpine(makeAlpineParams(alpineR, 37));
    CHECK(alpine.params().terrainKind == EPlanetTerrainKind::Alpine);
    CHECK(alpine.params().living);

    const double oceanR = 510000.0;
    const TerrainModel ocean(makeOceanParams(oceanR, 47));
    CHECK(ocean.params().terrainKind == EPlanetTerrainKind::Ocean);
    CHECK(ocean.params().living);

    const double iceR = 150000.0;
    const TerrainModel iceMoon(makeIceMoonParams(iceR, 23));
    CHECK(iceMoon.params().terrainKind == EPlanetTerrainKind::IceMoon);
    CHECK(!iceMoon.params().living);

    const double toxicR = 280000.0;
    const TerrainModel toxic(makeToxicParams(toxicR, 59));
    CHECK(toxic.params().terrainKind == EPlanetTerrainKind::Toxic);

    TestRandom rng(88);
    int desertWet = 0;
    double desertLo = 1e9, desertHi = -1e9;
    int alpineSnowy = 0;
    double alpineHi = -1e9;
    int oceanLand = 0;
    double oceanHi = -1e9;
    int iceWet = 0;
    double iceLo = 1e9, iceHi = -1e9;
    double toxicLo = 1e9, toxicHi = -1e9;

    const int samples = 4000;
    for (int i = 0; i < samples; ++i) {
        const Vec3d dir = rng.direction();

        const TerrainSample ds = desert.sampleAt(dir);
        CHECK(ds.heightM >= desert.minHeightM() && ds.heightM <= desert.maxHeightM());
        desertWet += ds.underWater() ? 1 : 0;
        desertLo = ds.heightM < desertLo ? ds.heightM : desertLo;
        desertHi = ds.heightM > desertHi ? ds.heightM : desertHi;

        const TerrainSample as = alpine.sampleAt(dir);
        CHECK(as.heightM >= alpine.minHeightM() && as.heightM <= alpine.maxHeightM());
        alpineHi = as.heightM > alpineHi ? as.heightM : alpineHi;
        if (as.heightM > 0.0 && alpine.climateAt(dir, as.heightM).temperatureC < -2.0) {
            ++alpineSnowy;
        }

        const TerrainSample os = ocean.sampleAt(dir);
        CHECK(os.heightM >= ocean.minHeightM() && os.heightM <= ocean.maxHeightM());
        oceanLand += os.heightM > 0.0 ? 1 : 0;
        oceanHi = os.heightM > oceanHi ? os.heightM : oceanHi;

        const TerrainSample is = iceMoon.sampleAt(dir);
        CHECK(is.heightM >= iceMoon.minHeightM() && is.heightM <= iceMoon.maxHeightM());
        iceWet += is.underWater() ? 1 : 0;
        iceLo = is.heightM < iceLo ? is.heightM : iceLo;
        iceHi = is.heightM > iceHi ? is.heightM : iceHi;

        const TerrainSample ts = toxic.sampleAt(dir);
        CHECK(ts.heightM >= toxic.minHeightM() && ts.heightM <= toxic.maxHeightM());
        toxicLo = ts.heightM < toxicLo ? ts.heightM : toxicLo;
        toxicHi = ts.heightM > toxicHi ? ts.heightM : toxicHi;
    }

    std::printf("    desert [%.0f..%.0f m], alpine peak %.0f m, ocean land %.2f (peak %.0f m), ice [%.0f..%.0f m], toxic [%.0f..%.0f m]\n",
                desertLo, desertHi, alpineHi, static_cast<double>(oceanLand) / samples, oceanHi, iceLo, iceHi, toxicLo, toxicHi);
    CHECK(desertWet == 0);
    CHECK(desertHi - desertLo > 800.0);
    CHECK(desert.climateAt(Vec3d(1.0, 0.0, 0.0), 100.0).temperatureC > 35.0);
    CHECK(alpineHi > 1500.0);
    CHECK(alpineSnowy > 400);
    CHECK(oceanLand > samples * 0.02 && oceanLand < samples * 0.48);
    CHECK(oceanHi > 400.0);
    CHECK(iceWet == 0);
    CHECK(iceLo > 1000.0);
    CHECK(iceHi - iceLo > 700.0);
    CHECK(toxicHi - toxicLo > 800.0);
}

TEST(nodes_within_range_crosses_cube_edges_and_corners) {
    const double radius = 100000.0;
    const int level = 6;
    const double edgeM = nodeEdgeLengthM(NodeId{0, static_cast<uint8_t>(level), 0, 0}, radius);

    // Standing right on the edge between +X (face 0) and +Y (face 2).
    const Vec3d onEdge = normalized(Vec3d(1.0, 1.0, 0.15));
    std::vector<NodeId> edgeNodes;
    nodesWithinRange(onEdge, radius, level, edgeM * 2.5, edgeNodes);
    bool hasFace0 = false;
    bool hasFace2 = false;
    for (size_t i = 0; i < edgeNodes.size(); ++i) {
        hasFace0 = hasFace0 || edgeNodes[i].face == 0;
        hasFace2 = hasFace2 || edgeNodes[i].face == 2;
        for (size_t j = i + 1; j < edgeNodes.size(); ++j) {
            CHECK(packNodeId(edgeNodes[i]) != packNodeId(edgeNodes[j]));
        }
    }
    CHECK(hasFace0 && hasFace2);

    // Standing right on the 3-face corner between +X (0), +Y (2), +Z (4).
    const Vec3d onCorner = normalized(Vec3d(1.0, 1.0, 1.0));
    std::vector<NodeId> cornerNodes;
    nodesWithinRange(onCorner, radius, level, edgeM * 2.5, cornerNodes);
    bool seenFaces[6] = {false, false, false, false, false, false};
    for (size_t i = 0; i < cornerNodes.size(); ++i) {
        seenFaces[cornerNodes[i].face] = true;
        for (size_t j = i + 1; j < cornerNodes.size(); ++j) {
            CHECK(packNodeId(cornerNodes[i]) != packNodeId(cornerNodes[j]));
        }
    }
    CHECK(seenFaces[0] && seenFaces[2] && seenFaces[4]);
}

TEST(all_eight_archetypes_stay_within_bounds_and_have_strong_landform_diversity) {
    struct Case {
        const char* name;
        TerrainParams params;
        double minReliefM;
        double minSteepDeg;
    };
    const Case cases[] = {
        {"Earthlike", makeEarthlikeParams(200000.0, 42), 2000.0, 32.0},
        {"Moon", makeMoonParams(174000.0, 7), 1500.0, 22.0},
        {"Volcanic", makeCinderParams(250000.0, 11), 3000.0, 35.0},
        {"IceMoon", makeIceMoonParams(150000.0, 23), 1200.0, 28.0},
        {"Desert", makeDesertParams(380000.0, 31), 2200.0, 30.0},
        {"Alpine", makeAlpineParams(210000.0, 37), 2800.0, 38.0},
        {"Ocean", makeOceanParams(510000.0, 47), 1800.0, 28.0},
        {"Toxic", makeToxicParams(280000.0, 59), 1800.0, 30.0},
    };
    TestRandom rng(202);
    for (const Case& c : cases) {
        const TerrainModel model(c.params);
        double lo = 1.0e9;
        double hi = -1.0e9;
        double maxSlope = 0.0;
        int gentleCount = 0;
        int steepCount = 0;
        int landCount = 0;
        for (int i = 0; i < 4000; ++i) {
            const Vec3d dir = rng.direction();
            const TerrainSample s = model.sampleAt(dir);
            CHECK(s.heightM >= model.minHeightM() && s.heightM <= model.maxHeightM());
            const double coarse = model.heightAt(dir, 3000.0);
            CHECK(coarse >= model.minHeightM() && coarse <= model.maxHeightM());
            if (s.heightM < lo) {
                lo = s.heightM;
            }
            if (s.heightM > hi) {
                hi = s.heightM;
            }
            if (!s.underWater()) {
                ++landCount;
                const double slope = model.slopeDegAt(dir, 12.0);
                if (slope > maxSlope) {
                    maxSlope = slope;
                }
                if (slope < 8.0) {
                    ++gentleCount;
                }
                if (slope > 22.0) {
                    ++steepCount;
                }
            }
        }
        std::printf("    %-9s relief %.0f m [%.0f..%.0f], maxSlope %.1f deg, gentle %d, steep(>22d) %d (land %d)\n",
                    c.name, hi - lo, lo, hi, maxSlope, gentleCount, steepCount, landCount);
        CHECK(hi - lo >= c.minReliefM);
        CHECK(maxSlope >= c.minSteepDeg);
        CHECK(gentleCount > 15);
        CHECK(steepCount > 15);
    }
}

TEST(crater_and_caldera_worlds_have_no_lattice_wall_discontinuities) {
    // Sample multiple great circles across Pale (Moon 170 km), Hale (IceMoon 147 km), and Cinder
    // (Volcanic 250 km) with 10 m steps and bisect any steep jump down to 0.05 m to guarantee
    // craterField() and calderaField() never produce discontinuous lattice cliff walls.
    struct Case {
        const char* name;
        TerrainParams params;
    };
    const Case cases[] = {
        {"Pale", makeMoonParams(170000.0, 7)},
        {"Hale", makeIceMoonParams(147000.0, 23)},
        {"Cinder", makeCinderParams(250000.0, 11)},
    };
    for (const Case& c : cases) {
        const TerrainModel model(c.params);
        const double stepM = 10.0;
        const double stepAng = stepM / c.params.radiusM;
        double maxStepJumpM = 0.0;
        double maxBisectedJumpM = 0.0;
        // 3 oblique great circles crossing X, Y, Z integer lattice planes repeatedly.
        const Vec3d axes[3] = {
            normalized(Vec3d(0.23, 0.71, 0.66)),
            normalized(Vec3d(-0.61, 0.37, 0.70)),
            normalized(Vec3d(0.79, -0.52, 0.32)),
        };
        for (int ci = 0; ci < 3; ++ci) {
            const Vec3d normal = axes[ci];
            const Vec3d ref = std::fabs(normal.z) < 0.9 ? Vec3d(0.0, 0.0, 1.0) : Vec3d(1.0, 0.0, 0.0);
            const Vec3d u = normalized(cross(ref, normal));
            const Vec3d v = cross(normal, u);
            const int steps = 12000;
            Vec3d prevDir = u;
            double prevH = model.heightAt(prevDir);
            for (int s = 1; s <= steps; ++s) {
                const double ang = static_cast<double>(s) * stepAng;
                const Vec3d dir = normalized(u * std::cos(ang) + v * std::sin(ang));
                const double h = model.heightAt(dir);
                const double jump = std::fabs(h - prevH);
                if (jump > maxStepJumpM) {
                    maxStepJumpM = jump;
                }
                if (jump > 25.0) {
                    // Bisect down to ~0.04 m to distinguish a smooth steep cliff from a step discontinuity.
                    Vec3d a = prevDir;
                    Vec3d b = dir;
                    double ha = prevH;
                    double hb = h;
                    for (int bi = 0; bi < 8; ++bi) {
                        const Vec3d mid = normalized(a + b);
                        const double hm = model.heightAt(mid);
                        if (std::fabs(hm - ha) >= std::fabs(hb - hm)) {
                            b = mid;
                            hb = hm;
                        } else {
                            a = mid;
                            ha = hm;
                        }
                    }
                    const double tinyJump = std::fabs(hb - ha);
                    if (tinyJump > maxBisectedJumpM) {
                        maxBisectedJumpM = tinyJump;
                    }
                }
                prevDir = dir;
                prevH = h;
            }
        }
        std::printf("    %-7s max 10 m step: %.2f m, max 0.04 m bisected step: %.3f m\n",
                    c.name, maxStepJumpM, maxBisectedJumpM);
        CHECK(maxStepJumpM < 80.0);
        CHECK(maxBisectedJumpM < 2.0);
    }
}

TEST(vesper_shot1_has_no_gully_sawtooth_wall) {
    // Regression test for Vesper Shot 1 (1_snowy_alpine_peaks): previously gulliesAt() did not
    // gate amplitude by broad slope, so across gentle (<4 deg) ridge-crest zero-gradient contours
    // gullyNoise's wave->0 reversal raised a 75 m tall, 60 m wide 67-deg sawtooth rock wall across
    // the midground valley. Verify both the Pass 3 Shot 1 ray and the pinned Shot 1 ray stay smooth.
    const TerrainModel vesper(makeAlpineParams(210000.0, 79));
    const double r = vesper.radiusM();
    struct RayCase {
        const char* name;
        Vec3d cam;
        Vec3d look;
    };
    const RayCase rays[] = {
        {
            "pass3_shot1",
            normalized(Vec3d(-0.457119, 0.709159, 0.536782)),
            normalized(Vec3d(0.799976, 0.064075, 0.596601)),
        },
        {
            "pinned_shot1",
            normalized(Vec3d(-0.60670919280980984, 0.78980057490636491, -0.090105533890237316)),
            normalized(Vec3d(0.054891140655008254, -0.071456069827809623, -0.99593222297622019)),
        },
    };
    for (const RayCase& ray : rays) {
        double prevH = vesper.heightAt(ray.cam);
        double maxStep5m = 0.0;
        double maxMidgroundSlope = 0.0;
        for (int dist = 5; dist <= 1500; dist += 5) {
            const Vec3d dir = normalized(ray.cam + ray.look * (static_cast<double>(dist) / r));
            const double h = vesper.heightAt(dir);
            const double dh = std::fabs(h - prevH);
            if (dh > maxStep5m) {
                maxStep5m = dh;
            }
            const double sl = vesper.slopeDegAt(dir, 4.0);
            if (sl > maxMidgroundSlope) {
                maxMidgroundSlope = sl;
            }
            prevH = h;
        }
        std::printf("    Vesper %-12s (0..1500m): max 5m step %.2f m, max slope %.1f deg\n",
                    ray.name, maxStep5m, maxMidgroundSlope);
        CHECK(maxStep5m < 3.5);
        CHECK(maxMidgroundSlope < 32.0);
    }
}

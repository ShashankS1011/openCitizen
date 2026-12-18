#include "PlanetForest.h"
#include "TestHarness.h"

#include <algorithm>

using namespace planet;

namespace {

bool sameTree(const ScatterInstance& a, const ScatterInstance& b) {
    return a.position.x == b.position.x && a.position.y == b.position.y && a.position.z == b.position.z &&
           a.up.x == b.up.x && a.up.y == b.up.y && a.up.z == b.up.z && a.yawRad == b.yawRad &&
           a.scale == b.scale && a.variant == b.variant;
}

bool sameGround(const ScatterGround& a, const ScatterGround& b) {
    const auto& x = a.sample;
    const auto& y = b.sample;
    return a.slopeDeg == b.slopeDeg && x.heightM == y.heightM && x.landness == y.landness &&
           x.mountain == y.mountain && x.waterHeightM == y.waterHeightM && x.riverDistanceM == y.riverDistanceM &&
           x.flowMask == y.flowMask && x.talusMask == y.talusMask && x.wearMask == y.wearMask &&
           x.strataMask == y.strataMask && x.stampWeight == y.stampWeight;
}

struct Census {
    size_t total = 0;
    size_t slopes = 0;
    size_t strongerThanFlat = 0;
};

void compareNode(const TerrainModel& terrain, const NodeId& node, const ScatterLayer& layer, Census& seen) {
    // The renderer can append several child nodes into one cell. Neither API may
    // overwrite a prefix or lose correspondence between a root and its ground.
    std::vector<ScatterInstance> exact(1), fast(1);
    std::vector<ScatterGround> exactGround(1), fastGround(1);
    exact.front().variant = fast.front().variant = 0x12345678u;
    exactGround.front().slopeDeg = fastGround.front().slopeDeg = 120.;
    scatterNode(terrain, node, layer, exact, &exactGround);
    scatterForestNode(terrain, node, layer, fast, &fastGround);
    CHECK(exact.size() == fast.size());
    CHECK(fast.size() == fastGround.size());
    CHECK(exact.size() == exactGround.size());
    if (exact.size() != fast.size() || fast.size() != fastGround.size() || exact.size() != exactGround.size()) return;
    CHECK(fast.front().variant == 0x12345678u);
    CHECK(fastGround.front().slopeDeg == 120.);
    for (size_t i = 1; i < exact.size(); ++i) {
        CHECK(sameTree(exact[i], fast[i]));
        CHECK(sameGround(exactGround[i], fastGround[i]));
        ++seen.total;
        if (layer.forest && exactGround[i].slopeDeg > 5.) {
            ++seen.slopes;
            const auto dir = normalized(exact[i].position);
            const auto& g = exactGround[i];
            if (forestCoverAt(terrain, dir, g.sample, g.slopeDeg) > forestCoverAt(terrain, dir, g.sample, 0.) + .02) {
                ++seen.strongerThanFlat;
            }
        }
    }
}

} // namespace

TEST(forest_cells_preserve_full_density_and_ground) {
    TestRandom random(847133);
    for (auto params : {makeEarthlikeParams(640000., 42), makeAlpineParams(210000., 79),
                        makeEarthlikeParams(55000., 987)}) {
        params.rivers = false;
        TerrainModel terrain(params);
        const int level = levelForEdgeLength(params.radiusM, 200.);
        auto layer = forestLayer();
        layer.spacingM = 13.8;
        layer.variantCount = 4096;
        Census seen;
        int sampled = 0;
        // Mix dense stands with steep, wet and open terrain. Force several
        // strongly positive hillside bonuses to exercise the slope envelope.
        for (int trial = 0; trial < 3000 && sampled < 22; ++trial) {
            const auto dir = random.direction();
            const auto at = terrain.sampleAt(dir);
            const double slope = terrain.slopeDegAt(dir);
            const double cover = forestCoverAt(terrain, dir, at, slope);
            if (sampled >= 6 && cover < .04) continue;
            if (sampled >= 18 && seen.strongerThanFlat == 0 &&
                cover <= forestCoverAt(terrain, dir, at, 0.) + .02) continue;
            layer.densityScale = sampled % 5 == 1 ? .48 : sampled % 5 == 2 ? 1.55 : 1.;
            compareNode(terrain, nodeContaining(dir, level), layer, seen);
            ++sampled;
        }
        CHECK(seen.total > 100);
        CHECK(seen.slopes > 0);
        CHECK(seen.strongerThanFlat > 0);
        std::printf("    R=%.0f m, %zu exact trees, %zu on slopes, %zu aided by foothill cover\n",
                    params.radiusM, seen.total, seen.slopes, seen.strongerThanFlat);
    }
}

TEST(forest_optional_ground_and_nonforest_fallback) {
    auto params = makeEarthlikeParams(640000., 42);
    params.rivers = false;
    TerrainModel terrain(params);
    const auto dir = normalized({-.258916487165, .787588234046, -.559166367253});
    const auto node = nodeContaining(dir, levelForEdgeLength(params.radiusM, 200.));
    auto layer = forestLayer();
    layer.spacingM = 13.8;
    layer.variantCount = 0;
    std::vector<ScatterInstance> exact, fast;
    scatterNode(terrain, node, layer, exact);
    scatterForestNode(terrain, node, layer, fast);
    CHECK(!exact.empty());
    CHECK(std::equal(exact.begin(), exact.end(), fast.begin(), fast.end(), sameTree));
    Census seen;
    layer.maxAltitudeM = -1.;
    compareNode(terrain, node, layer, seen);
    CHECK(seen.total == 0);
    layer = ScatterLayer{};
    layer.spacingM = 17.;
    compareNode(terrain, node, layer, seen);
}

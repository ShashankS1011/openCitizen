#include "PlanetNoise.h"
#include "PlanetPreview.h"
#include "PlanetWoodland.h"
#include "TestHarness.h"

#include <array>

using namespace planet;

TEST(noise_preserves_original_lattice_directions) {
    // Taken from the original switch-based sampler. These seven cubes
    // exercise all 16 hash nibbles. Dyadic coordinates keep every fade
    // and interpolation exact, even with fused multiply-add enabled.
    constexpr std::array<double,7> expected{
        -0x1.ec5e293128p-3, 0x1.cc8596f8p-11, -0x1.e278e79d18p-3, -0x1.474739p-7,
        -0x1.e523de82p-7, 0x1.fb9ea152e8p-3, -0x1.2e94a9387p-2};
    for (uint32_t seed = 0; seed < expected.size(); ++seed) {
        CHECK(gradientNoise3({8.25,-4.625,39.875}, seed) == expected[seed]);
    }
}

TEST(detail_matches_vertex_blend_and_separate_forest_sample) {
    constexpr double r = 640000.;
    TestRandom rng(533);
    for (auto p : {makeEarthlikeParams(r,42), makeAlpineParams(r,29), makeOceanParams(r,11),
                   makeDesertParams(r,19), makeMoonParams(r,7), makeCinderParams(r,1),
                   makeIceMoonParams(r,9), makeToxicParams(r,5)}) {
        p.rivers = false;
        TerrainModel world(p);
        const auto site = rng.direction();
        world.addSite(site, 30., 20.);
        for (int i = 0; i < 400; ++i) {
            const auto dir = i % 5 ? rng.direction() : site;
            auto at = world.sampleAt(dir, 20.);
            if (i % 3 == 0) {
                at.heightM = rng.range(7., 800.);
                at.waterHeightM = at.heightM - rng.range(-.25, 1.4);
            }
            const double slope = rng.range(0., 53.);
            const auto mix = groundMixAt(world, dir, at, slope);
            const auto detail = groundDetailAt(world, dir, at, slope);
            CHECK(detail.rock == mix.rock && detail.snow == mix.snow && detail.dryness == mix.dryness);
            if (p.terrainKind == EPlanetTerrainKind::Earthlike || p.terrainKind == EPlanetTerrainKind::Alpine) {
                CHECK(mix.forest == forestCoverAt(world, dir, at, slope));
            }
        }
    }
}

TEST(arden_field_preserves_site_and_projected_cover) {
    // Seed-42 Arden sample recorded before sharing the site lookup.
    auto p = makeEarthlikeParams(640000.,42u);
    p.rivers = false;
    const TerrainModel world(p);
    const Vec3d dir{.87545172519761916, .083308789655440946, -.47607134172795768};
    TerrainSample at;
    at.heightM = 180.;
    at.waterHeightM = 0.;
    at.flowMask = .62f;
    at.mountain = .15;
    const auto mix = groundMixAt(world, dir, at, 6.);
    const auto site = meadowSiteAt(world, nullptr, dir, at, 6.);
    const auto projected = meadowFootprintForSite(world, site, dir, at, mix.forest, 4., true);
    CHECK_NEAR(mix.forest, .4217385317057773, 1.e-9);
    CHECK_NEAR(site.density, 1.1653002535438062, 1.e-9);
    CHECK_NEAR(projected.projectedDensity, .22437261567594913, 1.e-9);
    CHECK_NEAR(projected.aspect, .79766220663955933, 1.e-9);
    const auto empty = meadowFootprintForSite(world, {}, dir, at, mix.forest, .5, false);
    CHECK(empty.projectedDensity == 0. && empty.pasture == 0. && empty.aspect == 0.);
}

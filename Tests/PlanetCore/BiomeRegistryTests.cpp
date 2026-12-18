#include "PlanetBiomes.h"
#include "PlanetTerrain.h"
#include "TestHarness.h"

#include <cstdio>
#include <string>

using namespace planet;

TEST(biome_registry_loads_json_and_falls_back_safely) {
    BiomeRegistry fromJson;
    const bool loaded = fromJson.loadFromJsonFile("Content/Data/Planets/planet_biomes.json");
    CHECK(loaded);
    CHECK(fromJson.isLoadedFromJson());
    CHECK(fromJson.planetCount() == 4u);
    CHECK(fromJson.totalBiomeCount() == 15u);

    // Verify exact per-planet biome counts: Arden (5), Kharis (4), Vesper (3), Cinder (3).
    const PlanetBiomeSet* arden = fromJson.findPlanet("arden");
    const PlanetBiomeSet* kharis = fromJson.findPlanet("kharis");
    const PlanetBiomeSet* vesper = fromJson.findPlanet("vesper");
    const PlanetBiomeSet* cinder = fromJson.findPlanet("cinder");
    CHECK(arden != nullptr && arden->biomes.size() == 5u);
    CHECK(kharis != nullptr && kharis->biomes.size() == 4u);
    CHECK(vesper != nullptr && vesper->biomes.size() == 3u);
    CHECK(cinder != nullptr && cinder->biomes.size() == 3u);

    // Verify both snake_case IDs and PascalCase folder keys resolve identically.
    CHECK(BiomeRegistry::parseBiomeId("kharis_erg_sand_dunes") == ERuntimeBiomeId::Kharis_ErgDunes);
    CHECK(BiomeRegistry::parseBiomeId("Kharis_ErgDunes") == ERuntimeBiomeId::Kharis_ErgDunes);
    CHECK(BiomeRegistry::parseBiomeId("arden_river_valley_meadows") == ERuntimeBiomeId::Arden_RiverMeadows);
    CHECK(BiomeRegistry::parseBiomeId("Arden_RiverMeadows") == ERuntimeBiomeId::Arden_RiverMeadows);
    CHECK(BiomeRegistry::parseBiomeId("cinder_sulfurous_fissure_canyons") == ERuntimeBiomeId::Cinder_SulfurCanyons);
    CHECK(BiomeRegistry::parseBiomeId("Cinder_SulfurCanyons") == ERuntimeBiomeId::Cinder_SulfurCanyons);

    // Missing file safely falls back to built-in 15-biome defaults without crashing.
    BiomeRegistry fallback;
    const bool missingOk = fallback.loadFromJsonFile("Content/Data/Planets/does_not_exist_12345.json");
    CHECK(!missingOk);
    CHECK(!fallback.isLoadedFromJson());
    CHECK(fallback.planetCount() == 4u);
    CHECK(fallback.totalBiomeCount() == 15u);
}

TEST(biome_registry_maps_all_lidar_stamps_and_settlement_targets) {
    BiomeRegistry reg;
    CHECK(reg.loadFromJsonFile("Content/Data/Planets/planet_biomes.json"));

    // Spot-check stamps across all 4 planets and count total unique mapped stamps == 44.
    CHECK(reg.resolveByLidarStampId("arden", "arden_temperate_olympic") == ERuntimeBiomeId::Arden_ConiferHighlands);
    CHECK(reg.resolveByLidarStampId("arden", "arden_valley_glacier_river") == ERuntimeBiomeId::Arden_RiverMeadows);
    CHECK(reg.resolveByLidarStampId("arden", "arden_alpine_matterhorn") == ERuntimeBiomeId::Arden_AlpineCrags);
    CHECK(reg.resolveByLidarStampId("arden", "arden_calm_palouse_meadows") == ERuntimeBiomeId::Arden_FoothillFarmland);
    CHECK(reg.resolveByLidarStampId("arden", "arden_coastal_bigsur") == ERuntimeBiomeId::Arden_CoastalMarsh);

    CHECK(reg.resolveByLidarStampId("kharis", "kharis_dunes_barchan_erg") == ERuntimeBiomeId::Kharis_ErgDunes);
    CHECK(reg.resolveByLidarStampId("kharis", "kharis_mesa_monument_valley") == ERuntimeBiomeId::Kharis_BadlandsMesas);
    CHECK(reg.resolveByLidarStampId("kharis", "kharis_slot_zion_canyon") == ERuntimeBiomeId::Kharis_RiftCanyons);
    CHECK(reg.resolveByLidarStampId("kharis", "kharis_playa_escarpment_badwater") == ERuntimeBiomeId::Kharis_GravelSaltFlats);

    CHECK(reg.resolveByLidarStampId("vesper", "vesper_glacier_rainier") == ERuntimeBiomeId::Vesper_GlacierIce);
    CHECK(reg.resolveByLidarStampId("vesper", "vesper_peak_denali_ruth") == ERuntimeBiomeId::Vesper_FrostBasalt);
    CHECK(reg.resolveByLidarStampId("vesper", "vesper_plateau_beartooth_tundra") == ERuntimeBiomeId::Vesper_FrozenTundra);

    CHECK(reg.resolveByLidarStampId("cinder", "cinder_plateau_newberry_obsidian") == ERuntimeBiomeId::Cinder_ObsidianLava);
    CHECK(reg.resolveByLidarStampId("cinder", "cinder_ash_haleakala_rift") == ERuntimeBiomeId::Cinder_BlackAshFlats);
    CHECK(reg.resolveByLidarStampId("cinder", "cinder_basalt_canyon_rio") == ERuntimeBiomeId::Cinder_SulfurCanyons);

    size_t stampCount = 0;
    const char* planetNames[4] = {"arden", "kharis", "vesper", "cinder"};
    for (const char* pid : planetNames) {
        const PlanetBiomeSet* pset = reg.findPlanet(pid);
        CHECK(pset != nullptr);
        if (!pset) {
            continue;
        }
        for (const BiomeDefinition& b : pset->biomes) {
            stampCount += b.placement.lidarStampIds.size();
            for (const std::string& sid : b.placement.lidarStampIds) {
                CHECK(reg.resolveByLidarStampId(pid, sid) == b.runtimeId);
            }
        }
    }
    CHECK(stampCount == 44u);

    // Settlement biome targets (Arden + Kharis).
    CHECK(reg.resolveBySettlementTarget("arden", "forest_valley") == ERuntimeBiomeId::Arden_ConiferHighlands);
    CHECK(reg.resolveBySettlementTarget("arden", "meadow") == ERuntimeBiomeId::Arden_RiverMeadows);
    CHECK(reg.resolveBySettlementTarget("arden", "river_gorge") == ERuntimeBiomeId::Arden_RiverMeadows);
    CHECK(reg.resolveBySettlementTarget("arden", "highland_ridge") == ERuntimeBiomeId::Arden_AlpineCrags);
    CHECK(reg.resolveBySettlementTarget("arden", "coast") == ERuntimeBiomeId::Arden_CoastalMarsh);
    CHECK(reg.resolveBySettlementTarget("arden", "fjord_cliff") == ERuntimeBiomeId::Arden_CoastalMarsh);

    CHECK(reg.resolveBySettlementTarget("kharis", "dune_basin") == ERuntimeBiomeId::Kharis_ErgDunes);
    CHECK(reg.resolveBySettlementTarget("kharis", "mesa_plateau") == ERuntimeBiomeId::Kharis_BadlandsMesas);
    CHECK(reg.resolveBySettlementTarget("kharis", "badlands") == ERuntimeBiomeId::Kharis_BadlandsMesas);
    CHECK(reg.resolveBySettlementTarget("kharis", "red_rock_ridge") == ERuntimeBiomeId::Kharis_BadlandsMesas);
    CHECK(reg.resolveBySettlementTarget("kharis", "canyon_floor") == ERuntimeBiomeId::Kharis_RiftCanyons);
    CHECK(reg.resolveBySettlementTarget("kharis", "quarry_basin") == ERuntimeBiomeId::Kharis_RiftCanyons);
    CHECK(reg.resolveBySettlementTarget("kharis", "salt_flat") == ERuntimeBiomeId::Kharis_GravelSaltFlats);
}

TEST(biome_registry_spatial_distribution_covers_all_15_biomes_deterministically) {
    BiomeRegistry reg;
    CHECK(reg.loadFromJsonFile("Content/Data/Planets/planet_biomes.json"));

    struct PlanetSpec {
        const char* id;
        TerrainParams params;
        size_t expectedBiomes;
    };
    TerrainParams ardenP = makeEarthlikeParams(640000.0, 1u);
    ardenP.rivers = false; // fast test construction
    TerrainParams kharisP = makeDesertParams(380000.0, 765u);
    TerrainParams vesperP = makeAlpineParams(210000.0, 608u);
    vesperP.rivers = false;
    TerrainParams cinderP = makeCinderParams(260000.0, 520u);

    const PlanetSpec specs[4] = {
        {"arden", ardenP, 5u},
        {"kharis", kharisP, 4u},
        {"vesper", vesperP, 3u},
        {"cinder", cinderP, 3u},
    };

    for (const PlanetSpec& spec : specs) {
        TerrainModel model(spec.params);
        const PlanetBiomeSet* pset = reg.findPlanet(spec.id);
        CHECK(pset != nullptr);
        if (!pset) {
            continue;
        }
        int counts[static_cast<size_t>(ERuntimeBiomeId::Count)] = {};
        int blendedCount = 0;

        // Deterministic lat/lon grid across the full sphere (19 x 36 = 684 samples per planet).
        for (int latIdx = 0; latIdx < 19; ++latIdx) {
            const double lat = -81.0 + static_cast<double>(latIdx) * 9.0;
            for (int lonIdx = 0; lonIdx < 36; ++lonIdx) {
                const double lon = -175.0 + static_cast<double>(lonIdx) * 10.0;
                const Vec3d dir = BiomeRegistry::latLonToUnitDir(lat, lon);
                const TerrainSample sample = model.sampleAt(dir);
                if (spec.params.living && spec.params.seaBias < 1.5 && sample.heightM <= 0.0) {
                    continue; // open ocean
                }
                const double slopeDeg = model.slopeDegAt(dir);
                const ResolvedBiome rb = reg.resolveAt(model, dir, sample, slopeDeg);
                const ResolvedBiome rb2 = reg.resolveAtLatLon(model, lat, lon);
                CHECK(rb.primary == rb2.primary);
                CHECK(rb.secondary == rb2.secondary);
                CHECK(rb.primary != ERuntimeBiomeId::Unknown);
                CHECK(rb.primaryWeight >= 0.5f && rb.primaryWeight <= 1.0f);
                CHECK_NEAR(rb.primaryWeight + rb.secondaryWeight, 1.0, 1.0e-5);
                if (rb.primaryWeight < 0.99f && rb.secondary != rb.primary) {
                    ++blendedCount;
                }
                counts[static_cast<size_t>(rb.primary)]++;
            }
        }

        size_t seenBiomes = 0;
        std::printf("    %s biome counts:", spec.id);
        for (const BiomeDefinition& b : pset->biomes) {
            const int c = counts[static_cast<size_t>(b.runtimeId)];
            std::printf(" %s=%d", b.folderKey.c_str(), c);
            if (c > 0) {
                ++seenBiomes;
            }
            CHECK(c >= 5); // every biome must appear meaningfully across the planet!
        }
        std::printf(" (blended=%d)\n", blendedCount);
        CHECK(seenBiomes == spec.expectedBiomes);
        CHECK(blendedCount > 0);
    }
}

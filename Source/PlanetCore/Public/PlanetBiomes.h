// Data-driven multi-biome registry and deterministic spatial biome resolver.
//
// Engine-independent C++20 (zero Unreal dependencies, no exceptions, no RTTI, thread-safe read-only
// after load). Parses Content/Data/Planets/planet_biomes.json (with full built-in defaults if the
// JSON file is absent) and resolves (PlanetId / TerrainModel, unitDir / LatLon / LiDAR stamp ID /
// settlement biome_target) -> exact active biome ID + smooth organic edge-blended secondary biome.
#pragma once

#include "PlanetTerrain.h"
#include "PlanetTypes.h"

#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

namespace planet {

// Canonical runtime biome IDs across the 4 hero planets (15 total biomes + Unknown).
enum class ERuntimeBiomeId : uint8_t {
    Unknown = 0,

    // Arden (5)
    Arden_ConiferHighlands = 1,
    Arden_RiverMeadows = 2,
    Arden_AlpineCrags = 3,
    Arden_FoothillFarmland = 4,
    Arden_CoastalMarsh = 5,

    // Kharis (4)
    Kharis_ErgDunes = 6,
    Kharis_BadlandsMesas = 7,
    Kharis_RiftCanyons = 8,
    Kharis_GravelSaltFlats = 9,

    // Vesper (3)
    Vesper_GlacierIce = 10,
    Vesper_FrostBasalt = 11,
    Vesper_FrozenTundra = 12,

    // Cinder (3)
    Cinder_ObsidianLava = 13,
    Cinder_BlackAshFlats = 14,
    Cinder_SulfurCanyons = 15,

    Count = 16,
};

enum class EBiomeScatterSlot : uint8_t {
    Rocks = 0,
    Cliffs = 1,
    Debris = 2,
    Trees = 3,
    Bushes = 4,
    Grass = 5,
    Count = 6,
};

struct BiomeProvinceNoise {
    double wavelengthM = 12000.0;
    double rangeMin = -1.0;
    double rangeMax = 1.0;
    uint32_t seedOffset = 8100u;
};

struct BiomeErosionAffinity {
    float flow = 0.5f;
    float talus = 0.5f;
    float wear = 0.5f;
    float strata = 0.5f;
};

struct BiomePlacementRules {
    double elevationMinM = 0.0;
    double elevationMaxM = 1000.0;
    double slopeMinDeg = 0.0;
    double slopeMaxDeg = 45.0;
    double tempMinC = -20.0;
    double tempMaxC = 40.0;
    double moistureMin = 0.0;
    double moistureMax = 1.0;
    BiomeProvinceNoise provinceNoise;
    BiomeErosionAffinity erosionAffinity;
    std::vector<std::string> lidarStampIds;
};

struct BiomeSurfaceLayerDef {
    std::string slotId;
    std::string groundChannelHint;
    std::string fallbackPolyhavenLayer;
    std::string dropFolder;
    double tilingM = 2.5;
    std::string targetResolution;
    std::vector<std::string> autoMatchKeywords;
    std::string megascansMaterialOverride;
};

struct BiomeScatterSlotDef {
    bool enabled = false;
    std::string dropFolder;
    int targetPackCount = 0;
    double spacingM = 10.0;
    float scaleMin = 0.7f;
    float scaleMax = 1.3f;
    double slopeMinDeg = 0.0;
    double slopeMaxDeg = 35.0;
    double cullFadeStartM = 80.0;
    double cullFadeEndM = 160.0;
    bool naniteEnabled = true;
    bool castShadow = true;
    bool solidCollision = false;
    std::vector<std::string> legacyCoverKinds;
    std::vector<std::string> autoMatchKeywords;
    std::vector<std::string> megascansMeshOverrides;
};

// Subtle per-biome visual shading modulation applied cleanly on top of the planet archetype look,
// ensuring distinct biome identity even before Megascans packs are downloaded.
struct BiomeVisualProfile {
    Vec3d groundTint = Vec3d(1.0, 1.0, 1.0);
    float roughnessMult = 1.0f;
    Vec3d rockTint = Vec3d(1.0, 1.0, 1.0);
    float rockDesaturate = 0.0f;
    float rockRoughness = 0.88f;
    Vec3d cliffTint = Vec3d(1.0, 1.0, 1.0);
    float cliffMossAmount = 0.0f;
    float cliffSnowAmount = 0.0f;
};

struct BiomeDefinition {
    ERuntimeBiomeId runtimeId = ERuntimeBiomeId::Unknown;
    std::string id;          // canonical snake_case id, e.g. "kharis_erg_sand_dunes"
    std::string folderKey;   // PascalCase drop folder suffix, e.g. "Kharis_ErgDunes"
    std::string displayName;
    std::string planetId;    // "arden", "kharis", "vesper", "cinder"
    EPlanetTerrainKind terrainKind = EPlanetTerrainKind::Earthlike;
    int phase = 1;

    std::vector<EPlanetBiome> legacyCppBiomes;
    std::vector<std::string> settlementBiomeTargets;
    BiomePlacementRules placement;
    std::vector<BiomeSurfaceLayerDef> surfaceLayers;
    BiomeScatterSlotDef scatterSlots[static_cast<size_t>(EBiomeScatterSlot::Count)];
    BiomeVisualProfile visual;

    const BiomeScatterSlotDef& slot(EBiomeScatterSlot s) const {
        return scatterSlots[static_cast<size_t>(s)];
    }
    BiomeScatterSlotDef& slot(EBiomeScatterSlot s) {
        return scatterSlots[static_cast<size_t>(s)];
    }
};

struct PlanetBiomeSet {
    std::string planetId;
    std::string displayName;
    EPlanetTerrainKind terrainKind = EPlanetTerrainKind::Earthlike;
    int biomeMode = 0;
    double radiusKm = 640.0;
    bool living = true;
    bool hasWater = true;
    std::string surfacesDropFolder;
    std::vector<BiomeDefinition> biomes;
};

// Output of deterministic spatial biome resolution with C1-smooth noise-warped edge blending.
struct ResolvedBiome {
    ERuntimeBiomeId primary = ERuntimeBiomeId::Unknown;
    ERuntimeBiomeId secondary = ERuntimeBiomeId::Unknown;
    float primaryWeight = 1.0f;   // [0.5, 1.0]
    float secondaryWeight = 0.0f; // [0.0, 0.5] (= 1.0 - primaryWeight)
    float edgeNoise = 0.0f;       // [-1.0, 1.0] organic boundary warp
    int primaryIndex = -1;
    int secondaryIndex = -1;
};

class PLANET_API BiomeRegistry {
public:
    BiomeRegistry();

    // Loads planet_biomes.json from disk. On any I/O or parse failure, safely populates
    // built-in defaults and returns false.
    bool loadFromJsonFile(const std::string& jsonPath);

    // Parses planet_biomes.json content from a UTF-8 string. On parse failure, safely populates
    // built-in defaults and returns false.
    bool loadFromJsonString(const std::string& jsonText);

    // Populates the exact 15-biome defaults for Arden (5), Kharis (4), Vesper (3), Cinder (3).
    void loadBuiltinDefaults();

    bool isLoadedFromJson() const { return LoadedFromJson; }
    size_t planetCount() const { return Planets.size(); }
    size_t totalBiomeCount() const;

    const PlanetBiomeSet* findPlanet(const std::string& planetId) const;
    const PlanetBiomeSet* findPlanet(EPlanetTerrainKind kind) const;
    const BiomeDefinition* findBiome(ERuntimeBiomeId id) const;
    const BiomeDefinition* findBiomeById(const std::string& idOrFolderKey) const;

    // Resolves a LiDAR stamp ID (e.g. "kharis_slot_zion_canyon") -> exact biome ID.
    ERuntimeBiomeId resolveByLidarStampId(const std::string& planetId, const std::string& stampId) const;

    // Resolves a settlement world-manifest biome_target tag (e.g. "mesa_plateau") -> exact biome ID.
    ERuntimeBiomeId resolveBySettlementTarget(const std::string& planetId, const std::string& biomeTarget) const;

    // Spatial resolution from a live TerrainModel and already-sampled terrain state (fast path).
    ResolvedBiome resolveAt(
        const TerrainModel& terrain,
        const Vec3d& unitDir,
        const TerrainSample& sample,
        double slopeDeg) const;

    // Spatial resolution from a live TerrainModel and geographic latitude/longitude in degrees.
    ResolvedBiome resolveAtLatLon(
        const TerrainModel& terrain,
        double latDeg,
        double lonDeg) const;

    // Spatial resolution from explicit scalar inputs (usable without constructing a TerrainModel).
    ResolvedBiome resolveAtPoint(
        const std::string& planetId,
        const Vec3d& unitDir,
        double relativeHeightM,
        double slopeDeg,
        double temperatureC,
        double moisture,
        double mountain,
        double coastalCliff,
        double duneProvince,
        float flowMask,
        float talusMask,
        float wearMask,
        float strataMask,
        uint32_t seed,
        double radiusM) const;

    // Helpers for canonical ID / enum conversions and coordinate mapping.
    static std::string planetIdForTerrainKind(EPlanetTerrainKind kind);
    static EPlanetTerrainKind terrainKindFromString(const std::string& name);
    static ERuntimeBiomeId parseBiomeId(const std::string& idOrFolderKey);
    static const char* biomeIdToString(ERuntimeBiomeId id);
    static const char* biomeFolderKey(ERuntimeBiomeId id);
    static EBiomeScatterSlot parseScatterSlot(const std::string& slotName);
    static const char* scatterSlotToString(EBiomeScatterSlot slot);
    static Vec3d latLonToUnitDir(double latDeg, double lonDeg);
    static double dryWorldDatumOffsetM(const TerrainParams& params);

private:
    void rebuildIndex();
    static BiomeVisualProfile defaultVisualProfileFor(ERuntimeBiomeId id);

    bool LoadedFromJson = false;
    std::vector<PlanetBiomeSet> Planets;
    const BiomeDefinition* ByEnum[static_cast<size_t>(ERuntimeBiomeId::Count)] = {};
};

} // namespace planet

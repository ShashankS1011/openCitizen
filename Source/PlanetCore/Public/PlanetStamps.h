// Real-Lidar spherical terrain stamps and geomorphological erosion masks.
//
// Pure C++17 (zero Unreal dependencies, no exceptions, no RTTI, thread-safe read-only after load).
// Loads binary PSTAMP01 (.pstamp) tiles produced from real USGS 3DEP / swisstopo airborne Lidar
// datasets via per-planet JSON manifests, builds an in-memory 1024 -> 4 mip pyramid for
// alias-free minWavelengthM trilinear sampling, and blends the nearest overlapping staggered
// spherical stamp cells seamlessly across the planet sphere (zero cube-face or polar seams).
#pragma once

#include "PlanetTypes.h"

#include <cstddef>
#include <cstdint>
#include <memory>
#include <string>
#include <vector>

namespace planet {

// Binary file header for PSTAMP01 (.pstamp) real-Lidar terrain stamp tiles (exact 64 bytes).
struct StampFileHeader {
    char magic[8];          // "PSTAMP01"
    uint32_t width;         // e.g. 1024
    uint32_t height;        // e.g. 1024
    float physicalSpanM;    // real-world width/height in metres (e.g. 3900.0f)
    float minDeltaM;        // minimum detrended height delta in metres
    float maxDeltaM;        // maximum detrended height delta in metres
    uint32_t biomeMask;     // bitmask of EPlanetBiome values
    uint32_t flags;         // bit0=flow, bit1=talus, bit2=wear, bit3=strata
    uint32_t reserved[7];   // zero padding to 64 bytes
};
static_assert(sizeof(StampFileHeader) == 64, "PSTAMP01 header must be exactly 64 bytes");

enum class EStampReliefClass : uint8_t {
    DramaticHighland = 0,
    CalmLowland = 1,
};

// Output of sampling one stamp or evaluating the blended spherical stamp bank at a surface point.
struct StampSample {
    double deltaHeightM = 0.0; // detrended height offset in metres
    float flowMask = 0.0f;     // [0..1] hydraulic flow accumulation / moist gullies & swales
    float talusMask = 0.0f;    // [0..1] talus / scree / alluvial soil deposition aprons
    float wearMask = 0.0f;     // [0..1] convex exposed ridge crests / wind-scoured rock
    float strataMask = 0.0f;   // [0..1] geological rock bedding bands on cliffs
    float weight = 0.0f;       // [0..1] net stamp coverage weight at this point
};

// One level in a stamp's in-memory power-of-two mip pyramid (1024 -> 512 -> ... -> 4).
struct StampMipLevel {
    uint32_t size = 0;
    std::vector<uint16_t> heightQ16;  // size * size normalized to [minDeltaM, maxDeltaM]
    std::vector<uint8_t> masksRGBA;   // size * size * 4 interleaved [Flow, Talus, Wear, Strata]
};

// One loaded real-Lidar stamp asset with its mip pyramid and biome placement metadata.
struct StampAsset {
    std::string id;
    uint32_t width = 0;
    uint32_t height = 0;
    float physicalSpanM = 4000.0f;
    float minDeltaM = 0.0f;
    float maxDeltaM = 0.0f;
    uint32_t biomeMask = 0u;
    uint32_t flags = 0u;
    EStampReliefClass reliefClass = EStampReliefClass::DramaticHighland;

    // Per-EPlanetBiome affinity weights [0..1] (indices 0..15).
    float biomeWeights[16] = {
        0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f,
        0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f,
    };
    float minScale = 0.78f;
    float maxScale = 1.38f;
    float heightGain = 1.0f;

    std::vector<StampMipLevel> mips;

    PLANET_API bool buildMipPyramid();
    PLANET_API size_t memoryBytes() const;

    // Alias-free trilinear sampling at normalized coordinates u, v in [0, 1], selecting mip level
    // from the world-space texel size (stampDiameterM / width) and requested minWavelengthM.
    PLANET_API StampSample sampleTrilinear(double u, double v, double stampDiameterM, double minWavelengthM) const;
};

// Smooth macro terrain context supplied by TerrainModel::landAt() for C2-continuous biome weighting.
struct StampEvalContext {
    double landness = 1.0;        // [0..1] 0 in open ocean, 1 inland
    double mountain = 0.0;        // [0..1] macro mountain + meso ridge intensity
    double province = 0.0;        // [0..1] smooth broad highland / mountain-belt province (independent of procedural peaks)
    double baseHeightM = 0.0;     // smooth macro envelope height in metres before stamps
    double coastalCliff = 0.0;    // [0..1] headland cliff vs gentle beach
    double duneProvince = 0.0;    // [0..1] desert erg sand-sea province
    double latitude = 0.0;        // |unitDir.z| in [0..1]
    double roughness = 0.5;       // [0..1] regional upland roughness
    uint8_t terrainKind = 0;      // static_cast<uint8_t>(EPlanetTerrainKind)
    bool hasOcean = true;         // true on living worlds with sea level at 0 m
};

// Tuning knobs for spherical stamp scattering and relief blending.
struct StampPlacementParams {
    double cellSpacingM = 2600.0; // lattice cell spacing in metres (~1.05..1.35x native 4 km Lidar span -> crisp 1:1 alpine slopes)
    double strength = 1.0;        // master stamp contribution multiplier
    double dramaticGain = 1.10;   // full natural real-Lidar mountain/canyon/volcanic relief gain
    double calmGain = 1.0;        // gentle relief gain for calm lowland meadow/floodplain/beach stamps
    uint32_t seedOffset = 91031u; // deterministic hash salt
};

// Thread-safe (read-only after load) bank of real-Lidar stamps for one planet archetype.
class PLANET_API StampBank {
public:
    StampBank() = default;

    // Loads all stamps listed in a planet manifest JSON (e.g. arden_stamps_manifest.json).
    // Automatically handles both "arden_placement" and "placement" schemas and any number of stamps
    // (including dramatic_highland + calm_lowland relief classes).
    bool loadManifest(const std::string& manifestJsonPath);

    // Loads a single binary PSTAMP01 (.pstamp) file and appends it to this bank.
    bool loadStampFile(const std::string& pstampPath, const std::string& overrideId = std::string());

    // Finalizes internal biome-pool indices and conservative height bounds after manual loadStampFile calls.
    void rebuildPools();

    bool isLoaded() const { return !Stamps.empty(); }
    size_t count() const { return Stamps.size(); }
    size_t dramaticCount() const { return DramaticPool.size(); }
    size_t calmCount() const { return CalmPool.size(); }
    size_t memoryBytes() const;
    double maxPositiveDeltaM() const { return MaxPosDeltaM; }
    double maxNegativeDeltaM() const { return MaxNegDeltaM; }
    const StampAsset& stamp(size_t index) const { return Stamps[index]; }

    // Evaluates the nearest 4 overlapping staggered spherical stamp cells around unitDir with
    // C2 quintic radial falloff, smooth rank-4/5 cutoff (zero pop seams), and continuous
    // biome-affinity weighting. Thread-safe once loaded.
    // broadHeightM: the relief alone at a second, coarser wavelength, for hardly more than the price of one.
    StampSample evaluateAt(
        const Vec3d& unitDir,
        double planetRadiusM,
        uint32_t seed,
        double minWavelengthM,
        const StampEvalContext& ctx,
        const StampPlacementParams& placement = StampPlacementParams(),
        double broadWavelengthM = 0.0, double* broadHeightM = nullptr) const;

private:
    std::vector<StampAsset> Stamps;
    std::vector<uint32_t> DramaticPool;
    std::vector<uint32_t> AlpinePeakPool;
    std::vector<uint32_t> CoastCliffPool;
    std::vector<uint32_t> FoothillPool;
    std::vector<uint32_t> CalmPool;
    std::vector<uint32_t> DunePool;
    std::vector<uint32_t> MesaPool;
    double MaxPosDeltaM = 0.0;
    double MaxNegDeltaM = 0.0;
    uint64_t Serial = 0; // another number after every change, for what the threads remember of it
};

// Global thread-safe runtime A/B toggle for Lidar stamps (driven by -NoLidarStamps / r.SpaceGame.LidarStamps).
PLANET_API void setLidarStampsEnabled(bool enabled);
PLANET_API bool isLidarStampsEnabled();

} // namespace planet

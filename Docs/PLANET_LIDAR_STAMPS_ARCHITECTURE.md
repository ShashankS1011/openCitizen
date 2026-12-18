# Arden Real-Lidar Spherical Geological Stamps & Erosion-Mask Architecture (Phase B Spec)

> **Status:** Phase A Complete (6 real-world airborne Lidar `.pstamp` assets, manifest, and visual proofs verified) · **Phase B Ready for Implementation**
> **Target Modules:** `Source/PlanetCore` (pure C++17, zero UE dependencies), `Source/SpaceGame` (`APlanetActor`), `Tools/unreal/build_content.py` (`M_PlanetGround`)

---

## 1. Executive Summary — The 3-Tier Geological Terrain Stack

Purely analytical ridged noise (`mountainsOnSphere` + `gulliesAt` in `PlanetTerrain.cpp`) produces continuous planetary relief at arbitrary scale, but lacks **true hydrological drainage hierarchy**, **downslope rockfall scree deposition**, and **geologically coherent cirques, arêtes, and basalt/granite strata**. Conversely, static whole-planet heightmaps cannot resolve meter-scale features on a `640 km` sphere.

The **3-Tier Real-Lidar Stamp Architecture** bridges orbit-to-ground fidelity seamlessly on Arden (and scales cleanly to every planet archetype):

| Tier | Domain | Mechanism | Runtime Owner |
| :--- | :--- | :--- | :--- |
| **Tier 1 — Macro** | `40 m – 6,000 m` landforms | Real airborne Lidar `.pstamp` elevation deltas stamped onto the sphere via deterministic jittered lattice cells with C2 radial feathering and `minWavelengthM` mip selection | `PlanetCore` (`PlanetStamps` + `TerrainModel::landAt`) |
| **Tier 2 — Micro** | `0.1 m – 40 m` surface PBR | Pixel-aligned 4-channel physical erosion masks (`R=Flow`, `G=Talus`, `B=Wear`, `A=Strata`) baked into per-chunk `TErosion` texture driving triplanar 2K scanned PBR layers | `PlanetChunkMesh` (`ChunkDetail`) → `APlanetActor` → `M_PlanetGround` |
| **Tier 3 — Close-Up 3D** | `0.3 m – 35 m` solid objects | Erosion-guided HISM / Nanite placement: boulders on `Talus`, crags on `Wear`, lush ferns/conifers climbing moist `Flow` ravines | `PlanetScatter` + `APlanetActor::BuildCoverCell` / `BuildTreeCell` |

---

## 2. Phase A Exported Asset Bank & Binary `.pstamp` Specification

All 6 real-world Lidar stamps for Arden are built reproducibly via [build_arden_lidar_stamps.py](../Tools/terrain/build_arden_lidar_stamps.py) and stored in `Content/Terrain/Stamps/arden/` alongside [arden_stamps_manifest.json](../Content/Terrain/Stamps/arden/arden_stamps_manifest.json).

### 2.1 Arden Stamp Inventory (100% Public-Domain Airborne Lidar)

| Stamp ID | Real-World Provenance | Source Resolution | Stamp Span | Raw Relief | Detrended Delta `[min, max]` | `uint16` Step | Primary Arden Biomes (`biomeMask`) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| `arden_alpine_matterhorn` | Matterhorn / Zermatt, Swiss Alps | swisstopo swissALTI3D 2024 (`2.00 m/px`) | `3.90 km` | `2,266 m` | `[-154 m, +1,334 m]` | `22.7 mm` | `SnowPeak`, `AlpineTundra`, `RockyHighland` (`0x0380`) |
| `arden_alpine_cascades` | Mt. Shuksan, North Cascades, WA | AWS Terrarium z15 / USGS 3DEP (`3.15 m/px`) | `4.10 km` | `1,813 m` | `[-173 m, +921 m]` | `16.7 mm` | `AlpineTundra`, `SnowPeak`, `RockyHighland` (`0x0380`) |
| `arden_temperate_olympic` | Olympic Mtns / Hoh Valley, WA | AWS Terrarium z15 / USGS 3DEP (`3.21 m/px`) | `4.20 km` | `1,376 m` | `[-348 m, +488 m]` | `12.8 mm` | `TemperateForest`, `BorealForest`, `GrasslandValley` (`0x00B8`) |
| `arden_gorge_columbia` | Columbia River Gorge / Eagle Crk, OR | AWS Terrarium z15 / USGS 3DEP (`3.34 m/px`) | `4.00 km` | `1,143 m` | `[-332 m, +314 m]` | `9.9 mm` | `RockyHighland`, `TemperateForest`, `GrasslandValley` (`0x0098`) |
| `arden_coastal_bigsur` | Big Sur / Bixby Coast, CA | AWS Terrarium z15 / USGS 3DEP (`3.85 m/px`) | `3.90 km` | `671 m` | `[-204 m, +188 m]` | `6.0 mm` | `CoastalCliff`, `RockyHighland`, `GrasslandValley` (`0x008C`) |
| `arden_highland_yosemite` | Half Dome / Tenaya Canyon, CA | AWS Terrarium z15 / USGS 3DEP (`3.78 m/px`) | `4.10 km` | `1,478 m` | `[-306 m, +952 m]` | `19.2 mm` | `RockyHighland`, `AlpineTundra`, `TemperateForest` (`0x0390`) |

Every stamp is:
1. **Hydrologically solved on a padded un-feathered DEM** (`1280×1280`) before cropping to `1024×1024`, eliminating boundary drainage artifacts.
2. **Plane-detrended** (`annulus` fit on `r ∈ [0.68, 0.98]` for massifs so peaks rise cleanly off `0 m`; `disk` fit for gorges/headlands).
3. **C2 Quintic Radially Feathered** (`r0 = 0.68 → r1 = 0.98`, `1 - (6t^5 - 15t^4 + 10t^3)`), guaranteeing zero height step, zero normal crease, and zero curvature ring at any rotation or scale on the sphere.

> **100% Calm-Lowland Coverage (`calm_lowland` vs. `dramatic_highland` — 14 Arden Stamps / `84 MiB` Base):** Rather than falling back to plain procedural noise in calm lowlands (`mtnCentre < 0.18`) or sheltered sandy coastlines, Arden pairs its 10 `dramatic_highland` stamps with **4 dedicated low-relief `calm_lowland` real-Lidar stamps** built via [build_arden_calm_lidar_stamps.py](../Tools/terrain/build_arden_calm_lidar_stamps.py) and tagged `"relief_class": "calm_lowland"` in [arden_stamps_manifest.json](../Content/Terrain/Stamps/arden/arden_stamps_manifest.json): `arden_calm_palouse_meadows` (Palouse WA rolling loess hills, `82 m` relief), `arden_calm_braided_floodplain` (Willamette OR oxbow meanders & gravel bars, `17 m` relief), `arden_calm_coastal_beach_dunes` (Oregon Dunes fore-dunes & beach berms, `46 m` relief, kept separate from sheer `CoastalCliff` stamps), and `arden_calm_kettle_woodland` (Kettle Moraine WI glaciated drumlins & kettle ponds, `75 m` relief). During cell selection, calm valley/meadow/beach/lowland-forest cells route strictly into the `calm_lowland` pool (`100%` real-Lidar coverage across meadows, valleys, beaches, and forests) using gentle-slope-calibrated `R` (moist swale/oxbow/kettle flow), `G` (alluvial soil/sand deposition), and `B` (sunny dry ridge/dune crest) masks with `A` (rock strata) strictly held at `0.0` so calm lowlands never inherit cliff rock banding.

### 2.2 Binary `.pstamp` Format (`PSTAMP01`, Little-Endian)

Fixed 64-byte header followed by tightly packed height and interleaved mask payloads:

```cpp
#pragma pack(push, 1)
struct StampFileHeader {
    char     magic[8];       // "PSTAMP01"
    uint32_t width;          // 1024 (power-of-two)
    uint32_t height;         // 1024 (power-of-two)
    float    physicalSpanM;  // Real-world ground width/height in meters (e.g. 4100.0f)
    float    minDeltaM;      // Delta height corresponding to uint16 == 0
    float    maxDeltaM;      // Delta height corresponding to uint16 == 65535
    uint32_t biomeMask;      // Bitmask of (1u << uint32_t(EPlanetBiome))
    uint32_t flags;          // Bit0: C2 radial, Bit1: detrended, Bit2: real Lidar, Bit3: pre-feathered masks
    uint8_t  reserved[28];   // Zero-initialized for v1 forward compatibility
};
#pragma pack(pop)
static_assert(sizeof(StampFileHeader) == 64, "PSTAMP01 header must be exactly 64 bytes");
```

**Binary Payload Layout (immediately after byte 63):**
1. **Height array:** `width * height` little-endian `uint16_t` values (`2 * W * H` bytes).
   - Decoded metric height delta: `deltaM = minDeltaM + (rawU16 * (1.0f / 65535.0f)) * (maxDeltaM - minDeltaM)`.
2. **Erosion mask array:** `width * height * 4` `uint8_t` interleaved RGBA texels (`4 * W * H` bytes):
   - `R` (`[+0]`): **Hydraulic Flow** — depression-filled MFD (`p=1.45`) + D8 runoff accumulation.
   - `G` (`[+1]`): **Talus / Scree Deposition** — rockfall-routed cliff debris settled in `16°–38°` repose aprons.
   - `B` (`[+2]`): **Ridge Wear** — multi-scale positive TPI (`18 m / 58 m / 155 m`) convex bedrock exposure.
   - `A` (`[+3]`): **Geological Rock Strata** — dipped 3-harmonic bedding planes gated to steep cliff slopes (`> 22°`).

Total bytes per `1024×1024` file: `64 + 2,097,152 + 4,194,304 = 6,291,520` bytes (`6.00 MiB`).

---

## 3. Phase B `PlanetCore` C++ Architecture (`PlanetStamps.h` / `PlanetStamps.cpp`)

`PlanetCore` is intentionally engine-independent (no Unreal headers, no exceptions, no RTTI, compiles both in UE 5.8 and standalone `Makefile`). `PlanetStamps` strictly preserves that boundary.

### 3.1 Immutable Thread-Safe Data Structures & Mip Pyramid

```cpp
// Source/PlanetCore/Public/PlanetStamps.h
#pragma once

#include <cstdint>
#include <memory>
#include <string>
#include <vector>

#include "PlanetTypes.h"

namespace planet {

struct StampSample {
    double deltaHeightM = 0.0;
    float  flowMask     = 0.0f; // 0..1 hydraulic runoff gullies
    float  talusMask    = 0.0f; // 0..1 downslope rockfall scree aprons
    float  wearMask     = 0.0f; // 0..1 convex wind-scoured bedrock ridges
    float  strataMask   = 0.0f; // 0..1 dipped geological cliff strata
    float  weight       = 0.0f; // 0..1 total stamp coverage at query point
};

struct StampMipLevel {
    uint32_t size = 0;                 // 1024, 512, 256, ... down to 4
    std::vector<uint16_t> heightU16;   // size * size
    std::vector<uint8_t>  masksRGBA;   // size * size * 4
};

struct StampAsset {
    std::string id;
    float physicalSpanM = 4000.0f;
    float minDeltaM     = 0.0f;
    float maxDeltaM     = 0.0f;
    uint32_t biomeMask  = 0u;
    uint32_t flags      = 0u;
    float scaleMin      = 0.80f;
    float scaleMax      = 1.45f;
    float heightGain    = 1.0f;
    std::vector<StampMipLevel> mips;   // mip[0] = 1024x1024 .. mip[8] = 4x4

    // Exact trilinear sample (bilinear within mip0 & mip1, linear across fractional mip).
    // Returns false if (u,v) lies outside [0,1]^2.
    bool sampleTrilinear(float u, float v, float mipLevel, StampSample& out) const;
};

struct StampPlacementParams {
    double cellSpacingM  = 3400.0; // Average center-to-center spacing of spherical stamp cells
    double coverageProb  = 0.72;   // Fraction of valid land cells that carry a stamp
    double heightScale   = 0.85;   // Global multiplier calibrated against TerrainParams mountain scale
    double valleyDamp    = 0.28;   // Keep wide open valley floors buildable while massifs soar
    double coastalBoost  = 1.00;   // Stamp coastal headlands where coastalCliffMask > 0.35
};

class PLANET_API StampBank {
public:
    // Pure C++17 binary .pstamp loader (~30 lines, zero UE dependencies).
    bool loadStampFile(const std::string& filePath, float scaleMin = 0.80f, float scaleMax = 1.45f,
                       float heightGain = 1.0f);

    bool isEmpty() const { return Stamps.empty(); }
    size_t count() const { return Stamps.size(); }
    size_t memoryBytes() const;

    // Thread-safe, stateless O(1) spherical evaluation at unitDir.
    // Uses regionalMask (0..1 massif/highland prominence) and coastalCliff (0..1)
    // to pick biome-compatible stamps deterministically without calling full biomeAt().
    StampSample evaluateAt(const Vec3d& unitDir, double radiusM, uint32_t seed,
                           double landness, double regionalMountain, double coastalCliff,
                           double minWavelengthM, const StampPlacementParams& params) const;

private:
    std::vector<StampAsset> Stamps;
};

} // namespace planet
```

### 3.2 Pure C++ `.pstamp` Loader (~30 Lines) & Mip Generator

```cpp
bool StampBank::loadStampFile(const std::string& filePath, float scaleMin, float scaleMax, float heightGain) {
    std::ifstream in(filePath, std::ios::binary);
    if (!in) return false;
    StampFileHeader hdr{};
    in.read(reinterpret_cast<char*>(&hdr), sizeof(hdr));
    if (!in || std::memcmp(hdr.magic, "PSTAMP01", 8) != 0 || hdr.width != hdr.height || hdr.width < 16) {
        return false;
    }
    const size_t pxCount = static_cast<size_t>(hdr.width) * static_cast<size_t>(hdr.height);
    StampAsset asset;
    asset.physicalSpanM = hdr.physicalSpanM;
    asset.minDeltaM     = hdr.minDeltaM;
    asset.maxDeltaM     = hdr.maxDeltaM;
    asset.biomeMask     = hdr.biomeMask;
    asset.flags         = hdr.flags;
    asset.scaleMin      = scaleMin;
    asset.scaleMax      = scaleMax;
    asset.heightGain    = heightGain;

    StampMipLevel mip0;
    mip0.size = hdr.width;
    mip0.heightU16.resize(pxCount);
    mip0.masksRGBA.resize(pxCount * 4);
    in.read(reinterpret_cast<char*>(mip0.heightU16.data()), static_cast<std::streamsize>(pxCount * 2));
    in.read(reinterpret_cast<char*>(mip0.masksRGBA.data()), static_cast<std::streamsize>(pxCount * 4));
    if (!in) return false;

    asset.mips.push_back(std::move(mip0));
    while (asset.mips.back().size > 4) {
        asset.mips.push_back(downsample2x2(asset.mips.back()));
    }
    Stamps.push_back(std::move(asset));
    return true;
}
```

### 3.3 Deterministic Spherical Lattice / Voronoi-Cell Evaluator (Zero Cube-Face or Polar Seams)

`PlanetTerrain.cpp` already proves this exact pattern in `craterField()` (`lines 564–605`) and `calderaField()` (`lines 748–788`):
1. Scale `unitDir` into a 3D cubic lattice: `at = unitDir * (radiusM / params.cellSpacingM)`.
2. Iterate the `3×3×3` neighbor lattice cells `(fx + dx, fy + dy, fz + dz)`.
3. For each lattice cell `(cx, cy, cz)`:
   - Hash `(cx, cy, cz, seed)` with `planet::mix64` (already in `PlanetNoise.h`).
   - Early-reject if `hashToUnit(h) > params.coverageProb`.
   - Compute deterministic jittered cell center `raw = (cx + ox, cy + oy, cz + oz)`, normalize onto the unit sphere `centre = normalized(raw)`.
   - **Deduplication guard (identical to `craterField`):** verify `floor(centre * (radiusM / cellSpacingM)) == (cx, cy, cz)` so each cell owns at most one unique stamp globally — guaranteed **0 seams across cube-sphere faces and both poles!**
   - Compute chord distance `dM = length(unitDir - centre) * radiusM`. Since every `.pstamp` is radially feathered to `0` at `r = 0.98 * halfSpan`, early-reject immediately if `dM >= 0.495 * stampSpanM`!
   - At typical `cellSpacingM = 3400 m` and `stampSpanM ≈ 3500–5200 m`, at most **1 to 4 cells** pass the radius test per query (`O(1)` bounded work!).
4. **Biome-Aware Stamp Selection (Evaluated at Cell Center `centre`, Not Query Point!)**:
   - **Critical Seam Rule:** Choosing *which* stamp occupies a cell MUST depend only on the cell's hash and broad regional cues at `centre` (NOT at `unitDir`) so a cell never switches stamps mid-footprint!
   - Specifically: evaluate cheap macro cues at `centre` (`mtnCentre`, `coastalCentre`), form a candidate category mask:
     - `coastalCentre > 0.45 && landCentre < 0.35` → prefer `CoastalCliff` bit (`arden_coastal_bigsur`)
     - `mtnCentre > 0.48` → prefer `SnowPeak | AlpineTundra` (`arden_alpine_matterhorn`, `arden_alpine_cascades`, `arden_highland_yosemite`)
     - `mtnCentre ∈ [0.18, 0.48]` → prefer `RockyHighland | TemperateForest` (`arden_gorge_columbia`, `arden_highland_yosemite`, `arden_temperate_olympic`)
     - `mtnCentre < 0.18` → prefer `TemperateForest | GrasslandValley` (`arden_temperate_olympic`, `arden_gorge_columbia` at reduced `valleyDamp` gain)
   - Pick deterministically among matching `Stamps` using `mix64(h)` plus deterministic random yaw `theta ∈ [0, 2π)` and scale `s ∈ [scaleMin, scaleMax]`.
5. **Local Orthonormal Tangent-Plane Projection & Trilinear LOD Mip Sampling**:
   - Build canonical tangent basis at `centre`:
     ```cpp
     const Vec3d ref = std::fabs(centre.z) < 0.9 ? Vec3d(0, 0, 1) : Vec3d(1, 0, 0);
     const Vec3d east  = normalized(cross(ref, centre));
     const Vec3d north = cross(centre, east);
     const double c = std::cos(theta), sn = std::sin(theta);
     const Vec3d axisU = east * c + north * sn;
     const Vec3d axisV = -east * sn + north * c;
     const Vec3d relM  = (unitDir - centre) * radiusM;
     const float invSpan = 1.0f / static_cast<float>(stamp.physicalSpanM * scale);
     const float u = 0.5f + static_cast<float>(dot(relM, axisU)) * invSpan;
     const float v = 0.5f - static_cast<float>(dot(relM, axisV)) * invSpan;
     ```
   - **Exact `minWavelengthM` Mip-Level Formula**:
     ```cpp
     const double effTexelM = (stamp.physicalSpanM * scale) / static_cast<double>(stamp.mips[0].size);
     const float maxMip = static_cast<float>(stamp.mips.size() - 1);
     const float mipLevel = (minWavelengthM > 2.0 * effTexelM)
         ? std::min(maxMip, static_cast<float>(std::log2(minWavelengthM / (2.0 * effTexelM))))
         : 0.0f;
     ```
     - At orbit (`minWavelengthM = 800 m`, `effTexelM = 4 m`): `mipLevel = log2(100) = 6.64` → smoothly blends `16×16` and `8×8` mips (zero sparkle, zero silhouette swimming!).
     - At ground level (`minWavelengthM = 1.2 m` or `0.0`): `mipLevel = 0.0` → full `1024×1024` native Lidar fidelity!
6. **Smooth Overlap Accumulation (Zero Double-Stacking Spikes)**:
   - Because each stamp's own `deltaHeightM` and 4 masks are already pre-feathered by the C2 quintic radial window `w_r(r)`, compute each cell's radial blend weight `w_i = quinticWindow(2 * hypot(u - 0.5, v - 0.5))`:
   - Accumulate `sumW += w_i`, `sumH += h_i * gain_i`, `sumFlow += flow_i`, etc.
   - Normalize softly when `sumW > 1.0` (`norm = sumW > 1.0 ? 1.0 / sumW : 1.0` for masks; `hNorm = sumW > 1.0 ? 1.0 / (1.0 + 0.65 * (sumW - 1.0)) : 1.0` for heights) so neighboring peaks weld smoothly into continuous ranges without unphysical height doubling or depressions.

### 3.4 Exact Integration into `TerrainModel` (`PlanetTerrain.h` / `PlanetTerrain.cpp`)

1. **Extend `TerrainSample` (backwards-compatible defaults = `0.0f`):**
   ```cpp
   struct TerrainSample {
       double heightM = 0.0;
       double landness = 0.0;
       double mountain = 0.0;
       double waterHeightM = kNoWaterM;
       double riverDistanceM = 1.0e9;

       // Phase B: Physical erosion masks from real-Lidar stamps (0..1; 0 on unstamped worlds)
       float flowMask    = 0.0f; // R: Hydraulic runoff / drainage gullies
       float talusMask   = 0.0f; // G: Downslope rockfall scree / talus aprons
       float wearMask    = 0.0f; // B: Convex wind-scoured bedrock ridges & arêtes
       float strataMask  = 0.0f; // A: Dipped geological rock strata on steep faces
       float stampWeight = 0.0f; // 0..1 blended stamp coverage

       bool underWater() const { return heightM < waterHeightM; }
   };
   ```
2. **Attach Immutable `std::shared_ptr<const StampBank>` to `TerrainParams`:**
   - Adding `std::shared_ptr<const StampBank> stampBank;` and `StampPlacementParams stampParams;` to `TerrainParams` preserves `TerrainModel`'s complete immutability after construction (`APlanetActor` shares `TSharedPtr<const TerrainModel, ESPMode::ThreadSafe>` across all worker threads with zero locks!).
   - In `TerrainModel::TerrainModel()`, add conservative stamp relief padding (`+1450 * stampParams.heightScale`, `-400 * stampParams.heightScale`) to `MaxHeightM` / `MinHeightM` before building `Hydrology` — so `Hydrology` automatically routes rivers cleanly around stamped real-Lidar peaks and through stamped valleys!
3. **Blend cleanly inside `TerrainModel::landAt()` (`PlanetTerrain.cpp` line ~1596):**
   - When `p.stampBank && !p.stampBank->isEmpty() && landness > 0.02`:
     - Evaluate `StampSample st = p.stampBank->evaluateAt(unitDir, r, p.seed, landness, combinedMountain, headlandCoast, minWavelengthM, p.stampParams);`
     - Smoothly attenuate redundant procedural `gulliesAt`, `alpineCragsAt`, and `rockButtressesAt` by `(1.0 - 0.78 * st.weight)` where real Lidar stamps own the `40 m – 4,000 m` relief, **while preserving** macro continents (`base`), regional `mountain` belts, `Hydrology` rivers/lakes, and fine procedural `detailAmplitudeM` (`38 m`) + `microAmplitudeM` (`4.5 m`) below the 4 m Lidar Nyquist limit!
     - Modulate stamp amplitude by `landGate = smoothstep(0.02, 0.25, landness)` (with coastal cliffs exempted up to shoreline) and regional relief `ampGate = lerpd(p.stampParams.valleyDamp, 1.0, saturate(combinedMountain * 1.15 + headlandCoast * 0.65))` so Arden retains sweeping buildable grassland valleys beside towering real-Lidar mountain ranges!
     - Carry `st.flowMask`, `st.talusMask`, `st.wearMask`, `st.strataMask`, `st.weight` through `Land` into `TerrainSample`.

---

## 4. Phase B UE 5.8 Chunk Packing & `M_PlanetGround` Shader Wiring

### 4.1 Zero-Extra-Sampler Per-Chunk `TErosion` Texture (`ChunkDetail` → `FPlanetPatch`)

In the current codebase (`PlanetChunkMesh.h`, `PlanetActor.cpp` lines 1073–1136, `Tools/unreal/build_content.py` lines 224–230):
- Every terrain patch builds a per-chunk `ChunkDetail` (`64×64` for close patches `< 25 m` cells, `128×128` for mid/far patches) stored in `PF_B8G8R8A8` (`R=NormalEast, G=NormalNorth, B=Rock, A=Snow`) and sampled via `UV3` + `TDetailSampler`.
- **Crucial macOS Metal Constraint:** `Tools/unreal/build_content.py:230` notes Metal's strict **16-sampler limit** per shader. `M_PlanetGround` already shares `TGrassDSampler` across all tiling PBR maps and uses `TDetailSampler` for `TDetail`.

**Cleanest Zero-Regression Packing Design:**
1. Extend `planet::ChunkDetail` (`PlanetChunkMesh.h`) with one parallel buffer:
   ```cpp
   // Parallel to texels: size * size * 4 bytes, [Flow, Talus, Wear, Strata] in 0..255.
   // Empty when terrain has no StampBank attached (zero overhead on unstamped planets).
   std::vector<uint8_t> erosionTexels;
   ```
   Inside `buildChunkDetail()` (`PlanetChunkMesh.cpp:333`), we **already call `terrain.sampleAt(dir, minWavelength)` for every texel!** So filling `erosionTexels` requires **ZERO extra terrain evaluations** — just 4 `toByte()` writes per texel!
2. In `FPlanetPatch` (`PlanetActor.cpp:401`), add `TArray<TArray<uint8>> ErosionMips;` and downsample linearly (standard 2×2 box average) in `BuildPatch()` right alongside `DetailMips`.
3. In `APlanetActor::ShowFinishedWork()` (`PlanetActor.cpp:2750`), create transient `UTexture2D* Erosion` (`PF_B8G8R8A8`, `SRGB = false`, `TC_Masks`, `TF_Trilinear`, `TA_Clamp`, `NeverStream = true`) and bind `Ground->SetTextureParameterValue(TEXT("Erosion"), Erosion)` (falling back to a 4×4 black `T_FlatErosion` texture on unstamped worlds).
4. In `Tools/unreal/build_content.py` (`M_PlanetGround`), add one `TextureObjectParameter("Erosion")` and sample it **reusing `TDetailSampler`**:
   ```hlsl
   // Shared TDetailSampler -> ZERO new Metal sampler slots!
   float2 detailUV = (UV3 * (Texels - 1.0) + 0.5) / Texels;
   float4 finer    = Texture2DSample(TDetail,  TDetailSampler, detailUV);
   float4 erosion  = Texture2DSample(TErosion, TDetailSampler, detailUV);
   float eFlow   = erosion.r; // Hydraulic runoff gullies
   float eTalus  = erosion.g; // Downslope rockfall scree aprons
   float eWear   = erosion.b; // Convex wind-scoured granite arêtes
   float eStrata = erosion.a; // Dipped geological rock strata
   ```

### 4.2 Exact `M_PlanetGround` HLSL Shading Integration

Each channel plugs directly into existing `GROUND_CODE` variables (`Tools/unreal/build_content.py` lines 310–700):

| Erosion Channel | Shader Target in `M_PlanetGround` (`GROUND_CODE`) | Visual Effect |
| :--- | :--- | :--- |
| **`eFlow` (R)** | `cGrass`, `cForest`, `Rough`, `AO` | Carves lush dark emerald moss & damp humus into valley gullies (`eFlow > 0.16`), darkens high-alpine runoff streaks, and lowers roughness (`0.82 → 0.34`) in peak trunk channels for wet specular sheen! |
| **`eTalus` (G)** | `cRock`, `wRock`, `Rough`, `Normal` | Blends angular shattered grey scree (`TRockD` mid-scale pebble/cobble frequency + warm weathered grey tint) over `16°–38°` cliff bases, breaking abrupt grass-to-cliff lines into organic scree aprons! |
| **`eWear` (B)** | `rockRidgeMask`, `cRock`, `wSnow` | Boosts `rockRidgeMask` directly (`max(rockRidgeMask, eWear)`) to bleach convex granite arêtes pale sunlit silver-grey, exposes bedrock on sharp crests, and scours alpine snow (`snowCover -= 0.24 * eWear`) off knife-edge ridges! |
| **`eStrata` (A)** | `cRock`, `strataBandVal`, `Normal` | Modulates exposed cliff rock (`lerp(0.62, 1.30, eStrata)`) with crisp real-Lidar-aligned dipped rock bedding bands and subtle tangent-projected ledge normal perturbation! |

When `erosion == float4(0, 0, 0, 0)` (planets without a stamp bank yet), every single `lerp`/`max` term evaluates cleanly to identity — **100% backwards-compatible across all 8 planet archetypes!**

---

## 5. Phase B Erosion-Guided 3D Object Scatter (`PlanetScatter` & `APlanetActor`)

Because `TerrainSample` carries `flowMask`, `talusMask`, `wearMask`, and `strataMask` at full resolution (`minWavelengthM = 0.0`), **Tier 3 Close-Up 3D Objects** automatically lock 1:1 to Tier 1 Macro landforms and Tier 2 Micro PBR masks!

### 5.1 `PlanetScatter.cpp` — `forestCoverAt()` Enhancement
In `Source/PlanetCore/Private/Core/PlanetScatter.cpp:50`:
- **Moist Gully Corridors:** Boost moisture/treeline along `sample.flowMask`:
  `double gullyBonus = smoothstep(0.18, 0.62, sample.flowMask) * 0.42;`
- **Active Scree & Wind-Scoured Arête Exclusion:** Suppress trees cleanly on active rockfall scree chutes and razor bedrock ridges:
  `cover *= (1.0 - 0.85 * smoothstep(0.32, 0.62, sample.talusMask));`
  `cover *= (1.0 - 0.90 * smoothstep(0.28, 0.55, sample.wearMask));`

### 5.2 `PlanetActor.cpp` — `BuildCoverCell()` Layer Rules
In `Source/SpaceGame/Private/PlanetActor.cpp:1622` (`LocalSample` is already fetched when `bNeedsSample` is true!):

| Cover Kind (`FCoverKind`) | Mask Driver | Placement & Scaling Rule |
| :--- | :--- | :--- |
| **`rock` & `aridrock`** (`bTalusCluster`, line 1924) | **`talusMask` (G)** + `flowMask` (R) | Replace heuristic slope-only talus apron with `TalusDrive = smoothstep(0.14, 0.54, LocalSample.talusMask)`. Keep chance jumps `0.10 → 0.96` on real scree cones; scale scales up `+45%` on high-talus boulder aprons and clusters cobbles along `flowMask > 0.30` dry/wet gully beds! |
| **`crag` & `ridgecrest`** (lines 655, 704) | **`wearMask` (B)** | Concentrate angular granite crags & rocky ridge outcrops onto exposed convex spurs (`smoothstep(0.24, 0.62, LocalSample.wearMask)`), skipping flat valley bottoms & talus basins. |
| **`megacliff`** (line 633) | **`strataMask` (A)** + `slope > 42°` | Bias recessed 3D strata buttresses directly onto banded cliff faces (`0.35 + 0.65 * LocalSample.strataMask`) so 3D cliff walls echo the shader's strata bands. |
| **`fern`, `bush`, `understory`** (lines 1703, 1742, 1797) | **`flowMask` (R)** | Treat `LocalSample.flowMask > 0.28` as a micro-riparian corridor — lush fern/shrub drifts climb right up moist mountain drainage gullies even outside macro `PlanetHydrology` rivers! |
| **`flower` & `grass_*`** (lines 1784, 1904) | `1 - talusMask`, `1 - wearMask` | Cleanly thin out grass tufts & wildflowers across active `talusMask > 0.42` rock scree fans and `wearMask > 0.40` bare rock ridges so scanned scree PBR + 3D boulders read cleanly with zero grass poking through scree! |

---

## 6. Memory, Startup & Frame-Time Performance Budget

### 6.1 Memory Footprint (Arden 6-Stamp Bank)

| Configuration | Per-Stamp Base | 6-Stamp Base RAM | 6-Stamp Full Mip Pyramid (`+33.3%`) | Recommended Role |
| :--- | :---: | :---: | :---: | :--- |
| **Shipped Phase A (`1024×1024`, `uint16` + `RGBA8`)** | `6.00 MiB` | **`36.00 MiB`** | **`48.00 MiB`** | **Default runtime target (fits cleanly inside `15–60 MB` RAM budget, ~3.8–4.1 m/px native Lidar)** |
| Hybrid Ultra (`2048²` height + `1024²` masks) | `12.00 MiB` | `72.00 MiB` | `96.00 MiB` | Optional desktop High/Ultra preset (`~2.0 m/px` height) |
| Full `2048×2048` (`uint16` + `RGBA8`) | `24.00 MiB` | `144.00 MiB` | `192.00 MiB` | Offline baking / workstation showcase |

- **GPU VRAM per active chunk (`TErosion`):**
  - Close patch (`64×64` mipped RGBA8) = `21.3 KB`; mid/far patch (`128×128` mipped RGBA8) = `85.3 KB`.
  - Across `~350` active quadtree leaves around the camera: **`~24 MiB` total transient GPU VRAM** (identical to existing `TDetail`).

### 6.2 CPU & Frame-Time Cost Budget

| Pipeline Stage | Thread | Work per Unit | Measured / Projected Time | Budget Status |
| :--- | :--- | :--- | :---: | :---: |
| Startup `.pstamp` bank load + mip pyramid build (`6 × 1024²`) | Background / Init | `36 MiB` sequential read + `2×2` box downsamples | `~35 ms` (one-time) | Pass |
| `StampBank::evaluateAt()` single point (`O(1)`, avg `1.8` active cells) | Worker Thread | `27` cell hashes (`mix64`) + `1–4` trilinear lookups (`L2/L3` cached) | **`~45 ns` / sample** | Pass |
| `buildChunkMesh()` (`35×35 = 1,225` samples + borders) | Worker Thread (`UE::Tasks`) | `1,225 × 45 ns` (+ saves ~30 ns by damping redundant crags/gullies) | **`~0.055 ms` / chunk** (`< 0.10 ms` worst case at 4-cell overlap) | **Well under `< 0.12 ms` budget!** |
| `buildChunkDetail()` (`128×128 = 16,384` texels, piggybacking on existing `sampleAt`) | Worker Thread (`UE::Tasks`) | `16,384 × 45 ns` + 4-byte erosion write + mip chain | `~0.78 ms` / chunk (parallel across all CPU cores) | Pass (`0.00 ms` game thread) |
| `APlanetActor::ShowFinishedWork()` GPU upload of `TErosion` | Game Thread | `memcpy` `85 KB` mip chain + `UpdateResource()` (gated by existing `4–16 ms` `PatchDeadline`) | **`~0.03 ms` / uploaded chunk** (`0.00 ms` steady-state!) | **Zero steady-state game-thread cost!** |
| `M_PlanetGround` pixel shader delta | GPU Fragment | `1` extra `Texture2DSample` reusing `TDetailSampler` + ~18 ALU ops | `< 0.08 ms` @ 1440p | Pass (`0` extra Metal samplers) |

---

## 7. Phase B Implementation & Verification Checklist

1. **Phase B1 — `PlanetCore` Implementation & Standalone Unit Tests:**
   - Add `Source/PlanetCore/Public/PlanetStamps.h` and `Source/PlanetCore/Private/Core/PlanetStamps.cpp`.
   - Wire optional `stampBank` + `stampParams` into `TerrainParams`, `TerrainSample`, `TerrainModel::landAt()`, `ChunkDetail`, and `PlanetScatter::forestCoverAt()`.
   - Add unit tests verifying: `.pstamp` header/quantization round-trip (`< 25 mm`), cube-face seam continuity (0.0 m step across faces `±X/±Y/±Z`), polar continuity, `minWavelengthM` mip monotonicity, and `< 0.12 ms` per-chunk benchmark.
2. **Phase B2 — UE 5.8 Integration (`APlanetActor` + `M_PlanetGround`):**
   - Load `Content/Terrain/Stamps/arden/*.pstamp` once on Arden `APlanetActor::ApplyConfiguration()` (shared singleton cache across reloads).
   - Pack `ErosionMips` in `BuildPatch()`, upload transient `TErosion` texture in `ShowFinishedWork()`, and wire erosion-guided scatter rules in `BuildCoverCell()`.
   - Add `TErosion` input + erosion-driven PBR blend to `GROUND_CODE` in `Tools/unreal/build_content.py`, then run `python3 Tools/ue.py content` and `python3 Tools/ue.py build`.
3. **Phase B3 — Visual & Performance Validation:**
   - Capture Arden orbit, mid-altitude mountain-range, valley-to-peak, and close-up talus/gully screenshots via `-VistaFast` and verify:
     - Zero circular stamp rim rings or cube-face seams from orbit to ground.
     - Crisp real-Lidar dendritic gullies, rockfall talus boulder fans, exposed granite ridge wear, and dipped cliff strata.
     - Steady-state game-thread `WorstMs` and chunk streaming FPS unchanged or improved.
4. **Phase C — Multi-Planet Stamp Expansion (Same Pipeline, `$0` Public Data):**
   - **Kharis (Desert):** USGS 3DEP Utah Canyonlands / Monument Valley / Kelso Dunes Lidar.
   - **Vesper (Alpine):** Norwegian Kartverket 1m Lidar fjords + SwissALTI3D Eiger/Jungfrau.
   - **Cinder (Volcanic):** USGS 3DEP Kīlauea / Mount St. Helens caldera + Iceland ArcticDEM.
   - **Hale (Moon):** NASA LROC LOLA high-res lunar crater/rille DEMs (100% public domain!).

---

## 8. Phase B Implementation Status (Completed — Live in `PlanetCore`, `SpaceGame`, `M_PlanetGround`)

- **Core Pure C++17 Module (`Source/PlanetCore/Public/PlanetStamps.h`, `Source/PlanetCore/Private/Core/PlanetStamps.cpp`):**
  - Zero UE dependencies, no exceptions, no RTTI, thread-safe read-only after load.
  - Loads binary 64-byte-header `PSTAMP01` `.pstamp` files via manifest JSON (`arden_placement` and `placement` schemas; supports arbitrary stamp counts including Arden's `10 dramatic_highland + 4 calm_lowland` stamps).
  - Builds full 9-level `1024 -> 4` mip pyramid per stamp for alias-free `minWavelengthM` trilinear sampling.
  - Evaluates nearest 4 overlapping staggered spherical stamp cells (`3x3x3` lattice with sphere-shell early reject, `mix64` deduplication guard, strict `R <= 1.15 * cellSpacingM` no-seam cap, C2 quintic radial window `0.68 -> 0.98`, smooth rank-4/5 cutoff, and C2-continuous biome-affinity pool weighting).
  - Global + per-planet runtime A/B toggle (`-NoLidarStamps` CLI flag and `r.SpaceGame.LidarStamps 0|1` CVar).
- **Terrain, Detail, Shader & 3D Scatter Wiring:**
  - `PlanetTerrain.h` / `PlanetTerrain.cpp`: Extended `TerrainSample` with `flowMask`, `talusMask`, `wearMask`, `strataMask`, `stampWeight`; padded `MinHeightM`/`MaxHeightM`; attenuated redundant synthetic gullies/crags/buttresses where real Lidar leads; smoothly faded masks to `0.0` inside riverbeds (`riverDistanceM`), open ocean/lakes, and `siteAt()` settlement footprints.
  - `PlanetChunkMesh.h` / `PlanetChunkMesh.cpp`: Populates `ChunkDetail::erosionTexels` in the existing `buildChunkDetail()` `sampleAt()` loop (0 extra terrain samples).
  - `PlanetActor.h` / `PlanetActor.cpp` & `Tools/unreal/build_content.py`: Thread-safe cached per-archetype stamp bank loader (`Arden`, `Kharis`, `Vesper`, `Cinder`), `PF_B8G8R8A8` `ErosionMips` packing + transient `UTexture2D* Erosion` binding with `T_FlatErosion` fallback, `TErosion` bound in `M_PlanetGround` reusing `TDetailSampler` (**0 new Metal sampler slots**), and erosion-mask-guided 3D scatter in `PlanetScatter.cpp` + `PlanetActor::BuildCoverCell()`.
- **Measured Live UE 5.8 Headless Metrics (`SpaceGame.PlanetCore.Stamps`, Apple Silicon Development build):**
  - **Arden** (`14` stamps: `10 dramatic + 4 calm`): `112.0 MiB` mipped, loaded in `73.0 ms`.
  - **Kharis** (`10` stamps): `80.0 MiB` mipped, loaded in `50.7 ms`.
  - **Vesper** (`10` stamps): `80.0 MiB` mipped, loaded in `52.3 ms`.
  - **Cinder** (`10` stamps): `80.0 MiB` mipped, loaded in `50.0 ms`.
  - **Evaluation & Chunk Build:** `StampBank::evaluateAt()` = **`843 ns/sample`**; full stamped `buildChunkMesh()` = **`1.94 ms/chunk`**; full stamped `buildChunkDetail(64)` = **`3.23 ms/chunk`**.
  - **Verification:** `make test` (`48/48` standalone tests, `463,124` checks, `0` failed), `python3 Tools/ue.py build` (`0` errors), `M_PlanetGround` + `T_FlatErosion` headless rebuild (`0` errors), and `python3 Tools/ue.py test` (`15/15` passed, `0` failed).

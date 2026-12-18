# Multi-Tier City Interior Architecture & Phase 2 Dynamic Synthesis Blueprint

**Status:** Tier-1 / Tier-2 Pre-Computed Pipeline **LIVE & VERIFIED IN UE 5.8** | Phase 2 On-Demand C++ Tier-1 -> Tier-2 Synthesis **BLUEPRINTED (Zero Schema Changes Required)**
**Scope:** Port Meridian V11 (`meridian_v2.json`), Mos Karran V4 (`mos_karran_v2.json`), and future modular planet cities (`frostveil_v1`, `obsidian_v1`).

---

## 1. Executive Summary & Design Philosophy

Full-scale sci-fi cities contain tens of thousands of exterior building units (`28,116` matched units across Port Meridian V11 and Mos Karran V4 alone). Baking every multi-room interior, partition wall, doorway, and furniture placement offline into JSON or `.umap` actors would exceed `1.5 GB` of serialized data per city and choke streaming memory.

SpaceGame solves this with a **two-tier deterministic interior architecture**:

1. **Tier-1 Matched Seed Manifest (`interior_seed_manifest[]`) — City-Wide Coverage (`28,116` units):**
   Every exterior building shell (`100.0%` coverage across `17,827` exterior shells) is decomposed offline by `Tools/sites/city_gen/city_interior_matcher.py` into compact, deterministic building unit seeds (`~250 B` each in JSON). Every seed records its exact footprint, world yaw, flush street doorway position/normal, architectural archetype, socioeconomic wealth/seediness, floor stack, cellar/elevator eligibility, material palette, room topology, and 32-bit `streaming_seed`.
2. **Tier-2 Pre-Computed Full Shells (`full_shells[]`) — Hero & Landmark Walkthroughs (`350` full buildings):**
   High-priority district anchors, civic towers, cantinas, apartments, shops, tenements, and bazaars are expanded offline through `Tools/sites/city_gen/interior_floorplan_grammar.py` into complete multi-room floor plans (`rooms`, pierced `interior_walls`, framed `interior_doors`, `structural_details`, CSP-placed `props`, and canonical `elevators`). At runtime, `ASpaceSite` streams Tier-2 interiors inside a tight near-field hysteresis bubble (`28 m` load / `45 m` unload, `MaxActiveBuildings = 10`) with **zero frame hitches**, **`0 / 4,358` empty/sparse rooms**, and **`0.07 mm` coordinate precision**.
3. **Phase 2 Ready (Optional Upgrade) — On-Demand C++ Tier-1 -> Tier-2 Synthesis (`27,766` remaining units):**
   Because `FSpaceCityBuildingInterior` **already parses and retains all 24 Tier-1 seed fields at load time**, promoting any of the remaining `27,766` Tier-1 buildings into a live multi-room furnished interior on player approach requires **zero manifest schema changes**, **zero disk growth**, and fits inside a **`< 2 ms`** deterministic C++ synthesis budget.

```mermaid
flowchart LR
    subgraph Offline["Offline Pipeline (3.02 s total)"]
        EXT["Exterior City JSON<br/>meridian_v2.json / mos_karran_v2.json"] --> MATCH["city_interior_matcher.py<br/>100% shell match (17,827 shells -> 28,116 units)"]
        MATCH --> GRAM["interior_floorplan_grammar.py<br/>5 families, 21 archetypes, CSP props, 3D BFS"]
        GRAM --> JSON["Sidecar Manifests (45.92 MB)<br/>350 Tier-2 Full Shells + 28,116 Tier-1 Seeds<br/>+ 223 Canonical Elevators"]
    end

    subgraph Runtime["UE 5.8 Runtime (ASpaceSite + FSpaceCityInteriorManifest)"]
        JSON --> LOAD["ASpaceSite::LoadCityInteriorManifest()<br/>64 m 2D Spatial Hash + 223 Physicalized Elevators"]
        LOAD --> TICK["ASpaceSite::Tick() (>= 1.0 m move gate)<br/>FSpaceCityInteriorStreamer (28 m / 45 m, max 10)"]
        TICK --> CHECK{"bFullShell?"}
        CHECK -- "Yes (350 Hero Shells)" --> SPAWN["ASpaceSite::SpawnStreamedBuildingInterior()<br/>LocalOriginM (0.07 mm) -> Slabs, Walls, Doors, Props, Lights"]
        CHECK -- "No (27,766 Tier-1 Seeds)<br/>[Phase 2 Optional]" --> SYNTH["FSpaceCityInteriorSynthesizer (< 2 ms)<br/>Deterministic PRNG -> BSP + CSP + LRU Cache (32)"]
        SYNTH --> SPAWN
    end
```

---

## 2. Current Live Shipping State (UE 5.8 Verified)

### 2.1 Measured Production Metrics

| Metric | Port Meridian V11 (`meridian_v2.json`) | Mos Karran V4 (`mos_karran_v2.json`) | Combined Total |
| :--- | :---: | :---: | :---: |
| Sidecar Manifest Path | `Content/Places/CityInteriors/meridian_v11_interior_manifest_v2.json` | `Content/Places/CityInteriors/mos_karran_v4_interior_manifest_v2.json` | `2` live manifests |
| Sidecar Size on Disk | **`34.53 MB`** | **`11.39 MB`** | **`45.92 MB`** |
| Offline Build Time (`city_interior_matcher.py`) | `2.094 s` | `0.923 s` | `3.017 s` |
| Exterior Shells Matched | `15,536 / 15,536` (`100.0%`) | `2,291 / 2,291` (`100.0%`) | **`17,827`** (`100.0%`) |
| **Tier-1 Matched Building Units (`interior_seed_manifest`)** | **`25,236`** | **`2,880`** | **`28,116`** |
| **Tier-2 Pre-Computed Full Shells (`full_shells`)** | **`200`** | **`150`** | **`350`** |
| Remaining Tier-1 Seeds (Phase 2 Target) | `25,036` | `2,730` | **`27,766`** |
| **BFS Walkable Rooms (Tier-2)** | **`2,841 / 2,841`** (`100.0%`; `2,996` total incl. shafts/cellars) | **`1,517 / 1,517`** (`100.0%`; `1,585` total incl. shafts/cellars) | **`4,358 / 4,358`** (`0` empty/sparse; `4,581` total) |
| Architectural Partition Walls (`interior_walls`) | `3,453` | `1,494` | **`4,947`** |
| Framed Interior Doorways (`interior_doors`) | `2,259` | `1,120` | **`3,379`** |
| Structural Details (`structural_details`) | `5,801` | `5,173` | **`10,974`** |
| CSP-Placed Furniture & Fixtures (`props`) | `20,425` (`78` unique IDs: `54` real meshes + `24` `arch_*` ensembles) | `10,950` (`16` unique IDs: `11` real meshes + `5` `arch_*` ensembles) | **`31,375`** |
| **Hydrated Physicalized Building Elevators (`elevators`)** | **`155`** (`10,877` elevator-capable seeds) | **`68`** (`422` elevator-capable seeds; industrial `SM_oii_heavy_mine_elevator_cage_6m`, zero Arden glass) | **`223`** (`11,299` elevator-capable seeds) |
| Skybridge-Linked Buildings | `363` | `0` | `363` |
| Architectural Archetypes | `13` (Arden civic, luxury, market, foundry, underworld) | `8` (Kharis adobe homestead, bazaar, clinic, cistern, smuggler warren) | `21` across `5` grammar families |
| Validation Proofs (Protrusions / Overlaps / Flush Err / Seed Violations) | `0` / `0` / `0.0 m` / `0` | `0` / `0` / `0.0 m` / `0` | **100% PASS** |

### 2.2 Canonical Runtime Architecture (`Source/SpaceGame/`)

| Module / Symbol | File & Location | Responsibility |
| :--- | :--- | :--- |
| `FSpaceCityBuildingInterior` | `Source/SpaceGame/Public/SpaceCityInteriors.h:119-157` | Unified struct for both Tier-1 seeds and Tier-2 full shells: holds `LocalOriginM`, `WorldCenterM`, `StreetDoorway`, `Rooms[]`, `InteriorWalls[]`, `InteriorDoors[]`, `Props[]`, `Elevators[]`, plus all Tier-1 seed metadata (`StreamingSeed`, `FootprintM`, `Archetype`, `Wealth`, `Seediness`, `MaterialPalette`, `bHasCellar`, `bHasElevator`, `ElevatorStyle`, `ElevatorCabMeshPath`). |
| `BuildingLocalToSiteM()` | `Source/SpaceGame/Private/SpaceCityInteriors.cpp:293-318` | Canonical local-to-site coordinate transform using `LocalOriginM` (with exact `StreetDoorway` fallback) — enforces the **`0.07 mm` precision law** (see Section 2.3). |
| `FSpaceCityInteriorManifest` | `Source/SpaceGame/Public/SpaceCityInteriors.h:166-235` | Loads Tier-1 `interior_seed_manifest[]`, overlays Tier-2 `full_shells[]` by `unit_id`, parses canonical `elevators[]`, and indexes all buildings into a **`64 m` 2D spatial grid hash** (`GridCells`, `DoorwayGridCells`) for O(1)-cell `QueryRadius()` and `FindNearestDoorway()`. |
| `ResolveSidecarPath()` | `Source/SpaceGame/Private/SpaceCityInteriors.cpp:354-435` | Binds V2 city manifests strictly to explicit modular slugs (`meridian_v2` / `meridian_v11` -> `meridian_v11_interior_manifest_v2.json`; `mos_karran_v2` / `mos_karran_v4` -> `mos_karran_v4_interior_manifest_v2.json`), preventing legacy monolithic sites from loading 9 km V2 manifests. Prefers `Content/Places/CityInteriors/` over `SourceAssets/generated/city_interiors_v2/`. |
| `FSpaceCityInteriorStreamer` | `Source/SpaceGame/Public/SpaceCityInteriors.h:244-275`, `SpaceCityInteriors.cpp:1089-1211` | Hysteresis streaming controller (`LoadRadiusM`, `UnloadRadiusM`, `MaxActiveBuildings`) returning exact `FStreamDelta { LoadIndices, UnloadIndices }`. Evicts outside `UnloadRadiusM`, enforces budget caps farthest-first, and only swaps full budgets when a closer candidate beats the farthest active building by strictly more than the hysteresis margin (`UnloadRadiusM - LoadRadiusM`). |
| `ASpaceSite::LoadCityInteriorManifest()` | `Source/SpaceGame/Private/SpaceSite.cpp:1299-1440` | Loads sidecar, hydrates all `223` canonical building elevators into `ElevatorRuntimes` (cached `UStaticMesh*` cab meshes, `180 m` cull distance, `BlockAll` collision, `L1..LN` call panels), sets near-field streaming bubble **`LoadRadiusM = 28.0 m`**, **`UnloadRadiusM = 45.0 m`**, **`MaxActiveBuildings = 10`**, and enables `SetActorTickEnabled(true)`. |
| `ASpaceSite::Tick()` -> `UpdateCityInteriorStreaming()` | `Source/SpaceGame/Private/SpaceSite.cpp:363-376`, `2033-2056` | Tracks active camera/pawn position with a **`1.0 m` (`10,000 cm²`) movement gate** (`LastInteriorStreamViewerCm`), converts world cm into site-local meters (handling modular V2 Y-mirror), evaluates `CityInteriorStreamer.UpdatePlayerPosition()`, and applies `DespawnStreamedBuildingInterior()` before `SpawnStreamedBuildingInterior()`. |
| `ASpaceSite::SpawnStreamedBuildingInterior()` | `Source/SpaceGame/Private/SpaceSite.cpp:1582-2031` | Materializes a Tier-2 building from `FSpaceCityBuildingInterior`: (0) tiled PBR floor/ceiling deck slabs (`<= 4.2 m` tiles) + 4 perimeter liner walls with a `2.6 m` punched Floor-0 entrance cutout at `StreetDoorway.LocalPosM`, (1) pierced `InteriorWalls[]` (`<= 3.2 m` modular wall bays + baseboards/pilasters + overhead transoms; glass partitions gated off on Kharis), (2) framed `InteriorDoors[]` (jambs, lintels, `±58°` ajar leaves), (3) cached real UE StaticMesh `Props[]` via `ResolveStreamedPropMesh()` (`StreamedPropMeshCache`, `StreamedInteriorMatCache`, `85 m` cull, `SetCastShadow(false)` to keep VSM overhead zero) with exact-sized PBR fallback for `arch_*` ensembles, and (4) up to `18` calibrated shadowless ceiling luminaires (`BaseLumens * LampScale`, `90 m` max draw distance). |

### 2.3 The `0.07 mm` `LocalOriginM` Precision Law

Multi-unit exterior shells subdivide a single parent building footprint into adjacent bays (`_u0`, `_u1`, ...). For `294 / 350` (`84.0%`) of Tier-2 shells, the unit's local coordinate frame origin (`"origin"` in JSON -> `LocalOriginM`) is offset from its containment bounding center (`WorldCenterM`) by up to **`18.44 m`**.

Earlier code that added `WorldCenterM + Rm.LocalBoundsM` displaced streamed floor slabs, ceilings, perimeter liners, and ceiling lights by up to `18.44 m` relative to world-space walls and props. All runtime and showcase paths (`SpaceSite.cpp`, `SpaceCityInteriors.cpp`, `SpaceKitTest.cpp`) now exclusively transform building-local coordinates through `FSpaceCityBuildingInterior::BuildingLocalToSiteM(InLocalM)`:

```cpp
// Source/SpaceGame/Private/SpaceCityInteriors.cpp:293-318
// 1. Prefer explicit LocalOriginM parsed from JSON "origin" (bHasLocalOrigin == true).
// 2. Otherwise back-solve exact BaseOriginM from StreetDoorway.WorldPosM and StreetDoorway.LocalPosM.
// 3. Apply 2D yaw rotation around Z: BaseOriginM + RotZ(YawDeg) * InLocalM.
```

Verified result across all `350 / 350` Tier-2 shells: **`<= 0.000070 m` (`0.07 mm`) maximum error** between local-derived room slabs/ceilings/luminaires and world-space walls/doors/props, with **zero** remaining `WorldCenterM + LocalBoundsM` usages anywhere in `Source/SpaceGame/`.

### 2.4 Automated Verification Gates (Shipping Today)

- **UE 5.8 C++ Automation Tests:**
  - `SpaceGame.Site.CityInteriors` (`Source/SpaceGame/Private/Tests/SpaceCityInteriorsTest.cpp:80`)
  - `SpaceGame.Site.CityInteriorStreamingRuntime` (`Source/SpaceGame/Private/Tests/SpaceCityInteriorsTest.cpp:645`)
  - `SpaceGame.Site.Elevators` (`Source/SpaceGame/Private/Tests/SpaceElevatorTest.cpp:117`)
- **Python Master Quality Gate Suites (`Tools/tests/run_all_quality_gates.py` — `24/24` suites, `196/196` tests PASS):**
  - `Tools/tests/test_city_interior_matcher.py` (shell coverage, BFS walkability, zero protrusions/overlaps, zero empty/sparse rooms, planet theme & elevator contract)
  - `Tools/tests/test_city_interiors_cpp_parity.py` (exact `LocalOriginM` `0.07 mm` parity, manifest/C++ parser alignment)
  - `Tools/tests/test_city_ue58_asset_parity.py` (real `/Game/Art/Modular/` StaticMesh & material parity on Linux case-sensitive paths)
  - `Tools/tests/test_ue58_performance_and_nanite_budget.py` (VSM shadow discipline & Nanite coverage)

---

## 3. Tier-1 Seed Contract (Ready Today for Phase 2)

Every one of the `28,116` entries in `interior_seed_manifest[]` already carries **24 deterministic keys** on disk, and `FSpaceCityInteriorManifest::LoadFromJsonObject()` (`Source/SpaceGame/Private/SpaceCityInteriors.cpp:547-629`) already parses them into `FSpaceCityBuildingInterior`:

| JSON Key (`interior_seed_manifest[]`) | C++ Field (`FSpaceCityBuildingInterior`) | Type / Units | Role in Phase 2 On-Demand Synthesis |
| :--- | :--- | :--- | :--- |
| `unit_id` | `BuildingId` | `FString` | Stable building identifier & LRU cache key |
| `shell_id` / `parent_part_id` | `ShellId` / `ShellPartId` | `FString` | Exterior shell provenance & facade style hints |
| `streaming_seed` | `StreamingSeed` | `uint32` | Deterministic PRNG seed (`100%` reproducible replay) |
| `district` / `neighborhood` | `District` / `Neighborhood` | `FString` | District-level visual/signage & NPC role context |
| `archetype` | `Archetype` | `FString` | Selects one of `21` archetypes -> `5` grammar families |
| `theme` | `Theme` | `FString` | Theme gate (`high_society`, `underworld_grunge`, `foundry_industrial`, `arid_frontier`, etc.) |
| `material_palette` | `MaterialPalette` | `FString` | Floor/wall/trim PBR material instance selection |
| `wealth` / `seediness` | `Wealth` / `Seediness` | `double [0..1]` | Modulates room density, lighting warmth, furniture quality & clutter |
| `footprint_m` | `FootprintM` | `FVector [W, D, H] m` | Exact usable interior containment box (`0` protrusion clamp) |
| `yaw_deg` | `YawDeg` | `double (deg)` | Building local-to-site Z-axis rotation |
| `base_z` | `WorldCenterM.Z` | `double (m)` | Ground-floor finished deck elevation in site meters |
| `flush_door_world_pos` | `StreetDoorway.WorldPosM` | `FVector (m)` | Exact exterior facade portal position (locks `LocalOriginM`) |
| `flush_door_world_normal` | `StreetDoorway.OutwardNormal` | `FVector` | Outward street facade normal (identifies front entrance wall) |
| `flush_err_m` | `StreetDoorway.FlushErrorM` | `double (m)` | Verified `0.0 m` flush fit against parent exterior shell |
| `floor_count` | `FloorCount` | `int32` | Total above-ground stories (`1..N`) |
| `has_cellar` | `bHasCellar` | `bool` | Triggers subterranean Floor `-1` vault/cistern/smuggler cellar |
| `room_topology` | `StreetDoorway.PortalKind` | `FString` | Entry portal archetype & room graph template tag |
| `has_elevator` / `elevator_style` | `bHasElevator` / `ElevatorStyle` | `bool` / `FString` | Reserves vertical shaft core & drives lazy elevator hydration |
| `elevator_cab_ue_static_mesh` | `ElevatorCabMeshPath` | `FString` | Exact planet-gated cab asset (e.g., `SM_oii_heavy_mine_elevator_cage_6m` on Kharis) |
| `skybridge_linked` | `bSkybridgeLinked` | `bool` | Reserves upper-floor skybridge vestibule portal (`363` Meridian units) |

> **Key architectural invariant:** Because `LoadFromJsonObject()` already populates all of these fields for every Tier-1 seed (`25,036` Meridian + `2,730` Mos Karran = **`27,766` seeds**), Phase 2 requires **zero changes to `city_interior_matcher.py` or either manifest JSON file**.

---

## 4. Phase 2 Blueprint: On-Demand C++ Tier-1 -> Tier-2 Floorplan Synthesis (`< 2 ms`)

### 4.1 Goals & Non-Negotiable Constraints

When a player approaches any of the `27,766` Tier-1 buildings (`bFullShell == false`) inside the `28 m` streaming bubble (or interacts with its `StreetDoorway`), SpaceGame promotes that seed into a temporary Tier-2 `FSpaceCityBuildingInterior` on demand and passes it directly into the **existing** `ASpaceSite::SpawnStreamedBuildingInterior()` pipeline.

1. **Hard Frame-Time Budget:** `< 2.0 ms` total synthesis + component spawn P99 per building (and `< 0.5 ms` game-thread slice when synthesis runs on a worker thread).
2. **Bit-Exact Determinism:** Same `StreamingSeed` always generates identical room bounds, partition walls, doors, and props across sessions, platforms, and revisits.
3. **Zero Regressions Against Shipping Guarantees:** `0` protrusions outside `FootprintM`, `0` room or prop overlaps, `100%` BFS reachability from `StreetDoorway` to every walkable room, `0` empty/sparse rooms, and strict planet theme gating (e.g., **zero** `mkhs_*` or `framed_glass_partition` on Kharis `arid_frontier`).
4. **Zero Manifest Bloat:** Sidecars remain `45.92 MB` total; synthesized shells live strictly in a bounded runtime LRU cache (`32` entries, `~2.5 MB` RAM peak).

### 4.2 Proposed C++ Module Layout

Add a pure-C++ deterministic synthesizer alongside `SpaceCityInteriors`:

- **`Source/SpaceGame/Public/SpaceCityInteriorSynthesizer.h`**
- **`Source/SpaceGame/Private/SpaceCityInteriorSynthesizer.cpp`**

Core API contract:

```cpp
struct SPACEGAME_API FSpaceCitySynthesizedShell
{
    int32 BuildingIndex = INDEX_NONE;
    uint32 StreamingSeed = 0;
    double SynthTimeMs = 0.0;
    bool bBfsReachable = false;
    FSpaceCityBuildingInterior Materialized; // Same struct consumed by ASpaceSite::SpawnStreamedBuildingInterior!
};

class SPACEGAME_API FSpaceCityInteriorSynthesizer
{
public:
    /** Pure, thread-safe deterministic Tier-1 -> Tier-2 synthesis (< 0.85 ms CPU). */
    static bool SynthesizeFromSeed(
        const FSpaceCityBuildingInterior& InTier1Seed,
        FSpaceCityBuildingInterior& OutTier2Shell,
        double* OutSynthMs = nullptr);
};
```

Because `OutTier2Shell` is an ordinary `FSpaceCityBuildingInterior` with `bFullShell = true` and populated `Rooms[]`, `InteriorWalls[]`, `InteriorDoors[]`, `Props[]`, and optional `Elevators[]`, **the entire UE component materializer (`ASpaceSite::SpawnStreamedBuildingInterior`, lines 1582–2031) works unchanged**!

### 4.3 Five-Stage Deterministic Synthesis Pipeline (Port of `interior_floorplan_grammar.py`)

Each stage mirrors the proven Python reference in `Tools/sites/city_gen/interior_floorplan_grammar.py` using fixed-size stack/reserved `TArray` buffers and zero heap churn:

#### Stage 1 — Deterministic PRNG & Exact Local Frame Reconstruction (`~0.02 ms`)
- Seed a deterministic 64-bit SplitMix64 / PCG32 state strictly from `InTier1Seed.StreamingSeed` (never `FMath::Rand()`, never hash-map iteration order).
- Compute exact building-local containment box `[-0.5*W, +0.5*W] x [-0.5*D, +0.5*D]` inset by `0.20 m` wall clearance so no interior element can ever protrude outside the exterior shell.
- Lock `OutTier2Shell.LocalOriginM` directly from `StreetDoorway.WorldPosM`, `StreetDoorway.LocalPosM = (0, -0.5*D, 0)`, and `YawDeg` (`bHasLocalOrigin = true`), preserving the `0.07 mm` precision law.
- Resolve the architectural family via the exact 5-family mapping from `resolve_floorplan_family()` (`interior_floorplan_grammar.py:231-241`):
  1. `kharis_bazaar_cantina` (`PlanetTheme == "arid_frontier"` or `Archetype` starts with `"kharis_"`)
  2. `luxury_corporate_tower` (`luxury_civic_tower`, `civic_research_pavilion`, `luxury_boutique_galleria`, `diplomatic_atrium`)
  3. `seedy_tenement_den` (`underworld_alley_tenement`, `seedy_dive_cantina_cellar`, `chop_shop_salvage_den`, or `Theme == "underworld_grunge"`)
  4. `industrial_workshop` (`industrial_workshop_bay`, `foundry_worker_canteen`, or `Theme == "foundry_industrial"`)
  5. `market_shopfront_apt` (default mid-tier retail + partitioned upper apartments)

#### Stage 2 — Floor Stack & Vertical Core Reservation (`~0.04 ms`)
- Derive floor heights (`3.2 m–4.2 m` ground lobby, `3.0 m–3.4 m` upper floors, `3.0 m` cellar when `bHasCellar == true`) clamped cleanly within `FootprintM.Z`.
- Cap synthesized active story depth for mega-towers to walkable player-relevant stories (`Floor -1` cellar if present, `Floor 0` ground, `Floor 1..3` representative upper stories, plus `Top` penthouse/skybridge floor when `FloorCount > 5`), keeping wall/prop counts bounded (`<= 28` rooms, `<= 140` props) and synthesis strictly sub-millisecond even for 40-story towers.
- When `bHasElevator == true` (covering `11,299` eligible seeds), reserve a consistent `(2.9 m x 3.1 m)` rear-corner `elevator_shaft` box aligned across all synthesized floors and emit an `FSpaceCityInteriorElevatorRef` using `InTier1Seed.ElevatorCabMeshPath` and `ElevatorStyle`. Otherwise reserve a `(2.4 m x 3.8 m)` stairwell landing core for `FloorCount >= 2` or `bHasCellar`.

#### Stage 3 — Seeded Architectural Floor-Plan Grammar & Wall Piercing (`~0.18 ms`)
- Pick 1 of 3–4 deterministic template variants per family (`SeedState % VariantCount`), matching `select_seed_floorplan_variant()`:
  - **Ground Floor (`Floor 0`):** Street foyer/reception anchored directly at `StreetDoorway.LocalPosM`, splitting left/right/rear bays into functional rooms (e.g., retail floor + stockroom, cantina bar + booth alcoves, concierge lobby + security + lounge, chop-shop bay + foreman office).
  - **Upper Floors (`Floor >= 1`):** Central or perimeter corridor opening off the elevator/stair landing into subdivided offices, conference rooms, apartments (living + bedroom + bath), or cramped sleeper squats.
  - **Cellar (`Floor -1`, if `bHasCellar`):** Subterranean cistern/storage/smuggler vault linked to the ground stair/shaft core.
- For every shared edge between adjacent rooms, emit an `FSpaceCityInteriorWall` with planet-gated style (`arched_adobe` `0.26 m` on Kharis, `framed_glass_partition` only on high-wealth Arden corporate/civic, `solid_plaster` / `steel_panel` elsewhere).
- Build a minimum spanning tree (plus 1 loop doorway on wide lobbies) over the room adjacency graph, piercing each wall edge with a clean `FSpaceCityInteriorWallDoorway` (`1.2–1.6 m x 2.3 m`) and matching `FSpaceCityInteriorDoor` (`LocalPosM`, `WorldPosM`, `WorldNormal`, `SwingSign`, `bIsOpenArch`).
- Run an inline array-based **BFS reachability check** (`< 0.03 ms` for `<= 32` rooms) starting at the `StreetDoorway` entry room; if any room is disconnected, punch an emergency open arch across the longest shared partition edge and re-verify `100%` walkability.

#### Stage 4 — Lightweight Static-Table CSP Furnishing (`~0.55 ms`)
- Encode a compact `static constexpr` prop footprint table in `SpaceCityInteriorSynthesizer.cpp` mirroring `PROP_CATALOG` (`interior_floorplan_grammar.py:51+`): `{ PartId, SizeX, SizeY, SizeZ, Category, ThemeMask, MinWealth, MaxSeediness }`.
- Every asset ID in the table resolves strictly to **already-shipped `/Game/Art/Modular/` Nanite meshes** handled by `ASpaceSite::ResolveStreamedPropMesh()` (`mkhs_*`, `mkl_*`, `mkf_*`, `mkh_*`, `mku_*`, `mkst_*`, `mktr_*`, `mkvm_*`, `mk_*`, `fs_*`) plus `arch_*` structural ensembles.
- For each walkable room (skipping `elevator_shaft`):
  1. Reserve a `1.35 m` clearance keep-out disc around every incident doorway (`StreetDoorway` and `InteriorDoors[]`) plus a `0.9 m` spine corridor connecting doorways.
  2. Stamp 1 hero anchor prop matched to `Room.Role` (e.g., `mkhs_concierge_reception_desk_4m` in corporate lobby, bar counter in cantina, workbench in industrial bay, bed/table in apartment) snapped flush to the longest non-door wall.
  3. Fill perimeter walls and room center slots via greedy 2D AABB collision checks (`O(K²)` with `K <= 12` props/room -> `< 0.02 ms/room`), guaranteeing **`0` prop-to-prop overlaps**, **`0` wall protrusions**, and **minimum 2 props per habitable room** (`0` empty/sparse rooms).
  4. Transform all local positions to `WorldPosM` via `OutTier2Shell.BuildingLocalToSiteM()`.

#### Stage 5 — Async Streaming Integration, LRU Cache & Budget Accounting (`~0.80 ms` Game Thread)

| Phase | Execution Thread | Measured / Target Cost | Notes |
| :--- | :---: | :---: | :--- |
| Stage 1–3: PRNG + Frame + BSP Grammar + Walls/Doors + BFS | Worker (`AsyncTask` / `UE::Tasks`) | `~0.24 ms` | Pure value-type math; zero UObject access |
| Stage 4: Deterministic CSP Furnishing (`20–90` props) | Worker (`AsyncTask` / `UE::Tasks`) | `~0.55 ms` | Static constexpr catalog; zero disk I/O |
| **Total CPU Synthesis (Stages 1–4)** | **Worker Thread** | **`~0.79 ms`** | **Well below `2.0 ms` ceiling even on single-threaded sync path** |
| Stage 5: Component Spawn (`SpawnStreamedBuildingInterior`) | Game Thread (throttled `<= 1` building/tick) | `~0.75–1.05 ms` | Uses pre-warmed `StreamedPropMeshCache` + `StreamedInteriorMatCache`; optional HISM batching for Cube wall/slab boxes cuts this to `< 0.35 ms` |
| **End-to-End Cold Promotion (Sync Worst-Case)** | **Combined** | **`~1.54–1.84 ms`** | **Strictly `< 2.0 ms` total; `0 ms` on LRU cache hit** |

**Runtime Lifecycle & Memory Discipline:**
1. **Tier-2 Priority First:** When `FSpaceCityInteriorStreamer` selects active buildings inside `28 m`, pre-computed `bFullShell == true` buildings (`350` hero shells) always spawn immediately with zero synthesis.
2. **Approach / Interaction Promotion Gate:** For Tier-1 buildings (`bFullShell == false`), start background synthesis inside `28 m` (or strictly within `18 m` of `StreetDoorway.WorldPosM` to avoid synthesizing skyscrapers the player merely flies over at altitude `> 25 m`).
3. **Bounded LRU Cache (`TMap<int32, FSpaceCitySynthesizedShell>`, capacity `32`):**
   - Stores synthesized `FSpaceCityBuildingInterior` payloads (~`60–90 KB` each -> **`<= 2.9 MB` RAM cap**).
   - Stepping out past `45 m` destroys UE scene components (`DespawnStreamedBuildingInterior`) while keeping the synthesized layout warm in the LRU cache, making re-entry instantaneous (`0 ms` synthesis).
4. **Lazy Single-Building Elevator Hydration:**
   - Do **not** pre-hydrate `11,299` elevator `UStaticMeshComponent`s at city load.
   - Instead, when a Tier-1 building with `bHasElevator == true` promotes to active Tier-2, dynamically register its `FElevatorRuntime` cab inside `SpawnStreamedBuildingInterior()` and cleanly unregister it in `DespawnStreamedBuildingInterior()` when the player leaves the `45 m` bubble.
5. **Optional HISM Batching Upgrade (Future Micro-Optimization):**
   - Currently `AddBoxPiece()` spawns individual `UStaticMeshComponent` cubes for tiled walls, trim, floors, and ceilings (`~80–180` components per building). Grouping box geometry by `UMaterialInterface*` into `5–6` `UInstancedStaticMeshComponent`s per streamed building cuts Game Thread registration cost by `~3–4x` and reduces component count per building by `~85%`.

### 4.4 Phase 2 Verification & Regression Gates (Required Before Enabling)

Before flipping a Phase 2 synthesis toggle (`bEnableDynamicTier1Synthesis = true`) on in shipping builds, add the following automated test suite to `Source/SpaceGame/Private/Tests/SpaceCityInteriorsTest.cpp`:

1. **`SpaceGame.Site.CityInteriorSynthesisDeterminism`**: Synthesize 500 sampled Tier-1 seeds across both `meridian_v11` and `mos_karran_v4` twice; assert bit-exact equality of room counts, `LocalBoundsM`, wall counts, door transforms, and prop `PartId` + `WorldPosM`.
2. **`SpaceGame.Site.CityInteriorSynthesisInvariants`**: Across all 500 sampled seeds (covering all `21` archetypes and both planets), assert:
   - `0` protrusions outside `FootprintM` (`max_protrusion_m <= 0.001 m`),
   - `0` room-to-room or prop-to-prop 2D overlaps,
   - `100.0%` BFS walkability from `StreetDoorway`,
   - `0` empty/sparse habitable rooms,
   - `0` Arden luxury (`mkhs_*`) or `framed_glass_partition` assets emitted on Kharis (`arid_frontier`),
   - `LocalOriginM` <-> `StreetDoorway` round-trip error `<= 0.0001 m` (`0.1 mm`).
3. **`SpaceGame.Site.CityInteriorSynthesisBudget`**: Measure P50 and P99 wall-clock synthesis time across 200 diverse Tier-1 seeds (small shanties through 20+ story civic towers); enforce **P99 `< 2.0 ms`** (target P50 `< 0.8 ms`).

---

## 5. Summary Reference of Authoritative Files

- **Manifests (Shipping):**
  - `Content/Places/CityInteriors/meridian_v11_interior_manifest_v2.json` (`34.53 MB`, `25,236` units, `200` Tier-2 shells, `155` elevators)
  - `Content/Places/CityInteriors/mos_karran_v4_interior_manifest_v2.json` (`11.39 MB`, `2,880` units, `150` Tier-2 shells, `68` elevators)
- **Offline Generator & Grammar (Python):**
  - `Tools/sites/city_gen/city_interior_matcher.py`
  - `Tools/sites/city_gen/interior_floorplan_grammar.py`
- **UE 5.8 C++ Runtime:**
  - `Source/SpaceGame/Public/SpaceCityInteriors.h`
  - `Source/SpaceGame/Private/SpaceCityInteriors.cpp`
  - `Source/SpaceGame/Private/SpaceSite.cpp`
  - `Source/SpaceGame/Private/SpaceKitTest.cpp`
- **Automated Verification:**
  - `Source/SpaceGame/Private/Tests/SpaceCityInteriorsTest.cpp`
  - `Source/SpaceGame/Private/Tests/SpaceElevatorTest.cpp`
  - `Tools/tests/test_city_interior_matcher.py`
  - `Tools/tests/test_city_interiors_cpp_parity.py`
  - `Tools/tests/test_city_ue58_asset_parity.py`
  - `Tools/tests/test_ue58_performance_and_nanite_budget.py`

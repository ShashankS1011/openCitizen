# Track L1: Comprehensive UE 5.8 Lighting System Audit & Design

**Status:** Phase A Design & Baseline Audit **COMPLETE** | Implementation Tickets `L1.1`–`L1.8` Ready for Execution
**Scope:** End-to-end dynamic lighting, exposure harmonization, and day/dusk/night visual excellence across:
1. **Procedural City Interiors** (`350` Tier-2 shells / `28,116` Tier-1 units across Port Meridian V11 & Mos Karran V4),
2. **Exterior City Streets, Plazas, Catwalks & Alleys** (`meridian_v2.json` & `mos_karran_v2.json`),
3. **Outpost Location-Distinct Lighting** (`65` Arden & Kharis outposts: hangars, 360° HQ bridges, `864 m²` smelters, cargo bays, `-8 m` to `-140 m` mines & sub-levels),
4. **Ship Interior, Exterior Nav/Strobe & Volumetric-Feel Beam Lights** (all `8` V7 fleet ships).

---

## 1. Executive Architecture & Key Baseline Findings

SpaceGame runs **100% dynamic lighting** in UE 5.8 (`r.DynamicGlobalIlluminationMethod=1` Lumen GI, `r.ReflectionMethod=1` Lumen Reflections, `r.AllowStaticLighting=False`, `r.Shadow.Virtual.Enable=1` VSM, `r.DefaultFeature.AutoExposure.ExtendDefaultLuminanceRange=True`, `Config/DefaultEngine.ini:10–26`). Every local lamp across cities, outposts, and ships intentionally sets `SetCastShadows(false)` to keep VSM page pressure near zero while letting the directional Sun + Lumen Global Distance Field GI (`r.Lumen.TraceMeshSDFs=0`) drive grounded contact shading.

### Five Highest-Impact Gaps Discovered in the Live Codebase Audit

1. **Nighttime Outdoor Exposure Clamp Bug (`SpaceGameMode.cpp:1412, 1491`):**
   `ASpaceGameMode::Tick()` already computes a smooth `Night` factor (`[0..1]`), yet `ExposureVolume->Settings.AutoExposureMinBrightness` only lerps `12.6 -> 8.8 EV100` by `IndoorState.SmoothIndoor` and **completely ignores `Night`**. Outdoors at dusk or midnight, auto-exposure stays pinned at **`12.6 EV100` (noon sunlight)**, crushing streetlamps, Cinderhook neon, Mos Karran lanterns, and ship landing beams into near-black.
2. **Static `constexpr float LampScale = 2.8f` & `13.93x` Indoor Blowout (`SpaceSite.cpp:166, 1168, 2025–2026`):**
   `LampScale` is compile-time constant — zero day-to-night intensity curve. Furthermore, streamed city interior lamps (`360k–520k * 2.8 = 1.01M–1.46M lm`) were calibrated for daytime `12.6 EV100`; once roof detection adapts to `8.8 EV100` (`2^(12.6 - 8.8) = 13.93x` exposure gain), indoor plaster highlights risk blowing out unless indoor lumens track `SmoothIndoor` inversely.
3. **City Exterior Light Coverage Gaps (`meridian_v2.json` & `mos_karran_v2.json`):**
   - **Port Meridian V11 (`596` total lamps):** **`438 / 596` (`73.5%`)** are `interior_warm_glow`; only **`158`** are true exterior lamps across a **`9.2 km`** city. Result: **`83 / 87` (`95.4%`)** of `v11_catwalk_anchors` are `> 40 m` from an exterior lamp (`74/87 > 100 m`, max **`557.0 m`**), **`6 / 6`** `maze_fork_anchors` are `> 100 m` (max **`234.8 m`**), **`1,021 / 1,065` (`95.9%`)** street viewpoints are `> 50 m` (median `249.6 m`), and **`4 / 12`** outer landing pads have zero apron lights (`108–277 m` away).
   - **Mos Karran V4 (`238` total lamps):** **`140 / 238` (`58.8%`)** are `interior_warm_glow`; **`98`** are exterior lanterns/floods (all `6/6` docking bays lit at `0.0 m`), but only **`1`** dedicated alley lamp exists city-wide and `2 / 7` districts (`Smuggler Warrens` `69.2 m`, `Old Medina` `59.0 m`) have dark dusk pockets.
4. **Outpost Sub-Surface & Modular Interior Auto-Lighting Gaps (`SpaceSite.cpp:845–902` + `65` outposts):**
   - `3` large military citadels (`arden_loc_43` Citadel Vanguard, `arden_loc_44` Bastion Ironspire, `kharis_loc_15` Citadel Red-Bastion) contain sub-surface geometry (`Z <= -6 m`) with **`0` authored lights below `-3 m`**.
   - `SpaceSite.cpp:845–902` auto-illuminates hangars, HQ bridges, smelters, and cargo bays, but omits **`230+` placed walkable `oim_*` / `oii_*` / `oif_*` rooms** (`barracks_bunkroom`, `medbay_and_triage`, `mess_hall_canteen`, `comms_server_vault`, `security_brig`, `ore_assay_lab`, `power_substation`, `workshop_and_fabrication`, `cargo_customs_warehouse`, `oif_*` frontier domes).
5. **V7 Ship Beams, Strobes & Capital Cabin Coverage (`SpaceShipParts.cpp:261–345`, `Content/Ships/V7/*_v7_report.json`):**
   - **`sovereign_v7`** (`46.7 m`) and **`foundry_v7`** (`66.3 m`) have **`0` `"landing"` spotlights** in their V7 reports.
   - All existing ship spotlights pitch steeply down at **`-70°`** (`SpaceShipParts.cpp:302`), lock strictly to `IsGearDown()` (`line 333`), have **no volumetric light-shaft cones**, and **zero** exterior aviation nav point lights (Port Red / Starboard Green / Stern White) or pulsing anti-collision strobes.
   - **`bastion_v7`** (`156.8 m` 5-deck carrier) has only **`6` interior lamps** despite `MaxActiveCabinLamps = 24` (`SpaceShip.cpp:72`), and no ship dims cockpit lamps during night flight.

```mermaid
flowchart TB
    subgraph Global["Global Atmosphere & Exposure Controller (SpaceGameMode.cpp)"]
        SUN["Sun Elevation -> Night [0..1]<br/>+ Roof Trace -> SmoothIndoor [0..1]"]
        EXP["Unified EV100 Exposure Curve<br/>Day Ext: 12.6 | Dusk: 9.4 | Night Ext: 6.8<br/>Indoor: 8.8 -> 7.4 | Sub-Mine: 7.0"]
        SKY["SkyLight Occlusion<br/>1.7x Day -> 0.25x Night / 0.15x Deep Indoor"]
        SUN --> EXP
        SUN --> SKY
    end

    subgraph Cities["Cities (SpaceSite.cpp + CityInteriors)"]
        INT["Domain 1: Streamed City Interiors<br/>6 Archetype Palettes + Room-Clamped Radii<br/>+ Exposure-Coupled Lumens + Emissive Sconces"]
        EXT["Domain 2: Exterior Street/Alley/Catwalk Pool<br/>64 m Spatial Grid -> 48-64 Pooled PointLights<br/>+ Emissive Fixture ISMs (1-4 km skyline)"]
    end

    subgraph Outposts["Domain 3: 65 Outposts (Arden + Kharis)"]
        OUT["Role-Distinct Signatures<br/>Military Hangar/360° Bridge | Molten 864 m² Smelter<br/>Cargo Bays | -8 m to -140 m Mines & Citadel Sub-Levels"]
    end

    subgraph Ships["Domain 4: 8 V7 Fleet Ships (SpaceShip*.cpp)"]
        SHP["Dual-Angle Beams (-12° Flood / -65° Touchdown)<br/>+ Fresnel Volumetric Cones + Nav/Strobe Pulse<br/>+ 24-Slot Cabin Pool w/ Night Cockpit Dimmer"]
    end

    EXP --> INT
    EXP --> EXT
    EXP --> OUT
    EXP --> SHP
```

---

## 2. Foundational Engine Layer: Exposure, SkyLight & Day-to-Night Coupling

### 2.1 Unified Exposure & SkyLight Calibration (`SpaceGameMode.cpp:505–568, 1412–1494`)

Currently, `SpaceGameMode.cpp:1491` computes:
```cpp
Meter.AutoExposureMinBrightness = static_cast<float>(FMath::Lerp(12.6, 8.8, IndoorState.SmoothIndoor));
```
Replace this 1D indoor lerp with a clean 2D `(Night, SmoothIndoor, DepthBelowSurface)` target:

| Regime | Sun / Roof State | Target `AutoExposureMinBrightness` (`EV100`) | Target `SkyLight` Intensity | Visual Goal |
| :--- | :--- | :---: | :---: | :--- |
| **Bright Daylight Outdoors** | `Night = 0.0`, `SmoothIndoor = 0.0` | **`12.6`** (unchanged) | `1.70` | Preserves proven daytime albedo, snow/sand highlights, crisp shadow weight |
| **Golden Hour / Civil Dusk** | `Night = 0.5`, `SmoothIndoor = 0.0` | **`9.5`** | `0.85` | Warm grazing twilight; streetlamps, beacons, and window glow visibly ignite |
| **Astronomical Night Outdoors** | `Night = 1.0`, `SmoothIndoor = 0.0` | **`6.8`** | `0.22` | Crisp starfield + deep nocturnal skyline; streetlights, alleys, lanterns & ship beams pop |
| **Daylit Building / Ship Interior** | `Night = 0.0`, `SmoothIndoor = 1.0` | **`8.8`** (unchanged) | `0.45` (attenuated indoors) | Smooth doorway adaptation; windows stay bright without blowing out interior plaster |
| **Night Interior / Deep `-8 m` Mine** | `Night = 1.0` or `Z < -6 m` under roof | **`7.2`** | `0.12` | Eliminates sunlit skylight leak inside subterranean mines & citadel basements |

- **Lumen Surface Cache Compatibility (`Config/DefaultEngine.ini:26, 54–57`):**
  Keep `r.EyeAdaptation.CachedLightingPreExposure=11`, `r.Lumen.TraceMeshSDFs=0`, `r.Lumen.ScreenProbeGather.DownsampleFactor=24`, and `r.LumenScene.SurfaceCache.CardCaptureRefreshFraction=0.06` unchanged so frame cost remains flat on both Mac and AWS Linux Vulkan SM6.
- **Anti-Blowout Roof-Transition Rule:**
  Add `ASpaceSite::SetLightingContext(float InNightFactor, float InIndoorBlend)` called once per tick only when either delta exceeds `0.02`:
  - **Exterior lamps (`ESiteLampRole::Exterior`):** `IntensityScale = FMath::Lerp(0.18f, 1.35f, FMath::SmoothStep(0.08f, 0.75f, InNightFactor))` (subtle architectural presence at noon, bold luminous glow at dusk/night).
  - **Landmark beacons & pad floods (`ESiteLampRole::Beacon / Apron`):** `IntensityScale = FMath::Lerp(0.45f, 1.50f, InNightFactor)`.
  - **Interior / hangar / mine lamps (`ESiteLampRole::Interior`):** `IntensityScale = FMath::Lerp(2.80f, 0.48f, FMath::Max(InIndoorBlend, InNightFactor * 0.75f))` — keeps interiors bright and legible when glimpsed from a `12.6 EV100` sunlit street, then smoothly settles into rich, non-clipped architectural contrast (`~6x` reduction) as the camera's eye adapts down to `8.8–7.2 EV100` indoors!

---

## 3. Domain 1: Procedural City Interiors (`SpaceSite.cpp:1600–2036`)

### 3.1 Current State & Measured Limitations

`ASpaceSite::SpawnStreamedBuildingInterior()` (`SpaceSite.cpp:1966–2030`) currently spawns up to `18` ceiling strip fixtures + shadowless `UPointLightComponent`s per active Tier-2 building (`MaxActiveBuildings = 10`, `28 m / 45 m` streaming bubble):
- **Only 3 presets** (`SpaceSite.cpp:2025–2029`):
  - `bIsUnderworld`: `360,000 lm * 2.8`, `(1.0, 0.74, 0.48)`
  - `bIsKharis`: `440,000 lm * 2.8`, `(1.0, 0.80, 0.52)`
  - All other 10+ Meridian archetypes (luxury civic towers, research pavilions, boutiques, markets, apartments, industrial workshops): identical `520,000 lm * 2.8`, `(1.0, 0.94, 0.85)`.
- **Light bleed through partitions:** Fixed `AttenuationRadius = 2200.f` (`22 m`) and `SourceRadius = 115.f` on every room causes bright corridor/lobby lamps to bleed flatly across `0.18 m` partition walls into small bedrooms, vaults, and cellars.
- **Flat single-layer lighting:** Only one centered overhead diffuser per room; no wall sconce, bar/counter accent, neon sign bounce, or floor-role hierarchy (lobby vs corridor vs office vs cellar).

### 3.2 Track L1 Design: 6 District/Archetype Interior Lighting Palettes

Key off the fields **already parsed into `FSpaceCityBuildingInterior`** (`Archetype`, `PlanetTheme`, `Theme`, `Wealth`, `Seediness`, `Room.Role`, `Room.FloorIndex`):

| Palette ID | Matched Archetypes / Conditions | Key Overhead Color / Kelvin | Accent / Sconce Emissive | Normalized Base Lumens (at `1.0x` indoor `EV 8.8`) | Lumen GI Character |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **`LuxuryGallery`** | `luxury_civic_tower`, `luxury_boutique_galleria`, `civic_research_pavilion` (`Wealth >= 0.72`) | Crisp gallery white `5200K` `(0.98, 0.97, 1.00)` | Warm brass cove strips `3000K` (`MI_Emissive_WarmWindow`) | `145,000` (lobby) / `95,000` (office/suite) | High-CRI bright marble/plaster bounce, sculptural contrast |
| **`MarketRetail`** | `market_shopfront_and_flat`, `upscale_terrace_apartments`, `midtier_apartment_block` | Ground retail `4200K` `(1.00, 0.95, 0.88)`; upper apts `3200K` `(1.00, 0.87, 0.70)` | Warm amber shopfront fascia + cozy residential lamp strips | `110,000` (shop) / `72,000` (living/bed) | Inviting retail below, softer residential warmth upstairs |
| **`CivicTransit`** | `civic_clinic_or_precinct`, skybridge vestibules, lift lobbies | Clean clinical/civic `5600K` `(0.93, 0.97, 1.00)` | Cool cyan wayfinding strip `(0.45, 0.85, 1.00)` | `130,000` | Crisp institutional clarity, unmistakable elevator/clinic cues |
| **`FoundryIndustrial`** | `industrial_workshop_bay`, `foundry_worker_canteen` (`Theme == foundry_industrial`) | High-bay sodium `2400K` `(1.00, 0.72, 0.36)` + workbench `5800K` `(0.90, 0.95, 1.00)` | Hazard-amber ceiling cages + cool task strips | `125,000` (workbay) / `85,000` (office) | Dramatic hot-amber / cold-steel industrial split |
| **`UnderworldNeon`** | `underworld_alley_tenement`, `seedy_dive_cantina_cellar`, `chop_shop_salvage_den` (`Seediness >= 0.62`) | Dim sodium/tungsten `2300K` `(1.00, 0.68, 0.36)` | Saturated neon tube sconces (`(0.18, 0.88, 1.00)` cyan or `(1.00, 0.24, 0.56)` magenta by `StreamingSeed % 3`) | `78,000` (cantina/den) / `52,000` (squat/cellar) | Gritty noir pools of light, colored neon Lumen GI wall wash |
| **`KharisDesert`** | All `8` `kharis_*` archetypes (`PlanetTheme == arid_frontier`) | Warm oil/lantern gold `2500K` `(1.00, 0.74, 0.38)` | Terracotta wall lanterns (`MI_Emissive_WarmLantern`); subterranean cisterns get cool aqua-slate `(0.48, 0.78, 0.86)` water bounce | `95,000` (bazaar/cantina) / `65,000` (homestead/cellar) | **ZERO Arden cool fluorescent/neon**; sun-warmed adobe bounce |

**Key Structural Upgrades in `ASpaceSite::SpawnStreamedBuildingInterior()`:**
1. **Room-Clamped Attenuation Radius:** Replace flat `2200.f` (`22 m`) with `RadiusCm = FMath::Clamp(FMath::Max(RmSize.X, RmSize.Y) * 1.15, 5.5, 16.0) * 100.0f` and `SourceRadius = FMath::Clamp(FMath::Min(RmSize.X, RmSize.Y) * 18.0f, 35.0f, 110.0f)` — eliminates cross-wall light bleed between adjacent rooms while giving wide lobbies generous soft falloff.
2. **Emissive Accent Sconces (Zero Extra Lights):** On walls opposite doorways in `UnderworldNeon`, `LuxuryGallery`, and `KharisDesert`, place `1–2` emissive trim/lantern box strips (`MI_Emissive_*`, `NoCollision`, `SetCastShadow(false)`), injecting rich colored bounce directly into Lumen's Surface Cache at `0` analytical light cost.
3. **Room-Role Hierarchy:** Scale `corridor`/`stair`/`cellar` rooms to `0.65x` intensity vs `lobby`/`shop`/`cantina` `1.0x`, creating natural Star-Citizen light-and-shadow rhythm as the player moves from bright lobbies into atmospheric back rooms and cellars.

---

## 4. Domain 2: Exterior City Streets, Plazas, Catwalks & Alleys

### 4.1 Baseline Measured Coverage Audit (`meridian_v2.json` & `mos_karran_v2.json`)

| Metric | Port Meridian V11 (`meridian_v2.json`) | Mos Karran V4 (`mos_karran_v2.json`) |
| :--- | :---: | :---: |
| City Footprint Span | `~9.2 km x 3.6 km` (`X [-4666, +4280]`, `Y [-859, +2780]`, `Z [6.7, 631]`) | `~2.45 km` walled oasis city |
| Total `lights[]` Authored | **`596`** | **`238`** |
| `interior_warm_glow` vs True Exterior | `438` interior (`73.5%`) / **`158` exterior** | `140` interior (`58.8%`) / **`98` exterior** |
| Exterior Lumens (min / med / max) | `9,992` / `20,000` / `480,000 lm` | `4,500` / `18,000` / `36,000 lm` |
| Exterior Radius (min / med / max) | `16.0 m` / `20.0 m` / `260.0 m` | `14.0 m` / `18.0 m` / `30.0 m` |
| Landing Pad Apron Coverage | **`8 / 12` lit** (`4` outer pads `108.5–277.1 m` dark!) | **`6 / 6` lit (`0.0 m`!)** |
| Hero Neighborhoods (`v10_neighborhood_anchors`) | `5 / 5` lit (`0.0–20.0 m`: Cinderhook `0.0 m`, Saffron `6.0 m`, Belvedere `13.0 m`) | `5 / 7` districts `< 50 m`; **`2 / 7` dark** (`Smuggler Warrens` `69.2 m`, `Old Medina` `59.0 m`) |
| Multi-Tier Catwalks (`v11_catwalk_anchors`, `87` pts) | **`83 / 87` (`95.4%`) `> 40 m`**, **`74 / 87` `> 100 m`** (med `199.9 m`, max **`557.0 m`**) | N/A |
| Alley Maze Forks (`maze_fork_anchors`, `6` pts) | **`6 / 6` (`100%`) `> 100 m`** (med `152.0 m`, max **`234.8 m`**) | Only **`1`** dedicated alley lamp city-wide |
| Street Viewpoints (`v11_street_view_candidates`, `1,065` pts) | **`1,021 / 1,065` (`95.9%`) `> 50 m`** (med `249.6 m`, max **`671.1 m`**) | Souk lanes lit around `47` cantina lanterns; outer residential alleys sparse |
| Current UE Component Strategy (`SpaceSite.cpp:1147–1190`) | Spawns `596` permanent `UPointLightComponent`s (`MaxDrawDistance = 280 m`) | Spawns `238` permanent `UPointLightComponent`s (`MaxDrawDistance = 280 m`) |

### 4.2 Performance-Safe Pooled Exterior Lamp Architecture (`SpaceSite.cpp`)

Adding `800–1,000` more street, catwalk, alley, and pad lamps directly as permanent `UPointLightComponent`s would increase scene light-grid overhead. Instead, upgrade `ASpaceSite::BuildLamps()` to a **Two-Layer Pooled Spatial Light Grid**:

1. **Data-Only Light Registry (`TArray<FSiteLampSpec>` + `64 m` 2D Spatial Hash):**
   - Each lamp stores `{ LocalPosCm, Colour, BaseLumens, RadiusCm, Role (Street/Alley/Catwalk/Apron/Beacon/InteriorGlow), FlickerSeed }` (`~48 B` -> `1,800` lamps = `86 KB`).
2. **Bounded Active `UPointLightComponent` Pool (`MaxActiveExteriorLamps = 56` for Megacities, `32` for Outposts):**
   - Refreshes whenever the viewer moves `>= 3.0 m` (or `0.25 s` cadence), scoring candidates inside `160 m` (or `420 m` for high-power `Apron`/`Beacon` roles) by `DistSq / PriorityWeight`, smoothly fading intensity over `0.35 s` when swapping slots so there is **zero visible light pop**.
   - Guarantees **hard constant GPU cap (`<= 56` active point lights, `0` shadow-casting)** regardless of whether Port Meridian authors `596` or `1,800` street/catwalk/alley lamps!
3. **Distance-Visible Emissive Fixture Heads (`UInstancedStaticMeshComponent`, `0` Light Cost):**
   - Every exterior lamp entry simultaneously stamps a lightweight emissive fixture head/globe/neon bar into 1 of `4` batched `UInstancedStaticMeshComponent`s (`WarmStreet`, `UnderworldNeon`, `IndustrialSodium`, `KharisLantern`), culled at `1,800 m` (beacons at `4,500 m`).
   - Result: Even **3 km across Port Meridian's harbor or along Mos Karran's 2.45 km desert walls at dusk**, every boulevard, catwalk canyon, and souk glows with authentic pinpoint city lights and Lumen reflection sparkle at **4 total draw calls**!

### 4.3 Targeted Exterior Coverage Additions (Offline City JSON Generators)

- **Port Meridian V11 (`meridian_v2.json`: `596` -> `~1,150` pooled lamps):**
  - **All `87` `v11_catwalk_anchors`:** Add `2` underside/handrail canyon lamps per catwalk (`+174` lamps: warm `2800K` in residential/market canyons, cyan/magenta/amber neon in underworld/Cinderhook canyons, `2400K` sodium in `d4`/`d8` foundry/refinery corridors). Drops catwalk median distance from `199.9 m` -> **`<= 12 m`**!
  - **All `6` `maze_fork_anchors` + `promenade_hero_skybridge` + `player_spots`:** Add `3–4` layered vertical canyon lamps (`+32` lamps) eliminating the `126–235 m` dark voids.
  - **All `4` Dark Outer Landing Pads (`pad_9`..`pad_12`):** Add `4` perimeter apron floodlights each (`+16` lamps, `48,000 lm`, `38 m` radius) so all **`12 / 12` pads** have night approach lighting.
  - **Boulevard & Alley Spine Fill (`d1`–`d8`):** Stamp streetlamps every `45–55 m` along primary district avenues and Cinderhook alleys (`+330` district-tinted lamps) so `>= 85%` of `v11_street_view_candidates` sit within `45 m` of a streetlamp.
- **Mos Karran V4 (`mos_karran_v2.json`: `238` -> `~410` pooled lamps):**
  - **Smuggler Warrens & Old Medina Alleys (`+110` warm desert lanterns, `2300K–2700K` `(1.0, 0.70, 0.30)`):** String suspended oil/solar-glass souk lanterns every `24–32 m` along crooked medina lanes, arched postern alleys, and courtyard wells (strictly warm terracotta/amber palette — **zero** blue/cyan Arden streetlighting).
  - **City Gates (`5` gates) & Caravan Approaches (`+30` torch/brazier floods):** Warm `2200K` gatehouse uplights + wall-crest amber beacons so the `2.45 km` perimeter wall reads unmistakably from orbital approach at dusk.
  - **Courtyard & Cistern Accents (`+32` lamps):** Soft warm dome key lights + subtle oasis water shimmer fills.

---

## 5. Domain 3: Outpost Location-Distinct Lighting (`65` Outposts)

### 5.1 Baseline Audit Across All `65` Outposts (`50` Arden + `15` Kharis)

- **Authored JSON lights:** `475` across `50` Arden outposts (`2–31` per site, median `6`) + `125` across `15` Kharis outposts (`2–30` per site, median `5`) = **`600` authored lamps**.
- **Existing C++ auto-illuminators (`SpaceSite.cpp:845–902`):**
  - `m45_garrison_hangar_monolith` (`10` sites): twin cool bay floods (`1.6M` / `1.4M lm`).
  - Generic `hangar` (`>= 18 m`): twin cool floods (`1.2M` / `0.9M lm`).
  - `oim_control_tower_hq_bridge` (`15` across `10` sites): cool cyan-white (`380k lm`).
  - `oim_hangar_control_gallery` (`19`) & `oim_airlock_blast_vestibule` (`32`): `260k lm` cool white.
  - `oii_monumental_smelter_hall` (`11` across `9` sites): twin molten warm `(1.0, 0.68, 0.34)` `1.1M lm` + cool overhead catwalk fill `(0.86, 0.93, 1.0)` `650k lm`.
  - `oii_cargo_loading_bay` (`13` across `8` sites): warm-neutral `720k lm`.
- **Verified Gaps:**
  1. **`3` Large Military Citadels have unlit sub-surface levels (`Z <= -6 m`):** `arden_loc_43` (*Citadel Vanguard*), `arden_loc_44` (*Bastion Ironspire*), and `kharis_loc_15` (*Citadel Red-Bastion*) all have sub-surface geometry with **`0` lights below `-3 m`**.
  2. **`230+` placed walkable interior modules have NO C++ auto-illuminator in `SpaceSite.cpp:845–902`:**
     - Military (`oim_*`): `comms_server_vault` (`32`), `security_brig` (`19`), `barracks_bunkroom` (`18`), `medbay_and_triage` (`17`), `mess_hall_canteen` (`17`), `guard_tower_interior` (`16`), `corridor_*` (`145`).
     - Industrial (`oii_*` / `st2_*`): `st2_cargo_customs_warehouse` (`22`), `ore_assay_lab` (`17`), `power_substation` (`16`), `workshop_and_fabrication` (`15`), `mine_shaft` (`6`).
     - Frontier (`oif_*`): `23` placed frontier interior modules across Kharis/Arden settlements.
  3. **`28` small & tiny outposts (`2–5` lights each)** lack interior room lamps and evening pad-perimeter beacons.

### 5.2 Outpost Location-Distinct Lighting Signature Matrix

Extend `SpaceSite.cpp:845–902` (and register every auto-spawned light into the pooled `ESiteLampRole::Interior` list so it respects the `EV100 12.6 -> 8.8` exposure curve!) with distinct signatures per outpost domain:

| Outpost Archetype / Module | Key Light Palette (Kelvin / RGB) | Accent / Secondary Layer | Exposure & Special Behavior |
| :--- | :--- | :--- | :--- |
| **Military Hangars & 360° HQ Bridge** (`m45_garrison_hangar_monolith`, `mc3_angled_hangar_bay`, `oim_control_tower_hq_bridge`) | Hangar: crisp `5600K` `(0.94, 0.97, 1.00)` overhead bays; 360° HQ Bridge: low-glare `4400K` perimeter + **`6800K` tactical cyan `(0.48, 0.86, 1.00)`** holo-table center | `oim_medbay_and_triage` sterile `5800K` mint-white; `oim_barracks`/`mess_hall` warm `3200K`; `oim_security_brig` & `oim_comms_server_vault` amber/red-cyan status accents | Hangars hold `1.0x` at day (`EV 12.6`) and scale smoothly to `0.45x` at night/indoors; add sub-surface bunker lights at `Z = -5..-8 m` for all `3` Large Citadels |
| **Molten `864 m²` Smelter Halls** (`oii_monumental_smelter_hall`) | Twin molten crucible uplights **`2000K` `(1.00, 0.56, 0.20)`** at crucible floor (`Z + 4.5 m`) | Cold industrial skylight/catwalk downlight **`6400K` `(0.84, 0.93, 1.00)`** at `Z + 12.8 m` | Add subtle `0.4 Hz` organic thermal crucible pulse (`±8%` intensity modulation) — unmistakable foundry atmosphere! |
| **Cargo Loading Bays & Customs Warehouses** (`oii_cargo_loading_bay`, `st2_cargo_customs_warehouse`, `oii_workshop_and_fabrication`) | `4000K` high-bay metal-halide `(0.98, 0.95, 0.89)` | `2300K` amber loading-threshold dock strips `(1.00, 0.70, 0.28)` + `oii_ore_assay_lab` clean `5400K` bench light | Tighter `18–26 m` attenuation radii so open cargo aprons contrast warmly against dusk skies |
| **Subterranean `-8 m` to `-140 m` Mines & Pit Quarries** (`arden_loc_37..39`, `45..46`, `kharis_loc_14`, `mine_shaft`, `oii_heavy_mine_elevator_cage`) | Cage/gallery sodium work-lamps **`2600K` `(1.00, 0.74, 0.36)`** every `18–24 m` vertically along shafts & galleries | High-contrast **`7200K` plasma-bore cyan `(0.42, 0.84, 1.00)`** at active excavation faces + amber safety beacons at elevator stops | Attenuate `SkyLight` (`0.12x`) when camera `Z < -6 m` beneath ground surface so deep mines feel genuinely subterranean and dramatic! |
| **Kharis Frontier Settlements & Waystations** (`oif_*`, `kharis_loc_*` bazaars/homesteads) | Warm `2500K` desert lantern `(1.00, 0.74, 0.38)` | Subterranean cistern cool turquoise `(0.48, 0.78, 0.86)` bounce; pad rim amber guidance | Zero Arden blue-white fluorescence; every tiny Kharis homestead gets `>= 1` interior hearth + `2` pad guidance markers |

---

## 6. Domain 4: Ship Interior + Exterior Nav/Strobe/Flood/Beam Lights (All `8` V7 Ships)

### 6.1 Complete Baseline Audit of All `8` V7 Fleet Ships

Audited from `Content/Ships/V7/*_v7_report.json`, `SpaceShip.cpp:72–245, 375–405, 795–858`, `SpaceShipParts.cpp:261–345`, and `SpaceShipSystems.cpp:69–166, 682–688`:

| V7 Ship | Dimensions (`L x W x H`) | `lights[]` Total | Interior Lamps (Kinds) | `"landing"` Beams | `light_*` Mats | Audited Gaps |
| :--- | :---: | :---: | :--- | :---: | :---: | :--- |
| **`wyvern_v7`** | `25.4 x 22.0 x 6.1 m` | `8` | `5` (`4` cabin, `1` cockpit) | `3` | `2` | `-70°` steep gear-locked beams only; no forward beam/cone; no nav/strobe point lights |
| **`shrike_v7`** | `19.0 x 15.4 x 3.8 m` | `4` | `1` (`1` cockpit) | `3` | `1` | `-70°` gear-locked beams only; no wingtip red/green nav lights or strobe |
| **`kestrel_v7`** | `33.9 x 30.0 x 7.4 m` | `6` | `4` (`1` cockpit, `2` cabin, `1` engine) | `2` | `2` | No forward recon flood/cone; no nav/strobe lights; `1` rear ramp light missing |
| **`nightjar_v7`** | `39.8 x 28.2 x 8.6 m` | `5` | `4` (`1` cockpit, `2` cabin, `1` cargo_ramp) | `1` | `3` | Only `1` ventral beam (needs twin bow beams + stealth Running Dark kill-all!) |
| **`halcyon_v7`** | `53.5 x 22.6 x 12.6 m` | `7` | `5` (`1` cockpit, `2` cabin, `1` engine, `1` cargo) | `2` | `3` | Sparse 2-deck interior (`5` lamps across `53.5 m`; rover bay & lift need dedicated lamps); no nav/strobe |
| **`sovereign_v7`** | `46.7 x 28.4 x 14.1 m` | `6` | `6` (`1` bridge, `1` engineering, `1` corridor, `2` cabin, `1` cargo_ramp) | **`0` (MISSING!)** | `3` | **CRITICAL: `0` `"landing"` spotlights!** Needs twin saucer-rim forward flood beams + ventral touchdown spots + nav/strobes |
| **`foundry_v7`** | `66.3 x 34.6 x 18.0 m` | `7` | `7` (`1` bridge, `1` cabin, `1` engineering, `1` cargo, `1` lift_shaft, `1` corridor, `1` cargo_ramp) | **`0` (MISSING!)** | `3` | **CRITICAL: `0` `"landing"` spotlights!** Needs twin mining-mandible high-intensity work/landing floods + amber hazard beacons + nav/strobes |
| **`bastion_v7`** | `156.8 x 77.3 x 43.7 m` | `8` | `6` (`1` bridge, `2` cabin, `1` lift_shaft, `1` engine, `1` hangar) | `2` | `4` | **Severely under-lit interior:** only `6` interior lamps (`1` hangar lamp!) across `156.8 m` 5-deck carrier despite `MaxActiveCabinLamps = 24`; needs `22–28` deck/hangar/reactor lamps + capital nav/strobe suite |

### 6.2 Track L1 Ship Lighting Upgrades

#### A. Fix Missing Landing Beams (`sovereign_v7`, `foundry_v7`) + Resilient Fallback
1. Add explicit `"landing"` mounts to `sovereign_v7_report.json` (twin forward saucer rim `[+21.5, ±7.8, +1.8]` + ventral gear `[+8.0, 0.0, -3.2]`) and `foundry_v7_report.json` (twin forward mining-mandible heavy work floods `[+31.2, ±11.4, +1.6]` + ventral keel `[+12.0, 0.0, -4.8]`), and mirror in the V7 Blender ship architects.
2. Add a deterministic C++ safety fallback in `SpaceShipSystems.cpp:682` so if any ship report ever omits `"landing"` entries, `LandingLightsM` automatically synthesizes twin bow mounts at `(HullHalfM.X * 0.85, ±HullHalfM.Y * 0.32, -HullHalfM.Z * 0.25)`.

#### B. Dual-Angle Ship Beams + Volumetric-Feel Translucent Light-Shaft Cones (`SpaceShipParts.cpp:288–345`)
Replace single `-70°` gear-locked spotlights with two synchronized beam roles driven by `[L]` (`Lights = 0` Running Dark -> `1` Nav & Strobes -> `2` Forward Flood + Landing Beams):
- **Forward Searchlight / Approach Flood Beams (Active whenever `Lights == 2`, EVEN WITH GEAR UP!):**
  - Pitch **`-12°`** forward, `Intensity = 180,000 cd` (small/medium) to `360,000 cd` (`foundry_v7` / `bastion_v7`), `AttenuationRadius = 15,000–24,000 cm` (`150–240 m`), `InnerCone = 12°`, `OuterCone = 28°`, warm-crisp `5200K` `(1.00, 0.96, 0.90)` (industrial `4500K` on `foundry_v7`), `SetCastShadows(false)`.
- **Ventral Gear Touchdown Spots (Active when `Lights == 2 && (IsGearDown() || !HasMovingGear())`):**
  - Pitch **`-68°`**, `Intensity = 75,000 cd`, `AttenuationRadius = 5,500 cm` (`55 m`), `Inner/Outer = 20°/38°` — cleanly pools light directly onto landing pads and rough terrain below the ramp.
- **Volumetric-Feel Beam Shaft Cones (`UStaticMeshComponent` + `MI_ShipBeam_VolumetricCone`):**
  - Attach a lightweight hollow tapered cone mesh (`NoCollision`, `SetCastShadow(false)`, `MaxDrawDistance = 120,000 cm`) to each active forward beam using a cheap additive/translucent Fresnel + DepthFade + axial-gradient material.
  - Modulate cone opacity by atmospheric density & `Night` (`0.12` faint shimmer in midday clear air -> `0.55` bold cinematic Star-Citizen light shafts in dusk, night, Kharis dust storms, and planetary clouds!), at **`< 0.05 ms` GPU cost** and zero volumetric fog artifacting.

#### C. Exterior Aviation Nav Lights & Pulsing Anti-Collision Strobes (`SpaceShipParts.cpp:261–345`, `SpaceShip.cpp:818–865`)
- Derive deterministic wingtip / hull-extremity positions from `HullHalfM` (or optional JSON `"nav_port"`, `"nav_starboard"`, `"nav_stern"`, `"strobe_dorsal"`, `"strobe_ventral"` overrides):
  - **Port Wingtip:** Crisp aviation Red `(1.00, 0.08, 0.05)` emissive bulb + low-radius (`900–1,600 cm`) hull-graze `UPointLightComponent` (`22,000 lm`).
  - **Starboard Wingtip:** Crisp aviation Green `(0.06, 1.00, 0.22)` emissive bulb + hull-graze `UPointLightComponent` (`22,000 lm`).
  - **Stern Tail / Nacelle:** White `(0.95, 0.97, 1.00)` marker (`18,000 lm`).
  - **Dorsal + Ventral Anti-Collision Strobes:** Sharp **`0.9 Hz` aviation double-flash** (two `45 ms` white/red bursts separated by `110 ms`, dark remainder) updated in `ASpaceShip::Tick()` whenever `Lights >= 1` (`0` when `Lights == 0` **Running Dark** — essential for `nightjar_v7` stealth!).
- Verify V7 ship materials expose `"Lit"` on `light_*` material slots (`1–4` slots already exist per V7 ship) so hull window/strip emissives also darken cleanly in `Lights == 0`.

#### D. Cockpit Night-Flight Dimming & Multi-Deck Interior Polish (`SpaceShip.cpp:72, 375–405, 838–858`)
- **Preserve Existing Systems:** Keep the dynamic `MaxActiveCabinLamps = 24` nearest-lamp pool (`SpaceShip.cpp:72, 137–244`), pulsing red `AlarmGlow` (`lines 838–857`), and flickering `FireLamps` (`lines 821–828`) completely intact!
- **Add 3-Mode Cabin Lighting Cycle (`[Shift+L]` -> `Bright Deck` `1.0x`, `Cruise Dim` `0.48x` warm-shifted, `Tactical Night` `0.22x` low-glare cyan-amber)** composited multiplicatively before `AlarmGlow`.
- **Automatic Pilot Cockpit Anti-Glare:** When `HasPilot()` and `Night > 0.35`, automatically attenuate `bCockpit` lamps (`bridge`/`cockpit`) down to `0.35x` so the pilot's view through the frameless canopy into night skies and dusk cities stays razor-sharp without interior washout!
- **Fill Multi-Deck V7 Interior Lamp Coverage:** Expand `bastion_v7` (`6 -> 24` interior lamps: `4` `hangar_flood` along the 8-bay through-deck, `3` reactor cathedral, `2` bridge, `3` lift landings, `12` deck/corridor/crew bays), `halcyon_v7` (`5 -> 12`), `sovereign_v7` (`6 -> 14`), and `foundry_v7` (`7 -> 14`).

---

## 7. Concrete Implementation Tickets (`L1.1`–`L1.8`)

| Ticket | Domain | Target Files | Exact Deliverable | Performance / Parity Guardrail |
| :--- | :--- | :--- | :--- | :--- |
| **`L1.1`** | Global Exposure & Day/Night | `Source/SpaceGame/Private/SpaceGameMode.cpp`, `SpaceSite.h/.cpp` | Fix `AutoExposureMinBrightness` night curve (`12.6` day -> `9.5` dusk -> `6.8` night; `8.8` -> `7.2` indoor/sub-mine); modulate `SkyLight` indoors/night/mines; replace `constexpr LampScale` with `ASpaceSite::SetLightingContext(Night, IndoorBlend)` | Zero midday regression (`Night=0, Indoor=0` stays bit-identical `12.6 EV100`, `SkyLight 1.7`) |
| **`L1.2`** | City Interiors | `Source/SpaceGame/Private/SpaceSite.cpp` (`SpawnStreamedBuildingInterior`) | Implement `6` archetype lighting palettes (`LuxuryGallery`, `MarketRetail`, `CivicTransit`, `FoundryIndustrial`, `UnderworldNeon`, `KharisDesert`), room-clamped `AttenuationRadius`, room-role hierarchy, and emissive sconce/neon cards | `<= 18` shadowless lights/building; `0` cool Arden lights on Kharis; `0` VSM cost |
| **`L1.3`** | City Exterior Pooling | `Source/SpaceGame/Public/SpaceSite.h`, `Source/SpaceGame/Private/SpaceSite.cpp` | Upgrade `BuildLamps()` to `64 m` spatial grid + `56`-slot pooled `UPointLightComponent`s with `0.35 s` smooth fade + `4` batched emissive lamp-head `UInstancedStaticMeshComponent`s (`1.8–4.5 km` skyline glow) | Hard cap `<= 56` active point lights, `<= 4` ISM draw calls, `<= 0.35 ms` GPU |
| **`L1.4`** | City Exterior Coverage | City generator scripts -> `Content/Places/meridian_v2.json`, `mos_karran_v2.json` | Add catwalk (`87` anchors), alley fork (`6` forks), outer pad (`pad_9..12`), and avenue lamps in Meridian (`596 -> ~1,150`); add medina/smuggler alley lanterns & gate uplights in Mos Karran (`238 -> ~410`) | Meridian catwalk median `<= 15 m`, `12/12` Meridian & `6/6` Mos Karran pads lit, `100%` warm Kharis palette |
| **`L1.5`** | Outpost Auto-Lighting | `Source/SpaceGame/Private/SpaceSite.cpp`, outpost generator scripts | Add `SpaceSite.cpp` role-distinct auto-illuminators for all unlit `oim_*`/`oii_*`/`oif_*`/`st2_*` rooms (`230+` instances), animated `±8%` smelter crucible pulse, sub-surface `-8 m` lights in the `3` Large Citadels, and deep-mine `SkyLight` occlusion | `0` dark walkable rooms across all `65` outposts; `<= 32` pooled lights/outpost |
| **`L1.6`** | V7 Ship Beams & Reports | `Content/Ships/V7/sovereign_v7_report.json`, `foundry_v7_report.json`, `bastion_v7_report.json`, `halcyon_v7_report.json`, `SpaceShipSystems.cpp` | Add missing `"landing"` beams to `sovereign_v7` & `foundry_v7`, add C++ bow fallback if empty, and expand multi-deck interior `lights[]` (`bastion_v7` `6 -> 24`, `halcyon/sovereign/foundry` `5–7 -> 12–14`) | `8/8` V7 ships have `>= 2` landing/flood beams; `bastion_v7` utilizes 24-lamp pool |
| **`L1.7`** | Ship Beams, Cones, Nav/Strobes & Dimmer | `Source/SpaceGame/Private/SpaceShipParts.cpp`, `SpaceShip.cpp`, `Content/Materials/` (`MI_ShipBeam_VolumetricCone`) | Dual-angle beams (`-12°` gear-independent forward flood + `-68°` touchdown spot), translucent Fresnel volumetric beam cones, Port Red/Starboard Green/Stern White nav lights + `0.9 Hz` double-flash strobes, cockpit night auto-dimmer & `[Shift+L]` cabin cycle | `Lights == 0` kills all exterior lights/cones/strobes; `0` shadows; `< 0.15 ms` GPU per ship |
| **`L1.8`** | Automated Gates & Live Dusk Showcases | `Tools/tests/test_lighting_system_audit.py`, `Source/SpaceGame/Private/SpaceKitTest.cpp` | Add `-SunElevation=<deg>` showcase override (`+32°` day vs `-3°` dusk / `-14°` night) + automated CPU audit suite in `run_all_quality_gates.py` | 100% pass across all 4 domains + day/dusk side-by-side live PNG proofs |

---

## 8. Live UE 5.8 Day + Dusk Verification Checkpoints

Every Track L1 ticket is verified by **both** deterministic CPU regression tests (`Tools/tests/test_lighting_system_audit.py`) and **live AWS UE 5.8 GPU captures** at midday (`+32°` sun), civil dusk (`-2°` sun), and night (`-14°` sun):

### 8.1 Automated CPU Quality Gate (`Tools/tests/test_lighting_system_audit.py`)
1. **City Exterior Coverage Gate:** Assert `12/12` Port Meridian pads & `6/6` Mos Karran pads within `25 m` of an apron flood; `>= 95%` of `87` Meridian catwalk anchors & `6/6` `maze_fork_anchors` within `35 m` of an exterior lamp; `0` cool/blue (`B > R * 0.9`) exterior lamps in `mos_karran_v2.json`.
2. **Outpost Coverage Gate:** Assert all `65/65` Arden & Kharis outposts have `>= 3` authored/auto-mapped lamps, and **all `9` sites with `Z <= -6 m` geometry** (including `arden_loc_43`, `arden_loc_44`, `kharis_loc_15`) have `>= 2` sub-surface lights at `Z <= -3 m`.
3. **V7 Ship Lighting Gate:** Assert **`8/8` V7 ships** have `>= 1` cockpit/bridge lamp, `>= 2` `"landing"` mounts (`0` missing on `sovereign_v7` & `foundry_v7`), and `bastion_v7` has `>= 18` interior lamps.
4. **C++ Wiring Gate:** Assert `SpaceGameMode.cpp` couples `Night` into `AutoExposureMinBrightness`, `SpaceSite.cpp` exposes `SetLightingContext` (no static `constexpr LampScale`), and `SpaceShipParts.cpp` supports forward `-12°` flood beams independent of `IsGearDown()`.

### 8.2 Live UE 5.8 Visual Verification Blitz (Day + Dusk/Night Pairings)

| Checkpoint | Live UE 5.8 Command / Harness | Exact Shots & Pass Criteria (AI Visual QA) |
| :--- | :--- | :--- |
| **CP-1: Procedural City Interiors (Day & Dusk)** | `-PlanetCityInteriorShowcase` (Day `+32°` & Dusk `-3°`) | 6 archetype shots (`luxury_civic_tower`, `market_shopfront_and_flat`, `industrial_workshop_bay`, `underworld_alley_tenement`, `seedy_dive_cantina_cellar`, `kharis_domed_bazaar_cantina`). Pass: zero blown-out white plaster (`EV100 8.8`), unmistakable color/mood separation between luxury gallery, underworld neon, foundry sodium, and warm Kharis lantern; zero wall-bleed. |
| **CP-2: Port Meridian V11 & Mos Karran V4 Dusk/Night Streets** | `-PlanetMeridianLiveShowcase -SunElevation=-3` & `-PlanetMosKarranLiveShowcase -SunElevation=-3` | Skyline overview (`1.8 km` glowing emissive fixture field), Cinderhook neon catwalk canyon, `maze_fork_twilight_5layer_interchange`, outer pad `pad_12`, Mos Karran souk alley lanterns & city gate. Pass: `<= 56` active pooled lights, `>= 30 FPS`, zero blacked-out alleys, warm amber Kharis atmosphere with zero blue Arden contamination. |
| **CP-3: Outpost Location-Distinct Lighting (Dusk)** | Outpost showcase (`Citadel Vanguard`, `Tideforge Smelter`, `Deepvein Gorge` `-140 m` mine, `Mos Karran` waystation) | Hangar bay, 360° HQ bridge tactical cyan holo, `864 m²` smelter molten crucible hot/cold split, `-8 m` citadel sub-level, `-44 m` mine gallery plasma-bore vs sodium lamps. Pass: deep mine shows zero sky bleed, smelter crucible pops in warm orange against cool high-bay catwalks. |
| **CP-4: V7 Ship Night Beams, Strobes & Cockpit Dimmer** | `-PlanetShipShowcase` & `-PlanetShipInteriorShowcase` (`-SunElevation=-12`) | External dusk/night hero shots of `wyvern_v7`, `sovereign_v7`, `foundry_v7`, `bastion_v7` with `Lights = 2` (visible forward Fresnel volumetric beam cones illuminating terrain/pads + red/green wingtip nav + double-flash strobe) vs `Lights = 0` (`nightjar_v7` 100% dark); internal night cockpit view (zero canopy washout) + `bastion_v7` 8-bay hangar floods. |

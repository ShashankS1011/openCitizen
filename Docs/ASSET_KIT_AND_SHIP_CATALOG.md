# SpaceGame UE 5.8 — Asset Kit, Hero Ship & World Location Catalog

> **Data-driven engineering reference** extracted directly from live manifests on disk:
> [modular_master_registry.json](../SourceAssets/generated/modular_master_registry.json),
> [v7_fleet_rebuild_summary.json](../SourceAssets/generated/ships_v7/v7_fleet_rebuild_summary.json),
> `Content/Ships/V7/*_report.json`, `Content/Data/ModularKits/*.json`,
> `Content/Places/{arden,kharis}_world_manifest.json`, and `Content/Places/CityInteriors/*_v2.json`.

---

## Executive Snapshot

| Domain | Verified Count | Key Technical Invariants |
|---|---:|---|
| **V7 Hero Ships** | **8** bespoke hulls (`14,880,750` tris) | `8/8` `100.0%` 2° binary `.glb` cockpit sightline clear & `0%` twin-MFD horizon occlusion (`-9.47°` top edge); `76` articulated parts, `16` turrets (`11` mesh pairs / `22` GLBs), `12` moving colliders, `6` shared Nanite door leaves; `8/8` watertight `_c.glb` collision; dead-matte `Coat = 0.0` Polaris PBR |
| **UE 5.8 Modular Kits** | **38** DataTable kits (**743** meshes) | `743/743` Nanite-configured in `Content/Data/ModularKits/*.json`; `1,041` total flagship parts (`37.63M` tris) in master registry; `0` translucent-on-Nanite conflicts post-polish |
| **Playable World Locations** | **67** (`2` megacities + `65` outposts) | `122,130` placed instances, `196` landing pads, `350` pre-computed Tier-2 city multi-room interiors (`4,581` rooms, `100.0%` BFS walkable), **`285` elevators** (`223` city + `62` outpost) |

---

## 1. Bespoke V7 Hero Ship Fleet (`8` Ships)

All `8` hero ships live under `SourceAssets/generated/ships_v7/<ship_id>/` (visual `<ship_id>.glb` + convex hull/interior collision `<ship_id>_c.glb`) with live C++ runtime reports in `Content/Ships/V7/<ship_id>_report.json`.

Pad compatibility follows `Source/SpaceGame/Private/SpaceServices.cpp`:
- Standard landing pads accept `LengthM <= Pad.SizeM + 14.0`.
- Heavy / XL Capital Berths (`>= 64 m` deck width, e.g., `128×64 m` fleet berths at Port Meridian Heavy Starport, Citadel Vanguard, and Citadel Red-Bastion) accept `BeamM <= Pad.SizeM + 18.0 && LengthM <= 180.0`.

| Ship (`ID`) | Registry / Builder | L × B × H (m) | Visual Tris | Bespoke Parts (Unique / Inst) | Walkable Interior (`Rooms / Elev / Stairs / Lights / Seats`) | 2° Cockpit Sightline | `_c.glb` Collision | Pad Compatibility Class | Polaris PBR Material Palette (`Coat = 0.0`) |
|---|---|---:|---:|---:|---:|---:|---|---|---|
| **Wyvern V7** (`wyvern_v7`) | `WYVERN // V7-01` — Tessel Yards | `25.4 × 22.0 × 6.1` | `947,696` | `8 / 17` | `4 / 0 / 0 / 8 / 2` | `100.0%` | `24 KB` PASS | **Small** (`>= 12 m`, all pads) | `GunshipDark`, `TitaniumSlate`, `PolarisBlue`, `ChalkLight`, `SCGreeble_Trim` |
| **Shrike V7** (`shrike_v7`) | `SHRIKE // VA-701` — Varda Aerospace | `19.0 × 15.4 × 3.8` | `434,830` | `8 / 14` | `0 / 0 / 0 / 4 / 1` *(hinged canopy + S1 bay)* | `100.0%` | `15 KB` PASS | **Small** (`>= 12 m`, all pads) | `HaveGlassStealth`, `AccentTeal`, `SCGreeble_Trim` |
| **Kestrel V7** (`kestrel_v7`) | `KESTREL // VA-711` — Varda Aerospace | `33.9 × 30.0 × 7.4` | `1,116,555` | `8 / 19` | `4 / 0 / 0 / 6 / 2` | `100.0%` | `19 KB` PASS | **Medium** (`>= 20 m`) | `HaveGlassStealth`, `PolarisBlue`, `SCGreeble_Trim` |
| **Nightjar V7** (`nightjar_v7`) | `NIGHTJAR // VA-719` — Varda Aerospace | `39.8 × 28.2 × 8.6` | `1,291,728` | `8 / 17` | `4 / 0 / 0 / 5 / 3` | `100.0%` | `32 KB` PASS | **Medium** (`>= 26 m`) | `HaveGlassStealth`, `PolarisBlue`, `SCGreeble_Trim` |
| **Sovereign V7** (`sovereign_v7`) | `SOVEREIGN // AW-703` — Aurelian Works | `46.7 × 28.4 × 14.1` | `1,733,870` | `8 / 29` | `5 / 0 / 1 / 6 / 5` | `100.0%` | `21 KB` PASS | **Large** (`>= 34 m`) | `AurelianChalk`, `TitaniumSlate`, `GunshipDark`, `PolarisBlue`, `SCGreeble_Trim` |
| **Halcyon V7** (`halcyon_v7`) | `HALCYON // KF-701` — Tessel Yards | `53.5 × 22.6 × 12.6` | `3,284,884` | `8 / 32` | `6 / 0 / 1 / 7 / 5` | `100.0%` | `26 KB` PASS | **Large** (`>= 40 m`) | `ChalkLight`, `TitaniumSlate`, `GunshipDark`, `PolarisBlue`, `SCGreeble_Trim` |
| **Foundry V7** (`foundry_v7`) | `FOUNDRY // AW-709` — Aurelian Works | `66.3 × 34.6 × 18.0` | `2,232,793` | `8 / 26` | `5 / 1 / 1 / 7 / 6` | `100.0%` | `33 KB` PASS | **Heavy / XL** (`>= 54 m`) | `AurelianChalk`, `GunshipDark`, `TitaniumSlate`, `PolarisBlue`, `SCGreeble_Trim` |
| **Bastion V7** (`bastion_v7`) | `BASTION // CD-701` — Concord Naval Yards | `156.8 × 77.3 × 43.7` | `3,838,394` | `8 / 39` | `5 / 1 / 4 / 8 / 4` *(multi-deck carrier + hangar)* | `100.0%` | `41 KB` PASS | **XL Capital Berth** (`128×64 m` / `>= 60 m` deck) | `GunshipDark`, `TitaniumSlate`, `ChalkLight`, `PolarisBlue`, `SCGreeble_Trim` |

### 1A. Phase A Fleet Articulation Inventory & Verified Twin Cockpit MFD Telemetry (`8/8` Ships)

Data-driven totals verified by `Tools/blender/ships_v7/v7_articulation.py`, `Tools/blender/ships_v7/v7_turret_splitter.py`, and `Tools/tests/test_ship_cockpit_mfd_sightlines.py` (`41/41` master quality gate suites PASS):

- **Fleet Articulation Totals:** **`76`** articulated sub-parts (landing gear struts, pistons, doors, boarding ramps, canopy/cargo hatches, elevators), **`16`** articulated turrets backed by **`11`** unique mesh pairs (**`22`** `base` + `guns` GLBs) with synthesized non-optional repairable `ESpaceBay::Turret` bays, **`12`** moving colliders (`5` walkable ramps/decks + `7` moving doors/hatches), and **`6`** shared manufacturer Nanite bulkhead door leaves under `/Game/Art/Ships/V7/SharedDoors/` (`SM_v7_door_{tessel_leaf,varda_chevron,aurelian_blast}_{l,r}`).
- **Twin 3D Cockpit MFD Sightline Guarantee (`ASpaceShip::BuildCockpitMfds()`):** Two angled `34.0 × 22.0 cm` (`768 × 480 px`) diegetic screens mounted at `(+72.0, ±24.0, -24.0) cm` from `pilot_eye` (`Slot 0` Left = `Power`, `Slot 1` Right = `SelfStatus`, `FRotationMatrix::MakeFromXZ(ToEyeDir, Up)`):
  - **Zero Horizon / Crosshair Occlusion (`0%`):** Top MFD edge sits strictly at **`-9.47°`** pitch (`7.47°` below the `±2°` forward horizon band), leaving a **`10.50°`** unobstructed central yaw corridor (`[-5.25°, +5.25°]`) and **`11.37°`** minimum 3D angular separation from the forward crosshair.
  - **Ergonomic Readability & Fit:** **`0.796 m`** pilot eye distance (corners `<= 0.821 m`, strictly within `[0.55, 1.05] m`), yaw `±[5.25°, 31.62°]` (`<= 38°`), pitch `[-25.42°, -9.47°]`, front-face dot **`1.0000`** center / **`0.9691`** worst corner (`>= 0.95`), and **`13.65 cm`** inter-MFD gap (`>= 2.0 cm`, zero overlap).

| Ship (`ID`) | Articulated Sub-Parts | Articulated Turrets | Moving Colliders (`Walkable`) | Shared Door Leaf Kit (`/Game/Art/Ships/V7/SharedDoors/`) | Cockpit / Bridge Envelope | Twin MFD Top Edge / Dist / Gap | Min Interior Wall Clearance |
|---|---:|---:|---:|---|---|---|---:|
| **Wyvern V7** (`wyvern_v7`) | `12` | `1` | `1` (`1`) | `tessel` (`SM_v7_door_tessel_leaf_{l,r}`) | `cockpit` | `-9.47°` / `0.796 m` / `13.65 cm` | `0.74 m` |
| **Shrike V7** (`shrike_v7`) | `11` | `0` | `0` (`0`) | _none (single-seat canopy)_ | `cockpit` | `-9.47°` / `0.796 m` / `13.65 cm` | `0.27 m` |
| **Kestrel V7** (`kestrel_v7`) | `6` | `1` | `1` (`0`) | `varda` (`SM_v7_door_varda_chevron_{l,r}`) | `tandem_cockpit` | `-9.47°` / `0.796 m` / `13.65 cm` | `0.39 m` |
| **Nightjar V7** (`nightjar_v7`) | `8` | `1` | `1` (`1`) | `varda` (`SM_v7_door_varda_chevron_{l,r}`) | `stealth_flight_deck` | `-9.47°` / `0.796 m` / `13.65 cm` | `1.09 m` |
| **Sovereign V7** (`sovereign_v7`) | `11` | `2` | `1` (`1`) | `aurelian` (`SM_v7_door_aurelian_blast_{l,r}`) | `command_bridge` | `-9.47°` / `0.796 m` / `13.65 cm` | `1.16 m` |
| **Halcyon V7** (`halcyon_v7`) | `9` | `2` | `1` (`1`) | `tessel` (`SM_v7_door_tessel_leaf_{l,r}`) | `cockpit` | `-9.47°` / `0.796 m` / `13.65 cm` | `0.98 m` |
| **Foundry V7** (`foundry_v7`) | `7` | `2` | `1` (`1`) | `aurelian` (`SM_v7_door_aurelian_blast_{l,r}`) | `mining_control_bridge` | `-9.47°` / `0.796 m` / `13.65 cm` | `1.21 m` |
| **Bastion V7** (`bastion_v7`) | `12` | `7` | `6` (`0`) | `tessel` (`SM_v7_door_tessel_leaf_{l,r}`) | `bridge` | `-9.47°` / `0.796 m` / `13.65 cm` | `1.12 m` |
| **Fleet Total (`8/8`)** | **`76`** | **`16`** (`11` pairs / `22` GLBs) | **`12`** (`5` walkable) | **`6`** unique Nanite leaves (`3` kits × L/R) | **`8/8`** contained | **`0%` horizon occlusion** | **`>= 0.27 m` PASS** |

### Polaris 4K PBR Material Ladder (`Tools/unreal/build_sc_ship_materials.py`)

All `7` ship Material Instances parent `/Game/Materials/PBR/M_SpaceGame_TieredMaster` with `UseTriplanar = 1.0`, `Coat = 0.0`, `DustAmount = 0.0`, `MossAmount = 0.0`, and `Wetness = 0.0`:

| Material Instance | Source 4K Set | Calibrated Linear RGB | sRGB Approx | Roughness Range | Metallic |
|---|---|---:|---:|---:|---:|
| `MI_PBR_SCGreeble_Trim` | `sc_hull_greeble_trim_4k` | `(0.024, 0.029, 0.038)` | `(47, 51, 58)` | `0.48 – 0.66` | `0.52` |
| `MI_PBR_SCHull_HaveGlassStealth` | `sc_hull_panel_dark_4k` | `(0.028, 0.036, 0.050)` | `(50, 56, 65)` | `0.58 – 0.76` | `0.24` |
| `MI_PBR_SCHull_GunshipDark` | `sc_hull_panel_dark_4k` | `(0.039, 0.049, 0.064)` | `(58, 64, 73)` | `0.54 – 0.72` | `0.34` |
| `MI_PBR_SCHull_PolarisBlue` | `sc_hull_panel_light_4k` | `(0.031, 0.053, 0.086)` | `(53, 67, 83)` | `0.54 – 0.70` | `0.24` |
| `MI_PBR_SCHull_TitaniumSlate` | `sc_hull_panel_light_4k` | `(0.057, 0.069, 0.090)` | `(70, 76, 85)` | `0.52 – 0.68` | `0.36` |
| `MI_PBR_SCHull_ChalkLight` | `sc_hull_panel_light_4k` | `(0.088, 0.100, 0.117)` | `(85, 89, 96)` | `0.56 – 0.72` | `0.14` |
| `MI_PBR_SCHull_AurelianChalk` | `sc_hull_panel_light_4k` | `(0.092, 0.096, 0.097)` | `(86, 88, 88)` | `0.56 – 0.72` | `0.12` |

---

## 2. Active Modular Architecture & Micro-Kit Libraries (`38` UE DataTable Kits, `743` Meshes)

Master Registry Totals ([modular_master_registry.json](../SourceAssets/generated/modular_master_registry.json)):
- **50 flagship kits** (`1,041` visual parts, `37,634,700` tris; `218/218` collision-required parts `100.0%` valid) + **11 Tier-1 Micro-Kits** (`318` parts, `4.31M` tris) + **31 Tier-2/3 Culture Kits** (`523` parts, `30.31M` tris) + **8 Ship Modular Kits** (`200` parts, `3.02M` tris).
- **Post-`polish_city_pbr_materials.py` UE 5.8 Glazing Policy:** Eliminated `100%` of `BLEND_Translucent` on Nanite warnings (`0` remaining conflicts). Across the `307` live city meshes in UE 5.8, **`146`** were remapped to opaque Nanite reflective glazing (`MI_PBR_ArchGlass_CurtainWall`, `MI_PBR_ArchGlass_WarmDesert`, `MI_PBR_WaterBasin_Opaque` on `M_SpaceGame_ArchGlass_Opaque`), **`25`** walkable glass doors/storefronts were switched to non-Nanite transparent, and **`136`** were already opaque clean. All `15` matte architectural stone/plaster/adobe/sandstone MIs were hardened (`RoughMin >= 0.72`, `Wetness = 0.0`, Kharis `MossAmount = 0.0`).

### 2A. Macro Architectural, City & Outpost Structure Kits (`27` Kits, `421` Meshes)

| Kit ID | UE Content Folder | Meshes | Nanite (DT) | Primary City / Outpost Usage | Post-Polish Glazing Policy (`CurtainWall` / `WarmDesert` / `WaterBasin` / `NonNaniteTransp`) |
|---|---|---:|---:|---|---|
| `arden_outpost_v1` | `/Game/Art/Modular/arden_outpost_v1` | 10 | 10/10 | Meridian (7), Arden Outposts (8) | `4` CurtainWall, `2` NonNaniteTransp, `4` Opaque |
| `cargo_hub_v1` | `/Game/Art/Modular/cargo_hub_v1` | 10 | 10/10 | Meridian (8), Arden (9), Kharis (1) | `5` CurtainWall, `1` NonNaniteTransp, `4` Opaque |
| `city_diversity_interiors_kit` | `/Game/Art/Modular/city_diversity_interiors_kit` | 12 | 12/12 | Meridian (12), Mos Karran (4), Kharis (3) | `6` CurtainWall, `6` NonNaniteTransp *(walk-in storefronts)* |
| `city_diversity_interiors_kit_w2` | `/Game/Art/Modular/city_diversity_interiors_kit_w2` | 12 | 12/12 | Meridian (12), Mos Karran (2), Kharis (3) | `6` CurtainWall, `6` NonNaniteTransp *(walk-in storefronts)* |
| `city_diversity_interiors_kit_w3` | `/Game/Art/Modular/city_diversity_interiors_kit_w3` | 12 | 12/12 | Meridian (12), Mos Karran (1), Kharis (1) | `4` CurtainWall, `2` WaterBasin, `6` NonNaniteTransp |
| `groundworks_kit` | `/Game/Art/Modular/groundworks_kit` | 15 | 15/15 | Meridian (12), Arden (15), Kharis (12) | `15` Opaque PBR (clean) |
| `homestead_v3` | `/Game/Art/Modular/homestead_v3` | 14 | 14/14 | Meridian (7) | `7` CurtainWall, `1` NonNaniteTransp, `6` Opaque |
| `kharis_wall_gate_kit` | `/Game/Art/Modular/kharis_wall_gate_kit` | 14 | 14/14 | Mos Karran (14) | `14` Opaque PBR (clean) |
| `macro_arch_kit` | `/Game/Art/Modular/macro_arch_kit` | 18 | 18/18 | Arden Outposts (8) | `18` Opaque PBR (clean) |
| `megacity_industrial_v1` | `/Game/Art/Modular/megacity_industrial_v1` | 10 | 10/10 | Meridian (5) | `7` CurtainWall, `1` NonNaniteTransp, `2` Opaque |
| `megacity_v6` | `/Game/Art/Modular/megacity_v6` | 13 | 13/13 | Meridian (12), Arden Outposts (4) | `13` Opaque PBR (clean) |
| `military_v3` | `/Game/Art/Modular/military_v3` | 26 | 26/26 | Meridian (8), Arden (14), Kharis (7) | `5` CurtainWall, `21` Opaque |
| `military_v4_5` | `/Game/Art/Modular/military_v4_5` | 18 | 18/18 | Meridian (3), Arden (18), Kharis (18) | `18` Opaque PBR (clean) |
| `mine_pit_kit` | `/Game/Art/Modular/mine_pit_kit` | 6 | 6/6 | Arden (6), Kharis (6) | `6` Opaque PBR (clean) |
| `mine_v3` | `/Game/Art/Modular/mine_v3` | 10 | 10/10 | Arden (7), Kharis (7) | `8` CurtainWall, `2` Opaque |
| `outpost_interior_frontier_kit` | `/Game/Art/Modular/OutpostInteriorFrontierKit` | 12 | 12/12 | Kharis Outposts (12) | `4` WarmDesert, `8` Opaque |
| `outpost_interior_industrial_kit` | `/Game/Art/Modular/OutpostInteriorIndustrialKit` | 18 | 18/18 | Arden (18), Kharis (16) | `10` CurtainWall, `8` Opaque |
| `outpost_interior_military_kit` | `/Game/Art/Modular/OutpostInteriorMilitaryKit` | 23 | 23/23 | Arden (22), Kharis (22) | `17` CurtainWall, `2` NonNaniteTransp, `4` Opaque |
| `refinery_v2` | `/Game/Art/Modular/refinery_v2` | 24 | 24/24 | Arden (1), Kharis (12) | `3` CurtainWall, `21` Opaque |
| `refinery_v3` | `/Game/Art/Modular/refinery_v3` | 12 | 12/12 | Meridian (6), Arden (12), Kharis (10) | `8` CurtainWall, `4` Opaque |
| `shanty_modular` | `/Game/Art/Modular/FrontierShanty` | 32 | 32/32 | Mos Karran (28), Kharis (29) | `10` WarmDesert, `22` Opaque |
| `shanty_v2` | `/Game/Art/Modular/shanty_v2` | 26 | 26/26 | Mos Karran (12), Kharis (10) | `17` WarmDesert, `9` Opaque |
| `shanty_v3` | `/Game/Art/Modular/shanty_v3` | 12 | 12/12 | Meridian (6), Mos Karran (7), Kharis (11) | `12` Opaque PBR (clean) |
| `ship_kit_exterior_paneling` | `/Game/Art/Ships/Kits/ExteriorPaneling` | 24 | 24/24 | Ship kits / drydock reserve | `1` CurtainWall, `23` Opaque |
| `starport_town_v2` | `/Game/Art/Modular/starport_town_v2` | 10 | 10/10 | Meridian (8), Arden (10), Kharis (4) | `8` CurtainWall, `1` WaterBasin, `1` NonNaniteTransp |
| `urban_street_kit` | `/Game/Art/Modular/urban_street_kit` | 16 | 16/16 | Meridian (16) | `11` CurtainWall, `5` Opaque |
| `vesper_glacier_city_kit` | `/Game/Art/Modular/vesper_glacier_city_kit` | 16 | 16/16 | Vesper alpine/glacier reserve | `10` CurtainWall, `6` Opaque |

### 2B. Tier-1 Micro-Kit Prop & Streetscape Libraries (`11` Kits, `322` Meshes)

| Kit ID | UE Content Folder | Meshes | Nanite (DT) | Primary City / Outpost Usage | Post-Polish Glazing Policy |
|---|---|---:|---:|---|---|
| `micro_kit` | `/Game/Art/Modular/MicroKit` | 50 | 50/50 | Arden (15), Kharis (7) | `5` CurtainWall, `45` Opaque |
| `micro_kit_frontier` | `/Game/Art/Modular/MicroKitFrontier` | 30 | 30/30 | Meridian (16), Mos Karran (9), Arden (9), Kharis (8) | `13` CurtainWall, `1` NonNaniteTransp, `16` Opaque |
| `micro_kit_hangar_armory` | `/Game/Art/Modular/MicroKitHangarArmory` | 24 | 24/24 | Meridian (12), Mos Karran (10), Arden (14), Kharis (14) | `11` CurtainWall, `13` Opaque |
| `micro_kit_high_society` | `/Game/Art/Modular/MicroKitHighSociety` | 24 | 24/24 | Meridian (17) | `11` CurtainWall, `3` WaterBasin, `1` NonNaniteTransp, `9` Opaque |
| `micro_kit_living_civic` | `/Game/Art/Modular/MicroKitLivingCivic` | 30 | 30/30 | Meridian (13), Arden (10), Kharis (4) | `13` CurtainWall, `1` NonNaniteTransp, `16` Opaque |
| `micro_kit_transit_systems` | `/Game/Art/Modular/MicroKitTransitSystems` | 24 | 24/24 | Meridian (17) | `15` CurtainWall, `9` Opaque |
| `micro_kit_underworld_grunge` | `/Game/Art/Modular/MicroKitUnderworldGrunge` | 24 | 24/24 | Meridian (22), Mos Karran (13), Arden (6), Kharis (8) | `4` CurtainWall, `20` Opaque |
| `micro_kit_urban_streetscape` | `/Game/Art/Modular/MicroKitUrbanStreetscape` | 24 | 24/24 | Meridian (24), Mos Karran (2) | `10` CurtainWall, `1` WaterBasin, `1` NonNaniteTransp, `12` Opaque |
| `micro_kit_variants` | `/Game/Art/Modular/MicroKitVariantsW1` | 32 | 32/32 | Meridian (2), Arden (6), Kharis (1) | `32` Opaque PBR (clean) |
| `micro_kit_variants_w2` | `/Game/Art/Modular/MicroKitVariantsW2` | 32 | 32/32 | Arden (2), Kharis (1) | `32` Opaque PBR (clean) |
| `micro_kit_vertical_and_maritime` | `/Game/Art/Modular/MicroKitVerticalityAlley` | 24 | 24/24 | Meridian (15) | `13` CurtainWall, `11` Opaque |

> **DataTable Totals (`38` kits):** `743` meshes (`743/743` Nanite-configured in DataTables); glazing policy across all `743` meshes = `215` `MI_PBR_ArchGlass_CurtainWall` + `31` `MI_PBR_ArchGlass_WarmDesert` + `7` `MI_PBR_WaterBasin_Opaque` + `30` non-Nanite transparent walkable portals + `460` clean opaque PBR.

---

## 3. Active World Locations (`67` Playable Sites Across Arden & Kharis)

### 3A. Flagship Playable Capital Megacities (`2` Cities, `350` Tier-2 Multi-Room Interiors, `223` Elevators)

| Capital Megacity | Planet / File | Footprint (`flat_r` / `blend_r`) | Exterior Instances / Unique Parts | Pads / NPC Spots / Walk Paths / Lights | Live V2 Interior Sidecar (`Content/Places/CityInteriors/`) | Tier-1 Seeds / Tier-2 Full Shells | Rooms / Walls / Doors / Props | Canonical Elevators | Validation Gate |
|---|---|---:|---:|---:|---|---:|---:|---:|---|
| **Port Meridian V11** | Arden (`meridian_v2.json`) | `680 m` / `4,700 m` | `52,020` / `274` | `12` / `137` / `3,411` / `596` | `meridian_v11_interior_manifest_v2.json` | `25,236` / **`200`** | `2,996` / `3,453` / `2,259` / `20,425` | **`155`** | `100.0%` BFS (`2,841/2,841` rooms), `0` protrusions, `0` overlaps |
| **Mos Karran V4** | Kharis (`mos_karran_v2.json`) | `465 m` / `980 m` | `51,782` / `102` | `6` / `112` / `205` / `238` | `mos_karran_v4_interior_manifest_v2.json` | `2,880` / **`150`** | `1,585` / `1,494` / `1,120` / `10,950` | **`68`** | `100.0%` BFS (`1,517/1,517` rooms), `0` protrusions, `0` overlaps |
| **Megacity Subtotal** | `2` capitals | — | `103,802` | `18` / `249` / `3,616` / `834` | `2` live V2 sidecars (`bServices = true` on both) | `28,116` / **`350`** | `4,581` / `4,947` / `3,379` / `31,375` | **`223`** | `100.0%` PASS |

### 3B. Streamed Planetary Outposts (`65` Outposts, `223` Walkable `oii_*` Interior Modules, `62` Elevators)

| Planet / Manifest | Outpost Sites | Exterior + Interior Instances | Landing Pads | Working Elevators | NPC Spots | Lights | Walkable `oii_*` Room Modules | Furnished `mk_*` MicroKit Props | Distinct Archetypes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **Arden Outposts** (`arden_world_manifest.json`, `arden_loc_01..50`) | **50** | `11,824` | `146` | **`50`** | `615` | `475` | `192` | `2,197` | **18** archetypes *(tiny relay/survey/fuel/wharf/prospect, small mining/freight/wharf/garrison/timber, medium town/citadel/pit-mine/refinery, large military superbase/megamine/megatown/deepwater refinery)* |
| **Kharis Outposts** (`kharis_world_manifest.json`, `kharis_loc_01..15`) | **15** | `6,504` | `32` | **`12`** | `166` | `125` | `31` | `516` | **15** pairwise distinct archetypes *(moisture homestead, ridge relay, nomad cache, canyon watchtower, salvage yard, trade waystation, desert garrison, smuggler hideout, moisture post, bazaar town, desert refinery, canyon starport, cliff village, abyssal quarry, desert citadel)* |
| **Outpost Subtotal** | **65** | `18,328` | `178` | **`62`** | `781` | `600` | `223` | `2,713` | `65/65` audited PASS (flush thresholds, zero floor curbs, `91–311` props/site) |

### 3C. Combined World Totals (`67` Locations)

- **Total Locations:** `67` (`2` capital megacities + `50` Arden outposts + `15` Kharis outposts)
- **Total Placed Instances:** `122,130` (`103,802` megacity + `18,328` outpost)
- **Total Landing Pads:** `196` (`18` megacity + `178` outpost — supporting Small, Medium, Large, Heavy, and `128×64 m` XL Capital Berths)
- **Total Pre-Computed / Walkable Interiors:** `350` Tier-2 city multi-room shells (`4,581` rooms, `31,375` props) + `223` walkable outpost `oii_*` rooms (`2,713` MicroKit props)
- **Total Working Elevators:** **`285`** (`223` hydrated canonical city elevators + `62` outpost building/mine-cage elevators)
- **Total Populated NPC Spots & Lights:** `1,030` NPC spots (`249` city + `781` outpost) and `1,434` authored site lights (`834` city + `600` outpost)

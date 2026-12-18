# SpaceGame UE 5.8 Asset Library & Nanite Production Status

**Generated:** `2026-12-08T23:36:53Z`  
**Target Pipeline:** Unreal Engine 5.8 (**AWS NVIDIA L4 Vulkan/DX12 SM6 + Nanite + Lumen + Automatic Mac Metal SM5 Fallback**)  
**Registry JSON:** [`SourceAssets/generated/modular_master_registry.json`](../SourceAssets/generated/modular_master_registry.json)  
**UE5 Bridge:** [`Tools/unreal/tiered_materials.py`](../Tools/unreal/tiered_materials.py) + [`Tools/unreal/import_modular_kits.py`](../Tools/unreal/import_modular_kits.py) + [`Tools/unreal/compose_ue_locations.py`](../Tools/unreal/compose_ue_locations.py)  
**Integration Runbook:** [`Docs/UE5_INTEGRATION_GUIDE.md`](UE5_INTEGRATION_GUIDE.md)

---

## Executive Production Summary

| Metric | Value | Gate |
| :--- | :---: | :---: |
| Tier-1 Shared Micro-Subcomponent Kits | **11** (`318` parts, `7,541,058` tris) | PASS |
| Tier-2/3 Production Location Culture Kits | **32** (`537` parts, `34,328,462` tris) | PASS |
| Tier-2 Ship Company Modular Kits | **8** (`200` parts, `3,016,610` tris) | PASS |
| Total Approved Modular Kits & Unique Parts | **51 kits / 1055 parts** | PASS |
| Visual GLBs Validated (`glTF 2.0`) | **1055 / 1055** | PASS |
| Tier-2/3 Required Paired Collision Meshes (`_c.glb`) | **218 / 218 (100.0%)** | PASS |
| Total Unique Modular Library Geometry | **44,886,130 tris** (avg `42,546` tris/part) | PASS |
| Approved V5.5 Hero Ships (Default Import) | **16 ships** (`wyvern_v7`, `shrike_v7`, `halcyon_v7`, `bastion_v7`, `kestrel_v7`, `sovereign_v7`, `nightjar_v7`, `foundry_v7`, `wyvern_v6`, `shrike_v6`, `halcyon_v6`, `bastion_v6`, `kestrel_v6`, `sovereign_v6`, `nightjar_v6`, `foundry_v6`) | PASS |
| Approved Hero Ship Unique Geometry | **32,314,706 tris** (16 ship GLBs) | PASS |
| Combined Approved Production Geometry | **77,200,836 unique tris** | PASS |
| Zero Helicopter `H` Pad Audit | **0 violations** | PASS |
| Shared Real Scanned PBR Sets + Aliases | **15 / 15 CC0 scans + `forged_gunmetal`** | PASS |
| Shared 2K UI & Signage Decal Atlases | **5 / 5 ready** | PASS |

---

## 1A. Tier-1 Shared Micro-Subcomponent Library

| Kit | Parts | Collision Strategy | Total Tris | Avg Tris/Part | Zero `H` | UE5 Destination |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **micro_kit** (`micro_kit`) | 50 | Auto/Simple (`0` paired) | 573,218 | 11,464 | PASS | `/Game/Art/Modular/MicroKit` |
| **micro_kit_frontier** (`micro_kit_frontier`) | 30 | Auto/Simple (`0` paired) | 654,696 | 21,823 | PASS | `/Game/Art/Modular/MicroKitFrontier` |
| **micro_kit_variants** (`micro_kit_variants`) | 32 | Auto/Simple (`0` paired) | 1,041,566 | 32,549 | PASS | `/Game/Art/Modular/MicroKitVariantsW1` |
| **micro_kit_variants_w2** (`micro_kit_variants_w2`) | 32 | Auto/Simple (`0` paired) | 943,392 | 29,481 | PASS | `/Game/Art/Modular/MicroKitVariantsW2` |
| **micro_kit_living_civic** (`micro_kit_living_civic`) | 30 | Auto/Simple (`0` paired) | 650,244 | 21,675 | PASS | `/Game/Art/Modular/MicroKitLivingCivic` |
| **micro_kit_hangar_armory** (`micro_kit_hangar_armory`) | 24 | Auto/Simple (`0` paired) | 795,810 | 33,159 | PASS | `/Game/Art/Modular/MicroKitHangarArmory` |
| **micro_kit_underworld_grunge** (`micro_kit_underworld_grunge`) | 24 | Auto/Simple (`0` paired) | 457,488 | 19,062 | PASS | `/Game/Art/Modular/MicroKitUnderworldGrunge` |
| **micro_kit_high_society** (`micro_kit_high_society`) | 24 | Auto/Simple (`0` paired) | 453,096 | 18,879 | PASS | `/Game/Art/Modular/MicroKitHighSociety` |
| **micro_kit_transit_systems** (`micro_kit_transit_systems`) | 24 | Auto/Simple (`0` paired) | 586,794 | 24,450 | PASS | `/Game/Art/Modular/MicroKitTransitSystems` |
| **micro_kit_urban_streetscape** (`micro_kit_urban_streetscape`) | 24 | Auto/Simple (`0` paired) | 749,588 | 31,233 | PASS | `/Game/Art/Modular/MicroKitUrbanStreetscape` |
| **micro_kit_vertical_and_maritime** (`micro_kit_vertical_and_maritime`) | 24 | Auto/Simple (`0` paired) | 635,166 | 26,465 | PASS | `/Game/Art/Modular/MicroKitVerticalityAlley` |

---

## 1B. Tier-2/3 Production Location Cultures (32 Flagship Kits)

| Culture | Parts | Collision `_c.glb` | Total Tris | Avg Tris/Part | Interiors / Portals / Stairs | Zero `H` | UE5 Destination |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **megacity_v3** (`megacity_v3`) | 24 | 24/24 (100%) | 1,258,884 | 52,454 | 6 / 3 / 1 | PASS | `/Game/Art/Modular/megacity_v3` |
| **megacity_v2** (`megacity_v2`) | 30 | 30/30 (100%) | 207,116 | 6,904 | 13 / 8 / 2 | PASS | `/Game/Art/Modular/megacity_v2` |
| **military_v3** (`military_v3`) | 26 | 26/26 (100%) | 645,866 | 24,841 | 15 / 2 / 1 | PASS | `/Game/Art/Modular/military_v3` |
| **refinery_v2** (`refinery_v2`) | 24 | 24/24 (100%) | 817,214 | 34,051 | 10 / 1 / 1 | PASS | `/Game/Art/Modular/refinery_v2` |
| **shanty_v2** (`shanty_v2`) | 26 | 26/26 (100%) | 489,510 | 18,827 | 21 / 7 / 2 | PASS | `/Game/Art/Modular/shanty_v2` |
| **homestead_v2** (`homestead_v2`) | 30 | 30/30 (100%) | 414,686 | 13,823 | 18 / 6 / 2 | PASS | `/Game/Art/Modular/homestead_v2` |
| **mine_v2** (`mine_v2`) | 28 | 28/28 (100%) | 258,346 | 9,227 | 19 / 3 / 1 | PASS | `/Game/Art/Modular/mine_v2` |
| **orbital_v2** (`orbital_v2`) | 30 | 30/30 (100%) | 247,084 | 8,236 | 21 / 7 / 1 | PASS | `/Game/Art/Modular/orbital_v2` |
| **macro_arch_kit** (`macro_arch_kit`) | 18 | 0/18 (100%) | 1,540,356 | 85,575 | 3 / 2 / 1 | PASS | `/Game/Art/Modular/macro_arch_kit` |
| **megacity_v6** (`megacity_v6`) | 13 | 0/13 (100%) | 453,864 | 34,913 | 1 / 1 / 0 | PASS | `/Game/Art/Modular/megacity_v6` |
| **megacity_industrial_v1** (`megacity_industrial_v1`) | 10 | 0/10 (100%) | 487,182 | 48,718 | 2 / 0 / 0 | PASS | `/Game/Art/Modular/megacity_industrial_v1` |
| **military_v4_5** (`military_v4_5`) | 18 | 0/18 (100%) | 2,469,388 | 137,188 | 7 / 0 / 0 | PASS | `/Game/Art/Modular/military_v4_5` |
| **shanty_v3** (`shanty_v3`) | 12 | 0/12 (100%) | 630,422 | 52,535 | 5 / 3 / 1 | PASS | `/Game/Art/Modular/shanty_v3` |
| **homestead_v3** (`homestead_v3`) | 14 | 0/14 (100%) | 417,744 | 29,839 | 4 / 0 / 0 | PASS | `/Game/Art/Modular/homestead_v3` |
| **refinery_v3** (`refinery_v3`) | 12 | 0/12 (100%) | 2,536,226 | 211,352 | 3 / 1 / 0 | PASS | `/Game/Art/Modular/refinery_v3` |
| **orbital_v3** (`orbital_v3`) | 12 | 0/12 (100%) | 564,274 | 47,023 | 4 / 0 / 0 | PASS | `/Game/Art/Modular/orbital_v3` |
| **starport_town_v2** (`starport_town_v2`) | 10 | 0/10 (100%) | 1,796,404 | 179,640 | 5 / 2 / 0 | PASS | `/Game/Art/Modular/starport_town_v2` |
| **mine_v3** (`mine_v3`) | 10 | 0/10 (100%) | 2,960,768 | 296,077 | 2 / 2 / 0 | PASS | `/Game/Art/Modular/mine_v3` |
| **arden_outpost_v1** (`arden_outpost_v1`) | 10 | 0/10 (100%) | 1,199,354 | 119,935 | 2 / 1 / 0 | PASS | `/Game/Art/Modular/arden_outpost_v1` |
| **cargo_hub_v1** (`cargo_hub_v1`) | 10 | 0/10 (100%) | 2,234,970 | 223,497 | 4 / 1 / 2 | PASS | `/Game/Art/Modular/cargo_hub_v1` |
| **groundworks_kit** (`groundworks_kit`) | 15 | 0/15 (100%) | 707,604 | 47,174 | 1 / 0 / 2 | PASS | `/Game/Art/Modular/groundworks_kit` |
| **urban_street_kit** (`urban_street_kit`) | 16 | 0/16 (100%) | 810,420 | 50,651 | 3 / 1 / 3 | PASS | `/Game/Art/Modular/urban_street_kit` |
| **mine_pit_kit** (`mine_pit_kit`) | 6 | 0/6 (100%) | 157,840 | 26,307 | 0 / 0 / 0 | PASS | `/Game/Art/Modular/mine_pit_kit` |
| **city_diversity_interiors_kit** (`city_diversity_interiors_kit`) | 12 | 0/12 (100%) | 2,263,096 | 188,591 | 7 / 2 / 5 | PASS | `/Game/Art/Modular/city_diversity_interiors_kit` |
| **city_diversity_interiors_kit_w2** (`city_diversity_interiors_kit_w2`) | 12 | 0/12 (100%) | 3,136,556 | 261,380 | 10 / 7 / 2 | PASS | `/Game/Art/Modular/city_diversity_interiors_kit_w2` |
| **city_diversity_interiors_kit_w3** (`city_diversity_interiors_kit_w3`) | 12 | 0/12 (100%) | 2,069,838 | 172,486 | 11 / 3 / 4 | PASS | `/Game/Art/Modular/city_diversity_interiors_kit_w3` |
| **outpost_interior_military_kit** (`outpost_interior_military_kit`) | 23 | 0/23 (100%) | 1,258,704 | 54,726 | 23 / 7 / 6 | PASS | `/Game/Art/Modular/OutpostInteriorMilitaryKit` |
| **outpost_interior_industrial_kit** (`outpost_interior_industrial_kit`) | 18 | 0/18 (100%) | 923,896 | 51,328 | 18 / 6 / 4 | PASS | `/Game/Art/Modular/OutpostInteriorIndustrialKit` |
| **outpost_interior_frontier_kit** (`outpost_interior_frontier_kit`) | 12 | 0/12 (100%) | 382,870 | 31,906 | 12 / 6 / 1 | PASS | `/Game/Art/Modular/OutpostInteriorFrontierKit` |
| **kharis_wall_gate_kit** (`kharis_wall_gate_kit`) | 14 | 0/14 (100%) | 282,700 | 20,193 | 7 / 9 / 3 | PASS | `/Game/Art/Modular/kharis_wall_gate_kit` |
| **vesper_glacier_city_kit** (`vesper_glacier_city_kit`) | 16 | 0/16 (100%) | 54,420 | 3,401 | 7 / 8 / 1 | PASS | `/Game/Art/Modular/vesper_glacier_city_kit` |
| **jakku_village_kit** (`jakku_village_kit`) | 14 | 9/14 (100%) | 650,860 | 46,490 | 3 / 5 / 0 | PASS | `/Game/Art/Modular/jakku_village_kit` |

---

## 1C. Tier-2 Ship Company Modular Asset Libraries (8 Manufacturers — 200 Parts)

| Ship Kit | Parts | Grid (`W × H`) | Total Tris | Avg Tris/Part | Unique Mats | Zero `H` | UE5 Destination |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **ship_kit_tessel_yards** (`tessel_yards`) | 40 | 2.0m × 2.6m | 670,002 | 16,750 | 34 | PASS | `/Game/Art/Ships/Kits/TesselYards` |
| **ship_kit_varda_aerospace** (`varda_aerospace`) | 36 | 2.0m × 2.6m | 577,794 | 16,050 | 35 | PASS | `/Game/Art/Ships/Kits/VardaAerospace` |
| **ship_kit_aurelian_concord** (`aurelian_concord`) | 36 | 4.0m × 3.2m | 896,790 | 24,911 | 39 | PASS | `/Game/Art/Ships/Kits/AurelianConcord` |
| **ship_kit_exterior_paneling** (`exterior_paneling_kit`) | 24 | 2.0m × 1.0m | 259,892 | 10,829 | 18 | PASS | `/Game/Art/Ships/Kits/ExteriorPaneling` |
| **ship_kit_tessel_yards_v7_ext** (`tessel_yards_v7_ext`) | 16 | 2.0m × 1.0m | 138,962 | 8,685 | 18 | PASS | `/Game/Art/Ships/Kits/TesselYardsV7Ext` |
| **ship_kit_varda_concord_v7_ext** (`varda_concord_v7_ext`) | 16 | 2.0m × 1.0m | 148,012 | 9,251 | 35 | PASS | `/Game/Art/Ships/Kits/VardaConcordV7Ext` |
| **ship_kit_varda_aurelian_v7_ext** (`varda_aurelian_v7_ext`) | 16 | 2.0m × 1.0m | 171,882 | 10,743 | 33 | PASS | `/Game/Art/Ships/Kits/VardaAurelianV7Ext` |
| **ship_kit_varda_aurelian_heavy_v7_ext** (`varda_aurelian_heavy_v7_ext`) | 16 | 2.0m × 1.0m | 153,276 | 9,580 | 35 | PASS | `/Game/Art/Ships/Kits/VardaAurelianHeavyV7Ext` |

### Modular Kit Production Contracts
- Every approved part imports with **Nanite enabled** (`fallback_target = PERCENT_TRIANGLES`, `fallback_percent_triangles = 0.15` for automatic Mac Metal SM5 compatibility).
- All 8 legacy Tier-2/3 flagship culture kits maintain **100% paired `_c.glb` collision parity**; interior rooms, doorways, portals, airlocks, ship deck modules, and staircases automatically receive walkable complex-as-simple / paired collision preserving clearances for the player capsule (`R = 0.38 m, H = 1.80 m`).
- Each kit exports a UE5 JSON DataTable manifest to `Content/Data/ModularKits/<culture>_kit.json` consumed by `Tools/unreal/compose_ue_locations.py` (HISM instancer) and UE5 PCG.

---

## 2. Hero Ship Fleet

### Approved V5.5 Production Hero Ships (16 Ships — Imported by Default)

| Ship | Designation | Triangles | Materials | Dimensions (`L × W × H`) | Physical Bays / Conduits | Walkable Decks | UE5 Destination |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **wyvern_v7** (Wyvern V7 — Tessel Yards Bespoke Twin-Boom Lifting-Body Courier) | `WYVERN // V7-01` | 947,696 | 49 | 25.4m × 22.0m × 6.1m | 12 bays / 5 conduits | 1 deck(s) | `/Game/Art/Ships/V7/Wyvern` |
| **shrike_v7** (Shrike V7 — Varda Aerospace Bespoke Have-Glass V Stealth Interceptor) | `SHRIKE // VA-701` | 434,830 | 44 | 19.0m × 15.4m × 3.8m | 11 bays / 5 conduits | Fighter cockpit (ladder) | `/Game/Art/Ships/V7/Shrike` |
| **halcyon_v7** (Halcyon V7 — Tessel Yards Bespoke Split-Carapace 2-Deck Gunship Corvette) | `HALCYON // KF-701` | 3,284,884 | 52 | 53.5m × 22.6m × 11.8m | 11 bays / 5 conduits | 2 deck(s) | `/Game/Art/Ships/V7/Halcyon` |
| **bastion_v7** (Bastion V7 — Concord Naval Yards Bespoke 156m Fleet Capital Carrier) | `BASTION // CD-701` | 3,839,390 | 54 | 156.8m × 77.3m × 43.7m | 13 bays / 6 conduits | 5 deck(s) | `/Game/Art/Ships/V7/Bastion` |
| **kestrel_v7** (Kestrel V7 — Varda Aerospace Bespoke Asymmetric Twin-Boom Stealth Gunship) | `KESTREL // VA-711` | 1,116,555 | 50 | 33.9m × 30.0m × 7.4m | 9 bays / 5 conduits | 2 deck(s) | `/Game/Art/Ships/V7/Kestrel` |
| **sovereign_v7** (Sovereign V7 — Aurelian Works Bespoke Vaulted-Saucer Exploration Frigate) | `SOVEREIGN // AW-703` | 1,733,870 | 56 | 46.7m × 28.4m × 14.1m | 10 bays / 5 conduits | 2 deck(s) | `/Game/Art/Ships/V7/Sovereign` |
| **nightjar_v7** (Nightjar V7 — Varda Aerospace Bespoke Manta Have-Glass V Spec-Ops Corvette) | `NIGHTJAR // VA-719` | 1,291,728 | 52 | 39.8m × 28.2m × 8.6m | 9 bays / 5 conduits | 2 deck(s) | `/Game/Art/Ships/V7/Nightjar` |
| **foundry_v7** (Foundry V7 — Aurelian Works Bespoke 66m Heavy Mining & Ore-Refinery Leviathan) | `FOUNDRY // AW-709` | 2,232,793 | 55 | 66.3m × 34.6m × 18.0m | 11 bays / 6 conduits | 2 deck(s) | `/Game/Art/Ships/V7/Foundry` |
| **wyvern_v6** (Wyvern V6 — Tessel Yards Polaris-Grade Lifting-Body Courier / Dropship) | `WYVERN // V6` | 1,375,178 | 51 | 25.3m × 22.0m × 6.0m | 12 bays / 5 conduits | 1 deck(s) | `/Game/Art/Ships/V6/Wyvern` |
| **shrike_v6** (Shrike V6 — Varda Aerospace Have-Glass High-Granularity Stealth Interceptor) | `SHRIKE // V6` | 716,258 | 46 | 18.8m × 15.4m × 3.8m | 10 bays / 3 conduits | Fighter cockpit (ladder) | `/Game/Art/Ships/V6/Shrike` |
| **halcyon_v6** (Halcyon V6 — Tessel Yards Multi-Deck Exploration / Gunship Corvette (Sleek 5-Seat Cockpit Prow)) | `HALCYON // KF-207` | 3,652,088 | 53 | 54.7m × 22.5m × 13.5m | 11 bays / 5 conduits | 2 deck(s) | `/Game/Art/Ships/V6/Halcyon` |
| **bastion_v6** (Bastion V6 — Tessel Yards Polaris/Idris-Grade Heavy Fleet Capital Carrier) | `BASTION // CVN-01` | 4,300,670 | 52 | 155.6m × 77.3m × 43.7m | 12 bays / 5 conduits | 5 deck(s) | `/Game/Art/Ships/V6/Bastion` |
| **kestrel_v6** (Kestrel V6 — Varda Aerospace Twin-Boom Asymmetric Stealth Gunship) | `KESTREL // VA-11` | 1,438,740 | 51 | 33.9m × 30.0m × 7.4m | 9 bays / 4 conduits | 1 deck(s) | `/Game/Art/Ships/V6/Kestrel` |
| **sovereign_v6** (Sovereign V6 — Aurelian Works Asymmetric Salvage & Exploration Frigate) | `SOVEREIGN // AW-03` | 2,177,408 | 57 | 47.3m × 28.4m × 15.0m | 10 bays / 5 conduits | 2 deck(s) | `/Game/Art/Ships/V6/Sovereign` |
| **nightjar_v6** (Nightjar V6 — Varda Aerospace Stealth Recon & Spec-Ops Corvette) | `NIGHTJAR // VA-19` | 1,623,377 | 51 | 39.8m × 28.1m × 8.4m | 9 bays / 5 conduits | 1 deck(s) | `/Game/Art/Ships/V6/Nightjar` |
| **foundry_v6** (Foundry V6 — Aurelian Works Deep-Space Heavy Mining & Ore-Refinery Ship) | `FOUNDRY // AW-09` | 2,149,241 | 57 | 66.3m × 34.5m × 17.7m | 11 bays / 6 conduits | 2 deck(s) | `/Game/Art/Ships/V6/Foundry` |

### Archived / Legacy & Experimental Ships (Excluded from Default Import)

| Ship | Variants | Unique Tris | Status | Notes |
| :--- | :---: | :---: | :---: | :--- |
| `wyvern_v45` (Wyvern V4.5 Sculpted Hero Starfighter / Dropship (Legacy)) | 2 | 319,564 | `archived_v45_legacy` | Pass `--include-archived` or `--ships wyvern_v45` to import explicitly. |
| `ironclad_hauler` (Ironclad Heavy Industrial Freighter / Utility Tug) | 2 | 383,288 | `archived_experimental` | Pass `--include-archived` or `--ships ironclad_hauler` to import explicitly. |
| `vanguard_corvette` (Vanguard 65m Multi-Deck Angular Stealth Corvette & Deep-Space Escort) | 2 | 284,416 | `archived_experimental` | Pass `--include-archived` or `--ships vanguard_corvette` to import explicitly. |

---

## 3. Shared Tier-0 PBR, UI Screen & Architectural Signage Library

| Asset | Path | Status | Size |
| :--- | :--- | :---: | :---: |
| `scifi_pad_markings` | `SourceAssets/pbr_library/decals/scifi_pad_markings.png` | READY | 1234.6 KB |
| `decal_grime_leaks` | `SourceAssets/pbr_library/decals/decal_grime_leaks.png` | READY | 1161.8 KB |
| `decal_stencils` | `SourceAssets/pbr_library/decals/decal_stencils.png` | READY | 2114.4 KB |
| `ui_screens_atlas` | `SourceAssets/pbr_library/decals/ui_screens_atlas.png` | READY | 1271.8 KB |
| `scifi_signage_atlas` | `SourceAssets/pbr_library/decals/scifi_signage_atlas.png` | READY | 1798.6 KB |

### Material Graph Highlights (`Tools/unreal/tiered_materials.py`)
- **`M_SpaceGame_TieredMaster`**: Includes `MaterialQualitySwitch` — **High/Epic (AWS L4 Vulkan/DX12 SM6)** runs the full 6-map triplanar Climate × Wealth × Nanite WPO stack; **Low/Medium (Mac Metal SM5)** runs a 3-map (`<= 8` samplers) branch automatically.
- **`M_SpaceGame_UI_Screen`**: 4×4 tile-selectable OLED/scanline Lumen emissive material wired to `ui_screens_atlas.png` (16 bespoke aerospace displays — zero blank monitors).
- **`M_SpaceGame_DecalMaster` / `M_SpaceGame_Glass` / `M_SpaceGame_Emissive`**: Architectural signage, pad markings (zero helicopter `H`), Fresnel glass, and Lumen beacons.
- **`MI_PBR_ForgedGunmetal`**: Smooth dark brushed-titanium alias (`tint = (0.22, 0.24, 0.28)`, `roughness ~ 0.48`), keeping diamond-plate strictly on `MI_PBR_RustyGrate`.

---

## 4. Legacy / Superseded Prototype Kits (Archived — Not Imported by Default)

| Folder | Visual GLBs | Collision GLBs | Total Tris | Status |
| :--- | :---: | :---: | :---: | :--- |
| `atomic` | 28 | 28 | 41,720 | Archived (`legacy_archived`) |
| `city` | 8 | 7 | 534,716 | Archived (`legacy_archived`) |
| `city_modular` | 30 | 30 | 51,512 | Archived (`legacy_archived`) |
| `homestead_modular` | 30 | 30 | 317,094 | Archived (`legacy_archived`) |
| `ind_modular` | 27 | 27 | 157,096 | Archived (`legacy_archived`) |
| `industrial` | 8 | 8 | 1,019,978 | Archived (`legacy_archived`) |
| `military_modular` | 30 | 30 | 155,044 | Archived (`legacy_archived`) |
| `military_v2` | 30 | 30 | 145,252 | Archived (`legacy_archived`) |
| `mine_modular` | 30 | 30 | 463,496 | Archived (`legacy_archived`) |
| `ruins_modular` | 28 | 28 | 167,924 | Archived (`legacy_archived`) |
| `shanty_modular` | 32 | 32 | 373,494 | Archived (`legacy_archived`) |
| `station` | 6 | 5 | 374,196 | Archived (`legacy_archived`) |
| `station_modular` | 31 | 28 | 602,396 | Archived (`legacy_archived`) |

---

## 5. One-Command UE 5.8 Import & HISM Location Composition

```bash
# 1. Rebuild master asset registry & this status report (runs anywhere, no UE5 required)
python3 Tools/assets/build_master_registry.py

# 2. Verify full Nanite import plan + Helion 7-planet HISM location matrix offline
python3 Tools/unreal/import_modular_kits.py --dry-run
python3 Tools/unreal/compose_ue_locations.py --dry-run

# 3. Inside Unreal Editor 5.8 Python console (or via AWS L4 headless `Tools/cloud_ue.py script`):
#    Step A: Build Tiered PBR Master Materials + UI/Signage Atlases
#      import tiered_materials; tiered_materials.build_all()
#    Step B: Import the 4 V5.5 Hero Ships onto AWS UE 5.8
#      python3 Tools/cloud_ue.py script Tools/unreal/import_modular_kits.py \
#        --sync-in SourceAssets/generated/modular_master_registry.json \
#        --sync-in SourceAssets/generated/ships_v5 \
#        --env SPACEGAME_SHIPS=wyvern_v5,shrike_v5,halcyon_v5,bastion_v5 \
#        --env SPACEGAME_SKIP_KITS=1 \
#        --pull-content Content/Art/Ships/V5 --pull-content Content/Data/ModularKits
#    Step C: Import the 3 Ship Company Modular Kits (112 parts) onto AWS UE 5.8
#      python3 Tools/cloud_ue.py script Tools/unreal/import_modular_kits.py \
#        --sync-in SourceAssets/generated/modular_master_registry.json \
#        --sync-in SourceAssets/generated/ship_kits \
#        --env SPACEGAME_CULTURES=ship_kit_tessel_yards,ship_kit_varda_aerospace,ship_kit_aurelian_concord \
#        --env SPACEGAME_SKIP_SHIPS=1 \
#        --pull-content Content/Art/Ships/Kits --pull-content Content/Data/ModularKits
```

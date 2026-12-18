# SpaceGame Procedural 3D Multi-Level City Pathways & Weaving System

**Status:** Active Architectural Specification & Reusable Engine (`v1.0`)  
**Engine Module:** `Tools/sites/city_gen/pathway_graph_engine.py`  
**Verification Suite:** `Tools/tests/test_pathway_graph_engine.py`  
**Visual Proof Showcase:** `Tools/sites/city_gen/pathway_showcase_demo.py` → `SourceAssets/generated/cities/pathway_engine_v1/`  
**Governing Standards:** `Docs/MODULAR_GRAMMAR.md` (Permanent Design Laws #1–#7; human-scale clearances; strictly zero 2024 road cars/hovercars/asphalt crosswalks; strictly zero maritime/harbor bias in urban pathways)

---

## 1. Executive Summary & Core Vision

Large procedural sci-fi cities quickly feel flat, repetitive, and lifeless on foot when they rely on a single ground-level street grid with decorative skybridges sprinkled overhead. Real memorable urban spaces — and great explorable game cities — derive their fascination from **continuous, braided 3D route choice**: every trip across a district offers players at least 2–4 visually distinct paths weaving **below ground**, **through winding back-alleys and covered arcades**, **behind storefronts along gritty maintenance catwalks**, and **across continuous multi-block raised skypathways and vertical transit interchanges**.

`pathway_graph_engine.py` provides a **deterministic, planet-agnostic 3D multi-layer pathway graph generator, quantitative anti-boring analyzer, and validated GLB kit placement emitter** built directly on top of SpaceGame's existing modular kit ecosystem (`mkvm_*` verticality/alley parts, `mktr_*`, `mkst_*`, `mku_*`, `mkhs_*`, `cdi*`, `gw_*`, `urb_*`).

---

## 2. Diagnostic Audit of Existing `Tools/sites/city_gen/` Modules

Before designing `pathway_graph_engine.py`, we audited all existing reusable modules under `Tools/sites/city_gen/` and ran strict 3D topological diagnostics against SpaceGame's real city JSONs (`Content/Places/meridian_v2.json` and `Content/Places/mos_karran_v1.json`, read-only).

### 2.1 What Already Works Well
| Module | Verified Strengths |
| :--- | :--- |
| `alley_and_block_generator.py` | Clean planet-agnostic `48 m` block subdivider, rich district-matched Tier-1 micro-kit dressing (`mkst_*`, `mku_*`, `mkhs_*`, `mkf_*`), unobstructed `>= 2.6 m` central alley walk lanes with flush trench drains (`mkst_recessed_trench_drain_grate_4m`), and automatic stepped-terrace stair stitching (`gw_concrete_grand_stairs_8m` / `mkst_hillside_stair_railing_flight_4m`). |
| `transit_network_generator.py` | Clean BFS-verified hub-to-hub elevated Maglev (`mc6_elevated_maglev_viaduct_64m`) + street tram (`mktr_street_tram_articulated_car_12m`) + underground station (`cdi2_interior_underground_tram_station_24m`) builder with `road_cars == 0` and zero disconnected track stubs. |
| `vertical_layers_generator.py` | Strong localized hero vignettes (`build_sunken_multi_tier_plaza`, `build_hillside_stair_street`, `build_viaduct_underpass_plaza`, `build_rooftop_sky_garden`, `build_maintenance_catwalk_route`) using solid grounded pads (`gw_concrete_terrace_pad_*`) with zero floating stairs. |
| `neighborhood_patch_generator.py` | Eliminated outer-ring singleton confetti via cohesive paved Tier 1–3 patches (`PatchSpec`) with uniform enterable interiors (`100%` patches with enterables) and sand-blended frontier adobe mode for Mos Karran. |

### 2.2 Root Causes of Flat / Fragmented On-Foot Navigation (Empirical Baseline Diagnosis)
Auditing `Content/Places/meridian_v2.json` (Port Meridian, `509` walk paths, `18,285` instances) using strict 3D spatial snapping (`12 m XY, 3.0 m Z`, with cross-layer snapping for vertical connectors) revealed **five structural defects** that make large procedural cities feel flat or fragmented on foot:

1. **Isolated Single-Span Skybridges Instead of Continuous Raised Skypathway Loops:**
   - In `vertical_layers_generator.py:296`, `auto_span_district_skybridges()` uses `if (gx * 7 + gy * 13) % 5 != 0: continue` followed by `break` after placing one span.
   - **Measured Result on Port Meridian:** Out of `126` skybridges (`urb_pedestrian_skywalk_24m`), **`158` disconnected `L+1` fragments** form with **`avg_skypath_chain_length_m = 24.22 m`**, **`max_skypath_chain_length_m = 52.25 m`** (only `102.3 m` even at a generous `18 m` snap), and **`0` closed elevated loops**! Players cannot walk continuously across a neighborhood at elevated height — skybridges act as isolated bridges to nowhere.
2. **Disconnected 3D Vertical Endpoints (False 2D Connectivity):**
   - Skybridges (`+7.5 m` to `+13.5 m`) and rooftop sky-gardens (`33` placed) are emitted into `walk_paths` without guaranteed vertical stair/escalator/lift graph edges anchoring BOTH ends to street level.
   - **Measured Result:** Under realistic 3D snapping (`12 m XY, 3 m Z`), Port Meridian's walk graph fractures into **`228` components (`giant_component_pct = 53.41%`)**, with **`591` degree-1 dead-ends (`26.89%`)** and **`avg_branching_factor = 1.80`** (predominantly 1D linear spines).
3. **Zero Multi-Layer Route Choice (`multi_layer_route_diversity_pct = 0.0%`):**
   - Running shortest-path + layer-penalized alternate-path Dijkstra across `260` sampled O-D pairs (`>= 38 m` apart) yields **`0.0%` multi-layer route diversity** in both Port Meridian (`meridian_v2.json`) and Mos Karran (`mos_karran_v1.json`). Almost every A→B trip has only a single practical corridor.
4. **Stub-Only Below-Ground Pathways (`0.116 km` Total Across a 9.2 km City):**
   - Underground metro stations (`cdi2_interior_underground_tram_station_24m`) only record `6` vertical `6 m` drops (`36 m`) plus `2` short viaduct underpasses (`80 m`) — **zero subterranean pedestrian concourse loops**, **zero cross-avenue pedestrian underpasses**, and **zero connected sunken lightwell plazas**.
5. **Straight Grid Alley Slices & Missing Maintenance/Service Explorer Network:**
   - `alley_and_block_generator.py:811` cuts straight centerlines (`-22 m → +22 m, y = 0`) through blocks rather than dog-leg bent alleys with courtyard cut-throughs, and **`0` city-wide maintenance catwalk / pipe-alley routes** (`0.146 km` total in baseline) are woven behind storefronts.

---

## 3. Unified 3D Multi-Layer City Pathway Graph Architecture

### 3.1 The 5-Layer Z-Topology Standard

Every urban settlement is modeled as a single unified 3D graph `G = (V, E, C, H)` spanning five horizontal/sloped layers interlocked by explicit vertical connectors (`LV_vertical`) and multi-level transit interchanges (`H`):

| Layer ID | Elevation Band (rel. Ground) | Target Clear Width | Architectural Role & Explorer Experience | Primary Validated Modular Kit Assets (ZERO Road Cars / ZERO Maritime) |
| :--- | :---: | :---: | :--- | :--- |
| **`L-1_subsurface`** | `-5.0 m` to `-8.0 m` (lightwells at `-3.2 m`) | `4.5 – 6.8 m` | Subway/metro concourses, sunlit sunken lightwell courts, and illuminated cross-avenue pedestrian underpass tunnels. | `cdi2_interior_underground_tram_station_24m`, `mkvm_pedestrian_underpass_arch_rib_8m`, `mkvm_terraced_retaining_planter_wall_6m`, `mktr_contactless_fare_gate_bank_6m`, `mktr_platform_screen_door_bay_8m`, `mktr_ticket_holo_kiosk_2m`, `mktr_transit_route_map_wall_4m`, `mktr_suspended_direction_sign_4m` |
| **`L0_ground`** | `0.0 m` (+ terrain contours) | Promenades `12–16 m`; Alleys `2.2–4.2 m`; Arcades `3.2–4.5 m` | Primary pedestrian promenades & street-tram corridors braided with dog-leg narrow back-alleys, covered under-building arcades, pocket courtyards, market lanes & hillside stairs. | `mkvm_alley_overhead_lantern_span_6m`, `mkvm_alley_folding_noodle_table_2m`, `mkvm_alley_crate_barrel_alcove_3m`, `mkvm_holo_alley_directory_wall_3m`, `mkvm_tram_overhead_catenary_arch_10m`, `mktr_street_tram_articulated_car_12m`, `mktr_tram_boarding_canopy_shelter_10m`, `mkst_pedestrian_overhead_wayfinding_arch_8m`, `mkst_solar_shade_pergola_6m`, `mkst_recessed_trench_drain_grate_4m`, `cdi3_skybridge_arcade_galleria_28m`, `cdi3_underworld_noodle_alley_block_24m` |
| **`LM_maintenance`** | `-2.0 m` to `+14.0 m` (primary catwalks `+3.6..+4.2 m`) | `2.2 – 2.8 m` | Gritty alternate explorer routes tucked behind storefronts & alleys: steel-grate cantilevered catwalks, overhead pipe-run alleys, recessed service bulkhead doors & rooftop utility walks. | `mkvm_open_mezzanine_catwalk_6m`, `gw_industrial_deckway_16m`, `mkvm_armored_service_door_intercom_3m`, `mkvm_wall_hvac_condenser_stack_3m`, `mkvm_wall_utility_meter_cabinet_3m`, `mkvm_exterior_rain_downspout_pipe_6m`, `mku_tangled_pipe_manifold_4m`, `mku_rusted_fire_escape_landing_4m`, `mkst_exterior_conduit_cable_tray_6m`, `mku_hanging_cage_floodlight_2m` |
| **`L+1_skypath`** | `+5.5 m` to `+18.0 m` (primary `+6.5 m`, upper `+10.8 m`, roofs `+11..16 m`) | `3.8 – 4.8 m` | **Continuous multi-block raised skypathway chains & closed elevated loops**, cantilevered 2nd/3rd-story shopping galleries, glass skybridges & linked rooftop sky-gardens. | `mkvm_enclosed_glass_skybridge_8m`, `urb_pedestrian_skywalk_24m`, `mkvm_cantilever_balcony_rail_planter_4m`, `mkvm_rooftop_skygarden_pergola_6m`, `mkhs_curved_brass_glass_balustrade_4m`, `mkvm_vertical_district_address_pylon_5m`, `gw_plaza_courtyard_tile_16m`, `mktr_magrail_power_collector_pylon_6m` |
| **`L+2_skytransit`** | `+11.5 m` to `+14.0 m` | `3.85 m` track / `6.0 m` deck | Elevated sci-fi Maglev / Skytransit guideways passing directly through stacked multi-level Transit Interchanges. | `cdi3_elevated_tram_maglev_transfer_hub_32m`, `mktr_elevated_magrail_track_beam_16m`, `mktr_maglev_lead_cab_car_14m`, `mktr_maglev_passenger_coach_14m`, `mktr_magrail_power_collector_pylon_6m`, `mktr_acoustic_glass_noise_barrier_8m`, `mktr_overhead_departure_gantry_8m` |
| **`LV_vertical`** | Spans any 2–4 layers (`ΔZ = 1.8–18.0 m`) | `2.6 – 3.4 m` | Seamless vertical transitions: exterior panoramic glass lift shafts, dual-lane station escalators, narrow weathered stone-and-steel alley stairs & exterior service stairs. | `mkvm_exterior_glass_lift_shaft_12m`, `mktr_station_escalator_bank_8m`, `mkvm_narrow_alley_stair_flight_4m`, `mkst_hillside_stair_railing_flight_4m`, `gw_concrete_grand_stairs_8m` |

### 3.2 System Pipeline Flow

```mermaid
flowchart LR
    Inputs["City Inputs (CityBlockSpec, AvenueSpec, TransitLineSpec, terrain_fn)"] --> Profile["PathwayProfile Preset (metropolis_4layer / industrial_layered / frontier_lowtech / high_density_vertical)"]
    Profile --> Gen["generate_city_pathway_graph() (7-Pass Organic 3D Weaver)"]
    Inputs --> Gen
    Gen --> Graph["PathwayGraph (Nodes, Edges, VerticalConnectors, TransitHubNodes)"]
    Graph --> Analyzer["analyze_pathway_graph() (Multi-Path Dijkstra, Loops, Dead-Ends, Compliance)"]
    Graph --> Emitter["emit_pathway_placements() (Validated GLB Kit Parts + Deck Specs)"]
    Emitter --> Blender["Cloud GPU Cycles OptiX Previews (pathway_showcase_demo.py)"]
    Emitter --> UE5["UE 5.8 Nanite/Lumen Scene JSON (walk_paths_3d + instances)"]
```

### 3.3 Organic Weaving Rules (Anti-Boring Design Grammar)
Every procedural pass in `pathway_graph_engine.py` enforces six concrete architectural laws:

1. **Dog-Leg Alley Jogs (Never Sterile Straight Tubes):** Every internal block back-alley (`2.2–4.0 m` wide) inserts two lateral kinks (`±3.2–7.2 m` perpendicular offset) flanking a central pocket courtyard, plus a perpendicular covered under-building arcade (`3.2–4.5 m` wide). Players turn corners into glowing lanterns, noodle stalls, and stair mouths rather than staring down repetitive grid corridors.
2. **Braided Parallel Corridors:** Back-alleys, covered arcades, maintenance catwalks, raised skypathways, and subterranean underpasses run parallel AND transverse to primary promenades, docking at shared perimeter junction nodes every `~32 m` so players fluidly weave in and out of layers mid-block.
3. **Continuous Multi-Block Skypathway Rings (Zero Isolated Spans):** Raised skypathways (`+6.5 m`) are constructed from the block adjacency graph as continuous perimeter rings, plaza-crossing spines, and cantilevered 2nd-story gallery loops — guaranteeing unbroken elevated walks `>= 150–2,500 m` with multiple closed loops (`skypath_loop_count >= 1`).
4. **Sightline Landmark Pacing (`34–45 m`):** Every pocket courtyard, alley bend, sunken lightwell, and skypath junction places a distinct visual anchor (overhead wayfinding arch, illuminated vertical address pylon `mkvm_vertical_district_address_pylon_5m`, glowing lantern span, glass lift shaft, or sunken plaza fountain) so navigation is intuitive without minimap staring.
5. **Effortless Up/Down Vertical Density:** Every block receives at least one dedicated street↔skypath connector (alternating `glass_lift`, `escalator_bank`, and `stair_cascade`) plus rear `service_stair` access into `LM_maintenance` and covered `escalator_descent` / lightwell stairs into `L-1_subsurface`. At Transit Interchanges, all 4 tiers stack in a single legible vertical atrium (`-6 m ↔ 0 m ↔ +6.5 m ↔ +12 m`).
6. **Automatic Anti-Dead-End Loop Closure & 3D Giant-Component Stitching:** Pass 7 automatically detects disconnected 3D islands and degree-1 dead-end leaves, closing them into same-layer loops (`<= 78 m`) or vertical stair connections (`<= 36 m XY`) until `giant_component_pct >= 98%` and `dead_end_ratio < 8%`.

---

## 4. Planet & Settlement Tier Presets (Zero High-Tech Leakage)

Large capitals and poor outer-rim desert towns share the exact same `pathway_graph_engine.py` code while strictly respecting world-building culture via `PATHWAY_PROFILES`:

| Feature / Rule | `metropolis_4layer` (Port Meridian V9) | `industrial_layered` (Foundry / Refinery) | `frontier_lowtech` (Mos Karran) | `high_density_vertical` (Arcology Core) |
| :--- | :---: | :---: | :---: | :---: |
| Architectural Culture | `concord_civic` | `industrial_extraction` | `frontier_shanty` | `corporate_core` |
| `L-1_subsurface` Subways & Underpasses | Yes (`-6.0 m`, 78% cov) | Yes (`-5.5 m`, 72% cov) | **STRICTLY NO (`0.0 km`)** | Yes (`-6.5 m`, 92% cov) |
| Street Trams (`L0_ground`) | Yes (`0.0 m`) | Yes (`0.0 m`) | **STRICTLY NO (`0`)** | Yes (`0.0 m`) |
| Dog-Leg Back-Alleys & Courtyards | Yes (`2.6–4.0 m`) | Yes (`2.4–3.6 m`) | Yes (`2.2–3.6 m`, adobe & cloth) | Yes (`2.4–3.8 m`) |
| `LM_maintenance` Steel Catwalks & Pipe Alleys | Yes (`+3.8 m`, 82% cov) | **Heavy (`+3.6 m`, 100% cov)** | **STRICTLY NO (`0.0 km`)** | Yes (`+3.8 m`, 92% cov) |
| `L+1_skypath` Raised Skypathway Loops | Yes (`+6.5 m`, 1 tier) | Yes (`+6.0 m`, industrial) | **STRICTLY NO (`0.0 km`)** | **Yes (2 stacked tiers: `+6.5 m` & `+11.2 m`)** |
| Walkable Rooftop Trails | Sky-gardens (`+11.0 m`) | Utility roof decks (`+9.8 m`) | **Adobe roof plank trails (`+3.8 m`)** | Sky-gardens (`+16.0 m`) |
| `L+2_skytransit` Elevated Maglev | Yes (`+12.0 m`) | Yes (`+11.5 m`) | **STRICTLY NO (`0.0 km`)** | Yes (`+14.0 m`) |
| Vertical Connectors | Glass lifts, escalators, stairs | Escalators, steel stairs (0 glass lifts) | **Masonry exterior stairs ONLY** | High-density glass lifts & escalators |
| Forbidden Asset Auditor | 0 road cars, 0 maritime | 0 road cars, 0 maritime | **0 road cars, 0 maritime, 0 high-tech** | 0 road cars, 0 maritime |

---

## 5. Quantitative Anti-Boring Metrics: Baseline vs. `pathway_graph_engine.py`

All metrics below are computed by the **exact same `analyze_pathway_graph()` evaluator** (260 deterministic O-D pairs `>= 38 m` apart, strict 3D graph BFS, edge- & layer-disjoint alternate route Dijkstra):

| Quantitative Metric | Port Meridian Baseline (`meridian_v2.json`, 12 m/3 m snap) | Mos Karran Baseline (`mos_karran_v1.json`) | `metropolis_4layer` (260×260 m, 4×4 blks) | `industrial_layered` (260×260 m, 4×4 blks) | `frontier_lowtech` (260×260 m, 4×4 blks) | `high_density_vertical` (260×260 m, 4×4 blks) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Giant 3D Component %** (`>= 98%`) | `53.41%` (`228` comps) | `100.00%` | **`100.00%`** | **`100.00%`** | **`100.00%`** | **`100.00%`** |
| **Multi-Layer Route Diversity %** (`>= 70%` metro) | `0.00%` | `0.00%` | **`90.77%`** | **`87.31%`** | **`51.15%`** | **`89.23%`** |
| **Avg Skypath Chain Length** (`>= 150 m` metro) | `24.22 m` | `0.00 m` | **`1,977.80 m`** | **`1,977.67 m`** | **`0.00 m`** (strict) | **`1,448.58 m`** |
| **Max Skypath Chain Length** | `52.25 m` | `0.00 m` | **`2,501.93 m`** | **`2,501.93 m`** | **`0.00 m`** (strict) | **`2,709.82 m`** |
| **Closed Skypath Loops** | `0` | `0` | **`25`** | **`25`** | **`0`** (strict) | **`29`** |
| **Dead-End Ratio** (`< 8%`) | `26.89%` (`591`) | `32.63%` (`31`) | **`0.00%`** (`0`) | **`0.00%`** (`0`) | **`0.00%`** (`0`) | **`0.00%`** (`0`) |
| **Avg Branching Factor (3D Degree)** | `1.80` | `2.00` | **`3.49`** | **`3.47`** | **`3.11`** | **`3.54`** |
| **Vertical Transitions / km Ground** | `2.49 / km` | `0.00 / km` | **`16.25 / km`** (`113`) | **`16.24 / km`** (`113`) | **`1.92 / km`** (`15` masonry) | **`17.97 / km`** (`125`) |
| **Alley & Arcade Density (`km/km²`)** | `0.11` | `0.78` | **`63.16`** | **`63.20`** | **`60.56`** | **`63.15`** |
| **Sub-Surface Walkway Length (`km`)** | `0.116 km` | `0.000 km` | **`1.821 km`** | **`1.821 km`** | **`0.000 km`** (strict) | **`2.222 km`** |
| **Maintenance / Catwalk Route (`km`)** | `0.146 km` | `0.000 km` | **`1.852 km`** | **`2.089 km`** | **`0.000 km`** (strict) | **`2.172 km`** |
| **Rooftop Trail Length (`km`)** | `0.415 km` | `0.000 km` | **`1.280 km`** | **`1.280 km`** | **`1.280 km`** (adobe) | **`1.280 km`** |
| **Multi-Level Transit Interchanges (`>= 3` lvls)** | `6` | `0` | **`9`** | **`9`** | **`0`** (strict) | **`9`** |
| **Transit 120 m Coverage %** | `5.60%` | `0.00%` | **`100.00%`** | **`100.00%`** | **`0.00%`** (strict) | **`100.00%`** |
| **Forbidden Asset Violations** | `0` | `0` | **`0`** | **`0`** | **`0`** | **`0`** |

---

## 6. Concrete Integration Roadmap: Port Meridian V9 & Future Cities

To upgrade `Tools/sites/arden_meridian_city_builder.py` (Port Meridian V9) and any future capital/industrial/frontier settlement onto `pathway_graph_engine.py` with minimal churn:

### Phase 1 — Export District Block Grids as `CityBlockSpec` Lists
In `arden_meridian_city_builder.py`, each district (`d1_crescent_capitol`, `d2_west_midtown`, `d3_east_foundry`, `d4_valley_town`, `d5_alpine_ridge`, etc.) already constructs a `lot_map: dict[tuple[int, int], tuple[float, float, float]]` (currently passed into `vertical_gen.auto_span_district_skybridges()` around line 3250).
- Convert each district's `lot_map` into `list[CityBlockSpec]`, its boulevard centerlines into `list[AvenueSpec]`, and its `TransitNetworkGenerator` spines into `list[TransitLineSpec]`.
- Select the district's `PathwayProfile`:
  - `d1_crescent_capitol`, `d2_west_midtown` → `"metropolis_4layer"` (or `"high_density_vertical"` in core high-rise blocks)
  - `d3_east_foundry`, refinery core → `"industrial_layered"`
  - Outer rim desert towns (e.g., `kharis_mos_karran_builder.py`) → `"frontier_lowtech"`

### Phase 2 — Replace Fragmented Skybridge Modulo Loop with `generate_city_pathway_graph()`
- Replace the isolated `(gx * 7 + gy * 13) % 5` skybridge loop in `PHASE C3` (`arden_meridian_city_builder.py` line ~2531 / ~3250) with:
  ```python
  from Tools.sites.city_gen.pathway_graph_engine import (
      generate_city_pathway_graph,
      analyze_pathway_graph,
      emit_pathway_placements,
  )
  pw_graph = generate_city_pathway_graph(
      district_blocks, district_avenues, district_transit,
      terrain_fn=meridian_terrain_z, profile=district_profile, seed=profile.seed + 505,
  )
  pw_emit = emit_pathway_placements(pw_graph)
  pw_report = analyze_pathway_graph(pw_graph, check_placements=pw_emit["placements"])
  ```
- Feed `pw_emit["placements"]` directly into `arch.place(...)` (using the exact same `block_part_ids` + `instances` registry already consumed by UE 5.8 and `preview_arden_meridian.py`), and merge `pw_graph.to_walk_paths_3d()` into the city's `walk_paths` array!

### Phase 3 — Enforce Automated Anti-Boring CI Gates in City Validation
Add `pw_report` thresholds directly into every city JSON's `validation` block so regressions are impossible:
- `giant_component_pct >= 98.0`
- `dead_end_ratio < 0.08`
- `forbidden_asset_violations == []`
- For metropolis / industrial profiles: `multi_layer_route_diversity_pct >= 70.0`, `avg_skypath_chain_length_m >= 150.0`, `skypath_loop_count >= 1`, `subsurface_walkway_km > 0.5`, `maintenance_route_km > 0.5`.
- For `frontier_lowtech` profiles: `subsurface_walkway_km == 0.0`, `skypath_km == 0.0`, `skytransit_km == 0.0`, `alley_density_km_per_km2 >= 20.0`, `rooftop_trail_km > 0.2`.

### Phase 4 — UE 5.8 NavMesh & Vertical Traversal Wiring
- Each `VerticalConnector` record (`glass_lift`, `escalator_bank`, `escalator_descent`, `stair_cascade`, `service_stair`) exports exact `(x, y, z_bottom, z_top, yaw_deg)` coordinates so Unreal Engine 5.8's `UNavLinkProxy` / SmartLink generator automatically links Recast NavMesh islands across `-6 m`, `0 m`, `+3.8 m`, `+6.5 m`, and `+12.0 m` without manual level-designer touchups!

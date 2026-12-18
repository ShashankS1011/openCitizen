# SpaceGame Live Verification & Automated Test Matrix

This runbook documents SpaceGame's 4-tier automated quality, parity, and visual-verification harness spanning fast offline CPU gates, live AWS UE 5.8 Linux C++ automation tests, offscreen Vulkan SM6 visual showcases with luminance/wall-clip QA, and AWS Blender 5.2 Cycles OptiX proof pipelines.

---

## Quick-Reference Tier Matrix

| Tier | Harness / Entrypoint | Scope | Execution Target | Typical Wall Time |
| :--- | :--- | :--- | :--- | :--- |
| **1. Offline CPU Gates** | `python3 Tools/tests/run_all_quality_gates.py` | **38** suites (**289** tests) + UE 5.8 `.uasset` parity report | Local CPU | `~8–10s` |
| **1b. Strict Binary GLB Raycast** | `STRICT_EXPORTED_GLB=1 python3 -m unittest Tools/tests/test_ships_v7_cockpit_and_interiors.py -v` | Binary `.glb` cockpit sightline & interior raycast across all **8** V7 ships | Local CPU | `~2–4s` |
| **2. Live UE 5.8 C++ Tests** | `python3 Tools/cloud_ue.py test --filter SpaceGame.` | **28** headless UE 5.8.4 Linux C++ automation tests (incl. Phase A & Phase B VS1) | AWS NVIDIA L4 | `~20–50s` |
| **3. Live UE 5.8 Showcases + QA** | `python3 Tools/cloud_ue.py <showcase>` + `compose_live_ue_sheets.py` + `generate_showcase_gallery_md.py` | **9** live Vulkan SM6 showcases + automated luminance/wall-clip telemetry & 9-suite Markdown scorecard | AWS L4 + Local Pillow | `~1–3 min / suite` |
| **4. Cycles OptiX Proofs & Batch** | `python3 Tools/cloud_gpu.py blender <script>` | **4** Blender 5.2 Cycles OptiX render & V7 ship batch-rebuild pipelines | AWS NVIDIA L4 | `~1–6 min / job` |

> **Hardware Rule:** Always execute UE 5.8 Linux builds/tests/showcases via `Tools/cloud_ue.py` and Blender 5.2 Cycles OptiX renders/builds via `Tools/cloud_gpu.py` on the AWS NVIDIA L4 workstation — **never** run heavy Blender Cycles renders locally on Mac.

---

## Tier 1 — Offline / CPU Master Quality Gates (38 Suites / 289 Tests)

Run the full parallel CPU regression gate after any procedural city, outpost, interior, ship, articulation, lighting, MetaHuman animation, Smart-Object, or schema change:

```bash
python3 Tools/tests/run_all_quality_gates.py
# Optional worker count override:
python3 Tools/tests/run_all_quality_gates.py --jobs 8
```

`run_all_quality_gates.py` executes all **38** unit-test suites (**289/289** tests PASS in `~8.2s` wall time) in parallel alongside `Tools/tests/test_ue58_outposts_and_ships_parity.py --report` (verifying 50/50 Arden outposts, 17/17 Kharis places, 30/30 legacy places, 8/8 V7 ships, and 9/9 legacy `M_*` material folders).

### Complete 38-Suite Catalog (289 Tests)

#### Flagship Cities & Streamed Interiors (11 Suites — 81 Tests)
| Suite (`Tools/tests/<name>.py`) | Tests | Primary Guarantees Enforced |
| :--- | :---: | :--- |
| `test_meridian_v11_city_blocks` | 9 | Dense `96×48 m` city-block built coverage (`>= 58%`), `0` empty grey voids, `141` wall-anchored skybridges, `87` steel catwalk spans |
| `test_meridian_v11_transit_and_districts` | 4 | Independent 3D geometry proof: `0` disconnected rail stubs, `0` off-track trams, `0` floating skybridges/catwalks, `100%` 3D walk nets, district purity |
| `test_mos_karran_v4_city_blocks` | 10 | `2.45 km` continuous perimeter wall, `6` gates, zero-collar density (`>= 90%`), domes, rooftop trails, vaulted arch-bridges, dog-leg alleys, `0` Arden/modern leaks |
| `test_city_architectural_diversity` | 6 | Per-district building Shannon entropy (`H = 4.775 b` Meridian / `3.138 b` Mos Karran), inter-district JSD, `<= 45 m` neighbor interior non-monotony, multi-tier verticality |
| `test_city_interior_matcher` | 14 | `100%` exterior shell coverage (`25,236` Meridian / `2,880` Mos Karran Tier-1 seeds; `200` / `150` Tier-2 shells), `0` protrusions, `0.0000 m` flush doorway error, `100%` 3D BFS, `0` sparse rooms, `< 35 MB` manifest cap |
| `test_city_ue58_asset_parity` | 8 | `100.00%` live UE 5.8 `.uasset` parity across `meridian_v2.json`, `mos_karran_v2.json`, and both V2 city interior manifests |
| `test_city_pbr_materials_audit` | 7 | PBR material catalogue roles, roughness/metallic ranges, texture atlas & palette integrity |
| `test_ue58_performance_and_nanite_budget` | 5 | HISM instance batching, Nanite triangle budgets, draw-call & cull-distance ceilings |
| `test_playable_city_wiring` | 6 | `ASpaceSite::Build()` schema parity (`pads`, `npc_spots`, `walk_paths`, `lights`, `clear_boxes`, `player_spots`, `approach`), sidecar auto-arm, stroller capping, `SpaceGameMode` boot spawning |
| `test_player_traversal_and_elevator_ux` | 5 | Sidecar & exterior elevator shaft alignment, cab clearance, stop labels, multi-floor traversal UX |
| `test_live_traffic_and_npc_safety` | 7 | NPC walk-net clearance, pad/rail safety separation, live traffic corridor bounds |

#### Planetary Outposts (4 Suites — 22 Tests)
| Suite (`Tools/tests/<name>.py`) | Tests | Primary Guarantees Enforced |
| :--- | :---: | :--- |
| `test_outpost_interiors_audit` | 5 | Walk-in interior accessibility, lighting & prop density across Arden & Kharis outposts |
| `test_outpost_natural_placement` | 6 | Granular `clear_boxes[]`, `bTreesAndRocksOnly` flight/apron clearing, BFS walkability, XL capital-ship berths |
| `test_outpost_interior_variator` | 5 | Deterministic seeded interior layout & storytelling prop variation across outpost archetypes |
| `test_outpost_visual_variety_and_elevators` | 6 | Visual theme contrast, structural elevation & working elevator parity across all outpost tiers |

#### V7 Hero Fleet Ships & Articulation (11 Suites — 109 Tests)
| Suite (`Tools/tests/<name>.py`) | Tests | Primary Guarantees Enforced |
| :--- | :---: | :--- |
| `test_v7_ships_architect` | 14 | Wyvern & Citadel V7 architectural grammar, proportions, room & exterior contracts |
| `test_v7_kestrel_sovereign_architect` | 14 | Kestrel & Sovereign V7 architectural grammar, proportions & multi-deck contracts |
| `test_v7_nightjar_foundry_architect` | 15 | Nightjar & Foundry V7 architectural grammar, industrial hull & interior contracts |
| `test_v7_shrike_bastion_architect` | 15 | Shrike & Bastion V7 architectural grammar, combat hull & interior contracts |
| `test_v7_fleet_shipyard_wiring` | 5 | `Content/Ships/V7/*_report.json` shipyard registration, visual & collision `.uasset` parity |
| `test_v7_boarding_and_combat_wiring` | 5 | Walk-in boarding ramps/airlocks, weapon hardpoints & combat hit-zone wiring |
| `test_ships_v7_cockpit_and_interiors` | 16 | Cockpit canopy sightlines, room connectivity, stairs/elevators & binary `.glb` mesh raycast |
| `test_ships_v7_systems_and_damage_parity` | 7 | Power, reactor, shield, thruster & damage-state component parity across all 8 V7 ships |
| `test_v7_articulated_importer` | 7 | Headless UE 5.8 articulated V7 ship part & shared door-leaf importer (`Tools/unreal/import_v7_articulated_ships.py`) |
| `test_v7_articulation_batch` | 6 | Batch V7 articulation plan builder & partition validation across all 8 V7 hulls (`76` parts, `6` shared door leaves) |
| `test_v7_turret_articulation` | 5 | V7 articulated turret splitting (`16` turrets across all 8 ships), pitch pivots, muzzle vectors & weapon mounts |

#### Phase A Cross-Track Integrity, Lighting & World Coherence (5 Suites — 37 Tests)
| Suite (`Tools/tests/<name>.py`) | Tests | Primary Guarantees Enforced |
| :--- | :---: | :--- |
| `test_permanent_law_7_and_quality_gates` | 6 | Permanent Law #7 (zero modern-Earth vehicles/traffic lights/crosswalks) & cross-planet isolation across all **77** canonical shipping artifacts |
| `test_planet_biome_and_prop_coherence` | 5 | Biome-to-architecture coherence across `50` Arden + `15` Kharis outposts, `1,434` lights RGB/lumens sanity, `1,030` NPC roles vs `SpaceNpcLife.cpp`, natural `flat_radius_m` & `clear_boxes[]` |
| `test_world_site_spacing_and_blending` | 6 | `>= 2.5–3.7 km` site spacing, capital flat/blend radii, zero footprint/stamp overlap across Arden & Kharis manifests |
| `test_live_lighting_standards` | 8 | Track L1 V7 forward searchlights & zoned interior lamps, Meridian/Mos Karran warm-desert lighting invariants, 65 outposts & subsurface mines, `SpaceLightingShowcase.cpp` & `SpaceLightingStandardsTest.cpp` parity |
| `test_phase_a_integrity_gates` | 12 | Cross-track Phase A regression gate across UI-SC (8 MFDs, `MaxConcurrentRTs == 12`, zero ad-hoc `FLinearColor(`, 9-suite CLI/QA agreement), A1 (6-phase FSM, `0.72` door handoff, `<= 250 KB` PCM, 8/8 V7 articulation), S-FULL (19 Seam A telemetry fields, 16/16 turret bays, `ForwardBeamLight` 180k cd / 180 m), and L1 (Underworld `5200K`/`2600K`, 65 outposts, `bShowcaseOwnsExposure`) |

#### Phase B MetaHuman Animation, Smart Objects, Combat Cover & Living World NPCs (7 Suites — 40 Tests)
| Suite (`Tools/tests/<name>.py`) | Tests | Primary Guarantees Enforced |
| :--- | :---: | :--- |
| `test_prop_interaction_registry` | 5 | Vertex-derived 3D `.glb` slot bounds, entry clearance, seat heights & galaxy-wide Smart-Object slot coverage (`33,731` live slots across `49` props + V7 ships) |
| `test_metahuman_anim_manifest` | 6 | 1:1 `slot_kind` recipes, 4 RigLogic facial mood presets (`Neutral`/`Cheerful`/`Defensive`/`Angry`), 16 GASP locomotion/combat overlays, UE 5.8 Linux plugin audit |
| `test_phase_b_end_to_end_contracts` | 6 | Cross-contract Phase B VS1 parity spanning `prop_interaction_registry.json`, `metahuman_anim_manifest.json`, `SpaceSmartObjectRegistry.{h,cpp}`, and `SpaceNpcSchedule.{h,cpp}` |
| `test_metahuman_retarget_script` | 5 | Offline verification of headless AWS UE 5.8 MetaHuman IK Rig / Control Rig / GASP batch retargeting script (`build_metahuman_retarget_and_rig.py`) |
| `test_combat_and_cover_stances` | 7 | Phase B VS2 combat/cover/armed-patrol/CQC spec (`combat_cover_and_weapon_stances.json`), 100% verbatim parity with `SpaceNpcSchedule.{h,cpp}`, 25 real deployed low/high cover props & ship HOTAS/turret IK |
| `test_smart_object_contextual_anims` | 5 | Offline verification of Smart-Object `ContextualAnimSceneAsset` & montage builder (`build_smart_object_contextual_anims.py`) |
| `test_npc_living_world_density` | 6 | Phase B living-world civilian population simulator, 24-hour circadian crowd balance, and Near/Mid/Far MetaHuman LOD performance budget validation |

### Tier 1b — Strict Exported Binary `.glb` Raycast Gate

By default, `test_ships_v7_cockpit_and_interiors.py` runs binary glTF triangle raycasting on every up-to-date exported `.glb` and skips stale GLBs awaiting a GPU batch export. Before shipping or after running `rebuild_all_v7_batch.py`, enforce the strict gate unconditionally across **all 8** exported V7 ship `.glb` binaries:

```bash
STRICT_EXPORTED_GLB=1 python3 -m unittest Tools/tests/test_ships_v7_cockpit_and_interiors.py -v
```

---

## Tier 2 — Live AWS UE 5.8 Linux C++ Automation Tests (28 Tests)

Compile `SpaceGameEditor` for Linux Development on the AWS NVIDIA L4 and run all **28** live UE 5.8 C++ automation tests:

```bash
# 1. Incremental C++ build on AWS UE 5.8.4 Linux
python3 Tools/cloud_ue.py build

# 2. Run all 28 live C++ automation tests
python3 Tools/cloud_ue.py test --filter SpaceGame.

# Targeted sub-filter examples (pass --no-sync if workspace is already synced):
python3 Tools/cloud_ue.py test --filter SpaceGame.UI. --no-sync
python3 Tools/cloud_ue.py test --filter SpaceGame.Site. --no-sync
python3 Tools/cloud_ue.py test --filter SpaceGame.Ship. --no-sync
python3 Tools/cloud_ue.py test --filter SpaceGame.Lighting. --no-sync
python3 Tools/cloud_ue.py test --filter SpaceGame.NPC. --no-sync
```

### Complete 28-Test C++ Automation Catalog

| Category | Automation Test Filter | Source File (`Source/SpaceGame/Private/Tests/`) | Phase / Track |
| :--- | :--- | :--- | :--- |
| **Planet Core (3)** | `SpaceGame.PlanetCore.Link` | `PlanetCoreLinkTest.cpp` | Core |
| | `SpaceGame.PlanetCore.Stamps` | `PlanetStampsAndSiteTest.cpp` | Core |
| | `SpaceGame.PlanetCore.WorldManifests` | `PlanetStampsAndSiteTest.cpp` | Core |
| **Sites, Interiors, Doors & Lifts (5)** | `SpaceGame.Site.AxisAlignment` | `PlanetStampsAndSiteTest.cpp` | Core |
| | `SpaceGame.Site.CityInteriors` | `SpaceCityInteriorsTest.cpp` | City Interiors V2 |
| | `SpaceGame.Site.CityInteriorStreamingRuntime` | `SpaceCityInteriorsTest.cpp` | City Interiors V2 |
| | `SpaceGame.Site.Elevators` | `SpaceElevatorTest.cpp` | Phase A Track A1 (live-verified) |
| | `SpaceGame.Site.SlidingDoors` | `SpaceElevatorTest.cpp` | Phase A Track A1 (live-verified) |
| **Ships, Systems & Kinematics (4)** | `SpaceGame.Ship.V6Parity` | `SpaceShipV6Test.cpp` | Fleet V6/V7 |
| | `SpaceGame.Ship.V7Parity` | `SpaceShipV6Test.cpp` | Fleet V7 |
| | `SpaceGame.Ship.Elevators` | `SpaceElevatorTest.cpp` | Phase A Track A1 |
| | `SpaceGame.Ship.SystemsAndKinematics` | `SpaceShipV6Test.cpp` | Phase A Track A1 + S-FULL (live-verified) |
| **Diegetic UI & Lighting (2)** | `SpaceGame.UI.DiegeticScreens` | `SpaceDiegeticScreenTest.cpp` | Phase A Track UI-SC (live-verified) |
| | `SpaceGame.Lighting.Standards` | `SpaceLightingStandardsTest.cpp` | Phase A Track L1 (live-verified) |
| **MetaHuman Smart Objects & NPCs (2)** | `SpaceGame.NPC.SmartObjects` | `SpaceSmartObjectTest.cpp` | Phase B VS1 (live-verified) |
| | `SpaceGame.NPC.DailyRoutines` | `SpaceNpcScheduleTest.cpp` | Phase B VS1 (live-verified) |
| **Crew & Skills (2)** | `SpaceGame.CrewConscience` | `SpaceCrewTest.cpp` | Core |
| | `SpaceGame.Skills` | `SpaceSkillsTest.cpp` | Core |
| **World Simulation (10)** | `SpaceGame.World.Runs`, `.War`, `.Vassal`, `.Sway`, `.Underground`, `.Company`, `.Keep`, `.Slips`, `.Houses`, `.Host` | `SpaceWorldTest.cpp` | Core |

---

## Tier 3 — Live AWS UE 5.8 Vulkan SM6 Showcases (9 Suites) + Visual QA

All **9** offscreen Vulkan SM6 showcases run headlessly on AWS NVIDIA L4 via `Tools/cloud_ue.py` and pull raw PNGs back to `Saved/Shots/`. Every showcase accepts `--res-x`, `--res-y`, `--extra`, and `--no-sync` (`arden_showcase` also accepts `--sites`).

### All 9 Live UE 5.8 Showcase Commands

| # | Suite Slug | Showcase Command | Raw PNG Pattern (`Saved/Shots/`) | What It Proves Live in UE 5.8 Vulkan SM6 |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `city_int` | `python3 Tools/cloud_ue.py city_interior_showcase` | `city_int_live_*.png` | Track Q6 streamed multi-room city interiors (Luxury Tower 1F/Upper + Underworld Tenement 1F/Upper) |
| 2 | `meridian` | `python3 Tools/cloud_ue.py meridian_live_showcase` | `meridian_live_*.png` | Port Meridian V11 live full city: Grand Boulevard Plaza (+2 m), Industrial Alley Catwalks, Streamed Tier-2 Lobby Interior, Elevated 3/4 Overview |
| 3 | `mos_karran` | `python3 Tools/cloud_ue.py mos_karran_live_showcase` | `mos_karran_live_*.png` | Mos Karran V4 live desert city: Shaded Souk Lane (+1.7 m), Rooftop Adobe Terrace Trail, Streamed Domed Cantina Interior, Elevated 3/4 Medina & Dunes |
| 4 | `arden` | `python3 Tools/cloud_ue.py arden_showcase --sites arden_loc_43,arden_loc_25,arden_loc_42` | `arden_live_*.png` | Arden flagship outposts, natural terrain integration (`bTreesAndRocksOnly` flight/apron clearing) & XL capital-ship berths |
| 5 | `kharis_outposts` | `python3 Tools/cloud_ue.py kharis_outpost_showcase` | `kharis_outpost_live_*.png` | Kharis flagship outposts: Citadel Red-Bastion Aerial & Hangar/War-Room, Red-Slag 864 m² Smelter Hall, Sirocco Arch Adobe Courtyard |
| 6 | `fleet` | `python3 Tools/cloud_ue.py v6_fleet_showcase` | `v6_fleet_*.png` | Full 8-vessel V7 Star-Citizen fleet exterior lineup in live UE 5.8 lighting |
| 7 | `ship_int` | `python3 Tools/cloud_ue.py ship_interior_showcase` | `ship_int_live_*.png` | V7 ship pilot cockpit sightline POVs & walk-in multi-deck interiors |
| 8 | `diegetic_ui` | `python3 Tools/cloud_ue.py diegetic_screen_showcase` | `diegetic_ui_live_*.png` | **Track UI-SC (`6/6` shots live-verified `rc=0` PASS):** 8 interactive cockpit MFDs (Power/Shields/Weapons/Heat/SelfStatus/Target/Comms/Nav), 8F Elevator & Airlock B2 panels, Pad Alpha & Engineering diagnostics, Trade Kiosk & Unpowered Blackout |
| 9 | `lighting` | `python3 Tools/cloud_ue.py lighting_showcase` | `lighting_live_*.png` | **Track L1 (`8/8` shots captured):** Day +28° & Dusk/Night lighting audit across Meridian plaza/catwalks/luxury/underworld (EV100 8.8), Mos Karran dusk souk lanterns & adobe interior, Arden deep outpost/mine (-6°), and V7 ship night nav & 180 m forward searchlight |

### Automated Luminance / Wall-Clip QA & 9-Suite Gallery Scorecard

After pulling live UE 5.8 screenshots, run the two local Homebrew Pillow QA scripts (`--suite` accepts `city_int`, `meridian`, `mos_karran`, `arden`, `kharis_outposts`, `fleet`, `ship_int`, `diegetic_ui`, `lighting`, or `all`):

```bash
# 1. Compose compressed individual JPEGs (<350 KB, 1280x720), labeled contact sheets
#    (<=1400x1000, <460 KB), and automated per-shot luminance/wall-clip telemetry:
/opt/homebrew/bin/python3 Tools/unreal/compose_live_ue_sheets.py --suite all --pass-tag p4

# 2. Generate the 9-suite Phase A Markdown visual-QA scorecard across live UE 5.8 shots & locked Cycles proofs:
/opt/homebrew/bin/python3 Tools/unreal/generate_showcase_gallery_md.py --out /tmp/phase_a_gallery.md
```

**Automated Pixel QA Thresholds (`compose_live_ue_sheets.py` & `generate_showcase_gallery_md.py`):**
- `mean_luma < 18.0` → **`TOO_DARK`** (underexposed room, missing lights, or black sky/void)
- `mean_luma > 235.0` → **`BLOWN_OUT`** (overexposed highlight clip or runaway lamp lumens)
- `luma_std < 14.0` → **`FLAT_WALL_OR_BLANK_SUSPECT`** (camera clipped into wall/geometry or blank viewport)
- Output size gates: individual JPEGs `< 350 KB`, contact sheets `< 460 KB`, gallery scorecard cap `< 480 KB`.

---

## Tier 4 — AWS Blender 5.2 Cycles OptiX Proof & Ship-Batch Pipelines (4 Pipelines)

All Blender Cycles OptiX renders and multi-ship GLB rebuilds execute on the AWS NVIDIA L4 workstation via `Tools/cloud_gpu.py blender` (manage workstation lifecycle with `python3 Tools/cloud_gpu.py up`, `status`, and `stop`).

### 1. Port Meridian V11 Cycles OptiX Proof (`preview_arden_meridian.py`)
Modes: `--mode {v8, v9, v95, v10, v11, catwalks}` (default `v11`; options `--samples`, `--width`, `--height`, `--shots`).

```bash
python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_arden_meridian.py \
  --sync-in Content/Places/meridian_v2.json \
  --sync-out SourceAssets/generated/cities/arden_meridian -- --mode v11 --samples 44

# Dedicated industrial alley steel-catwalk proof:
python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_arden_meridian.py \
  --sync-in Content/Places/meridian_v2.json \
  --sync-out SourceAssets/generated/cities/arden_meridian -- --mode catwalks --samples 44
```

### 2. Mos Karran V4 Cycles OptiX Proof (`preview_kharis_mos_karran.py`)
Modes: `--mode {v3, audit16, alleys}` (also supports `--audit-16`, `--samples`, `--width`, `--height`, `--shots`, `--sheets-only`).

```bash
# Fast 4-up human-eye medina alleys, vaulted arch-bridges & linked rooftop trails proof:
python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_kharis_mos_karran.py \
  --sync-in Content/Places/mos_karran_v2.json \
  --sync-out SourceAssets/generated/cities/kharis_mos_karran -- --mode alleys --samples 40

# Full 16-view uncurated V4 city audit (4 aerials + 12 street-level walks):
python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_kharis_mos_karran.py \
  --sync-in Content/Places/mos_karran_v2.json \
  --sync-out SourceAssets/generated/cities/kharis_mos_karran -- --mode audit16 --samples 40
```

### 3. Multi-Room City Interior Cutaways & FPV Walkthroughs (`preview_city_interior_matcher.py`)
Modes: `--mode {default, kharis-variants}` (default renders 8 architectural cutaways + FPV walkthroughs & `city_int_v2_sheet.jpg`; `kharis-variants` renders the 4-up Mos Karran desert storytelling cutaway sheet).

```bash
# Standard 8-shot cutaway + 1.65 m eye-level FPV walkthrough gallery:
python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_city_interior_matcher.py \
  --sync-in Content/Places/CityInteriors \
  --sync-out SourceAssets/generated/city_interiors_v2 -- --mode default --samples 64

# Mos Karran V4 4-up desert storytelling interior cutaway proof:
python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/preview_city_interior_matcher.py \
  --sync-in Content/Places/CityInteriors \
  --sync-out SourceAssets/generated/city_interiors_v2 -- --mode kharis-variants --samples 56
```

### 4. Single-Shot V7 8-Ship Batch Rebuilder (`rebuild_all_v7_batch.py`)
Rebuilds all 8 V7 hero ships (`{ship}.glb`, `{ship}_c.glb`, `{ship}_report.json`, plus `v7_fleet_rebuild_summary.json`) in one headless Blender 5.2 invocation with clean scene/VRAM reset between ships. Supports `--ships`, `--no-render`, `--samples`, `--export-kit`, `--no-copy-content`, and offline CPU `--dry-run`.

```bash
# Offline preflight check (local CPU, no Blender required):
python3 Tools/blender/ships_v7/rebuild_all_v7_batch.py --dry-run

# Fast AWS GPU rebuild of all 8 GLBs + collision hulls + reports (skip studio renders):
python3 Tools/cloud_gpu.py blender Tools/blender/ships_v7/rebuild_all_v7_batch.py \
  --sync-in SourceAssets/generated/ship_textures \
  --sync-out SourceAssets/generated/ships_v7 \
  --sync-out Content/Ships/V7 -- --no-render

# Full AWS GPU rebuild + 6-angle Cycles OptiX studio inspection sheets:
python3 Tools/cloud_gpu.py blender Tools/blender/ships_v7/rebuild_all_v7_batch.py \
  --sync-in SourceAssets/generated/ship_textures \
  --sync-out SourceAssets/generated/ships_v7 \
  --sync-out Content/Ships/V7 -- --samples 64
```

---

## Standard Pre-Ship Verification Sequence

1. **Fast CPU Gate (`~8–10s`):** Run `python3 Tools/tests/run_all_quality_gates.py` (confirm **`38/38` suites / `289/289` tests PASS** and `100.00%` Arden/Kharis/Ship `.uasset` parity).
2. **Strict GLB Gate (when ships changed):** Run `STRICT_EXPORTED_GLB=1 python3 -m unittest Tools/tests/test_ships_v7_cockpit_and_interiors.py -v`.
3. **Live UE 5.8 Build + C++ Suite:** Run `python3 Tools/cloud_ue.py build` followed by `python3 Tools/cloud_ue.py test --filter SpaceGame.` (confirm **`28/28` PASS**, spanning PlanetCore, Sites/Doors/Elevators, V7 Ships/Kinematics, Diegetic UI, Lighting Standards, MetaHuman Smart Objects & NPC Daily Routines, Crew/Skills, and World Simulation).
4. **Live UE 5.8 Visual Proof & QA:** Run the affected `cloud_ue.py` showcase(s) across all **9** live suites (including `diegetic_screen_showcase` & `lighting_showcase`), compose sheets & luminance telemetry with `compose_live_ue_sheets.py`, verify `0` `TOO_DARK` / `BLOWN_OUT` / `FLAT_WALL_OR_BLANK_SUSPECT` flags via `generate_showcase_gallery_md.py --out <path>`, and visually inspect every contact sheet.
5. **GPU Cost Hygiene:** Run `python3 Tools/cloud_gpu.py stop` when AWS Cycles/UE runs conclude so compute drops to `$0/hr`.

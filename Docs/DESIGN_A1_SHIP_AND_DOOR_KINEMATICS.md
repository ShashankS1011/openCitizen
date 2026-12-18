# Track A1 Engineering Specification: Ship, Door & Elevator Mechanical Kinematics

**Status:** Engineering Design Blueprint (Ready for Phased Implementation)
**Scope:** All `8` Bespoke V7 Hero Ships (`wyvern_v7`, `shrike_v7`, `halcyon_v7`, `bastion_v7`, `kestrel_v7`, `sovereign_v7`, `nightjar_v7`, `foundry_v7`), all Tier-2 Streamed City Interiors (`350` full buildings, `3,379` interior doorways, `223` city elevators across Port Meridian V11 & Mos Karran V4), and all Modular V2 Outposts (`30+` sites, `45+` outpost elevators, airlock blast vestibules & hangar gates).
**Authoring Constraints:** Zero triangle loss on V7 Nanite hulls, zero ghost collision in `_c.glb`, strict Clang 20 `-Werror=shadow` & UE 5.8 IWYU compliance, zero-cost idle ticking (`0.00 ms` when static), and 100% compatibility with existing `22/22` live UE 5.8 C++ tests and `26/26` Python quality gates.

---

## 0. Executive Summary & Unified Mechanical Architecture

SpaceGame already possesses photorealistic multi-million-triangle V7 hero ships, 100%-walkable Tier-2 city interiors, and physicalized multi-deck elevators on both planets (`ASpaceSite`) and ships (`ASpaceShip`). Track A1 upgrades these static shells into **fully articulated, Star-Citizen-grade physicalized machines**:

1. **V7 Articulated Ship Sub-Parts (`SM_<ship>_v7_*`):** Split landing gear struts/bay doors, hydraulic boarding ramps + telescopic rams, interior bulkhead/airlock sliding doors, hangar blast gates, and rotating turret bases/gun cradles off all `8` V7 hulls into Nanite sub-meshes with paired walkable collision — with **zero lost triangles**, **zero ghost collision**, and **zero `-90°` legacy V1 mesh mismatch**.
2. **Smooth Seat & Turret Kinematics + Active V7 Turret Combat:** Replace instant 1-frame camera snaps and hidden player bodies with `C^2`-smooth ship-local camera/character entry-exit transitions, visible HOTAS/turret-yoke seated MetaHuman bodies (`FSpaceRidePose`), auto-wired `ESpaceBay::Turret` bays across all `16` V7 turrets, barrel recoil springs, and safe free-flight turret firing.
3. **Sliding Sci-Fi City & Outpost Doors (`ASpaceSite`):** Replace static `±58°` ajar boxes (`SpaceSite.cpp:1934-1942`) and permanently empty Floor-0 street cutouts (`SpaceSite.cpp:1788-1807`) with proximity/keypad-triggered pocket, split-leaf, chevron blast, and vertical-roll sci-fi doors featuring synchronized collision, anti-pinch safety reversal, and diegetic cyan/amber/red status LED rings.
4. **AAA Elevator Door & Cab Kinematics (`ASpaceSite` + `ASpaceShip`):** Upgrade both city/outpost and ship elevators from bare C1 trapezoids to a 6-phase interlocked state machine (`IdleOpen -> DoorsClosing -> DepartLock -> Moving -> ArriveSettle -> DoorsOpening`), dual inner cab + outer shaft sliding doors, `C^2` jerk-limited S-curve motion profiles, illuminated diegetic floor progress bars, and procedural zero-asset audio chimes (`FSpaceMechAudio`).

```mermaid
flowchart TB
    subgraph Offline["Offline Authoring & Import Pipeline"]
        B7["Tools/blender/ships_v7/build_*_v7.py<br/>+ v7_articulation.py (Bucketed ShipKitBuilder)"] --> GLB["Static Hull (.glb) + Stripped _c.glb<br/>+ Parts/*.glb (+ _c.glb for ramps/gates)"]
        B7 --> REP["Content/Ships/V7/*_report.json<br/>Schema v2: parts[], doors[], turrets[], elevators[]"]
        KIT["Modular Kit Builders<br/>oim / mkl / oii Elevator Cabs & Blast Vestibules"] --> IMP
        GLB --> IMP["Tools/unreal/import_modular_kits.py<br/>prepare_multimat_glb -> Collision -> Mats -> Single Nanite Build"]
    end

    subgraph Runtime["UE 5.8 C++ Runtime (Zero-Cost Idle Tick)"]
        REP --> SYS["SpaceShipSystems.cpp<br/>Opt-in V7 ue_static_mesh + Auto ESpaceBay::Turret"]
        IMP --> SHIP["ASpaceShip (SpaceShip.cpp / SpaceShipParts.cpp)<br/>Gear, Ramp, Pistons, Bulkhead Doors, Turrets, Ship Elevators"]
        SHIP --> SEAT["Seat & Turret Transition FSM<br/>C2 Ship-Local Camera + Visible FSpaceRidePose"]
        SITE_JSON["City Sidecar + Outpost V2 JSON"] --> SITE["ASpaceSite (SpaceSite.cpp)<br/>FSiteDoorRuntime (16m Grid) + 6-Phase FElevatorRuntime"]
        SHIP --> SFX["FSpaceMechAudio (Procedural PCM USoundWaveProcedural)<br/>Arrival Chimes, Door Hiss, Hydraulic Whine, Latch Clunks"]
        SITE --> SFX
    end
```

### 0.1 Non-Negotiable Coordinate-Frame & Physics Invariants

Every implementation step in Track A1 MUST preserve these five hard-won codebase invariants:

| Invariant | Concrete Rule & Exact Codebase Reference | What Breaks If Violated |
| :--- | :--- | :--- |
| **V7 `+X`-Forward Axis Law** | V7 ship GLBs imported via UE 5.8 Interchange align nose along **`+X`** (`SpaceShip.cpp:325-328`: `FRotator::ZeroRotator`). Legacy V1 ships (`/Game/Ships/...`) align nose along `+Y` (`ModelTurn() = FRotator(0, -90, 0)` in `SpaceShipParts.cpp:51-55` and `SpaceShip.cpp:2306`). Every V7 sub-part and turret MUST carry `bXForwardAsset = true` and omit `ModelTurn()`. | Sub-parts and turrets spawn rotated `-90°` sideways through the fuselage. |
| **Zero-Ghost-Collision Law** | Every moving visual sub-part split from a V7 ship MUST be simultaneously excluded from `{ship_id}_c.glb`. Walkable ramps and blast doors carry their own moving collision (`BlockAll`); retracted gear struts use `NoCollision` while `ASpaceShip::StandM()` (`SpaceShipParts.cpp:452-461`) drives hull-to-ground clearance. | Retracted gear drags invisible columns in flight; raised ramps leave invisible catwalks hanging behind the stern. |
| **Zero-Triangle-Loss Law** | Sub-parts are authored into dedicated `ShipKitBuilder` / object buckets BEFORE export — never boolean-cut after merging. Automated gate enforces `tris(static_hull) + sum(tris(parts)) == tris(baseline_monolithic)` with `0` duplicate faces. | Missing bevels, open seams, or broken 4K Herringbone-Torus UVs. |
| **Modular V2 Y-Mirror Law** | In `ASpaceSite`, modular V2 coordinates mirror Blender `(Xb, Yb, Zb)` -> UE `(Xb, -Yb, Zb)*100` via `SiteLocalCm()` / `SiteLocalDirection()` / `InstanceLocalTransform()` (`SpaceSite.h:151-187`), and Tier-2 city rooms resolve through `BuildingLocalToSiteM()` (`0.07 mm` precision law). All sliding doors and outer elevator shaft doors MUST transform through these exact helpers. | Door leaves spawn mirrored across the street or offset up to `18.44 m` from their jambs. |
| **Zero-Cost Idle Tick Law** | `ASpaceSite::Tick()` disables ticking (`SetActorTickEnabled(false)`) when no elevator or door is animating and no city streaming manifest is active. Ship/site door updates early-out on `OpenAlpha == TargetAlpha` and use spatial grids (`16 m` cells) so idle overhead is `< 0.02 ms/frame`. | Frame-time regression in 51k-instance megacities (`meridian_v2.json`). |

---

## 1. V7 Articulated Moving Sub-Parts Pipeline (All 8 Hero Ships)

### 1.1 Measured Fleet Kinematics Inventory (`Content/Ships/V7/*_report.json`)

Six of the `8` V7 ships already author kinematic metadata in `parts[]`, `7 / 8` author `doors[]` (`32` total portals/bulkheads), `7 / 8` author `turrets[]` (`16` total mounts), and `2 / 8` (`bastion_v7`, `foundry_v7`) author canonical `elevators[]` — while all `8` currently export a single monolithic `{ship_id}.glb` + `{ship_id}_c.glb`:

| Ship ID | Dimensions (`L × W × H` m) | Current Monolithic Tris | `gear_m` / `belly_m` | Landing Gear Parts to Split | Ramp / Access Parts to Split | Bulkhead & Airlock Doors (`ext / int`) | Turret Assemblies (`count`) | Multi-Deck Lift / Hangar Gates |
| :--- | :---: | :---: | :---: | :--- | :--- | :---: | :---: | :--- |
| **`wyvern_v7`** | `25.45 × 21.96 × 6.08` | `947,696` | `1.45 / 0.54` | `3` struts (`gear_nose`, `gear_port`, `gear_stbd`) + `6` bay doors | `ramp_main` + `2` hydraulic pistons (`bAim`) | `1 / 2` (`ramp_portal`, `mid_bulkhead`, `cockpit_door`) | `1` (`dorsal_remote`) | — |
| **`shrike_v7`** | `18.96 × 15.44 × 3.83` | `434,830` | `1.18 / 0.44` | `3` stealth struts (`gear_nose`, `gear_port`, `gear_stbd`) + `3` doors | `canopy_glass` (hinged `+48°`) + `ladder` + `service_hatch_port` | `0 / 0` (fighter `!bWalkIn`) | `0` (4 fixed forward guns) | — |
| **`halcyon_v7`** | `53.50 × 22.55 × 12.58` | `3,284,884` | `2.85 / 1.15`* | `4` heavy struts (`gear_fore_p/s`, `gear_aft_p/s`) + `4` bay doors | `stern_ramp` + `2` pistons + `airlock_port/stbd` collars | `3 / 4` (`cargo_eng`, `eng_quarters`, `mezz_corridor`, `cockpit_door`) | `2` (`dorsal_s3_railgun`, `ventral_belly`) | `2` decks (stairs + optional synth lift) |
| **`bastion_v7`** | `156.82 × 77.32 × 43.66` | `3,838,394` | `13.20 / 6.40`* | `6` capital landing pads (`gear_fore/mid/aft_p/s`) | `hangar_bow_doors_l/r`, `hangar_stern_doors_l/r`, `broadside_port/stbd_doors` | `4 / 4` (`lift_hangar`, `mess_medbay`, `medbay_reactor`, `bridge_door`) | `7` (`6` shared heavy barbettes + `1` stern spine) | `bastion_main_lift` (5 decks) + `2` through-deck hangar mouths |
| **`kestrel_v7`** | `33.85 × 30.02 × 7.36` | `1,116,555` | `1.65 / 0.56` | `4` asymmetric struts (`gear_nose_port`, `gear_main_p/s`, `gear_fore_stbd`) | `boarding_ladder` + `ventral_airlock_hatch` | `1 / 2` (`ventral_airlock`, `aft_chevron`, `fwd_chevron`) | `1` (`stbd_chin_rotary_pod`) | — |
| **`sovereign_v7`** | `46.69 × 28.44 × 14.09` | `1,733,870` | `3.40 / 1.58` | `4` capital struts (`gear_fore_p/s`, `gear_aft_p/s`) + `4` bay doors | `ramp_salvage` + `2` pistons + `rim_docking_airlock_p/s` | `1 / 2` (`eng_bulkhead`, `bridge_door`) | `2` (`dorsal_defensive`, `port_bow_defensive`) | `2` decks (stairs) |
| **`nightjar_v7`** | `39.80 × 28.19 × 8.58` | `1,291,728` | `1.75 / 0.68` | `5` stealth struts (`gear_nose_center`, `gear_main_p/s`, `gear_aft_p/s`) | `ventral_drop_ramp` + `2` pistons | `1 / 3` (`briefing_aft`, `airlock_fwd`, `flight_deck`) | `1` (`dorsal_stealth_turret`) | — |
| **`foundry_v7`** | `66.29 × 34.57 × 18.00` | `2,232,793` | `3.80 / 2.35` | `4` splayed hydraulic legs (`gear_fore_p/s`, `gear_aft_p/s`) | `aft_cargo_ramp` + `2` pistons | `1 / 3` (`eng_bulkhead`, `hab_corridor`, `bridge_entry`) | `2` (`dorsal_mining_ciws`, `stbd_prow_pd`) | `foundry_main_lift` (2 decks) |

> `*` `halcyon_v7` and `bastion_v7` currently omit `belly_m` and `parts[]` in their reports (`belly_m = None`); Track A1 adds exact keel clearances (`1.15 m` Halcyon, `6.40 m` Bastion) and full `parts[]` arrays during Phase A1.4.

### 1.2 Why Partitioned Nanite Static Sub-Meshes (Not Full-Hull Skeletal Meshes)

Using Nanite `UStaticMeshComponent` sub-parts driven by C++ rigid kinematics (`ASpaceShip::PartPoses()` + `TickTurrets()`) is strictly superior to exporting a single skinned `USkeletalMesh` for V7 ships:

* **Nanite Preservation:** Every gear strut, hydraulic ramp, and turret cupola retains full UE 5.8 Nanite streaming with 10%–15% Metal SM5 fallback (`import_modular_kits.py:1665`), keeping `3.8M`-triangle `bastion_v7` draw cost flat.
* **Crisp Moving Walkable Collision:** A `UStaticMeshComponent` ramp with paired `_c.glb` `ComplexAsSimple` collision gives `ASpaceCharacter` exact walkable sloped deck physics as the ramp lowers/settles (`RampSagDeg`), whereas skeletal per-poly collision is expensive and jittery.
* **Zero Runtime Skinning Overhead:** Ships sit motionless on landing pads or cruise with gear stowed 95% of the time; `UStaticMeshComponent` parts consume **`0.00 ms` GPU skinning** and **`0.00 ms` CPU tick** when `DriveNow == DriveWant`.
* **Optional Future Skeletal Exception:** Only flexible umbilical cables or articulated multi-knuckle refueling booms would ever merit a small local `USkeletalMeshComponent`; rigid struts, bay doors, ramps, telescopic hydraulic pistons (`bAim`), bulkhead doors, and turret rings/barrels are 100% rigid/telescopic kinematics.

### 1.3 Zero-Triangle-Loss Blender Splitting Architecture (`Tools/blender/ships_v7/v7_articulation.py`)

Inspection of all `8` `build_*_v7.py` scripts confirms that V7 ships assemble from **three clean object sources**, making lossless partitioning trivial without ever performing destructive boolean slicing:

1. **Already-Isolated Kit / Bespoke `bpy.types.Object`s (Zero Geometry Rewrite):**
   * Landing gear struts are already placed as discrete Blender objects (`build_wyvern_v7.py:1569-1571`, `build_bastion_v7.py`, `build_halcyon_v7.py`, `build_kestrel_v7.py`, `build_nightjar_v7.py`, `build_shrike_v7.py`, `build_foundry_v7.py`, `build_sovereign_v7.py`).
   * Point-defense turrets and boarding ladders are likewise discrete placed objects (`aw_ext_ciws_point_defense_turret`, `ty_ext_dorsal_turret_housing`, `va_int_boarding_ladder_retractable`, `cdv7_bst_prow_heavy_turret_barbette`).
   * **Mechanism:** Introduce a tiny shared helper `V7PartPartitioner` in `Tools/blender/ships_v7/v7_articulation.py`. Instead of unconditionally appending every spawned object to monolithic `objs[]`, builders call `parts.add_object(part_name, ob, spec)` (or `parts.add_builder(part_name, sub_builder, spec)`). Static hull objects stay in `static_objs[]`; articulated objects go ONLY into `parts.buckets[part_name]`.
2. **Sculpted Ramp, Gear Bay Door & Hydraulic Piston Extraction (Dedicated `ShipKitBuilder`):**
   * Currently, e.g. `build_wyvern_v7.py:1337-1374` builds the ramp deck (`chamfer_box`, 9 tread plates, side curbs, amber strips, toe lip), the two hydraulic pistons (`p_top` -> `p_bot`), and the six gear bay doors onto the main `airframe` `ShipKitBuilder("wyvern_v7_airframe")`.
   * **Mechanism:** Construct each moving assembly on its own `ShipKitBuilder(f"{ship_id}_{part_name}", slots=...)` using the exact same coordinate math and material slots, then apply the same `project_herringbone_torus_uvs()` pass.
   * **Pivot Convention (Critical!):**
     * **Articulated `parts[]` (gear, bay doors, ramps, hangar gates):** Export vertices in **as-built ship space** (`(0,0,0)` = ship origin, nose `+X`, landed & ramp open). `ASpaceShip::PartPoses()` applies rigid rotations around `Turn.PivotM` and slides along `SlideM` directly in ship space (`SpaceShipParts.cpp:379-386`)! This guarantees **100% pixel-identical docked alignment** with zero pivot accumulation error.
     * **Telescopic hydraulic pistons (`bAim = true`):** Export in the piston's own frame (`AimFromM` at origin, rod extending along `+X` to `|AimToM - AimFromM|`, with `frame: {x, y, z}` basis recorded in JSON). `ASpaceShip::PartPoses()` automatically rotates and scales along the rod axis as the parent ramp or gear strut swings! (Fix line 403 of `SpaceShipParts.cpp` so `+X`-forward V7 braces scale along `X`, not legacy `Y`!)
     * **Rotating turrets (`turrets[]`):** Export in **local turret space** (`base` origin at `(0,0,0)` = hull `mount`, `+X` forward, `+Z` up; `guns` origin at `(0,0,0)` = trunnion `pivot`, `+X` along barrel bore). Identical turrets on the same hull (e.g., Bastion's 6 heavy prow/broadside barbettes) export ONE shared mesh pair (`SM_bastion_v7_turret_heavy_base` / `_guns`), cutting asset count and VRAM by `6×`.
3. **Interior Bulkhead & Airlock Sliding Door Leaves (Additive Pocket Leaves, Zero Hull Cuts):**
   * All `32` bulkhead door frames (`ty_int_bulkhead_door_frame_2m`, `va_int_bulkhead_chevron_door_2m`, `aw_int_armored_blast_bulkhead_4m`) ALREADY leave crisp open walkways (`1.50 m – 2.20 m` wide × `2.20 m – 2.60 m` tall) in both visual hulls and `_c.glb` collision!
   * Author **3 manufacturer-matched door leaf kits** (6 lightweight Nanite meshes total, `< 4,000` tris each, imported once under `/Game/Art/Ships/V7/SharedDoors/`):
     * Tessel Yards (`wyvern_v7`, `halcyon_v7`, `bastion_v7`): `SM_v7_door_tessel_leaf_l`, `SM_v7_door_tessel_leaf_r` (chamfered titanium gunmetal with beveled viewport slit & cyan/amber edge strip).
     * Varda Aerospace (`kestrel_v7`, `nightjar_v7`): `SM_v7_door_varda_chevron_l`, `SM_v7_door_varda_chevron_r` (angular stealth carbon chevron interlock).
     * Aurelian Works (`sovereign_v7`, `foundry_v7`): `SM_v7_door_aurelian_blast_l`, `SM_v7_door_aurelian_blast_r` (heavy chalk-ceramic & industrial hazard-chevron blast leaves).
   * At runtime, `ASpaceShip::BuildShipDoors()` spawns split-leaf pairs at every non-ramp entry in `Kind.ShipDoors` (`doors[]` in JSON), automatically scaled to the doorway's `width_m × height_m`!

### 1.4 Collision Proxy (`_c.glb`) Partitioning & Zero-Ghost-Collision Rules

| Component Class | In Static `{ship_id}_c.glb`? | Moving Component Collision Profile | Runtime Ground / Walkability Behavior |
| :--- | :---: | :--- | :--- |
| **Static Hull & Interior Decks** | **YES** (watertight floors, walls, ceilings, stairs, open doorways) | `BlockAll` (paired onto `Hull` via `_attach_walkable_collision`) | Player walks freely across all decks and through open bulkhead frames. |
| **Boarding Ramp (`bRamp`)** | **NO — REMOVED** from `_build_<ship>_v7_collision_mesh()` | Paired `SM_<ship>_v7_<ramp>_c` (`ComplexAsSimple`, `BlockAll`) | Lowered (`RampNow = 1`): sloped ramp deck + toe lip carries player & NPCs (`RampSagDeg` settles onto terrain). Raised (`RampNow = 0`): seals aft airlock door watertight! |
| **Landing Gear Struts & Bay Doors** | **NO — REMOVED** (delete the `for gx, gy` gear box loop from `_c.glb`!) | `NoCollision` (visual struts + doors) | Ship ground height is driven mathematically by `ASpaceShip::StandM()` (`BellyM -> GearM` across `GearNow ∈ [0.3, 1.0]`). Retracting gear reduces clearance to `BellyM`; gear-up landings trigger belly scrape & hull damage (`Bellies++`)! |
| **Hangar Blast Gates (`bastion_v7`)** | **NO — REMOVED** from bow/stern/broadside portals | `BlockAll` (paired simple box/slab `_c.glb`) | Closed (`Drive = 0`): seals flight deck; Open (`Drive = 1`): clear launch/recovery path for `DeckBays[]`. |
| **Interior Bulkhead Sliding Leaves** | **NO** (frames stay open in `_c.glb`) | `BlockAll` when `OpenAlpha < 0.72`; `ECC_Pawn = ECR_Ignore` during anti-pinch reversal | Open leaves retract cleanly inside bulkhead wall piers (`clear gap >= 1.42 m`, vs `0.68 m` player capsule diameter). Closed/locked leaves physically block players, NPCs, and boarders (`SpaceAboard.cpp`)! |
| **Turret Bases & Barrels** | **NO** | `NoCollision` (hull hitbox handles weapon impacts) | Zero chance of player/fighter snagging on slewing barrels. |

### 1.5 Canonical V7 Report Schema v2 Extensions (`Content/Ships/V7/*_report.json`)

```json
{
  "articulation_schema_version": 2,
  "belly_m": 0.54,
  "parts": [
    {
      "name": "ramp_main",
      "category": "ramp",
      "drive": "ramp",
      "ue_static_mesh": "/Game/Art/Ships/V7/Wyvern/Parts/SM_wyvern_v7_ramp_main",
      "collider_glb": "parts/wyvern_v7_ramp_main_c.glb",
      "asset_forward": "+X",
      "collision_mode": "walkable_complex",
      "window": [0.0, 1.0],
      "turns": [{"pivot": [-6.78, 0.0, 0.0], "axis": [0.0, 1.0, 0.0], "deg": 92.0}]
    },
    {
      "name": "ramp_piston_port",
      "category": "ramp_piston",
      "drive": "ramp",
      "parent": "ramp_main",
      "ue_static_mesh": "/Game/Art/Ships/V7/Wyvern/Parts/SM_wyvern_v7_ramp_piston_port",
      "asset_forward": "+X",
      "collision_mode": "none",
      "aim": {"from": [-6.82, 1.24, 1.96], "to": [-8.55, 1.16, -0.48]},
      "frame": {"x": [-0.578, -0.027, -0.816], "y": [0.0, 1.0, -0.033], "z": [0.816, -0.019, -0.578]}
    },
    {
      "name": "gear_nose_door_l",
      "category": "gear_door",
      "drive": "gear",
      "ue_static_mesh": "/Game/Art/Ships/V7/Wyvern/Parts/SM_wyvern_v7_gear_nose_door_l",
      "asset_forward": "+X",
      "collision_mode": "none",
      "window": [0.0, 0.32],
      "turns": [{"pivot": [7.45, 0.54, -0.39], "axis": [1.0, 0.0, 0.0], "deg": -88.0}]
    },
    {
      "name": "gear_nose",
      "category": "gear_strut",
      "drive": "gear",
      "ue_static_mesh": "/Game/Art/Ships/V7/Wyvern/Parts/SM_wyvern_v7_gear_nose",
      "asset_forward": "+X",
      "collision_mode": "none",
      "window": [0.25, 1.0],
      "turns": [{"pivot": [7.45, 0.0, -0.35], "axis": [0.0, 1.0, 0.0], "deg": 78.0}],
      "slide": [0.0, 0.0, 0.35]
    }
  ],
  "doors": [
    {
      "name": "mid_bulkhead",
      "between": ["cargo", "engineering"],
      "at": [-0.76, 0.0, 0.0],
      "normal": [1.0, 0.0, 0.0],
      "kind": "bulkhead_split",
      "width_m": 1.50,
      "height_m": 2.20,
      "slide_dist_m": 0.72,
      "auto_open_m": 2.4,
      "pressure_sealed": true,
      "leaf_mesh_l": "/Game/Art/Ships/V7/SharedDoors/SM_v7_door_tessel_leaf_l",
      "leaf_mesh_r": "/Game/Art/Ships/V7/SharedDoors/SM_v7_door_tessel_leaf_r"
    }
  ],
  "turrets": [
    {
      "name": "dorsal_remote",
      "mount": [3.15, 0.0, 2.78],
      "up": [0.0, 0.0, 1.0],
      "forward": [1.0, 0.0, 0.0],
      "gunner_station": "copilot",
      "asset_forward": "+X",
      "base_mesh": "/Game/Art/Ships/V7/Wyvern/Parts/SM_wyvern_v7_turret_dorsal_base",
      "guns_mesh": "/Game/Art/Ships/V7/Wyvern/Parts/SM_wyvern_v7_turret_dorsal_guns",
      "pivot_m": [0.12, 0.0, 0.42],
      "muzzles_m": [[1.85, -0.22, 0.0], [1.85, 0.22, 0.0]],
      "camera_eye_m": [-0.65, 0.0, 0.68],
      "yaw_limits_deg": [-180.0, 180.0],
      "pitch_limits_deg": [-6.0, 78.0],
      "slew_deg_per_s": 95.0,
      "recoil_m": 0.14
    }
  ]
}
```

> **Staged Gear Choreography (`window`):** Notice `gear_nose_door_l` operates over `window: [0.0, 0.32]` while `gear_nose` operates over `window: [0.25, 1.0]`. Because `ASpaceShip::PartPoses()` already evaluates `Stowed(Part, GearNow)` with smoothstep over `[Window.X, Window.Y]` (`SpaceShipParts.cpp:44-48`), lowering the gear **automatically swings the bay doors open first, then unfolds and extends the struts** — and raising the gear **retracts the struts cleanly into the wells before snapping the bay doors flush**!

### 1.6 Importer & C++ Fixes Required (Preventing Legacy V1 Mismatch)

1. **`Tools/unreal/import_modular_kits.py:1679-1694` (`_import_ship_ue`):**
   * Run `prepare_multimat_glb(ap_glb, f"{ship['ship_id']}_{ap['name']}", glb_slots)` before `_import_glb_static_mesh()` so multi-material articulated parts flatten cleanly and keep 100% of material slot names.
   * Reorder operations to match the fast single-Nanite-build pattern (lines 1660-1665): import optional `collider_glb` (`SM_<ship>_<part>_c`) -> `_attach_walkable_collision(ap_mesh, ap_col, force_complex=(ap.get("collision_mode") == "walkable_complex"))` -> `_assign_materials_to_mesh()` -> `_configure_nanite_mesh()` -> save once.
   * Auto-populate `ship["articulated_parts"]` from `{ship_id}_report.json` (`parts[]` + unique `turrets[].base_mesh/guns_mesh`) in `rebuild_all_v7_batch.py` / registry sync so adding a new moving part requires zero manual registry edits.
2. **`Source/SpaceGame/Private/SpaceShipSystems.cpp:613-680` (`ReadParts`) — Safe Opt-In Guard:**
   * Replace the blanket `if (!bUnifiedV6Hull)` skip with per-part explicit V7 mesh verification:
   ```cpp
   // Legacy ships (!bUnifiedV6Hull): keep /Game/Ships/<Title>/SM_part_<Name> (bXForwardAsset = false).
   // Unified V6/V7 ships (bUnifiedV6Hull): ONLY bind parts[] that carry an explicit V7 ue_static_mesh
   // whose package actually exists on disk (bXForwardAsset = true) -> ZERO fallback to legacy V1 SM_part_gear_nose!
   const bool bUnifiedV6Hull = Ship.bPreferV6Mesh || Ship.Id.EndsWith(TEXT("_v6")) || Ship.Id.EndsWith(TEXT("_v7"));
   int32 LoadedV7Parts = 0;
   for (const TSharedPtr<FJsonValue>& Value : List(Root, TEXT("parts")))
   {
       const TSharedPtr<FJsonObject> Each = Value.IsValid() ? Value->AsObject() : nullptr;
       if (!Each.IsValid()) { continue; }
       FSpacePartSpec Part;
       Part.Name = Each->GetStringField(TEXT("name"));
       FString ExplicitMesh;
       const bool bHasExplicitV7 = Each->TryGetStringField(TEXT("ue_static_mesh"), ExplicitMesh)
           && ExplicitMesh.StartsWith(TEXT("/Game/Art/Ships/"))
           && FPackageName::DoesPackageExist(FPackageName::ObjectPathToPackageName(ExplicitMesh));
       if (bUnifiedV6Hull && !bHasExplicitV7)
       {
           continue; // Unsplit monolithic V7 ship -> stays cleanly static, zero legacy V1 contamination!
       }
       Part.Mesh = bHasExplicitV7 ? ExplicitMesh : FString::Printf(TEXT("/Game/Ships/%s/SM_part_%s"), *Title, *Part.Name);
       Part.bXForwardAsset = bHasExplicitV7 || (Each->HasField(TEXT("asset_forward")) && Each->GetStringField(TEXT("asset_forward")) == TEXT("+X"));
       // ... parse drive, window, turns, slide, bLevel, bAim, parent, collision_mode ...
       ++LoadedV7Parts;
   }
   Ship.BellyM = ((!bUnifiedV6Hull || LoadedV7Parts > 0) && Root->HasField(TEXT("belly_m")))
       ? Root->GetNumberField(TEXT("belly_m")) : 0.0;
   ```
3. **`Source/SpaceGame/Private/SpaceShipParts.cpp:393-408` (`PartPoses`) — `+X`-Forward Pose Support:**
   ```cpp
   const FQuat AssetRot = Part.bXForwardAsset ? FQuat::Identity : ModelTurn();
   // Regular rigid parts:
   Poses[Index] = FTransform(Move.Turn * AssetRot, Move.Shift * 100.0);
   // Telescopic bAim hydraulic pistons:
   const double Stretch = Now.Size() / FMath::Max(Was.Size(), 1.0e-3);
   const FVector Scale = Part.bXForwardAsset ? FVector(Stretch, 1.0, 1.0) : FVector(1.0, Stretch, 1.0);
   Poses[Index] = FTransform(Swing * Own * AssetRot, Part.AimFromM * 100.0, Scale);
   ```
4. **Triangle Conservation Automated Gate (`Tools/tests/test_v7_articulated_parts_parity.py`):**
   * Verifies across all `8` V7 ships: (a) every `parts[]` `ue_static_mesh` exists as a valid `.glb` under `SourceAssets/generated/ships_v7/{ship_id}/parts/`, (b) `tris(static_hull) + sum(unique_part_tris)` is within `±0.5%` of pre-split baseline (zero dropped sub-assemblies), (c) `{ship_id}_c.glb` contains **zero** faces below `Z = -0.35 m` where retracted gear/ramps used to sit, and (d) all `32` bulkhead doors and `16` turrets have valid non-overlapping clearances.

---

## 2. Smooth Turret Entry/Exit, Pilot Seat Kinematics & Active V7 Turret Combat

### 2.1 Fixing the Three Live V7 Turret Gameplay Gaps

Our prior audit of `SpaceShip.cpp:2302-2374` and `SpaceShipSystems.cpp:1747-1760` surfaced three exact blockers preventing all `16` V7 turrets from firing today:

| # | Current Blocker | Exact File & Line | Concrete Track A1 Fix |
| :-: | :--- | :--- | :--- |
| **1** | **Zero `ESpaceBay::Turret` bays on V7 ships** (`0 / 16` in `Content/Ships/V7/*_report.json`); `TickTurrets()` checks `Bay >= 0 && Systems.RatingOf(Bay) > 0.0` and silently aborts. | `SpaceShip.cpp:2311, 2315, 2362`<br/>`SpaceShipSystems.cpp:1747-1760` | In `SpaceShips::ParseSpec()`, after parsing `Ship.Turrets`, count existing `ESpaceBay::Turret` bays; for each unmatched turret `i`, synthesize a `FSpaceBaySpec` with `Kind = ESpaceBay::Turret`, `Name = Tidy(Turret.Name)`, `AtM = Turret.MountM`, `StandM` at its bound `Post.AtM`, and `PanelM` clamped within `1.2 m` of `StandM` (100% `WorkInReach()` repairable!). Also add `"kind": "turret"` components to V7 reports. |
| **2** | **No per-turret V7 mesh paths or `+X`-forward flag** (`Kind.TurretBase`/`TurretGuns` are empty on V7 ships, so `TurretBases.Num() == 0` -> `TurretPostAt()` always returns `-1`!). | `SpaceShipSystems.h:38-45`<br/>`SpaceShip.cpp:439-461, 2306, 2357` | Add `BaseMesh`, `GunsMesh`, `PivotM`, `MuzzlesM`, `CameraEyeM`, `YawLimitsDeg`, `PitchLimitsDeg`, `SlewRateRadPerS`, `RecoilM`, `bXForwardAsset` to `FSpaceTurretSpec`. In `Dress()`, resolve per-turret meshes first (falling back to `Kind.TurretBase`/`Kind.TurretGuns` for legacy Halcyon/Citadel). In `TickTurrets()`, use `Spec.bXForwardAsset ? FQuat::Identity : Model`. |
| **3** | **Null `Battle` dereference when player test-fires a manned turret outside a raid!** | `SpaceShip.cpp:2371` (`Battle->Fire(...)` unguarded when `bHers && bGunnerFiring`) | Guard with `if (Battle) { Battle->Fire(...); } else { FireTurretBolt(Muzzle, ShotVel, Damage); }` reusing `ASpaceShip::Bolts[]` + `ASpaceEffects::Flash()` so players can aim, slew, and test-fire every V7 turret anytime in free flight or parked on a range! |

### 2.2 Per-Turret Ballistic Recoil, Traverse Limits & Alternating Barrels

Upgrade `ASpaceShip`'s turret runtime arrays (`SpaceShip.h:705-713`) with:
* `TArray<double> TurretRecoilM;` — on each shot, inject `TurretRecoilM[Index] = Spec.RecoilM` (`0.12–0.22 m` by caliber); every tick advance a critically damped spring (`TurretRecoilVel[Index]`, $\omega_n = 26\text{ rad/s}$, $\zeta = 0.85$) and offset `TurretGuns[Index]` along `-Guns.GetForwardVector() * TurretRecoilM[Index]`.
* `TArray<int32> TurretMuzzleIdx;` — alternates twin/quad barrels independently per turret instead of mutating pilot `NextMuzzle`.
* **Clamped Slew Arcs:** Clamp `Aim.X` to `[YawLimitsDeg.X, YawLimitsDeg.Y]` (wrapping `±180°` seamlessly when full-360° turret) and `Aim.Y` to `[PitchLimitsDeg.X, PitchLimitsDeg.Y]`, slew rate driven by `Spec.SlewRateRadPerS * FMath::Clamp(Systems.RatingOf(Bay), 0.35, 1.0)` (a damaged turret visibly slews slower until repaired!).

### 2.3 Smooth Seat & Turret Entry/Exit Transition State Machine

Currently `SeatPilot()` / `UnseatPilot()` (`SpaceShip.cpp:550-567, 669-715`) and `TakeTurret()` / `LeaveTurret()` (`SpaceShip.cpp:586-636`) instantaneously snap the camera and hide the player mesh (`SetActorHiddenInGame(true)`). Track A1 replaces this with a unified, **ship-local `EShipSeatAnim` transition controller** (`ASpaceShip::FSeatTransition`):

```mermaid
stateDiagram-v2
    [*] --> IdleOnFoot
    IdleOnFoot --> Entering_Approach : F at Pilot Seat / Turret Post\n(or Fighter Ladder)
    Entering_Approach --> Entering_Mount : Walk/Align to StandM (0.22s)\n[Fighter: Canopy Open 0.50s + Climb 0.85s]
    Entering_Mount --> Seated_Active : Smooth C2 Sit + Camera Blend (0.65s)\n[Remote Turret: +0.25s Optic Feed Zoom]\n[Fighter: Canopy Close 0.55s]
    Seated_Active --> Exiting_Dismount : Press F (Leave Seat / Turret)\n[Remote Turret: Reverse Optic Zoom 0.25s]
    Exiting_Dismount --> IdleOnFoot : Unstrap + Stand Up (0.55s)\nSweep-Checked Capsule Release -> Possess(Character)
```

#### Exact Kinematics & Camera Mathematics (100% Ship-Local — Zero 6-DOF Lag!)

```cpp
enum class EShipSeatPhase : uint8
{
    None,
    CanopyOpening,    // !bWalkIn fighters (shrike_v7) only
    EnteringAlign,    // 0.22 s: glide character feet to StandBySeatM / Post.AtM, turn toward seat
    EnteringSit,      // 0.65 s: lower pelvis onto SeatM, blend limbs into FSpaceRidePose, blend Eye -> TargetEyeM
    OpticLinkIn,      // 0.25 s (remote turret stations only): optic vignette & camera glide to exterior Turret.CameraEyeM
    Seated,           // Active piloting or gunning (body remains VISIBLE!)
    OpticLinkOut,     // 0.25 s (remote turret stations only): snap/blend optic view back to station console
    ExitingStand,     // 0.55 s: reverse sit curve back to StandBySeatM / Post.AtM + sweep-verify capsule clearance
    CanopyClosing,    // !bWalkIn fighters after climb-in (0.55 s)
};
```

1. **Zero-Lag Ship-Local Reference Frame:** Store `StartEyeShipM`, `MidEyeShipM`, `GoalEyeShipM` and `StartEyeQuat`, `GoalEyeQuat` strictly in **ship-local coordinates** (`ToShipM()` / `GetActorQuat().Inverse()`). Because `ASpaceShip::Tick()` transforms `Eye` relative to `Frame`, even if a crew helmsman is rolling at `60°/s` while the player climbs into a turret seat, the camera glides with **zero world-space drift or jitter**.
2. **`C^2` Quintic Smoothstep + Arc Midpoint:**
   $$u(t) = 6\tau^5 - 15\tau^4 + 10\tau^3, \quad \tau = \mathrm{clamp}(t / T, 0, 1)$$
   Compute `PosShipM = FMath::CubicBezier(StartEyeShipM, Ctrl1, Ctrl2, GoalEyeShipM, u)` where `Ctrl1` lifts `+0.08 m` cleanly over armrests and `Ctrl2` settles horizontally along the headrest axis into exact `Kind.EyeM` (pilot) or `StationEyeM` (gunner). Rotation interpolates via `FQuat::Slerp(StartEyeQuat, GoalEyeQuat, u)`.
3. **Visible Seated MetaHuman / Pressure-Suit Body (`ASpaceCharacter::StartRiding`):**
   * Stop calling `Character->SetActorHiddenInGame(true)` in `SeatPilot()` and `TakeTurret()`!
   * Instead, call `Character->StartRiding(this, SeatAnchorCm, Pose)` (`SpaceCharacter.cpp:359`) with `SetFirstPerson(true)` (which ALREADY hides only the MetaHuman head/hair via `SpaceMetaHuman::SetFirstPersonHeadHidden(MetaHumanParts, true)` at `SpaceCharacter.cpp:124-127`, leaving the pilot's torso, shoulders, arms, legs, and hands **100% visible** inside the cockpit!).
   * **Live Procedural Limb Tracking (`USpaceAnimInstance`):**
     * **Pilot Seat (`PilotRidePose`):** Pelvis anchored at `Kind.SeatM + FVector(0, 0, 0.48)`, spine reclined `-8°`, thighs horizontal to rudder pedals, left wrist tracking `ThrottleOffsetCm = FVector(0, Commands.Forward * 8.0, 0)`, right wrist tracking HOTAS stick deflection `FVector(Commands.RollRad * 6.0, Commands.PitchRad * 6.0, 0)`.
     * **Turret Station (`GunnerRidePose`):** Dual hands on twin control grips pivoting subtly (`±4 cm`) with `GunnerAim` delta; head subtly leans toward active MFD console.
   * **Safe Dismount Capsule Sweep:** Before transitioning `ExitingStand -> IdleOnFoot`, run `GetWorld()->SweepSingleByChannel(..., FCollisionShape::MakeCapsule(34.f, 88.f))` at `FromShipM(StandM + FVector(0, 0, 0.91))` ignoring `Character` and soft props. If blocked (e.g., an NPC standing behind the seat), step `StandM` rearward by `0.35 m` along the cockpit aisle walk edge (`Kind.WalkNodes`) so the player can NEVER get stuck inside geometry!
4. **Fighter Entry (`shrike_v7`, `bWalkIn == false`):**
   * Pressing `F` at `BoardM` triggers: `CanopyOpening` (`canopy_glass` rotates `+48°` about aft hinge) + `ladder` extends (`RampWant = 1.0`) -> smooth 2-step climb curve from `BoardM` up over the port sill into `SeatM` -> `CanopyClosing` (`canopy_glass` latches flush, `ladder` stows).
   * Pressing `F` while landed reverses the sequence: `CanopyOpening` + `ladder` down -> climb out to ground-traced `BoardM` -> optional auto-close on walk-away.

---

## 3. Sliding Sci-Fi Building & Interior Doors (`ASpaceSite` — Cities & Outposts)

### 3.1 Current State & Coverage Target

* **Tier-2 Streamed City Buildings (`SpaceSite.cpp:1788-1807, 1918-1943`):**
  * `350` Floor-0 street doorways (`StreetDoorway`, `2.60 m × 2.60 m` cutout) — currently empty open holes.
  * `3,379` interior partition doorways (`Bldg.InteriorDoors[]`, `1.20 m – 2.20 m` wide × `2.30 m` tall) — currently static non-colliding `±58°` ajar cubes.
* **Modular V2 Outposts (`Content/Places/arden_loc_*.json`, `kharis_loc_*.json`, `cinder_obsidian_v1.json`, `vesper_frostveil_v1.json`):**
  * Modular airlock and blast-gate kit pieces (`SM_oim_airlock_blast_vestibule_8m`, `SM_oim_hangar_access_airlock_12m`, `SM_fs_int_blast_door_frame_4m`, `SM_mc3_int_blast_gate_16m`, `SM_rf2_int_blast_gate_8m`, `SM_oif_frontier_doorway_connector_4m`) already bake open clear doorways with recessed pier pockets!

### 3.2 Unified Runtime Data Model (`FSiteDoorRuntime` in `SpaceSite.h`)

```cpp
enum class ESiteDoorStyle : uint8
{
    SplitLeafPocket,   // Twin counter-sliding sci-fi leaves (standard civic/corridor/street portals 1.3m–3.0m)
    SinglePocket,      // Single sliding leaf into wider adjacent wall pier (narrow <= 1.25m or tight-corner doors)
    HeavyBlastChevron, // Heavy armored 2-stage interlock chevron doors (military/refinery/hangar 2.8m–5.8m)
    VerticalRollGate,  // Overhead vertical rising gate (freight bays >= 5.0m)
};

enum class ESiteDoorTrigger : uint8
{
    AutoProximity,     // Opens automatically when player or NPC enters hysteresis bubble
    ManualKeypad,      // Opens/closes via F/E interaction at keypad (airlocks, secure rooms, private flats)
    Locked,            // Pulsing red LED, refuses open until unlocked by faction/keycard/quest
};

struct FSiteDoorRuntime
{
    FString DoorId;
    int32 OwnerBuildingIdx = INDEX_NONE; // INDEX_NONE for persistent outpost/site doors; >= 0 for streamed city buildings
    ESiteDoorStyle Style = ESiteDoorStyle::SplitLeafPocket;
    ESiteDoorTrigger Trigger = ESiteDoorTrigger::AutoProximity;

    FVector OriginLocalCm = FVector::ZeroVector; // Bottom-center of doorway threshold (site-local cm)
    FVector NormalLocal = FVector::ForwardVector; // Unit vector perpendicular to wall plane
    FVector TangentLocal = FVector::RightVector;  // Unit vector along slide axis (in wall plane)
    double WidthCm = 140.0;
    double HeightCm = 230.0;
    double ThicknessCm = 12.0;
    double SlideDistCm = 68.0;       // Per-leaf travel (SplitLeaf) or full travel (SinglePocket/Vertical)
    double SingleSlideSign = 1.0;    // +1 or -1 chosen toward the wider adjacent wall segment (ZERO wall poke-out!)

    double OpenAlpha = 0.0;          // 0.0 = fully closed & sealed, 1.0 = fully retracted
    double TargetAlpha = 0.0;        // Desired state
    double OpenSpeed = 1.45;         // 1 / seconds (SplitLeaf ~0.69s, HeavyBlast ~1.35s)
    double HoldOpenSec = 0.0;        // Remaining auto-close delay timer (reset to 2.2s while occupant inside)
    double TriggerOpenCm = 260.0;    // Proximity open radius (hysteresis inner)
    double TriggerCloseCm = 340.0;   // Proximity close radius (hysteresis outer — prevents chatter!)
    double LockFlashSec = 0.0;       // Brief red/emerald feedback flash timer

    TObjectPtr<UStaticMeshComponent> LeafA = nullptr; // Left / Single / Lower leaf
    TObjectPtr<UStaticMeshComponent> LeafB = nullptr; // Right leaf (SplitLeaf & HeavyBlast only)
    TObjectPtr<UStaticMeshComponent> LedStrip = nullptr;
    TObjectPtr<UMaterialInstanceDynamic> LedMat = nullptr;
    bool bLeavesColliding = true;
};
```

### 3.3 Smart Pocket-Depth Selection (Zero Exterior/Corner Wall Protrusion!)

A common bug with procedural sliding doors is a sliding leaf poking out past the end of a short partition wall into an adjacent room or out the exterior facade. `SpawnStreamedBuildingInterior()` prevents this **mathematically at spawn time**:

1. Look up the host `FSpaceCityInteriorWall` matching `Door.WallId` (already stored on `FSpaceCityInteriorDoor::WallId` at `SpaceCityInteriors.h:84`!).
2. Compute exact solid wall pier lengths left and right of the doorway opening:
   `LeftPierM = (Dw.CenterM - 0.5 * Dw.WidthM) - Wall.SpanMinM`
   `RightPierM = Wall.SpanMaxM - (Dw.CenterM + 0.5 * Dw.WidthM)`
3. Select style deterministically:
   * If `LeftPierM >= 0.52 * Door.WidthM && RightPierM >= 0.52 * Door.WidthM`: use **`SplitLeafPocket`** (`SlideDist = 0.47 * Width`, both leaves tuck 100% inside the wall!).
   * Else if `FMath::Max(LeftPierM, RightPierM) >= 0.92 * Door.WidthM`: use **`SinglePocket`** sliding into the deeper pier (`SingleSlideSign = RightPierM >= LeftPierM ? +1.0 : -1.0`).
   * Else (tight alcove < 0.5× width on both sides): use **`VerticalRollGate`** (retracts cleanly up into the `WallH - DoorH` overhead transom pocket!).
   * If `Door.bIsOpenArch || Door.LeafState == "arch_open"`: remain an open framed arch (zero door leaves spawned).

### 3.4 Motion Curve, Two-Stage Heavy Blast Unlock, Collision & Anti-Pinch Safety

* **Motion Curve:** Evaluate visual displacement via **quintic ease** `p = 10a^3 - 15a^4 + 6a^5` (`a = OpenAlpha`) with a slight crisp hydraulic settle (`0.08 s` decel cushion).
* **Heavy Blast 2-Stage Sequence (`HeavyBlastChevron`):**
  * `a ∈ [0.00, 0.18]`: Deadbolt disengage phase — leaves stay closed (`slide = 0`), LED switches Cyan -> pulsing Amber (`4 Hz`), mechanical unlatch clunk plays (`FSpaceMechAudio`).
  * `a ∈ [0.18, 1.00]`: Counter-sliding leaves part across `u = (a - 0.18) / 0.82` with quintic S-curve; full clear opening `>= 2.65 m`.
* **Synchronized Collision & Anti-Pinch Interlock:**
  * Closed/partially-open (`OpenAlpha < 0.72`): `LeafA`/`LeafB` use `BlockAll` (`ECollisionEnabled::QueryAndPhysics`) so closed blast doors genuinely stop bullets (`ECC_Visibility`), players, and NPCs!
  * Fully open (`OpenAlpha >= 0.72`): Leaves sit tucked inside wall piers (`clear gap >= 1.08 m` vs `ASpaceCharacter` `0.68 m` diameter), AND `ECC_Pawn` switches to `ECR_Ignore` on recessed leaves so the player capsule can brush the jamb edge at full sprint (`650 cm/s`) with **zero snagging**.
  * **Anti-Pinch Reversal:** Whenever `TargetAlpha < OpenAlpha` (closing), test whether any `ASpaceCharacter` or `ASpaceNpc` lies within the doorway safety box (`|along_normal| < 75 cm && |along_tangent| < 0.5 * WidthCm + 40 cm && |dz| < HeightCm`). If occupied, immediately reverse `TargetAlpha = 1.0`, reset `HoldOpenSec = 2.0`, set `ECC_Pawn = ECR_Ignore` until `OpenAlpha > 0.72`, and pulse Amber!
* **NPC Door Awareness (`ASpaceNpc`):** Both city strolling NPCs (`SpaceNpcLife.cpp`) and ship crew/boarders (`SpaceAboard.cpp`) trigger `AutoProximity` doors within `2.4 m` so NPCs walk smoothly through active sci-fi doors instead of clipping through closed leaves.
* **Status LED Ring Material (`M_SpaceGame_Emissive` MID):**
  * Single shared `UMaterialInstanceDynamic` per door updates ONLY when state transitions (not every frame while idle):
    * Open / Ready: **Cyan** `(0.16, 0.88, 1.0) * 6.0`
    * Moving / Obstacle Reversal: **Amber Pulse** `(1.0, 0.60, 0.10) * (4.0 + 3.0 * sin(8πt))`
    * Locked / Security Seal: **Crimson** `(1.0, 0.14, 0.12) * 7.0`
    * Manual Keypad Accepted: **Emerald Flash** `(0.18, 0.96, 0.36) * 9.0` for `0.35 s`
* **Outpost Auto-Wiring (`ASpaceSite::BuildBlocks()`):** Maintain a static lookup table mapping modular doorway part IDs (`oim_airlock_blast_vestibule_8m`, `oim_hangar_access_airlock_12m`, `fs_int_blast_door_frame_4m`, `mc3_int_blast_gate_16m`, `rf2_int_blast_gate_8m`, `oif_frontier_doorway_connector_4m`) to their exact local doorway opening offsets, widths, heights, and `ESiteDoorStyle`. Whenever `BuildBlocks()` adds an HISM instance of one of those parts, it appends a matching `FSiteDoorRuntime` automatically — zero JSON rewrite needed for existing outposts!
* **Spatial Hash & Streaming Lifecycle:**
  * Store doors in `TArray<FSiteDoorRuntime> SiteDoors` indexed by a `16 m` 2D grid (`TMap<FIntPoint, TArray<int32>> DoorGrid`).
  * `DespawnStreamedBuildingInterior(BuildingIndex)` cleans up all `SiteDoors` with `OwnerBuildingIdx == BuildingIndex` and compacts `DoorGrid` cleanly (zero dangling `UStaticMeshComponent*` pointers!).
  * Proximity scan runs every `0.08 s` (`12.5 Hz`) querying only the `3×3` cells around the player (and active near NPCs `< 25 m`). Active moving doors interpolate every frame in `StepDoors(DeltaSeconds)`.

---

## 4. AAA Elevator Door & Cab Animation (`ASpaceSite` + `ASpaceShip`)

### 4.1 Upgrading from Bare C1 Trapezoid to 6-Phase Interlocked Elevator FSM

Both `ASpaceSite` (`SpaceSite.cpp:2072-2629`) and `ASpaceShip` (`SpaceShipParts.cpp:906-1340`) currently duplicate identical C1 trapezoidal vertical motion with open shafts and zero door leaves. Track A1 extracts the shared mathematical kernel into a pure header/source helper **`SpaceElevatorKinematics.h/.cpp`** (zero actor coupling, reused by BOTH `ASpaceSite` and `ASpaceShip`!) implementing a **6-phase physicalized elevator FSM**:

```mermaid
stateDiagram-v2
    [*] --> IdleOpen : Docked at StartIdx\n(Inner + Current Outer Doors Open)
    IdleOpen --> DoorsClosing : ActivateElevator(TargetStop != CurrentStop)\n[Chime/Beep + Close Interlock]
    DoorsClosing --> IdleOpen : Anti-Pinch Triggered\n(Rider Crossing Threshold -> Re-open!)
    DoorsClosing --> DepartLock : Inner & Outer DoorAlpha <= 0.01\n(0.85s, Outer Leads by 80ms)
    DepartLock --> Moving : Latch Locked (0.18s)\nAmber Motion Strip + Motor Ramp-Up
    Moving --> ArriveSettle : C2 S-Curve Reaches GoalZCm\n(CarryRiders + SaveBaseLocation)
    ArriveSettle --> DoorsOpening : Brake Lock & 2mm Settle (0.16s)\nPlay Up/Down Harmonic Arrival Chime!
    DoorsOpening --> IdleOpen : Inner & Destination Outer DoorAlpha >= 0.99\n(0.90s, Cyan Ready Strip)
```

> **Backward Compatibility with `SpaceElevatorTest.cpp`:** Existing live UE 5.8 tests call `ActivateElevator(0, Target)` and step `StepElevators(0.1f)` expecting monotonic Z progression and finite arrival. Because `DoorsClosing (0.85s) + DepartLock (0.18s) + TravelDurationSec + ArriveSettle (0.16s) + DoorsOpening (0.90s)` adds strictly `2.09 s` of bounded finite duration while Z remains flat during door phases (`dZ = 0`, still monotonically non-decreasing/non-increasing!) and strictly monotonic during `Moving`, we keep total trip duration deterministic and expose `TotalCycleDurationSec()` + `EElevatorPhase Phase()` for direct assertions!

### 4.2 Dual Sliding Doors (Inner Cab + Per-Stop Outer Shaft Doors)

To prevent players from ever seeing or falling into an empty shaft when the cab is on another floor — while keeping cab interiors airtight during high-speed travel — every elevator owns:

1. **Inner Cab Doors (`CabDoorL`, `CabDoorR`):** Attached directly to `Elev.CabMesh` (`SetupAttachment(CabComp)`), so they ride automatically with the cab at `0` extra transform math! Slide horizontally along cab local `±X` across the front `-Y` boarding portal.
2. **Per-Stop Outer Shaft Doors (`Stops[s].ShaftDoorL`, `Stops[s].ShaftDoorR`):** Positioned at each floor stop's `PortalLocalCm` oriented to `DoorFacingYawDeg` (or `CabYawDeg`), offset **`22 cm` outward** from the cab front face (`Zero Z-fighting!`).
   * **Safety Rule:** Outer shaft doors at ALL non-docked floors (`s != CurrentStopIdx`) stay **permanently closed (`OpenAlpha = 0.0`, `BlockAll`)**, physically sealing the hoistway!
   * **Mechanical Clutch Lead/Lag:** During `DoorsClosing`, the outer shaft doors lead by `80 ms` (`t_outer = clamp(t / 0.80, 0, 1)`, `t_inner = clamp((t - 0.08) / 0.77, 0, 1)`). During `DoorsOpening`, the inner cab clutch engages the outer door vane so inner leads outer by `60 ms` — identical to real Otis/Star-Citizen aerospace turbolifts!
3. **Exact Dimensions & Visual Styling Across All 3 Live Cab Assets:**

| Cab StaticMesh Asset | Used By | Portal Face & Opening (`W × H` m) | Inner Cab Door Spec | Outer Shaft Door Spec |
| :--- | :--- | :---: | :--- | :--- |
| **`SM_oim_elevator_cab_interactive`** (`outpost_interior_military_kit.py:2121-2164`) | Military outposts, `bastion_v7`, `foundry_v7` | Front `-Y = -1.34 m`, `2.04 × 2.52 m` (`Z = 0.0..2.52 m`) | Twin brushed-titanium armored leaves (`1.04 × 0.07 × 2.50 m`) w/ slim vertical armored viewport & hazard edge stripe; retract `±0.98 m` into corner stanchions | Heavy olive-slate blast shaft leaves at `Y_outer = -1.56 m` w/ floor header LED progress bar |
| **`SM_mkl_glass_elevator_car_4m`** (`micro_kit_living_civic.py:2282-2342`) | Port Meridian V11 (`155` lifts), Frostveil (`72` lifts) | Front `-Y = -1.04 m`, `1.60 × 2.46 m` (`Z = 0.32..2.78 m`) | Twin frameless tinted-glass & brushed-gold center-parting leaves (`0.82 × 0.045 × 2.44 m`); retract `±0.78 m` (remove static partial leaves in `micro_kit_living_civic.py:2321-2326`!) | Panoramic clear-glass platform-screen doors (`Y_outer = -1.26 m`) w/ backlit floor strip |
| **`SM_oii_heavy_mine_elevator_cage_6m`** (`outpost_interior_industrial_kit.py:1154-1199`) | Mos Karran V4 (`68` lifts), Obsidian Forge (`76` lifts), Deep Mines | Front `-Y = -2.62 m`, `3.20 × 3.00 m` (`Z = 0.0..3.00 m`) | Twin industrial yellow safety-mesh scissor/sliding cage gates (`1.62 × 0.10 × 2.94 m`) | Heavy hazard-yellow slatted steel hoist gates at `Y_outer = -2.84 m` w/ twin rotating amber strobes |

> **223-Elevator Memory & Draw-Call Budget:** For city manifests (`155` lifts in Port Meridian, `68` in Mos Karran), all elevator door leaves share cached `UStaticMesh*` door-leaf assets (`SM_elev_door_mil_l/r`, `SM_elev_door_glass_l/r`, `SM_elev_door_mine_l/r`) with `MaxDrawDistance = 9500.f` (`95 m`) and `SetCastShadow(false)`. Outer shaft doors at closed floors do zero per-frame work; only actively cycling shafts (`0–2` at any instant) execute `StepElevators()`.

### 4.3 `C^2` Jerk-Limited S-Curve Motion Profile (Zero Departure/Arrival Lurch)

The current C1 trapezoidal profile (`SpaceSite.cpp:261-321`, `SpaceShipParts.cpp:142-202`) has discontinuous acceleration (`a` jumps instantly from `0` to `±Accel` at `t = 0`, `t = T_ramp`, and `t = T`), producing a subtle camera "kick" on departure and stop. Replace it with an exact closed-form **`C^2` Cubic-Velocity S-Curve**:

* Given travel distance $D > 0$, nominal cruise speed $V_{\max} = \max(\text{SpeedCmPerSec}, 50)$, and peak acceleration $A_{\max} = \max(V_{\max} \cdot 1.25, 250)$:
* **S-Curve Ramp Distance & Time:** Using smooth cubic velocity ramp $v(\tau) = V_{\max}(3\tau^2 - 2\tau^3)$ for $\tau = t / T_r \in [0, 1]$:
  $$a(\tau) = \frac{6 V_{\max}}{T_r} \tau (1 - \tau), \quad a_{\max} = \frac{3 V_{\max}}{2 T_r} \implies T_r = \frac{3 V_{\max}}{2 A_{\max}}, \quad D_r = \int_0^{T_r} v(t)\,dt = \frac{1}{2} V_{\max} T_r$$
* **Case 1 — Long Run ($D > 2 D_r$, cruise reached):**
  $$T_c = \frac{D - 2 D_r}{V_{\max}}, \quad T_{\text{total}} = 2 T_r + T_c$$
  $$d(t) = \begin{cases} V_{\max} T_r \left(\tau^3 - \tfrac{1}{2}\tau^4\right), & t \le T_r,\; \tau = t / T_r \\ D_r + V_{\max}(t - T_r), & T_r < t \le T_r + T_c \\ D - V_{\max} T_r \left(\sigma^3 - \tfrac{1}{2}\sigma^4\right), & t > T_r + T_c,\; \sigma = (T_{\text{total}} - t) / T_r \end{cases}$$
* **Case 2 — Short Single-Deck Hop ($D \le 2 D_r$, pure quintic smoothstep):**
  $$T_{\text{total}} = \sqrt{\frac{15 D}{4 A_{\max}}}, \quad u = \frac{t}{T_{\text{total}}}, \quad d(t) = D\,(10u^3 - 15u^4 + 6u^5)$$
* **Exact Properties Guaranteed:**
  * $d(0) = 0$, $d(T_{\text{total}}) = D$ (exact landing to `0.00 mm`).
  * $v(0) = v(T_{\text{total}}) = 0$ and $a(0) = a(T_{\text{total}}) = 0$ (**$C^2$ continuous — zero jerk!**).
  * Strictly monotonic $d'(t) > 0$ on $(0, T_{\text{total}})$ and analytical instantaneous normalized speed $\hat{v}(t) = v(t) / V_{\max} \in [0, 1]$ (used directly to pitch-modulate traction motor audio and subtle `0.8 mm` high-speed rail vibration!).
  * **Micro-Settle Cushion (`ArriveSettle`, `0.16 s`):** Apply a purely visual `CabMesh` damped-cosine settle $\Delta z_{\text{settle}}(s) = -0.20\text{ cm} \cdot \text{Dir} \cdot e^{-18 s} \sin(24 s)$ (does NOT disturb rider capsule Z, pure tactile weight!).

### 4.4 Illuminated Diegetic Floor Progress Bar & Multi-Floor Selector UX

1. **In-Cab Header Progress Bar + Landing Shaft Indicator:**
   * Replace the static cyan header bar on `SM_oim_elevator_cab_interactive` (`Z = 2.58 m`, `Width = 2.12 m`) and add an identical overhead indicator on every floor landing portal:
     * **Track Backplate** (dark anodized aluminum `212 × 6 × 10 cm`) + **Dynamic Fill Bar** (`ProgressMesh` scaled smoothly along local X by `NormZ = (CurrentZLocalCm - MinStopZCm) / FMath::Max(MaxStopZCm - MinStopZCm, 1.0)`).
     * **Material Parameters (`UMaterialInstanceDynamic` on `M_SpaceGame_Emissive`):**
       * `IdleOpen` -> calm **Cyan** `(0.18, 0.90, 1.0)`
       * `DoorsClosing / Moving` -> active **Amber-Gold** `(1.0, 0.72, 0.16)` with directional chevron glow (`Up` vs `Down`)
       * `ArriveSettle / DoorsOpening` -> bright **Emerald-Cyan arrival pulse** (`0.55 s` decay back to Cyan)
     * **Stop Pips:** For shafts with `2..8` stops, place small glowing floor-pip markers along the bar at each stop's normalized height `(Stop.Z - MinZ) / (MaxZ - MinZ)`, lighting up the destination stop pip as soon as the cab is dispatched!
2. **Multi-Deck Floor Selector UX (`SpaceUi.cpp` / `SpaceCharacter.cpp`):**
   * **1-Button Fast Path (preserved):** Pressing `F` / `E` inside a 2-stop lift (or quick-tap inside any lift) still cycles cleanly to the next stop with zero menu friction!
   * **Direct Floor Selection for `>= 3` Stops (`bastion_v7` 5-deck carrier, 6–12 story Meridian towers):** While standing inside a multi-stop cab, the HUD prompt displays a compact vertical deck stack (`[1] A: HANGAR (0m)  [2] M: CATWALK (4.6m)  [3] B: CREW/REACTOR (10.4m) ...  [F] NEXT -> ...`) — pressing **`1..9`** or scrolling mouse wheel + **`F`** jumps directly to ANY floor in one keypress!

### 4.5 Procedural Zero-Asset Mechanical Audio Engine (`FSpaceMechAudio`)

`Source/SpaceGame/` currently links `Engine` (`SpaceGame.Build.cs:8`) — which already includes `Sound/SoundWaveProcedural.h` and `Components/AudioComponent.h` — and contains zero `.wav` sound files. Track A1 introduces a self-contained, zero-dependency **`Source/SpaceGame/Private/SpaceMechAudio.cpp`** subsystem:

* **Startup Synthesis (once per session, `< 220 KB` RAM, auto-skipped when `!FApp::CanEverRenderAudio()` / `-nosound` / headless CI):**
  Generates 44.1 kHz, 16-bit mono PCM buffers into cached `USoundWaveProcedural` / runtime `USoundWave` objects (with optional `/Game/Audio/Mech/<EventName>` asset override if a custom `.wav` is imported later):

| Sound Event ID | Trigger Point | Acoustic Synthesis Recipe | Attenuation Radius |
| :--- | :--- | :--- | :---: |
| **`ElevChimeUp`** | `ArriveSettle` (ascending) | Warm aerospace fifth: `E5 (659.25 Hz, 140 ms)` -> `B5 (987.77 Hz, 420 ms)` + 12% 2nd harmonic, `exp(-6.5t)` envelope | `14 m` |
| **`ElevChimeDown`** | `ArriveSettle` (descending) | Gentle minor third: `G5 (783.99 Hz, 140 ms)` -> `E5 (659.25 Hz, 420 ms)` + soft bell shimmer | `14 m` |
| **`ElevMotorLoop`** | `Moving` (looping `UAudioComponent` on `CabMesh`) | Filtered 58 Hz + 116 Hz traction hum + soft pink-noise rail rush; pitch `0.75 + 0.45 * v_norm`, volume `0.6 * v_norm` | `18 m` |
| **`ElevLatch`** | `DepartLock` & `ArriveSettle` | 90 Hz damped sine thump (`65 ms`) + 1.4 kHz metallic relay click (`18 ms`) | `12 m` |
| **`DoorSlideSciFi`** | `SplitLeafPocket` / `SinglePocket` open & close | Bandpass pneumatic hiss (`1.4–3.6 kHz`, `170 ms`) + brushed rail sweep (`230->340 Hz` open / `310->190 Hz` close) | `12 m` |
| **`DoorBlastHeavy`** | `HeavyBlastChevron` / ship hangar gates | Deep 55 Hz hydraulic rumble + deadbolt metallic clank (`0.18 s` mark) + low-pitched slide (`110->155 Hz`) | `28 m` |
| **`DoorDeniedBeep`** | `Locked` door interaction | Dual short dissonant square-filtered tone (`310 Hz`, `80 ms × 2`) | `8 m` |
| **`ShipHydraulicLoop`** | `GearNow != GearWant` or `RampNow != RampWant` | Dual-oscillator servo whine (`135->245 Hz`) + pressurized fluid hiss, modulated by ship mass (`Slow` factor) | `45 m` |
| **`ShipGearLock`** | `GearNow` hits `1.0` or `0.0` / `RampNow` hits `1.0` | Heavy sub-bass structural lock impact (`48 Hz` + metallic transient) | `55 m` |
| **`TurretSlewLoop`** | `|DeltaAim| > 0.03 rad/s` on manned turret | Tight electric servo whir (`320 Hz` pitched by slew rate) + breech bolt clack on `Fire()` | `24 m` |

---

## 5. Star-Citizen-Grade Ship Capabilities & Operational Wiring Matrix

Every system requested by the user (*"engines, power, lights, gear, ramps, etc — hooked up and operable just like Star Citizen"*) maps directly onto live C++ systems, physical animations, MFD readouts (`SpaceInstruments.cpp`), and flight-envelope interlocks:

| Ship Capability | Live Pilot / On-Foot Controls | Physical Visual & Mechanical Response | Live Gameplay & Flight Interlock |
| :--- | :--- | :--- | :--- |
| **Landing Gear** | **`G`** (helm) + auto-assist (`bAutoGear`) | Staged bay doors open (`[0.0, 0.32]`) -> hydraulic struts unfold/extend (`[0.25, 1.0]`) -> `ShipGearLock` thump | `StandM()` interpolates `BellyM -> GearM`; gear-up touchdown triggers hull scrape damage (`Bellies++`); gear-down caps atmospheric speed (`250 m/s`) and blocks hyperspace jump (`JumpBlocked()`); gates landing lamps (`Lights == 2`). |
| **Boarding Ramp / Ladder / Canopy** | **`K`** (helm or exterior) / **`F`** (interior/exterior ramp control) | Hydraulic ramp hinges smoothly (`RampSagDeg` settles toe flush onto uneven terrain!) + telescopic `bAim` pistons compress/extend + amber curb strips illuminate; `shrike_v7` canopy opens & ladder extends | Open ramp caps speed to crawl (`25 m/s`), blocks cruise & jump; `IsAnyoneOnRamp()` pauses raise mid-stroke if player/NPC steps onto ramp; closed ramp (`BlockAll`) seals cabin watertight. |
| **Interior Bulkheads & Airlocks** | Auto-proximity (`2.4 m`) + **`F`** manual override / Lock toggle from Bridge (`Action Stations`) | Manufacturer-specific split-leaf pocket doors slide smoothly inside bulkhead frames with cyan/amber/red status LEDs | Closed/locked bulkheads physically block boarders (`SpaceAboard.cpp`) and isolate breached/burning compartments; Action Stations (`bAlarm`) switches interior lighting red + pulses door LEDs amber/red. |
| **Hangar Blast Gates (`bastion_v7`)** | Bridge Launch/Recovery Ops + automatic fighter sortie (`SpaceCarrier.cpp`) | Twin bow launch gates (`hangar_bow`) & stern recovery gates (`hangar_stern`) slide open over `8.0 s` (`MouthDrives`) with amber caution strobes | Closed gates seal flight deck (`BlockAll`); open gates clear `DeckBays[].PathM` launch & `RecoveryDoorM` landing corridors. |
| **Turrets (`16` across `7` V7 ships)** | **`F`** at turret post (player manual gunning) OR hired AI gunners (`Gunnery` orders) | Smooth seat/optic transition -> yaw ring + elevation cradle slew to aim -> twin/quad barrels physically recoil on every shot + muzzle flash | Wired to real `ESpaceBay::Turret` bays (`Health`/`Wear`/`Fed` affect slew rate & firing); damaged turrets spark and require physical multi-tool repair at their panel (`WorkInReach()`). |
| **Engines, Thrusters & Power Triangle** | **`W/S/A/D/Space/Ctrl/Shift`**, **`Arrow Keys`** (power pips), **`Z`** (decoupled), **`C`** (cruise), **`J`** (jump) | `NozzlesM` plume emissives scale with `ThrustNow` & `EnginePower()`; component failure dims/kills specific nacelle plume; cockpit MFDs update live (`SpaceInstruments.cpp`) | `FSpaceShipSystems::Tick()` shares reactor output across all bays (`86/86` V7 bays `100%` repair-reachable); broken conduits starve engines/shields/turrets until spliced by hand. |
| **Exterior Lights** | **`N`** cycles `0` Dark -> `1` Nav -> `2` Nav + Landing | `LightGlows` (`light_*` MIDs) toggle nav strobes & lenses; `LandingLamps` spotlights project forward-down `60,000 cd` cones (add missing `"landing"` lights to `sovereign_v7` & `foundry_v7`!) | Directly governs stealth detection range (`SeenAtM()`: `14 km` dark -> `40 km` nav -> `50 km` lamps). |
| **Multi-Deck Ship Elevators** | **`F`** inside cab or at call panel + **`1..9`** direct deck select | 6-phase interlocked inner + outer doors, `C^2` S-curve travel, illuminated deck progress bar, harmonic arrival chime | Smoothly carries player + crew NPCs across all decks (`SaveBaseLocation()`, zero jitter) even while the ship is parked or cruising in 6-DOF space! |

---

## 6. Phased Implementation Plan, File Ownership & Verification Matrix

Track A1 is structured into **four strictly decoupled phases** so each phase compiles cleanly in `< 20 s` on AWS UE 5.8 Linux Clang 20, passes all `22 / 22` live UE 5.8 C++ tests + Python quality gates, and requires **zero blocking dependencies** between C++ runtime work and Blender asset rebuilds:

| Phase | Deliverable | Files Modified / Created | AWS Blender / UE Import Needed? | Verification Gate |
| :--- | :--- | :--- | :---: | :--- |
| **Phase A1.1**<br/>*(Pure C++, zero asset wait)* | **AAA Elevator Kinematics + Dual Doors + Progress Bar + `FSpaceMechAudio`** | NEW: `SpaceElevatorKinematics.h/.cpp`, `SpaceMechAudio.h/.cpp`<br/>EDIT: `SpaceSite.h/.cpp`, `SpaceShip.h`, `SpaceShipParts.cpp`, `SpaceUi.cpp`, `Tests/SpaceElevatorTest.cpp` | None (uses procedural box/beveled door leaves + existing cab meshes; optional MKL glass-leaf cleanup later) | `SpaceGame.Ship.Elevators` + new assertions: 6-phase sequence, `C^2` zero-start/end accel, outer shaft `BlockAll` when cab absent, anti-pinch reversal, arrival chime trigger. |
| **Phase A1.2**<br/>*(Pure C++, zero asset wait)* | **Sliding Sci-Fi City & Outpost Doors (`ASpaceSite`)** | EDIT: `SpaceSite.h/.cpp`, `SpaceCharacter.cpp`, `SpaceNpcLife.cpp`<br/>NEW TEST: `Tests/SpaceDoorKinematicsTest.cpp` | None (uses calibrated PBR modular leaves matching building palette + `M_SpaceGame_Emissive` LED MIDs; seamless upgrade to Nanite door meshes when imported) | Live UE 5.8 test across `meridian_v2`, `mos_karran_v2`, and modular military outpost: proximity hysteresis (`2.6 m / 3.4 m`), zero corner protrusion, `BlockAll` -> open traversal, anti-pinch reversal, LED color transitions, `< 0.05 ms` tick. |
| **Phase A1.3**<br/>*(C++ + Turret Wiring)* | **Smooth Seat/Turret Transitions + Visible Seated MetaHuman + Active V7 Turret Combat** | EDIT: `SpaceShip.h/.cpp`, `SpaceShipSystems.h/.cpp`, `SpaceCharacter.h/.cpp`, `SpaceAnimInstance.h/.cpp`, `Tests/SpaceShipV6Test.cpp` | Optional (immediate combat activation via auto `ESpaceBay::Turret` + free-flight firing; V7 custom turret meshes plug in via A1.4!) | Live UE 5.8 test (`SpaceGame.Ship.V7Parity`): `16 / 16` V7 turrets have valid `ESpaceBay::Turret` bays, free-flight firing without null `Battle`, `C^2` camera transition continuity, visible non-hidden seated pilot body, sweep-safe dismount. |
| **Phase A1.4**<br/>*(Blender Batch + UE 5.8 Import)* | **V7 Articulated Sub-Parts Split Across All `8` V7 Ships** (Gear, Ramps, Pistons, Hangar Gates, Turret Base/Guns, Shared Door Kit + `sovereign`/`foundry` landing lights + `kestrel` fuel-tank stand fix) | NEW: `Tools/blender/ships_v7/v7_articulation.py`, `Tools/tests/test_v7_articulated_parts_parity.py`<br/>EDIT: `build_*_v7.py` (8), `rebuild_all_v7_batch.py`, `Tools/unreal/import_modular_kits.py`, `SpaceShipSystems.cpp` (`ReadParts` opt-in), `SpaceShipParts.cpp` (`bXForwardAsset`) | 1× single-shot AWS `rebuild_all_v7_batch.py --no-render` + 1× `import_modular_kits.py --skip-kits` | `test_v7_articulated_parts_parity.py` (zero lost tris, zero ghost `_c.glb` gear/ramp collision, `8/8` sightlines `100%`) + `SpaceGame.Ship.V7Parity` live gear/ramp/door/turret articulation test across all `8 / 8` V7 ships! |

### 6.1 Runtime Performance & Memory Budgets

| Metric | Hard Target Budget | Enforcement Mechanism |
| :--- | :---: | :--- |
| Idle Tick Overhead (all doors & elevators stationary) | **`<= 0.02 ms / frame`** | `ASpaceSite::Tick()` auto-disables when static (`!bHasCityInteriorManifest && !HasMovingElevator() && !HasMovingDoor()`); `16 m` door grid queried at `12.5 Hz` only when viewer moves `> 0.25 m`. |
| Active Animation CPU Cost (`1` elevator + `4` sliding doors + `1` ship gear/ramp + `2` turrets) | **`<= 0.18 ms / frame`** | Pure analytical closed-form `C^2` curves (`0` physics constraints, `0` skeletal bones, `0` per-frame heap allocations). |
| Shadow / VSM Cost of Added Door & Elevator Leaves | **`0.00 ms` VSM delta** | `SetCastShadow(false)` on all streamed city interior doors and elevator shaft/cab doors (matching existing Track Q6 `SpaceSite.cpp:1675` budget). |
| Procedural Audio RAM (`FSpaceMechAudio`) | **`<= 250 KB` total** | `10` short synthesized 44.1 kHz mono PCM buffers shared across the entire world; zero `.wav` bloat; automatic headless `-nosound` no-op. |
| V7 Articulated Sub-Part Draw Calls (per ship) | **`+10` to `+24` Nanite meshes** | Deduplicated turret meshes (`bastion_v7` shares 1 heavy barbette pair across 6 mounts) + shared 3-manufacturer interior door leaf kit (`6` meshes across `32` ship doors). |

---

## 7. Summary of Immediate Pre-Implementation Wins & Risk Mitigations

1. **Zero Legacy Regressions Guaranteed:** Keeping `bXForwardAsset` explicit on V7 sub-parts and gating V7 `ReadParts()` on `ue_static_mesh` package existence guarantees `SpaceGearTest` (legacy `wyvern`/`shrike`/`halcyon`/`citadel`) and `SpaceGame.Ship.V7Parity` stay `100%` green throughout incremental rollout — even if only `1` of `8` V7 ships has been split and re-imported!
2. **Fixes Live Null-Deref Bug Before It Hits Players:** Guarding `Battle->Fire(...)` in `SpaceShip.cpp:2371` lets players jump into any V7 ship turret and test-fire live bolts immediately in free flight or parked at port.
3. **Bundles Remaining V7 Gameplay Polish Cleanly Into Phase A1.4:** While rebuilding the `8` V7 ships once on AWS GPU for sub-part splitting, we bundle all three remaining minor V7 report fixes for free in the same single-shot pass: (a) adding `"kind": "landing"` lights to `sovereign_v7` & `foundry_v7`, (b) moving `kestrel_v7`'s `fuel_tank` `stand` inside `aft_engineering`, and (c) syncing `bastion_v7` & `foundry_v7` JSON reports to canonical PascalCase `OutpostInteriorMilitaryKit`.

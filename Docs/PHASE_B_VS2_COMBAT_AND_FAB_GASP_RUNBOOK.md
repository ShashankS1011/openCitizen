# SpaceGame Phase B Vertical Slice 2 — Combat, Tactical Cover & Epic Fab GASP Drop-In Runbook

> **Actionable Engineering Runbook** for:
> 1. Dropping Epic Fab's free **Game Animation Sample (`GASP`, 500+ clips)** and mocap packs into `/Game/Animation/GASP/RawClips` and verifying **`141` VS1** + **`43` VS2** clip coverage (`184` total) in one AWS UE 5.8.4 pipeline pass.
> 2. Executing **Phase B Vertical Slice 2** in parallel across **4 zero-collision lanes** — delivering **rifle-lowered, rifle-aimed, pistol, and two-handed crate-carry** locomotion overlays plus **gun combat, hand-to-hand CQC melee, and high/low tactical cover stances** wired onto all **`25` deployed cover props** from [combat_cover_and_weapon_stances.json](../Content/Animation/SmartObjects/combat_cover_and_weapon_stances.json) with **zero breaking changes to Vertical Slice 1**.
>
> Companion to [PHASE_B_PARALLEL_EXECUTION_MAP.md](./PHASE_B_PARALLEL_EXECUTION_MAP.md) and [PHASE_B_VS1_METAHUMAN_GASP_RUNBOOK.md](./PHASE_B_VS1_METAHUMAN_GASP_RUNBOOK.md).

---

## 1. Epic Fab GASP (500+ Clips) Drop-In & One-Command Verification Workflow

### 1.1 Exact Staging Folder & Source Pack Layout

Stage all raw UEFN-skeleton `.uasset` (or `.fbx`) animation clips under **`Content/Animation/GASP/RawClips/`** (UE asset root **`/Game/Animation/GASP/RawClips`**). `build_metahuman_retarget_and_rig.py` scans `/Game/Animation/GASP/RawClips` recursively (falling back automatically to `/Game/Characters/Mannequins/Anims` only when `RawClips` is empty) and batch-retargets every clip onto `metahuman_base_skel` via `RTG_GASP_To_MetaHuman` (`pelvis=AnimationScaled`, `root`/`ik_*=Animation`, all other body bones=`Skeleton` — zero shoulder crunch across `162–191 cm` `cast.json` heights).

```text
Content/Animation/GASP/RawClips/          <-- UE: /Game/Animation/GASP/RawClips
├── Locomotion/
│   ├── Walk/      # Epic Fab GASP (Free): Idle, Walk Relaxed/Brisk, Starts, Stops, Pivots, TurnInPlace, Stairs
│   ├── Jog/       # Epic Fab GASP (Free): Jog, Sprint, JogPlant, 180 Pivots, Crouch Walk, Vault/Mantle
├── Carry/         # Two-handed cargo crate weighted walk/idle/turns
├── Social/        # Drink glass hold/sip, bar stool, diner booth eat, floor cushion tea, bench/transit idle
├── Interact/      # Wall panel type, intercom right-hand press, kiosk touch, workbench tool
├── ShipCrew/      # Pilot HOTAS loop, engineering console loop, turret dual-grip loop
└── Combat/        # VS2 packs (Fab / MoCap Online / Kubold):
    ├── Rifle/     # Rifle low-ready idle/walk/pivots, Rifle ADS 8-way strafe, AimOffset, recoil, reload, Pistol ready/ADS
    ├── Cover/     # Low cover crouch enter/idle/popup/lean-L/lean-R/exit; High cover stand enter/idle/peek-L/peek-R/swap/exit
    └── CQC/       # Unarmed guard/strafe, Jab_L, Cross_R, Hook_R, BlockGuard, SlipDodge, HitReact, GrappleBreak
```

> **Migrating GASP from Epic Games Launcher / Fab:**
> 1. Add **Game Animation Sample** (Epic Games, Free) to your Fab library and create a temporary UE 5.5–5.8 sample project locally.
> 2. From that project's `Content/Characters/UEFN_Mannequin/Animations/` (500+ UEFN clips: dense locomotion, starts/stops, pivots, crouch, traversal), migrate or copy the `AnimSequence` `.uasset` clips (plus `SKM_UEFN_Mannequin` / `SK_UEFN_Mannequin` if not already staged) into `Content/Animation/GASP/RawClips/Locomotion/` (preserving `.uasset` package paths, or export `.fbx` if importing fresh into UE 5.8.4).
> 3. Optionally drop civilian/social/carry clips into `Carry/`, `Social/`, `Interact/`, `ShipCrew/` (completing all `28` VS1 Fab/GASP entries) and rifle/cover/CQC clips into `Combat/{Rifle,Cover,CQC}/` (completing all `32` VS2 Fab/GASP entries).

### 1.2 Exact `184`-Asset Catalog: `141` VS1 vs `43` VS2 Clip Families

All counts below are derived verbatim from [verify_gasp_clip_coverage.py](../Tools/unreal/verify_gasp_clip_coverage.py) indexing [metahuman_anim_manifest.json](../Content/Animation/SmartObjects/metahuman_anim_manifest.json) (`18` Smart-Object recipes, `16` overlays, `4` RigLogic moods) and [combat_cover_and_weapon_stances.json](../Content/Animation/SmartObjects/combat_cover_and_weapon_stances.json) (`7` armed/carry stance specs + `3` ship seated combat controls):

| Vertical Slice | Total Assets | `MISSING_EPIC_FAB_GASP` (Raw/Retargeted + PoseSearch DBs) | `MISSING_CUSTOM_CONTEXTUAL` (`CA_*`, `AM_*`, `PA_MH_Mood_*`) | Exact Pack / Family Breakdown |
| :--- | :---: | :---: | :---: | :--- |
| **VS1 — Civilian Living World** | **`141`** | **`28`** | **`113`** | **Fab/GASP (`28`):** `12` `epic_fab_gasp_core_locomotion` (`RelaxedWalk`, `BriskWalk`, `Jog`, `CarryCargoCrateTwoHand`, `SeatedPilotPrimary`, `SeatedBarDrink` PoseSearch DBs + raw/retargeted core locomotion) + `16` `fab_civilian_social_and_carry_packs` (`Carry`, `Social`, `Interact`, `ShipCrew` overlays).<br>**Custom/Generated (`113`):** `20` `CA_*` scenes across `16` VS1 Smart-Object slot kinds + `81` `AM_*` enter/loop/exit/prop montages + `8` `AM_Talk_*` conversation gestures + `4` `PA_MH_Mood_*` RigLogic facial PoseAssets (`Neutral`, `Cheerful`, `Defensive`, `Angry`). |
| **VS2 — Combat, Cover, CQC & Bunk/Turret** | **`43`** | **`32`** | **`11`** | **Fab/GASP Combat (`32`):** `fab_combat_rifle_cover_cqc_packs` across `5` combat overlays (`ArmedPatrolRifleLow=3`, `ArmedAimRifle=4` incl. `MH_Rifle_ADS_AimOffset` & `AM_Rifle_FireRecoil_Additive`, `CombatCoverLow=8` incl. enter/exit/popup/lean-L/lean-R, `CombatCoverHigh=8` incl. enter/exit/peek-L/peek-R/swap-shoulder, `HandToHandGuard=9` incl. 6 melee montages `Jab_L`/`Cross_R`/`Hook_R`/`BlockGuard`/`SlipDodge`/`HitReact` + `5` combat `PSD_*` databases).<br>**Custom/Generated (`11`):** `3` `CA_*` scenes (`CA_CQC_GrappleBreak_Paired`, `CA_Lie_Bunk_Sleep`, `CA_Sit_TurretGunner`) + `8` `AM_*` montages (`lie_bunk_sleep` [4] + `sit_turret_gunner` [4]). |
| **Total Phase B** | **`184`** | **`60`** | **`124`** | `18` Smart-Object recipes (`109` assets: `99` VS1 + `10` VS2) + `16` overlays (`63` assets: `30` VS1 + `33` VS2) + `4` RigLogic moods (`12` VS1 assets). |

> **Clip Naming & Stem Resolution:** `verify_gasp_clip_coverage.py` matches both exact UE path (`/Game/Animation/...`) **and** case-insensitive filename stem (preferring `.uasset` over `.fbx`), so dropping standard named clips anywhere under `Content/Animation/GASP/RawClips/` or retargeting them into `Content/Animation/MetaHuman/Retargeted/` is detected automatically.

### 1.3 Exact One-Command AWS Retarget & Coverage Verification

> **Important Sync Step:** `cloud_ue.py phase_b_retarget` automatically pushes `Tools`, `Content/Animation/SmartObjects`, and `Content/MetaHumans/cast.json`. After dropping new GASP/Fab clips locally into `Content/Animation/GASP/RawClips`, push that folder to AWS L4 once with `cloud_ue.py sync`, then run the single retarget command and coverage verifier:

```bash
# 1. Push newly dropped Epic Fab GASP / combat clips to AWS L4 (first time or after adding clips)
python3 Tools/cloud_ue.py sync Content/Animation/GASP/RawClips

# 2. ONE-COMMAND UE 5.8.4 pipeline: create 14 folders, build IK_UEFN_Mannequin -> IK_MetaHuman_Body,
#    batch-retarget ALL RawClips via RTG_GASP_To_MetaHuman -> /Game/Animation/MetaHuman/Retargeted,
#    populate PoseSearch Databases + ChooserTable + CR_SpaceMetaHuman_FBIK, and pull Content/Animation + Saved/Reports
python3 Tools/cloud_ue.py phase_b_retarget

# 3. Build/refresh all 18 CA_* ContextualAnimSceneAssets + 4 PA_MH_Mood_* PoseAssets and run AWS coverage audit
python3 Tools/cloud_ue.py phase_b_contextual

# 4. Local offline verification gate (fails non-zero if VS1 < 100%; prints VS1 141/141 + VS2 43/43 breakdown)
python3 Tools/unreal/verify_gasp_clip_coverage.py --strict-vs1 \
    --out Saved/Reports/gasp_clip_coverage_report.json
```

**Optional Overrides via `--env` on `phase_b_retarget`:**
- `--env SPACEGAME_GASP_SOURCE_ROOT=/Game/Animation/GASP/RawClips` — explicit raw clip scan root.
- `--env SPACEGAME_RETARGET_OUTPUT_ROOT=/Game/Animation/MetaHuman/Retargeted` — retarget destination folder.
- `--env SPACEGAME_DRY_RUN=1` — discover & validate all clips/chains without writing `.uasset` files.

**Expected Green Output Signals:**
- `phase_b_retarget`: `[script] done` from both `setup_metahuman_animation_pipeline.py` and `build_metahuman_retarget_and_rig.py`; `Saved/Reports/metahuman_retarget_report.json` shows `retargeted_count > 0` from `/Game/Animation/GASP/RawClips` and `0` chain/pin errors.
- `verify_gasp_clip_coverage.py`:
  - `Vertical Slice 1 (Civilian Core): 141/141 PRESENT (100.00%)` (exits `0` under `--strict-vs1`).
  - `Vertical Slice 2 (Combat/Bunk): 43/43 PRESENT (100.00%)` once combat/CQC/bunk/turret packs are dropped and retargeted.

---

## 2. Phase B Vertical Slice 2 — Zero-Break Architecture & Seam Contracts

### 2.1 Zero-Breaking-Change Guarantees vs. VS1

Every VS2 extension is strictly **additive** on top of the locked VS1 foundations (`33,981` civilian Smart-Object slots, `16` overlays, `4` moods, `SpaceSmartObjectRegistry`, `SpaceNpcSchedule`, `SpaceAnimInstance::Bridge`):

1. **`ESpaceSmartSlotKind` Bitmask Extension (`SpaceSmartObjectRegistry.h`, bits `17..19` — bits `0..16` UNTOUCHED):**
   - Existing `SitOfficeChair (1<<0)` .. `SitEngineeringChair (1<<16)`, `SitAny`, `SocialSeated`, `StandAny`, `WorkAny`, and `All (0xFFFFFFFFu)` remain byte-identical.
   - Add 3 high bits + 1 helper mask:
     ```cpp
     inline constexpr uint32 CombatCoverLow  = 1u << 17; // "combat_cover_low"  (0.85..1.35 m crouch cover)
     inline constexpr uint32 CombatCoverHigh = 1u << 18; // "combat_cover_high" (>= 1.80 m standing cover)
     inline constexpr uint32 SitTurretGunner = 1u << 19; // "sit_turret_gunner" (V7 ship turret twin-grip)
     inline constexpr uint32 CoverAny        = CombatCoverLow | CombatCoverHigh;
     ```
   - Add an optional `LoadCoverClassifierFromFile(...)` method on `FSpaceSmartObjectRegistry` reading `combat_cover_and_weapon_stances.json` → `tactical_cover_prop_classifier` so the **same 16 m spatial hash** registers tactical cover anchors (`cover_anchor_local_m`, `cover_facing_local`, `left_peek_local_m`, `right_peek_local_m`, `popup_peek_local_m`, `max_occupants`) alongside civilian slots during `ASpaceSite::Build()` / Tier-2 interior load / `ASpaceShip` build — **zero new `AActor`s, zero leaks on `UnregisterBuilding()`**, and existing civilian `ClaimNearestSlot(..., SitAny | StandAny, ...)` queries never collide with `CoverAny` slots!
2. **Additive Seam A `FSpaceNpcAnimBridgeState` Fields (`SpaceAnimInstance.h` — all VS1 fields UNTOUCHED):**
   - Preserve every existing field and default value verbatim. Append VS2 combat/cover fields with safe zero/neutral defaults at the end of `FSpaceNpcAnimBridgeState`:
     ```cpp
     // --- Phase B VS2 Additive Combat, Cover & Weapon Stance State (Zero VS1 Breakage) ---
     FVector CoverNormalWorld = FVector::ZeroVector;          // Projected onto character-local tangent plane
     FVector CoverPeekWorldCm = FVector::ZeroVector;          // Resolved left/right/popup peek target
     uint8 CoverPeekMode = 0;                                 // 0=Hidden, 1=PopUp, 2=LeanLeft, 3=LeanRight
     bool bWeaponPistol = false;                              // Distinguishes Pistol vs Rifle when ArmedState != Unarmed
     float AimOffsetYawDeg = 0.0f;                            // [-90..+90] for 8-way MH_Rifle_ADS_AimOffset / Pistol AO
     float AimOffsetPitchDeg = 0.0f;                          // [-65..+70] for 8-way AimOffset
     float WeaponForegripIKAlpha = 0.0f;                      // [0..1] Left-hand foregrip / two-hand pistol support IK
     uint32 RecoilPulseId = 0u;                               // Monotonic trigger for UpperBody.AdditiveRecoil montage
     uint32 MeleeActionId = 0u;                               // Monotonic trigger for CQC melee montage slot
     FName ActiveCombatMontageSlot = NAME_None;               // e.g. "UpperBody.MeleeStrike", "FullBody.CoverPeek"
     ```
3. **Overlay & Speed Monotonicity Contract (`SpaceNpcSchedule.{h,cpp}` + `combat_cover_and_weapon_stances.json`):**
   - Existing `ESpaceLocomotionOverlay` values `0..15` (`Count = 16`) stay **unchanged** so all existing tests (`test_metahuman_anim_manifest.py`, `SpaceNpcScheduleTest`) remain 100% green.
   - **Locomotion Overlays Covered by VS2:**
     | Overlay / Stance | Enum / Flag Routing | Max Speed | Upper-Body Blend Root | Hand IK Contract | PoseSearch DB / Montage Assets |
     | :--- | :--- | :---: | :---: | :--- | :--- |
     | **Rifle Lowered (Patrol)** | `ESpaceLocomotionOverlay::ArmedPatrolRifleLow` (`bWeaponPistol=false`) | `150 cm/s` (`1.50 m/s`) | `spine_02` (`0.90`) + `clavicle_l/r` (`1.0`) | TwoHand: `WeaponGrip_R` (`0.95`), `WeaponForegrip_L` (`1.0`, `[0.28, 0, -0.02] m`), muzzle `-28°` pitch / `+22°` yaw | `PSD_Armed_Rifle_LowReady` (`PSS_SpaceMetaHuman_Combat`), `UpperBody.WeaponEquip` |
     | **Rifle Aimed (ADS)** | `ESpaceLocomotionOverlay::ArmedAimRifle` (`bWeaponPistol=false`) | `125 cm/s` (`1.25 m/s`) | `spine_02` (`1.0`) + `clavicle_l/r` (`1.0`) | TwoHand: `WeaponGrip_R` (`1.0`), `WeaponForegrip_L` (`1.0`, `[0.31, -0.01, -0.015] m`), 8-way AimOffset (`±90°` yaw, `-65°..+70°` pitch) | `PSD_Armed_Rifle_ADS`, `MH_Rifle_ADS_AimOffset`, `AM_Rifle_FireRecoil_Additive` (`2.4 cm` kickback, `3.2°` pitch, `0.16 s` recovery) |
     | **Pistol Ready / Aimed** | `ArmedPatrolRifleLow` / `ArmedAimRifle` with `Bridge.bWeaponPistol = true` (matches existing `ESpaceStance::Pistol` on `ASpaceCharacter` & `USpaceAnimInstance` without renumbering `ESpaceLocomotionOverlay`) | `150` / `135 cm/s` | `spine_02` (`0.95`) + `clavicle_l/r` (`1.0`) | Two-hand Weaver/Isosceles support grip on `WeaponGrip_R` + `PistolSupport_L` (`[0.05, -0.02, -0.01] m`, `0.95` weight) during ADS; single-hand low-ready at patrol | `PSD_Armed_Rifle_LowReady` / `PSD_Armed_Rifle_ADS` + Pistol upper-body overlay (`UpperBody.WeaponEquip`, `UpperBody.WeaponReload`, `UpperBody.AdditiveRecoil`) |
     | **Two-Handed Crate Carry** | `ESpaceLocomotionOverlay::CarryCargoCrateTwoHand` (wired for both `ASpaceNpc` DockWorkers/CargoHandlers AND `ASpaceCharacter::Carried`) | `110 cm/s` (`1.10 m/s`) | `spine_02` (`1.0`) + `clavicle_l/r` (`1.0`) | TwoHand: crate on `ik_hand_gun`, `CrateHandle_L` `[0.28, -0.26, 0.08] m` + `CrateHandle_R` `[0.28, +0.26, 0.08] m` (`1.0` weight) | `PSD_Carry_CargoCrate` (`PSS_SpaceMetaHuman_Carry`), `CA_Crate_Pickup`, `CA_Crate_Drop`, `AM_Enter/Exit_Crate_*` |
     | **Low Tactical Cover** | `ESpaceLocomotionOverlay::CombatCoverLow` (`CoverState=LowCover`) | `90 cm/s` (`0.90 m/s`) | `spine_02` (`0.85`) + `clavicle_l/r` (`0.95`) | TwoHand + `CoverLipBrace_L`; crouch capsule half-height `62 cm`, standoff `0.42 m`, pop-up `+0.32 m`, side-lean `±0.42 m` | `PSD_Combat_CoverLow`, `AM_CoverLow_{Enter,PopUpFire,LeanLeftFire,LeanRightFire,Exit}` (`MotionWarping` on Enter) |
     | **High Tactical Cover** | `ESpaceLocomotionOverlay::CombatCoverHigh` (`CoverState=HighCover`) | `105 cm/s` (`1.05 m/s`) | `spine_02` (`0.90`) + `clavicle_l/r` (`0.95`) | TwoHand + `CoverWallBrace_L`; standing capsule `88 cm`, standoff `0.42 m`, corner peek `±0.42 m` lateral / `+0.18 m` forward | `PSD_Combat_CoverHigh`, `AM_CoverHigh_{Enter,PeekLeftFire,PeekRightFire,SwapShoulder,Exit}` (`MotionWarping` on Enter) |
     | **Hand-to-Hand CQC** | `ESpaceLocomotionOverlay::HandToHandGuard` (`ArmedState=HandToHand`) | `165 cm/s` (`1.65 m/s`) | `spine_02` (`0.95`) + `clavicle_l/r` (`1.0`) | Unarmed guard fists (`L: [0.24,-0.14,0.22] m`, `R: [0.16,+0.15,0.20] m`), strike range `0.95 m`, grapple `0.85–1.15 m` | `PSD_Combat_UnarmedCQC`, `CA_CQC_GrappleBreak_Paired`, 6 montages (`AM_CQC_{Jab_L,Cross_R,Hook_R,BlockGuard,SlipDodge,HitReact_Directional}`) |

   - **Verified Speed Monotonicity Invariants** (enforced by tests):
     - Combat: `CombatCoverLow (90) < CombatCoverHigh (105) < ArmedAimRifle (125) < ArmedPatrolRifleLow (150) < HandToHandGuard (165) cm/s`
     - Prop Carry: `CarryCargoCrateTwoHand (110) < HoldDrinkGlass (120) < RelaxedWalk (135) < BriskWalk (185) < Jog (360) cm/s`

---

## 3. All `25` Deployed Tactical Cover Props (`8` Families — `17` Low + `8` High)

Every cover anchor is composed via `SlotLocal × InstanceWorld` (with `bModularYMirror=true` matching `ASpaceSite::SiteLocalCm`), projected into character-local tangent space (`-PlanetUpWorld` foot traces, tangent-plane `CoverNormalWorld`), so tactical cover works identically on curved planets (Arden, Kharis) and rolling V7 ship corridors:

| Family (`8`) | Default Overlay | Deployed Worlds | Props (`25` Total) | Effective Height (`m`) | Width (`m`) | Max Occ | Pop-Up Fire | Bounds Source |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **`cargo_crate`** (4) | `CombatCoverLow` | Meridian, Mos Karran, Arden/Kharis Outposts, V7 Ships | `mku_metal_milk_crate_stack_1m`<br>`mkh_ammo_magazine_crate_bank`<br>`fs_crate_cluster_a`<br>`mkvm_alley_crate_barrel_alcove_3m` | `1.106`<br>`1.332`<br>`1.180`<br>`1.220` | `1.142`<br>`2.060`<br>`1.722`<br>`2.620` | `1`<br>`1`<br>`1`<br>`2` | Yes<br>Yes<br>Yes<br>Yes | `prop_interaction_registry` |
| **`bar_counter`** (3) | `CombatCoverLow` | Meridian, Mos Karran, Outposts | `mku_noodle_bar_counter_4m`<br>`fs_int_bar_counter_4m`<br>`mkhs_upscale_cocktail_bar_4m` | `1.080`<br>`1.060`<br>`1.100` | `4.040`<br>`3.860`<br>`4.000` | `3`<br>`3`<br>`3` | Yes<br>Yes<br>Yes | `prop_interaction_registry` |
| **`diner_booth`** (2) | `CombatCoverLow` | Meridian, Mos Karran, Outposts, V7 Ships | `mkf_padded_booth_table_4m`<br>`fs_int_booth_alcove_4m` | `1.280`<br>`1.300` | `3.100`<br>`2.873` | `2`<br>`2` | Yes<br>Yes | `prop_interaction_registry` |
| **`plaza_bench`** (3) | `CombatCoverLow` | Meridian, Mos Karran, Outposts | `mkf_civic_planter_bench_4m`<br>`mkl_atrium_planter_bench_4m`<br>`mkst_terraced_amphitheater_bench_6m` | `0.965`<br>`1.087`<br>`1.150` | `3.926`<br>`3.920`<br>`5.978` | `3`<br>`3`<br>`3` | Yes<br>Yes<br>Yes | `prop_interaction_registry` |
| **`console_panel`** (1) | `CombatCoverLow` | Meridian, Outposts, V7 Ships | `mk_int_tactical_console` | `1.180` | `2.220` | `1` | Yes | `prop_interaction_registry` |
| **`concrete_barrier`** (4) | `CombatCoverLow` | Meridian, Mos Karran, Outposts | `mku_battered_concrete_bollard_row_4m`<br>`mil_sandbag_barricade`<br>`barricade`<br>`mk_parapet_cap_4m` | `1.095`<br>`1.004`<br>`1.000`<br>`1.210` | `4.000`<br>`3.080`<br>`3.920`<br>`3.960` | `3`<br>`2`<br>`3`<br>`3` | Yes<br>Yes<br>Yes<br>Yes | `binary_glb_vertices` |
| **`workbench`** (3) | `CombatCoverHigh` | Meridian, Mos Karran, Outposts, V7 Ships | `fs_int_workbench_tech_4m`<br>`mkf_tool_workbench_4m`<br>`mkh_armor_workbench_station` | `2.280`<br>`2.090`<br>`2.100` | `2.960`<br>`3.180`<br>`2.600` | `2`<br>`2`<br>`2` | No (L/R peek)<br>No (L/R peek)<br>No (L/R peek) | `prop_interaction_registry` |
| **`bulkhead_corner`** (5) | `CombatCoverHigh` | Meridian, Mos Karran, Outposts, V7 Ships | `mk_int_bulkhead_frame`<br>`mk_int_seam_rib_pillar`<br>`mk_ibeam_column_4m`<br>`hs2_hab_endcap_bulkhead_4m`<br>`aw_int_armored_blast_bulkhead_4m` | `3.600`<br>`3.600`<br>`4.026`<br>`3.660`<br>`3.300` | `4.000`<br>`0.589`<br>`0.836`<br>`4.000`<br>`4.560` | `3`<br>`1`<br>`1`<br>`3`<br>`3` | No (L/R peek)<br>No (L/R peek)<br>No (L/R peek)<br>No (L/R peek)<br>No (L/R peek) | `binary_glb_vertices` |

- **Occupancy Multi-Slot Expansion:** Any cover prop with `max_occupants > 1` (`2` or `3`) registers `N` lateral slots spaced cleanly across `cover_width_m` along the prop's local tangent axis so 2–3 guards/pirates can share a `4 m` bar counter, concrete barrier, or armored bulkhead without overlapping or fighting for one anchor!

---

## 4. Phase B Vertical Slice 2 — 4-Lane Parallel Implementation Map (Zero File Collisions)

```mermaid
flowchart TD
    Pre["Step 0: Coordinator VS2 Contract Freeze\n(Additive bits 17..19 in ESpaceSmartSlotKind +\nAdditive VS2 Bridge fields in SpaceAnimInstance.h)"]

    Pre --> L1["Lane V2-1: Track B2-CombatAssets\nCombat PoseSearch DBs + 8-Way AimOffset\n+ Cover/CQC Contextual Anims & Montages"]
    Pre --> L2["Lane V2-2: Track B2-CombatAnim\nUSpaceAnimInstance Rifle/Pistol/Crate/Cover/CQC\nUpper-Body Blend, Recoil & Foregrip/Handle IK"]
    Pre --> L3["Lane V2-3: Track B2-TacticalWorld\n25-Prop Cover Registry + SpaceNpcMind Tactical\nCover/Peek/CQC AI + Bunk/Turret Slots"]
    Pre --> L4["Lane V2-4: Track B2-CombatProof\nPlayer Weapon/Crate/Cover Bridge +\nSpaceCombatShowcase 8-Shot Proof & Gate"]

    L1 --> Glue["Step 2: Coordinator Thin Glue\n(SpaceKitTest dispatch + cloud_ue.py combat_showcase\n+ run_all_quality_gates.py registration)"]
    L2 --> Glue
    L3 --> Glue
    L4 --> Glue

    Glue --> Verify["Step 3: Single AWS UE 5.8.4 Build +\nAll C++ Automation Tests + Live Combat Showcase"]
```

### 4.1 Strict Exclusive File Ownership Matrix (Zero Overlap)

| Lane | Exclusive Owned Files | Strictly Off-Limits (Other Lanes) |
| :--- | :--- | :--- |
| **Step 0 (Coordinator Preflight)** | `Source/SpaceGame/Public/SpaceSmartObjectRegistry.h` *(bits `17..19` + `FSpaceCoverSlotMeta` + `LoadCoverClassifierFromFile` decl)*, `Source/SpaceGame/Public/SpaceAnimInstance.h` *(additive VS2 fields on `FSpaceNpcAnimBridgeState` + `Bp*` UPROPERTY mirrors)* | Frozen for all 4 lanes during Step 1! |
| **Lane V2-1 (`B2-CombatAssets`)** | `Tools/unreal/build_combat_cover_anims.py` *(NEW)*, `Tools/tests/test_combat_cover_anims.py` *(NEW)*, `Content/Animation/GASP/Databases/PSD_{Armed_Rifle_LowReady,Armed_Rifle_ADS,Combat_CoverLow,Combat_CoverHigh,Combat_UnarmedCQC,Carry_CargoCrate}.*`, `Content/Animation/MetaHuman/Combat/**`, `Content/Animation/Contextual/CA_{CQC_GrappleBreak_Paired,Lie_Bunk_Sleep,Sit_TurretGunner,Crate_Pickup,Crate_Drop}.*` | All `Source/` C++ files, `SpaceGame.uproject`, `SpaceGame.Build.cs`, `Content/Animation/SmartObjects/*.json` |
| **Lane V2-2 (`B2-CombatAnim`)** | `Source/SpaceGame/Private/SpaceAnimInstance.cpp`, `Source/SpaceGame/Private/Tests/SpaceCombatAnimTest.cpp` *(NEW)* | `SpaceSmartObjectRegistry.*`, `SpaceSite.*`, `SpaceNpcMind.cpp`, `SpaceCharacter.*`, `SpaceShip.*` |
| **Lane V2-3 (`B2-TacticalWorld`)** | `Source/SpaceGame/Private/SpaceSmartObjectRegistry.cpp`, `Source/SpaceGame/Private/SpaceSite.cpp`, `Source/SpaceGame/Private/SpaceNpcMind.cpp`, `Source/SpaceGame/Private/Tests/SpaceTacticalCoverTest.cpp` *(NEW)* | `SpaceAnimInstance.*`, `SpaceCharacter.*`, `SpaceShip.*`, `SpaceKitTest.cpp` |
| **Lane V2-4 (`B2-CombatProof`)** | `Source/SpaceGame/Public/SpaceCharacter.h`, `Source/SpaceGame/Private/SpaceCharacter.cpp`, `Source/SpaceGame/Private/SpaceCombatShowcase.cpp` *(NEW)*, `Tools/tests/test_phase_b_vs2_gates.py` *(NEW)* | `SpaceAnimInstance.*`, `SpaceSmartObjectRegistry.*`, `SpaceSite.*`, `SpaceNpcMind.cpp`, `SpaceKitTest.cpp` |
| **Step 2 (Coordinator Glue)** | `Source/SpaceGame/Private/SpaceKitTest.cpp` *(8-line `-PlanetCombatShowcase` dispatch)*, `Source/SpaceGame/Private/SpaceShip.cpp` *(wire `SitTurretGunner` + `LieBunkSleep` + V7 ship cover props)*, `Tools/cloud_ue.py` *(`combat_showcase` + `phase_b_combat` subcommands)*, `Tools/unreal/compose_live_ue_sheets.py`, `Tools/unreal/generate_showcase_gallery_md.py`, `Tools/tests/run_all_quality_gates.py` | Only touched after Lanes V2-1..V2-4 report 100% PASS |

### 4.2 Detailed Deliverables Per Lane

#### Lane V2-1 — `Track B2-CombatAssets`: Combat PoseSearch DBs, 8-Way AimOffset, Cover/CQC/Bunk/Turret Assets
1. Author `Tools/unreal/build_combat_cover_anims.py` (supporting both `--offline-validate` / `--dry-run` and live UE 5.8.4 Editor Python execution with `[script] done` sentinel) reading `combat_cover_and_weapon_stances.json`:
   - Populate `PSS_SpaceMetaHuman_Combat` + `PSS_SpaceMetaHuman_Carry` and the `6` databases (`PSD_Armed_Rifle_LowReady`, `PSD_Armed_Rifle_ADS`, `PSD_Combat_CoverLow`, `PSD_Combat_CoverHigh`, `PSD_Combat_UnarmedCQC`, `PSD_Carry_CargoCrate`) plus `CHT_SpaceMetaHuman_PoseSearch` combat/carry rows.
   - Build `MH_Rifle_ADS_AimOffset` (8-way yaw `[-90°, +90°]` / pitch `[-65°, +70°]`), `AM_Rifle_FireRecoil_Additive` (`UpperBody.AdditiveRecoil`), all `10` cover enter/peek/lean/swap/exit montages (`AM_CoverLow_*`, `AM_CoverHigh_*`), all `6` CQC melee combo montages (`AM_CQC_{Jab_L,Cross_R,Hook_R,BlockGuard,SlipDodge,HitReact_Directional}`), and the `3` VS2 `UContextualAnimSceneAsset`s (`CA_CQC_GrappleBreak_Paired`, `CA_Lie_Bunk_Sleep`, `CA_Sit_TurretGunner`) + `CA_Crate_Pickup` / `CA_Crate_Drop`.
2. Author `Tools/tests/test_combat_cover_anims.py` validating all `43` VS2 assets, speed monotonicity, montage slot names, and `--offline-validate` exit `0`.

#### Lane V2-2 — `Track B2-CombatAnim`: `USpaceAnimInstance` Overlays, Weapon/Crate IK, Cover Peeks & CQC Montages
1. Extend `USpaceAnimInstance::NativeUpdateAnimation` and `FAnimNode` evaluation in `SpaceAnimInstance.cpp` (strictly keeping `bMetaHumanPipelineActive` bypassing `StraightenSpine` and `ShouldApplySitAstride` restricted to speeder bikes!):
   - **Rifle Lowered (`ArmedPatrolRifleLow`) & Rifle Aimed (`ArmedAimRifle`):** Drive `spine_02` + `clavicle_l/r` mesh-space upper-body blend, feed `WeaponGrip_R` / `WeaponForegrip_L` left-hand foregrip IK into `CR_SpaceMetaHuman_FBIK`, evaluate `AimOffsetYawDeg` / `AimOffsetPitchDeg`, and trigger additive recoil kick (`2.4 cm` back / `3.2°` pitch, `0.16 s` recovery) when `Bridge.RecoilPulseId` increments.
   - **Pistol (`bWeaponPistol == true`):** Drive Weaver/Isosceles two-hand support IK during ADS (`ArmedAimRifle`) and single-hand low-ready during patrol (`ArmedPatrolRifleLow`), seamlessly sharing `UpperBody.WeaponEquip` / `WeaponReload` / `AdditiveRecoil`.
   - **Two-Handed Crate Carry (`CarryCargoCrateTwoHand`):** Drive `spine_02` `1.0` blend + symmetric `CrateHandle_L` (`[0.28, -0.26, 0.08] m`) and `CrateHandle_R` (`[0.28, +0.26, 0.08] m`) dual-hand IK targets from the held crate transform while Motion Matching plays weighted `<= 110 cm/s` lower-body locomotion.
   - **Low & High Cover (`CombatCoverLow` / `CombatCoverHigh`):** Orient spine against tangent-projected `Bridge.CoverNormalWorld`, drive crouch pelvis drop (`62 cm` capsule) in Low Cover vs upright shoulder brace (`88 cm` capsule) in High Cover, and smoothly blend `CoverPeekMode` (`PopUp`, `LeanLeft`, `LeanRight`) + `CoverLipBrace_L` / `CoverWallBrace_L` hand IK.
   - **Hand-to-Hand CQC (`HandToHandGuard`):** Blend guard fists (`L: [0.24,-0.14,0.22] m`, `R: [0.16,+0.15,0.20] m`) over `PSD_Combat_UnarmedCQC` strafe and dispatch `AM_CQC_{Jab_L,Cross_R,Hook_R,BlockGuard,SlipDodge,HitReact_Directional}` on `Bridge.MeleeActionId` changes.
2. Author `Source/SpaceGame/Private/Tests/SpaceCombatAnimTest.cpp` verifying tangent-plane cover normal projection at planet poles/equator, pistol vs rifle foregrip IK weights, two-hand crate handle symmetry, recoil recovery, and zero VS1 regression.

#### Lane V2-3 — `Track B2-TacticalWorld`: `25`-Prop Cover Registration + Tactical Cover/Peek/CQC AI
1. **`SpaceSmartObjectRegistry.cpp`:**
   - Implement `LoadCoverClassifierFromFile` parsing all **`25` props / `8` families** from `combat_cover_and_weapon_stances.json`, storing `cover_anchor_local_m`, `cover_facing_local`, `left_peek_local_m`, `right_peek_local_m`, `popup_peek_local_m`, `allow_popup_fire`, and `max_occupants` (`1..3`).
   - Expand `RegisterSitePropInstance` so matching modular props (including the `9` `binary_glb_vertices` props in `bulkhead_corner` & `concrete_barrier`) emit `max_occupants` non-overlapping `CombatCoverLow` or `CombatCoverHigh` slots into the existing 16 m spatial hash (zero extra `AActor`s; automatically torn down by `UnregisterBuilding`).
   - Add `ClaimBestTacticalCover(NpcWorldCm, ThreatWorldCm, MaxRadiusM, ClaimantId, OutClaim, OutPeekWorldCm, OutPeekMode)` scoring candidate cover slots by threat dot-product (`Dot(FacingWorld, ThreatDir) > 0.35`), distance, and unoccupied capacity.
2. **`SpaceSite.cpp`:** Load `combat_cover_and_weapon_stances.json` alongside `prop_interaction_registry.json` during site init so exterior props and Tier-2 streamed interiors automatically publish cover slots across Port Meridian, Mos Karran, and all 65 Arden/Kharis outposts.
3. **`SpaceNpcMind.cpp`:**
   - Upgrade combat cover selection (`L1050–1280`) to query `Site->SmartObjects().ClaimBestTacticalCover(...)` first (retiring legacy ad-hoc ray-only guesses when a registered cover prop is within `18 m`), warp cleanly to `cover_anchor`, drive `bInCover` / `bCoverLow` / `CoverPeekMode` (`PopUp` for Low Cover, `LeanLeft`/`LeanRight` for High Cover corners), and release the cover claim on flank/retreat/death.
   - Add close-range (`< 1.35 m`) unarmed/disarmed `ESpaceNpcArmedState::HandToHand` engagement cycling `Jab_L` → `Cross_R` → `Hook_R` / `BlockGuard` / `SlipDodge` with `0.95 m` optimal strike spacing and `CA_CQC_GrappleBreak_Paired` at `0.85–1.15 m`.
   - Sync `Bridge.CoverNormalWorld`, `CoverPeekWorldCm`, `CoverPeekMode`, `AimOffsetYawDeg`, `AimOffsetPitchDeg`, `RecoilPulseId` (on each shot), and `MeleeActionId` every tick.
4. Author `Source/SpaceGame/Private/Tests/SpaceTacticalCoverTest.cpp` verifying all `25/25` cover props parse & register (`17` Low + `8` High, exact `max_occupants` expansion), threat-facing cover selection, multi-occupant non-overlap, Tier-2 zero-leak teardown, and CQC range transitions.

#### Lane V2-4 — `Track B2-CombatProof`: Player Combat/Crate/Cover Bridge + 8-Shot `SpaceCombatShowcase`
1. **`SpaceCharacter.{h,cpp}`:**
   - Feed player `FSpaceLocomotionContext` into `FSpaceNpcDailySchedule::ResolveLocomotionLayer(...)` inside `SyncSmartObjectAnimBridge`:
     - `Carried != nullptr` → `CarryCargoCrateTwoHand` (`110 cm/s` weighted walk + dual-hand `CrateHandle_L/R` world IK computed directly from `Carried->GetActorTransform()`!).
     - `Item == ESpaceItem::Rifle` → `ArmedAimRifle` while aiming/firing (`bWeaponPistol = false`), `ArmedPatrolRifleLow` while patrolling (`WeaponForegrip_L` IK + `RecoilPulseId++` in `Fire()`).
     - `Item == ESpaceItem::Pistol` → `ArmedAimRifle` / `ArmedPatrolRifleLow` with `Bridge.bWeaponPistol = true` (`RecoilPulseId++` in `Fire()`).
     - `Item == ESpaceItem::Hands` + melee key / close punch → `HandToHandGuard` (`MeleeActionId++`).
     - Contextual cover snap (`[C]` or cover proximity) claiming `ESpaceSmartSlotKind::CoverAny` (`bForPlayer = true`) with seamless auto-release on movement away / sprint / jump / death.
2. **`SpaceCombatShowcase.cpp` (`-PlanetCombatShowcase`, sentinel `[combat_live] done`, `8` shots `combat_live_1..8.png`):**
   1. `combat_live_1.png` — **Rifle Low-Ready Patrol** (Port Meridian dusk catwalk: muzzle `-28°` safe discipline, left-hand foregrip IK locked).
   2. `combat_live_2.png` — **Rifle ADS 8-Way Strafe & Recoil** (Port Meridian alley: `MH_Rifle_ADS_AimOffset` + `WeaponForegrip_L` lock + muzzle flash).
   3. `combat_live_3.png` — **Pistol Ready & Aimed Stance** (Mos Karran souk courtyard: two-hand Weaver support grip + `bWeaponPistol=true`).
   4. `combat_live_4.png` — **Two-Handed Cargo Crate Carry** (Port Meridian dock: `CarryCargoCrateTwoHand` with symmetric `CrateHandle_L/R` grip lock).
   5. `combat_live_5.png` — **Low Tactical Cover Pop-Up & Side-Lean** (`mku_noodle_bar_counter_4m` / `mil_sandbag_barricade` `1.00–1.08 m`: `62 cm` crouch capsule + pop-up fire).
   6. `combat_live_6.png` — **High Tactical Cover Corner Peek** (`mk_int_bulkhead_frame` / `aw_int_armored_blast_bulkhead_4m` `3.30–3.60 m`: upright shoulder brace + `±0.42 m` edge peek).
   7. `combat_live_7.png` — **Hand-to-Hand CQC Brawl** (Cantina interior: `HandToHandGuard` jab/cross/block exchange at `0.95 m` strike spacing).
   8. `combat_live_8.png` — **V7 Ship Armored Bulkhead & Turret Combat** (`sit_turret_gunner` twin-grip HOTAS + `aw_int_armored_blast_bulkhead_4m` boarding firefight).
3. Author `Tools/tests/test_phase_b_vs2_gates.py` verifying all `25` cover props, `5` VS2 combat overlays, `43` VS2 assets, Seam A additive backwards compatibility, and zero regressions on VS1 tests.

---

## 5. Final Verification & Ship Gate Checklist

```bash
# 1. Offline Python gates (all VS1 + VS2 specs, cover classifier, clip coverage, integrity gates)
python3 Tools/tests/run_all_quality_gates.py
python3 Tools/unreal/verify_gasp_clip_coverage.py --strict-vs1 --out Saved/Reports/gasp_clip_coverage_report.json

# 2. Single AWS UE 5.8.4 Linux build & full Phase B (VS1 + VS2) C++ automation sweep
python3 Tools/cloud_ue.py build
python3 Tools/cloud_ue.py test --filter SpaceGame.NPC
python3 Tools/cloud_ue.py test --filter SpaceGame.Anim
python3 Tools/cloud_ue.py test --filter SpaceGame.Combat

# 3. Live UE 5.8.4 Vulkan SM6 visual proofs (VS1 regression + VS2 8-shot combat proof)
python3 Tools/cloud_ue.py npc_living_showcase
python3 Tools/cloud_ue.py combat_showcase
```

**Ship Gate:** `0` Clang `-Werror -Wshadow` warnings, `100%` pass on `SpaceSmartObjectTest`, `SpaceNpcScheduleTest`, `SpaceAnimPipelineTest`, `SpaceNpcLivingWorldTest`, `SpaceCombatAnimTest`, and `SpaceTacticalCoverTest`, `141/141` VS1 + `43/43` VS2 clip coverage verified in `gasp_clip_coverage_report.json`, and `0` QA flags across both `npc_living` and `combat` live UE 5.8.4 contact sheets.

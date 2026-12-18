# Phase B Vertical Slice 1 — MetaHuman + GASP Motion Matching & Smart-Object NPC Runbook (UE 5.8.4 Linux)

**Scope:** Drop-in engineering execution runbook for **Phase B Vertical Slice 1 (Civilian Core AAA Animation & Living-World Overhaul)** — replacing `USpaceAnimInstance`'s legacy 8-way mannequin blender, `StraightenSpine()`, `SitAstride()`, and `-90°` bunk/death tilt hacks with **MetaHuman + Epic GASP Motion Matching (`PoseSearch` + `ChooserTable`) + `MotionWarping` + `ControlRig` Foot-Lock & Hand-IK + RigLogic Facial Moods + Zero-Actor Prop-Defined Smart Objects**.  
**Explicit User Mandate:** Skip clothing/wardrobe variety in this phase (keep existing `MetaHumanCharacter` / `wardrobe_v1` outfits) and focus 100% on AAA movement, prop interactions, expressive faces, and living cities/ships.

---

## 0. Pre-Built Assets Already Shipped & Verified (Ready Day 0)

Before touching a single file in Phase B, these foundation artifacts are already landed and passing offline/unit gates:

| Component | Exact Repo Path | Verified Live State |
| :--- | :--- | :--- |
| **Prop Interaction Registry** | `Content/Animation/SmartObjects/prop_interaction_registry.json` | `49` prop defs (`39` binary `.glb` + `10` `arch_*`), `24` families, `17` slot kinds, **`33,981` live galaxy interactive slots** (`16,506` world instances + `75` V7 ship stations). |
| **MetaHuman + GASP Anim Manifest** | `Content/Animation/SmartObjects/metahuman_anim_manifest.json` | `18` slot recipes (`17/17` registry kinds + `sit_turret_gunner`), `4` RigLogic facial mood presets (`[0..1]` weights), `16` GASP Motion Matching/combat/carry overlays (`spine_02`). |
| **Zero-Actor C++ Runtime** | `Source/SpaceGame/Public/SpaceSmartObjectRegistry.h`<br>`Source/SpaceGame/Private/SpaceSmartObjectRegistry.cpp` | `FSpaceSmartObjectRegistry`: `16 m` 2D spatial hash, `< 20 ms` bulk 2,100-prop registration, strict zero-double-booking claims, paired `PartnerSlotId`, zero-leak `UnregisterBuilding`/`UnregisterSite`, `GetMoodCurves()`. |
| **UE 5.8 Live C++ Test** | `Source/SpaceGame/Private/Tests/SpaceSmartObjectTest.cpp` | `SpaceGame.NPC.SmartObjects` — validates JSON load, Y-mirror + 3D planet-up transforms, `< 20 ms` bulk benchmark, concurrent claims, teardown, & mood curves. |
| **UE 5.8 Audit & Folder Scaffolder** | `Tools/unreal/setup_metahuman_animation_pipeline.py` | Idempotent UE 5.8 Editor Python audit & `/Game/Animation/*` directory creator (`--offline-audit` & UE `AssetRegistry` modes). |
| **Offline Quality Gates** | `Tools/tests/test_prop_interaction_registry.py` (`5/5`)<br>`Tools/tests/test_metahuman_anim_manifest.py` (`6/6`) | 100% passing in `< 0.5 s` with zero UE dependency. |

---

## 1. Exact `SpaceGame.uproject` & `SpaceGame.Build.cs` Diff (UE 5.8.4 Linux)

Run `python3 Tools/unreal/setup_metahuman_animation_pipeline.py --offline-audit` first to verify current baseline (`9` plugins currently enabled; `0/12` Phase B animation plugins enabled).

### 1.1 `SpaceGame.uproject` — Append 12 Phase B Plugins inside `"Plugins": [...]`

```json
    { "Name": "PoseSearch",          "Enabled": true },
    { "Name": "MotionTrajectory",    "Enabled": true },
    { "Name": "MotionWarping",       "Enabled": true },
    { "Name": "Chooser",             "Enabled": true },
    { "Name": "IKRig",               "Enabled": true },
    { "Name": "ControlRig",          "Enabled": true },
    { "Name": "RigLogic",            "Enabled": true },
    { "Name": "MetaHumanCoreTech",   "Enabled": true },
    { "Name": "ContextualAnimation", "Enabled": true },
    { "Name": "SmartObjects",        "Enabled": true },
    { "Name": "StateTree",           "Enabled": true },
    { "Name": "GameplayStateTree",   "Enabled": true }
```

*(Note: Keep `MetaHumanCharacter` restricted to `"TargetAllowList": ["Editor"]`; all 12 plugins above are runtime-safe on UE 5.8.4 Linux Vulkan SM6. Defer `MassEntity`/`MassCrowd`/`MetaHumanCrowd` to Vertical Slice 2 crowd scaling.)*

### 1.2 `Source/SpaceGame/SpaceGame.Build.cs` — Runtime Module Dependencies

Add to `PublicDependencyModuleNames.AddRange(...)` (or `PrivateDependencyModuleNames` where only `.cpp` uses them):

```csharp
PrivateDependencyModuleNames.AddRange(new[]
{
    "HairStrandsCore",
    "ChaosClothAssetEngine",
    "PoseSearch",
    "MotionTrajectory",
    "MotionWarping",
    "Chooser",
    "IKRig",
    "ControlRig",
    "RigLogicModule",
    "MetaHumanCoreTech",
    "ContextualAnimation",
    "SmartObjectsModule",
    "GameplayTags",
    "StateTreeModule",
    "GameplayStateTreeModule"
});
```

### 1.3 Immediate Smoke Verification on AWS UE 5.8.4 Linux

```bash
python3 Tools/cloud_ue.py sync
python3 Tools/cloud_ue.py build
python3 Tools/cloud_ue.py script Tools/unreal/setup_metahuman_animation_pipeline.py
python3 Tools/cloud_ue.py test SpaceGame.NPC.SmartObjects
```

Expected output: `[Plugins] Phase B required enabled: 12/12`, all `/Game/Animation/*` folders created idempotently, and `SpaceGame.NPC.SmartObjects` **PASS** on Linux UE 5.8.4.

---

## 2. Epic GASP 500+ Clip Import & Offline MetaHuman Retargeting Workflow

### 2.1 Pull & Stage Epic's Free Game Animation Sample Project (GASP) on AWS UE 5.8

1. **Acquire GASP (Free, Epic Content License on Fab):**
   - Download Epic's **Game Animation Sample Project (UE 5.6–5.8)** from Fab (`GameAnimationSample`) on macOS/Win64 Fab Launcher or pre-packaged S3 staging tarball.
   - Sync the GASP locomotion, traversal, crouch, starts/stops/pivots, and `UEFN_Mannequin` assets straight into our canonical folder scaffold created by `setup_metahuman_animation_pipeline.py`:
     - Raw GASP clips → `Content/Animation/GASP/RawClips/` (`/Game/Animation/GASP/RawClips`)
     - GASP `UEFN_Mannequin` mesh/skeleton → `Content/Animation/GASP/Characters/UEFN_Mannequin/Meshes/SK_UEFN_Mannequin.uasset`
     - GASP Motion Matching assets → `Content/Animation/GASP/MotionMatching/` & `Content/Animation/GASP/Databases/`
   - *(Supplement for VS1 civilian Smart-Object Enter/Loop/Exit clips not in GASP: drop MoCap Online Civilian/Bar/Sitting/Crate clips into `Content/Animation/GASP/RawClips/{Social,Carry,ShipCrew,Interact}/`.)*

### 2.2 Offline Batch Retargeting onto Canonical MetaHuman Skeleton (Zero Runtime Retarget Cost)

All 26 SpaceGame MetaHumans (`Content/MetaHumans/cast.json`) share UE 5.8's unified `metahuman_base_skel` (`SKM_Manny_Simple` / `SK_UEFN_Mannequin` -> `metahuman_base_skel`) with `mh_arkit_mapping_pose` / `Face_Archetype_Skeleton` on `FaceComp`:

1. **IK Rigs (`Content/Animation/Retargeting/`):**
   - `IKR_GASP_UEFN_Mannequin` (source chains: `Spine`, `LeftArm`, `RightArm`, `LeftLeg`, `RightLeg`, `Head`, `LeftHandIK`, `RightHandIK`, `Root` = `pelvis`).
   - `IKR_Space_Mannequin` (fallback source for existing `/Game/Characters/Mannequins/Meshes/SK_Mannequin` & `SKM_Manny_Simple` clips).
   - `IKR_Space_MetaHuman_Body` (target chains matching 1:1 on `metahuman_base_skel`, **IK Goal Foot Lock = ON** to eliminate foot skate).
2. **IK Retargeters (`RTG_GASP_To_MetaHuman` & `RTG_Mannequin_To_MetaHuman`):**
   - Set **Translation Retargeting** on `metahuman_base_skel`:
     - `root` = `Animation`
     - `pelvis` = `AnimationScaled`
     - All other body bones = `Skeleton`
     *(Guarantees tall `191 cm` `citadel_commander` and short `162 cm` `meridian_citizen_b` share ONE PoseSearchDatabase with zero knee pop or floor penetration.)*
   - Run headless batch retarget via UE 5.8 Editor Python (`unreal.IKRetargetBatchOperation.duplicate_and_retarget(...)`) outputting retargeted clips into:
     - `/Game/Animation/MetaHuman/Locomotion/` (locomotion + seated + carry overlays)
     - `/Game/Animation/Montages/SmartObjects/` (`AM_Enter_*`, `AM_Loop_*`, `AM_Exit_*`, `AM_Talk_*`)
     - `/Game/Animation/MetaHuman/Combat/` (VS2 combat clips)
3. **Motion Matching Databases & Chooser Table:**
   - Build `PSS_SpaceMetaHuman_Locomotion`, `PSS_SpaceMetaHuman_Carry`, `PSS_SpaceMetaHuman_Seated` (VS1) and `PSS_SpaceMetaHuman_Combat` (VS2) in `/Game/Animation/GASP/MotionMatching/`.
   - Populate the `11` `UPoseSearchDatabase` assets (`PSD_Unarmed_WalkRelaxed`, `PSD_Unarmed_WalkBrisk`, `PSD_Unarmed_JogSprint`, `PSD_Carry_CargoCrate`, `PSD_Seated_CivilianSocial`, `PSD_Seated_ShipCrew`, etc.) and wire `CHT_SpaceMetaHuman_PoseSearch` choosing by `(gait, stance, carry_mode, combat_state, seated_mode)`.
4. **Control Rig Full-Body IK (`CR_SpaceMetaHuman_FBIK`) — Planet-Up Safe:**
   - **Foot-Lock & Stair/Catwalk IK:** Trace along `-ActorUp` (`+45 cm` to `-60 cm`) — **never** world `(0,0,-1)` — driving `foot_l`/`foot_r` IK goals and pelvis drop so boots plant cleanly on Port Meridian's `mkvm_open_mezzanine_catwalk_6m` grates and Mos Karran's `rooftop_stair` steps.
   - **Hand Contact IK (`HandIkTargetWorldCm`):** Wire `FSpaceSmartObjectClaim::HandIKTargetWorldCm` (`bHasHandIK == true`) directly into `CR_SpaceMetaHuman_FBIK`'s `LeftHandIK` / `RightHandIK` effectors according to `hand_ik_mode` (`Right` for elevator/door buttons, `KeypadPress` for consoles/kiosks, `HotasStick` for V7 pilot yokes, `TwoHand` for cargo crates & workbenches, `DrinkGlass`/`EatUtensil` for cantina/diner props).
5. **MetaHuman Face AnimBP (`ABP_SpaceMetaHuman_Face`, Near LOD `< 18 m`):**
   - Uses `mh_arkit_mapping_pose` / `Face_Archetype_Skeleton` with `CopyPoseFromMesh` + procedural eye blinks (`3–6 s` scaled by `BlinkRateScale`) + eye saccade look-at + additive RigLogic curves (`CTRL_expressions_*` driven directly by `FSpaceSmartObjectRegistry::GetMoodCurves(ESpaceNpcMood)`).
   - Past `18 m`, `SpaceMetaHuman.cpp` seamlessly switches `FaceComp` back to `SetLeaderPoseComponent(BodyMesh)` (zero Face AnimBP ticks at mid/far range!).

---

## 3. 4-Lane Parallel C++ Integration Plan (Strict Zero File Overlap)

Execute all 4 lanes simultaneously right after Section 1's plugin build turns green. Each lane owns strictly disjoint files:

```mermaid
flowchart LR
    P["Step 1: uproject + Build.cs\n(12 Plugins Enabled)"] --> L1 & L2 & L3 & L4
    L1["Lane 1: SpaceAnimInstance.{h,cpp}\n+ SpaceMetaHuman.cpp"]
    L2["Lane 2: SpaceSite.{h,cpp}\n(SmartObject Bulk & Stream Lifecycle)"]
    L3["Lane 3: SpaceNpcLife.cpp\n(SmartObject Errands + 4 Moods)"]
    L4["Lane 4: SpaceNpcLivingShowcase.cpp\n(-PlanetNpcLivingShowcase)"]
    L1 & L2 & L3 & L4 --> G["Glue + AWS UE 5.8 Build\n+ Live Showcase Visual Gate"]
```

### Lane 1 — Animation Graph Base, Planet-Up Trajectory, Control Rig & Facial Moods
- **Exclusive Files:** `Source/SpaceGame/Public/SpaceAnimInstance.h`, `Source/SpaceGame/Private/SpaceAnimInstance.cpp`, `Source/SpaceGame/Private/SpaceMetaHuman.cpp`
- **Concrete Changes:**
  1. Flip `USpaceAnimInstance` from `UCLASS(Transient, NotBlueprintable)` (`SpaceAnimInstance.h:50`) to `UCLASS(Transient, Blueprintable)` so `ABP_SpaceMetaHuman_Body` subclasses it cleanly.
  2. Add `UPROPERTY(BlueprintReadOnly)` motion-matching & smart-object state properties:
     - `FVector2D LocalVelocityMps`, `TArray<FVector> LocalTrajectoryPointsCm` (computed in `ActorUp`/`ActorForward`/`ActorRight` tangent frame!)
     - `FName ActiveOverlayId` (one of the 16 manifest overlays), `uint32 ActiveSlotKindMask`, `bool bInSmartObject`
     - `FVector HandIKTargetWorldCm`, `bool bHasHandIK`, `FName HandIKMode`
     - `ESpaceNpcMood ActiveMood`, `FSpaceNpcMoodCurves MoodCurves` (updated via `FSpaceSmartObjectRegistry::GetMoodCurves(ActiveMood)`)
  3. **Disable `StraightenSpine()`** (`SpaceAnimInstance.cpp:58-112, 272`) whenever `bIsMetaHuman == true` (preserving it only for sealed spacesuit EVA fallback).
  4. **Retire `SitAstride()`** (`SpaceAnimInstance.cpp:116-197`) for Smart-Object seating/crouching — keep `Ride.bOn` exclusively for `SpaceBike` until a dedicated speeder-bike pose replaces it.
  5. In `SpaceMetaHuman.cpp` (`~line 647`): swap `FaceComp` to `ABP_SpaceMetaHuman_Face` when viewer distance `< 18 m` (feeding `MoodCurves`, `LookAtWorldCm`, `bSpeaking`), reverting to `SetLeaderPoseComponent(BodyMesh)` past `18 m` for zero wasted mid/far ticks.

### Lane 2 — World Smart-Object Ownership & Tier-2 Streaming Lifecycle
- **Exclusive Files:** `Source/SpaceGame/Public/SpaceSite.h`, `Source/SpaceGame/Private/SpaceSite.cpp` (plus `Source/SpaceGame/Private/SpaceShip.cpp` station registration hook once Lane 2 finishes `SpaceSite`)
- **Concrete Changes:**
  1. Add member `FSpaceSmartObjectRegistry SmartObjects;` (loaded once from `FSpaceSmartObjectRegistry::ResolveDefaultRegistryPath()`) on `ASpaceSite` (or shared world-scoped singleton accessor so `ASpaceSite`, `ASpaceShip`, `ASpaceNpc`, and `ASpaceCharacter` query one unified spatial hash).
  2. **`ASpaceSite::BuildBlocks()` (`SpaceSite.cpp:532`):** While spawning exterior/outpost HISM instances, call `SmartObjects.RegisterSitePropInstance(Name, /*BuildingId=*/-1, PartId, InstanceWorldCm, bIsModularV2)` for every matched prop (bench, noodle bar, market stall, holo kiosk, crate stack, tram, door intercom). Zero extra `AActor`s spawned!
  3. **`ASpaceSite::SpawnStreamedBuildingInterior(BuildingIndex)` (`SpaceSite.cpp:1777`):** After spawning each Tier-2 interior prop in building `BuildingIndex`, call `SmartObjects.RegisterSitePropInstance(Name, BuildingIndex, Prop.PartId, PropWorldCm, /*bModularYMirror=*/true)` — instantly exposing all booth, office chair, cushion, bar stool, workbench, and bunk slots inside that streamed shell (`< 1 ms` per building!).
  4. **`ASpaceSite::DespawnStreamedBuildingInterior(UnloadIdx)` (`SpaceSite.cpp:2366`):** Call `SmartObjects.UnregisterBuilding(Name, UnloadIdx)` — instant zero-leak slot & claim teardown when player leaves past `45 m`.
  5. **`ASpaceSite::EndPlay()`:** Call `SmartObjects.UnregisterSite(Name)`.
  6. Attach `UMotionWarpingComponent` to `ASpaceNpc` and add `BeginSmartObjectInteraction(const FSpaceSmartObjectClaim&)` / `EndSmartObjectInteraction()` replacing the `Sitting`, `Lying`, and `CrouchAboard` procedural hacks (`SpaceSite.cpp:3848-3977`).

### Lane 3 — Smart-Object Driven Civilian Errands, Crate Carry & Paired 4-Mood Conversations
- **Exclusive Files:** `Source/SpaceGame/Private/SpaceNpcLife.cpp`
- **Concrete Changes:**
  1. Upgrade `ASpaceNpc::NextErrand()` (`SpaceNpcLife.cpp:175`) and `Begin()` (`SpaceNpcLife.cpp:112`) so role errands query `SmartObjects.ClaimNearestSlot(...)` before falling back to legacy `Spots[]`:
     - `EErrand::Break` → `ESpaceSmartSlotKind::SocialSeated` (`sit_bar_stool_high`, `sit_diner_booth`, `sit_plaza_bench`, `sit_floor_cushion`, `sit_lounge_low`) with `bPreferPairedFree = true`!
     - `EErrand::Post` → role-matched `ESpaceSmartSlotKind::WorkAny` (`bartender` -> `stand_vendor_counter`, `mechanic`/`engineer` -> `stand_workbench_repair` / `stand_console_operate`, `worker` -> `stand_crate_pickup_drop` hauling between dock stacks with `CarryCargoCrateTwoHand` overlay, `trader` -> `stand_vendor_counter`, `senate_aide`/`merchant` -> `sit_office_chair`).
     - `EErrand::Browse` → `ESpaceSmartSlotKind::StandKioskBrowse` (`holo_kiosk`, `vending_kiosk`, `market_stall`, `comm_booth`).
     - `EErrand::Chat` (`SpaceNpcLife.cpp:326`) → if partner NPC holds a `FSpaceSmartObjectClaim` with a free `PartnerSlotId`, claim `ClaimSlotById(PartnerSlotId, MyNpcId, MyClaim)` for **true paired booth/cushion/bar-stool seated conversation** with mutual eye contact and faction-driven `ESpaceNpcMood` (`Neutral`, `Cheerful`, `Defensive`, `Angry`)!
  2. Always release active `ClaimHandle` cleanly in `BreakAndRun()`, `EndPlay()`, death, and errand transitions (`SmartObjects.ReleaseClaim(ActiveClaim.ClaimHandle, MyNpcId)`) so zero orphaned locks ever persist.
  3. Wire elevator & sliding-door approach triggers to play `stand_button_press` (`Right` hand IK pinned to the call panel / intercom socket) and `stand_elevator_ride` while riding.

### Lane 4 — Live UE 5.8 Visual Proof Harness (`-PlanetNpcLivingShowcase`)
- **Exclusive Files:** `Source/SpaceGame/Private/SpaceNpcLivingShowcase.cpp` (NEW — plus 1-line hook in `SpaceGameMode.cpp` + `Tools/cloud_ue.py` during Coordinator glue!)
- **Concrete 8-Shot Visual Proof Sheet (`npc_living_1..8.png`, sentinel `[npc_living] done`):**
  1. **`npc_living_1_booth_pair.png`** — Port Meridian café (`mkf_padded_booth_table_4m`): two MetaHumans seated opposite via paired `PartnerSlotId`, `SeatedDinerEat` + `Cheerful` vs `Neutral` face close-up (`< 4 m`).
  2. **`npc_living_2_bar_and_crate.png`** — Port Meridian noodle bar (`mku_noodle_bar_counter_4m`): bartender tending counter + patrons on high bar stools (`SeatedBarDrink`, `FootrestPin`) + dock worker carrying a crate (`CarryCargoCrateTwoHand`).
  3. **`npc_living_3_plaza_and_stairs.png`** — Port Meridian plaza bench (`sit_plaza_bench`) + catwalk stair walker demonstrating `CR_SpaceMetaHuman_FBIK` Foot-Lock IK (zero floating/clipping boots).
  4. **`npc_living_4_transit_and_lift.png`** — Street tram passenger (`sit_transit_bench`, `SeatedTransitIdle`) + citizen pressing elevator/door button with Right-Hand IK (`stand_button_press`, `Right`).
  5. **`npc_living_5_kharis_cantina.png`** — Mos Karran cantina (`arch_kharis_low_table_cushions`): cross-legged MetaHumans drinking spice tea (`sit_floor_cushion`) + vendor at `fs_market_stall_4m`.
  6. **`npc_living_6_wyvern_crew.png`** — Wyvern V7 bridge & engineering: pilot seated in helm (`sit_pilot_helm`, `HotasStick`), engineer at console (`sit_engineering_chair`, `KeypadPress`), crew resting in bunk (`lie_bunk_sleep` — zero `-90°` rigid board!).
  7. **`npc_living_7_mood_strip.png`** — 4-up facial close-up lineup (`Neutral`, `Cheerful`, `Defensive`, `Angry`) proving RigLogic `CTRL_expressions_*` differentiation & live eye gaze.
  8. **`npc_living_8_dusk_living_street.png`** — Dusk establishing shot of Port Meridian promenade showing motion-matched strollers (`RelaxedWalk`/`BriskWalk`), seated plaza benches, and kiosk browsers coexisting at locked framerate.

---

## 4. Vertical Slice 1 Exit Gate -> Vertical Slice 2 Combat & Living-City Scaling Roadmap

### VS1 Exit Gate (Hard Automated & Visual Lock)
- [ ] `SpaceGame.NPC.SmartObjects` + all existing `22+` live UE 5.8 C++ automation tests **100% PASS**.
- [ ] `0` `SitAstride()` calls for chairs/benches/booths/crouches; `StraightenSpine()` disabled on MetaHumans; `0` `-90°` rigid-board bunk/death tilts.
- [ ] All `8` live UE 5.8 Vulkan SM6 shots in `-PlanetNpcLivingShowcase` inspected visually via `compose_live_ue_sheets.py` with zero foot-sliding, zero chair/table clipping, accurate Hand-IK button/HOTAS contact, and legible 4-mood facial expressions.

### Scaling from VS1 (Civilian Core) -> VS2 (Armed Combat, Cover, CQC & Circadian Crowds)
Once VS1 locks visually, expand along two clean tracks using the **exact same** `PoseSearch` + `ChooserTable` + `metahuman_anim_manifest.json` backbone already defined:

1. **VS2-A: Armed Locomotion, Tactical Cover & Hand-to-Hand Combat (`SpaceNpcMind.cpp`, `SpaceCharacter.cpp`, `SpaceAboard.cpp`)**
   - Activate the `5` combat overlays already authored in `metahuman_anim_manifest.json`:
     - **`ArmedPatrolRifleLow`** (`PSD_Armed_Rifle_LowReady`): relaxed two-handed patrol walk/idle for `guard`, `gate_guard`, `officer`, and `marine_trooper` across garrisons, citadels, and city checkpoints (eliminating constant muzzle-sweeping of civilians).
     - **`ArmedAimRifle`** (`PSD_Armed_Rifle_ADS`): 8-way combat strafe, pitch/yaw Aim Offset layered cleanly at `spine_02`, upper-body additive fire recoil & magazine reload montages while moving.
     - **`CombatCoverLow` & `CombatCoverHigh`** (`PSD_Combat_CoverLow` / `PSD_Combat_CoverHigh`): real mocap crouched cover, lean-out peek, and blind-fire against cover nodes in outpost assaults (`SpaceGroundAssault.cpp`) and ship boarding corridors (`SpaceBoardingAction.cpp`).
     - **`HandToHandGuard`** (`PSD_Combat_UnarmedCQC`): close-quarters unarmed guard stance, strafe, shove/punch/block, and synchronized `ContextualAnimation` grapple/takedown pairs, plus directional mocap hit-flinch & Physics Control death-to-ragdoll transitions.
   - Add **`sit_turret_gunner`** (`ship_turret_seat`, `HotasStick` + `FootrestPin`) inside multi-crew V7 ships (`sovereign_v7`, `bastion_v7`, `foundry_v7`).
2. **VS2-B: Circadian Daily Schedules & Megacity Crowd Density (`StateTree` + `MetaHumanCrowd`)**
   - Wire `SpaceNpcLife.cpp`'s `HourNow` (`0..24 h`) to `StateTree` daily schedules (`06:30` morning commute -> `09:00` work-shift Smart Objects -> `12:00`/`18:30` paired cantina/diner meals -> `22:30` return home to streamed apartments & ship bunks).
   - Keep the closest `25–35` interactive citizens as full `ASpaceNpc` MetaHumans (`PoseSearch` + Smart Objects + Near-LOD Face AnimBP `< 18 m`), while enabling `MassEntity` + `MassCrowd` + `MetaHumanCrowd` (`AnimToTexture`) for mid/far Port Meridian boulevard and Mos Karran bazaar density at locked 60 FPS.

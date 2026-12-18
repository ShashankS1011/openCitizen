# SpaceGame Phase B Vertical Slice 1 — 4-Subagent Parallel Execution Map (Zero File Collisions)

> **Operational Blueprint** for executing **Phase B Vertical Slice 1** — enabling all **12 pre-installed UE 5.8.4 Linux plugins**, staging/retargeting **Epic GASP Motion Matching + IK Rig + Planet-Up Control Rig FBIK**, and wiring **`ASpaceSite`**, **`SpaceNpcLife`**, **`USpaceAnimInstance`**, and **`SpaceNpcLivingShowcase`** across all **`33,981` live galaxy Smart-Object slots** — concurrently across **4 strictly non-overlapping subagent lanes** (mirroring our zero-collision [SPRINT_PHASE_A_PARALLEL_EXECUTION_MAP.md](./SPRINT_PHASE_A_PARALLEL_EXECUTION_MAP.md)).
>
> Companion to [DESIGN_METAHUMAN_AAA_ANIMATION_AND_SMART_OBJECT_NPC_PIPELINE.md](./DESIGN_METAHUMAN_AAA_ANIMATION_AND_SMART_OBJECT_NPC_PIPELINE.md).

---

## 0. Pre-Sprint Locked Foundations (Already Built & Verified)

Before launching Lanes 1–4, the following Phase B contracts, runtime engines, and offline/live gates are **already landed and green** (**`43 / 43` offline suites / `316 / 316` tests PASS** in `8.70 s` + live AWS UE 5.8.4 C++ tests PASS):

| Foundation | Canonical File(s) | Verified Metrics / Contract |
| :--- | :--- | :--- |
| **Prop-Defined Smart-Object Registry** | [prop_interaction_registry.json](../Content/Animation/SmartObjects/prop_interaction_registry.json) + [SpaceSmartObjectRegistry.h](../Source/SpaceGame/Public/SpaceSmartObjectRegistry.h) | `49` prop defs (`39` modular `.glb` + `10` `arch_*`), `24` families, `15+2` slot kinds, `16,506` instances → **`33,981` live galaxy slots** (`21,614` Port Meridian V11, `11,121` Mos Karran V4, `1,171` Arden/Kharis outposts, `75` V7 ship stations); live `SpaceGame.NPC.SmartObjects` PASS |
| **MetaHuman Anim & RigLogic Manifest** | [metahuman_anim_manifest.json](../Content/Animation/SmartObjects/metahuman_anim_manifest.json) + [combat_cover_and_weapon_stances.json](../Content/Animation/SmartObjects/combat_cover_and_weapon_stances.json) | `18` Smart-Object recipes, `16` locomotion/prop-carry/seated/combat overlays, `4` mood presets (`13` official UE 5.8 `CTRL_expressions_*` DNA curves, `0` typo'd ARKit curves), `184` total required animation assets (`VS1=141`, `VS2=43`) |
| **Circadian Daily Routine & Conversation Director** | [SpaceNpcSchedule.h](../Source/SpaceGame/Public/SpaceNpcSchedule.h) + [SpaceNpcSchedule.cpp](../Source/SpaceGame/Private/SpaceNpcSchedule.cpp) | `14` civilian roles, `24h` continuous routines, `2–3` NPC seated/standing clusters, `4` moods, `SyllableWave` lip-sync, `0.0833 ms/step` for `500` civilians + `40` groups; live `SpaceGame.NPC.DailyRoutines` (`12,964 / 12,964` PASS) |
| **Plugin Preflight, Retarget, Contextual & Living-World Tools** | [stage_phase_b_metahuman_plugins.py](../Tools/unreal/stage_phase_b_metahuman_plugins.py), [build_metahuman_retarget_and_rig.py](../Tools/unreal/build_metahuman_retarget_and_rig.py), [build_smart_object_contextual_anims.py](../Tools/unreal/build_smart_object_contextual_anims.py), [verify_gasp_clip_coverage.py](../Tools/unreal/verify_gasp_clip_coverage.py), [audit_npc_living_world_density.py](../Tools/unreal/audit_npc_living_world_density.py) | Idempotent `12`-plugin / `13`-module activator, `18`-chain IK Rig/Retargeter + Planet-Up FBIK Control Rig builder, `5`-sync-point `CA_*` builder, `0.094` Meridian peak saturation (`< 0.65` cap), `<= 16 / 48 / 200` LOD budget, `65/65` safe outpost closed-loop nav |

---

## 1. Concurrency Topology & Zero-Overlap Guarantee

```mermaid
flowchart TD
    Step0["Step 0: Coordinator Plugin Activation & Contract Freeze\n(stage_phase_b_metahuman_plugins.py --apply -> 12 Plugins + 13 Build.cs Modules\n+ Freeze SpaceSmartObjectRegistry.h & SpaceNpcSchedule.h)"]

    Step0 --> L1["Lane 1: Track B1-Assets\nEpic GASP Staging + IK Rig/Retargeter\n+ Planet-Up Control Rig + 18 CA_* Assets"]
    Step0 --> L2["Lane 2: Track B2-Anim\nUSpaceAnimInstance Motion Matching +\nPlanet-Up FBIK + RigLogic Face LOD"]
    Step0 --> L3["Lane 3: Track B3-World\nASpaceSite + SpaceNpcLife Live Wiring\nonto 33,981 Galaxy Smart-Object Slots"]
    Step0 --> L4["Lane 4: Track B4-Showcase\nSpaceNpcLivingShowcase 8-Shot Proof\n+ Suite #10 Gallery & Phase B Gate"]

    L1 --> Merge["Step 2: Coordinator Thin Glue Commit\n(~75 lines across 4 frozen bridge files)"]
    L2 --> Merge
    L3 --> Merge
    L4 --> Merge

    Merge --> Build["Step 3: Single AWS UE 5.8.4 Build + All C++ Tests\n+ Live -PlanetNpcLivingShowcase Blitz & QA Scorecard"]
```

### Step 0 — Coordinator Preflight (Run ONCE Before Spawning Lanes 1–4)

So **none** of the 4 parallel lanes touch `SpaceGame.uproject` or `SpaceGame.Build.cs`, the Coordinator executes one deterministic command before branching the 4 lanes:

```bash
# 1. Verify all 12 built-in UE 5.8.4 Linux .uplugin descriptors on AWS & apply idempotently
python3 Tools/unreal/stage_phase_b_metahuman_plugins.py --dry-run \
    --check-engine-plugins /mnt/ue58/home/ubuntu/UnrealEngine/Engine/Plugins
python3 Tools/unreal/stage_phase_b_metahuman_plugins.py --apply
```

This atomically enables all **12 pre-installed UE 5.8.4 Linux plugins** in `SpaceGame.uproject`:
`PoseSearch`, `MotionTrajectory`, `MotionWarping`, `Chooser`, `IKRig`, `ControlRig`, `RigLogic`, `MetaHumanCoreTech`, `ContextualAnimation`, `SmartObjects`, `StateTree`, `GameplayStateTree`

and appends all **13 runtime modules** in `Source/SpaceGame/SpaceGame.Build.cs`:
`PoseSearch`, `MotionTrajectory`, `MotionWarping`, `Chooser`, `IKRig`, `ControlRig`, `RigLogicModule`, `MetaHumanCoreTech`, `ContextualAnimation`, `SmartObjectsModule`, `StateTreeModule`, `GameplayStateTreeModule`, `GameplayTags`.

> **Frozen Core Phase B Headers During Step 1:** `SpaceSmartObjectRegistry.{h,cpp}`, `SpaceNpcSchedule.{h,cpp}`, `SpaceGame.uproject`, `SpaceGame.Build.cs`, and `Content/Animation/SmartObjects/*.json` are **read-only** for all 4 lanes during Step 1.

---

### Strict Ownership Matrix (ZERO Files Touched by More Than One Lane!)

| File / Directory | Owner | Reason / Isolation Rule |
| :--- | :--- | :--- |
| `Tools/unreal/setup_metahuman_animation_pipeline.py`, `build_metahuman_retarget_and_rig.py`, `build_smart_object_contextual_anims.py`, `verify_gasp_clip_coverage.py` | **Lane 1 (`B1-Assets`)** | Exclusive UE 5.8 Editor Python pipeline & GASP clip coverage owner |
| `Content/Animation/GASP/**`, `Content/Animation/MetaHuman/**`, `Content/Animation/Retargeting/**`, `Content/Animation/ControlRig/**`, `Content/Animation/Blueprints/**`, `Content/Animation/Contextual/**`, `Content/Animation/Montages/**` | **Lane 1 (`B1-Assets`)** | Exclusive `.uasset` authoring across all `14` canonical staging folders (`SmartObjects/*.json` stays read-only!) |
| `Tools/tests/test_metahuman_retarget_script.py`, `test_smart_object_contextual_anims.py`, `test_gasp_clip_coverage.py` | **Lane 1 (`B1-Assets`)** | Offline validation of GASP, IK Rig, Control Rig & Contextual Anim asset builds |
| `Source/SpaceGame/Public/SpaceAnimInstance.h`, `Private/SpaceAnimInstance.cpp`, `Public/SpaceMetaHuman.h`, `Private/SpaceMetaHuman.cpp` | **Lane 2 (`B2-Anim`)** | Exclusive animation instance, Planet-Up Motion Matching / FBIK & MetaHuman RigLogic Face LOD runtime owner |
| `Source/SpaceGame/Private/Tests/SpaceAnimPipelineTest.cpp` *(NEW)* | **Lane 2 (`B2-Anim`)** | C++ automation tests for Planet-Up trajectory, `StraightenSpine` retirement, FBIK traces, & Face LOD caps |
| `Source/SpaceGame/Public/SpaceSite.h`, `Private/SpaceSite.cpp`, `Private/SpaceNpcLife.cpp` | **Lane 3 (`B3-World`)** | Exclusive Smart-Object registration (`33,981` slots), Tier-2 streaming teardown, & circadian NPC AI/conversation runtime owner |
| `Source/SpaceGame/Private/Tests/SpaceNpcLivingWorldTest.cpp` *(NEW)* | **Lane 3 (`B3-World`)** | C++ automation tests for site registration, zero-leak Tier-2 streaming, claim mutexes, & paired conversation clusters |
| `Source/SpaceGame/Private/SpaceNpcLivingShowcase.cpp` *(NEW)*, `Private/Tests/SpaceNpcShowcaseContractTest.cpp` *(NEW)* | **Lane 4 (`B4-Showcase`)** | Brand-new standalone 8-shot live showcase TU & telemetry contract test (zero edits to `SpaceKitTest.cpp`!) |
| `Tools/unreal/compose_live_ue_sheets.py`, `Tools/unreal/generate_showcase_gallery_md.py`, `Tools/tests/test_phase_b_integrity_gates.py` *(NEW)* | **Lane 4 (`B4-Showcase`)** | Live QA contact sheet suite #10 (`npc_living`), gallery scorecard, & cross-lane Phase B regression gate |
| `SpaceGame.uproject`, `Source/SpaceGame/SpaceGame.Build.cs` | **Coordinator ONLY** *(Step 0)* | Patched once before parallel launch via `stage_phase_b_metahuman_plugins.py --apply` |
| `Source/SpaceGame/Private/SpaceKitTest.cpp`, `Private/SpaceCharacter.cpp`, `Private/SpaceShip.cpp`, `Tools/cloud_ue.py`, `Tools/tests/run_all_quality_gates.py` | **Coordinator ONLY** *(Step 2 Glue)* | Frozen during Step 1; Coordinator wires thin `~75`-line dispatch, player `[E]` interact, V7 ship slots, & CLI glue after Lanes 1–4 pass |

---

## 2. Pre-Sprint Merge-Seam Contracts (First-Try Clean Compile!)

Every lane codes against these exact lightweight interfaces so Lanes 1–4 compile cleanly together with zero circular includes and zero type mismatches at Step 2:

### Seam A — Lane 2 (`B2-Anim`) ↔ Lane 3 (`B3-World`): Pure POD Animation & RigLogic Bridge
Defined in `SpaceAnimInstance.h` (including only `SpaceNpcSchedule.h` — so Lane 2 **never** includes `SpaceSite.h` while Lane 3 is editing it!):

```cpp
struct SPACEGAME_API FSpaceNpcAnimBridgeState
{
	// --- Planet-Up & Motion Matching Trajectory (Character-Local Tangent Frame) ---
	bool bMetaHumanPipelineActive = false; // Disables legacy StraightenSpine() when true!
	FVector PlanetUpWorld = FVector::UpVector;
	FVector2D DesiredGroundVelLocalCm = FVector2D::ZeroVector; // +X Forward, +Y Right in tangent plane
	float FacingYawDeltaRad = 0.0f;                            // Desired turn-in-place / pivot delta
	FSpaceLocomotionLayerSpec LayerSpec;                       // From FSpaceNpcDailySchedule::ResolveLocomotionLayer()

	// --- Active Smart-Object Contextual Anim & Control Rig IK ---
	bool bInSmartObjectSlot = false;
	FName ActiveSlotKind = NAME_None;          // Canonical 17 slot_kinds (e.g., "sit_diner_booth")
	FString ContextualAnimAssetPath;           // "/Game/Animation/Contextual/CA_*"
	FVector SeatHipTargetWorldCm = FVector::ZeroVector;
	bool bHasSeatHipTarget = false;
	FVector LeftHandIKWorldCm = FVector::ZeroVector;
	FVector RightHandIKWorldCm = FVector::ZeroVector;
	float HandIKAlpha = 0.0f;                  // [0..1] smooth ease into < 5 mm hand contact
	FName HeldPropId = NAME_None;              // Matches prop_interaction_registry.json held_prop_pool

	// --- MetaHuman Gaze, RigLogic Mood & LOD Tiering ---
	FVector LookAtWorldCm = FVector::ZeroVector;
	bool bHasLookAtTarget = false;
	ESpaceConversationMood Mood = ESpaceConversationMood::Neutral;
	ESpaceConversationGesture Gesture = ESpaceConversationGesture::IdleListen;
	FSpaceConversationFacialWeights FacialWeights; // Smile, BrowFurrow, JawTalk, HeadNod, PostureOpenness [0..1]
	bool bIsSpeaking = false;
	bool bYieldingToPlayer = false;
	float ViewerDistanceCm = 0.0f;             // Drives Near (< 18 m) / Mid (18-45 m) / Far (> 45 m) Face & URO LOD
};
```

- **Lane 2 (`B2-Anim`)** adds `FSpaceNpcAnimBridgeState Bridge;` to `USpaceAnimInstance` and exposes `SpaceMetaHuman::UpdateFaceLodAndRigLogic(AActor* Owner, const FSpaceNpcAnimBridgeState& Bridge, int32 ActiveNearFaceCount)` enforcing the `18 m` / `<= 16` Near Face AnimBP cap and writing the exact `13` official UE 5.8 `CTRL_expressions_*` DNA curves.
- **Lane 3 (`B3-World`)** fills `Anim->Bridge` each tick inside `ASpaceNpc` (`SpaceNpcLife.cpp`) from `FSpaceNpcDailySchedule::EvaluateNpc`, `FSpaceConversationDirector::GetMemberState`, and the active `FSpaceSmartObjectClaim` — removing all legacy `SitAstride()` and `bBentToWork` haunch-crouch assignments for Smart-Object NPCs.

### Seam B — Lane 1 (`B1-Assets`) ↔ Lane 2 (`B2-Anim`) & Lane 3 (`B3-World`): Locked Asset Paths, Control Rig Pins & Sync Points
Locked in `Content/Animation/SmartObjects/metahuman_anim_manifest.json` (read-only during Step 1):

| Contract Surface | Exact Locked Names (Zero Drift Allowed) |
| :--- | :--- |
| **Canonical Retarget & Rig Assets** | `/Game/Animation/Retargeting/IK_UEFN_Mannequin`, `IK_MetaHuman_Body`, `RTG_GASP_To_MetaHuman`, `/Game/Animation/ControlRig/CR_SpaceMetaHuman_FBIK`, `/Game/Animation/Blueprints/ABP_SpaceMetaHuman_Body`, `ABP_SpaceMetaHuman_Face` |
| **Control Rig FBIK Public Pins** | `bEnableFootLock`, `PlanetUpWorld`, `LeftHandIKWorld`, `RightHandIKWorld`, `HandIKAlpha`, `LookAtWorld`, `SeatHipTargetWorld` |
| **MotionWarping 5-Point Syncs** | `EntryWarpTarget`, `SeatOrActionPivot`, `HandIKLeft`, `HandIKRight`, `ExitWarpTarget` across all `18` `/Game/Animation/Contextual/CA_*` assets |
| **Official RigLogic DNA Curves (`13`)** | `CTRL_expressions_mouthCornerPullL/R`, `mouthCornerDepressL/R`, `browRaiseInL/R`, `browDownL/R`, `eyeCheekRaiseL/R`, `mouthPressU`, `eyeSquintInnerL/R` (validated by `test_metahuman_riglogic_mood_curves.py`) |

### Seam C — Lane 4 (`B4-Showcase`) ↔ Coordinator (`SpaceKitTest.cpp` & `Tools/cloud_ue.py`): Standalone Showcase TU
Mirrors `SpaceDiegeticShowcase.cpp` and `SpaceLightingShowcase.cpp` 1:1:

```cpp
namespace SpaceNpcLivingShowcaseDetail
{
	struct FContext
	{
		UWorld* World = nullptr;
		APlayerController* PC = nullptr;
		ASpaceSite* ActiveSite = nullptr;
		ASpaceShip* ActiveShip = nullptr;
		int32 Step = 0;
		float Elapsed = 0.0f;
		bool bDone = false;
	};

	void Tick(FContext& Ctx, float DeltaSeconds);
}
```
- **Lane 4** implements `Source/SpaceGame/Private/SpaceNpcLivingShowcase.cpp` (flag `-PlanetNpcLivingShowcase`, sentinel `[npc_living_live] done`, `8` live shots `npc_living_live_1..8.png`, telemetry JSON `Saved/Reports/npc_living_showcase_telemetry.json`).
- **Coordinator Glue (Step 2)** adds an 8-line dispatch branch in `SpaceKitTest.cpp` and a single `npc_living_showcase` subcommand in `Tools/cloud_ue.py`.

---

## 3. Detailed Lane Assignments & Deliverables

### Lane 1 — `Track B1-Assets`: Epic GASP Motion Matching, IK Rig, Control Rig & Contextual Anim Asset Pipeline
- **Scope:**
  1. **GASP Staging & Clip Coverage (`setup_metahuman_animation_pipeline.py` + `verify_gasp_clip_coverage.py`):**
     - Create all `14` canonical `/Game/Animation/*` folders inside UE 5.8.4 Editor (`--create-folders`), stage Epic Fab GASP locomotion clips into `/Game/Animation/GASP/RawClips/`, and run `verify_gasp_clip_coverage.py` tracking all **`141` VS1** required animation assets (out of `184` VS1+VS2 total) down to `0` missing VS1 GASP clips.
  2. **18-Chain Offline Batch Retargeting & PoseSearch Databases (`build_metahuman_retarget_and_rig.py`):**
     - Build/verify `IK_UEFN_Mannequin` → `IK_MetaHuman_Body` (`RTG_GASP_To_MetaHuman`) with `pelvis=AnimationScaled`, `root/ik_*=Animation`, all other body bones=`Skeleton` (eliminating shoulder crunch & foot-slide across `162–191 cm` `Content/MetaHumans/cast.json`).
     - Batch-retarget GASP clips via `unreal.IKRetargetBatchOperation` into `/Game/Animation/MetaHuman/Retargeted/` preserving root motion & AnimCurves, and populate the `11` `UPoseSearchDatabase` assets + `UChooserTable` + `CR_SpaceMetaHuman_FBIK` with all 7 Seam B pins.
  3. **18 Contextual Animation Scenes (`build_smart_object_contextual_anims.py`):**
     - Build all `18` `/Game/Animation/Contextual/CA_*` assets with exact 5-point MotionWarping sync points and paired-conversation sync rules across all `6` social families (`diner_booth`, `bar_counter`, `plaza_bench`, `floor_cushions`, `lounge_seating`, `dining_table`), plus the `4` RigLogic facial mood PoseAssets (`PA_MH_Mood_Neutral/Cheerful/Defensive/Angry`).
- **Done Gate:** `test_metahuman_retarget_script.py`, `test_smart_object_contextual_anims.py`, and `test_gasp_clip_coverage.py` `100%` PASS; AWS UE 5.8.4 Editor runs emit `[script] done` with valid `.uasset` outputs in `/Game/Animation/`.

### Lane 2 — `Track B2-Anim`: `USpaceAnimInstance` + `SpaceMetaHuman` Motion Matching, Planet-Up FBIK & RigLogic Face Runtime
- **Scope:**
  1. **Planet-Up Local-Tangent Motion Matching (`SpaceAnimInstance.{h,cpp}`):**
     - Implement Seam A `FSpaceNpcAnimBridgeState Bridge;` on `USpaceAnimInstance`.
     - Generate past/future trajectory points strictly in character-local tangent space (`ActorForward`, `ActorRight`, `PlanetUpWorld`) so `PoseSearch` Motion Matching + `ChooserTable` + `Inertialization` (`0.18–0.28 s`) works identically on spherical planets (Arden, Kharis) and banking V7 ship decks.
     - **Retire `StraightenSpine()` for MetaHumans** (`bMetaHumanPipelineActive == true`; preserve opt-in sealed hard-suit flag only) and **retire legacy `SitAstride()` for Smart Objects** (preserve speeder-bike `FSpaceRidePose` only).
  2. **Planet-Up Control Rig Foot-Lock & Hand Contact IK (`SpaceAnimInstance.cpp`):**
     - Trace `foot_l` / `foot_r` along `-PlanetUpWorld` (`+45 cm` to `-60 cm`) feeding `CR_SpaceMetaHuman_FBIK` so boots plant squarely on Port Meridian steel catwalks (`mkvm_open_mezzanine_catwalk_6m`), civic stairs, and Mos Karran rooftop stone steps.
     - Feed `LeftHandIKWorld`, `RightHandIKWorld`, `HandIKAlpha`, and damped 4-segment `spine_04 (15%) / neck_01 (25%) / head (35%) / eyes (25%)` look-at clamped cleanly inside `±70°`.
  3. **LOD-Tiered RigLogic Faces & Crowd Performance (`SpaceMetaHuman.{h,cpp}`):**
     - **Near (`< 18 m`, hard cap `<= 16` active close NPCs):** Run `ABP_SpaceMetaHuman_Face` (`CopyPoseFromMesh` + procedural `3–6 s` blink + micro-saccades + 13 official `CTRL_expressions_*` DNA mood curves + `SyllableWave` jaw lip-sync).
     - **Mid (`18–45 m`, cap `<= 48`):** Fall back to `SetLeaderPoseComponent(BodyMesh)` + URO (`bEnableUpdateRateOptimizations = true`).
     - **Far (`> 45 m`, cap `<= 200`):** Hair cards (`SetUseCards(true)`) + reduced animation cadence (`<= 5.0 ms` total CPU budget, `<= 1,536 MB` VRAM).
  4. **C++ Automation Gate (`SpaceAnimPipelineTest.cpp`):**
     - Assert tangent-frame trajectory invariance under rotated planet normals (equator, pole, `35°` banked ship deck), `StraightenSpine` bypass on MetaHumans, Near Face LOD cap `<= 16`, and RigLogic curve bounds `[0, 1]`.
- **Done Gate:** Zero Clang `-Werror -Wshadow` warnings; `SpaceAnimPipelineTest` + `test_metahuman_riglogic_mood_curves.py` `100%` PASS.

### Lane 3 — `Track B3-World`: `ASpaceSite` + `ASpaceNpc` Live Smart-Object Wiring onto All `33,981` Galaxy Slots
- **Scope:**
  1. **Zero-Actor Worldwide Smart-Object Registration (`SpaceSite.{h,cpp}`):**
     - Embed `FSpaceSmartObjectRegistry SmartObjects;` on `ASpaceSite`, loading `Content/Animation/SmartObjects/prop_interaction_registry.json` once at site init.
     - During `ASpaceSite::Build()`, call `SmartObjects.RegisterSitePropInstance(SiteKey, INDEX_NONE, PartId, WorldTransformCm, /*bModularYMirror=*/true)` for every modular exterior HISM prop (`10,012` Port Meridian + `2,332` Mos Karran + `1,171` Arden/Kharis outposts = `13,515` exterior slots) with **zero extra `AActor`s**.
     - Wire Tier-2 interior streaming (`28 m` load / `45 m` unload ring): register every streamed building prop (`BuildingId >= 0`, unlocking `11,602` Port Meridian + `8,789` Mos Karran interior slots = `20,391` interior slots) on load and invoke `SmartObjects.UnregisterBuilding(SiteKey, BuildingId)` on unload (evicting active claims cleanly with zero leaks!).
  2. **Circadian Living-World AI & Motion-Warped Smart-Object Execution (`SpaceNpcLife.cpp` + `SpaceSite.cpp`):**
     - Attach `FSpaceNpcDailySchedule`, `FSpaceConversationDirector`, and `UMotionWarpingComponent` to site NPCs; map existing roles (`trader`, `mechanic`, `bartender`, `worker`, `guard`, etc.) via `FSpaceNpcDailySchedule::RoleFromName`.
     - Replace static `Spots[]`, robotic `bBentToWork` crouch (`SpaceNpcLife.cpp:789–797`), and rigid `-90°` bunk/death actor tipping (`SpaceSite.cpp:3798, 3871`) with:
       1. `EvaluateNpc(Profile, HourNow)` → prioritized `PreferredSlotKinds` + `bPrefersPairedSocialSlot`.
       2. `SmartObjects.ClaimNearestSlot(...)` (and `ClaimSlotById(PartnerSlotId)` for `2–3` NPC paired conversations on `diner_booth`, `bar_counter`, `plaza_bench`, `floor_cushions`, `lounge_seating`, `dining_table`).
       3. `ASpaceSite::Route()` walk along verified closed-loop paths (`test_outpost_walk_nav_safety.py`) to `Claim.EntryStandWorldCm`.
       4. `UMotionWarpingComponent` sync (`EntryWarpTarget` → `SeatOrActionPivot` → `HandIKLeft/Right` → `ExitWarpTarget`) + `UContextualAnimSceneAsset` Enter → Loop/Sub-Actions (eat, drink, console, repair, cargo crate pickup/carry/drop) → Exit → `ReleaseClaim`.
       5. Populate Seam A `Anim->Bridge` every frame and gracefully yield conversation clusters (`InterruptForPlayer`, `0.40 s` fade) whenever `ASpaceCharacter` approaches within `2.8 m`.
  3. **C++ Automation Gate (`SpaceNpcLivingWorldTest.cpp`):**
     - Verify Port Meridian / Mos Karran / Outpost registration totals, zero double-claims across `200+` concurrent NPCs, `0` leaked slots across `10` Tier-2 building stream-in/out cycles, paired booth/cushion conversation turn-taking, and player yield recovery.
- **Done Gate:** `SpaceNpcLivingWorldTest`, `SpaceSmartObjectTest`, `SpaceNpcScheduleTest`, `test_npc_living_world_density.py`, and `test_outpost_walk_nav_safety.py` `100%` PASS.

### Lane 4 — `Track B4-Showcase`: Standalone `SpaceNpcLivingShowcase` Visual Proof, Telemetry & Phase B QA Scorecard
- **Scope:**
  1. **8-Shot Live UE 5.8.4 Vulkan SM6 Visual Proof (`Source/SpaceGame/Private/SpaceNpcLivingShowcase.cpp`):**
     - Implement standalone `SpaceNpcLivingShowcaseDetail::Tick` (`-PlanetNpcLivingShowcase`, sentinel `[npc_living_live] done`, `npc_living_live_1..8.png`):
       1. `npc_living_live_1.png` — **Port Meridian Civic Plaza:** Motion-Matched stroll + bench paired conversation (`Cheerful` vs `Neutral` RigLogic facial close-up `< 6 m`).
       2. `npc_living_live_2.png` — **Port Meridian Steel Catwalk & Civic Stairs:** Planet-Up `CR_SpaceMetaHuman_FBIK` foot-lock planted cleanly on `mkvm_open_mezzanine_catwalk_6m` grates (zero foot-slide or hovering heels).
       3. `npc_living_live_3.png` — **Port Meridian Diner / Noodle Bar Interior:** `CA_Sit_Booth_SlideIn` + `CA_Sit_BarStool_High` seated eating/drinking with `< 5 mm` Hand Contact IK on mug/bowl.
       4. `npc_living_live_4.png` — **Port Meridian Elevator & Sliding Door Intercom:** `CA_Press_WallButton_R` Right-Hand IK pinned to `mkvm_armored_service_door_intercom_3m` / lift call pad.
       5. `npc_living_live_5.png` — **Port Meridian Dockside Cargo Haul:** Two-handed crate pickup & `CarryCargoCrateTwoHand` weighted locomotion with dual-hand grip lock.
       6. `npc_living_live_6.png` — **Mos Karran Cantina & Rooftop Stairs:** `CA_Sit_FloorCushion` cross-legged desert tea conversation (`Defensive` vs `Angry` RigLogic close-up!) + stone stair foot-lock.
       7. `npc_living_live_7.png` — **Outpost Industrial Workbench:** `CA_Workbench_Repair` standing tool operation (confirming zero legacy `bBentToWork` haunch-crouch!).
       8. `npc_living_live_8.png` — **Wyvern V7 Cockpit & Engineering Bay:** `CA_Sit_PilotHelm` + `CA_Sit_EngineeringStation` seated crew with Hands-on-HOTAS IK & `0%` twin-MFD sightline occlusion.
     - Write `Saved/Reports/npc_living_showcase_telemetry.json` asserting `sit_astride_smart_object_calls == 0`, `straighten_spine_metahuman_calls == 0`, `double_claims == 0`, `near_face_lod_count <= 16`, `mid_lod_count <= 48`, and `anim_cpu_ms <= 5.0`.
  2. **10-Suite Live Gallery & Phase B Integrity Gate (`compose_live_ue_sheets.py`, `generate_showcase_gallery_md.py`, `test_phase_b_integrity_gates.py`):**
     - Add `npc_living` as Live Suite #10 (`8` shots, `4×2` contact sheet + exposure/contrast QA thresholds) in `compose_live_ue_sheets.py` and `generate_showcase_gallery_md.py` (`9 -> 10` live suites).
     - Author `Tools/tests/test_phase_b_integrity_gates.py` (mirroring `test_phase_a_integrity_gates.py`, `< 0.5 s` offline Python) cross-checking all 4 Phase B lanes: `12` plugins / `13` Build.cs modules, Seam A `FSpaceNpcAnimBridgeState` parity, `StraightenSpine`/`SitAstride` retirement guards, `33,981` slot accounting, `13` official `CTRL_expressions_*` DNA curves, and `10`-suite `cloud_ue.py` ↔ `compose_live_ue_sheets.py` ↔ `generate_showcase_gallery_md.py` agreement.
     - Add `Source/SpaceGame/Private/Tests/SpaceNpcShowcaseContractTest.cpp` validating telemetry schema & shot-count invariants.
- **Done Gate:** `test_phase_b_integrity_gates.py` `100%` PASS; live `-PlanetNpcLivingShowcase` captures `8/8 OK` shots with `0` telemetry violations and `0` QA flags.

---

## 4. Coordinator Integration Checklist (Step 2 — Post-Parallel Merge)

Once all 4 lanes report **GREEN** on offline checks & isolated unit tests:

1. **Wire 4 Thin Glue Files (`~75` lines total, single pass):**
   - `Source/SpaceGame/Private/SpaceKitTest.cpp`: Add `-PlanetNpcLivingShowcase` dispatch calling `SpaceNpcLivingShowcaseDetail::Tick` (`~10` lines).
   - `Source/SpaceGame/Private/SpaceCharacter.cpp`: Route `[E]` contextual interact on nearby `bAllowPlayer == true` Smart-Object slots (`ClaimNearestSlot(..., /*bForPlayer=*/true)` → `UMotionWarpingComponent` Enter/Exit → `ReleaseClaim`) and sync player `Anim->Bridge` (`~25` lines).
   - `Source/SpaceGame/Private/SpaceShip.cpp`: Register all `8` V7 ships' `stations[]`, `bunks[]`, `doors[]`, and `elevators[]` (`75` interactive slots) into `FSpaceSmartObjectRegistry` via `ShipStationTemplates` and drive seated pilot/crew `Anim->Bridge` (`~25` lines).
   - `Tools/cloud_ue.py`: Register `npc_living_showcase`, `phase_b_retarget`, and `phase_b_contextual` subcommands (`~15` lines), and register `test_phase_b_integrity_gates` in `Tools/tests/run_all_quality_gates.py` (`43 -> 44` suites!).
2. **Single Incremental AWS UE 5.8.4 Linux Build & Full C++ Automation Sweep:**
   - Compile `SpaceGameEditor` on AWS L4 with all `12` Phase B plugins enabled.
   - Run Phase B + Phase A C++ automation tests (`SpaceAnimPipelineTest`, `SpaceNpcLivingWorldTest`, `SpaceNpcShowcaseContractTest`, `SpaceSmartObjectTest`, `SpaceNpcScheduleTest`, `SpaceDiegeticScreenTest`, `SpaceElevatorTest`, `SpaceShipV6Test`, `SpaceLightingStandardsTest`, `SpaceCityInteriorsTest`).
   - Run `build_metahuman_retarget_and_rig.py` and `build_smart_object_contextual_anims.py` via `cloud_ue.py script` and confirm `verify_gasp_clip_coverage.py` reports `100%` VS1 coverage (`141/141`).
3. **Live Visual Proof Blitz & Master QA Gate:**
   - Capture `-PlanetNpcLivingShowcase` (`8/8` shots) + regression sweeps on `-PlanetMeridianLiveShowcase`, `-PlanetMosKarranLiveShowcase`, and `-PlanetShipInteriorShowcase`.
   - Run `python3 Tools/tests/run_all_quality_gates.py` (**`44 / 44` suites PASS**) + `compose_live_ue_sheets.py` + `generate_showcase_gallery_md.py` confirming **`10 / 10` live suites, `0` flagged shots, `0` foot-slide/chair-clip/RigLogic defects**!

# MetaHuman AAA Animation & Prop-Defined Smart-Object NPC Pipeline (UE 5.8)

**Status:** Architectural Design & Phased Roadmap (Next Major Phase — Post Current Ship/City Lock)  
**Target Engine:** Unreal Engine 5.8.4 (Linux Vulkan SM6 + macOS/Win64)  
**Scope:** Complete replacement of `USpaceAnimInstance` placeholder animations with **MetaHuman + Motion Matching (GASP / Pose Search) + Control Rig Foot-Lock IK + Prop-Defined Smart Objects & Contextual Animations** across Port Meridian V11 (`52k` instances + `200` interiors), Mos Karran V4 (`52k` instances + `150` interiors), all `65` planetary outposts, and all `8` V7 ships.  
*(Note: Wardrobe/clothing variety is intentionally deferred in this phase — we keep our existing `MetaHumanCharacter` / `wardrobe_v1` outfits and focus 100% on eliminating terrible animations and establishing an AAA movement, interaction, and civilian-life bar.)*

---

## 1. Honest Diagnosis of the Current Animation System

Reading the current C++ runtime (`SpaceAnimInstance.h/.cpp`, `SpaceMetaHuman.cpp`, `SpaceSite.cpp`, `SpaceNpcLife.cpp`, `SpaceCharacter.cpp`) explains exactly why characters currently look stiff, robotic, and broken:

| Subsystem | Current Implementation (Exact Code) | Why It Looks Terrible | Target AAA Replacement |
| :--- | :--- | :--- | :--- |
| **Core Anim Graph** | `USpaceAnimInstance` (`SpaceAnimInstance.cpp:199-478`, `UCLASS(Transient, NotBlueprintable)`) manually blends 8-way template mannequin clips (`/Game/Characters/Mannequins/Anims/MF_*`) using a single `StridePhase`. | No starts, stops, 90°/180° pivots, turn-in-place, deceleration, or stride matching; visible foot-sliding on turns/stairs; hard velocity crossfades. | **UE 5.8 Motion Matching (`PoseSearch` + `ChooserTable`)** seeded from **GASP (500+ AAA mocap clips)** + **Inertialization** + **Control Rig Foot-Lock & Stair/Slope IK**. |
| **Spine / Posture** | `StraightenSpine(Output.Pose, 0.3f)` (`SpaceAnimInstance.cpp:58-112, 272`) strips **70%** of spine curvature on *every* frame (originally written for a rigid spacesuit helmet). | Turns organic MetaHumans into stiff wooden mannequins with frozen torsos and dead weight-shift. | **Remove `StraightenSpine` for MetaHumans** (keep optional helmet-pitch clamp only for sealed hard-suit EVA). Let mocap spine/pelvis dynamics drive natural weight transfer. |
| **Sitting & Crouching** | `SitAstride()` (`SpaceAnimInstance.cpp:116-197`) + `SpaceSite.cpp:3948-3963` overwrites bone transforms with a hardcoded 4-bone leg/arm V-solver (`Sitting > 0.5` or `CrouchAboard > 0.3`). | Zero sit-down/stand-up transitions; characters snap/slide into rigid stick-figure poses with floating hands and clipped thighs; workers "bend to work" via a robotic crouch (`SpaceNpcLife.cpp:789-797`). | **Prop-Defined Smart Objects + `MotionWarping` + `ContextualAnimation`** (true Enter → Loop/Sub-Action → Exit mocap montages per seat/console archetype). |
| **Lying in Bunks & Death** | `ASpaceNpc::Tick` (`SpaceSite.cpp:3871`) & `TickDead` (`SpaceSite.cpp:3798`) rotate the entire standing actor `-90°` backward (`FQuat(Side, -UE_HALF_PI * L)`). | Characters tip over backward like rigid wooden chess pieces when getting into ship bunks or dying. | Bunk **Contextual Animation** (sit on edge → swing legs in → sleep loop → sit up → stand) and **mocap death + Physics Control ragdoll blend**. |
| **MetaHuman Face & Gaze** | `SpaceMetaHuman.cpp:647` sets `FaceComp->SetLeaderPoseComponent(BodyMesh)` + crude 2-bone `neck_01`/`head` yaw/pitch add in `SpaceAnimInstance.cpp:273-300`. | Dead-eyed wax faces with zero blinking, zero eye saccades, zero speaking lip motion, and zero emotional expression during conversations. | **LOD-Tiered MetaHuman Face AnimBP** (`< 18 m`): `CopyPoseFromMesh` + procedural blink/saccade eye look-at + RigLogic mood curves (`Neutral`, `Cheerful`, `Defensive`, `Angry`) + speech lip-envelope. |
| **World Interaction Coupling** | `ASpaceSite` only tracks flat `Spots[]` (`point`, `facing`, `pose`, `role`); props in HISM (`meridian_v2.json`, interiors) have zero interaction metadata. | NPCs stand near counters/benches rather than truly sitting on bar stools, booths, benches, trams, or pressing door/elevator buttons. | **Define-Once Prop Interaction Registry (`FSpacePropInteractionSpec`)** bound per `part_id`/`StaticMesh` → auto-registered across all `100k+` HISM & streamed interior instances. |

### Critical SpaceGame Constraint: Round-Planet & Moving-Ship Local Gravity
`SpaceAnimInstance.h:36-38` highlights a genuine SpaceGame constraint we **must preserve**: characters stand on curved planets (Arden, Kharis) and banking/pitching V7 ships where local `Up` is **not** world `(0, 0, +1)`. Every component in the new pipeline must respect character-local `Up`:
- **Motion Matching Trajectory:** Compute past/future trajectory samples in the character's **tangent-plane local frame** (using `ActorUp`, `ActorForward`, `ActorRight`), never hardcoding world `+Z`.
- **Control Rig Foot IK & Stair Adaptation:** Trace floor/step contacts along `-ActorUp` (`+45 cm` to `-60 cm`) rather than `(0, 0, -1)`.
- **Motion Warping & Contextual Animation:** Author all Smart Object slot transforms in prop-local space; compose world warp targets via full 3D `FTransform` (`SlotLocal * PropWorld`) so seated pilots/crew seamlessly follow moving/rolling V7 ships and curved planet surfaces.

---

## 2. Best-in-Class UE 5.8 MetaHuman Animation Pipeline & Libraries

### 2.1 Animation Library Evaluation (Fastest Path to Genuine AAA Quality)

| Source / Library | Content & Strengths | Cost / Licensing | Retarget to MetaHuman | Verdict for SpaceGame |
| :--- | :--- | :--- | :--- | :--- |
| **Epic Game Animation Sample Project (GASP)** *(Fab / UE 5.5–5.8)* | **500+ AAA studio-captured mocap clips** engineered specifically for UE5 **Motion Matching (`PoseSearch`)** + **Chooser Tables** + **Motion Warping**: walk, jog, run, crouch, starts, stops, 45°/90°/180° pivots, strafing, stairs, slopes, vault/mantle, and UE 5.6–5.8 multi-character interaction assets. Includes native **MetaHuman** body setup & `IKRig`/`IKRetargeter`. | **Free** (Epic Content License on Fab — royalty-free for UE projects) | **Native / 1-click** (UEFN/Manny/MetaHuman retarget profiles included) | **MANDATORY FOUNDATION** — instantly solves 100% of core locomotion with zero foot-sliding. |
| **MoCap Online (Pro Packs on Fab)** — *Mobility Pro, Civilian / Social / Bar / Sitting Packs, Rifle Pro, Pistol Pro* | Studio-grade optical mocap, clean foot plants, explicit **root-motion + in-place** variants, complete Enter/Loop/Exit sets (sitting, bar stools, benches, drinking, talking gestures, crate carry, rifle-lowered patrol, ADS strafing, cover). | Commercial (`~$40–$100/pack` on Fab) | **Clean** (native UE5 Manny skeleton → batch IK Retarget to MetaHuman) | **PRIMARY INTERACTION & COMBAT LIBRARY** — best off-the-shelf coverage for Vertical Slices 1–3. |
| **Kubold (*Movement Animset Pro, Rifle Animset Pro, Pistol Animset Pro*)** | Battle-tested AAA combat transitions, sharp stops, crisp ADS rifle/pistol locomotion, cover & hit reactions. | Commercial (`~$30–$70/pack` on Fab) | **Clean** (UE4/UE5 Mannequin → MetaHuman IK Retargeter) | **STRONG ALTERNATIVE / SUPPLEMENT** for Vertical Slice 3 combat & armed patrols. |
| **Fab Civilian / Everyday Life Mocap Packs** *(e.g., Sitting/Chair, Bar/Tavern, Console/Typing, Conversation Gesture packs)* | High coverage of niche civilian loops (bar stool hop-up, booth dining, datapad/console typing, gesturing while seated, waving, leaning on rail). | Commercial (`~$20–$60/pack` on Fab) | Standard UE5 Manny IK Retarget | **TARGETED FILLERS** for Vertical Slice 1 & 2 Smart Objects. |
| **Rokoko Studio / Rokoko Vision AI (or Move.ai)** | Custom video-to-mocap or suit capture for bespoke sci-fi actions missing from packs (pressing holographic wall intercoms, sliding into Wyvern V7 pilot seat, lifting Kharis water canisters). | Free tier / subscription | Direct MetaHuman FBX/USD export + UE5 IK Retarget cleanup | **SURGICAL GAP-FILLER** for bespoke sci-fi ship/city interactions (10–20 hero clips). |
| **Motorica** | Neural locomotion synthesis & style transfer (tired walk, swagger, cautious civilian gait). | Commercial API/plugin | Retargets to UE5 Manny/MetaHuman | **OPTIONAL PHASE 2+** polish for rich vs. seedy district gait variety. |
| **Mixamo / CMU Raw Mocap** | Huge free library, but inconsistent root bone placement, noisy foot contact, poor wrist/finger arcs, and frequent retarget pops on MetaHuman clavicles/pelvis. | Free | High manual cleanup cost | **DO NOT USE FOR CORE AAA** — only acceptable as temporary greybox prototyping if ever needed. |

### 2.2 UE 5.8 Technical Animation Stack

```mermaid
flowchart LR
    subgraph Offline["Offline Authoring (Once per Clip Batch)"]
        GASP["GASP 500+ Clips\n+ MoCap Online Packs"] --> IKR["UE 5.8 IK Rig &\nIK Retargeter (Batch)"]
        IKR --> MHSkel["MetaHuman Body Skeleton\n(Offline Retargeted Anims)"]
        MHSkel --> PSDB["PoseSearch Databases\n(Unarmed / Carry / Armed)"]
        MHSkel --> CAnim["ContextualAnimSceneAssets\n(Enter / Loop / Exit)"]
    end

    subgraph Runtime["Runtime Evaluation (Per Character, Planet-Up Local Frame)"]
        Move["Local Trajectory Generator\n(Planet-Up / Ship-Deck Frame)"] --> Chooser["Chooser Table\n(Gait / Stance / Mood / Carry)"]
        Chooser --> MM["Motion Matching Node\n(PoseSearch + Inertialization)"]
        SO["Smart Object Claim\n+ MotionWarping Target"] --> CPlay["Contextual Anim / Montage Slot\n(FullBody + UpperBody Layer)"]
        MM --> Blend["Layered Blend Per Bone\n(Upper-Body Gestures / Carry / Aim)"]
        CPlay --> Blend
        Blend --> CR["Control Rig Full-Body IK\n(Foot Lock, Stairs/Catwalks, Hand IK)"]
        CR --> BodyOut["MetaHuman BodyMesh Pose"]
        BodyOut --> FaceBP["MetaHuman Face AnimBP (<18m)\n(Blink, Gaze, Mood Curves, Lip Sync)"]
        BodyOut --> Crowd["LeaderPose Cloth + Hair Cards\n(Mid/Far LOD URO / MetaHumanCrowd)"]
    end
```

### 2.3 Key Engineering Decisions That Guarantee Zero Jank

1. **Offline Batch Retargeting onto Canonical MetaHuman Skeleton (Zero Runtime Retarget Cost):**
   - `Docs/CHARACTER_AND_METAHUMAN_PIPELINE.md` confirms all 26 SpaceGame MetaHumans share UE 5.8's standard MetaHuman body rig (`metahuman_base_skel` / proportional variants `m_med`, `f_med`, `m_tal`, `f_srt`).
   - Run **UE 5.8 IK Retargeter in batch mode offline** (scriptable via Unreal Python on our AWS UE 5.8 L4!) to bake every GASP + MoCap Online clip cleanly onto the canonical MetaHuman body skeleton with **IK Goal Foot Lock** enabled during retargeting.
   - Use **Translation Retargeting (`Skeleton` for pelvis-scaled proportions, `AnimationScaled` for pelvis, `Animation` for root)** so tall (`191 cm` `citadel_commander`) and short (`162 cm` `meridian_citizen_b`) MetaHumans share **one** Pose Search Database without knee-popping or ground penetration.
2. **Motion Matching (`PoseSearch`) + Chooser Tables + Inertialization:**
   - Replace `USpaceAnimInstance`'s manual 8-way blend with an AnimGraph built on **`FPoseSearch` Motion Matching** driven by a **Chooser Table** selecting the active Pose Search Database from `(Stance, Gait, bCarryingCrate, bInjured, DistrictStyle)`.
   - Enable **`Inertialization`** (0.18–0.28 s) on all locomotion/montage/Smart-Object transitions so interrupted sits, sudden turns, or player bumps blend smoothly with zero snap.
   - Add **Trajectory Prediction in Local Tangent Space** (converting `ASpaceCharacter` / `ASpaceNpc` ground velocity and desired waypoint turn into character-local past/future 2D points) so Motion Matching works identically at Meridian's north pole, equator, and aboard an orbiting Wyvern V7.
3. **Control Rig Post-Process (`CR_SpaceMetaHuman_FBIK`):**
   - **Foot Locking & Terrain/Stair Adaptation:** Raycast along `-ActorUp` for `foot_l` and `foot_r`; adjust pelvis Z drop and knee pole vectors via Full-Body IK so feet plant squarely on Port Meridian's `mkvm_open_mezzanine_catwalk_6m` grates, `gw_` hillside stairs, and Mos Karran's `rooftop_stair` stone steps.
   - **Hand Contact IK:** Optional `LeftHandIK` / `RightHandIK` effector pins for elevator buttons, console keyboards, door intercom panels, steering yokes, and two-handed cargo crates — compensating automatically for `162–191 cm` MetaHuman height differences!
   - **Natural Head/Eye Look-At:** Replace `SpaceAnimInstance.cpp:273-300`'s stiff neck twist with damped spline distribution across `spine_04` (15%), `neck_01` (25%), `head` (35%), and MetaHuman eyes (25%) — only engaging when target is within a comfortable `±70°` cone.
4. **LOD-Tiered MetaHuman Faces & Crowd Performance:**
   - **Near (`0–18 m`, max ~12 active close NPCs):** `FaceComp` runs lightweight `ABP_SpaceMetaHuman_Face` (`CopyPoseFromMesh` + procedural eye blinks every 3–6 s + micro-saccades + gaze target + additive RigLogic mood poses `[Neutral, Cheerful, Defensive, Angry]` + dialogue amplitude jaw/lip driver).
   - **Mid (`18–45 m`):** `FaceComp` switches to `SetLeaderPoseComponent(BodyMesh)` (zero Face AnimBP ticks), Body uses `bEnableUpdateRateOptimizations = true` (tick every 2–3 frames), Hair uses cards (`SetUseCards(true)`, already wired in `SpaceMetaHuman.cpp:686`).
   - **Far / Dense Plazas (`> 45 m` or `> 30` simultaneous citizens in Port Meridian):** Graduate ambient strollers into **UE 5.8 `MetaHumanCrowd` + `MassEntity` + `AnimToTexture`** so plazas feel packed at locked 60 FPS while close interactive NPCs run full `ASpaceNpc` MetaHuman + Motion Matching.

### 2.4 Required UE 5.8 Plugins & Module Dependencies (When Implementing Phase 1)

| File | Additions Needed | Purpose |
| :--- | :--- | :--- |
| `SpaceGame.uproject` | `PoseSearch`, `Chooser`, `MotionTrajectory`, `MotionWarping`, `SmartObjects`, `ContextualAnimation`, `IKRig`, `ControlRig`, `GameplayTags`, `StateTree`, `GameplayStateTree` *(Phase 2+: `MassAI`, `MassCrowd`, `MetaHumanCrowd`)* | Core UE 5.8 AAA locomotion, retargeting, Smart Objects, Contextual Animation & StateTree runtime. |
| `Source/SpaceGame/SpaceGame.Build.cs` | `"PoseSearch"`, `"MotionWarping"`, `"SmartObjectsModule"`, `"ContextualAnimation"`, `"ControlRig"`, `"GameplayTags"`, `"StateTreeModule"` | C++ access to `UMotionWarpingComponent`, `USmartObjectSubsystem`, `UContextualAnimSceneAsset`, and `FGameplayTag`. |

---

## 3. Prop-Defined Smart Object Architecture (Define Once → Works Worldwide!)

### 3.1 The Core Architectural Principle: Zero-Actor HISM Virtualization

SpaceGame renders cities, streamed interiors, and outposts via **batched HISM (`UHierarchicalInstancedStaticMeshComponent`)** — Port Meridian alone places `52,020` exterior instances plus `200` Tier-2 streamed interiors (`~15,000+` interior props), and Mos Karran places `51,782` exterior instances plus `150` Tier-2 interiors. Spawning individual Blueprint Actors for every chair, booth, bench, crate, and console would destroy draw-call and actor-tick budgets.

Instead, we **define interaction slots ONCE per `part_id` / `StaticMesh`** in a single data-driven catalog (`Content/Animation/SmartObjects/prop_interaction_registry.json`, compiled into `USpacePropInteractionCatalog` / `USmartObjectDefinition` assets). Whenever **any** `ASpaceSite`, streamed Tier-2 city interior shell, outpost, or V7 ship places an instance of that mesh, our lightweight **`USpaceSmartObjectSubsystem`** registers its world-space slots automatically — with **ZERO extra Actors spawned**:

```mermaid
flowchart TD
    Reg["prop_interaction_registry.json\n(Define ONCE per part_id / StaticMesh:\nLocal Slots, Tags, ContextualAnim, Prop Anchor)"]

    subgraph WorldSources["Automatic Worldwide Registration (Zero Extra Actors)"]
        Ext["ASpaceSite::Build()\nMeridian 52k + Mos Karran 52k\n+ 65 Outposts HISM Instances"]
        Int["ASpaceSite::LoadCityInteriorManifest()\nStreamed Tier-2 Interiors\n(28m Load / 45m Unload Ring)"]
        Ship["ASpaceShip::Build()\n8 V7 Ships: stations[], bunks[],\ndoors[], elevators[], mess seats"]
    end

    Reg --> Ext & Int & Ship
    Ext & Int & Ship --> Sub["USpaceSmartObjectSubsystem\n(16m Spatial Hash Grid of FSpaceInteractionSlot\n~96 bytes/slot, Claim/Release Mutex)"]

    Sub -->|"Query(Location, Radius, GameplayTag)"| AI["NPC StateTree / SpaceNpcLife\n& Player Interact Prompt"]
    AI -->|"1. Claim Slot\n2. Path via ASpaceSite::Route()"| Warp["UMotionWarpingComponent\n(Planet-Up 3D Slot Entry Transform)"]
    Warp -->|"3. Play ContextualAnim"| Anim["UContextualAnimSceneAsset\nEnter → Loop + Sub-Actions → Exit\n+ Hand IK + Held Prop + Face Mood"]
    Anim -->|"4. Release Slot on Exit/Interrupt"| Sub
```

### 3.2 Canonical Prop Interaction Spec Schema (`FSpacePropInteractionSpec`)

Each `part_id` entry defines one or more named **Slots** in mesh-local coordinates (metres, matching SpaceGame JSON/GLB conventions, converted to cm on load):

```json
{
  "part_id": "mkf_padded_booth_table_4m",
  "ue_static_mesh": "/Game/Art/Modular/micro_kit_frontier/SM_mkf_padded_booth_table_4m",
  "category": "seating_dining",
  "slots": [
    {
      "slot_name": "booth_seat_nw",
      "activity_tags": ["Interact.Sit.Booth", "Interact.Eat", "Interact.Drink", "Interact.TalkSeated"],
      "entry_local_m": [-0.95, -0.78, 0.0],
      "entry_yaw_deg": 0.0,
      "seat_local_m": [-0.55, -0.78, 0.46],
      "seat_yaw_deg": 90.0,
      "contextual_anim": "/Game/Animation/Contextual/CA_Sit_Booth_SlideIn",
      "sub_loops": ["Loop_Sit_Idle", "Loop_Sit_EatBowl", "Loop_Sit_DrinkMug", "Loop_Sit_TalkGesture"],
      "hand_ik_targets_local_m": {
        "table_surface": [-0.55, -0.25, 0.76]
      },
      "held_prop_socket_pool": ["prop_noodle_bowl", "prop_tin_mug", "prop_datapad"],
      "seat_height_m": 0.46,
      "allow_player": true,
      "allow_npc": true
    }
  ]
}
```

Key architectural guarantees built right into `FSpacePropInteractionSpec`:
1. **Separate `entry_local_m` and `seat_local_m`:** NPCs path via `ASpaceSite::Route()` (or ship `walk_graph`) to `entry_local_m` just *outside* the furniture collision bounds; `MotionWarping` then drives the smooth root-motion Enter animation (sliding into a diner booth, hopping onto a tall bar stool, turning to sit on a bench) directly to `seat_local_m` with capsule collision momentarily ignoring the target prop to eliminate jitter/snagging!
2. **Paired Sub-Actions & Handheld Props:** While seated or standing at a slot, the character can cycle contextual sub-loops (sipping a drink, eating with utensils, typing on a console, gesturing in conversation with the person in the opposite `booth_seat_sw` slot!) without re-running Enter/Exit.
3. **Linked Conversational Partner Slots:** Multi-seat props (`mkf_padded_booth_table_4m`, `arch_cafe_bistro_table`, `arch_kharis_low_table_cushions`, `mkf_civic_planter_bench_4m`) tag opposite/adjacent slots as `partner_slots`, allowing two NPCs (or NPC + Player) to claim paired seats and run synchronized seated conversations with accurate eye-contact!
4. **Automatic Streaming Lifecycle (`28 m load / 45 m unload`):** When `ASpaceSite::TickCityInteriorStreaming()` spawns a Tier-2 building shell's interior props, it calls `SmartObjectSubsystem->RegisterShellSlots(ShellId, Props)`; when the player leaves past `45 m`, it unregisters that shell's slots cleanly in O(N_shell_props).
5. **Dual Player + NPC Usability:** Every slot with `"allow_player": true` automatically exposes an `[E] Sit` / `[E] Use Terminal` / `[E] Call Lift` / `[E] Pick Up Crate` interaction prompt to `ASpaceCharacter` using the **exact same** `MotionWarping + ContextualAnimation` pipeline!

### 3.3 First-Wave Worldwide Prop Mapping (Actual SpaceGame `part_id`s)

Defining just **~22 prop specs** unlocks **>12,000 live interactive slots** immediately across Port Meridian, Mos Karran, all 65 outposts, and all 8 V7 ships:

| Interaction Family | Actual SpaceGame `part_id` / Source | Live Instances (Cities + Interiors) | Slots / Instance | Primary Contextual Anim (`CA_*`) |
| :--- | :--- | :---: | :---: | :--- |
| **Office / Desk Chairs** | `mk_int_ergo_chair`, `mkl_personal_workstation_desk`, `arch_exec_desk_walnut`, `arch_cluttered_desk_gritty` | `2,608` | `1` | `CA_Sit_OfficeChair` + `Loop_Console_Type` |
| **Kharis Floor Cushions** | `arch_kharis_low_table_cushions` | `1,368` | `3–4` | `CA_Sit_FloorCushion` + `Loop_DrinkTea` / `Talk` |
| **Plaza & Station Benches** | `mkf_civic_planter_bench_4m`, `mkl_atrium_planter_bench_4m`, `mkst_terraced_amphitheater_bench_6m`, `mktr_platform_bench_and_shelter_6m` | `1,331` | `2–4` | `CA_Sit_Bench` + `Loop_Sit_Idle` / `Datapad` |
| **Diner & Cantina Booths** | `mkf_padded_booth_table_4m`, `arch_cafe_bistro_table`, `arch_dining_table_set`, `fs_int_booth_alcove_4m` | `2,044` | `2–4` | `CA_Sit_Booth_SlideIn` + `Eat` / `Drink` / `Talk` |
| **Bar Stools & Counters** | `mku_noodle_bar_counter_4m`, `fs_int_bar_counter_4m`, `mkhs_upscale_cocktail_bar_4m` | `216` | `1` barkeep + `3` stools | `CA_Sit_BarStool_High` + `CA_Bar_TendCounter` |
| **Lounge Sofas & Armchairs** | `mkhs_designer_accent_armchair_1m`, `mkl_lounge_sofa_curved`, `mkhs_curved_velvet_lounge_sofa_4m` | `798` | `1–3` | `CA_Sit_LoungeLow` + `Loop_Relax_Drink` |
| **Workbenches & Consoles** | `fs_int_workbench_tech_4m`, `mkf_tool_workbench_4m`, `mk_int_tactical_console`, `arch_wall_terminal_screen`, `mkh_armor_workbench_station` | `1,733` | `1–2` | `CA_Stand_ConsoleOperate` / `CA_Workbench_Repair` |
| **Kiosks, Stalls & Vending** | `mkst_neighborhood_holo_map_kiosk_3m`, `mkst_public_comm_booth_pod_3m`, `mkl_holo_directory_kiosk`, `fs_market_stall_4m`, `mku_grimy_vending_kiosk_2m`, `mkf_street_kiosk_counter_4m`, `mktr_ticket_holo_kiosk_2m`, `mku_blackmarket_stall_canopy_4m` | `2,477` | `1–2` | `CA_Stand_KioskTouch` / `CA_Vendor_HawkWares` |
| **Door Intercoms & Lifts** | `mkvm_armored_service_door_intercom_3m`, `mktr_panoramic_turbolift_car_4m`, `ASpaceSite::ElevatorRuntimes`, V7 ship `doors[]` & `elevators[]` | `358+` | `1–2` | `CA_Press_WallButton_R` (with RightHand IK!) |
| **Carryable Cargo Crates** | `mku_metal_milk_crate_stack_1m`, `fs_crate_cluster_a`, `mkvm_alley_crate_barrel_alcove_3m`, `mkh_ammo_magazine_crate_bank` | `2,016` | `1` pickup / drop | `CA_Crate_Pickup` → `CarryWalk` → `CA_Crate_Drop` |
| **Transit Vehicles** | `mktr_street_tram_articulated_car_12m`, `mktr_maglev_passenger_coach_14m`, `mktr_maglev_lead_cab_car_14m` | `43` | `4–8` | `CA_Sit_TransitBench` / `CA_Stand_HandrailHold` |
| **Beds & Ship Bunks** | `mkf_crew_bunk_pod_4m`, `arch_bunk_metal_tenement`, `arch_bed_double`, V7 ship `bunks[]` | `300+` | `1` | `CA_Bunk_LieDown_Sleep` (replaces `-90°` tilt!) |
| **V7 Ship Crew Stations** | `Content/Ships/V7/*_report.json` `stations[]` (`pilot`, `copilot`, `engineer`, `gunner`) across all 8 ships | `~24` | `1` | `CA_Sit_PilotHelm` / `CA_Sit_EngineeringStation` |

### 3.4 Memory & CPU Budget at Megacity Scale
- **Slot Memory:** `FSpaceInteractionSlot` (`FTransform` + `FGameplayTagContainer` + `int32 OwnerSite/ShellId` + `TWeakObjectPtr<AActor> ClaimedBy`) ≈ `96–128 bytes`. Registering `15,000` worldwide slots consumes **`< 2 MB` RAM**.
- **Spatial Query Cost:** Uniform 16 m 2D/3D spatial hash bucket lookup takes **`< 0.02 ms`** per NPC decision (only queried when an NPC finishes an errand every `15–60 s`, never per-frame!).

---

## 4. Phased Vertical-Slice Roadmap (AAA Quality First → Scale Out)

We deliberately avoid importing 2,000 noisy animations on day one. Instead, we prove **unmistakable AAA fidelity** on a tightly curated Vertical Slice 1 first, lock it with automated visual/telemetry gates, and then expand systematically.

### Vertical Slice 1 — Civilian Core (AAA Quality Bar)
**Goal:** Replace `USpaceAnimInstance` across the player and civilian NPCs with MetaHuman + Motion Matching + our core Prop-Defined Smart Objects so a 60-second walk through Port Meridian, Mos Karran, and a Wyvern V7 looks like a shipped AAA sci-fi RPG.

**Core Animation Set (~40 Curated Interaction Clips + GASP 500-Clip Locomotion Base):**
1. **Motion-Matched Unarmed Locomotion (GASP Base, Offline Retargeted to MetaHuman):**
   - Relaxed idle with subtle weight shifts & breathing.
   - Walk (`1.2–1.6 m/s`), Brisk Walk (`1.8 m/s`), Jog (`3.2–4.2 m/s`), Sprint (`5.5–6.5 m/s`).
   - Clean starts, planted stops, 45°/90°/180° pivots, turn-in-place (`±90°`, `±180°`).
   - Stair ascend/descend + Control Rig Full-Body Foot-Lock IK (tested on Meridian steel catwalks, civic stairs, and Mos Karran rooftop stone stairs).
2. **Sitting & Standing Transitions (5 Distinct Seat Archetypes via Smart Objects + `MotionWarping`):**
   - **Bar Stool (High):** Approach → hop/slide up onto footrest → seated bar idle/lean → dismount (`mku_noodle_bar_counter_4m`, `fs_int_bar_counter_4m`).
   - **Diner / Cantina Booth:** Approach → side-step slide into bench → seated booth idle → slide out (`mkf_padded_booth_table_4m`).
   - **Bench / Transit Seat:** Approach → 180° turn → sit → stand (`mkf_civic_planter_bench_4m`, `mktr_street_tram_articulated_car_12m`).
   - **Kharis Desert Cushion:** Approach → lower onto floor cushion → cross-legged idle → push up to stand (`arch_kharis_low_table_cushions`).
   - **Ship Pilot / Copilot / Engineering Chair:** Side entry → swivel/settle into seat → hands on yoke/console IK → stand up (Wyvern V7 `stations[]`).
3. **Eating, Drinking & Console/Panel Interactions (Layered Upper-Body + Hand IK):**
   - Seated & standing **Drink** (raise mug/glass, sip, lower onto table anchor) and **Eat** (noodle bowl / ration utensil cycle).
   - Standing & seated **Console / Kiosk / Workbench** (touch holographic screen, type, inspect readout, wrench/tool adjust — replacing `bBentToWork` haunch-crouch!).
   - **Elevator & Sliding Door Button Press:** Single-arm reach with **Control Rig Right-Hand IK** pinned directly to the button/intercom socket (`mkvm_armored_service_door_intercom_3m` & `ASpaceSite::ElevatorRuntimes` / V7 ship doors).
4. **Conversational Gestures + MetaHuman Facial Mood Layer (Standing & Seated):**
   - **4 distinct emotional mood profiles** combining upper-body gesture montages + MetaHuman RigLogic facial expression presets + eye contact + speech lip-envelope:
     - `Neutral` (relaxed open palms, casual nods, listening posture)
     - `Cheerful` (animated hand flourish, warm smile curve, laugh/head-tilt)
     - `Defensive` (crossed arms, weight shift back, furrowed brow, palms-up ward-off)
     - `Angry` (pointed finger, tense shoulders, forward lean, scowl/bared-teeth jaw curve)
5. **Carrying a Cargo Crate (Full Cycle):**
   - Approach crate slot → bend knees & grip handles (`CA_Crate_Pickup`, attach crate prop to `ik_hand_gun` / dual-hand carry anchor) → **Carry Locomotion Pose Search Database** (weighted upper-body hold + heavier stride!) → bend & place down (`CA_Crate_Drop`).

**Vertical Slice 1 Exit Gate (Visual & Automated Proof):**
- Zero `SitAstride()` calls left for sitting/crouching; `StraightenSpine()` disabled on MetaHumans.
- Live UE 5.8 Vulkan SM6 proof renders in Port Meridian (plaza bench + catwalk stair + diner booth + elevator button), Mos Karran (cantina floor cushions + spice stall + rooftop stair), and Wyvern V7 (pilot helm + engineering console) with **zero foot-sliding, zero chair clipping, and live expressive faces**.

---

### Vertical Slice 2 — Civilian Daily Schedules & Living Cities
**Goal:** Wire `SpaceNpcLife.cpp`'s circadian clock (`HourNow`, `0..24 h`) to **UE 5.8 StateTrees + `USpaceSmartObjectSubsystem`** so Port Meridian V11 (`3,365` single-component walks + `200` Tier-2 shells) and Mos Karran V4 (`205` single-component walks + `150` Tier-2 shells) breathe like real cities.

- **Circadian Daily Routines (Role-Driven StateTrees):**
  - *Morning (`06:30–09:00`):* Emerge from streamed apartment/tenement doorways → grab quick coffee/noodle bowl at street kiosk → commute along promenades, skybridges, catwalks, or tram boarding shelters.
  - *Work Shift (`09:00–17:30`):* Claim role-matched Smart Object slots (`worker`/`cargo_loader` haul crates between dock stacks; `mechanic`/`engineer` work consoles & inspect landed ships; `trader`/`water_merchant` tend stalls; `senate_aide`/`merchant` use office desks & holo directories).
  - *Lunch & Evening Social (`12:00–13:30` & `18:00–22:30`):* Claim paired booth/bar-stool/cushion slots in cantinas, noodle bars, and plaza benches; run multi-NPC seated/standing conversations using the 4 emotional moods driven by faction/reputation state (`SpacePolitics`).
  - *Night (`22:30–06:30`):* Walk home to streamed apartments or ship bunks (`CA_Bunk_LieDown_Sleep`), while night-shift `guard`/`gate_guard`/`smuggler_lookout` patrol rings & `bartender` keeps late cantina hours.
- **Crowd Density Scaling (`MetaHumanCrowd` Hybrid):**
  - Keep `25–35` closest interactive citizens as full `ASpaceNpc` MetaHumans running Motion Matching + Smart Objects + Face AnimBP (`< 18 m`).
  - Populate mid/far Port Meridian grand boulevards and Mos Karran bazaar squares with **UE 5.8 `MetaHumanCrowd` (`MassEntity` + `MassSmartObjects` + `AnimToTexture`)** so crowded plazas stay locked at 60 FPS.

---

### Vertical Slice 3 — Combat, Armed Locomotion & Tactical Cover
**Goal:** Upgrade `ESpaceStance::Pistol` and `ESpaceStance::Rifle` (`SpaceCharacter.cpp`, `SpaceNpcMind.cpp`, `SpaceAboard.cpp`) to AAA tactical combat quality on MetaHumans.

- **Armed Pose Search Databases (Motion Matching):**
  - **Rifle-Lowered Patrol (`LowReady`):** Relaxed two-handed patrol walk/idle for `guard`, `gate_guard`, `officer`, `marine_trooper` (natural armed presence without constantly aiming at civilians!).
  - **Aimed / Combat Ready (`ADS` / `HipFire`):** Crisp 8-way strafing walk & jog, tactical sprint, weapon-raise/lower transitions, aiming pitch/yaw **Aim Offset** layered cleanly over Motion Matching without spine-straightening hacks.
  - **Pistol Stance:** One-handed/two-handed low-ready, ADS strafe, quick draw/holster (`smuggler_lookout`, `pilot`, civilian self-defense).
- **Firing, Reload, Cover & Hit Reactions:**
  - Upper-body additive recoil & magazine-reload montages (`UpperBody` slot) playable while moving or behind cover.
  - Low/high cover entry, blind-fire/peek-out lean, and crouched tactical locomotion (real mocap crouch database replacing `SitAstride` haunch-crouch!).
  - Directional additive hit-flinch montages + **UE 5.8 Physics Control** partial physical stagger + real directional death montages blending into ragdoll (replacing `TickDead`'s `-90°` rigid fall!) + downed-crew medic revive contextual animation (`SpaceAboard.cpp`).
- **Hand-to-Hand / Close Quarters:**
  - Unarmed guard shove, grapple break, punch/block combo, and rifle-butt bash using synchronized multi-character `PoseSearch` Interaction / `ContextualAnimation` pairs.

---

## 5. Exact C++ Replacement Path (File-by-File Migration Plan)

Designed to preserve **100% of existing round-planet gravity, speeder bike riding (`SpaceBike.cpp`), ship boarding (`SpaceAboard.cpp`), and all 22 live C++ automation tests** during migration:

| File | Current Role | Concrete Migration Action |
| :--- | :--- | :--- |
| `Source/SpaceGame/Public/SpaceAnimInstance.h` & `.cpp` | Hardcoded `FAnimInstanceProxy` blending `/Game/Characters/Mannequins/Anims/MF_*` + `StraightenSpine()` + `SitAstride()`. | Keep `USpaceAnimInstance` as the **C++ base class** for `ABP_SpaceMetaHuman_Body` (flip `NotBlueprintable` → `Blueprintable`, expose `UPROPERTY(BlueprintReadOnly)` trajectory, velocity, `ESpaceStance`, `ESpaceFacialMood`, `bCarryingCrate`, `ActiveContextualSlot`, `HandIKTargets`). Retire the custom `FSpaceAnimProxy` manual clip mixer once `ABP_SpaceMetaHuman_Body` (Motion Matching + Chooser + Control Rig) is verified; keep `SitAstride` **only** as fallback for `SpaceBike` until a real speeder-bike ride pose asset replaces it. |
| `Source/SpaceGame/Private/SpaceMetaHuman.cpp` | Attaches `FaceComp` via `SetLeaderPoseComponent(BodyMesh)` (`line 647`). | Add `ABP_SpaceMetaHuman_Face` assignment to `FaceComp` when character is in Near LOD (`< 18 m`), passing `Mood`, `LookAtTarget`, and `bSpeaking` from `ASpaceNpc`/`ASpaceCharacter`; dynamically downgrade `FaceComp` to `SetLeaderPoseComponent(BodyMesh)` past `18 m` for zero wasted face ticks. |
| **NEW:** `Source/SpaceGame/Public/SpacePropInteraction.h` & `Private/SpacePropInteraction.cpp` | *(Does not exist yet)* | Implement `FSpacePropInteractionSpec`, `USpacePropInteractionCatalog` (loader for `Content/Animation/SmartObjects/prop_interaction_registry.json`), and `USpaceSmartObjectSubsystem` (16 m spatial grid of virtualized `FSpaceInteractionSlot`s with `RegisterPropInstance`, `UnregisterShell`, `FindNearestFreeSlot`, `ClaimSlot`, `ReleaseSlot`). |
| `Source/SpaceGame/Private/SpaceSite.cpp` | `Build()` & `LoadCityInteriorManifest()` spawn HISM props; `ASpaceNpc::Tick/Present()` drives `Sitting`, `Lying`, `CrouchAboard` (`lines 3848-3977`). | 1. Auto-register matching HISM prop instances into `USpaceSmartObjectSubsystem` during `Build()` and interior shell stream-in/out (`TickCityInteriorStreaming`).<br>2. Add `UMotionWarpingComponent` to `ASpaceNpc` (and `ASpaceCharacter`).<br>3. Replace `Sitting`/`Lying`/`CrouchAboard` procedural bone hacks with `BeginContextualInteraction(SlotHandle)` / `EndContextualInteraction()`.<br>4. Add Mos Karran's 4 specialty roles (`gate_guard`, `scrapper`, `smuggler_lookout`, `water_merchant`) to `Parts[]` (`lines 177-216`). |
| `Source/SpaceGame/Private/SpaceNpcLife.cpp` | `EErrand` switch drives standing/browsing/chatting/crouching (`lines 730-838`). | Upgrade `Break`, `Post`, `Browse`, and `Chat` errands to query `USpaceSmartObjectSubsystem` for nearby free bench/booth/stool/console/crate slots (falling back cleanly to legacy `Spots[]` when no matching prop is nearby), and drive `ESpaceFacialMood` during `Chat` exchanges. |
| `Source/SpaceGame/Private/SpaceCharacter.cpp` | Assigns `USpaceAnimInstance::StaticClass()` (`line 219`). | Assign `ABP_SpaceMetaHuman_Body` (subclass of `USpaceAnimInstance`) + add `UMotionWarpingComponent` + route `[E]` player prompts on nearby `allow_player` Smart Object slots (sit in cantinas, benches, pilot seats, press lift buttons, carry crates). |
| `Tools/unreal/retarget_metahuman_anims.py` *(NEW Editor Python)* | *(Does not exist yet)* | Headless AWS UE 5.8 Python script to batch-retarget GASP + MoCap Online packs via `UIKRetargetBatchOperation` onto `metahuman_base_skel`, rebuild `PoseSearchDatabase` indices, and validate zero skeleton mismatches. |

---

## 6. Verification & Automated Quality Gates for the Animation Pipeline

Mirroring SpaceGame's existing 4-tier verification model (`Docs/LIVE_VERIFICATION_AND_TEST_MATRIX.md`), every vertical slice ships with hard automated gates:

1. **Offline CPU Registry & Clearance Gate (`Tools/tests/test_smart_object_prop_registry.py` — planned):**
   - Validates `Content/Animation/SmartObjects/prop_interaction_registry.json`: every `part_id` resolves to an imported UE 5.8 `.uasset`, every `entry_local_m` lies cleanly outside the prop's AABB (`>= 0.25 m` clearance so NPCs never path into chair legs), every `seat_local_m` lies inside plausible human seat height (`0.18–0.85 m`), and zero NaN/duplicate slot names exist.
   - Measures worldwide slot coverage across `meridian_v2.json`, `mos_karran_v2.json`, both V2 interior manifests, all `65` outposts, and all `8` V7 ships (`>= 10,000` live slots across `>= 20` prop families).
2. **Live AWS UE 5.8 C++ Automation Test (`SpaceGame.Animation.MetaHumanAndSmartObjects` — planned):**
   - Verifies `ABP_SpaceMetaHuman_Body` and `ABP_SpaceMetaHuman_Face` load cleanly, `PoseSearchDatabase` contains `> 0` indexed sequences on `metahuman_base_skel`, `USpaceSmartObjectSubsystem` registers slots for Port Meridian & Mos Karran with zero extra Actors, and claim/warp/release mutex invariants hold under concurrent NPC requests.
3. **Live AWS UE 5.8 Vulkan SM6 Visual Proof Showcase (`metahuman_anim_showcase` via `cloud_ue.py`):**
   - Dedicated 6-shot close-up & mid-shot contact sheet (validated through `compose_live_ue_sheets.py`):
     1. Port Meridian café booth: two MetaHumans seated in `mkf_padded_booth_table_4m` eating/drinking & gesturing (`Cheerful` vs `Neutral` face close-up).
     2. Port Meridian noodle bar & plaza: MetaHuman seated on bar stool + worker carrying cargo crate + citizen pressing elevator intercom with Right-Hand IK.
     3. Port Meridian steel catwalk & civic stairs: MetaHuman mid-stride demonstrating Control Rig Foot-Lock IK (zero floating or penetrating boots).
     4. Mos Karran cantina: MetaHumans seated on `arch_kharis_low_table_cushions` + vendor at `fs_market_stall_4m`.
     5. Wyvern V7 bridge & engineering: pilot seated cleanly in helm chair with hands on yoke + engineer operating wall console + crew sleeping properly in bunk.
     6. Facial mood 4-up portrait strip (`Neutral`, `Cheerful`, `Defensive`, `Angry`) verifying RigLogic expressions and gaze tracking.

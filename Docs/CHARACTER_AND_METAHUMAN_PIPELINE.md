# SpaceGame Character, MetaHuman & Hard-Sci-Fi Wardrobe Pipeline (UE 5.8)

This document defines SpaceGame's production character architecture combining **Unreal Engine 5.8 MetaHuman Character + MetaHuman Crowd** (for realistic, diverse human faces, skin, hair, and animation compatibility) with our custom **Hard-Sci-Fi Modular Character Wardrobe, Armor & Helmet Kit** (replacing modern T-shirts/hoodies with authentic Star Citizen / Mass Effect / *Andor*-grade space-opera outfits).

---

## 1. Verified UE 5.8.4 Linux MetaHuman Capabilities (AWS GPU Audit)

Probed directly on our AWS NVIDIA L4 workstation (`/home/ubuntu/UnrealEngine`, **UE 5.8.4**, Changelist `58902052`, `++UE5+Release-5.8`):

### Bundled MetaHuman Engine Plugins
| Plugin | Path | Maturity | Role in SpaceGame |
| --- | --- | --- | --- |
| **`MetaHumanCharacter`** | `Engine/Plugins/MetaHuman/MetaHumanCharacter` | Beta (`Enabled` in `SpaceGame.uproject`) | Authoring, sculpting, body constraints, cloud DNA rigging, cloud skin texture synthesis, and `OPTIMIZED / MEDIUM` character assembly (`UMetaHumanCharacterEditorSubsystem`). |
| **`MetaHumanCrowd`** | `Engine/Plugins/MetaHuman/MetaHumanCrowd` | Experimental | Mass-driven dense city & starport crowds (`BP_CrowdPipeline`, `BP_CrowdGroomPipeline`, `BP_CrowdActor`, `SKEL_MetaHumanCrowd_Template`, instanced skin & hair-card/helmet materials, `MassAI` + `MassCrowd` + `Mover` + `SmartObjects`). |
| **`MetaHumanSDK`** | `Engine/Plugins/MetaHuman/MetaHumanSDK` | Runtime/Editor | Core DNA/RigLogic runtime integration and asset verification. |
| **`MetaHumanGenerator`** | `Engine/Plugins/Experimental/Toolsets/MetaHumanGenerator` | Experimental | Simplified body-constraint helpers (`Masculine/Feminine`, `Fat`, `Muscularity`, `Height`) and `UMetaHumanGeneratorSubsystemWrapper::ResetNeckToBody`. |
| **`MetaHumanAnimator` / `LiveLink` / `CoreML`** | `Engine/Plugins/MetaHuman/*` | Production/Beta | Optional dialogue facial performance capture and RigLogic animation tooling. |

### Bundled Optional Core Data (Verified Present on UE 5.8.4 Linux!)
`/home/ubuntu/UnrealEngine/Engine/Plugins/MetaHuman/MetaHumanCharacter/Content/Optional/` is **already installed** on our UE 5.8.4 Linux build:
- **Grooms (`1,387` files):**
  - `Hair`: **76** bindings (`/MetaHumanCharacter/Optional/Grooms/Bindings/Hair`)
  - `Eyebrows`: **36** bindings
  - `Beards`: **32** bindings
  - `Mustaches`: **32** bindings
  - `Eyelashes`: **12** bindings
  - `Peachfuzz`: **2** bindings
- **Presets (`29` files):** Diverse starting identities (`Asha`, `Walter`, `Bruce`, `Tuya`, `Lani`, `Vivian`, `Aera`, `Sook-ja`, `Etta`, `Mikel`, `Victor`, `Jelena`, `Kelvin`, `Sunita`, `Grace`, `Mateo`, `Jorge`, `Lorenzo`, `Bo`, `Dominic`, `Aoi`, `Zuri`, `Cameron`, `Isaiah`, `Orlando`, `Omari`, `Trey`, `Celeste`, `Ada`).
- **Body / BodyTextures / Animation / TextureSynthesis:** `18` body assets, `70` body texture assets, `63` animation assets, `3` texture synthesis assets.
- **Clothing (`227` files):** Contains **only** `DefaultGarment` (`Crewneckt` / basic modern T-shirt/shorts) — **zero sci-fi outfits**. This confirms why `Tools/unreal/build_metahumans.py` skips `DefaultGarment` by default and pairs every MetaHuman with our custom Hard-Sci-Fi Wardrobe Kit instead.

---

## 2. Exact Minimal User Action to Enable Cloud Auto-Rigging & Skin Textures

Two operations inside `UMetaHumanCharacterEditorSubsystem` call Epic's cloud MetaHuman services (`UMetaHumanCloudServicesSettings`):
1. `request_auto_rigging(character, params)` — generates the joints-only RigLogic facial DNA rig.
2. `request_texture_sources(character, params)` — synthesizes high-resolution facial & body skin textures.

Both require an authenticated **Epic Games / EOS** session cached by Unreal Editor.

### One-Time Minimal User Step
1. Open `SpaceGame.uproject` **once** in Unreal Editor 5.8 (interactive GUI on your Mac or workstation).
   - *(Mac Epic Launcher note: if Optional Core Data grooms are not yet installed on your local Mac UE 5.8 build, open **Epic Games Launcher → Unreal Engine 5.8 → Options** and check **MetaHuman Creator Core Data**, or install it from Fab. On the AWS UE 5.8.4 Linux build it is already bundled.)*
2. Open any `MetaHumanCharacter` asset under `/Game/Characters/MetaHumans/` (or click **Window → MetaHuman**) and click **Sign In with Epic Games** when prompted. Close the editor once signed in.
3. Verify cloud access with a single-character headless probe:
   ```bash
   python3 Tools/ue.py metahumans probe
   ```
4. Build all 26 SpaceGame cast roles headlessly and generate `Content/MetaHumans/cast.json`:
   ```bash
   python3 Tools/ue.py metahumans
   ```

Optional flags accepted by `Tools/unreal/build_metahumans.py` (when invoked via `UnrealEditor-Cmd`):
- `-MetaHumanProbe` — test cloud rigging on `pilot` only.
- `-MetaHumanRebuild` — force rebuild of already-assembled roles.
- `-MetaHumanRoles=pilot,guard,senate_aide` — build only selected cast roles.
- `-MetaHumanManifestOnly` — refresh `Content/MetaHumans/cast.json` without rebuilding.
- `-MetaHumanKeepDefaultClothing` — also attach Epic's modern `DefaultGarment` (omitted by default).

---

## 3. SpaceGame 26-Role Diverse Cast (`Tools/unreal/build_metahumans.py`)

All **12 original C++ role keys** (`pilot`, `dock_master`, `mechanic`, `trader`, `bartender`, `traveller`, `guard`, `officer`, `engineer`, `merchant`, `colonist`, `raider`) are preserved 100% intact for `SpaceMetaHuman.cpp`, expanded to **26 culturally, physically, and age-diverse roles** spanning every orbital, starport, frontier, industrial, military, and Port Meridian civic location:

| Category | Role Key | Height | Age Group | Crowd Tier | Wardrobe Archetype | Faction Theme | Helmet Mode |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Flight & Starport** | `pilot` *(orig)* | 176 cm | Young Adult | Hero | `concord_flightsuit_pilot` | `concord_aerospace` | Optional |
| **Flight & Starport** | `dock_master` *(orig)* | 182 cm | Veteran | Named NPC | `dockworker_vest_rig` | `starport_authority` | None |
| **Flight & Starport** | `flight_controller` | 167 cm | Mid-Career | Named NPC | `concord_flightsuit_pilot` | `concord_aerospace` | None |
| **Flight & Starport** | `cargo_loader` | 186 cm | Mid-Career | Crowd | `dockworker_vest_rig` | `starport_authority` | None |
| **Flight & Starport** | `shuttle_captain` | 178 cm | Elder | Named NPC | `concord_flightsuit_pilot` | `concord_aerospace` | Optional |
| **Military & Security** | `guard` *(orig)* | 188 cm | Mid-Career | Crowd | `arden_marine_armor` | `arden_defense` | Equipped |
| **Military & Security** | `officer` *(orig)* | 179 cm | Mid-Career | Named NPC | `arden_marine_armor` | `arden_defense` | Optional |
| **Military & Security** | `marine_trooper` | 183 cm | Young Adult | Crowd | `arden_marine_armor` | `arden_defense` | Equipped |
| **Military & Security** | `citadel_commander` | 191 cm | Elder | Hero | `arden_marine_armor` | `arden_defense` | None |
| **Military & Security** | `recon_scout` | 169 cm | Young Adult | Named NPC | `concord_flightsuit_pilot` | `arden_defense` | Optional |
| **Industrial & Frontier** | `mechanic` *(orig)* | 170 cm | Young Adult | Named NPC | `dockworker_vest_rig` | `industrial_guild` | None |
| **Industrial & Frontier** | `engineer` *(orig)* | 174 cm | Mid-Career | Named NPC | `industrial_rig_jumpsuit` | `industrial_guild` | None |
| **Industrial & Frontier** | `miner_foreman` | 180 cm | Veteran | Named NPC | `industrial_rig_jumpsuit` | `mining_consortium` | None |
| **Industrial & Frontier** | `refinery_tech` | 164 cm | Mid-Career | Crowd | `industrial_rig_jumpsuit` | `mining_consortium` | None |
| **Industrial & Frontier** | `colonist` *(orig)* | 171 cm | Mid-Career | Crowd | `frontier_spacer_jacket` | `frontier_colony` | None |
| **Industrial & Frontier** | `surveyor` | 172 cm | Young Adult | Crowd | `industrial_rig_jumpsuit` | `frontier_colony` | Optional |
| **Civic, Trade & City** | `trader` *(orig)* | 173 cm | Mid-Career | Named NPC | `frontier_spacer_jacket` | `free_merchants` | None |
| **Civic, Trade & City** | `merchant` *(orig)* | 168 cm | Elder | Named NPC | `concord_civic_coat` | `meridian_civic` | None |
| **Civic, Trade & City** | `senate_aide` | 175 cm | Young Adult | Named NPC | `concord_civic_coat` | `meridian_civic` | None |
| **Civic, Trade & City** | `medbay_medic` | 165 cm | Mid-Career | Named NPC | `concord_flightsuit_pilot` | `concord_medical` | None |
| **Civic, Trade & City** | `meridian_citizen_a` | 177 cm | Mid-Career | Crowd | `concord_civic_coat` | `meridian_civic` | None |
| **Civic, Trade & City** | `meridian_citizen_b` | 162 cm | Young Adult | Crowd | `concord_civic_coat` | `meridian_civic` | None |
| **Civic, Trade & City** | `bartender` *(orig)* | 185 cm | Veteran | Named NPC | `frontier_spacer_jacket` | `cantina_independent` | None |
| **Civic, Trade & City** | `traveller` *(orig)* | 166 cm | Young Adult | Crowd | `frontier_spacer_jacket` | `free_merchants` | None |
| **Civic, Trade & City** | `raider` *(orig)* | 184 cm | Mid-Career | Crowd | `arden_marine_armor` | `frontier_outlaws` | Optional |
| **Civic, Trade & City** | `smuggler` | 179 cm | Mid-Career | Named NPC | `frontier_spacer_jacket` | `frontier_outlaws` | None |

### `Content/MetaHumans/cast.json` Schema (v2 — Backwards Compatible)
Each entry under `roles[name]` retains the exact fields read by `SpaceMetaHuman.cpp` (`built`, `blueprint`, `body`, `face`, `hair`, `garments`) and adds wardrobe/faction pairing metadata:
```json
{
  "role": "pilot",
  "category": "flight_starport",
  "seed": 101,
  "preset_hint": "Asha",
  "age_group": "young_adult",
  "crowd_tier": "hero",
  "height_cm": 176.0,
  "wardrobe_archetype": "concord_flightsuit_pilot",
  "wardrobe_glb": "SourceAssets/generated/characters/wardrobe_v1/outfit_concord_flightsuit_pilot.glb",
  "wardrobe_ue_mesh": "/Game/Characters/Wardrobe/SK_Outfit_ConcordFlightsuitPilot",
  "faction_theme": "concord_aerospace",
  "helmet_mode": "optional",
  "built": false,
  "blueprint": "",
  "body": "",
  "face": "",
  "hair": [],
  "garments": []
}
```

---

## 4. Hero 6-Set Hard-Sci-Fi Modular Wardrobe, Armor & Helmet Kit (`wardrobe_v1`)

Built in headless Blender 5.2.1 on our AWS NVIDIA L4 GPU (`Tools/blender/characters/scifi_character_wardrobe_kit.py` → `SourceAssets/generated/characters/wardrobe_v1/`):

- **Reference Anatomy & Pose:** Exact **176 cm UE5 MetaHuman / `SK_Mannequin` A-pose** (`Z = 0.000 m` boot soles to `Z = 1.760 m` crown, facing `-Y` in Blender / `+Y` in UE, `+X` character left). Built directly over the Blender Studio CC0 realistic human anatomy fitted to `Intermediate/mannequin/SKM_Manny_Simple.fbx` so every collar, sleeve, shoulder pauldron, torso carapace, belt, hip holster, knee guard, and boot aligns cleanly to UE5 MetaHuman bones.
- **Modular Sub-Objects per `.glb`:** `torso`, `arms`, `legs`, `boots`, `gear`, and (where applicable) `helmet` — allowing `SpaceMetaHuman` / MetaHuman Wardrobe Items to toggle helmets, swap faction tint Material Instances, hide head-level gear in first-person (`SetFirstPersonHeadHidden`), and drive clothing via `SetLeaderPoseComponent(BodyMesh)` on `SK_Mannequin`-compatible skeletons.
- **Real CC0 Scanned PBR Materials:** Powered by `SourceAssets/pbr_library/` (`canvas_tarp`, `brushed_titanium`, `painted_steel`, `dark_metal`, `rusty_grate`) + `SourceAssets/generated/ship_textures/ship_fabric_*` layered with cloth twill sheen, waxed leather grain, brushed anodized metal edge-wear, cavity grime AO, dichroic helmet visor shaders, and emissive chest/wrist telemetry screens.

| Archetype | Standalone GLB | Modular Groups | Target Roles |
| --- | --- | --- | --- |
| **Concord Flightsuit Pilot** | `outfit_concord_flightsuit_pilot.glb` | `torso`, `arms`, `legs`, `boots`, `gear`, `helmet` | `pilot`, `flight_controller`, `shuttle_captain`, `recon_scout`, `medbay_medic` |
| **Arden Marine Armor** | `outfit_arden_marine_armor.glb` | `torso`, `arms`, `legs`, `boots`, `gear`, `helmet` | `guard`, `officer`, `marine_trooper`, `citadel_commander`, `raider` |
| **Industrial Rig Jumpsuit** | `outfit_industrial_rig_jumpsuit.glb` | `torso`, `arms`, `legs`, `boots`, `gear` | `engineer`, `miner_foreman`, `refinery_tech`, `surveyor` |
| **Concord Civic Coat** | `outfit_concord_civic_coat.glb` | `torso`, `arms`, `legs`, `boots`, `gear` | `merchant`, `senate_aide`, `meridian_citizen_a`, `meridian_citizen_b` |
| **Frontier Spacer Jacket** | `outfit_frontier_spacer_jacket.glb` | `torso`, `arms`, `legs`, `boots`, `gear` | `trader`, `colonist`, `bartender`, `traveller`, `smuggler` |
| **Dockworker Vest Rig** | `outfit_dockworker_vest_rig.glb` | `torso`, `arms`, `legs`, `boots`, `gear` | `dock_master`, `cargo_loader`, `mechanic` |

---

## 5. UE 5.8 MetaHuman Crowd Roadmap (Port Meridian & Starport Plazas)

For dense urban plazas in Port Meridian and Vaelen Cross starport concourses (>25 simultaneous visible NPCs), UE 5.8 ships `MetaHumanCrowd`:
1. Enable `MetaHumanCrowd` (plus its dependencies `MassAI`, `MassCrowd`, `Mover`, `SmartObjects`) in `SpaceGame.uproject` when wiring Mass crowd districts.
2. Wrap our 6 `wardrobe_v1` outfits as **MetaHuman Wardrobe Items** (`MetaHumanCrowdSkeletalClothingEditorPipeline` / `ChaosOutfitAsset` or skeletal meshes bound to `SKEL_MetaHumanCrowd_Template`) using instanced color tint parameters (`faction_theme`) so one shared outfit mesh dresses dozens of unique crowd silhouettes with minimal draw calls.
3. Keep `always_use_hair_cards = True` (already enforced in `build_metahumans.py`) and use `MI_skin_unified_baked_crowd_Instanced` + `MI_Hair_Cards_Instanced` for mid/far LOD crowds while preserving full `OPTIMIZED / MEDIUM` MetaHumans for hero/named NPCs and close dialogue encounters.

---

## 6. Rebuilding & Rendering the Wardrobe Kit on AWS NVIDIA L4

Never run Blender locally on macOS — always dispatch to our AWS NVIDIA L4 workstation via `Tools/cloud_gpu.py`:

```bash
# 1. Build all 6 standalone outfit GLBs + showcase assets + wardrobe_v1_manifest.json
python3 Tools/cloud_gpu.py blender Tools/blender/characters/scifi_character_wardrobe_kit.py \
  --sync-in SourceAssets/people/downloads/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend \
  --sync-in Intermediate/mannequin/SKM_Manny_Simple.fbx \
  --sync-in SourceAssets/generated/ship_textures \
  --sync-out SourceAssets/generated/characters/wardrobe_v1 \
  -- --out-dir SourceAssets/generated/characters/wardrobe_v1

# 2. Render all 4 1600x900 Cycles OptiX visual proof shots (lineup, hero close-ups, starport scale check)
python3 Tools/cloud_gpu.py blender Tools/blender/characters/preview_character_wardrobe.py \
  --sync-out SourceAssets/generated/characters/wardrobe_v1 \
  -- --wardrobe-dir SourceAssets/generated/characters/wardrobe_v1
```

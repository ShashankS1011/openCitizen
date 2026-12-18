# SpaceGame UE 5.8 Production Integration Guide

**Pipeline Target:** Unreal Engine 5.8 — **AWS NVIDIA L4 Vulkan/DX12 SM6 (Nanite + Lumen HWRT + VSM)** & **Local Apple Silicon Mac Metal SM5 Automatic Fallback**  
**Validated Library Scale:** **`5,128,088` unique triangles** (`268` flagship modular parts across `9` approved kits = `4,808,524` tris + approved hero ship `wyvern_v45` = `319,564` unique tris across 2 variants + 13 articulated sub-parts)  
**Companion Inventory:** [`Docs/ASSET_LIBRARY_STATUS.md`](ASSET_LIBRARY_STATUS.md)

---

## 1. End-to-End UE 5.8 Bridge Architecture

```text
SourceAssets/pbr_library/          ──► Tools/unreal/tiered_materials.py
  (15 CC0 PBR sets + 5 2K atlases)       └─► /Game/Materials/PBR/ (5 Master Shaders + 80+ MIs)
                                             • MaterialQualitySwitch (SM6 Epic vs Metal SM5 <=8 samplers)

SourceAssets/generated/            ──► Tools/assets/build_master_registry.py
  • loc_kit/micro_kit/ (50 parts)        └─► SourceAssets/generated/modular_master_registry.json
  • 8 Tier-2/3 Culture Kits (218 parts)  └─► Docs/ASSET_LIBRARY_STATUS.md
  • ship_v4/ (Wyvern V4.5 + Medivac)

modular_master_registry.json       ──► Tools/unreal/import_modular_kits.py
                                         ├─► /Game/Art/Modular/MicroKit/       (50 Tier-1 Nanite parts)
                                         ├─► /Game/Art/Modular/<culture>/      (218 Tier-2/3 Nanite + _c.glb)
                                         ├─► /Game/Art/Ships/wyvern_v45/       (2 variants + 13 moving parts)
                                         └─► Content/Data/ModularKits/*.json   (UE5 DataTable/PCG manifests)

modular_master_registry.json       ──► Tools/unreal/compose_ue_locations.py
+ *_scenes_manifest.json                 ├─► Spawns 400–500 m ASpaceModularSite / AActor per site
+ optional *_blueprint.json              ├─► 1 UHierarchicalInstancedStaticMeshComponent per unique mesh
                                         └─► Planet Climate × Wealth MI overrides (21 sites / 7 planets)
```

---

## 2. Step 1 — Offline Pre-Flight Validation (Runs Anywhere, No UE5 Required)

Before opening Unreal Editor or syncing to the AWS GPU workstation, run these three commands locally to validate every GLB binary header, paired `_c.glb` collision mesh, material slot mapping, zero-helicopter-`H` compliance, and all 21 Helion planet location assignments:

```bash
# 1. Regenerate SourceAssets/generated/modular_master_registry.json & Docs/ASSET_LIBRARY_STATUS.md
python3 Tools/assets/build_master_registry.py

# 2. Dry-run verify the entire 268-part modular library + Wyvern V4.5 import plan
python3 Tools/unreal/import_modular_kits.py --dry-run

# 3. Dry-run verify all 7 Helion planets, 21 flagship locations, StaticMesh paths & MIs
python3 Tools/unreal/compose_ue_locations.py --dry-run
```

**Expected Passing Gates:**
- `build_master_registry.py`: `Total Modular: 9 kits | 268 parts | Visual GLBs 268/268 | 4,808,524 tris`, `Tier-2/3 Collision 218/218 (100.0%)`, `Zero-H=True`, `AllGLBsValid=True`, `PBR+Atlases=True`.
- `import_modular_kits.py --dry-run`: `OK=True`, `Nanite=True (Fallback=15%)`, `3,040` material slot mappings verified across `M_SpaceGame_TieredMaster`, `MI_PBR_ForgedGunmetal`, `M_SpaceGame_Emissive`, `M_SpaceGame_Glass`, `M_SpaceGame_UI_Screen`, and `M_SpaceGame_DecalMaster`. Archived ships (`ironclad_hauler`, `vanguard_corvette`) are automatically excluded unless `--include-archived` or `--ships <id>` is passed.
- `compose_ue_locations.py --dry-run`: `OK=True | Planets=7/7 | Sites=21/21 passed`.

> **Tip:** Add `--write-manifests` to `import_modular_kits.py --dry-run` or `--export-blueprints` to `compose_ue_locations.py --dry-run` to generate the UE5 JSON DataTables (`Content/Data/ModularKits/*.json`) and compact placement blueprints (`Content/Data/Locations/*_blueprint.json`) offline.

---

## 3. Step 2A — AWS NVIDIA L4 Workstation (Vulkan SM6 — Full Nanite + Lumen HWRT)

Our primary full-fidelity UE 5.8 environment runs on AWS EC2 **`g6.4xlarge`** (`16 vCPU / 64 GB RAM / 1× NVIDIA L4 24 GB VRAM`, Ada Lovelace 3rd-gen RT cores, Vulkan 1.3 SM6 with `VK_KHR_shader_atomic_int64` & `VK_KHR_ray_query`).

### 3.1 Verify Workstation & Sync Latest Assets
```bash
# Check workstation health & Vulkan SM6 readiness
python3 Tools/cloud_gpu.py status

# Sync Tools/unreal/, Tools/assets/, SourceAssets/pbr_library/, and SourceAssets/generated/
python3 Tools/cloud_gpu.py sync
```

### 3.2 Recommended `Config/DefaultEngine.ini` Rendering Flags (Vulkan SM6)
Ensure your Linux Vulkan SM6 target profile uses:
```ini
[/Script/Engine.RendererSettings]
r.Nanite=1
r.Lumen.HardwareRayTracing=1
r.Shadow.Virtual.Enable=1
r.Shaders.RequireSM6=1
r.Vulkan.EnableDefrag=1
```

### 3.3 One-Command Headless UE 5.8 Pipeline (`UnrealEditor-Cmd`)
Run the entire 3-stage import & composition pipeline headlessly over offscreen Vulkan SM6 (no monitor required):

```bash
# Inside the AWS L4 workstation (adjust UE5_ROOT & PROJECT_ROOT as mounted under /mnt/ue5):
UE5_CMD="/mnt/ue5/Engine/Binaries/Linux/UnrealEditor-Cmd"
UPROJ="/home/ubuntu/work/SpaceGame.uproject"

# Stage 1: Import 15 CC0 PBR sets + 5 2K atlases & compile all 5 Master Shaders + 80+ MIs
"$UE5_CMD" "$UPROJ" -RenderOffScreen -vulkan -sm6 -unattended -nop4 -nosplash \
  -ExecutePythonScript="/home/ubuntu/work/Tools/unreal/tiered_materials.py"

# Stage 2: Import Tier-1 MicroKit + 8 Flagship Cultures + Wyvern V4.5 (Nanite + 15% Fallback)
"$UE5_CMD" "$UPROJ" -RenderOffScreen -vulkan -sm6 -unattended -nop4 -nosplash \
  -ExecCmds="py import sys; sys.path.insert(0, '/home/ubuntu/work/Tools/unreal'); import import_modular_kits; import_modular_kits.import_all()"

# Stage 3: Spawn any flagship 400–500 m location (e.g. Vesper New Highspire or all of Vesper)
"$UE5_CMD" "$UPROJ" -RenderOffScreen -vulkan -sm6 -unattended -nop4 -nosplash \
  -ExecCmds="py import sys; sys.path.insert(0, '/home/ubuntu/work/Tools/unreal'); import compose_ue_locations; compose_ue_locations.compose_site('vesper_new_highspire')"
```

> **Interactive Viewport Option (DX12 SM6):** If running the companion Windows Server `g6.4xlarge` + Amazon DCV workstation (`Tools/aws_workstation/UE5_GPU_PLAN.md`), swap `-vulkan` for `-d3d12` or run the exact same Python calls in the Unreal Editor Python Console (Section 5).

---

## 4. Step 2B — Local Apple Silicon Mac (Metal SM5 Automatic Fallback)

No separate assets, textures, or materials are needed when opening the same UE 5.8 project on a local Mac (M1/M2 Metal SM5 or M3+ Metal 3):

1. **Automatic `15%` Nanite Fallback Meshes:**
   - Every static mesh imported by `import_modular_kits.py` enables Nanite AND sets:
     - `fallback_target = unreal.NaniteFallbackTarget.PERCENT_TRIANGLES`
     - `fallback_percent_triangles = 0.15`
   - On non-Nanite GPUs / Metal SM5, UE 5.8 automatically renders the `15%` fallback geometry (`~720k` total unique library tris across all 268 parts instead of `4.81M`), keeping local Mac framerates responsive without breaking silhouette or collision.
2. **Automatic `MaterialQualitySwitch` (`<= 8` Samplers on Metal SM5):**
   - `M_SpaceGame_TieredMaster` (`Tools/unreal/tiered_materials.py`) includes a built-in `MaterialQualitySwitch`:
     - **High / Epic (AWS L4 Vulkan/DX12 SM6, M3+ Metal 3):** Full 6-map triplanar (`Col`, `Nor`, `Rough`, `AO`, `Metal`, `Disp`) + 3-layer Climate × Wealth + Nanite WPO displacement.
     - **Low / Medium (M1/M2 Mac Metal SM5):** Lightweight 3-map branch (`<= 8` texture samplers total — safely below Metal SM5's 16-sampler hardware ceiling).
   - **Quick Mac Viewport Tip:** In Unreal Editor on M1/M2 Mac, set **Settings → Material Quality Level → Medium** (or console `sg.MaterialQuality 1`) to activate the lightweight Metal branch immediately.
3. **Interactive Mac Editor Launch:**
   ```bash
   # Open Unreal Editor on Mac and run the Python Console one-liner from Section 5
   open SpaceGame.uproject
   ```

---

## 5. One-Command Unreal Editor 5.8 Python Console Cheatsheet

Open **Tools → Execute Python Script** or the **Output Log (Python)** inside Unreal Editor 5.8 and run:

```python
import sys
sys.path.insert(0, "Tools/unreal")  # or /home/ubuntu/work/Tools/unreal on AWS L4

# 1. Build all Tiered PBR Master Materials, UI Screens, Decals, Glass, Emissive & 80+ MIs
import tiered_materials
tiered_materials.build_all()

# 2. Import ALL approved assets in ONE command (MicroKit + 8 Cultures + Wyvern V4.5)
import import_modular_kits
import_modular_kits.import_all()

#    Or import specific kits only:
#    import_modular_kits.import_all(cultures=["micro_kit", "megacity_v3", "military_v3"])

# 3. Spawn a complete 400–500 m flagship location via HISM + Climate x Wealth overrides
import compose_ue_locations
compose_ue_locations.compose_site("vesper_new_highspire")     # Single flagship site
# compose_ue_locations.compose_planet("Kharis")               # All 4 flagship sites on Kharis
# compose_ue_locations.compose_all()                          # All 21 sites (offset 800 m apart)
```

**Incremental Re-Imports (`SourceStamp`):**
`import_modular_kits.py` hashes each `.glb` (+ paired `_c.glb`) and stores a `SourceStamp` asset metadata tag. Re-running `import_modular_kits.import_all()` automatically skips unchanged meshes in milliseconds. Pass `force=True` (or `--force`) to rebuild everything from scratch.

---

## 6. Helion 7-Planet Flagship Location Matrix (21 Canonical Sites)

| Planet | Biome | Site ID | Display Name | Flagship Kit(s) | Footprint | Planet Climate × Wealth MI Override |
| :--- | :--- | :--- | :--- | :--- | :---: | :--- |
| **Vesper** | Arctic | `vesper_new_highspire` | Vesper New Highspire | `megacity_v3` + `megacity_v2` | `500×500 m` | `MI_CivicTitanium_Arctic_Pristine` |
| **Vesper** | Arctic | `vesper_bastion_sherman` | Bastion Sherman | `military_v3` | `460×460 m` | `MI_BrutalistConcrete_Arctic_Pristine` |
| **Vesper** | Arctic | `vesper_timberline_outpost` | Timberline Bio-Outpost | `homestead_v2` | `400×400 m` | `MI_CivicTitanium_Arctic_Frontier` |
| **Vesper** | Arctic | `vesper_frostbite_canyon` | Frostbite Salvage Canyon | `shanty_v2` | `420×420 m` | `MI_ShantyMetal_Arctic_Derelict` |
| **Kharis** | Arid | `kharis_sunreach_metropolis` | Sunreach Canyon Metropolis | `megacity_v3` | `500×500 m` | `MI_CivicTitanium_Arid_Pristine` |
| **Kharis** | Arid | `kharis_mos_karran_bazaar` | Mos Karran Vertical Bazaar | `shanty_v2` | `420×420 m` | `MI_FrontierAdobe_Arid_Frontier` |
| **Kharis** | Arid | `kharis_desert_ore_refinery` | Desert Ore-Refinery | `refinery_v2` | `460×460 m` | `MI_IndustrialSteel_Arid_Frontier` |
| **Kharis** | Arid | `kharis_red_canyon_mine` | Red-Canyon Deep-Core Mine | `mine_v2` | `420×420 m` | `MI_IndustrialSteel_Arid_Frontier` |
| **Pelagos** | Ocean | `pelagos_tidewatch_arcology` | Tidewatch Offshore Hydro-Arcology | `homestead_v2` | `440×440 m` | `MI_CivicTitanium_Temperate_Pristine` |
| **Pelagos** | Ocean | `pelagos_trident_citadel` | Trident Storm Naval Citadel | `military_v3` | `460×460 m` | `MI_BrutalistConcrete_Temperate_Pristine` |
| **Arden** | Temperate | `arden_port_meridian` | Port Meridian Coastal Metropolis | `megacity_v3` | `500×500 m` | `MI_CivicTitanium_Temperate_Pristine` |
| **Arden** | Temperate | `arden_greenhollow_colony` | Greenhollow Frontier Bio-Colony | `homestead_v2` | `420×420 m` | `MI_CivicTitanium_Temperate_Frontier` |
| **Arden** | Temperate | `arden_meridian_crossing` | Meridian Crossing Starport Town | `micro_kit` (`starport_town`) | `440×440 m` | `MI_CivicTitanium_Temperate_Pristine` |
| **Cinder** | Volcanic | `cinder_volcanic_megarefinery` | Volcanic Mega-Refinery & Cargo Spaceport | `refinery_v2` | `480×480 m` | `MI_IndustrialSteel_Volcanic_Frontier` |
| **Cinder** | Volcanic | `cinder_deep_core_mine` | Deep-Core Plasma-Bore Mine | `mine_v2` | `440×440 m` | `MI_IndustrialSteel_Volcanic_Frontier` |
| **Cinder** | Volcanic | `cinder_crucible_fortress` | Crucible Obsidian Fortress | `military_v3` | `460×460 m` | `MI_BrutalistConcrete_Volcanic_Pristine` |
| **Hale** | Glacial Moon | `hale_arctic_cryo_refinery` | Arctic Cryo-Refinery & Fuel Depot | `refinery_v2` | `440×440 m` | `MI_IndustrialSteel_Arctic_Frontier` |
| **Hale** | Glacial Moon | `hale_glacial_ice_bore` | Glacial Ice-Core Deep-Bore | `mine_v2` | `420×420 m` | `MI_IndustrialSteel_Arctic_Frontier` |
| **Helion Orbit** | Orbital | `orbit_highport_concord` | Highport Concord | `orbital_v2` | `480×480 m` | `MI_CivicTitanium_Arctic_Pristine` |
| **Helion Orbit** | Orbital | `orbit_frontier_scrap_depot` | Frontier Scrap Depot | `orbital_v2` | `420×420 m` | `MI_ShantyMetal_Arctic_Derelict` |
| **Helion Orbit** | Orbital | `orbit_research_relay` | Research Relay | `orbital_v2` | `400×400 m` | `MI_CivicTitanium_Arctic_Pristine` |

### Custom Declarative Placement Blueprint JSON Spec (`Content/Data/Locations/<site_id>_blueprint.json`)
`compose_ue_locations.py` automatically loads any custom placement JSON matching this compact schema (converting meters to UE5 centimeters automatically):
```json
{
  "schema_version": "1.0.0",
  "site_id": "vesper_new_highspire",
  "display_name": "Vesper New Highspire",
  "planet": "Vesper",
  "climate": "Arctic",
  "wealth": "Pristine",
  "material_recipe": "CivicTitanium",
  "planet_material_override": "/Game/Materials/PBR/Instances/MI_CivicTitanium_Arctic_Pristine",
  "kits": ["megacity_v3", "megacity_v2"],
  "origin_cm": [0.0, 0.0, 0.0],
  "instances": [
    { "kit": "megacity_v3", "part": "mc3_facade_exoskeleton_16m", "pos_m": [0.0, 0.0, 0.0], "rot_deg": [0.0, 0.0, 0.0], "scale": [1.0, 1.0, 1.0] }
  ],
  "hero_ships": [
    { "ship_id": "wyvern_v45", "variant": "wyvern_standard", "static_mesh": "/Game/Art/Ships/wyvern_v45/SM_wyvern_standard.SM_wyvern_standard", "pos_m": [0.0, -120.0, 1.5], "rot_deg": [0.0, 0.0, 15.0] }
  ]
}
```

---

## 7. Material Slot & Collision Verification Checklist

- **Zero Blank Monitors:** All UI screen slots (`mk_ui_screen`, `rf2_ui_screens`, `sh2_ui_screens`, `hs2_ui_colony`, `mn2_ui_telemetry`, `mc_screen_*`, Wyvern `display_*`) map to `M_SpaceGame_UI_Screen` instances (`88` slots verified) backed by `ui_screens_atlas.png`.
- **Zero Diamond-Plate on Dark Metal Hulls:** Dark structural metal slots (`mk_gunmetal`, `rf2_gunmetal`, `mc3_armor_dark`, `sh2_forged_iron`, `orb_hull_dark`, etc. — `501` slots verified) route to `MI_PBR_ForgedGunmetal` (smooth brushed titanium alias), reserving diamond-plate strictly for `MI_PBR_RustyGrate`.
- **Zero Helicopter `H` Pads:** Every landing pad across all 9 approved kits is audited by `build_master_registry.py` (`0` violations) and mapped to sci-fi pad decals (`MI_Decal_SciFiPad01` / `MI_PBR_AsphaltPad`).
- **Walkable Interior & Doorway Collision:** All 218 Tier-2/3 parts pair `SM_<id>` with `SM_<id>_c` (`CTF_USE_COMPLEX_AS_SIMPLE` on interiors, portals, airlocks, hangars, and staircases), and `wyvern_v45` enables walkable complex-as-simple collision through its aft ramp, cabin, and cockpit.
- **Preserved Detail Slots on Planet Overrides:** When `compose_ue_locations.py` applies a planet's `MI_<Culture>_<Climate>_<Wealth>` override to an HISM component, it automatically skips UI screens, glass, emissives, signage decals, grates, and forged gunmetal slots so only the architectural shell takes on snow/dust/ash/moss.

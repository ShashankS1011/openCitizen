"""Jakku-Style Poor Desert Village, Scavenger Tarp-Outpost & Frontier Homestead Kit (`jakku_village_kit.py`).

Builds and exports **14 AAA Tier-3 modular & hero scavenger-village assets** (`jv_*` prefix,
`25k–140k` tris each, `0` translucent glass, flush `z_min == 0.0` ground contact, paired `_c.glb`
walkable collision meshes on all 9 buildings/tents/stalls/berms) into:
    `SourceAssets/generated/loc_kit/jakku_village_kit/`

Directly inspired by authentic Star Wars Jakku / Niima Outpost scavenger encampments, poor outer
Kharis desert medina districts, and weathered timber-and-canvas poor Arden frontier camps:
  - True multi-subdivision catenary sagging canvas/burlap canopies with alternating sun-bleached
    cream, khaki, terracotta, and dark-charcoal stitched patch panels, scalloped hems, rope piping,
    grommet rings, crooked lashed salvage poles poking above eaves, and staked guy-ropes.
  - Low arched hoop-frame shade tents open at the front and packed underneath with sculpted tied
    burlap cargo sacks, ribbed desert water drums, and salvaged machinery.
  - Pale dusty ribbed scrap-sorting troughs overflowing with rusted engine housings & conduit.
  - Enterable poor mudbrick/adobe huts and corrugated salvage shacks with open doorways, flush
    walkable floors, lashed canvas verandas, and clean `_c.glb` walkable colliders.
  - Two weathered waxed-olive canvas & rough-sawn timber frontier homestead variants for poor
    Arden wilderness villages and camps.

14 Canonical `jv_*` Assets:
  1.  jv_tarp_pavilion_market_8m       (Hero, walk-under + _c.glb)
  2.  jv_low_hoop_tent_storage_6m      (Hero, open-front + _c.glb)
  3.  jv_scrap_trough_bin_4m           (Medium salvage prop)
  4.  jv_tarp_canopy_cluster_12m       (Hero, walk-under triple-tarp bazaar + _c.glb)
  5.  jv_adobe_tarp_hut_enterable_8m   (Hero, enterable mudbrick + tarp hut + _c.glb)
  6.  jv_salvage_shelter_shack_6m      (Hero, enterable corrugated + tarp shack + _c.glb)
  7.  jv_water_drum_barrel_cluster_4m  (Medium ribbed desert water drum & jerrycan cluster)
  8.  jv_burlap_sack_cargo_pile_4m     (Medium tied burlap sacks, baskets & supply bales)
  9.  jv_moisture_still_rig_4m         (Medium scrap-pipe solar moisture condenser & catch tank)
  10. jv_salvage_sorting_bench_4m      (Medium work stall w/ vise, engine junk & awning + _c.glb)
  11. jv_pole_lantern_and_pennant_6m   (Medium crooked lashed pole, caged amber lantern & pennants)
  12. jv_sandbag_berm_fence_6m         (Medium stacked burlap sandbags + hull-plate berm + _c.glb)
  13. jv_arden_tarp_homestead_tent_8m  (Hero, Arden waxed-olive canvas & timber pavilion + _c.glb)
  14. jv_arden_timber_lean_to_shack_6m (Hero, Arden rough-sawn timber & tin lean-to cabin + _c.glb)

ALWAYS run live Blender exports on AWS GPU (Blender 5.2.1):
    python3 Tools/cloud_gpu.py blender Tools/blender/export_jakku_village_kit.py \\
      --sync-out SourceAssets/generated/loc_kit/jakku_village_kit \\
      --sync-out SourceAssets/generated/tier3_sheets -- \\
      --qa-json SourceAssets/generated/loc_kit/jakku_village_kit/jakku_village_qa.json \\
      --contact-sheet SourceAssets/generated/tier3_sheets/jakku_village_kit_sheet.jpg
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from typing import Any, Callable

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

JV_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "jakku_village_kit")

# ===========================================================================
# 1. Canonical 100% Opaque Material Slots (ZERO Glass, ZERO Unmapped UE MIs)
# ===========================================================================
# NOTE: No slot name contains "glass", "canopy", "viewport", "visor", "bottle_",
# or "water_basin" so UE 5.8 Nanite import maps 100% to opaque PBR/Emissive MIs.
JV_SLOTS: list[str] = [
    "jv_tarp_sunbleached_canvas",  # Sun-bleached pale cream/ivory stitched desert canvas -> MI_PBR_CanvasTarp
    "jv_tarp_sand_canvas",         # Faded dusty desert khaki/tan canvas -> MI_PBR_CanvasTarp
    "jv_tarp_charcoal_canvas",     # Dark weathered charcoal-taupe heavy shade canvas -> MI_PBR_CanvasTarp
    "jv_canvas_ochre",             # Sun-faded burnt terracotta/ochre canvas patch -> MI_PBR_CanvasTarp
    "jv_arden_olive_canvas",       # Weathered waxed-olive frontier homestead canvas -> MI_PBR_CanvasTarp
    "jv_burlap_cloth",             # Coarse woven dark-taupe burlap cargo sacks & sandbags -> MI_PBR_CanvasTarp
    "jv_hemp_braided_rope",        # Rough twisted hemp lashing cord & staked guy-ropes -> MI_PBR_CanvasTarp
    "jv_pennant_crimson",          # Tattered sun-faded crimson cloth wind-pennants -> MI_PBR_AccentRed
    "jv_adobe_mudbrick",           # Sun-baked rough desert mudbrick & cracked adobe plaster -> MI_PBR_WarmPlaster
    "jv_sandstone_base",           # Dusty battered desert sandstone foundations & stones -> MI_PBR_WarmSandstone
    "jv_desert_dirt_berm",         # Drifted desert sand & compacted earth skirts -> MI_PBR_DesertDirt
    "jv_corrugated_rust",          # Deeply rusted corrugated salvage hull plates -> MI_PBR_CorrugatedRust
    "jv_salvage_hull_light",       # Sun-scoured pale dusty grey-beige salvage trough/fairing -> MI_PBR_BrushedTitanium
    "jv_steel_weathered",          # Weathered dusty slate-steel drums, tin & poles -> MI_PBR_DarkSlateMetal
    "jv_gunmetal_salvage",         # Oiled dark scrap iron, engine housings, vises & brackets -> MI_PBR_ForgedGunmetal
    "jv_weathered_timber",         # Sun-bleached driftwood planks & rough-sawn Arden timber -> MI_PBR_WarmWood
    "jv_bark_pole",                # Crooked peeled sapling / bamboo-like lashed poles -> MI_PBR_WarmWood
    "jv_brass_fittings",           # Oxidized brass/copper coils, grommets, lantern cages -> MI_PBR_CopperBrass
    "jv_rubber_hose",              # Cracked matte black rubber transfer hoses & gaskets -> MI_PBR_AsphaltPad
    "jv_grate_salvage",            # Rusted salvaged grate shelves & floor grills -> MI_PBR_RustyGrate
    "jv_paint_amber",              # Sun-faded ochre painted jerrycans & trim collars -> MI_PBR_IndustrialAmber
    "jv_scrap_teal",               # Chipped faded turquoise salvage panel accent -> MI_PBR_AccentTeal
    "jv_valve_red",                # Weathered red valve handwheels & latch markings -> MI_PBR_AccentRed
    "jv_crate_olive",              # Surplus olive-drab supply cases & strapped drums -> MI_PBR_OliveArmor
    "jv_solar_cell",               # Dusty scavenged solar collector fins -> MI_PBR_SolarCell
    "jv_dark_recess",              # Deep matte shadowed interior/mechanical cavity (opaque) -> MI_PBR_DarkRecess
    "jv_lantern_warm_emi",         # Warm 2600K amber oil/LED lantern glow (opaque Nanite) -> MI_Emissive_WarmWindow
]
JV_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(JV_SLOTS)}

# Semantic Tier-3 Detail Library Palette (100% Opaque — ZERO glass, ZERO sleek chrome!)
JV_TIER3_PALETTE: dict[str, str] = {
    "hull": "jv_corrugated_rust",
    "gunmetal": "jv_gunmetal_salvage",
    "frame": "jv_steel_weathered",
    "dark": "jv_dark_recess",
    "chrome": "jv_brass_fittings",
    "brass": "jv_brass_fittings",
    "copper": "jv_brass_fittings",
    "rubber": "jv_rubber_hose",
    "fabric": "jv_tarp_sand_canvas",
    "wood": "jv_weathered_timber",
    "concrete": "jv_sandstone_base",
    "grate": "jv_grate_salvage",
    "ceramic": "jv_adobe_mudbrick",
    "accent": "jv_paint_amber",
    "accent_red": "jv_valve_red",
    "accent_blue": "jv_scrap_teal",
    "hazard": "jv_paint_amber",
    "emi_cyan": "jv_lantern_warm_emi",
    "emi_amber": "jv_lantern_warm_emi",
    "emi_warm": "jv_lantern_warm_emi",
    "emi_red": "jv_lantern_warm_emi",
    "emi_green": "jv_lantern_warm_emi",
    "ui_screen": "jv_dark_recess",
    "signage": "jv_salvage_hull_light",
}

# Bevel & SubD Buckets: keep high-poly organic cloth/sacks/drums/poles in "smooth" (0 bevel inflation)
JV_BUCKETS: dict[str, tuple[float, int, float, int]] = {
    "heavy":  (0.022,  2, 26.0, 0),  # Mudbrick walls, stone plinths, thick timber posts
    "plate":  (0.011,  2, 26.0, 0),  # Salvaged metal plates, benches, crates, doors
    "mech":   (0.0055, 1, 28.0, 0),  # Brackets, vises, latches, pipe collars
    "fine":   (0.0022, 1, 32.0, 0),  # Hex bolts, rivets, grommet hardware
    "smooth": (0.0,    0, 58.0, 0),  # Draped catenary tarps, burlap sacks, ribbed drums, poles, ropes
    "raw":    (0.0,    0, 32.0, 0),  # Unbeveled sharp backing plates
}


# ===========================================================================
# 2. Real CC0 Scanned PBR Desert Scavenger & Frontier Material Builder
# ===========================================================================
def build_jv_materials(twilight: bool = False) -> dict[str, bpy.types.Material]:
    """Builds all 27 opaque PBR materials for Jakku Village + Arden Frontier Homestead assets.

    Strictly follows SpaceGame material laws:
      - ZERO `dark_metal` (diamond-plate) on smooth/structural metal (uses dark `brushed_titanium`).
      - `rusty_grate` strictly on `jv_grate_salvage`.
      - ZERO translucent glass / `BLEND` / transmission materials.
    """
    pfx = f"JV_{'twi' if twilight else 'day'}"
    em_mult = 1.65 if twilight else 1.0

    mats: dict[str, bpy.types.Material] = {
        "jv_tarp_sunbleached_canvas": pbr.get_layered_material(
            f"{pfx}_tarp_sunbleached", "canvas_tarp",
            tint=(0.86, 0.78, 0.64), climate="arid", climate_amount=0.34,
            wealth=0.22, wear=0.72, uv_scale=1.25, triplanar=True,
            rough_bias=0.14, metallic_override=0.0, bump_strength=0.68,
        ),
        "jv_tarp_sand_canvas": pbr.get_layered_material(
            f"{pfx}_tarp_sand", "canvas_tarp",
            tint=(0.68, 0.56, 0.40), climate="arid", climate_amount=0.38,
            wealth=0.18, wear=0.76, uv_scale=1.35, triplanar=True,
            rough_bias=0.15, metallic_override=0.0, bump_strength=0.72,
        ),
        "jv_tarp_charcoal_canvas": pbr.get_layered_material(
            f"{pfx}_tarp_charcoal", "canvas_tarp",
            tint=(0.28, 0.25, 0.21), climate="arid", climate_amount=0.32,
            wealth=0.16, wear=0.78, uv_scale=1.30, triplanar=True,
            rough_bias=0.16, metallic_override=0.0, bump_strength=0.74,
        ),
        "jv_canvas_ochre": pbr.get_layered_material(
            f"{pfx}_canvas_ochre", "canvas_tarp",
            tint=(0.62, 0.36, 0.20), climate="arid", climate_amount=0.34,
            wealth=0.20, wear=0.74, uv_scale=1.40, triplanar=True,
            rough_bias=0.14, metallic_override=0.0, bump_strength=0.70,
        ),
        "jv_arden_olive_canvas": pbr.get_layered_material(
            f"{pfx}_arden_olive_canvas", "canvas_tarp",
            tint=(0.27, 0.33, 0.22), climate="temperate", climate_amount=0.28,
            wealth=0.24, wear=0.68, uv_scale=1.30, triplanar=True,
            rough_bias=0.10, metallic_override=0.0, bump_strength=0.66,
        ),
        "jv_burlap_cloth": pbr.get_layered_material(
            f"{pfx}_burlap_cloth", "canvas_tarp",
            tint=(0.44, 0.35, 0.24), climate="arid", climate_amount=0.36,
            wealth=0.14, wear=0.82, uv_scale=2.20, triplanar=True,
            rough_bias=0.20, metallic_override=0.0, bump_strength=0.92,
        ),
        "jv_hemp_braided_rope": pbr.get_layered_material(
            f"{pfx}_hemp_rope", "canvas_tarp",
            tint=(0.58, 0.47, 0.31), climate="arid", climate_amount=0.30,
            wealth=0.20, wear=0.70, uv_scale=3.40, triplanar=True,
            rough_bias=0.18, metallic_override=0.0, bump_strength=0.95,
        ),
        "jv_pennant_crimson": pbr.get_layered_material(
            f"{pfx}_pennant_crimson", "canvas_tarp",
            tint=(0.58, 0.19, 0.14), climate="arid", climate_amount=0.28,
            wealth=0.22, wear=0.76, uv_scale=1.60, triplanar=True,
            rough_bias=0.14, metallic_override=0.0, bump_strength=0.64,
        ),
        "jv_adobe_mudbrick": pbr.get_layered_material(
            f"{pfx}_adobe_mudbrick", "adobe_plaster",
            tint=(0.76, 0.62, 0.46), climate="arid", climate_amount=0.44,
            wealth=0.18, wear=0.80, uv_scale=0.38, triplanar=True,
            rough_bias=0.12, metallic_override=0.0, bump_strength=0.98,
        ),
        "jv_sandstone_base": pbr.get_layered_material(
            f"{pfx}_sandstone_base", "sandstone_block",
            tint=(0.68, 0.56, 0.41), climate="arid", climate_amount=0.46,
            wealth=0.20, wear=0.78, uv_scale=0.42, triplanar=True,
            rough_bias=0.10, metallic_override=0.0, bump_strength=1.02,
        ),
        "jv_desert_dirt_berm": pbr.get_layered_material(
            f"{pfx}_desert_dirt", "desert_dirt",
            tint=(0.74, 0.62, 0.45), climate="arid", climate_amount=0.50,
            wealth=0.15, wear=0.80, uv_scale=0.50, triplanar=True,
            rough_bias=0.16, metallic_override=0.0, bump_strength=0.88,
        ),
        "jv_corrugated_rust": pbr.get_layered_material(
            f"{pfx}_corrugated_rust", "corrugated_rust",
            tint=(0.58, 0.32, 0.20), climate="arid", climate_amount=0.38,
            wealth=0.16, wear=0.84, uv_scale=0.62, triplanar=True,
            rough_bias=0.08, metallic_override=0.46, bump_strength=0.95,
        ),
        "jv_salvage_hull_light": pbr.get_layered_material(
            f"{pfx}_salvage_hull_light", "painted_steel",
            tint=(0.66, 0.62, 0.54), climate="arid", climate_amount=0.42,
            wealth=0.20, wear=0.80, uv_scale=0.52, triplanar=True,
            rough_bias=0.12, metallic_override=0.36, bump_strength=0.72,
        ),
        "jv_steel_weathered": pbr.get_layered_material(
            f"{pfx}_steel_weathered", "brushed_titanium",
            tint=(0.32, 0.32, 0.31), climate="arid", climate_amount=0.34,
            wealth=0.22, wear=0.78, uv_scale=0.65, triplanar=True,
            rough_bias=0.12, metallic_override=0.70, bump_strength=0.62,
        ),
        "jv_gunmetal_salvage": pbr.get_layered_material(
            f"{pfx}_gunmetal_salvage", "brushed_titanium",
            tint=(0.17, 0.17, 0.18), climate="arid", climate_amount=0.26,
            wealth=0.24, wear=0.74, uv_scale=0.70, triplanar=True,
            rough_bias=0.08, metallic_override=0.82, bump_strength=0.56,
        ),
        "jv_weathered_timber": pbr.get_layered_material(
            f"{pfx}_weathered_timber", "weathered_wood",
            tint=(0.48, 0.36, 0.24), climate="arid", climate_amount=0.28,
            wealth=0.20, wear=0.78, uv_scale=0.78, triplanar=True,
            rough_bias=0.12, metallic_override=0.0, bump_strength=0.96,
        ),
        "jv_bark_pole": pbr.get_layered_material(
            f"{pfx}_bark_pole", "weathered_wood",
            tint=(0.36, 0.26, 0.18), climate="arid", climate_amount=0.24,
            wealth=0.18, wear=0.80, uv_scale=1.10, triplanar=True,
            rough_bias=0.16, metallic_override=0.0, bump_strength=1.05,
        ),
        "jv_brass_fittings": pbr.get_layered_material(
            f"{pfx}_brass_fittings", "brushed_titanium",
            tint=(0.72, 0.48, 0.22), climate="arid", climate_amount=0.24,
            wealth=0.34, wear=0.66, uv_scale=0.90, triplanar=True,
            rough_bias=0.04, metallic_override=0.86, bump_strength=0.44,
        ),
        "jv_rubber_hose": pbr.get_layered_material(
            f"{pfx}_rubber_hose", "asphalt_pad",
            tint=(0.14, 0.14, 0.15), climate="arid", climate_amount=0.22,
            wealth=0.22, wear=0.72, uv_scale=1.80, triplanar=True,
            rough_bias=0.16, metallic_override=0.0, bump_strength=0.60,
        ),
        "jv_grate_salvage": pbr.get_layered_material(
            f"{pfx}_grate_salvage", "rusty_grate",
            tint=(0.38, 0.33, 0.28), climate="arid", climate_amount=0.34,
            wealth=0.20, wear=0.82, uv_scale=1.15, triplanar=True,
            rough_bias=0.06, metallic_override=0.74, bump_strength=1.02,
        ),
        "jv_paint_amber": pbr.get_layered_material(
            f"{pfx}_paint_amber", "painted_steel",
            tint=(0.74, 0.44, 0.16), climate="arid", climate_amount=0.34,
            wealth=0.24, wear=0.78, uv_scale=0.75, triplanar=True,
            rough_bias=0.06, metallic_override=0.28, bump_strength=0.58,
        ),
        "jv_scrap_teal": pbr.get_layered_material(
            f"{pfx}_scrap_teal", "painted_steel",
            tint=(0.24, 0.44, 0.43), climate="arid", climate_amount=0.34,
            wealth=0.22, wear=0.80, uv_scale=0.75, triplanar=True,
            rough_bias=0.08, metallic_override=0.30, bump_strength=0.58,
        ),
        "jv_valve_red": pbr.get_layered_material(
            f"{pfx}_valve_red", "painted_steel",
            tint=(0.64, 0.16, 0.13), climate="arid", climate_amount=0.26,
            wealth=0.28, wear=0.72, uv_scale=0.90, triplanar=True,
            rough_bias=0.04, metallic_override=0.32, bump_strength=0.46,
        ),
        "jv_crate_olive": pbr.get_layered_material(
            f"{pfx}_crate_olive", "painted_steel",
            tint=(0.30, 0.34, 0.23), climate="arid", climate_amount=0.32,
            wealth=0.24, wear=0.76, uv_scale=0.70, triplanar=True,
            rough_bias=0.08, metallic_override=0.24, bump_strength=0.56,
        ),
        "jv_solar_cell": pbr.get_layered_material(
            f"{pfx}_solar_cell", "painted_steel",
            tint=(0.08, 0.14, 0.24), climate="arid", climate_amount=0.28,
            wealth=0.42, wear=0.56, uv_scale=1.20, triplanar=True,
            rough_bias=-0.12, metallic_override=0.52, bump_strength=0.35,
        ),
        "jv_lantern_warm_emi": pbr.get_emissive_material(
            f"{pfx}_lantern_warm_emi", (1.00, 0.68, 0.26), strength=7.8 * em_mult
        ),
    }

    # Deep matte opaque recess (ZERO translucency)
    dark_rec = bpy.data.materials.get(f"{pfx}_dark_recess")
    if dark_rec is None:
        dark_rec = bpy.data.materials.new(f"{pfx}_dark_recess")
        dark_rec.use_nodes = True
        bsdf_dr = dark_rec.node_tree.nodes.get("Principled BSDF")
        if bsdf_dr is not None:
            bsdf_dr.inputs["Base Color"].default_value = (0.048, 0.042, 0.036, 1.0)
            bsdf_dr.inputs["Roughness"].default_value = 0.94
            pbr._set_input_if_exists(bsdf_dr, "Specular IOR Level", 0.10)
    mats["jv_dark_recess"] = dark_rec
    return mats


# ===========================================================================
# 3. Walkable Collider Builder (Clean Open-Doorway / Walk-Through `_c.glb`)
# ===========================================================================
class ColliderBuilder:
    """Builds clean, lightweight walkable collision boxes (`<part_id>_c.glb`).

    Records every box so offline tests can mathematically verify open doorway
    clearances, walkable aisles, and flush floor slabs without Blender.
    """

    def __init__(self, name: str):
        self.name = f"{name}_c"
        self.boxes: list[tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]] = []

    def box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        sx, sy, sz = float(size[0]), float(size[1]), float(size[2])
        if sx <= 1e-4 or sy <= 1e-4 or sz <= 1e-4:
            return
        self.boxes.append(((float(center[0]), float(center[1]), float(center[2])), (sx, sy, sz), rot))

    def to_mesh(self) -> bpy.types.Mesh:
        bm = bmesh.new()
        for center, size, rot in self.boxes:
            m = (
                Matrix.Translation(Vector(center))
                @ (Euler(rot, "XYZ").to_matrix().to_4x4() if rot != (0.0, 0.0, 0.0) else Matrix.Identity(4))
                @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
            )
            bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(self.name)
        bm.to_mesh(mesh)
        bm.free()
        return mesh


# ===========================================================================
# 4. JakkuVillageBuilder (Draped Cloth, Lashed Poles, Sacks, Drums & Salvage)
# ===========================================================================
def _rot_mat(rot: tuple[float, float, float]) -> Matrix:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


class JakkuVillageBuilder(mkf.FrontierMicroBuilder):
    """High-craft organic scavenger & draped-cloth CAD builder for the Jakku Village Kit.

    Extends `FrontierMicroBuilder` with authentic Star Wars desert scavenger primitives:
      - Multi-panel radial sagging sun-tarp pavilions with stitched patch seams & scalloped hems
      - Curved bent-rib hoop shade tents with trailing side skirts & open front cavities
      - Crooked tapered lashed salvage poles with multi-turn hemp rope lashing coils
      - Staked taut catenary guy-ropes with driven ground pegs
      - Sculpted slumped tied burlap cargo sacks & pinched burlap sandbags
      - Lathed ribbed desert water drums & jerrycans
      - Hanging under-tarp scavenger tools, coiled hoses, canisters & caged warm amber lanterns
    """

    def __init__(self, name: str):
        super().__init__(name)
        self.collider = ColliderBuilder(name)

    def _tag(self, faces, mat: str) -> None:
        idx = JV_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    # Override MicroBuilder fastener/detail helpers that hardcode mk_* materials
    def hex_bolt(
        self,
        center: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        radius: float = 0.022,
        height: float = 0.016,
        mat: str = "jv_gunmetal_salvage",
        washer: bool = True,
    ) -> None:
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        if washer:
            self.cylinder((0.0, 0.0, height * 0.16), radius * 1.38, height * 0.32, "jv_dark_recess", segs=10, bucket="fine")
        self.cylinder((0.0, 0.0, height * 0.58), radius, height * 0.85, mat, segs=6, bucket="fine")
        self.pop_xform()

    def flange_joint(
        self,
        center: tuple[float, float, float],
        rot: tuple[float, float, float],
        pipe_r: float,
        mat: str = "jv_gunmetal_salvage",
        bolt_count: int = 6,
    ) -> None:
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        fr = pipe_r * 1.46
        ft = max(0.020, pipe_r * 0.24)
        self.cylinder((0.0, 0.0, -ft * 0.62), fr, ft, mat, segs=16, bucket="mech")
        self.cylinder((0.0, 0.0, +ft * 0.62), fr, ft, mat, segs=16, bucket="mech")
        self.cylinder((0.0, 0.0, 0.0), fr * 0.94, ft * 0.34, "jv_dark_recess", segs=16, bucket="fine")
        br = max(0.009, pipe_r * 0.12)
        ring_r = pipe_r * 1.24
        for i in range(bolt_count):
            a = 2.0 * math.pi * i / bolt_count
            self.cylinder((math.cos(a) * ring_r, math.sin(a) * ring_r, 0.0), br, ft * 2.4, "jv_brass_fittings", segs=6, bucket="fine")
        self.pop_xform()

    # -- Signature Jakku Scavenger Organic Geometry Primitives --

    def crooked_lashed_pole(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        r_bot: float = 0.055,
        r_top: float = 0.036,
        bend: float = 0.09,
        seed: float = 1.0,
        segs_len: int = 10,
        ring_segs: int = 10,
        mat: str = "jv_bark_pole",
        lash_fracs: tuple[float, ...] = (0.78,),
    ) -> None:
        """Organic crooked salvage wood/pipe pole with multi-turn hemp rope lashing coils."""
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        ln = d.length
        if ln < 1e-3:
            return
        t_dir = d.normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(t_dir.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        u = t_dir.cross(ref).normalized()
        v = t_dir.cross(u).normalized()

        pts: list[Vector] = []
        radii: list[float] = []
        for i in range(segs_len + 1):
            t = i / segs_len
            # Organic bow + secondary knot ripple; zero displacement at ground base (t=0)
            env = math.sin(t * math.pi)
            off_u = bend * env * math.sin(seed * 3.1 + t * 2.6)
            off_v = bend * 0.72 * env * math.cos(seed * 2.3 + t * 3.4)
            pts.append(v0.lerp(v1, t) + u * off_u + v * off_v)
            radii.append(r_bot * (1.0 - t) + r_top * t + 0.004 * math.sin(t * 14.0 + seed))

        self.tapered_branch_sweep(pts, radii, ring_segs=ring_segs, mat=mat, bucket="smooth", gnarl=0.06, seed=seed)

        # Multi-turn hemp lashing coils wrapped around pole joints
        for frac in lash_fracs:
            idx = max(1, min(len(pts) - 2, int(round(frac * segs_len))))
            cp = pts[idx]
            r_here = radii[idx] + 0.011
            q = (pts[idx + 1] - pts[idx - 1]).normalized().to_track_quat("Z", "Y")
            m_local = Matrix.Translation(cp) @ q.to_matrix().to_4x4()
            self.push_xform(m_local)
            for k in range(-2, 3):
                self.ring(
                    (0.0, 0.0, k * 0.020),
                    r_here + 0.008,
                    max(0.005, r_here - 0.009),
                    0.017,
                    mat="jv_hemp_braided_rope",
                    segs=12,
                    bucket="smooth",
                    rot=(0.08 * (k % 2), -0.06, k * 0.4),
                )
            self.pop_xform()

    def guy_rope_and_stake(
        self,
        p_tarp: tuple[float, float, float],
        p_ground: tuple[float, float, float],
        sag: float = 0.07,
        rope_r: float = 0.012,
        stake_h: float = 0.38,
        stake_mat: str = "jv_bark_pole",
    ) -> None:
        """Taut catenary guy-rope from tarp grommet down to an angled driven stake seated at z=0."""
        v0 = Vector(p_tarp)
        vg = Vector((p_ground[0], p_ground[1], 0.0))
        d_xy = Vector((vg.x - v0.x, vg.y - v0.y, 0.0))
        if d_xy.length < 0.1:
            d_xy = Vector((1.0, 0.0, 0.0))
        out_dir = d_xy.normalized()
        # Driven stake angled outward against tension, base flush at z=0.0
        stake_top = vg + out_dir * (stake_h * 0.28) + Vector((0.0, 0.0, stake_h * 0.94))
        tie_pt = vg.lerp(stake_top, 0.62)
        self.tube(tuple(vg), tuple(stake_top), 0.026, stake_mat, segs=8, bucket="smooth", r1=0.020)
        # Rope knot collar around stake + small sand mound around stake base
        self.sphere((vg.x, vg.y, 0.03), (0.14, 0.14, 0.03), "jv_desert_dirt_berm", u_segs=10, v_segs=6, bucket="smooth")
        self.sphere(tuple(tie_pt), (0.042, 0.042, 0.034), "jv_hemp_braided_rope", u_segs=10, v_segs=6, bucket="smooth")
        # Gently sagging taut guy-rope polyline
        pts: list[Vector] = []
        n_seg = 12
        for i in range(n_seg + 1):
            t = i / n_seg
            p = v0.lerp(tie_pt, t)
            p.z -= sag * 4.0 * t * (1.0 - t)
            pts.append(p)
        self.sweep_polyline(pts, rope_r, ring_segs=8, mat="jv_hemp_braided_rope", bucket="smooth")

    def radial_tarp_canopy(
        self,
        center: tuple[float, float, float],
        radius_x: float = 3.8,
        radius_y: float = 3.6,
        crown_h: float = 1.05,
        eave_z: float = 2.65,
        n_bays: int = 8,
        sag: float = 0.28,
        scallop: float = 0.22,
        nr: int = 10,
        na: int = 8,
        thick: float = 0.022,
        panel_mats: tuple[str, ...] = (
            "jv_tarp_sunbleached_canvas",
            "jv_tarp_sand_canvas",
            "jv_tarp_charcoal_canvas",
            "jv_tarp_sunbleached_canvas",
            "jv_canvas_ochre",
            "jv_tarp_sand_canvas",
            "jv_tarp_sunbleached_canvas",
            "jv_tarp_charcoal_canvas",
        ),
        seed: float = 1.0,
        add_poles: bool = True,
        add_guys: bool = True,
        pole_mat: str = "jv_bark_pole",
        add_collider: bool = True,
    ) -> list[tuple[float, float, float]]:
        """Jakku-signature radial multi-panel sagging sun-tarp pavilion roof!

        Builds alternating patched canvas wedge bays sagging naturally between radial roof spokes,
        scalloped outer eaves, raised stitched overlap seams, corner grommet collars, hanging
        tattered valance flaps, crooked perimeter poles poking slightly above the tarp, and guy-ropes.
        Returns perimeter pole top anchor points.
        """
        cx, cy, cz = center
        bm = self._bm("smooth")

        # Slight organic per-spoke radius & height jitter so it looks hand-rigged, never CNC-perfect!
        spoke_angles = [2.0 * math.pi * i / n_bays + 0.05 * math.sin(i * 2.3 + seed) for i in range(n_bays)]
        spoke_r_scale = [1.0 + 0.06 * math.sin(i * 1.9 + seed * 1.4) for i in range(n_bays)]
        spoke_z_jit = [0.11 * math.sin(i * 2.7 + seed * 0.9) for i in range(n_bays)]

        def _spoke_pt(i_spoke: int, frac_r: float) -> Vector:
            idx = i_spoke % n_bays
            a = spoke_angles[idx]
            rs = spoke_r_scale[idx]
            rx = radius_x * rs * frac_r
            ry = radius_y * rs * frac_r
            # Dome-like gentle arch from crown down to eaves with radial tension droop
            z_e = eave_z + spoke_z_jit[idx]
            z_crown = eave_z + crown_h
            # Slight convex arch near center transitioning to slight sag toward eave
            arch = max(0.0, 1.0 - frac_r) ** 1.35
            z = cz + z_e + (z_crown - z_e) * arch - 0.10 * math.sin(min(1.0, frac_r) * math.pi)
            return Vector((cx + math.cos(a) * rx, cy + math.sin(a) * ry, z))

        eave_pts: list[tuple[float, float, float]] = []

        # Central hub wooden wheel / lashed apex cap
        apex = Vector((cx, cy, cz + eave_z + crown_h))
        self.cylinder((apex.x, apex.y, apex.z - 0.06), 0.34, 0.14, "jv_weathered_timber", segs=12, bucket="smooth")
        self.ring((apex.x, apex.y, apex.z + 0.02), 0.40, 0.24, 0.06, "jv_gunmetal_salvage", segs=12, bucket="mech")
        self.cylinder((apex.x, apex.y, apex.z + 0.32), 0.045, 0.65, pole_mat, segs=10, bucket="smooth", r_top=0.028)

        # Build each radial patched canvas wedge bay with true catenary sag & scalloped eave
        for bi in range(n_bays):
            mat_bay = panel_mats[bi % len(panel_mats)]
            top_grid: list[list[Any]] = []
            bot_grid: list[list[Any]] = []

            for ir in range(nr + 1):
                fr = 0.08 + 0.92 * (ir / nr)  # start at hub collar (0.08) -> outer eave (1.0)
                p_left = _spoke_pt(bi, fr)
                p_right = _spoke_pt(bi + 1, fr)
                row_t, row_b = [], []
                for ia in range(na + 1):
                    fa = ia / na
                    p = p_left.lerp(p_right, fa)
                    # Scallop pull inward toward center between perimeter pole tips
                    mid_u = 4.0 * fa * (1.0 - fa)  # 0 at spokes, 1 at bay midpoint
                    inward = Vector((cx - p.x, cy - p.y, 0.0))
                    if inward.length > 1e-4:
                        p = p + inward.normalized() * (scallop * mid_u * (fr ** 1.8))
                    # True catenary cross-bay sag + subtle cloth wind ripple
                    bay_sag = sag * mid_u * (0.28 + 0.72 * fr)
                    ripple = 0.024 * math.sin(fa * math.pi * 3.0 + fr * 5.0 + bi + seed) * mid_u * fr
                    p.z -= bay_sag - ripple
                    row_t.append(bm.verts.new(self.xform @ Vector((p.x, p.y, p.z + thick * 0.5))))
                    row_b.append(bm.verts.new(self.xform @ Vector((p.x, p.y, p.z - thick * 0.5))))
                top_grid.append(row_t)
                bot_grid.append(row_b)

            faces = []
            for ir in range(nr):
                for ia in range(na):
                    try:
                        faces.append(bm.faces.new([top_grid[ir][ia], top_grid[ir + 1][ia], top_grid[ir + 1][ia + 1], top_grid[ir][ia + 1]]))
                        faces.append(bm.faces.new([bot_grid[ir][ia], bot_grid[ir][ia + 1], bot_grid[ir + 1][ia + 1], bot_grid[ir + 1][ia]]))
                    except ValueError:
                        pass
            # Stitch thickened outer scalloped hem & inner hub hem
            for ia in range(na):
                for r_idx, flip in ((0, False), (nr, True)):
                    a_v, b_v, c_v, d_v = bot_grid[r_idx][ia], bot_grid[r_idx][ia + 1], top_grid[r_idx][ia + 1], top_grid[r_idx][ia]
                    try:
                        faces.append(bm.faces.new([a_v, b_v, c_v, d_v] if not flip else [b_v, a_v, d_v, c_v]))
                    except ValueError:
                        pass
            self._tag(faces, mat_bay)

            # Hanging tattered cloth valance flap along outer eave edge of every second bay
            if bi % 2 == 0 or n_bays <= 6:
                val_mat = panel_mats[(bi + 2) % len(panel_mats)]
                val_h = 0.34 + 0.14 * math.sin(bi * 2.1 + seed)
                v_top_row = []
                v_bot_row = []
                for ia in range(na + 1):
                    fa = ia / na
                    p0 = _spoke_pt(bi, 0.99).lerp(_spoke_pt(bi + 1, 0.99), fa)
                    mid_u = 4.0 * fa * (1.0 - fa)
                    inw = Vector((cx - p0.x, cy - p0.y, 0.0))
                    if inw.length > 1e-4:
                        p0 = p0 + inw.normalized() * (scallop * mid_u)
                    p0.z -= sag * mid_u
                    out_n = Vector((p0.x - cx, p0.y - cy, 0.0)).normalized()
                    # Ragged irregular bottom hemline
                    drop = val_h * (0.72 + 0.36 * abs(math.sin(fa * 7.5 + bi * 1.7 + seed)))
                    flare = 0.06 * math.sin(fa * math.pi * 2.0 + seed)
                    p_bot = p0 + out_n * flare - Vector((0.0, 0.0, drop))
                    v_top_row.append(p0)
                    v_bot_row.append(p_bot)
                # Build thick two-sided hanging valance strip
                vf_t, vf_b, vb_t, vb_b = [], [], [], []
                for p_t, p_b in zip(v_top_row, v_bot_row):
                    out_n = Vector((p_t.x - cx, p_t.y - cy, 0.0)).normalized() * 0.009
                    vf_t.append(bm.verts.new(self.xform @ (p_t + out_n)))
                    vf_b.append(bm.verts.new(self.xform @ (p_b + out_n)))
                    vb_t.append(bm.verts.new(self.xform @ (p_t - out_n)))
                    vb_b.append(bm.verts.new(self.xform @ (p_b - out_n)))
                v_faces = []
                for ia in range(na):
                    try:
                        v_faces.append(bm.faces.new([vf_t[ia], vf_b[ia], vf_b[ia + 1], vf_t[ia + 1]]))
                        v_faces.append(bm.faces.new([vb_t[ia], vb_t[ia + 1], vb_b[ia + 1], vb_b[ia]]))
                        v_faces.append(bm.faces.new([vf_b[ia], vb_b[ia], vb_b[ia + 1], vf_b[ia + 1]]))
                    except ValueError:
                        pass
                self._tag(v_faces, val_mat)

            # Radial roof rib spoke pole underneath canvas + hem rope along seam
            p_rib_in = _spoke_pt(bi, 0.08) - Vector((0.0, 0.0, 0.06))
            p_rib_out = _spoke_pt(bi, 1.03) - Vector((0.0, 0.0, 0.05))
            self.crooked_lashed_pole(
                tuple(p_rib_in), tuple(p_rib_out),
                r_bot=0.042, r_top=0.028, bend=0.05, seed=seed + bi * 1.3,
                segs_len=6, ring_segs=8, mat=pole_mat, lash_fracs=(0.90,),
            )

            # Perimeter eave point, brass grommet collar, poking upright pole & guy-rope
            p_eave = _spoke_pt(bi, 1.0)
            eave_pts.append(tuple(p_eave))
            self.ring(tuple(p_eave + Vector((0.0, 0.0, 0.01))), 0.065, 0.032, 0.026, "jv_brass_fittings", segs=10, bucket="mech")

            if add_poles:
                out_dir = Vector((p_eave.x - cx, p_eave.y - cy, 0.0)).normalized()
                # Poles splay slightly outward at base and poke 0.45–0.75m UP past the tarp eave (iconic Jakku silhouette!)
                p_base = Vector((p_eave.x + out_dir.x * 0.14, p_eave.y + out_dir.y * 0.14, 0.0))
                poke = 0.42 + 0.28 * abs(math.sin(bi * 2.1 + seed))
                p_tip = p_eave + Vector((-out_dir.x * 0.06, -out_dir.y * 0.06, poke))
                self.crooked_lashed_pole(
                    tuple(p_base), tuple(p_tip),
                    r_bot=0.058, r_top=0.034, bend=0.08, seed=seed + bi * 2.7,
                    segs_len=9, ring_segs=10, mat=pole_mat, lash_fracs=(0.76,),
                )
                # Sand collar around pole base
                self.sphere((p_base.x, p_base.y, 0.04), (0.18, 0.18, 0.04), "jv_desert_dirt_berm", u_segs=10, v_segs=6, bucket="smooth")
                if add_collider:
                    self.collider.box((p_base.x, p_base.y, eave_z * 0.5), (0.18, 0.18, eave_z))

                if add_guys and (bi % 2 == 0):
                    g_pt = p_base + out_dir * (1.05 + 0.25 * math.sin(bi + seed))
                    self.guy_rope_and_stake(tuple(p_eave), (g_pt.x, g_pt.y, 0.0), sag=0.08, stake_mat=pole_mat)

        return eave_pts

    def hoop_arch_tent_canopy(
        self,
        center: tuple[float, float, float],
        width: float = 5.4,
        depth: float = 3.8,
        height: float = 2.05,
        n_ribs: int = 5,
        arc_segs: int = 24,
        len_segs_per_bay: int = 6,
        sag: float = 0.085,
        thick: float = 0.022,
        main_mat: str = "jv_tarp_charcoal_canvas",
        patch_mat: str = "jv_tarp_sunbleached_canvas",
        rib_mat: str = "jv_steel_weathered",
    ) -> None:
        """Low arched hoop-frame shade tent directly matching the Jakku photo foreground-left!

        Open wide across the front (-Y), curved down to sand at left (-X) and right (+X), closed/draped
        low at the rear (+Y), with bent salvage hoop ribs, stitched sun-bleached repair flap on the
        left flank, and tensioned guy-lines.
        """
        cx, cy, cz = center
        bm = self._bm("smooth")
        hw = width * 0.5
        hd = depth * 0.5

        def _arch_pt(u_arc: float, v_dep: float, apply_sag: bool = True) -> Vector:
            # u_arc: 0 (left ground -X) -> 1 (right ground +X)
            # v_dep: 0 (front open arch -Y) -> 1 (rear sloped down +Y)
            ang = math.pi * (1.0 - u_arc)  # pi -> 0
            # Back slopes lower (0.68x height at rear) so it hugs the desert sand organically
            h_here = height * (1.0 - 0.32 * (v_dep ** 1.35))
            w_here = hw * (1.0 - 0.10 * v_dep)
            x = cx + math.cos(ang) * w_here
            # Slight asymmetrical organic hand-bent hoop curve
            z = cz + math.sin(ang) * h_here + 0.05 * math.sin(ang * 2.0) * math.sin(ang)
            y = cy - hd + v_dep * depth
            if apply_sag:
                # Bay sag between hoop ribs
                bay_f = (v_dep * (n_ribs - 1)) % 1.0
                bay_mid = 4.0 * bay_f * (1.0 - bay_f)
                z -= sag * bay_mid * (0.25 + 0.75 * math.sin(ang))
                # Subtle cloth wind crinkle
                z += 0.016 * math.sin(u_arc * 15.0 + v_dep * 9.0) * math.sin(ang)
            z = max(cz, z)
            return Vector((x, y, z))

        # Build arched cloth canopy bay-by-bay so individual bays can have stitched patch contrast
        for bi in range(n_ribs - 1):
            v0 = bi / (n_ribs - 1)
            v1 = (bi + 1) / (n_ribs - 1)
            bay_mat = patch_mat if (bi == n_ribs - 2) else main_mat
            top_g, bot_g = [], []
            for iv in range(len_segs_per_bay + 1):
                vv = v0 + (v1 - v0) * (iv / len_segs_per_bay)
                rt, rb = [], []
                for iu in range(arc_segs + 1):
                    uu = iu / arc_segs
                    p = _arch_pt(uu, vv, apply_sag=True)
                    # Normal roughly pointing outward from arch center
                    nrm = Vector((p.x - cx, 0.0, max(0.05, p.z - cz))).normalized()
                    rt.append(bm.verts.new(self.xform @ (p + nrm * (thick * 0.5))))
                    rb.append(bm.verts.new(self.xform @ (p - nrm * (thick * 0.5))))
                top_g.append(rt)
                bot_g.append(rb)
            faces = []
            for iv in range(len_segs_per_bay):
                for iu in range(arc_segs):
                    try:
                        faces.append(bm.faces.new([top_g[iv][iu], top_g[iv + 1][iu], top_g[iv + 1][iu + 1], top_g[iv][iu + 1]]))
                        faces.append(bm.faces.new([bot_g[iv][iu], bot_g[iv][iu + 1], bot_g[iv + 1][iu + 1], bot_g[iv + 1][iu]]))
                    except ValueError:
                        pass
            # Front and rear edge hems
            for iu in range(arc_segs):
                for r_i, flip in ((0, False), (len_segs_per_bay, True)):
                    a_v, b_v, c_v, d_v = bot_g[r_i][iu], bot_g[r_i][iu + 1], top_g[r_i][iu + 1], top_g[r_i][iu]
                    try:
                        faces.append(bm.faces.new([a_v, b_v, c_v, d_v] if not flip else [b_v, a_v, d_v, c_v]))
                    except ValueError:
                        pass
            self._tag(faces, bay_mat)

        # Draped rear back-wall curtain closing off the back of the hoop tent cleanly down to sand
        rear_u = 18
        rear_v = 8
        rt_g, rb_g = [], []
        for iv in range(rear_v + 1):
            tv = iv / rear_v  # 0 (top arch) -> 1 (ground z=0)
            row_t, row_b = [], []
            for iu in range(rear_u + 1):
                uu = iu / rear_u
                p_arch = _arch_pt(uu, 1.0, apply_sag=False)
                p_grd = Vector((p_arch.x, cy + hd + 0.35 * math.sin(uu * math.pi), cz))
                p = p_arch.lerp(p_grd, tv)
                p.y += 0.14 * math.sin(tv * math.pi) * math.sin(uu * math.pi)
                row_t.append(bm.verts.new(self.xform @ Vector((p.x, p.y + 0.011, p.z))))
                row_b.append(bm.verts.new(self.xform @ Vector((p.x, p.y - 0.011, p.z))))
            rt_g.append(row_t)
            rb_g.append(row_b)
        r_faces = []
        for iv in range(rear_v):
            for iu in range(rear_u):
                try:
                    r_faces.append(bm.faces.new([rt_g[iv][iu], rt_g[iv + 1][iu], rt_g[iv + 1][iu + 1], rt_g[iv][iu + 1]]))
                    r_faces.append(bm.faces.new([rb_g[iv][iu], rb_g[iv][iu + 1], rb_g[iv + 1][iu + 1], rb_g[iv + 1][iu]]))
                except ValueError:
                    pass
        self._tag(r_faces, main_mat)

        # Draped sun-bleached left-flank apron skirt pooling cleanly onto sand (distinctive Jakku photo detail!)
        self.catenary_cloth(
            width=1.40, depth=depth * 0.70, sag_x=0.09, sag_y=0.06, slope_z=-0.42,
            ripple_amp=0.022, thick=0.018, nx=18, ny=14,
            center=(cx - hw * 0.84, cy - 0.12, cz + 0.86),
            rot=(0.0, math.radians(-22), math.radians(-6)),
            mat=patch_mat, scallop_x=0.07,
        )

        # Bent curved salvage hoop ribs under & over the arch
        for ri in range(n_ribs):
            vv = ri / (n_ribs - 1)
            rib_pts = [_arch_pt(iu / 18, vv, apply_sag=False) - Vector((0.0, 0.0, 0.025)) for iu in range(19)]
            # Anchor rib ends cleanly at z=0.0
            rib_pts[0].z = cz
            rib_pts[-1].z = cz
            self.sweep_polyline(rib_pts, 0.034 if ri == 0 else 0.026, ring_segs=8, mat=rib_mat, bucket="smooth")

        # Longitudinal ridge purlins lashed across ribs
        for u_p in (0.28, 0.50, 0.72):
            p_pts = [_arch_pt(u_p, iv / 12, apply_sag=False) - Vector((0.0, 0.0, 0.045)) for iv in range(13)]
            self.sweep_polyline(p_pts, 0.022, ring_segs=8, mat="jv_bark_pole", bucket="smooth")

    def burlap_cargo_sack(
        self,
        center: tuple[float, float, float],
        radius: float = 0.34,
        height: float = 0.82,
        lean: tuple[float, float] = (0.0, 0.0),
        rot_z: float = 0.0,
        mat: str = "jv_burlap_cloth",
        seed: float = 1.0,
        segs: int = 22,
        n_rings: int = 14,
    ) -> None:
        """Sculpted organically slumped burlap cargo sack with pinched tied neck & flared ruffle top."""
        cx, cy, cz = center
        bm = self._bm("smooth")
        rings_v = []
        for ir in range(n_rings + 1):
            t = ir / n_rings  # 0 (flat bottom on ground) -> 1 (flared ruffle top)
            # Bulging bottom-heavy slumped sack silhouette pinching tight at t=0.82 then flaring
            if t < 0.12:
                r_prof = radius * (0.62 + 0.38 * (t / 0.12))
            elif t < 0.74:
                s = (t - 0.12) / 0.62
                r_prof = radius * (1.04 - 0.24 * (s ** 1.5) + 0.08 * math.sin(s * math.pi))
            elif t < 0.86:
                s = (t - 0.74) / 0.12
                r_prof = radius * (0.80 * (1.0 - s) + 0.24 * s)
            else:
                s = (t - 0.86) / 0.14
                r_prof = radius * (0.24 + 0.18 * s)
            z = cz + t * height
            ox = lean[0] * (t ** 1.5)
            oy = lean[1] * (t ** 1.5)
            ring = []
            for i in range(segs):
                a = 2.0 * math.pi * i / segs + rot_z
                # Organic lumpy cargo folds + ruffle pleats near top
                pleat = 1.0 + (0.09 if t < 0.80 else 0.22) * math.sin(a * 5.0 + seed * 2.1 + t * 2.2)
                lumpy = 1.0 + 0.07 * math.cos(a * 2.0 - seed) * math.sin(t * math.pi)
                rr = max(0.015, r_prof * pleat * lumpy)
                ring.append(bm.verts.new(self.xform @ Vector((cx + ox + math.cos(a) * rr, cy + oy + math.sin(a) * rr, z))))
            rings_v.append(ring)

        faces = []
        for ir in range(n_rings):
            r0, r1 = rings_v[ir], rings_v[ir + 1]
            for i in range(segs):
                j = (i + 1) % segs
                try:
                    faces.append(bm.faces.new([r0[i], r0[j], r1[j], r1[i]]))
                except ValueError:
                    pass
        try:
            faces.append(bm.faces.new(list(reversed(rings_v[0]))))
            faces.append(bm.faces.new(rings_v[-1]))
        except ValueError:
            pass
        self._tag(faces, mat)

        # Tied hemp rope collar around cinched neck
        neck_z = cz + height * 0.84
        nx = cx + lean[0] * (0.84 ** 1.5)
        ny = cy + lean[1] * (0.84 ** 1.5)
        self.ring((nx, ny, neck_z), radius * 0.34, radius * 0.22, 0.045, "jv_hemp_braided_rope", segs=12, bucket="smooth")

    def ribbed_water_drum(
        self,
        center: tuple[float, float, float],
        radius: float = 0.32,
        height: float = 0.96,
        mat: str = "jv_steel_weathered",
        band_mat: str = "jv_gunmetal_salvage",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        segs: int = 28,
    ) -> None:
        """Authentic Star Wars Jakku ribbed cylindrical desert water drum w/ chimes, hoops & bung caps."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        r = radius
        h = height
        # Lathe profile starting flush at z=0.0 up to z=height with rolled chimes and twin rolling hoops
        prof = [
            (r * 0.88, 0.0),
            (r * 1.02, 0.015),
            (r * 1.02, 0.045),
            (r * 0.98, 0.06),
            (r * 0.98, h * 0.28),
            (r * 1.055, h * 0.31),
            (r * 1.055, h * 0.35),
            (r * 0.98, h * 0.38),
            (r * 0.98, h * 0.62),
            (r * 1.055, h * 0.65),
            (r * 1.055, h * 0.69),
            (r * 0.98, h * 0.72),
            (r * 0.98, h * 0.93),
            (r * 1.03, h * 0.955),
            (r * 1.03, h * 0.99),
            (r * 0.92, h * 0.995),
            (r * 0.90, h * 0.955),
            (r * 0.06, h * 0.955),
        ]
        self.lathe(prof, center=(0.0, 0.0, 0.0), segs=segs, mat=mat, bucket="smooth", closed=False)
        # Twin reinforcing belly bands + recessed top bung plugs & stamped carrying lugs
        for zf in (0.33, 0.67):
            self.ring((0.0, 0.0, h * zf), r * 1.068, r * 1.02, 0.032, band_mat, segs=segs, bucket="smooth")
        self.cylinder((r * 0.42, 0.0, h * 0.975), r * 0.14, 0.055, "jv_brass_fittings", segs=10, bucket="mech")
        self.cylinder((-r * 0.36, r * 0.22, h * 0.972), r * 0.09, 0.045, "jv_valve_red", segs=8, bucket="mech")
        for sgn in (-1.0, 1.0):
            self.box((0.0, sgn * r * 0.88, h * 0.995), (r * 0.34, 0.032, 0.042), band_mat, bucket="mech")
        self.pop_xform()

    def jerrycan(
        self,
        center: tuple[float, float, float],
        scale: float = 1.0,
        rot_z: float = 0.0,
        mat: str = "jv_paint_amber",
    ) -> None:
        """Stamped desert water/fuel jerrycan with recessed X-ribs, triple handle bar & spout cap."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat((0.0, 0.0, rot_z)))
        w, d, h = 0.34 * scale, 0.18 * scale, 0.46 * scale
        self.chamfer_box((0.0, 0.0, h * 0.45), (w, d, h * 0.90), cut=0.03 * scale, mat=mat, bucket="plate")
        # Stamped X-rib indentation strips on broad faces
        for sy in (-1.0, 1.0):
            self.beam((-w * 0.28, sy * (d * 0.51), h * 0.22), (w * 0.28, sy * (d * 0.51), h * 0.68), 0.022 * scale, 0.014 * scale, mat, bucket="mech")
            self.beam((w * 0.28, sy * (d * 0.51), h * 0.22), (-w * 0.28, sy * (d * 0.51), h * 0.68), 0.022 * scale, 0.014 * scale, mat, bucket="mech")
        # Top handle rails & angled filler cap
        for sx in (-w * 0.24, 0.0, w * 0.24):
            self.box((sx, 0.0, h * 0.94), (0.026 * scale, d * 0.62, 0.075 * scale), mat, bucket="mech")
        self.box((0.0, 0.0, h * 0.985), (w * 0.62, d * 0.58, 0.024 * scale), mat, bucket="mech")
        self.cylinder((w * 0.34, 0.0, h * 0.95), 0.034 * scale, 0.08 * scale, "jv_brass_fittings", segs=10, bucket="mech", rot=(0.0, 0.35, 0.0))
        self.pop_xform()

    def desert_crate(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float] = (0.85, 0.56, 0.52),
        rot_z: float = 0.0,
        body_mat: str = "jv_crate_olive",
        trim_mat: str = "jv_gunmetal_salvage",
    ) -> None:
        """Weathered banded scavenger supply crate with corner gussets, latches & slatted lid."""
        sx, sy, sz = size
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat((0.0, 0.0, rot_z)))
        self.chamfer_box((0.0, 0.0, sz * 0.5), (sx, sy, sz), cut=0.03, mat=body_mat, bucket="plate")
        # Perimeter protective iron corner bands + lid overhang
        self.box((0.0, 0.0, sz - 0.035), (sx + 0.04, sy + 0.04, 0.07), trim_mat, bucket="plate")
        self.box((0.0, 0.0, 0.03), (sx + 0.03, sy + 0.03, 0.06), trim_mat, bucket="plate")
        for dx in (-sx * 0.34, sx * 0.34):
            self.box((dx, 0.0, sz * 0.5), (0.045, sy + 0.03, sz), trim_mat, bucket="mech")
        for sy_s in (-1.0, 1.0):
            self.box((0.0, sy_s * (sy * 0.52), sz * 0.72), (0.12, 0.024, 0.09), "jv_brass_fittings", bucket="mech")
        self.pop_xform()

    def sandbag_brick(
        self,
        center: tuple[float, float, float],
        length: float = 0.62,
        width: float = 0.34,
        height: float = 0.17,
        rot_z: float = 0.0,
        mat: str = "jv_burlap_cloth",
        seed: float = 0.0,
    ) -> None:
        """Bulging pinched-pillow burlap sandbag with tapered ear corners (NEVER a raw cube!)."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat((0.0, 0.0, rot_z)))
        bm = self._bm("smooth")
        nx, ny = 8, 6
        hl, hw, hh = length * 0.5, width * 0.5, height * 0.5
        rings = []
        for ix in range(nx + 1):
            tx = ix / nx
            ux = tx * 2.0 - 1.0  # -1..+1
            x = ux * hl
            # Pinch thickness & width gently at stitched bag ends
            pinch_z = max(0.18, math.sqrt(max(0.0, 1.0 - 0.88 * ux * ux)))
            pinch_y = 0.76 + 0.24 * math.sqrt(max(0.0, 1.0 - 0.72 * ux * ux))
            ring = []
            for iy in range(ny * 2):
                a = 2.0 * math.pi * iy / (ny * 2)
                y = math.cos(a) * hw * pinch_y
                z = hh + math.sin(a) * hh * pinch_z + 0.008 * math.sin(ux * 4.0 + a + seed)
                z = max(0.0, z)
                ring.append(bm.verts.new(self.xform @ Vector((x, y, z))))
            rings.append(ring)
        faces = []
        n_per = ny * 2
        for ix in range(nx):
            r0, r1 = rings[ix], rings[ix + 1]
            for i in range(n_per):
                j = (i + 1) % n_per
                try:
                    faces.append(bm.faces.new([r0[i], r0[j], r1[j], r1[i]]))
                except ValueError:
                    pass
        try:
            faces.append(bm.faces.new(list(reversed(rings[0]))))
            faces.append(bm.faces.new(rings[-1]))
        except ValueError:
            pass
        self._tag(faces, mat)
        self.pop_xform()

    def caged_amber_lantern(
        self,
        hang_pt: tuple[float, float, float],
        drop_len: float = 0.36,
        scale: float = 1.0,
    ) -> None:
        """Hanging caged desert oil/LED lantern (100% opaque warm amber emitter, ZERO glass!)."""
        hx, hy, hz = hang_pt
        # Hanging rope/wire from hook down to lantern bail
        self.tube((hx, hy, hz), (hx, hy, hz - drop_len), 0.008 * scale, "jv_hemp_braided_rope", segs=6, bucket="smooth")
        lz = hz - drop_len
        self.push_xform(Matrix.Translation(Vector((hx, hy, lz))))
        # Top cap hood + brass cage ring + warm opaque emissive lantern core + guard ribs + oil base tank
        self.cylinder((0.0, 0.0, -0.04 * scale), 0.14 * scale, 0.05 * scale, "jv_corrugated_rust", segs=12, bucket="smooth", r_top=0.05 * scale)
        self.cylinder((0.0, 0.0, -0.15 * scale), 0.075 * scale, 0.16 * scale, "jv_lantern_warm_emi", segs=12, bucket="smooth")
        self.cylinder((0.0, 0.0, -0.26 * scale), 0.115 * scale, 0.07 * scale, "jv_brass_fittings", segs=12, bucket="smooth", r_top=0.095 * scale)
        self.ring((0.0, 0.0, -0.07 * scale), 0.115 * scale, 0.095 * scale, 0.018 * scale, "jv_gunmetal_salvage", segs=12, bucket="mech")
        self.ring((0.0, 0.0, -0.22 * scale), 0.115 * scale, 0.095 * scale, 0.018 * scale, "jv_gunmetal_salvage", segs=12, bucket="mech")
        for i in range(6):
            a = 2.0 * math.pi * i / 6
            px, py = math.cos(a) * 0.105 * scale, math.sin(a) * 0.105 * scale
            self.tube((px, py, -0.07 * scale), (px, py, -0.23 * scale), 0.008 * scale, "jv_gunmetal_salvage", segs=6, bucket="smooth")
        self.pop_xform()

    def hanging_scavenger_junk(
        self,
        anchor: tuple[float, float, float],
        seed: float = 1.0,
    ) -> None:
        """Hanging coils of salvaged hose, dented canisters, braided wire & tools under tarp eaves."""
        ax, ay, az = anchor
        # Suspended rope loop
        self.tube((ax, ay, az), (ax, ay, az - 0.42), 0.009, "jv_hemp_braided_rope", segs=6, bucket="smooth")
        # Hanging salvaged canister / engine manifold ring / coiled hose
        kind = int(abs(seed * 10)) % 3
        if kind == 0:
            # Coiled hose bundle hanging from hook
            for k in range(3):
                self.ring(
                    (ax, ay + (k - 1) * 0.032, az - 0.56),
                    0.18 + 0.015 * k, 0.145 + 0.015 * k, 0.026,
                    "jv_rubber_hose", segs=16, bucket="smooth", rot=(math.pi * 0.5, 0.0, seed),
                )
        elif kind == 1:
            # Hanging dented salvage cylinder & hanging wrench/pipe
            self.cylinder((ax, ay, az - 0.58), 0.10, 0.34, "jv_corrugated_rust", segs=12, bucket="smooth")
            self.ring((ax, ay, az - 0.52), 0.115, 0.095, 0.03, "jv_brass_fittings", segs=12, bucket="mech")
            self.tube((ax + 0.11, ay, az - 0.36), (ax + 0.14, ay, az - 0.72), 0.016, "jv_gunmetal_salvage", segs=8, bucket="smooth")
        else:
            # Hanging woven tool pouch & salvaged heat-fin core
            self.burlap_cargo_sack((ax, ay, az - 0.82), radius=0.14, height=0.38, mat="jv_burlap_cloth", seed=seed, segs=12)
            self.ring((ax, ay, az - 0.44), 0.09, 0.06, 0.03, "jv_brass_fittings", segs=10, bucket="mech")

    def scrap_engine_chunk(
        self,
        center: tuple[float, float, float],
        scale: float = 1.0,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Detailed salvaged starship turbine/engine junk piece for troughs, benches & piles."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        self.cylinder((0.0, 0.0, 0.0), 0.16 * scale, 0.42 * scale, "jv_gunmetal_salvage", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        self.ring((0.18 * scale, 0.0, 0.0), 0.20 * scale, 0.13 * scale, 0.05 * scale, "jv_corrugated_rust", segs=14, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        self.ring((-0.16 * scale, 0.0, 0.0), 0.19 * scale, 0.12 * scale, 0.05 * scale, "jv_brass_fittings", segs=14, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        for i in range(6):
            a = 2.0 * math.pi * i / 6
            self.box((0.0, math.cos(a) * 0.17 * scale, math.sin(a) * 0.17 * scale), (0.30 * scale, 0.025 * scale, 0.045 * scale), "jv_steel_weathered", bucket="mech", rot=(a, 0.0, 0.0))
        self.pop_xform()

    def build_and_finish(self, mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
        """Evaluates all buckets into one unified multi-material Blender 5.2.1 mesh with box UVs."""
        objs: list[bpy.types.Object] = []
        for bucket, bm in self.buckets.items():
            if len(bm.verts) == 0:
                bm.free()
                continue
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
            bm.to_mesh(mesh)
            bm.free()

            for slot_name in JV_SLOTS:
                mesh.materials.append(mats[slot_name])

            obj = bpy.data.objects.new(mesh.name, mesh)
            bpy.context.scene.collection.objects.link(obj)

            b_width, b_segs, angle_deg, subd_lvl = JV_BUCKETS[bucket]
            if subd_lvl > 0:
                sub = obj.modifiers.new("Subsurf", "SUBSURF")
                sub.levels = subd_lvl
                sub.render_levels = subd_lvl
                sub.subdivision_type = "CATMULL_CLARK"
            elif b_width > 0.0 and b_segs > 0:
                bev = obj.modifiers.new("Bevel", "BEVEL")
                bev.width = b_width
                bev.segments = b_segs
                bev.limit_method = "ANGLE"
                bev.angle_limit = math.radians(angle_deg)
                bev.harden_normals = False
                bev.use_clamp_overlap = True

            dg = bpy.context.evaluated_depsgraph_get()
            eval_obj = obj.evaluated_get(dg)
            eval_mesh = bpy.data.meshes.new_from_object(eval_obj)
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.meshes.remove(mesh)

            # Box-projected UVs (1m = 0.5 UV) for clean UE 5.8 PBR tiling
            bm_uv = bmesh.new()
            bm_uv.from_mesh(eval_mesh)
            uv_layer = bm_uv.loops.layers.uv.verify()
            for f in bm_uv.faces:
                n = f.normal
                ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
                for lp in f.loops:
                    co = lp.vert.co
                    if az >= ax and az >= ay:
                        lp[uv_layer].uv = (co.x * 0.5, co.y * 0.5)
                    elif ax >= ay:
                        lp[uv_layer].uv = (co.y * 0.5, co.z * 0.5)
                    else:
                        lp[uv_layer].uv = (co.x * 0.5, co.z * 0.5)
            bm_uv.to_mesh(eval_mesh)
            bm_uv.free()

            eval_mesh.polygons.foreach_set("use_smooth", [True] * len(eval_mesh.polygons))
            sharp_deg = angle_deg if b_width == 0.0 else max(angle_deg, 42.0)
            if hasattr(eval_mesh, "set_sharp_from_angle"):
                eval_mesh.set_sharp_from_angle(angle=math.radians(sharp_deg))

            out_obj = bpy.data.objects.new(f"{self.name}_{bucket}", eval_mesh)
            bpy.context.scene.collection.objects.link(out_obj)
            objs.append(out_obj)

        if not objs:
            raise RuntimeError(f"JakkuVillageBuilder('{self.name}') produced 0 geometry")

        # Join all evaluated buckets into one unified mesh
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1:
            bpy.ops.object.join()
        final_obj = bpy.context.view_layer.objects.active
        final_mesh = final_obj.data
        final_mesh.name = self.name

        # Clamp any tiny sub-millimeter negative vertex drift & enforce flush z_min == 0.000
        bm_z = bmesh.new()
        bm_z.from_mesh(final_mesh)
        if bm_z.verts:
            z_min = min(v.co.z for v in bm_z.verts)
            if abs(z_min) > 1e-4:
                for v in bm_z.verts:
                    v.co.z -= z_min
                bm_z.to_mesh(final_mesh)
        bm_z.free()

        # Compact unused material slots cleanly (Blender 5.2.1 foreach_get/foreach_set safe)
        n_polys = len(final_mesh.polygons)
        used_indices: set[int] = set()
        if n_polys > 0:
            mat_arr = [0] * n_polys
            final_mesh.polygons.foreach_get("material_index", mat_arr)
            used_indices = set(mat_arr)
            old_to_new: dict[int, int] = {}
            kept_slots: list[str] = []
            for old_idx in sorted(used_indices):
                if 0 <= old_idx < len(JV_SLOTS):
                    old_to_new[old_idx] = len(kept_slots)
                    kept_slots.append(JV_SLOTS[old_idx])
            remapped = [old_to_new.get(idx, 0) for idx in mat_arr]
            final_mesh.materials.clear()
            for sn in kept_slots:
                final_mesh.materials.append(mats[sn])
            final_mesh.polygons.foreach_set("material_index", remapped)
            final_mesh["mk_slot_keys"] = json.dumps(kept_slots)
        else:
            final_mesh["mk_slot_keys"] = json.dumps([])

        bpy.data.objects.remove(final_obj, do_unlink=True)
        return final_mesh


# ===========================================================================
# 5. All 14 AAA Tier-3 Jakku Village & Frontier Homestead Asset Builders
# ===========================================================================

# ---------------------------------------------------------------------------
# 1. jv_tarp_pavilion_market_8m (Hero — matches center-right Jakku photo!)
# ---------------------------------------------------------------------------
def build_jv_tarp_pavilion_market_8m(b: JakkuVillageBuilder) -> None:
    """Multi-pole radial sagging sun-tarp pavilion over cluttered scrap-dealer stalls, ribbed
    water drums, stacked burlap sacks & hanging salvage (directly inspired by Jakku photo)."""
    pal = JV_TIER3_PALETTE
    # 8-bay striped sun-bleached + charcoal + sand + ochre sagging radial tarp canopy
    eave_pts = b.radial_tarp_canopy(
        center=(0.0, 0.0, 0.0),
        radius_x=3.95, radius_y=3.85, crown_h=1.18, eave_z=2.68,
        n_bays=8, sag=0.30, scallop=0.24, nr=11, na=9,
        panel_mats=(
            "jv_tarp_sunbleached_canvas",
            "jv_tarp_sand_canvas",
            "jv_tarp_charcoal_canvas",
            "jv_tarp_sunbleached_canvas",
            "jv_canvas_ochre",
            "jv_tarp_charcoal_canvas",
            "jv_tarp_sunbleached_canvas",
            "jv_tarp_sand_canvas",
        ),
        seed=1.4, add_poles=True, add_guys=True, add_collider=True,
    )
    # Central crooked master ridge mast positioned slightly rear of center so front walk aisle is wide open!
    b.crooked_lashed_pole((0.0, 0.55, 0.0), (0.04, 0.42, 4.18), r_bot=0.088, r_top=0.052, bend=0.07, seed=3.2, lash_fracs=(0.45, 0.82))
    b.sphere((0.0, 0.55, 0.05), (0.34, 0.34, 0.05), "jv_desert_dirt_berm", u_segs=14, v_segs=8, bucket="smooth")
    b.collider.box((0.0, 0.55, 1.5), (0.26, 0.26, 3.0))

    # Perimeter cross-bracing tie beams connecting upper pole joints (leaving >=2.3m walk headroom!)
    for i in range(len(eave_pts)):
        p0 = Vector(eave_pts[i]) - Vector((0.0, 0.0, 0.24))
        p1 = Vector(eave_pts[(i + 1) % len(eave_pts)]) - Vector((0.0, 0.0, 0.24))
        b.crooked_lashed_pole(tuple(p0), tuple(p1), r_bot=0.030, r_top=0.028, bend=0.04, seed=10.0 + i, segs_len=6, ring_segs=8, lash_fracs=())

    # Hanging salvage clutter & warm amber caged lanterns in the deep shade beneath the canopy
    for i, ep in enumerate(eave_pts):
        v = Vector(ep) * 0.72
        v.z = ep[2] - 0.16
        if i in (0, 3, 6):
            b.caged_amber_lantern(tuple(v), drop_len=0.42, scale=1.05)
        else:
            b.hanging_scavenger_junk(tuple(v), seed=2.1 + i * 0.7)

    # Rear-right & rear-left scrap dealer timber counters (keeping central front-to-back aisle wide open!)
    for sgn, cx in ((-1.0, -1.75), (1.0, 1.80)):
        # Rickety plank table on salvaged drum & pipe legs
        b.box((cx, 0.85, 0.86), (1.85, 0.78, 0.065), "jv_weathered_timber", bucket="plate", rot=(0.0, 0.0, sgn * 0.12))
        b.box((cx, 0.85, 0.36), (1.70, 0.64, 0.045), "jv_grate_salvage", bucket="plate", rot=(0.0, 0.0, sgn * 0.12))
        for dx in (-0.78, 0.78):
            for dy in (-0.30, 0.30):
                b.tube((cx + dx, 0.85 + dy, 0.0), (cx + dx, 0.85 + dy, 0.84), 0.032, "jv_steel_weathered", segs=8, bucket="smooth")
        b.collider.box((cx, 0.85, 0.45), (1.90, 0.85, 0.90), rot=(0.0, 0.0, sgn * 0.12))
        # Clutter atop counter: scrap engine parts, jerrycans, tools & Tier-3 mechanical parts
        b.scrap_engine_chunk((cx - 0.38, 0.82, 1.04), scale=0.88, rot=(0.15, 0.0, sgn * 0.6))
        b.jerrycan((cx + 0.45, 0.92, 0.89), scale=0.86, rot_z=sgn * 0.4, mat="jv_paint_amber" if sgn < 0 else "jv_scrap_teal")
        t3.add_cable_gland_junction_box(
            b, (cx + 0.05, 0.62, 1.02), width=0.34, height=0.28, depth=0.14, glands_bottom=2, glands_side=1,
            box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass", led_mat="emi_warm", palette=pal,
        )

    # Iconic Jakku tall ribbed desert water drums clustered at right-front edge (matching photo!)
    drum_spots = [
        (2.45, -1.15, 0.33, 1.02, "jv_steel_weathered"),
        (1.78, -1.48, 0.31, 0.94, "jv_corrugated_rust"),
        (2.22, -1.85, 0.30, 0.92, "jv_salvage_hull_light"),
        (-2.35, -1.20, 0.32, 0.98, "jv_steel_weathered"),
        (-1.85, -1.62, 0.29, 0.88, "jv_crate_olive"),
    ]
    for dx, dy, dr, dh, dmat in drum_spots:
        b.ribbed_water_drum((dx, dy, 0.0), radius=dr, height=dh, mat=dmat)
        b.collider.box((dx, dy, dh * 0.5), (dr * 2.1, dr * 2.1, dh))

    # Clustered burlap cargo sacks & strapped crates flanking the shade perimeter
    sack_spots = [
        (-2.55, 0.25, 0.36, 0.86, (0.05, -0.04), 0.4),
        (-2.12, 0.68, 0.34, 0.80, (-0.04, 0.05), 1.8),
        (-2.68, -0.42, 0.32, 0.74, (0.06, 0.02), 2.7),
        (2.58, 0.32, 0.35, 0.84, (-0.05, 0.03), 3.4),
        (2.15, 0.82, 0.33, 0.76, (0.04, -0.05), 4.1),
        (0.55, 2.25, 0.36, 0.86, (-0.04, -0.05), 5.0),
        (-0.35, 2.38, 0.34, 0.82, (0.05, -0.04), 6.2),
    ]
    for sx, sy, sr, sh, sl, sd in sack_spots:
        b.burlap_cargo_sack((sx, sy, 0.0), radius=sr, height=sh, lean=sl, seed=sd)

    b.desert_crate((-1.15, 2.18, 0.0), (0.92, 0.62, 0.56), rot_z=0.18, body_mat="jv_crate_olive")
    b.desert_crate((1.35, 2.10, 0.0), (0.86, 0.58, 0.52), rot_z=-0.24, body_mat="jv_paint_amber")
    b.desert_crate((1.30, 2.08, 0.52), (0.68, 0.46, 0.42), rot_z=-0.08, body_mat="jv_salvage_hull_light")

    # Tier-3 salvaged condenser manifold & braided hoses coiled around master pole base
    t3.add_flanged_pipe_elbow_manifold(
        b, (0.35, 0.25, 0.55), pipe_r=0.08, bend_r=0.18, angle_deg=90.0, bolt_count=6,
        pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (0.48, 0.15, 0.76), radius=0.14, spokes=4, stem_h=0.12, rot=(math.pi * 0.5, 0.0, 0.4),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (0.18, 0.12, 0.35), (0.85, 0.45, 0.22), (1.55, -0.35, 0.14), (1.88, -1.25, 0.10),
        radius=0.026, strands=3, segs=14, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="brass", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )


# ---------------------------------------------------------------------------
# 2. jv_low_hoop_tent_storage_6m (Hero — matches foreground-left Jakku photo!)
# ---------------------------------------------------------------------------
def build_jv_low_hoop_tent_storage_6m(b: JakkuVillageBuilder) -> None:
    """Low curved hoop-frame dark-canvas shade tent packed underneath with wrapped burlap cargo
    sacks & barrels, plus lashed diagonal pole stake — matching foreground-left of Jakku photo."""
    pal = JV_TIER3_PALETTE
    b.hoop_arch_tent_canopy(
        center=(0.0, 0.0, 0.0),
        width=5.6, depth=4.1, height=2.12,
        n_ribs=6, arc_segs=38, len_segs_per_bay=10,
        sag=0.095, thick=0.022,
        main_mat="jv_tarp_charcoal_canvas",
        patch_mat="jv_tarp_sunbleached_canvas",
        rib_mat="jv_steel_weathered",
    )
    # Stitched overlapping sun-bleached canvas repair patch & rope lashing bands over crown
    b.catenary_cloth(
        width=2.15, depth=1.65, sag_x=0.08, sag_y=0.06, slope_z=-0.22,
        ripple_amp=0.020, thick=0.016, nx=20, ny=16,
        center=(-0.65, -0.35, 2.04), rot=(0.08, -0.14, 0.05),
        mat="jv_tarp_sand_canvas", scallop_x=0.06,
    )
    b.catenary_cloth(
        width=1.55, depth=1.45, sag_x=0.07, sag_y=0.05, slope_z=-0.18,
        ripple_amp=0.018, thick=0.016, nx=16, ny=12,
        center=(1.15, 0.45, 1.82), rot=(0.12, 0.24, -0.06),
        mat="jv_canvas_ochre", scallop_x=0.05,
    )

    # Distinctive lashed diagonal pole bracing the right front arch down into the sand (Jakku photo!)
    b.crooked_lashed_pole((2.65, -2.02, 0.0), (2.22, -1.88, 1.72), r_bot=0.044, r_top=0.032, bend=0.05, seed=2.2, lash_fracs=(0.75,))
    b.crooked_lashed_pole((3.22, -2.28, 0.0), (2.34, -1.94, 1.38), r_bot=0.034, r_top=0.026, bend=0.04, seed=4.5, lash_fracs=(0.82,))
    # Guy-ropes staking the tent flanks & rear down into sand
    b.guy_rope_and_stake((-2.55, -1.65, 0.72), (-3.35, -2.10, 0.0), sag=0.05)
    b.guy_rope_and_stake((2.58, -1.55, 0.76), (3.42, -1.95, 0.0), sag=0.05)
    b.guy_rope_and_stake((-2.40, 1.55, 0.65), (-3.25, 2.20, 0.0), sag=0.06)
    b.guy_rope_and_stake((2.40, 1.55, 0.65), (3.25, 2.20, 0.0), sag=0.06)

    # Packed cargo inside the deep cool shade under the low hoop arch: 13 large tied burlap sacks!
    sacks = [
        (-1.42, -0.75, 0.42, 1.02, (0.04, 0.05), 1.1),
        (-0.72, -0.62, 0.44, 1.08, (-0.05, 0.04), 2.3),
        (0.08, -0.58, 0.40, 0.96, (0.06, -0.04), 3.7),
        (-1.12, 0.15, 0.45, 1.12, (0.03, -0.05), 4.5),
        (-0.32, 0.25, 0.46, 1.16, (-0.06, 0.03), 5.2),
        (0.48, 0.20, 0.42, 1.04, (0.04, 0.04), 6.1),
        (1.22, 0.10, 0.38, 0.92, (-0.05, -0.03), 7.0),
        (-1.55, 0.92, 0.38, 0.88, (0.05, -0.04), 8.2),
        (-0.75, 1.02, 0.41, 0.96, (-0.04, -0.05), 9.1),
        (0.12, 1.05, 0.40, 0.94, (0.03, -0.04), 10.4),
        (0.95, 0.95, 0.38, 0.88, (-0.05, -0.04), 11.2),
        # Stacked upper burlap sacks nestled on top of the inner row
        (-0.72, 0.18, 0.34, 0.68, (0.06, 0.02), 12.6),
        (0.10, 0.24, 0.32, 0.64, (-0.05, -0.03), 13.8),
    ]
    for idx, (sx, sy, sr, sh, sl, sd) in enumerate(sacks):
        sz = 0.86 if idx >= 11 else 0.0
        smat = "jv_burlap_cloth" if idx % 3 != 0 else "jv_tarp_sand_canvas"
        b.burlap_cargo_sack((sx, sy, sz), radius=sr, height=sh, lean=sl, seed=sd, mat=smat, segs=24, n_rings=15)

    # Ribbed water barrels, woven salvage basket & extra bundled sacks at right flank (matching photo!)
    b.ribbed_water_drum((1.42, -0.88, 0.0), radius=0.32, height=0.94, mat="jv_steel_weathered", segs=28)
    b.ribbed_water_drum((1.95, -0.42, 0.0), radius=0.30, height=0.88, mat="jv_corrugated_rust", segs=28)
    b.ribbed_water_drum((2.82, -0.92, 0.0), radius=0.34, height=0.96, mat="jv_tarp_charcoal_canvas", segs=28)
    b.burlap_cargo_sack((3.12, -1.48, 0.0), radius=0.34, height=0.78, lean=(-0.05, 0.04), seed=15.1, segs=24, n_rings=14)
    b.burlap_cargo_sack((-2.85, -1.42, 0.0), radius=0.32, height=0.74, lean=(0.06, 0.03), seed=16.4, segs=24, n_rings=14)
    b.scrap_engine_chunk((-1.82, -1.32, 0.22), scale=0.82, rot=(0.25, 0.15, 0.72))

    # Strapped cargo crates, timber dunnage planks & Tier-3 tie-down hardware at front threshold
    for px in (-1.35, -0.45, 0.45, 1.35):
        b.box((px, -1.35, 0.03), (0.78, 0.24, 0.06), "jv_weathered_timber", bucket="plate", rot=(0.0, 0.0, 0.06 * px))
    b.desert_crate((0.78, -1.05, 0.0), (0.72, 0.52, 0.46), rot_z=-0.22, body_mat="jv_crate_olive")
    b.jerrycan((0.68, -1.02, 0.46), scale=0.84, rot_z=0.35, mat="jv_paint_amber")
    b.jerrycan((1.05, -1.18, 0.0), scale=0.92, rot_z=-0.52, mat="jv_scrap_teal")
    b.caged_amber_lantern((0.0, -1.72, 1.98), drop_len=0.28, scale=0.88)

    t3.add_corrugated_ribbed_sheet_panel(
        b, (-2.12, -1.08, 0.62), width=1.18, height=0.82, depth=0.05, ribs=7,
        rot=(0.0, math.radians(18), math.radians(78)),
        sheet_mat="hull", frame_mat="gunmetal", rivet_mat="brass", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (1.42, -0.88, 0.92), (1.72, -1.35, 0.55), (1.15, -1.55, 0.16), (0.45, -1.48, 0.08),
        radius=0.024, strands=2, segs=14, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="brass", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )

    # Clean collider around the packed tent shell & interior cargo block
    b.collider.box((0.0, 0.35, 0.95), (5.2, 3.4, 1.90))
    b.collider.box((2.75, -1.05, 0.48), (1.0, 1.1, 0.96))


# ---------------------------------------------------------------------------
# 3. jv_scrap_trough_bin_4m (Medium — matches foreground-center Jakku photo!)
# ---------------------------------------------------------------------------
def build_jv_scrap_trough_bin_4m(b: JakkuVillageBuilder) -> None:
    """Weathered pale dusty ribbed salvage trough/bin overflowing with dark rusted engine scrap,
    conduit, plates & flanking burlap sacks — directly matching foreground-center of Jakku photo."""
    pal = JV_TIER3_PALETTE
    bm = b._bm("smooth")

    # Sculpted rounded-bow trapezoidal salvaged hull trough (thickened outer + inner basin shell)
    n_u = 48
    n_v = 18
    z_bot, z_top = 0.04, 0.96
    outer_g, inner_g = [], []
    for iv in range(n_v + 1):
        tv = iv / n_v
        z = z_bot + (z_top - z_bot) * tv
        # Rounded bathtub/hull flare outward toward top rim
        flare = 0.72 + 0.28 * (tv ** 0.75)
        rx = 1.48 * flare
        ry = 0.78 * flare
        ro, ri = [], []
        for iu in range(n_u):
            a = 2.0 * math.pi * iu / n_u
            ca, sa = math.cos(a), math.sin(a)
            # Superellipse rounded-trough planform (p=2.6: curved ends like Jakku photo!)
            ex = math.copysign(abs(ca) ** 0.78, ca) * rx
            ey = math.copysign(abs(sa) ** 0.78, sa) * ry
            ro.append(bm.verts.new(b.xform @ Vector((ex, ey, z))))
            ri.append(bm.verts.new(b.xform @ Vector((ex * 0.91, ey * 0.87, max(z_bot + 0.07, z)))))
        outer_g.append(ro)
        inner_g.append(ri)

    faces = []
    for iv in range(n_v):
        for iu in range(n_u):
            jn = (iu + 1) % n_u
            try:
                faces.append(bm.faces.new([outer_g[iv][iu], outer_g[iv][jn], outer_g[iv + 1][jn], outer_g[iv + 1][iu]]))
                faces.append(bm.faces.new([inner_g[iv][iu], inner_g[iv + 1][iu], inner_g[iv + 1][jn], inner_g[iv][jn]]))
            except ValueError:
                pass
    # Thick rolled lip rim + solid bottom floor
    for iu in range(n_u):
        jn = (iu + 1) % n_u
        try:
            faces.append(bm.faces.new([outer_g[n_v][iu], outer_g[n_v][jn], inner_g[n_v][jn], inner_g[n_v][iu]]))
        except ValueError:
            pass
    try:
        faces.append(bm.faces.new(list(reversed(outer_g[0]))))
        faces.append(bm.faces.new(inner_g[0]))
    except ValueError:
        pass
    b._tag(faces, "jv_salvage_hull_light")

    # Grounded twin skid runners underneath trough (flush at z=0.0!)
    for sy in (-0.42, 0.42):
        b.box((0.0, sy, 0.03), (2.25, 0.14, 0.06), "jv_steel_weathered", bucket="heavy")

    # Iconic vertical stiffening exterior ribs along front & back walls (exact Jakku photo feature!)
    for sy in (-1.0, 1.0):
        for rx in (-0.98, -0.62, -0.26, 0.10, 0.46, 0.82, 1.12):
            b.tapered_prism(
                [(-0.045, -0.05), (0.045, -0.05), (0.045, 0.05), (-0.045, 0.05)],
                [(-0.038, -0.10), (0.038, -0.10), (0.038, 0.10), (-0.038, 0.10)],
                0.04, 0.94,
                mat="jv_salvage_hull_light", bucket="plate",
                center=(rx, sy * 0.68, 0.0),
            )
    # Rolled steel rim rail around top lip with tie-down bolts
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * 0.78, 0.97), (2.55, 0.085, 0.065), "jv_steel_weathered", bucket="plate")
    b.ring((-1.26, 0.0, 0.97), 0.78, 0.68, 0.06, "jv_steel_weathered", segs=18, bucket="mech")
    b.ring((1.26, 0.0, 0.97), 0.78, 0.68, 0.06, "jv_steel_weathered", segs=18, bucket="mech")

    # Mound of dark rusted salvage scrap overflowing above the rim!
    b.sphere((0.0, 0.0, 0.88), (1.28, 0.64, 0.36), "jv_gunmetal_salvage", u_segs=36, v_segs=22, bucket="smooth")
    b.sphere((-0.35, 0.08, 0.98), (0.72, 0.46, 0.28), "jv_corrugated_rust", u_segs=28, v_segs=18, bucket="smooth")
    b.sphere((0.46, -0.06, 0.96), (0.68, 0.44, 0.26), "jv_steel_weathered", u_segs=28, v_segs=18, bucket="smooth")

    # Detailed protruding scrap turbine chunks, bent pipes, corrugated shards, flywheel gear & Tier-3 parts
    chunks = [
        ((-0.72, -0.18, 1.12), 0.78, (0.35, 0.42, 0.55)),
        ((-0.08, 0.12, 1.20), 0.88, (-0.28, 0.55, 1.25)),
        ((0.58, -0.08, 1.16), 0.82, (0.45, -0.35, 2.10)),
        ((1.02, 0.14, 1.06), 0.66, (-0.40, 0.25, 0.85)),
        ((-1.08, 0.12, 1.04), 0.64, (0.25, -0.50, 1.75)),
        ((-0.32, 0.28, 1.14), 0.72, (0.62, 0.18, -0.75)),
        ((0.26, -0.26, 1.15), 0.70, (-0.32, -0.45, 0.45)),
    ]
    for pos, sc, rt in chunks:
        b.scrap_engine_chunk(pos, scale=sc, rot=rt)
    # Corrugated torn hull-sheet shards & tangled hose coils jammed into the scrap heap
    b.corrugated_sheet(0.95, 0.58, wave_amp=0.022, center=(-0.48, 0.06, 1.16), rot=(math.radians(68), 0.22, 0.35), mat="jv_corrugated_rust", dent_seed=3.1)
    b.corrugated_sheet(0.86, 0.54, wave_amp=0.022, center=(0.48, 0.10, 1.18), rot=(math.radians(74), -0.28, -0.42), mat="jv_steel_weathered", dent_seed=6.8)
    for k in range(5):
        b.ring((-0.12 + k * 0.12, -0.18 + (k % 2) * 0.24, 1.16 + 0.03 * k), 0.24, 0.18, 0.04, "jv_brass_fittings" if k % 2 else "jv_rubber_hose", segs=22, bucket="smooth", rot=(0.45 * k, 0.35, k))
    t3.add_rotary_handwheel_valve(
        b, (-0.82, -0.28, 1.18), radius=0.14, spokes=5, stem_h=0.12, rot=(0.6, 0.3, 0.4),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
    )
    t3.add_flanged_pipe_elbow_manifold(
        b, (-0.18, -0.32, 1.18), pipe_r=0.055, bend_r=0.13, angle_deg=90.0, bolt_count=6,
        rot=(0.3, -0.4, 0.8), pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (0.92, 0.28, 1.14), (0.35, 0.65, 1.24), (-0.42, 0.72, 0.82), (-0.98, 0.78, 0.22),
        radius=0.022, strands=3, segs=18, ring_segs=10, n_clamps=4,
        hose_mat="rubber", braid_mat="brass", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )

    # Protruding salvaged pipes, cooling fins, louver vents & braided hoses poking over rim
    pipe_pairs = [
        ((-0.95, 0.15, 0.95), (-1.58, 0.26, 1.24), "jv_corrugated_rust"),
        ((0.45, -0.22, 0.98), (1.32, -0.44, 1.28), "jv_brass_fittings"),
        ((-0.18, -0.25, 1.02), (0.35, -0.62, 1.32), "jv_steel_weathered"),
        ((0.12, 0.24, 1.04), (-0.42, 0.64, 1.26), "jv_gunmetal_salvage"),
    ]
    for p0, p1, pm in pipe_pairs:
        b.tube(p0, p1, 0.038, pm, segs=10, bucket="smooth")
    t3.add_cooling_fin_heatsink_block(
        b, (-0.38, -0.22, 1.18), width=0.46, depth=0.34, height=0.22, fin_count=10,
        rot=(0.35, -0.22, 0.5), fin_mat="frame", base_mat="gunmetal", pipe_mat="brass", clamp_mat="brass", palette=pal,
    )
    t3.add_angled_louver_vent_grille(
        b, (0.36, 0.22, 1.16), width=0.52, height=0.34, depth=0.07, blade_count=6,
        rot=(math.radians(52), 0.18, -0.4), frame_mat="gunmetal", blade_mat="hull", plenum_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_flanged_pipe_elbow_manifold(
        b, (0.85, -0.18, 1.12), pipe_r=0.06, bend_r=0.14, angle_deg=90.0, bolt_count=6,
        pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (-0.65, -0.35, 1.15), (-0.15, -0.68, 1.26), (0.42, -0.78, 0.92), (0.68, -0.88, 0.26),
        radius=0.022, strands=3, segs=14, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="brass", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )

    # Flanking tied burlap sacks, ribbed water barrel & ground sand mound seated beside the trough (matching photo!)
    b.burlap_cargo_sack((-1.62, -0.38, 0.0), radius=0.30, height=0.72, lean=(0.06, 0.02), seed=3.1, segs=26, n_rings=16)
    b.burlap_cargo_sack((-1.42, 0.28, 0.0), radius=0.32, height=0.78, lean=(0.04, -0.05), seed=4.8, segs=26, n_rings=16)
    b.burlap_cargo_sack((-1.88, 0.06, 0.0), radius=0.28, height=0.66, lean=(0.05, 0.03), seed=6.3, segs=24, n_rings=14)
    b.ribbed_water_drum((1.64, 0.34, 0.0), radius=0.28, height=0.84, mat="jv_steel_weathered", segs=28)
    b.jerrycan((1.62, -0.32, 0.0), scale=0.92, rot_z=-0.45, mat="jv_paint_amber")
    b.sphere((0.0, 0.0, 0.03), (1.85, 1.05, 0.03), "jv_desert_dirt_berm", u_segs=26, v_segs=10, bucket="smooth")


# ---------------------------------------------------------------------------
# 4. jv_tarp_canopy_cluster_12m (Hero — overlapping triple-tarp bazaar cluster!)
# ---------------------------------------------------------------------------
def build_jv_tarp_canopy_cluster_12m(b: JakkuVillageBuilder) -> None:
    """Overlapping triple-tarp scavenger bazaar shade cluster with crooked lashed poles poking
    above scalloped hems, taut guy-lines, hanging caged lanterns & stacked market wares."""
    pal = JV_TIER3_PALETTE
    # Three staggered overlapping radial sun-tarp canopies at varied heights (creating the iconic Jakku skyline!)
    pavilions = [
        ((-2.95, 0.35, 0.0), 3.35, 3.25, 1.08, 2.58, 7, 1.2,
         ("jv_tarp_sunbleached_canvas", "jv_tarp_sand_canvas", "jv_tarp_charcoal_canvas", "jv_tarp_sunbleached_canvas", "jv_canvas_ochre", "jv_tarp_sand_canvas", "jv_tarp_charcoal_canvas")),
        ((0.45, -0.45, 0.0), 3.65, 3.45, 1.24, 2.86, 8, 3.7,
         ("jv_tarp_charcoal_canvas", "jv_tarp_sunbleached_canvas", "jv_tarp_sand_canvas", "jv_tarp_sunbleached_canvas", "jv_tarp_charcoal_canvas", "jv_canvas_ochre", "jv_tarp_sunbleached_canvas", "jv_tarp_sand_canvas")),
        ((3.55, 0.45, 0.0), 3.15, 3.05, 0.96, 2.48, 7, 6.4,
         ("jv_tarp_sand_canvas", "jv_tarp_sunbleached_canvas", "jv_canvas_ochre", "jv_tarp_charcoal_canvas", "jv_tarp_sunbleached_canvas", "jv_tarp_sand_canvas", "jv_tarp_charcoal_canvas")),
    ]
    all_eaves: list[tuple[float, float, float]] = []
    for ctr, rx, ry, ch, ez, nb, sd, pmats in pavilions:
        pts = b.radial_tarp_canopy(
            center=ctr, radius_x=rx, radius_y=ry, crown_h=ch, eave_z=ez,
            n_bays=nb, sag=0.26, scallop=0.20, nr=9, na=7,
            panel_mats=pmats, seed=sd, add_poles=True, add_guys=True, add_collider=True,
        )
        all_eaves.extend(pts)
        # Central crooked lashed mast for each pavilion
        b.crooked_lashed_pole((ctr[0], ctr[1], 0.0), (ctr[0] + 0.05, ctr[1] - 0.04, ez + ch + 0.55), r_bot=0.08, r_top=0.048, bend=0.06, seed=sd + 2.0)
        b.collider.box((ctr[0], ctr[1], 1.4), (0.24, 0.24, 2.8))

    # Overhead festoon rope spanning between the three bazaar hubs with warm hanging lanterns & pennants
    festoon = [Vector((-2.95, 0.35, 3.05)), Vector((-1.25, -0.05, 2.74)), Vector((0.45, -0.45, 3.24)), Vector((2.05, 0.0, 2.72)), Vector((3.55, 0.45, 2.95))]
    b.sweep_polyline(festoon, 0.014, ring_segs=8, mat="jv_hemp_braided_rope", bucket="smooth")
    for lx, ly, lz in ((-1.35, -0.08, 2.74), (0.45, -1.85, 2.80), (2.10, 0.05, 2.72), (-3.15, -1.45, 2.52)):
        b.caged_amber_lantern((lx, ly, lz), drop_len=0.38, scale=1.0)

    # Hanging tools & hoses tucked beneath canopy spokes
    for idx in range(0, len(all_eaves), 3):
        ep = all_eaves[idx]
        b.hanging_scavenger_junk((ep[0] * 0.84, ep[1] * 0.84, ep[2] - 0.14), seed=1.3 + idx)

    # Ground-level bazaar wares clustered around mast bases (leaving a broad 2.4m+ central walk aisle!)
    for dx, dy, dmat in ((-3.45, 1.35, "jv_steel_weathered"), (-2.75, 1.55, "jv_corrugated_rust"), (3.85, 1.42, "jv_salvage_hull_light"), (4.25, 0.88, "jv_steel_weathered"), (0.85, 1.85, "jv_crate_olive")):
        b.ribbed_water_drum((dx, dy, 0.0), radius=0.31, height=0.94, mat=dmat)
        b.collider.box((dx, dy, 0.47), (0.68, 0.68, 0.94))

    for sx, sy, sd in ((-3.65, -0.85, 1.1), (-3.18, -1.25, 2.4), (-1.95, 1.82, 3.2), (1.65, 1.78, 4.5), (3.15, 1.85, 5.1), (4.10, -0.95, 6.2), (3.65, -1.38, 7.3)):
        b.burlap_cargo_sack((sx, sy, 0.0), radius=0.35, height=0.84, lean=(0.04, -0.04), seed=sd)

    # Salvage trading stall table on the back edge of central pavilion
    b.box((0.45, 1.95, 0.86), (2.40, 0.82, 0.065), "jv_weathered_timber", bucket="plate")
    for dx in (-1.05, 0.0, 1.05):
        for dy in (-0.32, 0.32):
            b.tube((0.45 + dx, 1.95 + dy, 0.0), (0.45 + dx, 1.95 + dy, 0.84), 0.032, "jv_steel_weathered", segs=8, bucket="smooth")
    b.collider.box((0.45, 1.95, 0.45), (2.45, 0.88, 0.90))
    b.scrap_engine_chunk((0.05, 1.92, 1.04), scale=0.85, rot=(0.1, 0.2, 0.5))
    b.desert_crate((1.12, 1.95, 0.89), (0.62, 0.46, 0.38), rot_z=0.14, body_mat="jv_paint_amber")
    b.desert_crate((-0.95, 1.98, 0.0), (0.88, 0.62, 0.54), rot_z=-0.12, body_mat="jv_crate_olive")
    t3.add_corrugated_ribbed_sheet_panel(
        b, (0.45, 2.38, 1.38), width=2.25, height=1.18, depth=0.06, ribs=9,
        sheet_mat="hull", frame_mat="gunmetal", rivet_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (-2.65, 0.42, 0.92), radius=0.14, spokes=4, stem_h=0.12, rot=(math.pi * 0.5, 0.0, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
    )


# ---------------------------------------------------------------------------
# 5. jv_adobe_tarp_hut_enterable_8m (Hero — Enterable Mudbrick + Tarp Hut!)
# ---------------------------------------------------------------------------
def build_jv_adobe_tarp_hut_enterable_8m(b: JakkuVillageBuilder) -> None:
    """Poor weathered desert mudbrick/adobe hut with open timber-lintel enterable doorway,
    flush walkable interior floor, lashed front canvas veranda, rooftop junk & clean _c.glb."""
    pal = JV_TIER3_PALETTE
    # Walkable interior floor slab (flush at z=0.0..0.08, doorway at -Y x in [-0.95, +0.95])
    # Footprint of mudbrick room: x in [-2.85, +2.85], y in [-1.55, +2.85], wall thickness 0.42m
    b.box((0.0, 0.65, 0.04), (5.50, 4.20, 0.08), "jv_sandstone_base", bucket="heavy")
    b.collider.box((0.0, 0.65, 0.04), (5.50, 4.20, 0.08))

    # Grounded desert sand drift skirts hugging exterior wall bases
    b.box((-3.08, 0.65, 0.14), (0.44, 4.55, 0.28), "jv_desert_dirt_berm", bucket="heavy")
    b.box((3.08, 0.65, 0.14), (0.44, 4.55, 0.28), "jv_desert_dirt_berm", bucket="heavy")
    b.box((0.0, 3.06, 0.16), (6.20, 0.46, 0.32), "jv_desert_dirt_berm", bucket="heavy")

    # Battered mudbrick walls (slightly tapered organic adobe silhouette via tapered_prism!)
    wall_h = 3.15
    # Back wall (+Y)
    b.tapered_prism(
        [(-2.95, 2.40), (2.95, 2.40), (2.95, 2.90), (-2.95, 2.90)],
        [(-2.78, 2.48), (2.78, 2.48), (2.78, 2.86), (-2.78, 2.86)],
        0.0, wall_h, mat="jv_adobe_mudbrick", bucket="heavy",
    )
    b.collider.box((0.0, 2.66, wall_h * 0.5), (5.90, 0.46, wall_h))

    # Left (-X) & Right (+X) side walls
    for sgn in (-1.0, 1.0):
        x_in = sgn * 2.46
        x_out = sgn * 2.96
        xa, xb = (x_out, x_in) if sgn < 0 else (x_in, x_out)
        xa_t, xb_t = (sgn * 2.80, sgn * 2.44) if sgn < 0 else (sgn * 2.44, sgn * 2.80)
        b.tapered_prism(
            [(xa, -1.60), (xb, -1.60), (xb, 2.88), (xa, 2.88)],
            [(xa_t, -1.48), (xb_t, -1.48), (xb_t, 2.84), (xa_t, 2.84)],
            0.0, wall_h, mat="jv_adobe_mudbrick", bucket="heavy",
        )
        b.collider.box((sgn * 2.70, 0.65, wall_h * 0.5), (0.48, 4.45, wall_h))

    # Front wall (-Y) split around WIDE OPEN ENTERABLE DOORWAY (x in [-0.95, +0.95], height 2.38m!)
    for sgn in (-1.0, 1.0):
        x0 = sgn * 0.95
        x1 = sgn * 2.95
        xa, xb = min(x0, x1), max(x0, x1)
        b.box(((xa + xb) * 0.5, -1.40, wall_h * 0.5), (xb - xa, 0.44, wall_h), "jv_adobe_mudbrick", bucket="heavy")
        b.collider.box(((xa + xb) * 0.5, -1.40, wall_h * 0.5), (xb - xa, 0.44, wall_h))
    # Header above open doorway (z from 2.40 to 3.15 — zero obstruction below 2.40m!)
    b.box((0.0, -1.40, 2.78), (2.10, 0.46, 0.76), "jv_adobe_mudbrick", bucket="heavy")
    b.collider.box((0.0, -1.40, 2.78), (2.10, 0.46, 0.76))

    # Heavy cracked driftwood timber doorway lintel, jamb posts & recessed step threshold
    b.box((0.0, -1.42, 2.42), (2.38, 0.52, 0.16), "jv_weathered_timber", bucket="plate")
    for sgn in (-1.0, 1.0):
        b.box((sgn * 0.96, -1.42, 1.20), (0.14, 0.48, 2.36), "jv_weathered_timber", bucket="plate")
        b.box((sgn * 0.96, -1.66, 0.35), (0.18, 0.12, 0.68), "jv_sandstone_base", bucket="heavy")
    # Slatted wooden shutters flanking two small deep shadowed wall vents (100% opaque recess!)
    for sgn in (-1.0, 1.0):
        b.box((sgn * 1.95, -1.62, 1.65), (0.68, 0.14, 0.64), "jv_dark_recess", bucket="raw")
        b.box((sgn * 1.95, -1.66, 1.98), (0.82, 0.18, 0.09), "jv_weathered_timber", bucket="plate")
        b.box((sgn * 1.95, -1.66, 1.32), (0.82, 0.18, 0.09), "jv_weathered_timber", bucket="plate")
        for sl in range(4):
            b.box((sgn * 1.95, -1.65, 1.44 + sl * 0.14), (0.64, 0.05, 0.06), "jv_weathered_timber", bucket="mech", rot=(0.45, 0.0, 0.0))

    # Roof slab with protruding rough timber roof rafters (vigas!) + low battered adobe parapet
    b.box((0.0, 0.65, 3.24), (5.80, 4.46, 0.24), "jv_adobe_mudbrick", bucket="heavy")
    b.collider.box((0.0, 0.65, 3.24), (5.80, 4.46, 0.24))
    for rx in (-2.2, -1.32, -0.44, 0.44, 1.32, 2.2):
        b.crooked_lashed_pole((rx, -1.85, 3.12), (rx, 3.12, 3.12), r_bot=0.065, r_top=0.058, bend=0.03, seed=rx + 4.0, segs_len=6, ring_segs=8, mat="jv_bark_pole", lash_fracs=())
    # Parapet rim walls
    b.box((0.0, 2.76, 3.55), (5.68, 0.28, 0.42), "jv_adobe_mudbrick", bucket="heavy")
    b.box((-2.72, 0.65, 3.55), (0.28, 4.35, 0.42), "jv_adobe_mudbrick", bucket="heavy")
    b.box((2.72, 0.65, 3.55), (0.28, 4.35, 0.42), "jv_adobe_mudbrick", bucket="heavy")
    b.box((0.0, -1.48, 3.50), (5.68, 0.26, 0.34), "jv_adobe_mudbrick", bucket="heavy")

    # Rooftop scavenger moisture-condenser drums, sculpted adobe mud-dome vent, corrugated wind-scoop & solar junk
    b.lathe(
        [(1.22, 0.0), (1.16, 0.25), (0.98, 0.56), (0.68, 0.84), (0.34, 1.02), (0.04, 1.08)],
        center=(-0.35, 0.85, 3.34), segs=32, mat="jv_adobe_mudbrick", bucket="smooth", closed=False,
    )
    b.ribbed_water_drum((-1.78, 1.45, 3.36), radius=0.36, height=1.02, mat="jv_steel_weathered", segs=30)
    b.ribbed_water_drum((-1.72, 0.62, 3.36), radius=0.32, height=0.92, mat="jv_corrugated_rust", segs=28)
    b.corrugated_sheet(2.25, 1.02, wave_amp=0.025, center=(1.25, 1.68, 3.84), rot=(0.12, 0.0, -0.22), mat="jv_corrugated_rust")
    b.corrugated_sheet(1.85, 0.88, wave_amp=0.024, center=(1.82, 0.35, 3.74), rot=(0.08, 0.0, -1.35), mat="jv_salvage_hull_light", dent_seed=4.5)
    t3.add_flanged_pipe_elbow_manifold(
        b, (-1.10, 1.45, 3.72), pipe_r=0.075, bend_r=0.16, angle_deg=90.0, bolt_count=6,
        pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (-1.10, 1.08, 3.72), radius=0.14, spokes=5, stem_h=0.12, rot=(math.pi * 0.5, 0.0, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (-1.42, 1.45, 3.92), (-0.85, 1.85, 3.65), (0.35, 2.02, 3.55), (1.15, 1.65, 3.48),
        radius=0.026, strands=3, segs=18, ring_segs=10, n_clamps=4,
        hose_mat="rubber", braid_mat="brass", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_angled_louver_vent_grille(
        b, (0.0, 2.88, 2.15), width=1.15, height=0.58, depth=0.10, blade_count=7,
        frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="brass", palette=pal,
    )
    # Exterior lashed driftwood ladder leaning up right mudbrick wall to the roof
    for dy_l in (-0.28, 0.28):
        b.crooked_lashed_pole((3.48, 0.65 + dy_l, 0.0), (2.92, 0.65 + dy_l, 3.62), r_bot=0.036, r_top=0.030, bend=0.03, seed=dy_l + 5.0, lash_fracs=())
    for ir in range(9):
        tz = (ir + 0.5) / 9.0
        b.tube((3.48 - 0.56 * tz, 0.37, 3.62 * tz), (3.48 - 0.56 * tz, 0.93, 3.62 * tz), 0.024, "jv_weathered_timber", segs=10, bucket="smooth")

    # Lashed front sun-bleached canvas veranda awning stretching out to -Y = -3.95m (open walk-under!)
    b.catenary_cloth(
        width=5.65, depth=2.65, sag_x=0.22, sag_y=0.16, slope_z=-0.52,
        ripple_amp=0.028, thick=0.020, nx=36, ny=22,
        center=(0.0, -2.75, 2.78), mat="jv_tarp_sunbleached_canvas", scallop_x=0.16,
    )
    # Stitched darker repair patches + side sun-shade drape on veranda
    b.catenary_cloth(
        width=2.10, depth=1.35, sag_x=0.08, sag_y=0.06, slope_z=-0.26,
        ripple_amp=0.015, thick=0.016, nx=18, ny=12,
        center=(-1.35, -2.62, 2.80), mat="jv_canvas_ochre", scallop_x=0.05,
    )
    b.catenary_cloth(
        width=1.85, depth=1.45, sag_x=0.08, sag_y=0.06, slope_z=-0.24,
        ripple_amp=0.016, thick=0.016, nx=16, ny=12,
        center=(1.55, -2.92, 2.74), mat="jv_tarp_charcoal_canvas", scallop_x=0.06,
    )
    # Secondary side shade tarp rigged off left wall over stacked drums & sacks
    b.catenary_cloth(
        width=2.15, depth=3.45, sag_x=0.14, sag_y=0.12, slope_z=-0.42,
        ripple_amp=0.024, thick=0.018, nx=22, ny=20,
        center=(-3.85, 0.65, 2.38), rot=(0.0, math.radians(-16), 0.0),
        mat="jv_tarp_sand_canvas", scallop_x=0.12,
    )
    for py_s in (-0.95, 2.25):
        b.crooked_lashed_pole((-4.75, py_s, 0.0), (-4.68, py_s, 2.32), r_bot=0.044, r_top=0.030, bend=0.06, seed=py_s + 11.0, lash_fracs=(0.80,))
    b.ribbed_water_drum((-3.68, 0.25, 0.0), radius=0.31, height=0.92, mat="jv_corrugated_rust", segs=28)
    b.burlap_cargo_sack((-3.72, 1.15, 0.0), radius=0.35, height=0.82, lean=(0.05, -0.03), seed=9.1, segs=24, n_rings=14)
    b.burlap_cargo_sack((-3.88, -0.45, 0.0), radius=0.33, height=0.76, lean=(0.04, 0.04), seed=10.4, segs=24, n_rings=14)
    b.burlap_cargo_sack((2.28, -3.18, 0.0), radius=0.34, height=0.80, lean=(-0.05, 0.03), seed=11.8, segs=24, n_rings=14)
    b.hanging_scavenger_junk((-2.15, -3.15, 2.52), seed=3.4)
    b.hanging_scavenger_junk((2.15, -3.15, 2.52), seed=5.1)
    for px in (-2.75, -1.25, 1.25, 2.75):
        b.crooked_lashed_pole((px, -3.98, 0.0), (px * 0.98, -3.88, 2.92), r_bot=0.055, r_top=0.036, bend=0.07, seed=px + 8.0, lash_fracs=(0.76,))
        b.collider.box((px, -3.95, 1.3), (0.18, 0.18, 2.6))
        if abs(px) > 2.0:
            b.guy_rope_and_stake((px, -3.92, 2.52), (px + math.copysign(0.95, px), -4.62, 0.0), sag=0.07)
    b.crooked_lashed_pole((-2.85, -3.92, 2.48), (2.85, -3.92, 2.48), r_bot=0.034, r_top=0.034, bend=0.04, seed=5.5, lash_fracs=())
    b.caged_amber_lantern((1.15, -2.25, 2.72), drop_len=0.40, scale=0.95)

    # Porch clutter pushed to far left & right (clear doorway entry!)
    b.ribbed_water_drum((-2.25, -2.45, 0.0), radius=0.31, height=0.92, mat="jv_steel_weathered")
    b.burlap_cargo_sack((-2.18, -3.12, 0.0), radius=0.34, height=0.80, lean=(0.04, 0.04), seed=2.2)
    b.desert_crate((2.18, -2.48, 0.0), (0.84, 0.56, 0.50), rot_z=-0.16, body_mat="jv_crate_olive")
    b.jerrycan((2.12, -2.45, 0.50), scale=0.84, rot_z=0.3, mat="jv_paint_amber")

    # Walkable Interior Furnishing tucked along interior side/back walls (center floor completely clear!)
    # Woven sleeping mat + rolled bedroll against left interior wall
    b.box((-1.78, 1.45, 0.11), (1.05, 1.95, 0.06), "jv_tarp_sand_canvas", bucket="plate")
    b.cylinder((-1.78, 2.25, 0.22), 0.13, 0.96, "jv_canvas_ochre", segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    # Interior rough-plank shelf, supply crate & glowing interior lantern on right wall
    b.box((1.95, 1.20, 0.86), (0.72, 1.85, 0.06), "jv_weathered_timber", bucket="plate")
    for dy in (0.42, 1.98):
        b.tube((1.65, dy, 0.08), (1.65, dy, 0.84), 0.030, "jv_bark_pole", segs=8, bucket="smooth")
        b.tube((2.22, dy, 0.08), (2.22, dy, 0.84), 0.030, "jv_bark_pole", segs=8, bucket="smooth")
    b.desert_crate((1.92, 0.72, 0.89), (0.52, 0.44, 0.36), rot_z=0.1, body_mat="jv_salvage_hull_light")
    b.burlap_cargo_sack((1.88, 2.02, 0.08), radius=0.30, height=0.72, lean=(-0.04, -0.03), seed=7.4)
    b.caged_amber_lantern((0.0, 1.15, 3.12), drop_len=0.52, scale=0.92)


# ---------------------------------------------------------------------------
# 6. jv_salvage_shelter_shack_6m (Hero — Enterable Corrugated + Tarp Shack!)
# ---------------------------------------------------------------------------
def build_jv_salvage_shelter_shack_6m(b: JakkuVillageBuilder) -> None:
    """Corrugated salvaged hull-plate + draped patched tarp lean-to shack with wide enterable
    front opening, flush plank floor, interior bedroll/workbench clutter & clean _c.glb."""
    pal = JV_TIER3_PALETTE
    # Flush weathered driftwood floor platform (z=0.0..0.08)
    for ix in range(-4, 5):
        b.box((ix * 0.54, 0.35, 0.04), (0.50, 3.70, 0.08), "jv_weathered_timber", bucket="plate")
    b.collider.box((0.0, 0.35, 0.04), (4.85, 3.75, 0.08))

    # Structural corner & mid scrap-pipe framing posts
    posts = [
        (-2.38, -1.45, 2.82), (2.38, -1.45, 2.82),
        (-2.38, 2.15, 2.28), (0.0, 2.15, 2.28), (2.38, 2.15, 2.28),
        (-2.38, 0.35, 2.56), (2.38, 0.35, 2.56),
    ]
    for px, py, ph in posts:
        b.crooked_lashed_pole((px, py, 0.0), (px, py, ph + 0.32), r_bot=0.052, r_top=0.038, bend=0.04, seed=px + py + 3.0, mat="jv_steel_weathered")

    # Corrugated rusted hull-plate back wall (+Y) & side walls (-X, +X) with bolted salvage ribs
    b.corrugated_sheet(2.42, 2.28, wave_amp=0.028, center=(-1.18, 2.15, 1.14), mat="jv_corrugated_rust")
    b.corrugated_sheet(2.42, 2.28, wave_amp=0.028, center=(1.18, 2.15, 1.14), mat="jv_salvage_hull_light", dent_seed=4.2)
    b.collider.box((0.0, 2.15, 1.16), (4.85, 0.24, 2.32))

    # Left (-X) & Right (+X) walls with mixed corrugated rust + painted teal salvage sheet
    b.corrugated_sheet(3.62, 2.52, wave_amp=0.026, center=(-2.38, 0.35, 1.26), rot=(0.0, 0.0, math.pi * 0.5), mat="jv_corrugated_rust", dent_seed=2.1)
    b.corrugated_sheet(3.62, 2.52, wave_amp=0.026, center=(2.38, 0.35, 1.26), rot=(0.0, 0.0, -math.pi * 0.5), mat="jv_steel_weathered", dent_seed=5.4)
    b.collider.box((-2.38, 0.35, 1.32), (0.24, 3.68, 2.64))
    b.collider.box((2.38, 0.35, 1.32), (0.24, 3.68, 2.64))

    # Partial front windbreak wing on left ONLY (x in [-2.38, -1.05]), leaving WIDE 3.4m enterable opening!
    b.corrugated_sheet(1.36, 2.62, wave_amp=0.025, center=(-1.70, -1.45, 1.31), mat="jv_scrap_teal", dent_seed=7.7)
    b.collider.box((-1.70, -1.45, 1.34), (1.38, 0.22, 2.68))

    # Sloped corrugated metal roof + overlapping ragged sun-tarp draped over roof & extending forward as porch awning!
    b.corrugated_sheet(4.95, 3.95, wave_amp=0.030, center=(0.0, 0.38, 2.58), rot=(math.radians(98), 0.0, 0.0), mat="jv_corrugated_rust")
    b.collider.box((0.0, 0.38, 2.60), (5.0, 4.0, 0.22), rot=(math.radians(8), 0.0, 0.0))

    b.catenary_cloth(
        width=5.45, depth=4.85, sag_x=0.18, sag_y=0.14, slope_z=0.58,
        ripple_amp=0.028, thick=0.020, nx=24, ny=18,
        center=(0.0, -0.35, 2.74), mat="jv_tarp_sunbleached_canvas", scallop_x=0.14,
    )
    b.catenary_cloth(
        width=2.45, depth=2.10, sag_x=0.10, sag_y=0.08, slope_z=0.22,
        ripple_amp=0.018, thick=0.018, nx=14, ny=10,
        center=(1.35, -1.55, 2.94), mat="jv_tarp_charcoal_canvas", scallop_x=0.10,
    )
    # Front awning extension poles + guy-ropes
    for px in (-2.52, 2.52):
        b.crooked_lashed_pole((px, -2.75, 0.0), (px * 0.98, -2.68, 3.16), r_bot=0.050, r_top=0.032, bend=0.06, seed=px + 9.0, lash_fracs=(0.80,))
        b.collider.box((px, -2.72, 1.4), (0.18, 0.18, 2.8))
        b.guy_rope_and_stake((px, -2.70, 2.78), (px + math.copysign(0.82, px), -3.38, 0.0), sag=0.06)

    # Interior scrap workbench along back wall + bedroll on left + hanging lantern
    b.box((0.55, 1.62, 0.84), (2.20, 0.68, 0.06), "jv_weathered_timber", bucket="plate")
    for dx in (-0.98, 0.98):
        for dy in (-0.26, 0.26):
            b.tube((0.55 + dx, 1.62 + dy, 0.08), (0.55 + dx, 1.62 + dy, 0.82), 0.028, "jv_gunmetal_salvage", segs=8, bucket="smooth")
    b.scrap_engine_chunk((0.25, 1.60, 1.00), scale=0.80, rot=(0.15, 0.1, 0.4))
    b.desert_crate((1.30, 1.62, 0.87), (0.54, 0.42, 0.36), rot_z=-0.12, body_mat="jv_paint_amber")
    b.box((-1.52, 0.85, 0.14), (1.05, 1.90, 0.12), "jv_tarp_sand_canvas", bucket="plate")
    b.cylinder((-1.52, 1.62, 0.26), 0.14, 0.92, "jv_canvas_ochre", segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    b.caged_amber_lantern((0.0, -0.55, 2.66), drop_len=0.38, scale=0.95)

    # Exterior side salvage clutter & Tier-3 structural gussets, junction box & pipe elbow
    b.ribbed_water_drum((2.82, 0.45, 0.0), radius=0.31, height=0.92, mat="jv_steel_weathered")
    b.burlap_cargo_sack((-2.78, -0.85, 0.0), radius=0.34, height=0.78, lean=(0.05, 0.03), seed=4.2)
    b.burlap_cargo_sack((2.78, -0.35, 0.0), radius=0.32, height=0.76, lean=(-0.05, 0.02), seed=5.5)
    t3.add_cable_gland_junction_box(
        b, (-1.68, -1.56, 1.48), width=0.42, height=0.52, depth=0.14, glands_bottom=3, glands_side=2,
        box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass", led_mat="emi_warm", palette=pal,
    )
    t3.add_gusset_bracket_rib(
        b, (-2.28, -1.35, 2.35), length=0.34, height=0.28, thick=0.04,
        mat="gunmetal", flange_mat="frame", bolt_mat="brass", palette=pal,
    )
    t3.add_gusset_bracket_rib(
        b, (2.28, -1.35, 2.35), length=0.34, height=0.28, thick=0.04,
        mat="gunmetal", flange_mat="frame", bolt_mat="brass", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (-1.68, -1.58, 1.24), (-2.15, -1.52, 0.85), (-2.48, -0.85, 0.62), (-2.46, 0.45, 0.44),
        radius=0.024, strands=3, segs=14, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="brass", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )


# ---------------------------------------------------------------------------
# 7. jv_water_drum_barrel_cluster_4m (Medium — Jakku desert water drums!)
# ---------------------------------------------------------------------------
def build_jv_water_drum_barrel_cluster_4m(b: JakkuVillageBuilder) -> None:
    """Clustered tall ribbed desert water drums, strapped jerrycans, burlap grain sacks,
    weathered timber pallet slats & coiled transfer hoses."""
    pal = JV_TIER3_PALETTE
    # Low weathered timber pallet skid sitting flush at z=0.0
    for sx in (-0.85, 0.0, 0.85):
        b.box((sx, 0.0, 0.035), (0.12, 1.85, 0.07), "jv_weathered_timber", bucket="plate")
    for sy in (-0.78, -0.46, -0.14, 0.18, 0.50, 0.82):
        b.box((0.0, sy, 0.085), (1.92, 0.22, 0.032), "jv_weathered_timber", bucket="plate")

    # 8 tall ribbed desert water drums (6 upright on/beside pallet + 1 tipped on chocks + 1 elevated reserve)
    upright_drums = [
        (-0.52, 0.35, 0.10, 0.34, 1.04, "jv_steel_weathered"),
        (0.24, 0.42, 0.10, 0.36, 1.12, "jv_salvage_hull_light"),
        (-0.35, -0.45, 0.10, 0.32, 0.96, "jv_corrugated_rust"),
        (0.48, -0.38, 0.10, 0.33, 0.98, "jv_crate_olive"),
        (1.22, 0.15, 0.0, 0.33, 1.00, "jv_steel_weathered"),
        (-1.28, 0.25, 0.0, 0.30, 0.90, "jv_scrap_teal"),
        (1.28, 0.88, 0.0, 0.31, 0.94, "jv_corrugated_rust"),
        (-0.08, 1.18, 0.0, 0.33, 0.98, "jv_salvage_hull_light"),
    ]
    for dx, dy, dz, dr, dh, dmat in upright_drums:
        b.ribbed_water_drum((dx, dy, dz), radius=dr, height=dh, mat=dmat, segs=32)

    # Tipped-over drum cradled on wooden chocks at front-right
    b.ribbed_water_drum((1.12, -0.82, 0.32), radius=0.31, height=0.92, mat="jv_corrugated_rust", rot=(0.0, math.pi * 0.5, -0.32), segs=28)
    b.box((0.88, -0.96, 0.05), (0.28, 0.12, 0.10), "jv_weathered_timber", bucket="plate")
    b.box((1.36, -0.68, 0.05), (0.28, 0.12, 0.10), "jv_weathered_timber", bucket="plate")

    # Strapped jerrycans, burlap sacks & hand-pump transfer manifold
    b.jerrycan((-1.15, -0.65, 0.0), scale=1.0, rot_z=0.42, mat="jv_paint_amber")
    b.jerrycan((-0.78, -0.98, 0.0), scale=0.94, rot_z=-0.28, mat="jv_crate_olive")
    b.jerrycan((0.24, 0.42, 1.22), scale=0.86, rot_z=0.65, mat="jv_paint_amber")
    b.jerrycan((-1.48, -0.32, 0.0), scale=0.90, rot_z=0.18, mat="jv_scrap_teal")
    b.burlap_cargo_sack((-1.32, 0.92, 0.0), radius=0.34, height=0.82, lean=(0.06, -0.04), seed=2.4, segs=26, n_rings=16)
    b.burlap_cargo_sack((-0.72, 1.15, 0.0), radius=0.36, height=0.86, lean=(-0.04, -0.05), seed=5.1, segs=26, n_rings=16)
    b.burlap_cargo_sack((0.68, 1.14, 0.0), radius=0.32, height=0.76, lean=(-0.05, 0.03), seed=7.8, segs=26, n_rings=16)
    b.desert_crate((-1.18, -1.16, 0.0), (0.68, 0.46, 0.42), rot_z=0.22, body_mat="jv_crate_olive")

    # Manual siphon pump mast, dual flanged elbows, handwheel valves, cooling block & coiled transfer hoses
    b.tube((0.24, 0.42, 1.18), (0.24, 0.42, 1.62), 0.036, "jv_brass_fittings", segs=16, bucket="smooth")
    t3.add_flanged_pipe_elbow_manifold(
        b, (0.24, 0.42, 1.56), pipe_r=0.055, bend_r=0.12, angle_deg=90.0, bolt_count=6,
        pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_flanged_pipe_elbow_manifold(
        b, (-0.52, 0.35, 1.28), pipe_r=0.050, bend_r=0.11, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (0.42, 0.35, 1.52), radius=0.12, spokes=5, stem_h=0.10, rot=(math.pi * 0.5, 0.0, 0.3),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (-0.52, 0.14, 1.24), radius=0.11, spokes=4, stem_h=0.10, rot=(math.pi * 0.5, 0.0, -0.2),
        wheel_mat="accent", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (0.38, 0.42, 1.48), (0.72, -0.10, 0.98), (0.55, -0.78, 0.42), (-0.15, -1.05, 0.12),
        radius=0.025, strands=3, segs=20, ring_segs=10, n_clamps=4,
        hose_mat="rubber", braid_mat="brass", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (-0.52, 0.35, 1.24), (-0.12, 0.38, 1.38), (0.14, 0.42, 1.44), (0.24, 0.42, 1.50),
        radius=0.022, strands=2, segs=16, ring_segs=10, n_clamps=3,
        hose_mat="rubber", braid_mat="brass", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    # Coiled hose pile resting on ground at front
    for k in range(5):
        b.ring((-0.18, -1.12, 0.028 + k * 0.036), 0.30 - k * 0.020, 0.25 - k * 0.020, 0.034, "jv_rubber_hose", segs=26, bucket="smooth")
    b.sphere((0.0, 0.0, 0.025), (1.78, 1.54, 0.025), "jv_desert_dirt_berm", u_segs=26, v_segs=10, bucket="smooth")


# ---------------------------------------------------------------------------
# 8. jv_burlap_sack_cargo_pile_4m (Medium — stacked sacks, baskets & bales!)
# ---------------------------------------------------------------------------
def build_jv_burlap_sack_cargo_pile_4m(b: JakkuVillageBuilder) -> None:
    """Stacked slumped & tied burlap cargo sacks, woven metal/reed baskets, lashed tarped supply
    bales & weathered driftwood skids."""
    pal = JV_TIER3_PALETTE
    # Driftwood dunnage timbers at z=0.0
    for sy in (-0.82, 0.0, 0.82):
        b.box((0.0, sy, 0.035), (2.75, 0.16, 0.07), "jv_weathered_timber", bucket="plate", rot=(0.0, 0.0, 0.03 * sy))

    # Tier-1 base layer of 10 organic slumped burlap sacks
    base_sacks = [
        (-1.12, -0.52, 0.40, 0.96, (0.05, 0.04), 1.2, "jv_burlap_cloth"),
        (-0.36, -0.58, 0.42, 1.02, (-0.04, 0.05), 2.5, "jv_tarp_sand_canvas"),
        (0.42, -0.48, 0.38, 0.92, (0.06, -0.03), 3.7, "jv_burlap_cloth"),
        (-1.25, 0.26, 0.42, 1.00, (0.04, -0.05), 4.8, "jv_tarp_charcoal_canvas"),
        (-0.48, 0.32, 0.44, 1.06, (-0.05, 0.03), 5.9, "jv_burlap_cloth"),
        (0.32, 0.35, 0.43, 1.04, (0.04, 0.04), 6.3, "jv_tarp_sand_canvas"),
        (1.08, 0.22, 0.39, 0.94, (-0.06, -0.02), 7.1, "jv_burlap_cloth"),
        (-0.82, 0.98, 0.38, 0.90, (0.05, -0.04), 8.4, "jv_burlap_cloth"),
        (0.05, 1.02, 0.40, 0.94, (-0.03, -0.05), 9.6, "jv_canvas_ochre"),
        (0.84, 0.92, 0.36, 0.86, (-0.05, -0.04), 10.2, "jv_tarp_sand_canvas"),
    ]
    for sx, sy, sr, sh, sl, sd, sm in base_sacks:
        b.burlap_cargo_sack((sx, sy, 0.04), radius=sr, height=sh, lean=sl, seed=sd, mat=sm, segs=28, n_rings=18)

    # Tier-2 upper stacked burlap sacks & tied cloth bales on top of pile
    upper_sacks = [
        (-0.72, 0.08, 0.35, 0.78, (0.06, -0.03), 11.4, "jv_tarp_sunbleached_canvas"),
        (0.08, 0.14, 0.36, 0.82, (-0.05, 0.04), 12.7, "jv_burlap_cloth"),
        (-0.28, 0.68, 0.34, 0.76, (0.04, -0.05), 13.5, "jv_tarp_sand_canvas"),
        (0.68, 0.42, 0.32, 0.70, (-0.05, 0.03), 14.2, "jv_canvas_ochre"),
        (-1.12, 0.52, 0.30, 0.66, (0.05, -0.04), 15.6, "jv_burlap_cloth"),
    ]
    for sx, sy, sr, sh, sl, sd, sm in upper_sacks:
        b.burlap_cargo_sack((sx, sy, 0.86), radius=sr, height=sh, lean=sl, seed=sd, mat=sm, segs=26, n_rings=16)

    # Woven market baskets filled with salvaged brass/metal scrap at right-front & left-rear
    for bx, by, br, bh in ((1.18, -0.62, 0.34, 0.46), (1.58, -0.15, 0.28, 0.38), (0.68, -1.04, 0.30, 0.42), (-1.45, 0.96, 0.32, 0.44)):
        prof = [
            (br * 0.68, 0.0), (br * 0.82, bh * 0.25), (br * 0.96, bh * 0.62),
            (br * 1.04, bh * 0.96), (br * 0.94, bh), (br * 0.86, bh * 0.78), (br * 0.62, 0.06),
        ]
        b.lathe(prof, center=(bx, by, 0.0), segs=26, mat="jv_hemp_braided_rope", bucket="smooth", closed=False)
        for rz in (bh * 0.24, bh * 0.48, bh * 0.72, bh * 0.92):
            b.ring((bx, by, rz), br * (0.82 + 0.18 * (rz / bh)), br * (0.76 + 0.18 * (rz / bh)), 0.030, "jv_weathered_timber", segs=24, bucket="smooth")
        b.sphere((bx, by, bh * 0.78), (br * 0.76, br * 0.76, 0.16), "jv_brass_fittings", u_segs=20, v_segs=10, bucket="smooth")

    # Lashed supply crates + draped canvas cover cloth tied down over one flank with criss-cross rope straps
    b.desert_crate((-1.48, -0.95, 0.0), (0.76, 0.52, 0.46), rot_z=0.28, body_mat="jv_crate_olive")
    b.desert_crate((-0.55, -1.16, 0.0), (0.66, 0.44, 0.40), rot_z=-0.16, body_mat="jv_paint_amber")
    b.catenary_cloth(
        width=2.35, depth=2.05, sag_x=0.14, sag_y=0.12, slope_z=-0.42,
        ripple_amp=0.030, thick=0.018, nx=30, ny=24,
        center=(-0.22, 0.22, 1.54), rot=(0.14, -0.10, 0.18),
        mat="jv_tarp_sunbleached_canvas", scallop_x=0.10,
    )
    # Tie-down rope straps & stakes anchoring the supply pile
    b.guy_rope_and_stake((-1.15, -0.58, 1.24), (-1.78, -1.18, 0.0), sag=0.04)
    b.guy_rope_and_stake((0.88, 0.92, 1.18), (1.58, 1.38, 0.0), sag=0.04)
    b.guy_rope_and_stake((-1.10, 0.98, 1.22), (-1.75, 1.44, 0.0), sag=0.05)
    b.guy_rope_and_stake((0.82, -0.52, 1.14), (1.42, -1.15, 0.0), sag=0.05)
    t3.add_braided_hose_loom(
        b, (-1.12, -0.55, 1.28), (-0.32, 0.18, 1.66), (0.38, 0.54, 1.54), (0.86, 0.88, 1.18),
        radius=0.018, strands=2, segs=18, ring_segs=10, n_clamps=3,
        hose_mat="fabric", braid_mat="brass", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_tie_down_d_ring_recess(
        b, (-1.48, -1.21, 0.26), size=0.22, depth=0.05,
        pan_mat="dark", bezel_mat="gunmetal", ring_mat="brass", hazard_mat="hazard", palette=pal,
    )
    b.sphere((0.0, 0.0, 0.025), (1.88, 1.44, 0.025), "jv_desert_dirt_berm", u_segs=26, v_segs=10, bucket="smooth")


# ---------------------------------------------------------------------------
# 9. jv_moisture_still_rig_4m (Medium — scrap-pipe solar moisture condenser!)
# ---------------------------------------------------------------------------
def build_jv_moisture_still_rig_4m(b: JakkuVillageBuilder) -> None:
    """Ramshackle desert scrap-pipe solar moisture condenser & catch cistern tank with
    flanged valve manifold, corrugated shade baffle, cooling fins & guy-wires."""
    pal = JV_TIER3_PALETTE
    # Battered sandstone & salvaged steel skid pad at z=0.0
    b.chamfer_box((0.0, 0.0, 0.09), (2.45, 2.15, 0.18), cut=0.28, mat="jv_sandstone_base", bucket="heavy")
    b.box((0.0, 0.0, 0.20), (2.10, 1.80, 0.05), "jv_grate_salvage", bucket="plate")

    # Horizontal pressurized catch cistern tank cradled on steel A-saddles
    b.cylinder((-0.32, 0.22, 0.86), 0.56, 1.65, "jv_salvage_hull_light", segs=24, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for sx in (-1.14, 0.50):
        b.sphere((sx, 0.22, 0.86), (0.28, 0.56, 0.56), "jv_salvage_hull_light", u_segs=20, v_segs=14, bucket="smooth")
    for sx in (-0.82, -0.32, 0.18):
        b.ring((sx, 0.22, 0.86), 0.59, 0.54, 0.06, "jv_gunmetal_salvage", segs=24, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    for sx in (-0.85, 0.22):
        b.box((sx, 0.22, 0.34), (0.14, 1.05, 0.28), "jv_steel_weathered", bucket="heavy")

    # Towering 4.45m salvaged vaporator / moisture-condenser mast with radiator fin collars & solar wings
    mx, my = 0.68, -0.25
    b.cylinder((mx, my, 2.28), 0.12, 4.16, "jv_steel_weathered", segs=16, bucket="smooth", r_top=0.085)
    b.cylinder((mx, my, 4.42), 0.04, 0.45, "jv_brass_fittings", segs=10, bucket="smooth", r_top=0.012)
    # Stacked annular condenser cooling fins along upper mast
    for i in range(16):
        fz = 1.75 + i * 0.145
        b.ring((mx, my, fz), 0.36 - i * 0.008, 0.11, 0.024, "jv_corrugated_rust" if i % 2 else "jv_brass_fittings", segs=24, bucket="smooth")
    # Three crooked guy-wires bracing the condenser mast to sand stakes
    for a_deg in (30, 155, 275):
        a = math.radians(a_deg)
        b.guy_rope_and_stake(
            (mx + math.cos(a) * 0.14, my + math.sin(a) * 0.14, 3.45),
            (mx + math.cos(a) * 1.55, my + math.sin(a) * 1.55, 0.0),
            sag=0.05,
        )

    # Scavenged angled solar collector wings + dusty corrugated shade hood over cistern tank
    for sgn in (-1.0, 1.0):
        b.push_xform(Matrix.Translation(Vector((mx + sgn * 0.68, my, 3.15))) @ _rot_mat((0.35, sgn * 0.22, 0.0)))
        b.box((0.0, 0.0, 0.0), (1.05, 0.62, 0.045), "jv_gunmetal_salvage", bucket="plate")
        b.box((0.0, 0.0, 0.026), (0.96, 0.54, 0.014), "jv_solar_cell", bucket="raw")
        b.pop_xform()
    b.catenary_cloth(
        width=2.45, depth=1.75, sag_x=0.12, sag_y=0.08, slope_z=-0.28,
        ripple_amp=0.022, thick=0.018, nx=28, ny=20,
        center=(-0.28, 0.22, 1.92), mat="jv_tarp_sunbleached_canvas", scallop_x=0.09,
    )
    b.corrugated_sheet(1.65, 1.15, wave_amp=0.024, center=(-0.35, 1.08, 0.96), rot=(0.08, 0.0, 0.05), mat="jv_corrugated_rust", dent_seed=2.2)
    for px, py in ((-1.35, -0.55), (-1.35, 0.98), (0.78, 0.98)):
        b.crooked_lashed_pole((px, py, 0.0), (px, py, 2.22), r_bot=0.038, r_top=0.026, bend=0.04, seed=px + py + 5.0, lash_fracs=(0.82,))

    # Tier-3 precision manifold: flanged elbows, rotary handwheel valves, heatsinks, junction box & braided hoses
    t3.add_flanged_pipe_elbow_manifold(
        b, (0.48, -0.12, 1.05), pipe_r=0.075, bend_r=0.16, angle_deg=90.0, bolt_count=6,
        pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_flanged_pipe_elbow_manifold(
        b, (-0.32, -0.45, 0.86), pipe_r=0.065, bend_r=0.14, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (-0.32, -0.62, 0.86), radius=0.15, spokes=5, stem_h=0.12, rot=(math.pi * 0.5, 0.0, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (0.35, -0.42, 1.18), radius=0.12, spokes=4, stem_h=0.10, rot=(math.pi * 0.5, 0.0, 0.4),
        wheel_mat="accent", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, (-0.32, 0.22, 1.48), width=0.68, depth=0.42, height=0.24, fin_count=12,
        fin_mat="frame", base_mat="gunmetal", pipe_mat="brass", clamp_mat="brass", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (0.58, -0.42, 0.68), width=0.36, height=0.44, depth=0.14, glands_bottom=3, glands_side=2,
        box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass", led_mat="emi_warm", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (0.62, -0.25, 1.85), (0.32, -0.15, 1.42), (-0.08, 0.12, 1.38), (-0.32, 0.22, 1.44),
        radius=0.028, strands=3, segs=16, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="brass", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_fresnel_strobe_beacon(
        b, (mx, my, 4.18), radius=0.09, height=0.18, guard_posts=4,
        base_mat="gunmetal", cage_mat="frame", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
    )
    b.ribbed_water_drum((-1.28, -0.82, 0.0), radius=0.29, height=0.86, mat="jv_steel_weathered", segs=30)
    b.ribbed_water_drum((1.32, 0.68, 0.0), radius=0.30, height=0.88, mat="jv_corrugated_rust", segs=30)
    b.burlap_cargo_sack((-1.36, 0.72, 0.0), radius=0.32, height=0.74, lean=(0.05, -0.04), seed=6.4, segs=24, n_rings=14)
    b.jerrycan((-0.72, -0.92, 0.0), scale=0.88, rot_z=0.35, mat="jv_paint_amber")


# ---------------------------------------------------------------------------
# 10. jv_salvage_sorting_bench_4m (Medium — scrap sorting work stall + _c.glb!)
# ---------------------------------------------------------------------------
def build_jv_salvage_sorting_bench_4m(b: JakkuVillageBuilder) -> None:
    """Rickety scrap-pipe & weathered-plank salvage sorting bench with heavy bolted bench vise,
    disassembled droid/engine housings, parts bins, tool rack & crooked sun-tarp shade awning."""
    pal = JV_TIER3_PALETTE
    # Heavy weathered plank tabletop + lower rusted grate parts shelf on pipe legs
    for iy in range(-2, 3):
        b.box((0.0, iy * 0.21, 0.88), (2.95, 0.19, 0.055), "jv_weathered_timber", bucket="plate")
    b.box((0.0, 0.0, 0.34), (2.78, 0.92, 0.045), "jv_grate_salvage", bucket="plate")
    for dx in (-1.38, 0.0, 1.38):
        for dy in (-0.44, 0.44):
            b.tube((dx, dy, 0.0), (dx, dy, 0.86), 0.036, "jv_steel_weathered", segs=10, bucket="smooth")
    # Diagonal X-brace rods stabilizing the rickety pipe frame
    b.tube((-1.38, 0.44, 0.15), (0.0, 0.44, 0.82), 0.020, "jv_gunmetal_salvage", segs=8, bucket="smooth")
    b.tube((0.0, 0.44, 0.15), (1.38, 0.44, 0.82), 0.020, "jv_gunmetal_salvage", segs=8, bucket="smooth")
    b.collider.box((0.0, 0.0, 0.46), (3.05, 1.08, 0.92))

    # Rear corrugated tool-board backdrop + peg-rail with hanging wrenches, hoses & parts bins
    b.corrugated_sheet(2.85, 1.25, wave_amp=0.022, center=(0.0, 0.54, 1.52), mat="jv_corrugated_rust")
    b.collider.box((0.0, 0.54, 1.48), (2.95, 0.18, 1.35))
    b.box((0.0, 0.46, 1.72), (2.68, 0.12, 0.045), "jv_weathered_timber", bucket="plate")
    for bx in (-1.05, -0.58, -0.10, 0.38, 0.86):
        b.box((bx, 0.44, 1.82), (0.36, 0.20, 0.16), "jv_paint_amber" if bx < 0 else "jv_crate_olive", bucket="plate")

    # Crooked lashed awning poles + sloping patched shade tarp over the sorting bench
    for px in (-1.65, 1.65):
        b.crooked_lashed_pole((px, 0.62, 0.0), (px, 0.58, 2.86), r_bot=0.050, r_top=0.032, bend=0.06, seed=px + 2.0, lash_fracs=(0.78,))
        b.crooked_lashed_pole((px, -0.95, 0.0), (px, -0.88, 2.42), r_bot=0.045, r_top=0.030, bend=0.05, seed=px + 6.0, lash_fracs=(0.76,))
        b.collider.box((px, -0.92, 1.2), (0.16, 0.16, 2.4))
        b.guy_rope_and_stake((px, -0.90, 2.24), (px + math.copysign(0.68, px), -1.52, 0.0), sag=0.05)
    b.catenary_cloth(
        width=3.65, depth=2.10, sag_x=0.16, sag_y=0.10, slope_z=-0.42,
        ripple_amp=0.024, thick=0.018, nx=32, ny=22,
        center=(0.0, -0.14, 2.48), mat="jv_tarp_sunbleached_canvas", scallop_x=0.12,
    )
    b.catenary_cloth(
        width=1.45, depth=1.10, sag_x=0.06, sag_y=0.05, slope_z=-0.18,
        ripple_amp=0.014, thick=0.016, nx=18, ny=12,
        center=(0.82, -0.05, 2.50), mat="jv_canvas_ochre", scallop_x=0.04,
    )
    # Side wind-curtain canvas screen hanging down left flank of sorting stall
    b.catenary_cloth(
        width=1.55, depth=1.85, sag_x=0.08, sag_y=0.06, slope_z=0.0,
        ripple_amp=0.022, thick=0.018, nx=18, ny=14,
        center=(-1.65, -0.18, 1.38), rot=(math.pi * 0.5, 0.0, math.pi * 0.5),
        mat="jv_tarp_charcoal_canvas", scallop_x=0.05,
    )
    b.caged_amber_lantern((0.0, -0.35, 2.38), drop_len=0.34, scale=0.88)
    b.hanging_scavenger_junk((-1.05, -0.32, 2.38), seed=2.2)
    b.hanging_scavenger_junk((1.05, -0.32, 2.38), seed=4.7)

    # Heavy cast-iron bolted bench vise at front-left corner of tabletop
    vx, vy, vz = -1.12, -0.36, 0.91
    b.box((vx, vy, vz + 0.06), (0.28, 0.24, 0.12), "jv_gunmetal_salvage", bucket="mech")
    b.box((vx, vy + 0.08, vz + 0.17), (0.24, 0.08, 0.14), "jv_steel_weathered", bucket="mech")
    b.box((vx, vy - 0.08, vz + 0.17), (0.24, 0.08, 0.14), "jv_steel_weathered", bucket="mech")
    b.cylinder((vx, vy - 0.18, vz + 0.09), 0.022, 0.24, "jv_brass_fittings", segs=10, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((vx, vy - 0.28, vz + 0.09), 0.012, 0.26, "jv_brass_fittings", segs=8, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))

    # Disassembled droid torso / engine housings, heatsink & Tier-3 tools on workbench + shelf below
    b.scrap_engine_chunk((-0.28, -0.04, 1.06), scale=0.95, rot=(0.08, 0.15, 0.42))
    b.scrap_engine_chunk((0.86, 0.02, 1.04), scale=0.82, rot=(-0.20, 0.35, 1.85))
    t3.add_cooling_fin_heatsink_block(
        b, (0.32, -0.12, 1.02), width=0.42, depth=0.30, height=0.18, fin_count=10,
        fin_mat="frame", base_mat="gunmetal", pipe_mat="brass", clamp_mat="brass", palette=pal,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, (1.12, 0.46, 1.38), width=0.44, height=0.52, depth=0.14, cols=3, rows=2,
        panel_mat="gunmetal", frame_mat="frame", lever_mat="brass", guard_mat="accent", led_mat="emi_warm", palette=pal,
    )
    t3.add_recessed_hex_bolt_plate(
        b, (-1.12, 0.46, 1.38), width=0.48, height=0.42, thick=0.03,
        plate_mat="frame", bolt_mat="brass", recess_mat="dark", palette=pal,
    )
    # Under-bench sorted scrap crates, burlap sacks, ribbed oil barrels & braided hose loom
    b.desert_crate((-0.72, 0.0, 0.36), (0.76, 0.56, 0.42), rot_z=0.06, body_mat="jv_crate_olive")
    b.desert_crate((0.55, 0.02, 0.36), (0.72, 0.54, 0.40), rot_z=-0.08, body_mat="jv_salvage_hull_light")
    b.burlap_cargo_sack((1.88, 0.12, 0.0), radius=0.34, height=0.80, lean=(-0.05, 0.03), seed=4.1, segs=26, n_rings=16)
    b.burlap_cargo_sack((1.94, -0.52, 0.0), radius=0.30, height=0.72, lean=(-0.04, 0.04), seed=6.3, segs=24, n_rings=15)
    b.ribbed_water_drum((-1.92, 0.15, 0.0), radius=0.30, height=0.88, mat="jv_steel_weathered", segs=30)
    b.ribbed_water_drum((-1.96, -0.54, 0.0), radius=0.28, height=0.82, mat="jv_corrugated_rust", segs=28)
    t3.add_flanged_pipe_elbow_manifold(
        b, (-0.75, 0.25, 1.06), pipe_r=0.055, bend_r=0.12, angle_deg=90.0, bolt_count=6,
        pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (1.12, 0.44, 1.16), (0.65, 0.36, 0.96), (0.05, 0.26, 0.95), (-0.42, 0.12, 1.02),
        radius=0.020, strands=3, segs=18, ring_segs=10, n_clamps=3,
        hose_mat="rubber", braid_mat="brass", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )


# ---------------------------------------------------------------------------
# 11. jv_pole_lantern_and_pennant_6m (Medium — desert street pole lantern!)
# ---------------------------------------------------------------------------
def build_jv_pole_lantern_and_pennant_6m(b: JakkuVillageBuilder) -> None:
    """Crooked lashed salvage pole braced with guy-wires, hanging caged warm-amber oil/LED
    lantern, tattered cloth wind-pennants & overhead power-cable hook arms."""
    pal = JV_TIER3_PALETTE
    # Stone-and-sandbag weighted cairn base seated cleanly at z=0.0 (14 bulging burlap sandbags!)
    for i in range(8):
        a = 2.0 * math.pi * i / 8
        b.sandbag_brick((math.cos(a) * 0.42, math.sin(a) * 0.42, 0.0), length=0.54, width=0.28, height=0.16, rot_z=a + math.pi * 0.5, seed=i * 1.4)
    for i in range(6):
        a = 2.0 * math.pi * i / 6 + 0.35
        b.sandbag_brick((math.cos(a) * 0.28, math.sin(a) * 0.28, 0.15), length=0.48, width=0.26, height=0.15, rot_z=a + math.pi * 0.5, seed=i * 2.3)
    b.sphere((0.0, 0.0, 0.05), (0.72, 0.72, 0.05), "jv_desert_dirt_berm", u_segs=24, v_segs=10, bucket="smooth")

    # Tall spliced crooked salvage pole + bolted iron climb rungs + solar trickle panel
    b.crooked_lashed_pole((0.0, 0.0, 0.0), (0.08, -0.06, 3.25), r_bot=0.082, r_top=0.062, bend=0.08, seed=1.8, segs_len=14, ring_segs=16, mat="jv_steel_weathered", lash_fracs=(0.45, 0.88))
    b.crooked_lashed_pole((0.04, -0.02, 2.75), (-0.12, 0.06, 5.78), r_bot=0.058, r_top=0.032, bend=0.11, seed=4.2, segs_len=14, ring_segs=14, mat="jv_bark_pole", lash_fracs=(0.15, 0.50, 0.68, 0.90))
    for rz in (0.75, 1.25, 1.75, 2.25, 2.75, 3.25):
        sgn_r = 1.0 if int(rz * 2) % 2 else -1.0
        b.tube((0.0, 0.0, rz), (sgn_r * 0.24, 0.0, rz), 0.015, "jv_gunmetal_salvage", segs=8, bucket="smooth")
    b.push_xform(Matrix.Translation(Vector((0.02, -0.26, 3.62))) @ _rot_mat((0.55, 0.0, 0.0)))
    b.box((0.0, 0.0, 0.0), (0.62, 0.44, 0.035), "jv_gunmetal_salvage", bucket="plate")
    b.box((0.0, 0.0, 0.02), (0.56, 0.38, 0.012), "jv_solar_cell", bucket="raw")
    b.pop_xform()

    # Cross-arm lantern gibbet + diagonal brace + overhead cable insulator rack
    b.crooked_lashed_pole((-0.42, 0.0, 4.45), (1.18, 0.04, 4.64), r_bot=0.038, r_top=0.026, bend=0.04, seed=6.1, segs_len=10, ring_segs=10, mat="jv_bark_pole", lash_fracs=(0.24, 0.85))
    b.tube((0.02, 0.0, 3.75), (0.68, 0.02, 4.54), 0.022, "jv_gunmetal_salvage", segs=10, bucket="smooth")
    # Hanging caged amber lanterns (3 warm desert lanterns!) + coiled salvage cable bundle
    b.caged_amber_lantern((1.02, 0.04, 4.60), drop_len=0.52, scale=1.22)
    b.caged_amber_lantern((-0.36, 0.0, 4.44), drop_len=0.38, scale=0.88)
    b.caged_amber_lantern((0.36, -0.18, 4.52), drop_len=0.68, scale=0.82)
    b.hanging_scavenger_junk((0.46, 0.14, 4.52), seed=3.1)

    # Overhead salvage cable hook bar & ceramic/brass spool insulators
    b.box((-0.06, 0.04, 5.18), (0.95, 0.08, 0.08), "jv_gunmetal_salvage", bucket="mech")
    for ix in (-0.38, -0.14, 0.14, 0.38):
        b.lathe([(0.036, 0.0), (0.048, 0.03), (0.026, 0.06), (0.048, 0.09), (0.032, 0.12)], center=(ix, 0.04, 5.22), segs=16, mat="jv_adobe_mudbrick", bucket="smooth", closed=False)

    # 5 tattered cloth wind-pennants streaming in the desert wind (high-res waved cloth strips!)
    pennants = [
        ((-0.08, 0.04, 5.45), 1.32, 0.34, "jv_pennant_crimson", 0.25),
        ((0.02, -0.02, 3.92), 1.05, 0.28, "jv_tarp_sunbleached_canvas", -0.35),
        ((-0.04, 0.02, 3.45), 0.92, 0.24, "jv_canvas_ochre", 0.12),
        ((0.52, 0.02, 4.56), 0.86, 0.24, "jv_tarp_charcoal_canvas", 0.42),
        ((-0.18, 0.02, 4.88), 1.08, 0.26, "jv_tarp_sand_canvas", -0.18),
    ]
    for (px, py, pz), plen, ph, pmat, yaw in pennants:
        b.catenary_cloth(
            width=plen, depth=ph, sag_x=0.06, sag_y=0.04, slope_z=-0.16,
            ripple_amp=0.045, thick=0.012, nx=24, ny=10,
            center=(px - math.cos(yaw) * plen * 0.5, py - math.sin(yaw) * plen * 0.5, pz),
            rot=(math.pi * 0.46, 0.0, yaw), mat=pmat, scallop_x=0.05,
        )

    # Three guy-ropes anchoring pole into sand + battery drum + Tier-3 junction box & dual braided looms
    for a_deg in (40, 165, 285):
        a = math.radians(a_deg)
        b.guy_rope_and_stake((0.04, -0.02, 3.15), (math.cos(a) * 1.18, math.sin(a) * 1.18, 0.0), sag=0.06)
    b.ribbed_water_drum((0.58, -0.42, 0.0), radius=0.24, height=0.68, mat="jv_corrugated_rust", segs=26)
    b.burlap_cargo_sack((-0.56, -0.44, 0.0), radius=0.26, height=0.62, lean=(0.04, 0.03), seed=3.7, segs=24, n_rings=14)
    t3.add_cable_gland_junction_box(
        b, (0.06, -0.14, 1.48), width=0.34, height=0.44, depth=0.14, glands_bottom=3, glands_side=2,
        box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass", led_mat="emi_warm", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (0.06, -0.14, 1.72), (0.14, -0.10, 2.65), (0.28, -0.02, 3.62), (0.85, 0.04, 4.48),
        radius=0.016, strands=3, segs=20, ring_segs=10, n_clamps=4,
        hose_mat="rubber", braid_mat="brass", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (0.58, -0.42, 0.66), (0.42, -0.32, 0.96), (0.22, -0.22, 1.18), (0.06, -0.14, 1.32),
        radius=0.016, strands=2, segs=16, ring_segs=10, n_clamps=3,
        hose_mat="rubber", braid_mat="brass", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_fresnel_strobe_beacon(
        b, (-0.12, 0.06, 5.76), radius=0.08, height=0.16, guard_posts=4,
        base_mat="gunmetal", cage_mat="frame", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
    )


# ---------------------------------------------------------------------------
# 12. jv_sandbag_berm_fence_6m (Medium — perimeter sandbag + hull-plate berm!)
# ---------------------------------------------------------------------------
def build_jv_sandbag_berm_fence_6m(b: JakkuVillageBuilder) -> None:
    """Stacked staggered burlap sandbag windbreak berm reinforced with rusted corrugated hull
    plates, crooked timber stakes & lashed bracing for poor village perimeters + _c.glb."""
    pal = JV_TIER3_PALETTE
    # Drifted desert sand berm footing along full 6m run (flush at z=0.0)
    b.tapered_prism(
        [(-2.98, -0.78), (2.98, -0.78), (2.98, 0.78), (-2.98, 0.78)],
        [(-2.78, -0.48), (2.78, -0.48), (2.78, 0.48), (-2.78, 0.48)],
        0.0, 0.18, mat="jv_desert_dirt_berm", bucket="heavy",
    )

    # 5 staggered courses of sculpted bulging burlap sandbags (42 individual sandbags!)
    for row in range(5):
        z_row = 0.04 + row * 0.165
        n_bags = 9 if row % 2 == 0 else 8
        span = 5.45 if row % 2 == 0 else 4.90
        y_off = -0.18 + 0.04 * row
        for bi in range(n_bags):
            bx = -span * 0.5 + (bi + 0.5) * (span / n_bags)
            smat = "jv_burlap_cloth" if (row + bi) % 3 != 0 else "jv_tarp_sand_canvas"
            b.sandbag_brick(
                (bx, y_off + 0.025 * math.sin(bi * 2.1 + row), z_row),
                length=0.62, width=0.36, height=0.175,
                rot_z=0.06 * math.sin(bi * 3.1 + row * 1.7),
                mat=smat, seed=bi * 1.9 + row * 4.3,
            )
    # Second backing row on lower 2 courses for thick fortified desert windbreak depth
    for row in range(2):
        z_row = 0.04 + row * 0.165
        for bi in range(8):
            bx = -2.45 + (bi + 0.5) * (4.90 / 8)
            b.sandbag_brick(
                (bx, 0.24, z_row), length=0.60, width=0.34, height=0.175,
                rot_z=0.05 * math.cos(bi * 2.7 + row), mat="jv_burlap_cloth", seed=30.0 + bi + row,
            )

    # Rusted corrugated salvage hull-plate windbreak panels rising behind the sandbag wall
    b.corrugated_sheet(1.92, 1.56, wave_amp=0.028, center=(-1.88, 0.22, 0.92), rot=(0.06, 0.0, 0.04), mat="jv_corrugated_rust", dent_seed=1.5)
    b.corrugated_sheet(1.98, 1.68, wave_amp=0.028, center=(0.04, 0.26, 0.98), rot=(-0.04, 0.0, -0.02), mat="jv_salvage_hull_light", dent_seed=3.9)
    b.corrugated_sheet(1.88, 1.48, wave_amp=0.028, center=(1.92, 0.20, 0.88), rot=(0.05, 0.0, -0.05), mat="jv_steel_weathered", dent_seed=6.2)

    # Driven crooked timber & pipe posts bracing the hull plates + rear diagonal struts
    for px in (-2.75, -0.92, 0.96, 2.75):
        b.crooked_lashed_pole((px, 0.36, 0.0), (px, 0.34, 1.88), r_bot=0.052, r_top=0.038, bend=0.05, seed=px + 5.0, lash_fracs=(0.74,))
        b.crooked_lashed_pole((px, 0.88, 0.0), (px, 0.36, 1.38), r_bot=0.036, r_top=0.028, bend=0.03, seed=px + 9.0, lash_fracs=(0.86,))

    # Top horizontal salvage guard rail + Tier-3 bolted armor patch & coiled barbed/braided wire
    b.crooked_lashed_pole((-2.85, 0.34, 1.62), (2.85, 0.34, 1.62), r_bot=0.032, r_top=0.030, bend=0.04, seed=11.0, lash_fracs=())
    t3.add_corrugated_ribbed_sheet_panel(
        b, (-0.95, -0.05, 1.18), width=1.42, height=0.72, depth=0.05, ribs=7,
        sheet_mat="hull", frame_mat="gunmetal", rivet_mat="brass", palette=pal,
    )
    t3.add_recessed_hex_bolt_plate(
        b, (1.05, -0.02, 1.24), width=0.58, height=0.46, thick=0.03,
        plate_mat="frame", bolt_mat="brass", recess_mat="dark", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (-2.65, 0.12, 1.64), (-0.85, 0.08, 1.54), (0.95, 0.14, 1.68), (2.65, 0.10, 1.56),
        radius=0.020, strands=3, segs=18, ring_segs=8, n_clamps=4,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="frame", accent_mat="brass", palette=pal,
    )
    b.collider.box((0.0, 0.08, 0.86), (5.88, 1.15, 1.72))


# ---------------------------------------------------------------------------
# 13. jv_arden_tarp_homestead_tent_8m (Hero — Poor Arden Canvas & Timber Pavilion!)
# ---------------------------------------------------------------------------
def build_jv_arden_tarp_homestead_tent_8m(b: JakkuVillageBuilder) -> None:
    """Weathered waxed-olive canvas & peeled-timber frontier homestead pavilion for poor Arden
    wilderness villages/camps — enterable wide front entrance, raised plank floor, cast-iron
    stove chimney pipe & clean _c.glb collider."""
    pal = JV_TIER3_PALETTE
    # Raised rough-sawn plank timber deck (flush ground sleepers z=0.0..0.08, deck surface z=0.10!)
    for sx in (-3.25, -1.62, 0.0, 1.62, 3.25):
        b.box((sx, 0.0, 0.03), (0.14, 5.40, 0.06), "jv_bark_pole", bucket="heavy")
    for iy in range(-10, 11):
        b.box((0.0, iy * 0.25, 0.08), (6.75, 0.23, 0.042), "jv_weathered_timber", bucket="plate")
    b.collider.box((0.0, 0.0, 0.05), (6.80, 5.45, 0.10))

    # Peeled-timber A-frame ridgepole pavilion structure (open entrance at -Y: x in [-1.55, +1.55]!)
    ridge_z = 3.55
    eave_z = 2.08
    # Central front & rear ridge posts + longitudinal ridge beam
    b.crooked_lashed_pole((0.0, 2.48, 0.0), (0.0, 2.48, ridge_z + 0.34), r_bot=0.088, r_top=0.065, bend=0.04, seed=1.1, mat="jv_bark_pole", lash_fracs=(0.88,))
    b.crooked_lashed_pole((-3.25, 0.0, ridge_z), (3.25, 0.0, ridge_z), r_bot=0.062, r_top=0.062, bend=0.04, seed=2.2, mat="jv_bark_pole", lash_fracs=(0.15, 0.50, 0.85))
    b.crooked_lashed_pole((0.0, -2.55, ridge_z), (0.0, 2.55, ridge_z), r_bot=0.068, r_top=0.068, bend=0.03, seed=3.3, mat="jv_bark_pole", lash_fracs=(0.10, 0.90))

    # Side perimeter timber posts & low rough-plank half-wall wainscot on left, right & back
    for sgn in (-1.0, 1.0):
        for py in (-2.42, -0.80, 0.80, 2.42):
            b.crooked_lashed_pole((sgn * 3.18, py, 0.0), (sgn * 3.18, py, eave_z + 0.28), r_bot=0.068, r_top=0.052, bend=0.04, seed=py + sgn * 3.0, mat="jv_bark_pole", lash_fracs=(0.82,))
        # Eave plate beam & slanted rafters
        b.crooked_lashed_pole((sgn * 3.18, -2.55, eave_z), (sgn * 3.18, 2.55, eave_z), r_bot=0.052, r_top=0.050, bend=0.03, seed=sgn + 4.0, mat="jv_bark_pole", lash_fracs=())
        for py in (-2.42, -0.80, 0.80, 2.42):
            b.crooked_lashed_pole((sgn * 3.28, py, eave_z - 0.04), (0.0, py, ridge_z - 0.04), r_bot=0.044, r_top=0.038, bend=0.03, seed=py + 8.0, mat="jv_bark_pole", lash_fracs=())
        # Low rough-sawn timber side knee-wall (0.95m tall)
        for rz in (0.24, 0.48, 0.72, 0.94):
            b.box((sgn * 3.18, 0.0, rz), (0.08, 4.95, 0.21), "jv_weathered_timber", bucket="plate")
        b.collider.box((sgn * 3.18, 0.0, 1.05), (0.22, 5.05, 2.10))

    # Rear timber wainscot + back canvas wall closing +Y
    for rz in (0.24, 0.48, 0.72, 0.94):
        b.box((0.0, 2.48, rz), (6.35, 0.08, 0.21), "jv_weathered_timber", bucket="plate")
    b.catenary_cloth(
        width=6.35, depth=2.15, sag_x=0.08, sag_y=0.06, slope_z=0.0,
        ripple_amp=0.024, thick=0.020, nx=20, ny=10,
        center=(0.0, 2.48, 1.98), rot=(math.pi * 0.5, 0.0, 0.0), mat="jv_arden_olive_canvas", scallop_x=0.04,
    )
    b.collider.box((0.0, 2.48, 1.35), (6.45, 0.22, 2.70))

    # Heavy waxed-olive canvas pitched double-slope roof + draped side curtains + guy-lines
    for sgn in (-1.0, 1.0):
        # Pitched roof slope sagging gently between rafters
        b.catenary_cloth(
            width=5.45, depth=3.75, sag_x=0.14, sag_y=0.12, slope_z=0.0,
            ripple_amp=0.026, thick=0.022, nx=34, ny=24,
            center=(sgn * 1.66, 0.0, 2.86),
            rot=(0.0, sgn * math.radians(24), math.pi * 0.5),
            mat="jv_arden_olive_canvas", scallop_x=0.10,
        )
        # Side canvas wall panel hanging from eave down to knee-wall
        b.catenary_cloth(
            width=4.95, depth=1.22, sag_x=0.06, sag_y=0.04, slope_z=0.0,
            ripple_amp=0.020, thick=0.018, nx=26, ny=12,
            center=(sgn * 3.18, 0.0, 1.54),
            rot=(math.pi * 0.5, 0.0, math.pi * 0.5),
            mat="jv_arden_olive_canvas", scallop_x=0.04,
        )
        # Guy-ropes staking eaves into forest earth
        for gy in (-2.35, 0.0, 2.35):
            b.guy_rope_and_stake((sgn * 3.35, gy, eave_z - 0.06), (sgn * 4.22, gy, 0.0), sag=0.06)

    # Stitched sun-faded tan repair patches + draped front entry rain-fly awning
    b.catenary_cloth(
        width=1.85, depth=1.35, sag_x=0.05, sag_y=0.05, slope_z=0.0,
        ripple_amp=0.014, thick=0.016, nx=16, ny=12,
        center=(1.75, -0.85, 2.84), rot=(0.0, math.radians(24), math.pi * 0.5),
        mat="jv_tarp_sand_canvas", scallop_x=0.04,
    )
    b.catenary_cloth(
        width=3.45, depth=1.65, sag_x=0.12, sag_y=0.08, slope_z=-0.34,
        ripple_amp=0.020, thick=0.018, nx=24, ny=14,
        center=(0.0, -3.12, 2.86), mat="jv_arden_olive_canvas", scallop_x=0.10,
    )
    for px_f in (-1.68, 1.68):
        b.crooked_lashed_pole((px_f, -3.88, 0.0), (px_f, -3.82, 2.74), r_bot=0.048, r_top=0.034, bend=0.04, seed=px_f + 12.0, mat="jv_bark_pole", lash_fracs=(0.82,))
        b.collider.box((px_f, -3.85, 1.3), (0.16, 0.16, 2.6))
    # Rolled canvas entrance tie-back curtains flanking the wide open front doorway (x in [-1.55, +1.55])
    for sgn in (-1.0, 1.0):
        b.cylinder((sgn * 1.72, -2.42, 1.25), 0.18, 2.25, "jv_arden_olive_canvas", segs=14, bucket="smooth", rot=(0.0, sgn * 0.08, 0.0))
        b.ring((sgn * 1.72, -2.42, 1.15), 0.21, 0.16, 0.045, "jv_hemp_braided_rope", segs=12, bucket="smooth")
        b.collider.box((sgn * 2.42, -2.42, 1.05), (1.35, 0.24, 2.10))

    # Cast-iron frontier stove & vertical flue chimney poking through canvas roof collar (back-left interior!)
    stx, sty = -2.05, 1.48
    b.cylinder((stx, sty, 0.52), 0.34, 0.82, "jv_gunmetal_salvage", segs=16, bucket="smooth")
    b.ring((stx, sty, 0.94), 0.38, 0.28, 0.05, "jv_corrugated_rust", segs=16, bucket="mech")
    b.cylinder((stx, sty, 2.38), 0.11, 2.95, "jv_steel_weathered", segs=14, bucket="smooth")
    b.cylinder((stx, sty, 3.86), 0.20, 0.06, "jv_gunmetal_salvage", segs=14, bucket="smooth", r_top=0.08)
    b.collider.box((stx, sty, 0.55), (0.76, 0.76, 1.10))

    # Walkable interior: frontier timber table tucked along right wall, supply crates, burlap sacks & hanging lantern
    b.box((2.28, 0.45, 0.84), (1.02, 1.95, 0.065), "jv_weathered_timber", bucket="plate")
    for dx in (-0.42, 0.42):
        for dy in (-0.82, 0.82):
            b.box((2.28 + dx, 0.45 + dy, 0.46), (0.08, 0.08, 0.74), "jv_bark_pole", bucket="heavy")
    b.collider.box((2.28, 0.45, 0.45), (1.08, 2.02, 0.90))
    b.desert_crate((2.28, 1.85, 0.10), (0.88, 0.62, 0.54), rot_z=0.08, body_mat="jv_crate_olive")
    b.burlap_cargo_sack((-2.35, -0.95, 0.10), radius=0.34, height=0.80, lean=(0.04, 0.04), seed=3.2, segs=26, n_rings=16)
    b.burlap_cargo_sack((-2.42, -0.18, 0.10), radius=0.36, height=0.84, lean=(0.03, -0.04), seed=4.7, segs=26, n_rings=16)
    b.burlap_cargo_sack((-2.38, 0.56, 0.10), radius=0.33, height=0.76, lean=(0.05, 0.02), seed=6.1, segs=24, n_rings=15)
    b.ribbed_water_drum((2.55, -1.65, 0.10), radius=0.30, height=0.90, mat="jv_steel_weathered", segs=30)
    b.ribbed_water_drum((3.62, -1.25, 0.0), radius=0.31, height=0.92, mat="jv_corrugated_rust", segs=30)
    # Exterior stacked split firewood logs under left eaves
    for row in range(4):
        for li in range(6):
            b.cylinder((-3.58, -0.65 + li * 0.22 + (row % 2) * 0.08, 0.09 + row * 0.17), 0.082, 0.58, "jv_bark_pole", segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.05 * li))
    b.caged_amber_lantern((0.0, -0.35, 3.38), drop_len=0.58, scale=1.05)
    b.caged_amber_lantern((0.0, -2.55, 2.88), drop_len=0.34, scale=0.90)

    t3.add_bullnose_slat_bench_deck(
        b, (-2.15, -1.92, 0.46), length=1.45, depth=0.44, thick=0.056, slat_count=5,
        slat_mat="wood", rail_mat="gunmetal", bolt_mat="brass", spacer_mat="dark", palette=pal,
    )
    t3.add_flanged_pipe_elbow_manifold(
        b, (stx + 0.25, sty - 0.15, 0.68), pipe_r=0.06, bend_r=0.14, angle_deg=90.0, bolt_count=6,
        pipe_mat="gunmetal", flange_mat="frame", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )


# ---------------------------------------------------------------------------
# 14. jv_arden_timber_lean_to_shack_6m (Hero — Poor Arden Rough-Timber Cabin!)
# ---------------------------------------------------------------------------
def build_jv_arden_timber_lean_to_shack_6m(b: JakkuVillageBuilder) -> None:
    """Poor rough-sawn timber & corrugated-tin Arden frontier lean-to cabin with draped
    waxed-canvas porch awning, stacked firewood, rain barrel, enterable doorway & _c.glb."""
    pal = JV_TIER3_PALETTE
    # Flush rough-plank floor platform (cabin footprint x in [-2.65, +2.65], y in [-1.25, +2.45])
    for sx in (-2.45, -0.82, 0.82, 2.45):
        b.box((sx, 0.60, 0.03), (0.14, 3.72, 0.06), "jv_bark_pole", bucket="heavy")
    for iy in range(-7, 8):
        b.box((0.0, 0.60 + iy * 0.25, 0.08), (5.35, 0.23, 0.042), "jv_weathered_timber", bucket="plate")
    b.collider.box((0.0, 0.60, 0.05), (5.40, 3.75, 0.10))

    # Corner & mid peeled-timber frame posts (lean-to pitch: front 2.95m -> rear 2.32m)
    for px in (-2.60, 0.0, 2.60):
        b.crooked_lashed_pole((px, 2.42, 0.0), (px, 2.42, 2.42), r_bot=0.074, r_top=0.060, bend=0.03, seed=px + 2.0, mat="jv_bark_pole", lash_fracs=())
    for px in (-2.60, -0.92, 0.92, 2.60):
        b.crooked_lashed_pole((px, -1.22, 0.0), (px, -1.22, 2.98), r_bot=0.074, r_top=0.060, bend=0.03, seed=px + 5.0, mat="jv_bark_pole", lash_fracs=())

    # Rough-sawn horizontal overlapping timber board walls (back, left, right)
    for iz in range(10):
        zz = 0.22 + iz * 0.23
        if zz <= 2.38:
            b.box((0.0, 2.42, zz), (5.25, 0.10, 0.21), "jv_weathered_timber", bucket="plate", rot=(0.06, 0.0, 0.0))
        for sgn in (-1.0, 1.0):
            if zz <= 2.62:
                b.box((sgn * 2.60, 0.60, zz), (0.10, 3.66, 0.21), "jv_weathered_timber", bucket="plate", rot=(0.0, sgn * 0.06, 0.0))
    b.collider.box((0.0, 2.42, 1.22), (5.30, 0.24, 2.44))
    b.collider.box((-2.60, 0.60, 1.36), (0.24, 3.70, 2.72))
    b.collider.box((2.60, 0.60, 1.36), (0.24, 3.70, 2.72))

    # Front timber wall split around OPEN ENTERABLE DOORWAY (x in [-0.90, +0.90], height 2.36m!)
    for sgn in (-1.0, 1.0):
        cx_w = sgn * 1.76
        for iz in range(12):
            zz = 0.22 + iz * 0.23
            if zz <= 2.90:
                b.box((cx_w, -1.22, zz), (1.68, 0.10, 0.21), "jv_weathered_timber", bucket="plate", rot=(-0.05, 0.0, 0.0))
        b.collider.box((cx_w, -1.22, 1.48), (1.72, 0.24, 2.96))
    # Header above open doorway (z=2.38..2.98 — completely clear below 2.38m!)
    b.box((0.0, -1.22, 2.68), (1.92, 0.16, 0.60), "jv_weathered_timber", bucket="plate")
    b.collider.box((0.0, -1.22, 2.68), (1.92, 0.24, 0.60))

    # Half-open timber plank door swung outward at left jamb (adds silhouette without blocking entry!)
    b.push_xform(Matrix.Translation(Vector((-0.90, -1.24, 0.08))) @ _rot_mat((0.0, 0.0, math.radians(-115))))
    b.box((0.46, 0.0, 1.12), (0.92, 0.07, 2.24), "jv_weathered_timber", bucket="plate")
    b.box((0.46, -0.04, 0.48), (0.86, 0.04, 0.12), "jv_bark_pole", bucket="mech")
    b.box((0.46, -0.04, 1.78), (0.86, 0.04, 0.12), "jv_bark_pole", bucket="mech")
    b.beam((0.08, -0.04, 0.52), (0.84, -0.04, 1.74), 0.10, 0.04, "jv_bark_pole", bucket="mech")
    t3.add_hinge_knuckle_pin(b, (0.04, -0.04, 0.52), length=0.22, leaf_w=0.05, leaf_t=0.015, knuckle_r=0.016, knuckles=5, mat="gunmetal", pin_mat="brass", dark_mat="dark", palette=pal)
    t3.add_hinge_knuckle_pin(b, (0.04, -0.04, 1.76), length=0.22, leaf_w=0.05, leaf_t=0.015, knuckle_r=0.016, knuckles=5, mat="gunmetal", pin_mat="brass", dark_mat="dark", palette=pal)
    b.pop_xform()

    # Sloped corrugated-tin & rusted-sheet lean-to roof with exposed timber rafters & ridge battens
    b.corrugated_sheet(2.86, 4.15, wave_amp=0.028, center=(-1.40, 0.60, 2.72), rot=(math.radians(99), 0.0, 0.0), mat="jv_steel_weathered", dent_seed=1.4)
    b.corrugated_sheet(2.86, 4.15, wave_amp=0.028, center=(1.40, 0.60, 2.72), rot=(math.radians(99), 0.0, 0.0), mat="jv_corrugated_rust", dent_seed=4.8)
    b.collider.box((0.0, 0.60, 2.74), (5.75, 4.20, 0.20), rot=(math.radians(9), 0.0, 0.0))

    # Draped waxed-olive canvas porch awning extending over front entry (-Y = -1.22 -> -3.25)
    b.catenary_cloth(
        width=5.45, depth=2.25, sag_x=0.16, sag_y=0.12, slope_z=-0.42,
        ripple_amp=0.024, thick=0.020, nx=34, ny=22,
        center=(0.0, -2.28, 2.74), mat="jv_arden_olive_canvas", scallop_x=0.12,
    )
    # Side tarpaulin rain-curtain shielding stacked firewood on right flank
    b.catenary_cloth(
        width=2.15, depth=2.65, sag_x=0.10, sag_y=0.08, slope_z=-0.38,
        ripple_amp=0.022, thick=0.018, nx=22, ny=18,
        center=(3.28, 0.35, 2.08), rot=(0.0, math.radians(18), 0.0),
        mat="jv_tarp_sand_canvas", scallop_x=0.08,
    )
    for px in (-2.60, 2.60):
        b.crooked_lashed_pole((px, -3.32, 0.0), (px, -3.26, 2.86), r_bot=0.056, r_top=0.040, bend=0.05, seed=px + 8.0, mat="jv_bark_pole", lash_fracs=(0.78,))
        b.collider.box((px, -3.30, 1.3), (0.18, 0.18, 2.6))
        b.guy_rope_and_stake((px, -3.28, 2.46), (px + math.copysign(0.75, px), -3.95, 0.0), sag=0.06)

    # Exterior stacked split firewood logs (28 logs!) + rain-catcher barrels + stove flue pipe + hanging lantern
    for row in range(4):
        for li in range(7):
            b.cylinder((2.92, -0.58 + li * 0.22 + (row % 2) * 0.09, 0.09 + row * 0.17), 0.085, 0.56, "jv_bark_pole", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.05 * li))
    b.cylinder((-1.82, 1.85, 2.25), 0.11, 2.65, "jv_steel_weathered", segs=16, bucket="smooth")
    b.cylinder((-1.82, 1.85, 3.60), 0.20, 0.06, "jv_gunmetal_salvage", segs=16, bucket="smooth", r_top=0.08)
    b.ribbed_water_drum((-2.95, -0.65, 0.0), radius=0.32, height=0.94, mat="jv_steel_weathered", segs=30)
    b.ribbed_water_drum((-2.95, 0.22, 0.0), radius=0.30, height=0.88, mat="jv_corrugated_rust", segs=30)
    b.burlap_cargo_sack((-2.25, -2.18, 0.0), radius=0.33, height=0.78, lean=(0.05, 0.04), seed=2.9, segs=26, n_rings=16)
    b.burlap_cargo_sack((2.18, -2.12, 0.0), radius=0.34, height=0.80, lean=(-0.05, 0.03), seed=5.4, segs=26, n_rings=16)
    b.burlap_cargo_sack((2.15, -2.72, 0.0), radius=0.31, height=0.72, lean=(-0.04, 0.04), seed=7.2, segs=26, n_rings=16)
    t3.add_bullnose_slat_bench_deck(
        b, (-1.85, -2.78, 0.44), length=1.25, depth=0.40, thick=0.052, slat_count=4,
        slat_mat="wood", rail_mat="gunmetal", bolt_mat="brass", spacer_mat="dark", palette=pal,
    )
    b.caged_amber_lantern((1.12, -1.78, 2.68), drop_len=0.38, scale=0.95)
    b.hanging_scavenger_junk((-1.95, -2.42, 2.52), seed=4.2)
    t3.add_braided_hose_loom(
        b, (-2.95, -0.65, 0.90), (-2.98, -0.22, 0.58), (-2.95, 0.22, 0.86), (-2.65, 0.48, 0.42),
        radius=0.022, strands=3, segs=18, ring_segs=10, n_clamps=3,
        hose_mat="rubber", braid_mat="brass", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )

    # Walkable interior bunk along left wall, rough table & crates along right/back wall
    b.box((-1.82, 1.15, 0.54), (1.12, 2.05, 0.08), "jv_weathered_timber", bucket="plate")
    b.box((-1.82, 1.15, 0.64), (1.02, 1.92, 0.12), "jv_arden_olive_canvas", bucket="plate")
    for dx in (-0.48, 0.48):
        for dy in (-0.92, 0.92):
            b.box((-1.82 + dx, 1.15 + dy, 0.30), (0.08, 0.08, 0.44), "jv_bark_pole", bucket="heavy")
    b.box((1.88, 1.25, 0.84), (0.92, 1.72, 0.06), "jv_weathered_timber", bucket="plate")
    b.desert_crate((1.86, 1.68, 0.87), (0.58, 0.44, 0.38), rot_z=-0.10, body_mat="jv_crate_olive")
    b.caged_amber_lantern((0.0, 0.72, 2.66), drop_len=0.40, scale=0.90)
    t3.add_corrugated_ribbed_sheet_panel(
        b, (1.76, -1.32, 1.48), width=0.92, height=0.78, depth=0.05, ribs=6,
        sheet_mat="hull", frame_mat="gunmetal", rivet_mat="brass", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (-1.75, -1.32, 1.42), width=0.38, height=0.46, depth=0.14, glands_bottom=3, glands_side=2,
        box_mat="frame", lid_mat="gunmetal", gasket_mat="dark", gland_mat="brass", led_mat="emi_warm", palette=pal,
    )


# ===========================================================================
# 6. Canonical 14-Asset Catalog & Cache/GLB Exporter
# ===========================================================================
JAKKU_VILLAGE_CATALOG: list[dict[str, Any]] = [
    {
        "id": "jv_tarp_pavilion_market_8m",
        "builder": build_jv_tarp_pavilion_market_8m,
        "category": "Bazaar Pavilion",
        "tier_band": "hero",
        "has_collider": True,
        "enterable": True,
        "clear_zone": {"x": (-1.10, 1.10), "y": (-2.40, 0.25), "z": (0.15, 2.25)},
        "pivot": "base_center",
        "biome": "kharis_desert",
        "desc": "8m multi-pole radial sagging striped sun-tarp pavilion over cluttered scrap-dealer tables, ribbed water drums, burlap sacks & hanging salvage",
    },
    {
        "id": "jv_low_hoop_tent_storage_6m",
        "builder": build_jv_low_hoop_tent_storage_6m,
        "category": "Storage Tent",
        "tier_band": "hero",
        "has_collider": True,
        "enterable": False,
        "pivot": "base_center",
        "biome": "kharis_desert",
        "desc": "6m low curved hoop-frame dark-canvas shade tent packed underneath with tied burlap cargo sacks, barrels & lashed diagonal pole stake",
    },
    {
        "id": "jv_scrap_trough_bin_4m",
        "builder": build_jv_scrap_trough_bin_4m,
        "category": "Salvage Prop",
        "tier_band": "medium",
        "has_collider": False,
        "enterable": False,
        "pivot": "base_center",
        "biome": "kharis_desert",
        "desc": "4m weathered pale dusty ribbed salvage trough/bin overflowing with dark rusted engine housings, pipes, conduit & flanking burlap sacks",
    },
    {
        "id": "jv_tarp_canopy_cluster_12m",
        "builder": build_jv_tarp_canopy_cluster_12m,
        "category": "Bazaar Cluster",
        "tier_band": "hero",
        "has_collider": True,
        "enterable": True,
        "clear_zone": {"x": (-0.25, 1.25), "y": (-2.60, -1.15), "z": (0.15, 2.20)},
        "pivot": "base_center",
        "biome": "kharis_desert",
        "desc": "12m overlapping triple-tarp scavenger bazaar shade cluster with crooked lashed poles, guy-lines, hanging caged lanterns & stacked wares",
    },
    {
        "id": "jv_adobe_tarp_hut_enterable_8m",
        "builder": build_jv_adobe_tarp_hut_enterable_8m,
        "category": "Enterable Hut",
        "tier_band": "hero",
        "has_collider": True,
        "enterable": True,
        "clear_zone": {"x": (-0.82, 0.82), "y": (-2.20, 1.80), "z": (0.15, 2.25)},
        "pivot": "base_center",
        "biome": "kharis_desert",
        "desc": "8m poor weathered mudbrick/adobe hut with open timber-lintel enterable doorway, lashed front canvas veranda, rooftop junk & walkable floor",
    },
    {
        "id": "jv_salvage_shelter_shack_6m",
        "builder": build_jv_salvage_shelter_shack_6m,
        "category": "Enterable Shack",
        "tier_band": "hero",
        "has_collider": True,
        "enterable": True,
        "clear_zone": {"x": (-0.80, 1.80), "y": (-2.10, 1.10), "z": (0.15, 2.25)},
        "pivot": "base_center",
        "biome": "kharis_desert",
        "desc": "6m corrugated salvaged hull-plate & draped patched tarp lean-to shack with wide enterable front opening, interior bedroll & workbench",
    },
    {
        "id": "jv_water_drum_barrel_cluster_4m",
        "builder": build_jv_water_drum_barrel_cluster_4m,
        "category": "Utility Cluster",
        "tier_band": "medium",
        "has_collider": False,
        "enterable": False,
        "pivot": "base_center",
        "biome": "shared_frontier",
        "desc": "4m clustered ribbed desert water drums on timber skid, strapped jerrycans, burlap sacks, siphon valve manifold & coiled transfer hoses",
    },
    {
        "id": "jv_burlap_sack_cargo_pile_4m",
        "builder": build_jv_burlap_sack_cargo_pile_4m,
        "category": "Cargo Cluster",
        "tier_band": "medium",
        "has_collider": False,
        "enterable": False,
        "pivot": "base_center",
        "biome": "shared_frontier",
        "desc": "4m stacked slumped & tied burlap cargo sacks, woven baskets, tarped supply bales & driftwood skids",
    },
    {
        "id": "jv_moisture_still_rig_4m",
        "builder": build_jv_moisture_still_rig_4m,
        "category": "Utility Rig",
        "tier_band": "medium",
        "has_collider": False,
        "enterable": False,
        "pivot": "base_center",
        "biome": "kharis_desert",
        "desc": "4m ramshackle scrap-pipe solar moisture condenser mast, catch cistern tank, flanged elbow valve manifold & shade hood",
    },
    {
        "id": "jv_salvage_sorting_bench_4m",
        "builder": build_jv_salvage_sorting_bench_4m,
        "category": "Work Stall",
        "tier_band": "medium",
        "has_collider": True,
        "enterable": False,
        "pivot": "base_center",
        "biome": "shared_frontier",
        "desc": "4m rickety pipe-and-plank scrap sorting table with cast-iron bench vise, disassembled engine housings, parts bins & shade awning",
    },
    {
        "id": "jv_pole_lantern_and_pennant_6m",
        "builder": build_jv_pole_lantern_and_pennant_6m,
        "category": "Street Prop",
        "tier_band": "medium",
        "has_collider": False,
        "enterable": False,
        "pivot": "base_center",
        "biome": "shared_frontier",
        "desc": "6m crooked lashed salvage pole weighted by sandbags with hanging caged amber lantern, tattered cloth wind-pennants & cable hooks",
    },
    {
        "id": "jv_sandbag_berm_fence_6m",
        "builder": build_jv_sandbag_berm_fence_6m,
        "category": "Perimeter Wall",
        "tier_band": "medium",
        "has_collider": True,
        "enterable": False,
        "pivot": "base_center",
        "biome": "shared_frontier",
        "desc": "6m staggered stacked burlap sandbags + rusted corrugated hull-plate perimeter windbreak berm for poor village edges",
    },
    {
        "id": "jv_arden_tarp_homestead_tent_8m",
        "builder": build_jv_arden_tarp_homestead_tent_8m,
        "category": "Arden Frontier",
        "tier_band": "hero",
        "has_collider": True,
        "enterable": True,
        "clear_zone": {"x": (-1.35, 1.35), "y": (-2.45, 1.85), "z": (0.15, 2.25)},
        "pivot": "base_center",
        "biome": "arden_frontier",
        "desc": "8m weathered waxed-olive canvas & peeled-timber poor Arden frontier homestead pavilion with plank floor, cast-iron stove flue & open entry",
    },
    {
        "id": "jv_arden_timber_lean_to_shack_6m",
        "builder": build_jv_arden_timber_lean_to_shack_6m,
        "category": "Arden Frontier",
        "tier_band": "hero",
        "has_collider": True,
        "enterable": True,
        "clear_zone": {"x": (-0.78, 0.78), "y": (-2.25, 1.80), "z": (0.15, 2.25)},
        "pivot": "base_center",
        "biome": "arden_frontier",
        "desc": "6m poor Arden rough-sawn timber & corrugated-tin lean-to frontier cabin with waxed-canvas porch awning, firewood & enterable doorway",
    },
]
JAKKU_VILLAGE_BY_ID: dict[str, dict[str, Any]] = {s["id"]: s for s in JAKKU_VILLAGE_CATALOG}


def build_jakku_village_cache(
    theme_mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    export_dir: str | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, Any]]:
    """Builds Jakku Village Kit meshes (all 14 or a requested subset), optionally exporting GLBs,
    paired `_c.glb` walkable collision meshes, and `jakku_village_kit_manifest.json`."""
    mats = theme_mats if theme_mats is not None else build_jv_materials(twilight=False)
    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0
    total_colliders = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    wanted = set(part_ids) if part_ids else None
    specs = [s for s in JAKKU_VILLAGE_CATALOG if wanted is None or s["id"] in wanted]
    t0 = time.time()

    for idx, spec in enumerate(specs, 1):
        pid = spec["id"]
        fn: Callable[[JakkuVillageBuilder], None] = spec["builder"]
        jb = JakkuVillageBuilder(pid)
        fn(jb)
        mesh = jb.build_and_finish(mats)
        cache[pid] = mesh

        tris = mk._mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = mk._mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 3) for i in range(3)]
        slot_keys = json.loads(mesh.get("mk_slot_keys", "[]"))
        total_tris += tris

        col_glb_name: str | None = None
        col_tris = 0
        if spec.get("has_collider") and jb.collider.boxes:
            col_mesh = jb.collider.to_mesh()
            col_tris = mk._mesh_tri_count(col_mesh)
            if export_dir:
                col_obj = bpy.data.objects.new(f"{pid}_c", col_mesh)
                bpy.context.scene.collection.objects.link(col_obj)
                col_glb_name = f"{pid}_c.glb"
                export_glb(col_obj, os.path.join(export_dir, col_glb_name))
                bpy.data.objects.remove(col_obj, do_unlink=True)
            bpy.data.meshes.remove(col_mesh)
            total_colliders += 1

        if export_dir:
            tmp_obj = bpy.data.objects.new(pid, mesh)
            bpy.context.scene.collection.objects.link(tmp_obj)
            export_glb(tmp_obj, os.path.join(export_dir, f"{pid}.glb"))
            bpy.data.objects.remove(tmp_obj, do_unlink=True)

        manifest_parts.append(
            {
                "index": idx,
                "id": pid,
                "category": spec["category"],
                "tier_band": spec["tier_band"],
                "biome": spec["biome"],
                "enterable": bool(spec["enterable"]),
                "has_collider": bool(spec["has_collider"]),
                "pivot": spec["pivot"],
                "description": spec["desc"],
                "tris": tris,
                "verts": verts,
                "collision_tris": col_tris,
                "bounds_min": bmin,
                "bounds_max": bmax,
                "size_m": size,
                "materials": slot_keys,
                "glb": f"{pid}.glb" if export_dir else None,
                "collision_glb": col_glb_name,
            }
        )
        if verbose:
            col_tag = f"+ {col_tris:3d} col" if col_tris else "no _c"
            print(
                f"[jakku_village_kit] ({idx:02d}/{len(specs):02d}) {pid:34s} | "
                f"{tris:7,d} tris ({col_tag}) | {size[0]:.1f}x{size[1]:.1f}x{size[2]:.1f}m | "
                f"z_min={bmin[2]:+.4f} | mats={len(slot_keys)}",
                flush=True,
            )

    manifest = {
        "library": "SpaceGame_Jakku_Poor_Desert_Village_And_Frontier_Tarp_Kit_v1",
        "version": "1.0",
        "module_count": len(manifest_parts),
        "collider_count": total_colliders,
        "total_unique_tris": total_tris,
        "avg_tris_per_module": round(total_tris / max(1, len(manifest_parts)), 1),
        "build_time_s": round(time.time() - t0, 2),
        "modules": manifest_parts,
    }
    if export_dir:
        mpath = os.path.join(export_dir, "jakku_village_kit_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[jakku_village_kit] Exported {len(manifest_parts)} visual GLBs + {total_colliders} _c.glb "
                f"colliders + manifest: {mpath} ({total_tris:,d} unique tris in {manifest['build_time_s']}s)",
                flush=True,
            )
    return cache, manifest


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_jv_materials(twilight=False)
    build_jakku_village_cache(mats, export_dir=JV_OUT_DIR, verbose=True)


if __name__ == "__main__":
    main()

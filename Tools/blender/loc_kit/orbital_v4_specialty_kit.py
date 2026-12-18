"""SpaceGame Orbital Station Specialty Hero Kit v4 (`orbital_v4_specialty_kit.py`).

8 Iconic Star Citizen AAA Tier-3 Orbital Station Hero Modules (`orb4_*`, 35k–115k tris each,
`z_min == 0.0000`, `0` translucent glass, 100% UE 5.8 `MI_PBR_*` mapped slots, plus paired
walkable `_c.glb` collision shells on the two enterable interior megastructures) built for our
4 orbital station classes (Trade/Transit, Orbital Mining, Orbital Refinery, Orbital Cargo):

  1. `orb4_armored_observatory_dome_48m`      (48x48x26m, ~65–90k tris)
  2. `orb4_rotating_hab_ring_segment_30deg`   (62x26x22m, ~55–85k tris)
  3. `orb4_ore_capture_tether_claw_64m`       (32x64x28m, ~65–95k tris)
  4. `orb4_docking_collar_airlock_16m`        (16x24x14m, ~35–55k tris)
  5. `orb4_foldout_thermal_radiator_wing_120m`(120x34x10m, ~45–75k tris)
  6. `orb4_intermodal_container_gantry_60m`   (28x60x32m, ~60–90k tris)
  7. `orb4_pressurized_galleria_concourse_48m`(48x24x14m, ~70–100k tris, ENTERABLE + `_c.glb`)
  8. `orb4_capital_hangar_bay_64m`            (64x48x24m, ~80–115k tris, ENTERABLE + `_c.glb`, clears wyvern_v7)

Exports into `SourceAssets/generated/loc_kit/orbital_v4_specialty_kit/`:
  - 8 visual AAA Tier-3 `.glb` meshes
  - 2 paired walkable `_c.glb` collision meshes
  - `orbital_v4_specialty_kit_manifest.json`

ALWAYS run live Blender exports on AWS GPU (Machine #1 Tesla T4, wrapped in `flock /tmp/blender_gpu.lock`)!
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
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

ORB4_KIT_DIR = "orbital_v4_specialty_kit"
ORB4_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", ORB4_KIT_DIR)

# ===========================================================================
# 1. Canonical 100% Opaque Material Slots (ZERO Glass, 100% UE MI_PBR_* Safe)
# ===========================================================================
# Every slot name is carefully chosen so `import_modular_kits.resolve_material_instance_path`
# maps 100% deterministically to opaque PBR / Emissive / UI / Signage MIs with ZERO fallback
# and ZERO forbidden translucent glass tokens!
ORB4_SLOTS: list[str] = [
    "orb4_pearl_hull",        # -> MI_PBR_LimestoneClad      (matte pearl-white ceramic aerospace armor)
    "orb4_ceramic_warm",      # -> MI_PBR_WarmPlaster        (warm ivory interior gallery & ceiling ribs)
    "orb4_titanium_silver",   # -> MI_PBR_BrushedTitanium    (cool brushed titanium trusses, ribs, collars)
    "orb4_slate_armor",       # -> MI_PBR_DarkSlateMetal     (anodized slate Whipple shields & hull plates)
    "orb4_gunmetal_dark",     # -> MI_PBR_ForgedGunmetal     (forged dark gunmetal claws, louvers, carbon fins)
    "orb4_obsidian_shutter",  # -> MI_PBR_ForgedGunmetal     (100% opaque high-gloss dark obsidian glaze/shutters)
    "orb4_dark_recess",       # -> MI_PBR_DarkRecess         (deep matte shadow cavities, bellows pleats, seals)
    "orb4_slate_deck",        # -> MI_PBR_DarkSlateMetal     (architectural concourse & hangar flight deck)
    "orb4_grate_catwalk",     # -> MI_PBR_RustyGrate         (industrial gantry & service catwalk grating)
    "orb4_gold_foil",         # -> MI_PBR_CopperBrass        (crinkled gold MLI thermal foil drums & coils)
    "orb4_hazard_yellow",     # -> MI_PBR_HazardYellow       (high-visibility industrial hazard chevrons/guards)
    "orb4_accent_orange",     # -> MI_PBR_IndustrialAmber    (EVA safety orange trim & cargo container #1)
    "orb4_accent_blue",       # -> MI_PBR_AccentTeal         (corporate orbital cobalt-teal bands & container #2)
    "orb4_accent_red",        # -> MI_PBR_AccentRed          (emergency valves/stripes & cargo container #3)
    "orb4_container_olive",   # -> MI_PBR_OliveArmor         (weathered olive-drab ISO cargo container #4)
    "orb4_solar_cell",        # -> MI_PBR_SolarCell          (deep navy sensor/collector collector facets)
    "orb4_pad_deck",          # -> MI_PBR_PadTarmac          (sci-fi octagonal hangar landing pad, ZERO 'H'!)
    "orb4_emi_cyan",          # -> MI_Emissive_Cyan          (optical alignment rails, holo frames, chase lights)
    "orb4_emi_amber",         # -> MI_Emissive_Amber         (docking beacons, hangar runway strobes)
    "orb4_emi_warm",          # -> MI_Emissive_WarmWindow    (warm 3000K interior galleries & viewport strips)
    "orb4_emi_radiator",      # -> MI_Emissive_RedAlert      (glowing cherry-amber thermal heat-exchange pipes)
    "orb4_emi_red",           # -> MI_Emissive_RedAlert      (orbital aviation anti-collision red beacons)
    "orb4_ui_screen",         # -> MI_UIScreen_AtlasDirect   (2K sci-fi OLED flight/status monitors)
    "orb4_signage_plate",     # -> MI_PBR_SignagePlate       (2K sci-fi illuminated bay signage & stencils)
]
ORB4_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(ORB4_SLOTS)}

# Hard-Surface Bevel Buckets: (bevel_width_m, segments, sharp_angle_deg)
ORB4_BUCKETS: dict[str, tuple[float, int, float]] = {
    "mega":   (0.18,  2, 26.0),  # Primary station hull plates, dome plinths, hangar vaults
    "shell":  (0.085, 2, 25.0),  # Secondary armor panels, arch ribs, gantry towers, claw jaws
    "frame":  (0.036, 1, 26.0),  # Mullions, louvers, railings, container ribs, brackets
    "detail": (0.015, 1, 30.0),  # Fasteners, bolts, clamps, valves, latches, antennas
    "smooth": (0.0,   0, 56.0),  # Cylinders, pistons, curved sweeps, dishes, bellows, spheres
    "raw":    (0.0,   0, 32.0),  # Emissive strips, obsidian shutter panes, flat pads, UV quads
}


# ===========================================================================
# 2. Real Scanned CC0 Aerospace PBR Materials (100% Opaque — ZERO Glass!)
# ===========================================================================
def _add_aerospace_panel_seams(
    mat: bpy.types.Material,
    *,
    panel_scale: float = 0.24,
    seam_width: float = 0.028,
    seam_darken: float = 0.58,
    panel_var: float = 0.09,
    seam_bump: float = 0.55,
    rough_var: float = 0.09,
) -> bpy.types.Material:
    """Enhances a real scanned CC0 PBR material with crisp 3D aerospace hull panel seams,
    subtle panel-to-panel tonal & roughness variation, and recessed seam grooves."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return mat

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-340, -1260)

    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-120, -1380)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    abs_z = nt.nodes.new("ShaderNodeMath")
    abs_z.operation = "ABSOLUTE"
    abs_z.location = (60, -1380)
    nt.links.new(sep_n.outputs["Z"], abs_z.inputs[0])

    abs_x = nt.nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    abs_x.location = (60, -1520)
    nt.links.new(sep_n.outputs["X"], abs_x.inputs[0])

    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-120, -1100)
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    def _make_plate_brick(sx, sy, loc):
        comb = nt.nodes.new("ShaderNodeCombineXYZ")
        comb.location = (loc[0] - 180, loc[1])
        nt.links.new(sx, comb.inputs["X"])
        nt.links.new(sy, comb.inputs["Y"])
        brk = nt.nodes.new("ShaderNodeTexBrick")
        brk.location = loc
        brk.offset = 0.0
        brk.offset_frequency = 1
        brk.squash = 1.0
        brk.inputs["Scale"].default_value = panel_scale * 0.65
        brk.inputs["Mortar Size"].default_value = min(seam_width, 0.011)
        brk.inputs["Mortar Smooth"].default_value = 0.25
        brk.inputs["Bias"].default_value = 0.0
        brk.inputs["Brick Width"].default_value = 1.65
        brk.inputs["Row Height"].default_value = 1.15
        lo = max(0.84, 1.0 - panel_var * 0.65)
        hi = min(1.08, 1.0 + panel_var * 0.55)
        sd = max(seam_darken, 0.72)
        brk.inputs["Color1"].default_value = (lo, lo, lo, 1.0)
        brk.inputs["Color2"].default_value = (hi, hi, hi, 1.0)
        brk.inputs["Mortar"].default_value = (sd, sd, sd, 1.0)
        nt.links.new(comb.outputs["Vector"], brk.inputs["Vector"])
        return brk

    b_xy = _make_plate_brick(sep_p.outputs["X"], sep_p.outputs["Y"], (460, -960))
    b_xz = _make_plate_brick(sep_p.outputs["X"], sep_p.outputs["Z"], (460, -1240))
    b_yz = _make_plate_brick(sep_p.outputs["Y"], sep_p.outputs["Z"], (460, -1520))

    w_x = nt.nodes.new("ShaderNodeMapRange")
    w_x.location = (240, -1520)
    w_x.clamp = True
    w_x.inputs["From Min"].default_value = 0.45
    w_x.inputs["From Max"].default_value = 0.72
    nt.links.new(abs_x.outputs["Value"], w_x.inputs["Value"])

    w_z = nt.nodes.new("ShaderNodeMapRange")
    w_z.location = (240, -1360)
    w_z.clamp = True
    w_z.inputs["From Min"].default_value = 0.52
    w_z.inputs["From Max"].default_value = 0.78
    nt.links.new(abs_z.outputs["Value"], w_z.inputs["Value"])

    c_side = pbr._mix_rgba(nt, "MIX", w_x.outputs["Result"], b_xz.outputs["Color"], b_yz.outputs["Color"], loc=(700, -1260), clamp_result=False)
    c_plate = pbr._mix_rgba(nt, "MIX", w_z.outputs["Result"], c_side, b_xy.outputs["Color"], loc=(860, -1160), clamp_result=False)

    f_side = pbr._mix_float(nt, w_x.outputs["Result"], b_xz.outputs["Fac"], b_yz.outputs["Fac"], loc=(700, -1480))
    f_seam = pbr._mix_float(nt, w_z.outputs["Result"], f_side, b_xy.outputs["Fac"], loc=(860, -1440))

    col_in = bsdf.inputs["Base Color"]
    if col_in.is_linked:
        orig_col = col_in.links[0].from_socket
        new_col = pbr._mix_rgba(nt, "MULTIPLY", 0.90, orig_col, c_plate, loc=(1020, 320), clamp_result=True)
        nt.links.new(new_col, col_in)

    r_in = bsdf.inputs["Roughness"]
    if r_in.is_linked:
        orig_r = r_in.links[0].from_socket
        plate_r_shift = pbr._map_range(nt, c_plate, 0.88, 1.08, -rough_var, +rough_var, loc=(960, -80))
        r_var = pbr._math(nt, "ADD", orig_r, plate_r_shift, loc=(1100, -80), use_clamp=True)
        r_final = pbr._mix_float(nt, f_seam, r_var, 0.86, loc=(1240, -80))
        nt.links.new(r_final, r_in)

    n_in = bsdf.inputs["Normal"]
    inv_seam = pbr._math(nt, "SUBTRACT", 1.0, f_seam, loc=(1020, -1440), use_clamp=True)
    seam_bump_node = nt.nodes.new("ShaderNodeBump")
    seam_bump_node.location = (1180, -1380)
    seam_bump_node.inputs["Strength"].default_value = min(seam_bump, 0.26)
    seam_bump_node.inputs["Distance"].default_value = 0.016
    nt.links.new(inv_seam, seam_bump_node.inputs["Height"])
    if n_in.is_linked:
        orig_n = n_in.links[0].from_socket
        nt.links.new(orig_n, seam_bump_node.inputs["Normal"])
    nt.links.new(seam_bump_node.outputs["Normal"], n_in)
    return mat


def _make_obsidian_shutter_mat(
    name: str,
    tint: tuple[float, float, float] = (0.022, 0.048, 0.095),
) -> bpy.types.Material:
    """100% Opaque dark mirror-anodized obsidian glazing / sun-baffle shader (ZERO translucency!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*tint, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.88
    bsdf.inputs["Roughness"].default_value = 0.065
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.80)
    pbr._set_input_if_exists(bsdf, "Coat Roughness", 0.03)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.use_fake_user = True
    return mat


def _make_dark_recess_mat(name: str) -> bpy.types.Material:
    """100% Opaque deep matte mechanical recess & bellows seal shader."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.035, 0.040, 0.048, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.18
    bsdf.inputs["Roughness"].default_value = 0.88
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.15)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.use_fake_user = True
    return mat


def _make_gltf_atlas_material(
    mat_name: str,
    atlas_path: str,
    emission_strength: float = 0.85,
    roughness: float = 0.22,
) -> bpy.types.Material:
    """glTF-native UV-mapped atlas material with direct Image -> BaseColor & Emission links
    so textures embed cleanly inside `.glb` exports without blowing out to solid white!"""
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.08
    pbr._set_input_if_exists(bsdf, "Emission Strength", emission_strength)

    if os.path.exists(atlas_path):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.extension = "CLIP"
        img_key = f"orb4_atlas_{os.path.basename(atlas_path)}"
        img = bpy.data.images.get(img_key)
        if img is None:
            img = bpy.data.images.load(atlas_path, check_existing=True)
            img.name = img_key
        try:
            img.colorspace_settings.name = "sRGB"
        except Exception:
            pass
        tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if bsdf.inputs.get("Emission Color") is not None:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.12, 0.24, 0.34, 1.0)
        if bsdf.inputs.get("Emission Color") is not None:
            bsdf.inputs["Emission Color"].default_value = (0.12, 0.45, 0.65, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.use_fake_user = True
    return mat


def build_orb4_materials() -> dict[str, bpy.types.Material]:
    """Builds the 24-slot Star Citizen Orbital v4 Specialty dark weathered metallic PBR library.

    Aesthetic: Port Tressler / Seraphim / Everus Harbor dark weathered gunmetal, brushed titanium,
    matte tactical slate armor, aged bronze-gold MLI foil, and restrained crisp warm-amber /
    cool-white / ice-cyan navigation & hangar strip lights. ZERO toy colors, ZERO translucent glass!
    """
    pearl_mat = _add_aerospace_panel_seams(
        pbr.get_layered_material(
            "orb4_pearl_hull", "brushed_titanium",
            tint=(0.52, 0.55, 0.60), climate="none", climate_amount=0.0,
            wealth=0.78, wear=0.28, uv_scale=0.34, triplanar=True,
            rough_bias=-0.02, metallic_override=0.62, bump_strength=0.24,
        ),
        panel_scale=0.24, seam_width=0.010, seam_darken=0.74, panel_var=0.07, seam_bump=0.22, rough_var=0.06,
    )
    ceramic_mat = _add_aerospace_panel_seams(
        pbr.get_layered_material(
            "orb4_ceramic_warm", "interior_plaster",
            tint=(0.64, 0.61, 0.56), climate="none", climate_amount=0.0,
            wealth=0.82, wear=0.18, uv_scale=0.42, triplanar=True,
            rough_bias=-0.08, metallic_override=0.14, bump_strength=0.16,
        ),
        panel_scale=0.34, seam_width=0.009, seam_darken=0.78, panel_var=0.05, seam_bump=0.16, rough_var=0.05,
    )
    titanium_mat = _add_aerospace_panel_seams(
        pbr.get_layered_material(
            "orb4_titanium_silver", "brushed_titanium",
            tint=(0.34, 0.38, 0.44), climate="none", climate_amount=0.0,
            wealth=0.76, wear=0.32, uv_scale=0.40, triplanar=True,
            rough_bias=-0.04, metallic_override=0.86, bump_strength=0.28,
        ),
        panel_scale=0.26, seam_width=0.010, seam_darken=0.72, panel_var=0.08, seam_bump=0.22, rough_var=0.07,
    )
    slate_armor_mat = _add_aerospace_panel_seams(
        pbr.get_layered_material(
            "orb4_slate_armor", "brushed_titanium",
            tint=(0.16, 0.19, 0.24), climate="none", climate_amount=0.0,
            wealth=0.72, wear=0.38, uv_scale=0.38, triplanar=True,
            rough_bias=0.02, metallic_override=0.78, bump_strength=0.30,
        ),
        panel_scale=0.24, seam_width=0.010, seam_darken=0.70, panel_var=0.08, seam_bump=0.24, rough_var=0.07,
    )
    gunmetal_mat = _add_aerospace_panel_seams(
        pbr.get_layered_material(
            "orb4_gunmetal_dark", "brushed_titanium",
            tint=(0.075, 0.088, 0.108), climate="none", climate_amount=0.0,
            wealth=0.70, wear=0.38, uv_scale=0.46, triplanar=True,
            rough_bias=0.02, metallic_override=0.88, bump_strength=0.30,
        ),
        panel_scale=0.30, seam_width=0.010, seam_darken=0.68, panel_var=0.07, seam_bump=0.24, rough_var=0.07,
    )
    slate_deck_mat = _add_aerospace_panel_seams(
        pbr.get_layered_material(
            "orb4_slate_deck", "concrete_brutalist",
            tint=(0.13, 0.15, 0.19), climate="none", climate_amount=0.0,
            wealth=0.80, wear=0.28, uv_scale=0.46, triplanar=True,
            rough_bias=-0.18, metallic_override=0.24, bump_strength=0.22,
        ),
        panel_scale=0.44, seam_width=0.009, seam_darken=0.74, panel_var=0.06, seam_bump=0.18, rough_var=0.06,
    )

    mats: dict[str, bpy.types.Material] = {
        "orb4_pearl_hull": pearl_mat,
        "orb4_ceramic_warm": ceramic_mat,
        "orb4_titanium_silver": titanium_mat,
        "orb4_slate_armor": slate_armor_mat,
        "orb4_gunmetal_dark": gunmetal_mat,
        "orb4_obsidian_shutter": _make_obsidian_shutter_mat("orb4_obsidian_shutter", tint=(0.015, 0.030, 0.054)),
        "orb4_dark_recess": _make_dark_recess_mat("orb4_dark_recess"),
        "orb4_slate_deck": slate_deck_mat,
        "orb4_grate_catwalk": pbr.get_layered_material(
            "orb4_grate_catwalk", "rusty_grate",
            tint=(0.20, 0.23, 0.27), climate="none", climate_amount=0.0,
            wealth=0.58, wear=0.54, uv_scale=1.10, triplanar=True,
            rough_bias=0.06, metallic_override=0.84, bump_strength=0.95,
        ),
        "orb4_gold_foil": pbr.get_layered_material(
            "orb4_gold_foil", "brushed_titanium",
            tint=(0.50, 0.37, 0.15), climate="none", climate_amount=0.0,
            wealth=0.76, wear=0.38, uv_scale=0.88, triplanar=True,
            rough_bias=-0.04, metallic_override=0.92, bump_strength=0.82,
        ),
        "orb4_hazard_yellow": _add_aerospace_panel_seams(
            pbr.get_layered_material(
                "orb4_hazard_yellow", "painted_steel",
                tint=(0.50, 0.37, 0.11), climate="none", climate_amount=0.0,
                wealth=0.52, wear=0.64, uv_scale=0.55, triplanar=True,
                rough_bias=0.08, metallic_override=0.40, bump_strength=0.50,
            ),
            panel_scale=0.48, seam_width=0.024, seam_darken=0.44, panel_var=0.10, seam_bump=0.42, rough_var=0.10,
        ),
        "orb4_accent_orange": _add_aerospace_panel_seams(
            pbr.get_layered_material(
                "orb4_accent_orange", "painted_steel",
                tint=(0.38, 0.18, 0.08), climate="none", climate_amount=0.0,
                wealth=0.52, wear=0.66, uv_scale=0.55, triplanar=True,
                rough_bias=0.08, metallic_override=0.42, bump_strength=0.50,
            ),
            panel_scale=0.45, seam_width=0.024, seam_darken=0.44, panel_var=0.10, seam_bump=0.44, rough_var=0.10,
        ),
        "orb4_accent_blue": _add_aerospace_panel_seams(
            pbr.get_layered_material(
                "orb4_accent_blue", "painted_steel",
                tint=(0.12, 0.19, 0.27), climate="none", climate_amount=0.0,
                wealth=0.60, wear=0.56, uv_scale=0.55, triplanar=True,
                rough_bias=0.04, metallic_override=0.58, bump_strength=0.46,
            ),
            panel_scale=0.45, seam_width=0.024, seam_darken=0.44, panel_var=0.10, seam_bump=0.44, rough_var=0.09,
        ),
        "orb4_accent_red": _add_aerospace_panel_seams(
            pbr.get_layered_material(
                "orb4_accent_red", "painted_steel",
                tint=(0.32, 0.11, 0.10), climate="none", climate_amount=0.0,
                wealth=0.52, wear=0.64, uv_scale=0.55, triplanar=True,
                rough_bias=0.06, metallic_override=0.44, bump_strength=0.48,
            ),
            panel_scale=0.45, seam_width=0.024, seam_darken=0.44, panel_var=0.10, seam_bump=0.44, rough_var=0.09,
        ),
        "orb4_container_olive": _add_aerospace_panel_seams(
            pbr.get_layered_material(
                "orb4_container_olive", "painted_steel",
                tint=(0.15, 0.19, 0.16), climate="none", climate_amount=0.0,
                wealth=0.50, wear=0.66, uv_scale=0.55, triplanar=True,
                rough_bias=0.08, metallic_override=0.46, bump_strength=0.50,
            ),
            panel_scale=0.45, seam_width=0.024, seam_darken=0.44, panel_var=0.10, seam_bump=0.46, rough_var=0.10,
        ),
        "orb4_solar_cell": _add_aerospace_panel_seams(
            pbr.get_layered_material(
                "orb4_solar_cell", "brushed_titanium",
                tint=(0.03, 0.08, 0.18), climate="none", climate_amount=0.0,
                wealth=0.86, wear=0.22, uv_scale=0.70, triplanar=True,
                rough_bias=-0.18, metallic_override=0.80, bump_strength=0.30,
            ),
            panel_scale=1.10, seam_width=0.024, seam_darken=0.36, panel_var=0.08, seam_bump=0.34, rough_var=0.06,
        ),
        "orb4_pad_deck": pbr.make_scifi_pad_material("orb4_pad_deck", climate="none", wealth=0.66),
        "orb4_emi_cyan": pbr.get_emissive_material("orb4_emi_cyan", (0.24, 0.84, 1.00), strength=5.0),
        "orb4_emi_amber": pbr.get_emissive_material("orb4_emi_amber", (1.00, 0.56, 0.14), strength=4.8),
        "orb4_emi_warm": pbr.get_emissive_material("orb4_emi_warm", (1.00, 0.78, 0.46), strength=3.0),
        "orb4_emi_radiator": pbr.get_emissive_material("orb4_emi_radiator", (0.96, 0.15, 0.02), strength=5.6),
        "orb4_emi_red": pbr.get_emissive_material("orb4_emi_red", (1.00, 0.08, 0.04), strength=8.5),
        "orb4_ui_screen": _make_gltf_atlas_material(
            "orb4_ui_screen", mk.UI_ATLAS_PATH, emission_strength=1.35, roughness=0.14,
        ),
        "orb4_signage_plate": _make_gltf_atlas_material(
            "orb4_signage_plate", mk.SIGNAGE_ATLAS_PATH, emission_strength=0.62, roughness=0.26,
        ),
    }
    return mats


# ===========================================================================
# 3. Walkable Collider Builder (`_c.glb` for Enterable Concourse & Hangar)
# ===========================================================================
class ColliderBuilder:
    """Records axis-aligned or rotated walkable collision boxes for `<part_id>_c.glb`."""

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

    def shift_z(self, dz: float) -> None:
        if abs(dz) < 1e-7:
            return
        self.boxes = [((c[0], c[1], c[2] + dz), s, r) for (c, s, r) in self.boxes]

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
# 4. Sculptural Aerospace CAD Builder (`OrbitalV4Builder`)
# ===========================================================================
def _rot_mat(rot: tuple[float, float, float]) -> Matrix:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


def chamfer_rect_pts(sx: float, sy: float, cut: float) -> list[tuple[float, float]]:
    hx, hy = sx * 0.5, sy * 0.5
    c = min(cut, hx * 0.88, hy * 0.88)
    return [
        (-hx + c, -hy), (hx - c, -hy),
        (hx, -hy + c), (hx, hy - c),
        (hx - c, hy), (-hx + c, hy),
        (-hx, hy - c), (-hx, -hy + c),
    ]


def polygon_pts(radius: float, n: int = 16, rot_rad: float = 0.0) -> list[tuple[float, float]]:
    return [
        (math.cos(rot_rad + 2.0 * math.pi * i / n) * radius,
         math.sin(rot_rad + 2.0 * math.pi * i / n) * radius)
        for i in range(n)
    ]


class OrbitalV4Builder:
    """High-craft Star Citizen aerospace hard-surface CAD builder with exact z_min == 0.0000."""

    def __init__(self, name: str):
        self.name = name
        self.buckets: dict[str, bmesh.types.BMesh] = {}
        self.uv_quads: list[tuple[list[tuple[float, float, float]], str, tuple[float, float, float, float]]] = []
        self._xform_stack: list[Matrix] = [Matrix.Identity(4)]
        self.collider = ColliderBuilder(name)

    @property
    def xform(self) -> Matrix:
        return self._xform_stack[-1]

    def push_xform(self, mat4: Matrix) -> None:
        self._xform_stack.append(self._xform_stack[-1] @ mat4)

    def pop_xform(self) -> None:
        if len(self._xform_stack) > 1:
            self._xform_stack.pop()

    def _bm(self, bucket: str) -> bmesh.types.BMesh:
        eff = bucket if bucket in ORB4_BUCKETS else "detail"
        bm = self.buckets.get(eff)
        if bm is None:
            bm = bmesh.new()
            self.buckets[eff] = bm
        return bm

    def _tag(self, faces, mat: str) -> None:
        idx = ORB4_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def _xf(self, m: Matrix) -> Matrix:
        return self.xform @ m

    # -- Core Primitives --

    def box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: str = "orb4_pearl_hull",
        bucket: str = "shell",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        sx, sy, sz = float(size[0]), float(size[1]), float(size[2])
        if sx <= 1e-4 or sy <= 1e-4 or sz <= 1e-4:
            return
        bm = self._bm(bucket)
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot) @ Matrix.Diagonal((sx, sy, sz, 1.0)))
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def chamfer_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        cut: float = 0.45,
        mat: str = "orb4_pearl_hull",
        bucket: str = "shell",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        axis: str = "Z",
    ) -> None:
        sx, sy, sz = size
        if axis == "Z":
            self.extrude_poly(chamfer_rect_pts(sx, sy, cut), sz, axis="Z", center=center, mat=mat, bucket=bucket, rot=rot)
        elif axis == "Y":
            self.extrude_poly(chamfer_rect_pts(sx, sz, cut), sy, axis="Y", center=center, mat=mat, bucket=bucket, rot=rot)
        else:
            self.extrude_poly(chamfer_rect_pts(sy, sz, cut), sx, axis="X", center=center, mat=mat, bucket=bucket, rot=rot)

    def extrude_poly(
        self,
        pts_2d: list[tuple[float, float]],
        depth: float,
        axis: str = "Z",
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "orb4_pearl_hull",
        bucket: str = "shell",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        n = len(pts_2d)
        if n < 3 or depth <= 1e-4:
            return
        area = sum(pts_2d[i][0] * pts_2d[(i + 1) % n][1] - pts_2d[(i + 1) % n][0] * pts_2d[i][1] for i in range(n))
        pts = list(pts_2d) if area >= 0.0 else list(reversed(pts_2d))
        hd = depth * 0.5
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)

        def _p3(a: float, b: float, d: float) -> Vector:
            if axis == "Z":
                return m @ Vector((a, b, d))
            if axis == "Y":
                return m @ Vector((a, d, b))
            return m @ Vector((d, a, b))

        v0 = [bm.verts.new(_p3(a, b, -hd)) for a, b in pts]
        v1 = [bm.verts.new(_p3(a, b, +hd)) for a, b in pts]
        faces = []
        try:
            faces.append(bm.faces.new(list(reversed(v0)) if axis != "Y" else v0))
        except ValueError:
            pass
        try:
            faces.append(bm.faces.new(v1 if axis != "Y" else list(reversed(v1))))
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                if axis != "Y":
                    faces.append(bm.faces.new([v0[i], v0[j], v1[j], v1[i]]))
                else:
                    faces.append(bm.faces.new([v0[i], v1[i], v1[j], v0[j]]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def loft_sections(
        self,
        rings: list[list[tuple[float, float, float]]],
        mat: str = "orb4_pearl_hull",
        bucket: str = "smooth",
        cap_bottom: bool = True,
        cap_top: bool = True,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        if len(rings) < 2 or len(rings[0]) < 3:
            return
        n = len(rings[0])
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)
        vrings = [[bm.verts.new(m @ Vector(p)) for p in ring] for ring in rings]
        faces = []
        for k in range(len(vrings) - 1):
            r0, r1 = vrings[k], vrings[k + 1]
            for i in range(n):
                j = (i + 1) % n
                try:
                    faces.append(bm.faces.new([r0[i], r0[j], r1[j], r1[i]]))
                except ValueError:
                    pass
        if cap_bottom:
            try:
                faces.append(bm.faces.new(list(reversed(vrings[0]))))
            except ValueError:
                pass
        if cap_top:
            try:
                faces.append(bm.faces.new(vrings[-1]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def lathe(
        self,
        profile_rz: list[tuple[float, float]],
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        segs: int = 32,
        mat: str = "orb4_pearl_hull",
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        closed: bool = True,
    ) -> None:
        if len(profile_rz) < 2:
            return
        rings: list[list[tuple[float, float, float]]] = []
        for r, z in profile_rz:
            rr = max(1e-3, r)
            ring = [
                (math.cos(2.0 * math.pi * i / segs) * rr, math.sin(2.0 * math.pi * i / segs) * rr, z)
                for i in range(segs)
            ]
            rings.append(ring)
        self.loft_sections(rings, mat=mat, bucket=bucket, cap_bottom=closed, cap_top=closed, center=center, rot=rot)

    def sweep_arc_profile(
        self,
        profile_rz: list[tuple[float, float]],
        radius: float,
        angle0_deg: float,
        angle1_deg: float,
        n_segs: int = 28,
        mat: str = "orb4_pearl_hull",
        bucket: str = "smooth",
        cap_ends: bool = True,
        arc_center_xy: tuple[float, float] = (0.0, 0.0),
    ) -> None:
        """Sweeps a closed 2D cross-section `(dr, dz)` around Z at radial offset `radius` from angle0 to angle1."""
        cx, cy = arc_center_xy
        rings: list[list[tuple[float, float, float]]] = []
        for s in range(n_segs + 1):
            t = s / n_segs
            ang = math.radians(angle0_deg + (angle1_deg - angle0_deg) * t)
            ca, sa = math.cos(ang), math.sin(ang)
            ring = [(cx + (radius + dr) * ca, cy + (radius + dr) * sa, dz) for (dr, dz) in profile_rz]
            rings.append(ring)
        do_cap = cap_ends and (abs(angle1_deg - angle0_deg) < 359.9)
        self.loft_sections(rings, mat=mat, bucket=bucket, cap_bottom=do_cap, cap_top=do_cap)

    def sweep_arch_rib(
        self,
        pts: list[tuple[float, float, float]],
        width: float,
        depth: float,
        mat: str = "orb4_titanium_silver",
        bucket: str = "smooth",
        axis_ref: tuple[float, float, float] = (0.0, 1.0, 0.0),
    ) -> None:
        """Sweeps a chamfered octagonal structural beam/arch rib along a 3D curve."""
        if len(pts) < 2:
            return
        vs = [Vector(p) for p in pts]
        ref = Vector(axis_ref).normalized()
        rings: list[list[tuple[float, float, float]]] = []
        hw, hd = width * 0.5, depth * 0.5
        c = min(hw, hd) * 0.28
        for i, p in enumerate(vs):
            if i == 0:
                tang = (vs[1] - vs[0]).normalized()
            elif i == len(vs) - 1:
                tang = (vs[-1] - vs[-2]).normalized()
            else:
                tang = (vs[i + 1] - vs[i - 1]).normalized()
            side = ref.cross(tang)
            if side.length < 1e-4:
                side = Vector((1.0, 0.0, 0.0)).cross(tang)
            side.normalize()
            up = tang.cross(side).normalized()
            ring = [
                tuple(p - side * (hw - c) - up * hd),
                tuple(p + side * (hw - c) - up * hd),
                tuple(p + side * hw       - up * (hd - c)),
                tuple(p + side * hw       + up * (hd - c)),
                tuple(p + side * (hw - c) + up * hd),
                tuple(p - side * (hw - c) + up * hd),
                tuple(p - side * hw       + up * (hd - c)),
                tuple(p - side * hw       - up * (hd - c)),
            ]
            rings.append(ring)
        self.loft_sections(rings, mat=mat, bucket=bucket, cap_bottom=True, cap_top=True)

    def cylinder(
        self,
        center: tuple[float, float, float],
        radius: float,
        height: float,
        mat: str = "orb4_titanium_silver",
        segs: int = 20,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        r_top: float | None = None,
        cap_ends: bool = True,
    ) -> None:
        if radius <= 1e-4 or height <= 1e-4:
            return
        bm = self._bm(bucket)
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        res = bmesh.ops.create_cone(
            bm, cap_ends=cap_ends, cap_tris=False, segments=segs,
            radius1=radius, radius2=(radius if r_top is None else max(1e-4, r_top)),
            depth=height, matrix=m,
        )
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def ring(
        self,
        center: tuple[float, float, float],
        r_out: float,
        r_in: float,
        height: float,
        mat: str = "orb4_titanium_silver",
        segs: int = 32,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        if r_out <= r_in + 1e-4 or height <= 1e-4:
            return
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)
        hz = height * 0.5
        ob, ot, ib, it = [], [], [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            ob.append(bm.verts.new(m @ Vector((ca * r_out, sa * r_out, -hz))))
            ot.append(bm.verts.new(m @ Vector((ca * r_out, sa * r_out, +hz))))
            ib.append(bm.verts.new(m @ Vector((ca * r_in, sa * r_in, -hz))))
            it.append(bm.verts.new(m @ Vector((ca * r_in, sa * r_in, +hz))))
        faces = []
        for i in range(segs):
            j = (i + 1) % segs
            for quad in (
                (ob[i], ob[j], ot[j], ot[i]),
                (ib[j], ib[i], it[i], it[j]),
                (ot[i], ot[j], it[j], it[i]),
                (ib[i], ib[j], ob[j], ob[i]),
            ):
                try:
                    faces.append(bm.faces.new(quad))
                except ValueError:
                    pass
        self._tag(faces, mat)

    def beam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        depth: float,
        mat: str = "orb4_gunmetal_dark",
        bucket: str = "frame",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-4:
            return
        mid = (v0 + v1) * 0.5
        q = d.normalized().to_track_quat("Z", "Y")
        m = self._xf(Matrix.Translation(mid) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((width, depth, length, 1.0)))
        bm = self._bm(bucket)
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def tube(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float,
        mat: str = "orb4_gunmetal_dark",
        segs: int = 12,
        bucket: str = "smooth",
        r1: float | None = None,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-4:
            return
        mid = (v0 + v1) * 0.5
        q = d.normalized().to_track_quat("Z", "Y")
        m = self._xf(Matrix.Translation(mid) @ q.to_matrix().to_4x4())
        bm = self._bm(bucket)
        res = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=radius, radius2=(radius if r1 is None else r1),
            depth=length, matrix=m,
        )
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def sphere(
        self,
        center: tuple[float, float, float],
        radius: float | tuple[float, float, float],
        mat: str = "orb4_pearl_hull",
        u_segs: int = 20,
        v_segs: int = 14,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        bm = self._bm(bucket)
        rx, ry, rz = (radius, radius, radius) if isinstance(radius, (int, float)) else radius
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot) @ Matrix.Diagonal((rx, ry, rz, 1.0)))
        res = bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=1.0, matrix=m)
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def sweep_polyline(
        self,
        pts: list[tuple[float, float, float]],
        radius: float = 0.14,
        ring_segs: int = 10,
        mat: str = "orb4_titanium_silver",
        bucket: str = "smooth",
        cap_ends: bool = True,
    ) -> None:
        if len(pts) < 2 or radius <= 1e-4:
            return
        vs = [Vector(p) for p in pts]
        rings: list[list[tuple[float, float, float]]] = []
        n = max(4, int(ring_segs))
        for i, p in enumerate(vs):
            if i == 0:
                tang = vs[1] - vs[0]
            elif i == len(vs) - 1:
                tang = vs[-1] - vs[-2]
            else:
                tang = vs[i + 1] - vs[i - 1]
            if tang.length < 1e-6:
                continue
            tang = tang.normalized()
            ref = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.92 else Vector((1.0, 0.0, 0.0))
            side = tang.cross(ref).normalized()
            up = side.cross(tang).normalized()
            ring = [
                tuple(p + (side * math.cos(2.0 * math.pi * k / n) + up * math.sin(2.0 * math.pi * k / n)) * radius)
                for k in range(n)
            ]
            rings.append(ring)
        if len(rings) >= 2:
            self.loft_sections(rings, mat=mat, bucket=bucket, cap_bottom=cap_ends, cap_top=cap_ends)

    # -- Star Citizen Aerospace Sub-Assemblies --

    def truss_span(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        height: float,
        n_bays: int = 8,
        chord_r: float = 0.22,
        mat: str = "orb4_gunmetal_dark",
        chord_mat: str | None = None,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        if axis.length < 1e-3:
            return
        cmat = chord_mat or mat
        u = axis.normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(u.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        side = u.cross(ref).normalized()
        up = side.cross(u).normalized()
        hw, hh = width * 0.5, height * 0.5
        for sx in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                off = side * (sx * hw) + up * (sz * hh)
                self.tube(tuple(v0 + off), tuple(v1 + off), chord_r, cmat, segs=8, bucket="smooth")
        for i in range(n_bays):
            t0, t1 = i / n_bays, (i + 1) / n_bays
            c0, c1 = v0.lerp(v1, t0), v0.lerp(v1, t1)
            for sx in (-1.0, 1.0):
                so = side * (sx * hw)
                pb0, pt0 = c0 + so - up * hh, c0 + so + up * hh
                pb1, pt1 = c1 + so - up * hh, c1 + so + up * hh
                self.tube(tuple(pb0), tuple(pt0), chord_r * 0.62, mat, segs=6, bucket="smooth")
                if i % 2 == 0:
                    self.tube(tuple(pb0), tuple(pt1), chord_r * 0.64, mat, segs=6, bucket="smooth")
                else:
                    self.tube(tuple(pt0), tuple(pb1), chord_r * 0.64, mat, segs=6, bucket="smooth")
            for sz in (-1.0, 1.0):
                uo = up * (sz * hh)
                self.tube(tuple(c0 - side * hw + uo), tuple(c0 + side * hw + uo), chord_r * 0.58, mat, segs=6, bucket="smooth")
                if i % 2 == 0:
                    self.tube(tuple(c0 - side * hw + uo), tuple(c1 + side * hw + uo), chord_r * 0.54, mat, segs=6, bucket="smooth")
                else:
                    self.tube(tuple(c0 + side * hw + uo), tuple(c1 - side * hw + uo), chord_r * 0.54, mat, segs=6, bucket="smooth")

    def bolted_flange(
        self,
        center: tuple[float, float, float],
        r_pipe: float,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        n_bolts: int = 8,
        mat: str = "orb4_titanium_silver",
    ) -> None:
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        self.ring((0.0, 0.0, 0.0), r_pipe * 1.48, r_pipe * 0.94, r_pipe * 0.40, mat, segs=16, bucket="smooth")
        for i in range(n_bolts):
            a = 2.0 * math.pi * i / n_bolts
            self.cylinder(
                (math.cos(a) * r_pipe * 1.24, math.sin(a) * r_pipe * 1.24, 0.0),
                r_pipe * 0.11, r_pipe * 0.56, "orb4_gunmetal_dark", segs=6, bucket="smooth",
            )
        self.pop_xform()

    def hydraulic_piston(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        r_cyl: float = 0.42,
        mat_cyl: str = "orb4_hazard_yellow",
        mat_rod: str = "orb4_titanium_silver",
    ) -> None:
        """Heavy industrial hydraulic actuator with clevis yokes, gland collar & chrome/titanium piston rod."""
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        ln = d.length
        if ln < 0.2:
            return
        mid_cyl = v0.lerp(v1, 0.58)
        gland_a = v0.lerp(v1, 0.56)
        gland_b = v0.lerp(v1, 0.62)
        cap_b = v0.lerp(v1, 0.06)
        # Outer barrel + gland collar + end cap
        self.tube(tuple(v0), tuple(mid_cyl), r_cyl, mat_cyl, segs=16, bucket="smooth")
        self.tube(tuple(v0), tuple(cap_b), r_cyl * 1.24, "orb4_gunmetal_dark", segs=16, bucket="smooth")
        self.tube(tuple(gland_a), tuple(gland_b), r_cyl * 1.22, "orb4_gunmetal_dark", segs=16, bucket="smooth")
        # Inner gleaming rod
        self.tube(tuple(mid_cyl), tuple(v1), r_cyl * 0.56, mat_rod, segs=16, bucket="smooth")
        # End clevis pin knuckles
        self.sphere(tuple(v0), r_cyl * 1.15, "orb4_gunmetal_dark", u_segs=12, v_segs=8, bucket="smooth")
        self.sphere(tuple(v1), r_cyl * 0.90, "orb4_gunmetal_dark", u_segs=12, v_segs=8, bucket="smooth")
        # Hydraulic supply line along barrel
        u = d.normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(u.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        side = u.cross(ref).normalized()
        off = side * (r_cyl * 1.28)
        self.tube(tuple(v0.lerp(v1, 0.08) + off), tuple(v0.lerp(v1, 0.54) + off), r_cyl * 0.14, "orb4_gold_foil", segs=8, bucket="smooth")

    def hazard_chevron_bar(
        self,
        center: tuple[float, float, float],
        length: float,
        width: float,
        thickness: float,
        n_stripes: int = 8,
        axis: str = "X",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Crisp alternating yellow & dark-gunmetal industrial hazard stripe bar."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        seg_l = length / max(1, n_stripes)
        for i in range(n_stripes):
            pos = -length * 0.5 + (i + 0.5) * seg_l
            m_slot = "orb4_hazard_yellow" if (i % 2 == 0) else "orb4_gunmetal_dark"
            if axis == "X":
                self.box((pos, 0.0, 0.0), (seg_l * 0.96, width, thickness), m_slot, bucket="detail")
            elif axis == "Y":
                self.box((0.0, pos, 0.0), (width, seg_l * 0.96, thickness), m_slot, bucket="detail")
            else:
                self.box((0.0, 0.0, pos), (width, thickness, seg_l * 0.96), m_slot, bucket="detail")
        self.pop_xform()

    def louver_bank(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        depth: float,
        n_blades: int = 8,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        frame_mat: str = "orb4_titanium_silver",
        blade_mat: str = "orb4_gunmetal_dark",
    ) -> None:
        """Recessed mechanical heat-vent louver bank with angled blades and dark cavity backing."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        ft = max(0.08, min(width, height) * 0.07)
        self.box((0.0, depth * 0.28, 0.0), (width - ft, depth * 0.35, height - ft), "orb4_dark_recess", bucket="raw")
        self.box((0.0, 0.0, +height * 0.5 - ft * 0.5), (width, depth, ft), frame_mat, bucket="frame")
        self.box((0.0, 0.0, -height * 0.5 + ft * 0.5), (width, depth, ft), frame_mat, bucket="frame")
        self.box((-width * 0.5 + ft * 0.5, 0.0, 0.0), (ft, depth, height - ft * 1.8), frame_mat, bucket="frame")
        self.box((+width * 0.5 - ft * 0.5, 0.0, 0.0), (ft, depth, height - ft * 1.8), frame_mat, bucket="frame")
        inner_h = height - ft * 2.2
        for i in range(n_blades):
            bz = -inner_h * 0.5 + (i + 0.5) * (inner_h / n_blades)
            self.box(
                (0.0, -depth * 0.06, bz),
                (width - ft * 2.2, depth * 0.68, max(0.04, inner_h / (n_blades * 3.2))),
                blade_mat, bucket="detail", rot=(math.radians(24.0), 0.0, 0.0),
            )
        self.pop_xform()

    def greeble_panel_bay(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        depth: float,
        *,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        frame_mat: str = "orb4_titanium_silver",
        panel_mat: str = "orb4_slate_armor",
        n_pipes: int = 3,
        add_screen: bool = False,
        emi_mat: str | None = "orb4_emi_cyan",
    ) -> None:
        """Recessed Star Citizen mechanical bulkhead bay with access doors, pipe manifolds, valves & status LEDs."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        ft = max(0.10, min(width, height) * 0.06)
        # Deep dark cavity recess + perimeter beveled collar frame
        self.box((0.0, depth * 0.30, 0.0), (width - ft, depth * 0.32, height - ft), "orb4_dark_recess", bucket="raw")
        self.box((0.0, 0.0, +height * 0.5 - ft * 0.5), (width, depth, ft), frame_mat, bucket="frame")
        self.box((0.0, 0.0, -height * 0.5 + ft * 0.5), (width, depth, ft), frame_mat, bucket="frame")
        self.box((-width * 0.5 + ft * 0.5, 0.0, 0.0), (ft, depth, height - ft * 1.6), frame_mat, bucket="frame")
        self.box((+width * 0.5 - ft * 0.5, 0.0, 0.0), (ft, depth, height - ft * 1.6), frame_mat, bucket="frame")
        # Stepped interior armor access doors + recessed handles & corner fasteners
        door_w = (width - ft * 2.6) * 0.46
        door_h = (height - ft * 2.4) * 0.58
        for sx in (-1.0, +1.0):
            dx = sx * (door_w * 0.54)
            self.chamfer_box((dx, depth * 0.08, -height * 0.14), (door_w, depth * 0.28, door_h), cut=min(0.14, door_w * 0.12), mat=panel_mat, bucket="frame", axis="Y")
            self.box((dx - sx * door_w * 0.34, -depth * 0.10, -height * 0.14), (0.08, 0.10, door_h * 0.38), "orb4_titanium_silver", bucket="detail")
            for cz in (-door_h * 0.38, +door_h * 0.38):
                self.cylinder((dx + sx * door_w * 0.38, -depth * 0.08, -height * 0.14 + cz), 0.06, 0.12, "orb4_gunmetal_dark", segs=6, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        # Upper horizontal pipe manifold run with bolted clamps & valve handwheels
        pipe_z0 = height * 0.22
        for pi in range(n_pipes):
            pz = pipe_z0 + (pi - (n_pipes - 1) * 0.5) * (height * 0.095)
            p_mat = "orb4_gold_foil" if pi == 0 else ("orb4_accent_orange" if pi == 1 else "orb4_titanium_silver")
            self.tube((-width * 0.44, depth * 0.04, pz), (+width * 0.44, depth * 0.04, pz), max(0.055, depth * 0.12), p_mat, segs=8)
            for cx in (-width * 0.28, 0.0, +width * 0.28):
                self.box((cx, depth * 0.04, pz), (0.14, depth * 0.34, max(0.14, depth * 0.30)), "orb4_gunmetal_dark", bucket="detail")
        if emi_mat:
            self.box((0.0, -depth * 0.12, +height * 0.42), (width * 0.65, 0.08, 0.10), emi_mat, bucket="raw")
        if add_screen:
            self.atlas_quad((0.0, -depth * 0.14, -height * 0.14), min(1.8, width * 0.42), min(1.1, height * 0.32), atlas="ui", region="power_grid", facing="-Y")
        self.pop_xform()

    def bolt_ring(
        self,
        center: tuple[float, float, float],
        radius: float,
        n_bolts: int = 16,
        bolt_r: float = 0.09,
        bolt_h: float = 0.18,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "orb4_gunmetal_dark",
    ) -> None:
        """Machined circular ring of hex fastener heads + recessed washer collars."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        for i in range(n_bolts):
            a = 2.0 * math.pi * i / n_bolts
            px, py = math.cos(a) * radius, math.sin(a) * radius
            self.cylinder((px, py, 0.0), bolt_r * 1.45, bolt_h * 0.38, "orb4_titanium_silver", segs=8, bucket="smooth")
            self.cylinder((px, py, bolt_h * 0.32), bolt_r, bolt_h * 0.72, mat, segs=6, bucket="smooth")
        self.pop_xform()

    def catwalk_ladder(
        self,
        p_bot: tuple[float, float, float],
        height: float,
        width: float = 0.62,
        rot_z: float = 0.0,
        caged: bool = True,
    ) -> None:
        """Industrial orbital vertical access ladder with side stringers, rungs & optional safety cage."""
        self.push_xform(Matrix.Translation(Vector(p_bot)) @ Matrix.Rotation(rot_z, 4, "Z"))
        hw = width * 0.5
        for sx in (-hw, +hw):
            self.tube((sx, 0.0, 0.0), (sx, 0.0, height), 0.042, "orb4_hazard_yellow", segs=6)
        n_rungs = max(4, int(height / 0.42))
        for i in range(n_rungs):
            rz = 0.30 + i * ((height - 0.50) / max(1, n_rungs - 1))
            self.tube((-hw, 0.0, rz), (+hw, 0.0, rz), 0.028, "orb4_titanium_silver", segs=6)
        if caged and height > 3.2:
            for cz in range(3, int(height), 2):
                self.ring((0.0, -0.42, float(cz)), 0.52, 0.46, 0.06, "orb4_gunmetal_dark", segs=12, bucket="smooth")
            for a_deg in (-135.0, -90.0, -45.0):
                ar = math.radians(a_deg)
                self.tube((math.cos(ar) * 0.48, -0.42 + math.sin(ar) * 0.48, 2.5), (math.cos(ar) * 0.48, -0.42 + math.sin(ar) * 0.48, height), 0.025, "orb4_gunmetal_dark", segs=6)
        self.pop_xform()

    def console_bank(
        self,
        center: tuple[float, float, float],
        width: float = 3.2,
        rot_z: float = 0.0,
        ui_region: str = "flight_hud",
    ) -> None:
        """Detailed Star Citizen orbital control console pedestal with angled MFD screen hood & status keys."""
        self.push_xform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(rot_z, 4, "Z"))
        self.chamfer_box((0.0, 0.0, 0.52), (width, 0.92, 1.04), cut=0.14, mat="orb4_slate_armor", bucket="frame")
        self.box((0.0, -0.22, 1.08), (width * 0.94, 0.55, 0.14), "orb4_gunmetal_dark", bucket="detail", rot=(math.radians(16.0), 0.0, 0.0))
        self.chamfer_box((0.0, 0.22, 1.48), (width * 0.96, 0.36, 0.88), cut=0.12, mat="orb4_titanium_silver", bucket="frame", rot=(math.radians(-18.0), 0.0, 0.0))
        self.atlas_quad((0.0, 0.01, 1.48), width * 0.82, 0.64, atlas="ui", region=ui_region, facing="-Y", tilt_x=math.radians(-18.0))
        # Subtle glowing status strip along keyboard deck
        self.box((0.0, -0.44, 0.98), (width * 0.72, 0.06, 0.06), "orb4_emi_cyan", bucket="raw")
        for sx in (-width * 0.38, +width * 0.38):
            self.box((sx, -0.44, 0.26), (0.28, 0.16, 0.42), "orb4_gunmetal_dark", bucket="detail")
        self.pop_xform()

    def pipe_bundle_run(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        count: int = 3,
        pipe_r: float = 0.14,
        spacing: float = 0.42,
        n_clamps: int = 5,
        mats: tuple[str, ...] = ("orb4_titanium_silver", "orb4_gold_foil", "orb4_accent_orange"),
    ) -> None:
        """Parallel multi-pipe aerospace utility bundle with periodic bolted saddle clamps."""
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        if d.length < 0.2:
            return
        u = d.normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(u.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        side = u.cross(ref).normalized()
        up = side.cross(u).normalized()
        for i in range(count):
            off = side * ((i - (count - 1) * 0.5) * spacing)
            self.tube(tuple(v0 + off), tuple(v1 + off), pipe_r, mats[i % len(mats)], segs=8)
        span_w = (count - 1) * spacing + pipe_r * 3.4
        for ci in range(n_clamps):
            tf = (ci + 0.5) / n_clamps
            cm = v0.lerp(v1, tf)
            q = u.to_track_quat("Z", "Y")
            m = self._xf(Matrix.Translation(cm) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((span_w, pipe_r * 2.8, pipe_r * 1.8, 1.0)))
            bm = self._bm("detail")
            res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
            verts = set(res["verts"])
            self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], "orb4_gunmetal_dark")
        self.pop_xform() if False else None

    def floodlight_pod(
        self,
        center: tuple[float, float, float],
        scale: float = 1.0,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        emi_mat: str = "orb4_emi_warm",
    ) -> None:
        """Armored EVA / orbital gantry floodlight hood with warm/cyan LED face & beacon."""
        s = float(scale)
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot) @ Matrix.Diagonal((s, s, s, 1.0)))
        self.box((0.0, 0.0, 0.0), (1.15, 0.55, 0.68), "orb4_gunmetal_dark", bucket="detail")
        self.box((0.0, -0.26, 0.34), (1.20, 0.44, 0.08), "orb4_hazard_yellow", bucket="detail")
        self.box((0.0, -0.22, -0.34), (1.20, 0.34, 0.08), "orb4_titanium_silver", bucket="detail")
        self.box((0.0, -0.29, 0.0), (0.96, 0.08, 0.44), emi_mat, bucket="raw")
        self.cylinder((0.0, 0.0, 0.46), 0.10, 0.16, "orb4_emi_amber", segs=10, bucket="raw")
        self.pop_xform()

    def rcs_thruster_pod(
        self,
        center: tuple[float, float, float],
        scale: float = 1.0,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Aerospace 4-nozzle RCS vernier attitude-control thruster cluster pod."""
        s = float(scale)
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot) @ Matrix.Diagonal((s, s, s, 1.0)))
        self.chamfer_box((0.0, 0.0, 0.0), (1.45, 1.45, 1.20), cut=0.30, mat="orb4_titanium_silver", bucket="frame")
        self.cylinder((0.0, 0.0, 0.0), 0.50, 1.32, "orb4_gold_foil", segs=14, bucket="smooth")
        for dx, dy, r_vec in (
            ( 0.92, 0.0, (0.0,  math.pi * 0.5, 0.0)),
            (-0.92, 0.0, (0.0, -math.pi * 0.5, 0.0)),
            (0.0,  0.92, (-math.pi * 0.5, 0.0, 0.0)),
            (0.0, -0.92, ( math.pi * 0.5, 0.0, 0.0)),
        ):
            self.cylinder((dx, dy, 0.0), 0.18, 0.62, "orb4_gunmetal_dark", segs=12, bucket="smooth", r_top=0.36, rot=r_vec)
        self.pop_xform()

    def parabolic_dish_unit(
        self,
        center: tuple[float, float, float],
        radius: float = 2.8,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """High-detail aerospace parabolic telemetry dish with tripod feed-horn & gold rim."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        r = float(radius)
        prof = [
            (r * 0.12, 0.0),
            (r * 0.45, r * 0.10),
            (r * 0.78, r * 0.28),
            (r * 1.00, r * 0.44),
            (r * 1.02, r * 0.48),
            (r * 0.94, r * 0.48),
            (r * 0.46, r * 0.15),
        ]
        self.lathe(prof, segs=24, mat="orb4_pearl_hull", bucket="smooth")
        self.ring((0.0, 0.0, r * 0.46), r * 1.04, r * 0.93, r * 0.06, "orb4_gold_foil", segs=24, bucket="smooth")
        self.cylinder((0.0, 0.0, -r * 0.12), r * 0.34, r * 0.26, "orb4_gunmetal_dark", segs=16, bucket="smooth")
        tip = (0.0, 0.0, r * 0.88)
        self.cylinder(tip, r * 0.10, r * 0.22, "orb4_gold_foil", segs=12, bucket="smooth", r_top=r * 0.05)
        self.sphere((0.0, 0.0, r * 0.98), r * 0.07, "orb4_emi_cyan", u_segs=10, v_segs=8, bucket="raw")
        for i in range(3):
            a = i * 2.0 * math.pi / 3.0
            self.tube(
                (math.cos(a) * r * 0.82, math.sin(a) * r * 0.82, r * 0.34),
                tip, r * 0.032, "orb4_titanium_silver", segs=8, bucket="smooth",
            )
        self.pop_xform()

    def iso_container(
        self,
        center: tuple[float, float, float],
        length: float = 11.4,
        width: float = 3.2,
        height: float = 3.2,
        mat: str = "orb4_accent_orange",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        sign_region: str = "mag_lock_deck",
    ) -> None:
        """Detailed corrugated orbital ISO intermodal shipping container with corner castings & lock bars."""
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        hl, hw, hh = length * 0.5, width * 0.5, height * 0.5
        # Recessed corrugated inner hull core
        self.box((0.0, 0.0, 0.0), (length - 0.32, width - 0.22, height - 0.22), mat, bucket="frame")
        # Heavy perimeter structural rail frame
        ft = 0.24
        for sy in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                self.box((0.0, sy * (hw - ft * 0.5), sz * (hh - ft * 0.5)), (length, ft, ft), "orb4_gunmetal_dark", bucket="detail")
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                self.box((sx * (hl - ft * 0.5), sy * (hw - ft * 0.5), 0.0), (ft, ft, height), "orb4_gunmetal_dark", bucket="detail")
            for sz in (-1.0, 1.0):
                self.box((sx * (hl - ft * 0.5), 0.0, sz * (hh - ft * 0.5)), (ft, width, ft), "orb4_gunmetal_dark", bucket="detail")
        # 8 reinforced magnetic ISO corner twist-lock castings
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    self.box((sx * (hl - 0.18), sy * (hw - 0.18), sz * (hh - 0.18)), (0.42, 0.42, 0.42), "orb4_titanium_silver", bucket="detail")
        # Corrugated vertical side ribs
        n_ribs = max(5, int(length / 1.18))
        for i in range(n_ribs):
            rx = -hl + 0.65 + (i / max(1, n_ribs - 1)) * (length - 1.30)
            for sy in (-1.0, 1.0):
                self.box((rx, sy * (hw - 0.06), 0.0), (0.20, 0.14, height - 0.55), mat, bucket="detail")
            self.box((rx, 0.0, hh - 0.06), (0.20, width - 0.55, 0.14), mat, bucket="detail")
        # End cargo door lock bars
        for sx in (-1.0, 1.0):
            for dy in (-0.55, -0.22, +0.22, +0.55):
                self.cylinder((sx * (hl - 0.04), dy, 0.0), 0.045, height - 0.52, "orb4_titanium_silver", segs=6, bucket="smooth")
        # Side illuminated ID stencil & status LED
        self.atlas_quad((0.0, -hw - 0.01, 0.25), 2.4, 0.85, atlas="signage", region=sign_region, facing="-Y")
        self.atlas_quad((0.0, +hw + 0.01, 0.25), 2.4, 0.85, atlas="signage", region=sign_region, facing="+Y")
        self.box((hl - 0.55, -hw - 0.02, hh - 0.48), (0.35, 0.06, 0.12), "orb4_emi_cyan", bucket="raw")
        self.pop_xform()

    def pad_deck_quad(
        self,
        center: tuple[float, float, float],
        size_xy: float,
        rot_z: float = 0.0,
    ) -> None:
        h = size_xy * 0.5
        m = self._xf(Matrix.Translation(Vector(center)) @ Matrix.Rotation(rot_z, 4, "Z"))
        pts = [
            tuple(m @ Vector((-h, -h, 0.0))),
            tuple(m @ Vector((+h, -h, 0.0))),
            tuple(m @ Vector((+h, +h, 0.0))),
            tuple(m @ Vector((-h, +h, 0.0))),
        ]
        self.uv_quads.append((pts, "orb4_pad_deck", (0.0, 0.0, 1.0, 1.0)))

    def atlas_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        *,
        atlas: str = "ui",
        region: str = "flight_departures",
        facing: str = "-Y",
        tilt_x: float = 0.0,
        yaw_z: float = 0.0,
        roll_y: float = 0.0,
    ) -> None:
        hw, hh = width * 0.5, height * 0.5
        base_pts = [Vector((-hw, 0.0, -hh)), Vector((+hw, 0.0, -hh)), Vector((+hw, 0.0, +hh)), Vector((-hw, 0.0, +hh))]
        face_yaw = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}.get(facing, 0.0)
        rot_m = (
            Matrix.Rotation(face_yaw + yaw_z, 4, "Z")
            @ Matrix.Rotation(tilt_x, 4, "X")
            @ Matrix.Rotation(roll_y, 4, "Y")
        )
        m = self.xform @ Matrix.Translation(Vector(center)) @ rot_m
        pts = [tuple(m @ p) for p in base_pts]
        if atlas == "ui":
            uv_rect = mk.get_ui_tile_uv(region)
            mat = "orb4_ui_screen"
        else:
            uv_rect = mk.get_signage_uv(region)
            mat = "orb4_signage_plate"
        self.uv_quads.append((pts, mat, uv_rect))

    # -- Finalization (Safe Blender 5.2.1 Compaction + Exact z_min == 0.0000!) --

    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for sk in ORB4_SLOTS:
            mesh.materials.append(mats[sk])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = ORB4_BUCKETS[bucket]
        if b_width > 0.0 and b_segs > 0:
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

        bm_uv = bmesh.new()
        bm_uv.from_mesh(eval_mesh)
        uv_layer = bm_uv.loops.layers.uv.verify()
        for f in bm_uv.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for lp in f.loops:
                co = lp.vert.co
                if az >= ax and az >= ay:
                    lp[uv_layer].uv = (co.x * 0.14, co.y * 0.14)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * 0.14, co.z * 0.14)
                else:
                    lp[uv_layer].uv = (co.x * 0.14, co.z * 0.14)
        bm_uv.to_mesh(eval_mesh)
        bm_uv.free()

        eval_mesh.polygons.foreach_set("use_smooth", [True] * len(eval_mesh.polygons))
        sharp_deg = angle_deg if b_width == 0.0 else max(angle_deg, 42.0)
        if hasattr(eval_mesh, "set_sharp_from_angle"):
            eval_mesh.set_sharp_from_angle(angle=math.radians(sharp_deg))

        out_obj = bpy.data.objects.new(f"{self.name}_{bucket}", eval_mesh)
        bpy.context.scene.collection.objects.link(out_obj)

        if bucket not in ("raw", "smooth"):
            try:
                wn = out_obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
                wn.keep_sharp = True
                wn.weight = 65
                wn.mode = "FACE_AREA"
                bpy.ops.object.select_all(action="DESELECT")
                out_obj.select_set(True)
                bpy.context.view_layer.objects.active = out_obj
                bpy.ops.object.modifier_apply(modifier=wn.name)
            except Exception:
                pass
        return out_obj

    def _build_uv_quads_obj(self, mats: dict[str, bpy.types.Material]) -> bpy.types.Object | None:
        if not self.uv_quads:
            return None
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.verify()
        for pts, mat, (u0, v0, u1, v1) in self.uv_quads:
            vs = [bm.verts.new(Vector(p)) for p in pts]
            try:
                f = bm.faces.new(vs)
                f.material_index = ORB4_SLOT_IDX[mat]
                for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_uvquads")
        bm.to_mesh(mesh)
        bm.free()
        for sk in ORB4_SLOTS:
            mesh.materials.append(mats[sk])
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def finish(self, mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
        objs: list[bpy.types.Object] = []
        for bucket in sorted(self.buckets.keys()):
            bm = self.buckets[bucket]
            if len(bm.verts) == 0:
                bm.free()
                continue
            objs.append(self._build_bucket_obj(bucket, bm, mats))
        self.buckets.clear()

        uv_obj = self._build_uv_quads_obj(mats)
        if uv_obj is not None:
            objs.append(uv_obj)
        self.uv_quads.clear()

        if not objs:
            raise RuntimeError(f"OrbitalV4Builder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1:
            bpy.ops.object.join()

        joined = bpy.context.view_layer.objects.active
        mesh = joined.data

        # Enforce exact flush ground contact z_min == 0.0000 (and shift collider in lockstep!)
        if len(mesh.vertices) > 0:
            z_min = min(v.co.z for v in mesh.vertices)
            if abs(z_min) > 1e-6:
                dz = -z_min
                for v in mesh.vertices:
                    v.co.z += dz
                mesh.update()
                self.collider.shift_z(dz)

        # SAFE Blender 5.2.1 material slot compaction (save -> clear -> rebuild -> remap!)
        orig_idx = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_idx)
        used = sorted(set(orig_idx))
        remap = {old_i: new_i for new_i, old_i in enumerate(used)}
        slot_keys = [ORB4_SLOTS[i] for i in used]

        mesh.materials.clear()
        for sk in slot_keys:
            mesh.materials.append(mats[sk])
        mesh.polygons.foreach_set("material_index", [remap[i] for i in orig_idx])
        mesh["orb4_slot_keys"] = json.dumps(slot_keys)

        old = bpy.data.meshes.get(self.name)
        if old is not None and old != mesh:
            old.name = f"{self.name}_old"
        mesh.name = self.name
        mesh.use_fake_user = True
        mesh.calc_loop_triangles()

        bpy.data.objects.remove(joined, do_unlink=True)
        return mesh


# ===========================================================================
# 5. THE 8 ICONIC STAR CITIZEN ORBITAL STATION SPECIALTY HERO MODULES
# ===========================================================================

# ---------------------------------------------------------------------------
# MODULE 1: `orb4_armored_observatory_dome_48m` (48x48x26m, ~65–90k tris)
# ---------------------------------------------------------------------------
def build_orb4_armored_observatory_dome_48m(b: OrbitalV4Builder) -> None:
    """48m Star Citizen armored geodesic panoramic observatory cupola.

    Features:
      - Stepped 16-sided armored titanium/pearl base plinth (R=24m, Z=0..4.8m) with 8 radial
        buttress piers, service alcoves, cryo piping manifolds & warm/cyan perimeter accents.
      - True multi-ring geodesic ribbed titanium truss dome (Z=4.6..23.6m, R=21.6m) with
        16 curved meridian ribs, 4 latitude compression rings, diagonal space-frame bracing
        & bolted geodesic node gussets.
      - 100% opaque dark-obsidian recessed sun-baffle shutters & panoramic glazing panels
        (ZERO translucent glass!), with articulated armored louver sun-shutters over upper bays.
      - Recessed warm-illuminated two-tier interior observation gallery walkways, radial colonnade
        slits, central holo-orrery ring & recessed zenith oculus ceiling rings.
      - 4 dramatic swept exterior aerospace sensor fins, dual cantilevered parabolic dishes &
        zenith communications crown spire reaching Z=26.0m.
    """
    # 1. Monumental 16-sided Stepped Base Plinth & Armored Foundation Skirt (Z=0..4.8m, R=24.0m)
    plinth_prof = [
        (24.0, 0.0),
        (24.0, 1.35),
        (23.1, 2.15),
        (23.1, 3.60),
        (22.1, 4.45),
        (21.4, 4.85),
    ]
    b.lathe(plinth_prof, center=(0.0, 0.0, 0.0), segs=32, mat="orb4_slate_armor", bucket="smooth", closed=True)
    # Pearl-white beveled upper collar belt & recessed dark shadow groove
    b.ring((0.0, 0.0, 3.10), 23.35, 22.75, 1.35, "orb4_pearl_hull", segs=32, bucket="smooth")
    b.ring((0.0, 0.0, 2.25), 23.22, 22.90, 0.24, "orb4_dark_recess", segs=32, bucket="smooth")
    b.ring((0.0, 0.0, 4.55), 22.40, 20.60, 0.72, "orb4_titanium_silver", segs=32, bucket="smooth")
    # Recessed cyan architectural perimeter ring light
    b.ring((0.0, 0.0, 1.58), 23.85, 23.60, 0.14, "orb4_emi_cyan", segs=32, bucket="raw")
    b.ring((0.0, 0.0, 4.18), 22.65, 22.42, 0.14, "orb4_emi_amber", segs=32, bucket="raw")

    # 2. 8 Radial Heavy Buttress Piers + Service Louver Alcoves + External Cryo Piping
    for i in range(8):
        ang = i * math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        b.push_xform(Matrix.Rotation(ang, 4, "Z"))
        # Tapered stepped buttress shoe anchored at Z=0
        b.chamfer_box((22.5, 0.0, 2.55), (3.0, 2.9, 5.10), cut=0.45, mat="orb4_pearl_hull", bucket="mega")
        b.chamfer_box((23.1, 0.0, 1.45), (1.8, 2.1, 2.90), cut=0.28, mat="orb4_titanium_silver", bucket="shell")
        b.box((23.85, 0.0, 1.25), (0.35, 1.25, 2.15), "orb4_gunmetal_dark", bucket="frame")
        # Vertical accent stripe & status strobe on buttress nose
        b.box((24.02, 0.0, 2.35), (0.12, 0.52, 1.45), "orb4_accent_blue" if i % 2 == 0 else "orb4_accent_orange", bucket="detail")
        b.box((24.05, 0.0, 3.85), (0.16, 0.36, 0.16), "orb4_emi_cyan", bucket="raw")
        # Angled hydraulic knee brace tying buttress into dome ring
        b.hydraulic_piston((23.1, 0.0, 4.6), (20.8, 0.0, 7.6), r_cyl=0.28, mat_cyl="orb4_slate_armor", mat_rod="orb4_titanium_silver")
        # Cryo coolant pipe loop with bolted flanges on pier flank
        b.sweep_polyline(
            [(22.9, 1.55, 0.6), (22.9, 1.55, 3.8), (21.6, 1.40, 4.7), (20.5, 1.15, 5.4)],
            radius=0.16, ring_segs=8, mat="orb4_gold_foil", bucket="smooth",
        )
        b.bolted_flange((22.9, 1.55, 2.2), 0.17, rot=(0.0, 0.0, 0.0), n_bolts=6)
        b.pop_xform()

        # Mid-bay louvered cooling alcoves & illuminated signage plates between buttresses
        mid_ang = ang + math.pi * 0.125
        b.push_xform(Matrix.Rotation(mid_ang, 4, "Z"))
        b.louver_bank((23.15, 0.0, 2.85), 3.6, 1.65, 0.55, n_blades=6, rot=(0.0, 0.0, math.pi * 0.5))
        if i % 2 == 0:
            b.atlas_quad((23.42, 0.0, 3.95), 2.4, 0.72, atlas="signage", region="hydro_dome_a" if i % 4 == 0 else "sector_07_transit", facing="+X")
        else:
            b.box((23.22, 0.0, 1.05), (0.55, 2.60, 0.95), "orb4_gunmetal_dark", bucket="frame")
            b.hazard_chevron_bar((23.52, 0.0, 0.62), 2.4, 0.12, 0.24, n_stripes=8, axis="Y")
        b.pop_xform()

    # 3. Recessed Interior Warm Observation Gallery Walkways & Ceiling Oculus Rings (Visible Through Rib Bays)
    # Inner dark-obsidian curved dome glazing shell (100% opaque glossy dark obsidian — ZERO translucent glass!)
    dome_z0 = 4.65
    dome_r = 21.0
    dome_h = 18.8
    n_merid = 16
    lat_degs = [0.0, 15.0, 31.0, 47.0, 62.0, 74.0, 83.0]

    def _dome_pt(theta_rad: float, phi_deg: float, r_off: float = 0.0) -> tuple[float, float, float]:
        phi = math.radians(phi_deg)
        rr = (dome_r + r_off) * math.cos(phi)
        zz = dome_z0 + (dome_h + r_off) * math.sin(phi)
        return (rr * math.cos(theta_rad), rr * math.sin(theta_rad), zz)

    # Inner recessed obsidian glazing dome shell (r_off = -0.58m so ribs project proudly!)
    glaze_prof = [((dome_r - 0.58) * math.cos(math.radians(p)), dome_z0 + (dome_h - 0.58) * math.sin(math.radians(p))) for p in lat_degs]
    b.lathe(glaze_prof, center=(0.0, 0.0, 0.0), segs=32, mat="orb4_obsidian_shutter", bucket="smooth", closed=False)

    # Warm Illuminated Recessed Interior Gallery Bands (2 panoramic observation gallery tiers peeking between mullions!)
    for tier_phi, band_h, r_push in ((7.5, 1.25, -0.44), (22.5, 1.05, -0.44), (38.5, 0.72, -0.44)):
        phi_r = math.radians(tier_phi)
        rr = (dome_r + r_push) * math.cos(phi_r)
        zz = dome_z0 + (dome_h + r_push) * math.sin(phi_r)
        # Warm interior recessed bay glow ring
        b.ring((0.0, 0.0, zz), rr + 0.06, rr - 0.35, band_h, "orb4_emi_warm", segs=32, bucket="raw")
        # Ceramic interior gallery walkway slab & balustrade lip projecting right in front of the warm bay
        b.ring((0.0, 0.0, zz - band_h * 0.52), rr + 0.18, rr - 0.55, 0.34, "orb4_ceramic_warm", segs=32, bucket="smooth")
        b.ring((0.0, 0.0, zz + band_h * 0.52), rr + 0.16, rr - 0.45, 0.24, "orb4_titanium_silver", segs=32, bucket="smooth")
        # Fine vertical interior gallery mullions breaking up the warm glow into crisp architectural bays
        for k in range(32):
            a = 2.0 * math.pi * k / 32
            b.box(
                (math.cos(a) * (rr + 0.08), math.sin(a) * (rr + 0.08), zz),
                (0.24, 0.22, band_h + 0.12),
                "orb4_gunmetal_dark", bucket="detail", rot=(0.0, 0.0, a),
            )

    # 4. Geodesic Heavy Ribbed Titanium Meridian Trusses, Latitude Compression Rings & Cross-Bracing
    for m_idx in range(n_merid):
        th = 2.0 * math.pi * m_idx / n_merid
        is_primary = (m_idx % 2 == 0)
        rib_w = 0.72 if is_primary else 0.42
        rib_d = 0.96 if is_primary else 0.58
        rib_mat = "orb4_pearl_hull" if is_primary else "orb4_titanium_silver"
        pts = [_dome_pt(th, p, r_off=(0.24 if is_primary else 0.04)) for p in lat_degs]
        b.sweep_arch_rib(pts, width=rib_w, depth=rib_d, mat=rib_mat, bucket="smooth", axis_ref=(-math.sin(th), math.cos(th), 0.0))
        # Outer dark spine flange on primary ribs for Star Citizen stepped truss silhouette
        if is_primary:
            pts_spine = [_dome_pt(th, p, r_off=0.68) for p in lat_degs[:-1]]
            b.sweep_arch_rib(pts_spine, width=0.28, depth=0.38, mat="orb4_gunmetal_dark", bucket="smooth", axis_ref=(-math.sin(th), math.cos(th), 0.0))

    # Latitude structural compression rings + geodesic diagonal bracing struts + node gusset bosses
    for li, p in enumerate(lat_degs[1:]):
        phi_r = math.radians(p)
        rr = (dome_r + 0.06) * math.cos(phi_r)
        zz = dome_z0 + (dome_h + 0.06) * math.sin(phi_r)
        ring_h = 0.54 if li in (0, 2, 4) else 0.36
        b.ring((0.0, 0.0, zz), rr + 0.34, rr - 0.34, ring_h, "orb4_titanium_silver", segs=32, bucket="smooth")
        if li in (1, 3):
            b.ring((0.0, 0.0, zz), rr + 0.42, rr + 0.24, 0.14, "orb4_emi_cyan", segs=32, bucket="raw")
        # Geodesic node bosses & diagonal X-bracing between adjacent meridians
        p_prev = lat_degs[li]
        for m_idx in range(n_merid):
            th0 = 2.0 * math.pi * m_idx / n_merid
            th1 = 2.0 * math.pi * ((m_idx + 1) % n_merid) / n_merid
            q00 = _dome_pt(th0, p_prev, 0.02)
            q10 = _dome_pt(th1, p_prev, 0.02)
            q01 = _dome_pt(th0, p, 0.02)
            q11 = _dome_pt(th1, p, 0.02)
            # Bolted cast geodesic node plate
            b.sphere(q01, 0.38 if (m_idx % 2 == 0) else 0.28, "orb4_gunmetal_dark", u_segs=10, v_segs=8, bucket="smooth")
            # Crisp diagonal triangulated geodesic trusses
            if (m_idx + li) % 2 == 0:
                b.tube(q00, q11, 0.14, "orb4_titanium_silver", segs=8, bucket="smooth")
            else:
                b.tube(q10, q01, 0.14, "orb4_titanium_silver", segs=8, bucket="smooth")

    # 5. Articulated Armored Sun-Baffle Shutters (Asymmetrical Solar-Shield Armor Hoods on Upper Quadrants!)
    # Sculpted overlapping beveled shutter plates on alternating bays so silhouette feels richly tactical
    for m_idx in range(n_merid):
        th_mid = 2.0 * math.pi * (m_idx + 0.5) / n_merid
        # Heavy solar-baffle armor hoods on upper rings (phi 47..74 deg) + selective mid-bay shutters
        baffle_tiers = [(47.0, 62.0), (62.0, 74.0)]
        if m_idx in (1, 2, 3, 9, 10, 11):
            baffle_tiers.append((31.0, 47.0))
        for p0, p1 in baffle_tiers:
            for s_idx in range(4):
                pf = p0 + (s_idx + 0.5) / 4.0 * (p1 - p0)
                pt = _dome_pt(th_mid, pf, 0.12)
                phi_r = math.radians(pf)
                arc_w = (dome_r * math.cos(phi_r)) * (2.0 * math.pi / n_merid) * 0.84
                shutter_mat = "orb4_slate_armor" if (s_idx % 2 == 0) else "orb4_gunmetal_dark"
                b.push_xform(
                    Matrix.Translation(Vector(pt))
                    @ Matrix.Rotation(th_mid, 4, "Z")
                    @ Matrix.Rotation(math.radians(90.0 - pf + 12.0), 4, "Y")
                )
                b.box((0.0, 0.0, 0.0), (0.34, arc_w, 0.68), shutter_mat, bucket="frame")
                b.pop_xform()

    # 6. Recessed Zenith Oculus Ceiling Rings & Armored Sensor Crown (Z=21.8..26.0m)
    b.ring((0.0, 0.0, 22.85), 6.20, 4.20, 1.35, "orb4_pearl_hull", segs=32, bucket="smooth")
    b.ring((0.0, 0.0, 23.45), 5.65, 3.60, 0.62, "orb4_titanium_silver", segs=32, bucket="smooth")
    b.ring((0.0, 0.0, 23.62), 4.10, 2.15, 0.42, "orb4_gunmetal_dark", segs=24, bucket="smooth")
    b.cylinder((0.0, 0.0, 23.25), 2.35, 0.55, "orb4_obsidian_shutter", segs=24, bucket="smooth")
    b.ring((0.0, 0.0, 23.85), 3.75, 3.45, 0.16, "orb4_emi_warm", segs=24, bucket="raw")
    b.ring((0.0, 0.0, 23.58), 5.85, 5.62, 0.14, "orb4_emi_cyan", segs=32, bucket="raw")
    # Central zenith sensor mast & red aviation beacon crown reaching Z=26.0m
    b.cylinder((0.0, 0.0, 24.45), 1.05, 1.25, "orb4_titanium_silver", segs=16, bucket="smooth", r_top=0.68)
    b.cylinder((0.0, 0.0, 25.35), 0.34, 1.10, "orb4_gold_foil", segs=12, bucket="smooth", r_top=0.14)
    b.sphere((0.0, 0.0, 25.92), 0.24, "orb4_emi_red", u_segs=12, v_segs=8, bucket="raw")
    for k in range(4):
        a = k * math.pi * 0.5 + math.pi * 0.25
        b.tube((math.cos(a) * 4.4, math.sin(a) * 4.4, 23.5), (math.cos(a) * 0.7, math.sin(a) * 0.7, 24.8), 0.16, "orb4_titanium_silver", segs=8)
        b.sphere((math.cos(a) * 5.7, math.sin(a) * 5.7, 23.95), 0.20, "orb4_emi_amber", u_segs=10, v_segs=8, bucket="raw")

    # 7. 4 Dramatic Swept Exterior Aerospace Sensor Fins + Dual Parabolic Telemetry Dishes
    for k in range(4):
        a = k * math.pi * 0.5
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        fin_pts = [
            (21.4, 5.2),
            (23.8, 5.8),
            (23.2, 11.4),
            (19.6, 17.6),
            (13.8, 21.6),
            (11.6, 20.6),
            (16.8, 16.0),
            (19.8, 10.6),
        ]
        b.extrude_poly(fin_pts, 1.15, axis="Y", center=(0.0, 0.0, 0.0), mat="orb4_pearl_hull", bucket="mega")
        # Inner dark titanium leading-edge sensor spine & solar collector facets
        fin_inner = [(23.6, 6.2), (24.15, 6.6), (23.55, 11.6), (19.95, 17.9), (14.2, 21.8), (13.6, 21.4), (19.2, 17.3), (22.9, 11.2)]
        b.extrude_poly(fin_inner, 0.58, axis="Y", center=(0.0, 0.0, 0.0), mat="orb4_slate_armor", bucket="shell")
        b.box((23.55, 0.0, 9.2), (0.36, 0.72, 4.4), "orb4_solar_cell", bucket="frame", rot=(0.0, math.radians(-12.0), 0.0))
        b.box((21.1, 0.0, 14.8), (0.24, 0.24, 3.6), "orb4_emi_cyan", bucket="raw", rot=(0.0, math.radians(-30.0), 0.0))
        # Red aviation tip strobe & RCS pod on fin shoulder
        b.sphere((14.0, 0.0, 22.05), 0.22, "orb4_emi_red", u_segs=10, v_segs=8, bucket="raw")
        b.rcs_thruster_pod((23.6, 0.0, 6.4), scale=0.85)
        if k in (0, 2):
            # Cantilevered gimbaled parabolic telemetry dish on dorsal truss arm
            b.truss_span((16.0, 0.0, 17.8), (19.2, 0.0, 20.8), 0.9, 0.9, n_bays=4, chord_r=0.11, mat="orb4_titanium_silver")
            b.parabolic_dish_unit((19.6, 0.0, 21.2), radius=2.35, rot=(0.0, math.radians(48.0), 0.0))
        b.pop_xform()

    # 8. Star Citizen Tier-3 Micro-Engineering: Plinth Greeble Bays, Bolt Rings, Exterior Rim Catwalk & Shutter Actuators
    b.bolt_ring((0.0, 0.0, 4.92), 21.55, n_bolts=48, bolt_r=0.14, bolt_h=0.22)
    b.bolt_ring((0.0, 0.0, 23.82), 5.15, n_bolts=24, bolt_r=0.11, bolt_h=0.18)
    for i in range(8):
        ang = i * math.pi * 0.25 + math.pi * 0.125
        b.push_xform(Matrix.Rotation(ang, 4, "Z"))
        b.greeble_panel_bay((22.85, 0.0, 1.35), 4.2, 1.85, 0.45, rot=(0.0, 0.0, math.pi * 0.5), n_pipes=3, add_screen=(i % 2 == 0))
        # Exterior maintenance rim catwalk stub & safety rail along lower dome collar (Z=4.95m)
        b.box((22.45, 0.0, 4.95), (1.35, 6.2, 0.18), "orb4_grate_catwalk", bucket="frame")
        b.tube((23.05, -2.9, 6.05), (23.05, +2.9, 6.05), 0.075, "orb4_titanium_silver", segs=6)
        for dy in (-2.8, -1.4, 0.0, +1.4, +2.8):
            b.tube((23.05, dy, 4.95), (23.05, dy, 6.05), 0.06, "orb4_gunmetal_dark", segs=6)
        # Articulated sun-baffle shutter hydraulic drive linkages on upper shoulder
        b.hydraulic_piston((15.8, -0.8, 16.2), (11.8, -0.8, 20.6), r_cyl=0.22, mat_cyl="orb4_slate_armor", mat_rod="orb4_titanium_silver")
        b.hydraulic_piston((15.8, +0.8, 16.2), (11.8, +0.8, 20.6), r_cyl=0.22, mat_cyl="orb4_slate_armor", mat_rod="orb4_titanium_silver")
        b.pop_xform()


# ---------------------------------------------------------------------------
# MODULE 2: `orb4_rotating_hab_ring_segment_30deg` (62x26x22m, ~55–85k tris)
# ---------------------------------------------------------------------------
def build_orb4_rotating_hab_ring_segment_30deg(b: OrbitalV4Builder) -> None:
    """62x26x22m Curved 30-degree Star Citizen centrifuge habitat ring arc segment.

    Features:
      - Swept 30-degree beveled white/slate ceramic hull carapace (R_c=110m, chord ~62m, Z=0..22m)
        with heavy bolted end-bulkhead docking flanges so segments tile seamlessly into a 360-deg ring.
      - 3 stacked recessed multi-deck warm-illuminated viewport strips along both inner (+Y) & outer (-Y)
        curved faces, with dark-obsidian surrounds, rhythmic titanium mullions & deck ledges.
      - Layered exterior standoff Whipple micrometeoroid shield bumper panels with shock struts & louvers.
      - Twin umbilical docking blisters with ribbed collars, cyan docking rings, service catwalks,
        bolted cryo pipe runs & 4 quad-nozzle RCS attitude-thruster pods on outrigger pylons.
    """
    r_c = 84.0
    cy = -r_c + 2.6  # Dramatic curved centrifuge ring arc sweeping cleanly across ~62x26x22m!
    ang0, ang1 = 69.5, 110.5  # Sweeping centrifuge curvature unmistakably visible in 3/4 view!
    n_arc = 30

    # 1. Razor-Sleek Split-Crescent Armored Centrifuge Hull Carapace (Faceted Stealth Knife-Edge Profile!)
    # Sleek tapered upper & lower armored crescents separated by a recessed dark-gunmetal mechanical trench!
    hull_lo = [
        (-4.2,  1.0),
        (+4.2,  1.0),
        (+7.8,  3.6),
        (+7.8,  9.8),
        (+6.2, 10.6),
        (-6.2, 10.6),
        (-7.8,  9.8),
        (-7.8,  3.6),
    ]
    hull_hi = [
        (-6.2, 11.4),
        (+6.2, 11.4),
        (+7.8, 12.2),
        (+7.8, 18.4),
        (+4.2, 21.0),
        (-4.2, 21.0),
        (-7.8, 18.4),
        (-7.8, 12.2),
    ]
    b.sweep_arc_profile(hull_lo, r_c, ang0, ang1, n_segs=n_arc, mat="orb4_slate_armor", bucket="smooth", cap_ends=False, arc_center_xy=(0.0, cy))
    b.sweep_arc_profile(hull_hi, r_c, ang0, ang1, n_segs=n_arc, mat="orb4_pearl_hull", bucket="smooth", cap_ends=False, arc_center_xy=(0.0, cy))
    # Deep Recessed Dark Mechanical Split-Ring Spine Trench (Z=10.2..11.8m)
    trench_p = [(-6.8, 10.2), (+6.8, 10.2), (+6.8, 11.8), (-6.8, 11.8)]
    b.sweep_arc_profile(trench_p, r_c, ang0, ang1, n_segs=n_arc, mat="orb4_gunmetal_dark", bucket="smooth", cap_ends=False, arc_center_xy=(0.0, cy))

    # Razor-Chamfered Dorsal & Ventral Armored Keel Skirts (anchoring flush at Z=0.0!)
    keel_bot = [(-3.6, 0.0), (+3.6, 0.0), (+5.4, 1.3), (-5.4, 1.3)]
    b.sweep_arc_profile(keel_bot, r_c, ang0 + 0.5, ang1 - 0.5, n_segs=n_arc, mat="orb4_gunmetal_dark", bucket="smooth", cap_ends=True, arc_center_xy=(0.0, cy))
    keel_top = [(-3.8, 20.6), (+3.8, 20.6), (+2.6, 22.0), (-2.6, 22.0)]
    b.sweep_arc_profile(keel_top, r_c, ang0 + 0.5, ang1 - 0.5, n_segs=n_arc, mat="orb4_gunmetal_dark", bucket="smooth", cap_ends=True, arc_center_xy=(0.0, cy))

    # Sleek Twin Dorsal Swept Blade-Pylon Sensor Fins crowning the centrifuge arc
    for deg_fin in (77.0, 103.0):
        rad = math.radians(deg_fin)
        px, py = r_c * math.cos(rad), cy + r_c * math.sin(rad)
        b.push_xform(Matrix.Translation(Vector((px, py, 0.0))) @ Matrix.Rotation(rad - math.pi * 0.5, 4, "Z"))
        b.extrude_poly([(-3.2, 21.0), (+3.2, 21.0), (+1.4, 22.5), (-1.8, 22.5)], 0.52, axis="Y", center=(0.0, 0.0, 0.0), mat="orb4_titanium_silver", bucket="frame")
        b.pop_xform()

    # Restrained Muted Naval-Steel & Weathered Titanium Trim Bands
    for dr_s in (-1.0, 1.0):
        band_lo = [(dr_s * 7.72, 3.8), (dr_s * 7.98, 4.0), (dr_s * 7.98, 4.75), (dr_s * 7.72, 4.90)]
        b.sweep_arc_profile(band_lo, r_c, ang0 + 1.0, ang1 - 1.0, n_segs=n_arc, mat="orb4_accent_blue", bucket="smooth", cap_ends=True, arc_center_xy=(0.0, cy))
        band_hi = [(dr_s * 7.72, 17.1), (dr_s * 7.98, 17.25), (dr_s * 7.98, 17.95), (dr_s * 7.72, 18.10)]
        b.sweep_arc_profile(band_hi, r_c, ang0 + 1.0, ang1 - 1.0, n_segs=n_arc, mat="orb4_titanium_silver", bucket="smooth", cap_ends=True, arc_center_xy=(0.0, cy))

    # 2. Recessed Multi-Deck Warm Illuminated Viewport Strips (3 Habitat Decks with Lived-In Lit/Dark Window Rhythm!)
    deck_zs = (6.8, 11.0, 15.2)
    for dr_s in (-1.0, 1.0):
        for d_idx, dz in enumerate(deck_zs):
            # Dark-obsidian recessed glazing channel protruding slightly with proud titanium upper/lower sills
            obs_prof = [(dr_s * 7.62, dz - 1.18), (dr_s * 7.98, dz - 1.18), (dr_s * 7.98, dz + 1.18), (dr_s * 7.62, dz + 1.18)]
            b.sweep_arc_profile(obs_prof, r_c, ang0 + 1.2, ang1 - 1.2, n_segs=n_arc, mat="orb4_obsidian_shutter", bucket="smooth", cap_ends=True, arc_center_xy=(0.0, cy))
            # Staggered warm-amber illuminated cabin bays (some lit, some dark shuttered for authentic Star Citizen realism!)
            n_win_bays = 10
            span_a = (ang1 - ang0) - 3.6
            for wi in range(n_win_bays):
                if (wi + d_idx * 2 + (1 if dr_s > 0 else 0)) % 3 == 1:
                    continue  # Leave ~33% of cabin bays unlit dark obsidian for realistic architectural rhythm!
                wa0 = ang0 + 1.8 + (wi + 0.08) * (span_a / n_win_bays)
                wa1 = ang0 + 1.8 + (wi + 0.92) * (span_a / n_win_bays)
                warm_prof = [(dr_s * 7.92, dz - 0.56), (dr_s * 8.03, dz - 0.56), (dr_s * 8.03, dz + 0.56), (dr_s * 7.92, dz + 0.56)]
                b.sweep_arc_profile(warm_prof, r_c, wa0, wa1, n_segs=3, mat="orb4_emi_warm", bucket="raw", cap_ends=True, arc_center_xy=(0.0, cy))
            # Sculpted brushed-titanium sill ledges framing each deck band
            for s_off in (-1.28, +1.28):
                sill_p = [(dr_s * 7.70, dz + s_off - 0.18), (dr_s * 8.26, dz + s_off - 0.14), (dr_s * 8.26, dz + s_off + 0.14), (dr_s * 7.70, dz + s_off + 0.18)]
                b.sweep_arc_profile(sill_p, r_c, ang0 + 1.0, ang1 - 1.0, n_segs=n_arc, mat="orb4_titanium_silver", bucket="smooth", cap_ends=True, arc_center_xy=(0.0, cy))

    # 3. Radial Circumferential Armor Ribs, Viewport Mullions & End-Bulkhead Tile Flanges
    n_ribs = 11
    for i in range(n_ribs):
        t = i / (n_ribs - 1)
        deg = ang0 + (ang1 - ang0) * t
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        px, py = r_c * ca, cy + r_c * sa
        is_end = (i == 0 or i == n_ribs - 1)
        is_major = is_end or (i % 2 == 0)

        b.push_xform(Matrix.Translation(Vector((px, py, 0.0))) @ Matrix.Rotation(rad - math.pi * 0.5, 4, "Z"))
        if is_end:
            # Heavy Inter-Segment Bulkhead Docking Flange with Recessed Airlock Door, Bolted Pressure Collar & Alignment Pins
            end_s = -1.0 if i == 0 else +1.0
            b.chamfer_box((0.0, 0.0, 11.0), (1.85, 17.2, 20.4), cut=2.4, mat="orb4_titanium_silver", bucket="mega", axis="X")
            b.chamfer_box((end_s * 0.28, 0.0, 11.0), (2.25, 14.2, 16.8), cut=2.0, mat="orb4_gunmetal_dark", bucket="shell", axis="X")
            b.chamfer_box((end_s * 0.42, 0.0, 11.0), (2.35, 10.0, 11.6), cut=1.6, mat="orb4_dark_recess", bucket="frame", axis="X")
            # Sculpted inter-segment pressure door leaves, central docking ring & cyan seal trim on end bulkhead
            b.chamfer_box((end_s * 1.52, -2.15, 11.0), (0.36, 3.9, 8.6), cut=0.45, mat="orb4_slate_armor", bucket="frame", axis="X")
            b.chamfer_box((end_s * 1.52, +2.15, 11.0), (0.36, 3.9, 8.6), cut=0.45, mat="orb4_slate_armor", bucket="frame", axis="X")
            b.ring((end_s * 1.66, 0.0, 11.0), 3.4, 2.85, 0.24, "orb4_titanium_silver", segs=24, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
            b.ring((end_s * 1.72, 0.0, 11.0), 2.75, 2.52, 0.14, "orb4_emi_cyan", segs=24, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
            # Perimeter alignment pins & top docking strobe bar
            for dz in (5.0, 11.0, 17.0):
                for sy in (-7.2, +7.2):
                    b.cylinder((end_s * 0.25, sy, dz), 0.34, 2.75, "orb4_gold_foil", segs=10, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
            b.box((end_s * 0.35, 0.0, 20.6), (2.35, 8.6, 0.22), "orb4_emi_cyan", bucket="raw")
        else:
            # External structural hull ring frame rib + mullion dividers across the 3 viewport decks
            rib_t = 0.92 if is_major else 0.42
            rib_m = "orb4_titanium_silver" if is_major else "orb4_gunmetal_dark"
            b.chamfer_box((0.0, 0.0, 11.0), (rib_t, 16.85, 20.1), cut=2.2, mat=rib_m, bucket="shell", axis="X")
            # Subtle vertical deck-pillar mullions between major ribs
            for sy in (-8.12, +8.12):
                b.box((0.0, sy, 11.0), (rib_t * 0.85, 0.46, 11.4), "orb4_gunmetal_dark", bucket="frame")
                if is_major:
                    b.box((0.0, sy * 1.03, 19.3), (0.28, 0.24, 0.62), "orb4_emi_cyan", bucket="raw")
        b.pop_xform()

    # 4. Exterior Whipple Shield Micrometeoroid Bumper Panels (Standoff Mounted Along Outer Rim & Crown!)
    for i in range(8):
        t = (i + 0.5) / 8.0
        deg = ang0 + 2.2 + (ang1 - ang0 - 4.4) * t
        rad = math.radians(deg)
        px, py = r_c * math.cos(rad), cy + r_c * math.sin(rad)
        b.push_xform(Matrix.Translation(Vector((px, py, 0.0))) @ Matrix.Rotation(rad - math.pi * 0.5, 4, "Z"))
        # Dorsal Whipple bumper plates on cylindrical shock-struts (Z=20.6..21.95m)
        b.chamfer_box((0.0, -3.6, 21.55), (4.6, 3.8, 0.36), cut=0.45, mat="orb4_pearl_hull", bucket="shell")
        b.chamfer_box((0.0, +3.6, 21.55), (4.6, 3.8, 0.36), cut=0.45, mat="orb4_slate_armor", bucket="shell")
        for dx in (-1.6, +1.6):
            for dy in (-4.8, -2.4, +2.4, +4.8):
                b.cylinder((dx, dy, 20.95), 0.14, 0.95, "orb4_titanium_silver", segs=8, bucket="smooth")
        # Lower outer Whipple skirt armor panels + heat-vent louvers along outer edge
        for sy in (-1.0, 1.0):
            b.chamfer_box((0.0, sy * 9.05, 2.55), (4.2, 0.36, 2.25), cut=0.28, mat="orb4_slate_armor", bucket="frame", rot=(sy * math.radians(26.0), 0.0, 0.0))
            for dx in (-1.4, +1.4):
                b.tube((dx, sy * 7.6, 2.2), (dx, sy * 8.9, 2.55), 0.12, "orb4_gunmetal_dark", segs=8)
        b.pop_xform()

    # 5. Twin Umbilical Docking Blisters (Centered on Inner +Y & Outer -Y Flanks, Spanning Y ~ ±13m!)
    for sy_side, deg_off in ((+1.0, 86.0), (-1.0, 94.0)):
        rad = math.radians(deg_off)
        px, py = r_c * math.cos(rad), cy + r_c * math.sin(rad)
        b.push_xform(Matrix.Translation(Vector((px, py, 0.0))) @ Matrix.Rotation(rad - math.pi * 0.5, 4, "Z"))
        # Cantilevered octagonal docking blister body
        b.chamfer_box((0.0, sy_side * 9.8, 11.0), (7.6, 4.6, 8.8), cut=1.1, mat="orb4_pearl_hull", bucket="mega", axis="Y")
        b.chamfer_box((0.0, sy_side * 11.6, 11.0), (5.8, 1.6, 6.8), cut=0.85, mat="orb4_titanium_silver", bucket="shell", axis="Y")
        # Circular hard-dock umbilical collar protruding to ±12.9m
        b.ring((0.0, sy_side * 12.55, 11.0), 2.55, 1.85, 0.95, "orb4_gunmetal_dark", segs=24, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        b.cylinder((0.0, sy_side * 12.25, 11.0), 1.88, 0.45, "orb4_dark_recess", segs=24, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((0.0, sy_side * 12.95, 11.0), 2.38, 2.15, 0.14, "orb4_emi_cyan", segs=24, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
        # Flanking gold MLI pressure tanks & bolted cryogenic feed pipes
        for sx in (-2.9, +2.9):
            b.cylinder((sx, sy_side * 10.6, 11.0), 0.68, 4.8, "orb4_gold_foil", segs=16, bucket="smooth")
            b.bolted_flange((sx, sy_side * 10.6, 12.2), 0.70, n_bolts=8)
            b.bolted_flange((sx, sy_side * 10.6, 9.8), 0.70, n_bolts=8)
        # Docking bay signage & amber guidance beacons
        b.atlas_quad((0.0, sy_side * 12.15, 14.6), 3.4, 1.0, atlas="signage", region="airlock_pressurized", facing="+Y" if sy_side > 0 else "-Y")
        for sx in (-2.6, +2.6):
            b.sphere((sx, sy_side * 12.8, 13.8), 0.22, "orb4_emi_amber", u_segs=10, v_segs=8, bucket="raw")
            b.sphere((sx, sy_side * 12.8, 8.2), 0.22, "orb4_emi_amber", u_segs=10, v_segs=8, bucket="raw")
        b.pop_xform()

    # 6. 4 Quad-Nozzle RCS Attitude-Thruster Pods + Dorsal Comms Spine Truss
    for deg_rcs in (79.5, 100.5):
        rad = math.radians(deg_rcs)
        px, py = r_c * math.cos(rad), cy + r_c * math.sin(rad)
        b.push_xform(Matrix.Translation(Vector((px, py, 0.0))) @ Matrix.Rotation(rad - math.pi * 0.5, 4, "Z"))
        for sy in (-1.0, 1.0):
            b.truss_span((0.0, sy * 7.5, 18.8), (0.0, sy * 10.8, 19.6), 1.1, 1.0, n_bays=3, chord_r=0.12, mat="orb4_gunmetal_dark")
            b.rcs_thruster_pod((0.0, sy * 11.2, 19.7), scale=1.15)
            b.sphere((0.0, sy * 11.2, 21.0), 0.22, "orb4_emi_red", u_segs=10, v_segs=8, bucket="raw")
        b.pop_xform()

    # Dorsal utility pipeway & louver boxes along top crown
    for i in range(6):
        t = (i + 0.5) / 6.0
        deg = ang0 + 3.0 + (ang1 - ang0 - 6.0) * t
        rad = math.radians(deg)
        px, py = r_c * math.cos(rad), cy + r_c * math.sin(rad)
        b.push_xform(Matrix.Translation(Vector((px, py, 0.0))) @ Matrix.Rotation(rad - math.pi * 0.5, 4, "Z"))
        b.louver_bank((0.0, 0.0, 21.65), 3.4, 0.85, 1.8, n_blades=6, rot=(math.pi * 0.5, 0.0, 0.0))
        b.pop_xform()

    # 7. Star Citizen Tier-3 Micro-Engineering: Curved Multi-Deck Mullions, Whipple Standoffs, Pipe Runs & Greeble Bays
    for i in range(12):
        t = (i + 0.5) / 12.0
        deg = ang0 + 1.5 + (ang1 - ang0 - 3.0) * t
        rad = math.radians(deg)
        px, py = r_c * math.cos(rad), cy + r_c * math.sin(rad)
        b.push_xform(Matrix.Translation(Vector((px, py, 0.0))) @ Matrix.Rotation(rad - math.pi * 0.5, 4, "Z"))
        # Fine vertical viewport mullions & upper sun-visor eyebrows on both curved faces
        for sy in (-1.0, +1.0):
            for dz in deck_zs:
                for dx_m in (-1.45, 0.0, +1.45):
                    b.box((dx_m, sy * 8.05, dz), (0.22, 0.34, 2.38), "orb4_gunmetal_dark", bucket="detail")
                # Sloped exterior armored eyebrow hood shielding each viewport bay
                b.box((0.0, sy * 8.28, dz + 1.18), (4.1, 0.55, 0.16), "orb4_slate_armor", bucket="frame", rot=(sy * math.radians(-18.0), 0.0, 0.0))
            # Recessed mechanical bulkhead greeble bays along lower hull skirt
            if i % 2 == 0:
                b.greeble_panel_bay((0.0, sy * 7.82, 2.65), 3.6, 2.0, 0.45, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi), n_pipes=3, add_screen=(i % 4 == 0))
            # Parallel dorsal & ventral cryo/power conduit pipe bundles hugging hull shoulder
            b.pipe_bundle_run((-2.3, sy * 6.4, 19.6), (+2.3, sy * 6.4, 19.6), count=3, pipe_r=0.13, spacing=0.38, n_clamps=3)
            b.pipe_bundle_run((-2.3, sy * 6.6, 1.8), (+2.3, sy * 6.6, 1.8), count=3, pipe_r=0.13, spacing=0.38, n_clamps=3)
        # Dorsal sensor collector tiles & mechanical service hatches along crown
        b.box((0.0, -3.6, 21.82), (3.6, 2.4, 0.14), "orb4_solar_cell", bucket="frame")
        b.box((0.0, +3.6, 21.82), (3.6, 2.4, 0.14), "orb4_titanium_silver", bucket="frame")
        b.pop_xform()

    # End-Bulkhead Perimeter Bolt Arrays & Inter-Segment Locking Clamps (both ±15 deg faces!)
    for deg_end, sign_e in ((ang0, -1.0), (ang1, +1.0)):
        rad = math.radians(deg_end)
        px, py = r_c * math.cos(rad), cy + r_c * math.sin(rad)
        b.push_xform(Matrix.Translation(Vector((px, py, 0.0))) @ Matrix.Rotation(rad - math.pi * 0.5, 4, "Z"))
        b.bolt_ring((sign_e * 1.05, 0.0, 11.0), 7.6, n_bolts=24, bolt_r=0.16, bolt_h=0.28, rot=(0.0, math.pi * 0.5, 0.0))
        for sy in (-6.4, +6.4):
            for sz in (4.0, 8.5, 13.5, 18.0):
                b.chamfer_box((sign_e * 1.15, sy, sz), (0.85, 1.15, 0.95), cut=0.14, mat="orb4_hazard_yellow", bucket="detail")
        b.pop_xform()


# ---------------------------------------------------------------------------
# MODULE 3: `orb4_ore_capture_tether_claw_64m` (32x64x28m, ~65–95k tris)
# ---------------------------------------------------------------------------
def build_orb4_ore_capture_tether_claw_64m(b: OrbitalV4Builder) -> None:
    """32x64x28m Heavy industrial orbital-mining three-jaw magnetic asteroid-capture grapple boom.

    Features:
      - Armored slew-ring turntable base pedestal (Y=-32..-14m, Z=0..20m) with dual tether
        winch drums, transformer housings, gold MLI thermal blankets & hazard chevron skirts.
      - Twin 3D triangulated structural space-frame boom trusses (Y=-16..+12m) with overhead
        maintenance catwalk, pressurized ore-slurry transfer conduits & hazard chevron plates.
      - Monumental 3-jaw articulated magnetic asteroid-capture grapple claw (Y=+10..+32m,
        X=-16..+16m, Z=1.5..28m): 1 dorsal upper jaw + 2 wide-splay lateral jaws, each with
        twin heavy hydraulic piston actuators, cast knuckle clevises & serrated magnetic teeth!
      - Central concentric ore-breaker emitter array (copper/gold induction coils, glowing cyan
        focus rings) + cantilevered twin floodlight gantries with warm-white LED banks & strobes.
    """
    # 1. Heavy Turntable Base Pedestal & Counterweight Drive House (Y=-32..-14m, Z=0..20.5m)
    b.chamfer_box((0.0, -23.0, 1.4), (22.0, 18.0, 2.8), cut=2.8, mat="orb4_slate_armor", bucket="mega")
    b.ring((0.0, -23.0, 3.6), 9.6, 7.6, 1.8, "orb4_gunmetal_dark", segs=32, bucket="smooth")
    b.ring((0.0, -23.0, 4.9), 8.8, 7.2, 0.9, "orb4_titanium_silver", segs=32, bucket="smooth")
    # Gear-tooth slew collar around turntable
    for i in range(24):
        a = 2.0 * math.pi * i / 24
        b.box((math.cos(a) * 9.65, -23.0 + math.sin(a) * 9.65, 3.6), (0.65, 0.42, 1.35), "orb4_titanium_silver", bucket="detail", rot=(0.0, 0.0, a))
    # Yellow/black hazard chevron bumper bars around base pedestal
    b.hazard_chevron_bar((0.0, -32.05, 1.35), 16.0, 0.35, 1.25, n_stripes=12, axis="X")
    b.hazard_chevron_bar((-11.05, -23.0, 1.35), 12.0, 0.35, 1.25, n_stripes=10, axis="Y")
    b.hazard_chevron_bar((+11.05, -23.0, 1.35), 12.0, 0.35, 1.25, n_stripes=10, axis="Y")

    # Main Armored Drive Housing & Counterweight Block (Z=5.2..19.5m)
    b.chamfer_box((0.0, -23.5, 12.2), (17.5, 15.8, 13.8), cut=2.2, mat="orb4_slate_armor", bucket="mega")
    b.chamfer_box((0.0, -28.8, 13.0), (14.2, 6.2, 11.4), cut=1.6, mat="orb4_pearl_hull", bucket="mega")
    b.chamfer_box((0.0, -22.5, 19.6), (12.8, 11.0, 2.2), cut=1.2, mat="orb4_gunmetal_dark", bucket="shell")
    # Twin massive armored tether winch drums mounted on drive house flanks
    for sx in (-1.0, 1.0):
        b.cylinder((sx * 9.6, -24.5, 11.6), 3.6, 3.4, "orb4_gunmetal_dark", segs=24, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((sx * 11.25, -24.5, 11.6), 4.05, 1.4, 0.48, "orb4_hazard_yellow", segs=24, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((sx * 8.05, -24.5, 11.6), 4.05, 1.4, 0.48, "orb4_hazard_yellow", segs=24, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        # Wrapped cable grooves on winch drum
        for k in range(6):
            b.ring((sx * (8.45 + k * 0.48), -24.5, 11.6), 3.74, 3.48, 0.24, "orb4_titanium_silver", segs=24, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        # Gold MLI thermal coolant drums behind winch
        b.cylinder((sx * 9.4, -29.2, 8.2), 1.45, 5.2, "orb4_gold_foil", segs=16, bucket="smooth")
        b.bolted_flange((sx * 9.4, -29.2, 10.2), 1.48, n_bolts=8)
        b.bolted_flange((sx * 9.4, -29.2, 6.2), 1.48, n_bolts=8)
        # Side louver radiator vents & mining signage
        b.louver_bank((sx * 8.9, -18.5, 14.5), 4.4, 3.2, 0.65, n_blades=8, rot=(0.0, 0.0, sx * math.pi * 0.5))
        b.atlas_quad((sx * 8.95, -18.5, 17.4), 3.6, 1.05, atlas="signage", region="deep_core_bore", facing="+X" if sx > 0 else "-X")

    # 2. Structural Space-Frame Boom Truss & Ore-Slurry Transfer Conduits (Y=-16..+12m, Z=8..20m)
    for sx in (-1.0, 1.0):
        b.truss_span((sx * 5.2, -16.5, 13.8), (sx * 4.4, +11.5, 14.2), 3.2, 6.8, n_bays=10, chord_r=0.34, mat="orb4_gunmetal_dark", chord_mat="orb4_titanium_silver")
        # Hazard chevron armor plates along boom flanks
        b.chamfer_box((sx * 6.95, -4.0, 13.8), (0.55, 18.0, 3.6), cut=0.45, mat="orb4_slate_armor", bucket="shell")
        b.hazard_chevron_bar((sx * 7.32, -4.0, 13.8), 16.0, 0.28, 1.35, n_stripes=12, axis="Y")
        # Heavy hydraulic stabilizer pistons tying pedestal shoulders to mid-boom
        b.hydraulic_piston((sx * 6.4, -15.5, 6.2), (sx * 4.8, -1.5, 11.0), r_cyl=0.58, mat_cyl="orb4_hazard_yellow", mat_rod="orb4_titanium_silver")
        # Pressurized ore-slurry conduit pipes along inner boom flank
        b.sweep_polyline(
            [(sx * 2.8, -17.0, 10.6), (sx * 2.8, +8.5, 11.2), (sx * 2.2, +11.5, 12.2)],
            radius=0.52, ring_segs=12, mat="orb4_accent_orange", bucket="smooth",
        )
        for py in (-12.0, -5.0, +2.0, +8.0):
            b.bolted_flange((sx * 2.8, py, 10.9), 0.54, rot=(math.pi * 0.5, 0.0, 0.0), n_bolts=8)

    # Dorsal overhead service catwalk & cross-braced tie beams along boom crown
    b.box((0.0, -2.5, 17.85), (4.8, 25.0, 0.34), "orb4_grate_catwalk", bucket="frame")
    for sx in (-2.2, +2.2):
        b.tube((sx, -15.0, 19.1), (sx, +10.0, 19.1), 0.10, "orb4_hazard_yellow", segs=8)
        for py in range(-14, 11, 3):
            b.tube((sx, float(py), 17.9), (sx, float(py), 19.1), 0.08, "orb4_titanium_silver", segs=6)
    for py in (-12.0, -4.0, +4.0, +10.0):
        b.box((0.0, py, 10.4), (10.2, 1.1, 1.1), "orb4_titanium_silver", bucket="frame")
        b.box((0.0, py, 17.4), (10.2, 1.1, 1.1), "orb4_titanium_silver", bucket="frame")

    # 3. Massive Forward Grapple Collar Ring & Central Ore-Breaker Emitter Array (Y=+9..+16m, Z=14.2m)
    claw_c = Vector((0.0, 12.6, 14.2))
    b.ring(tuple(claw_c), 7.6, 4.8, 4.2, "orb4_slate_armor", segs=24, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.ring((0.0, 14.6, 14.2), 7.9, 5.4, 1.4, "orb4_titanium_silver", segs=24, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.ring((0.0, 10.4, 14.2), 7.9, 5.4, 1.4, "orb4_gunmetal_dark", segs=24, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    # Central Ore-Breaker Emitter Cannon recessed inside the grapple throat
    b.cylinder((0.0, 12.2, 14.2), 4.6, 5.8, "orb4_gunmetal_dark", segs=24, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    for k, dy in enumerate((13.4, 14.8, 16.0)):
        rc = 3.4 - k * 0.55
        b.ring((0.0, dy, 14.2), rc + 0.45, rc, 0.65, "orb4_gold_foil", segs=24, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((0.0, dy + 0.35, 14.2), rc + 0.12, rc - 0.22, 0.22, "orb4_emi_cyan" if k != 1 else "orb4_emi_amber", segs=24, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    # Emitter focusing core & 6 radial magnetic emitter fins
    b.cylinder((0.0, 15.8, 14.2), 1.35, 1.8, "orb4_emi_cyan", segs=18, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0), r_top=0.72)
    for k in range(6):
        a = k * math.pi / 3.0 + math.pi / 6.0
        b.push_xform(Matrix.Translation(Vector((0.0, 14.8, 14.2))) @ Matrix.Rotation(a, 4, "Y"))
        b.chamfer_box((3.2, 0.6, 0.0), (2.4, 3.8, 0.65), cut=0.22, mat="orb4_titanium_silver", bucket="frame")
        b.box((2.6, 2.2, 0.0), (1.1, 0.28, 0.28), "orb4_emi_amber", bucket="raw")
        b.pop_xform()

    # 4. Three-Jaw Articulated Magnetic Asteroid-Capture Grapple Claw (120-deg Radial Symmetry!)
    # Angles around Y-axis: 90 deg (top dorsal jaw -> Z=28.0m), 210 deg & 330 deg (wide lower jaws -> X=±16.0m, Z>=1.6m)
    for jaw_deg in (90.0, 210.0, 330.0):
        ja = math.radians(jaw_deg)
        # Local frame where +X is radially outward from claw axis, +Y is forward (+Y), +Z is jaw thickness/width
        b.push_xform(Matrix.Translation(claw_c) @ Matrix.Rotation(ja, 4, "Y"))
        # Note: Rotating around Y by angle `ja`: local +X points to (cos(ja), 0, sin(ja))? Wait:
        # Matrix.Rotation(theta, 4, 'Y') maps (1,0,0) -> (cos, 0, -sin) in right-handed coords!
        # Let's use explicit radial orientation via Z/Y or compute exact points in world frame for 100% predictability!
        b.pop_xform()

    for jaw_deg in (90.0, 215.0, 325.0):
        ja = math.radians(jaw_deg)
        rad_dir = Vector((math.cos(ja), 0.0, math.sin(ja)))
        tan_dir = Vector((-math.sin(ja), 0.0, math.cos(ja)))
        fwd_dir = Vector((0.0, 1.0, 0.0))
        # Build exact orthonormal basis matrix: local X = rad_dir, local Y = fwd_dir, local Z = tan_dir
        basis = Matrix((
            (rad_dir.x, fwd_dir.x, tan_dir.x, claw_c.x),
            (rad_dir.y, fwd_dir.y, tan_dir.y, claw_c.y),
            (rad_dir.z, fwd_dir.z, tan_dir.z, claw_c.z),
            (0.0,       0.0,       0.0,       1.0),
        ))
        b.push_xform(basis)

        # Heavy clevis shoulder mount on grapple collar
        b.chamfer_box((7.2, 0.2, 0.0), (3.4, 4.4, 3.8), cut=0.55, mat="orb4_gunmetal_dark", bucket="mega")
        b.cylinder((7.6, 1.4, 0.0), 1.05, 4.4, "orb4_titanium_silver", segs=16, bucket="smooth")

        # Proximal Armored Jaw Arm — sleek dark weathered titanium/gunmetal (ZERO bright toy yellow slab!)
        arm1_pts = [(6.8, 0.8), (8.8, 0.2), (14.4, 9.6), (13.6, 11.4), (11.2, 11.0), (6.4, 3.0)]
        b.extrude_poly(arm1_pts, 2.75, axis="Z", center=(0.0, 0.0, 0.0), mat="orb4_slate_armor", bucket="mega")
        # Inner dark armored spine plate + structural truss gussets
        arm1_in = [(7.4, 1.6), (8.4, 1.2), (13.4, 9.5), (12.0, 10.2)]
        b.extrude_poly(arm1_in, 3.30, axis="Z", center=(0.0, 0.0, 0.0), mat="orb4_gunmetal_dark", bucket="shell")
        # Restrained weathered industrial ochre-brass shoulder trim stripe along jaw flank
        b.box((10.2, 5.6, 0.0), (0.65, 4.6, 3.45), "orb4_hazard_yellow", bucket="detail", rot=(0.0, 0.0, math.radians(-30.0)))
        # Knuckle hinge pin drum at elbow (R=12.8, Y=10.4)
        b.cylinder((12.8, 10.4, 0.0), 1.35, 3.9, "orb4_titanium_silver", segs=18, bucket="smooth")
        b.cylinder((12.8, 10.4, 0.0), 0.72, 4.3, "orb4_accent_orange", segs=14, bucket="smooth")

        # Distal Curved Asteroid-Capture Pincer Jaw (sweeping inward to capture tip at R=7.8, Y=19.2!)
        arm2_pts = [(11.6, 10.0), (14.0, 10.6), (12.6, 16.4), (8.2, 19.6), (6.8, 18.8), (9.8, 14.8)]
        b.extrude_poly(arm2_pts, 2.55, axis="Z", center=(0.0, 0.0, 0.0), mat="orb4_slate_armor", bucket="mega")
        # Magnetic Grip Pad & Carbide Anchor Teeth lining the inner capture surface
        for t_i in range(4):
            tf = (t_i + 0.5) / 4.0
            tx = 10.2 - tf * 2.8
            ty = 12.2 + tf * 6.2
            b.box((tx - 0.55, ty, 0.0), (0.95, 1.15, 2.85), "orb4_gunmetal_dark", bucket="frame", rot=(0.0, 0.0, math.radians(32.0)))
            b.box((tx - 1.02, ty - 0.1, 0.0), (0.32, 0.68, 2.20), "orb4_emi_amber", bucket="raw", rot=(0.0, 0.0, math.radians(32.0)))
        # Tip magnetic anchor spike
        b.box((7.3, 19.2, 0.0), (1.35, 1.10, 1.95), "orb4_titanium_silver", bucket="frame", rot=(0.0, 0.0, math.radians(40.0)))

        # Twin Gleaming Hydraulic Piston Actuators per Jaw (Proximal + Elbow!)
        for sz in (-1.55, +1.55):
            b.hydraulic_piston((6.8, -2.4, sz), (11.6, 7.6, sz), r_cyl=0.46, mat_cyl="orb4_hazard_yellow", mat_rod="orb4_titanium_silver")
            b.hydraulic_piston((9.6, 4.4, sz * 0.92), (12.2, 14.2, sz * 0.92), r_cyl=0.38, mat_cyl="orb4_accent_orange", mat_rod="orb4_titanium_silver")

        # Hazard strobe & magnetic lock beacon on outer elbow
        b.sphere((14.2, 10.4, 0.0), 0.34, "orb4_emi_red", u_segs=10, v_segs=8, bucket="raw")
        b.pop_xform()

    # 5. Cantilevered Twin Industrial Floodlight Gantries Flanking the Grapple Collar
    for sx in (-1.0, 1.0):
        b.truss_span((sx * 6.8, 9.5, 16.5), (sx * 13.8, 13.5, 20.8), 1.3, 1.3, n_bays=5, chord_r=0.14, mat="orb4_titanium_silver")
        b.chamfer_box((sx * 14.2, 14.0, 21.0), (1.8, 2.6, 1.6), cut=0.25, mat="orb4_gunmetal_dark", bucket="frame")
        b.floodlight_pod((sx * 13.8, 15.4, 21.4), scale=1.45, rot=(math.radians(-18.0), 0.0, math.pi + sx * math.radians(22.0)), emi_mat="orb4_emi_warm")
        b.floodlight_pod((sx * 13.8, 15.4, 20.1), scale=1.35, rot=(math.radians(-28.0), 0.0, math.pi + sx * math.radians(18.0)), emi_mat="orb4_emi_cyan")
        b.sphere((sx * 14.2, 14.0, 22.35), 0.32, "orb4_emi_red", u_segs=10, v_segs=8, bucket="raw")

    # 6. Star Citizen Tier-3 Micro-Engineering: Electromagnetic Jaw Coils, Boom Gussets, Ladders & Hydraulic Manifolds
    b.bolt_ring((0.0, 14.95, 14.2), 6.85, n_bolts=28, bolt_r=0.16, bolt_h=0.28, rot=(math.pi * 0.5, 0.0, 0.0))
    b.bolt_ring((0.0, 10.05, 14.2), 6.85, n_bolts=28, bolt_r=0.16, bolt_h=0.28, rot=(math.pi * 0.5, 0.0, 0.0))
    for sx in (-1.0, +1.0):
        # Caged vertical service ladders climbing the rear drive house
        b.catwalk_ladder((sx * 8.95, -26.5, 2.8), height=16.6, width=0.68, rot_z=sx * math.pi * 0.5, caged=True)
        # Mechanical power-distribution greeble bays on drive house flanks & rear
        b.greeble_panel_bay((sx * 8.85, -24.2, 15.6), 4.6, 3.2, 0.55, rot=(0.0, 0.0, sx * math.pi * 0.5), n_pipes=4, add_screen=True)
        b.greeble_panel_bay((sx * 4.2, -31.95, 13.0), 4.8, 5.2, 0.55, rot=(0.0, 0.0, 0.0), n_pipes=4, add_screen=(sx < 0))
        # High-pressure hydraulic manifold bundles running along the twin boom trusses
        b.pipe_bundle_run((sx * 6.8, -16.0, 16.4), (sx * 6.0, +11.2, 16.8), count=4, pipe_r=0.15, spacing=0.40, n_clamps=8)
        b.pipe_bundle_run((sx * 6.8, -16.0, 11.4), (sx * 6.0, +11.2, 11.8), count=3, pipe_r=0.14, spacing=0.38, n_clamps=8)
        # Bolted truss gusset plates & cooling fin packs along boom flanks
        for gy in (-12.0, -6.5, -1.0, +4.5, +9.5):
            b.chamfer_box((sx * 6.85, gy, 17.2), (0.48, 1.9, 1.5), cut=0.18, mat="orb4_titanium_silver", bucket="frame")
            b.chamfer_box((sx * 6.85, gy, 10.6), (0.48, 1.9, 1.5), cut=0.18, mat="orb4_titanium_silver", bucket="frame")
            b.louver_bank((sx * 3.8, gy, 14.0), 2.4, 2.6, 0.45, n_blades=6, rot=(0.0, 0.0, sx * math.pi * 0.5))
    # Rear counterweight coolant tank bank & dorsal radar/telemetry array
    for cx in (-4.8, -1.6, +1.6, +4.8):
        b.cylinder((cx, -24.0, 21.6), 1.15, 2.8, "orb4_gold_foil", segs=16, bucket="smooth")
        b.bolted_flange((cx, -24.0, 22.4), 1.18, n_bolts=8)
    b.parabolic_dish_unit((0.0, -29.0, 21.8), radius=2.4, rot=(math.radians(-30.0), 0.0, 0.0))

    # Extra electromagnetic induction rib coils & hydraulic manifold shields on all 3 jaws
    for jaw_deg in (90.0, 215.0, 325.0):
        ja = math.radians(jaw_deg)
        rad_dir = Vector((math.cos(ja), 0.0, math.sin(ja)))
        tan_dir = Vector((-math.sin(ja), 0.0, math.cos(ja)))
        fwd_dir = Vector((0.0, 1.0, 0.0))
        basis = Matrix((
            (rad_dir.x, fwd_dir.x, tan_dir.x, claw_c.x),
            (rad_dir.y, fwd_dir.y, tan_dir.y, claw_c.y),
            (rad_dir.z, fwd_dir.z, tan_dir.z, claw_c.z),
            (0.0,       0.0,       0.0,       1.0),
        ))
        b.push_xform(basis)
        for ci in range(8):
            tf = ci / 7.0
            rx_c = 7.6 + tf * 5.0
            ry_c = 1.8 + tf * 8.0
            b.chamfer_box((rx_c, ry_c, 0.0), (1.15, 0.72, 3.65), cut=0.14, mat="orb4_titanium_silver", bucket="frame")
            b.box((rx_c + 0.62, ry_c, 0.0), (0.18, 0.42, 2.8), "orb4_gold_foil", bucket="detail")
            for sz_b in (-1.92, +1.92):
                b.cylinder((rx_c, ry_c, sz_b), 0.16, 0.24, "orb4_gunmetal_dark", segs=8, bucket="smooth")
        # Distal claw cooling fins & magnetic flux ribs along outer spine
        for di in range(5):
            tf = di / 4.0
            dx_c = 12.8 - tf * 4.4
            dy_c = 11.4 + tf * 6.8
            b.chamfer_box((dx_c + 0.75, dy_c, 0.0), (0.85, 0.62, 2.85), cut=0.10, mat="orb4_gunmetal_dark", bucket="frame")
            b.louver_bank((dx_c + 1.15, dy_c, 0.0), 1.6, 0.48, 0.32, n_blades=4, rot=(0.0, math.pi * 0.5, 0.0))
        b.bolt_ring((12.8, 10.4, +2.05), 1.05, n_bolts=12, bolt_r=0.10, bolt_h=0.18)
        b.bolt_ring((12.8, 10.4, -2.05), 1.05, n_bolts=12, bolt_r=0.10, bolt_h=0.18)
        b.pop_xform()


# ---------------------------------------------------------------------------
# MODULE 4: `orb4_docking_collar_airlock_16m` (16x24x14m, ~35–55k tris)
# ---------------------------------------------------------------------------
def build_orb4_docking_collar_airlock_16m(b: OrbitalV4Builder) -> None:
    """16x24x14m Hard-dock ship-to-station telescoping umbilical airlock arm.

    Features:
      - Heavy beveled octagonal station-side bulkhead manifold (16x14m, Y=-12..-5m, Z=0..14m)
        with cryo umbilical hose reels, gold MLI tanks, OLED status terminals & signage.
      - Telescoping 9-rib pleated accordion bellows tunnel (Y=-5..+5.5m) alternating dark-recess
        folds with brushed-titanium compression rings, 4 telescoping hydraulic extension rams &
        dual overhead cable-carrier drag chains.
      - Forward hard-dock capture collar (Y=+5.5..+12m) with 8 magnetic latch dogs, alignment
        guide petals, recessed twin armored pressure hatch doors with rotary lock wheel &
        recessed glowing cyan/amber optical alignment rails along all 4 quadrants.
      - Safety-orange exterior EVA handholds, caged EVA work floodlights & warning strobes.
    """
    zc = 7.0  # Centerline height (total Z=0..14.0m)

    # 1. Station-Side Armored Bulkhead Mounting Collar & Base Cradle (Y=-12..-5.2m, Z=0..14m)
    b.chamfer_box((0.0, -8.6, 1.05), (15.6, 6.8, 2.1), cut=1.2, mat="orb4_slate_armor", bucket="mega")
    b.chamfer_box((0.0, -8.8, zc), (15.8, 6.4, 13.4), cut=2.6, mat="orb4_pearl_hull", bucket="mega", axis="Y")
    b.chamfer_box((0.0, -5.8, zc), (13.6, 1.8, 11.4), cut=2.2, mat="orb4_titanium_silver", bucket="shell", axis="Y")
    b.chamfer_box((0.0, -11.6, zc), (14.4, 1.2, 12.2), cut=2.3, mat="orb4_gunmetal_dark", bucket="shell", axis="Y")
    # Bolted bulkhead shear gussets & louver vents on station collar flanks
    for sx in (-1.0, 1.0):
        for dz in (-3.6, 0.0, +3.6):
            b.box((sx * 7.85, -8.6, zc + dz), (0.65, 5.2, 0.72), "orb4_titanium_silver", bucket="frame")
        b.louver_bank((sx * 7.92, -8.6, zc - 1.8), 3.4, 2.2, 0.45, n_blades=6, rot=(0.0, 0.0, sx * math.pi * 0.5))
        # Twin Gold MLI Cryo/Airlock Pressurization Tanks + Umbilical Pipe Runs
        b.cylinder((sx * 6.8, -6.2, zc + 3.2), 0.78, 3.6, "orb4_gold_foil", segs=16, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        b.bolted_flange((sx * 6.8, -5.0, zc + 3.2), 0.80, rot=(math.pi * 0.5, 0.0, 0.0), n_bolts=8)
        b.cylinder((sx * 6.8, -6.2, zc - 3.2), 0.78, 3.6, "orb4_gold_foil", segs=16, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        b.bolted_flange((sx * 6.8, -5.0, zc - 3.2), 0.80, rot=(math.pi * 0.5, 0.0, 0.0), n_bolts=8)
        # External EVA status UI terminal + illuminated airlock signage
        b.box((sx * 7.92, -6.6, zc + 1.8), (0.32, 1.9, 1.45), "orb4_gunmetal_dark", bucket="detail")
        b.atlas_quad((sx * 8.10, -6.6, zc + 1.8), 1.65, 1.15, atlas="ui", region="airlock_status", facing="+X" if sx > 0 else "-X")
        b.atlas_quad((sx * 8.05, -8.6, zc + 4.8), 3.4, 0.95, atlas="signage", region="airlock_pressurized", facing="+X" if sx > 0 else "-X")

    # Hazard chevron skirt along lower base
    b.hazard_chevron_bar((0.0, -5.15, 0.82), 11.4, 0.25, 0.75, n_stripes=10, axis="X")

    # 2. Telescoping 9-Rib Pleated Accordion Bellows Tunnel (Y=-5.0..+5.4m)
    n_pleats = 9
    y_start, y_end = -4.9, +5.3
    pleat_step = (y_end - y_start) / n_pleats
    # Inner pressurized structural core drum
    b.cylinder((0.0, 0.2, zc), 3.65, 10.6, "orb4_dark_recess", segs=24, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    for i in range(n_pleats):
        py = y_start + (i + 0.5) * pleat_step
        # Pleated dark-recess bellows fold (tapered bi-cone)
        b.cylinder((0.0, py - pleat_step * 0.22, zc), 3.72, pleat_step * 0.44, "orb4_dark_recess", segs=24, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0), r_top=4.52)
        b.cylinder((0.0, py + pleat_step * 0.22, zc), 4.52, pleat_step * 0.44, "orb4_slate_armor", segs=24, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0), r_top=3.72)
        # Brushed-titanium compression rib ring crowning each pleat crest
        b.ring((0.0, py, zc), 4.68, 4.38, 0.26, "orb4_titanium_silver", segs=24, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        if i in (2, 6):
            b.ring((0.0, py, zc), 4.74, 4.58, 0.10, "orb4_accent_orange", segs=24, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))

    # 4 Telescoping Hydraulic Extension Rams + Dual Articulated Cable Drag Chains (45-deg corners)
    for k in range(4):
        a = k * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(a), math.sin(a)
        rx, rz = ca * 5.25, zc + sa * 5.25
        b.hydraulic_piston((rx, -5.2, rz), (rx, +6.6, rz), r_cyl=0.38, mat_cyl="orb4_slate_armor", mat_rod="orb4_titanium_silver")
        # Support guide collar mid-stroke
        b.ring((rx, 0.5, rz), 0.58, 0.42, 0.45, "orb4_gunmetal_dark", segs=12, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    # Overhead & ventral umbilical cable-carrier festoons
    for sz in (-1.0, +1.0):
        b.box((0.0, 0.2, zc + sz * 5.15), (1.35, 10.8, 0.42), "orb4_gunmetal_dark", bucket="frame")
        for dx in (-0.42, 0.0, +0.42):
            b.tube((dx, -5.2, zc + sz * 5.45), (dx, +6.4, zc + sz * 5.45), 0.11, "orb4_accent_orange" if dx == 0.0 else "orb4_gold_foil", segs=8)

    # 3. Forward Hard-Dock Ship Capture Collar & Armored Pressure Hatch Doors (Y=+5.4..+12.0m)
    # Main beveled octagonal forward docking head
    b.chamfer_box((0.0, 7.6, zc), (12.2, 4.2, 11.8), cut=2.4, mat="orb4_pearl_hull", bucket="mega", axis="Y")
    b.ring((0.0, 10.35, zc), 5.35, 3.85, 2.2, "orb4_titanium_silver", segs=24, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.ring((0.0, 11.45, zc), 4.95, 3.95, 0.85, "orb4_gunmetal_dark", segs=24, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    # Recessed Twin Armored Pressure Hatch Doors + Central Rotary Locking Wheel (Y=+9.9m)
    b.cylinder((0.0, 9.75, zc), 3.95, 0.55, "orb4_dark_recess", segs=24, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 1.55, 10.12, zc), (2.92, 0.48, 5.4), cut=0.55, mat="orb4_slate_armor", bucket="shell", axis="Y")
        b.box((sx * 1.55, 10.38, zc), (2.15, 0.16, 4.3), "orb4_pearl_hull", bucket="frame")
        b.hazard_chevron_bar((sx * 1.55, 10.42, zc - 2.35), 2.2, 0.12, 0.34, n_stripes=6, axis="X")
    # Central machined rotary pressure-lock wheel
    b.ring((0.0, 10.68, zc), 0.92, 0.72, 0.18, "orb4_hazard_yellow", segs=18, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((0.0, 10.52, zc), 0.36, 0.48, "orb4_gunmetal_dark", segs=14, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    for k in range(6):
        a = k * math.pi / 3.0
        b.tube((0.0, 10.68, zc), (math.cos(a) * 0.86, 10.68, zc + math.sin(a) * 0.86), 0.07, "orb4_titanium_silver", segs=6)

    # 8 Radial Magnetic Latch Dogs & Articulated Alignment Guide Petals protruding to Y=+12.0m
    for k in range(8):
        a = k * math.pi * 0.25
        ca, sa = math.cos(a), math.sin(a)
        b.push_xform(Matrix.Translation(Vector((0.0, 11.2, zc))) @ Matrix.Rotation(a, 4, "Y"))
        # Latch dog housing
        b.box((4.55, 0.25, 0.0), (1.10, 1.15, 0.72), "orb4_gunmetal_dark", bucket="frame")
        b.box((4.25, 0.78, 0.0), (0.65, 0.45, 0.48), "orb4_hazard_yellow", bucket="detail")
        # Angled alignment guide petal on cardinal/diagonal axes
        if k % 2 == 0:
            b.chamfer_box((5.15, 0.45, 0.0), (1.35, 1.45, 1.35), cut=0.22, mat="orb4_titanium_silver", bucket="frame", rot=(0.0, 0.0, math.radians(-14.0)))
        b.pop_xform()

    # 4. Recessed Glowing Cyan/Amber Optical Alignment Rails + Exterior EVA Handholds & Floodlights
    for k in range(4):
        a = k * math.pi * 0.5
        # Alignment rail mounted on cardinal sides (0=right, 90=top, 180=left, 270=bottom)
        rad_dir = Vector((math.cos(a), 0.0, math.sin(a)))
        tan_dir = Vector((-math.sin(a), 0.0, math.cos(a)))
        fwd_dir = Vector((0.0, 1.0, 0.0))
        basis = Matrix((
            (rad_dir.x, fwd_dir.x, tan_dir.x, 0.0),
            (rad_dir.y, fwd_dir.y, tan_dir.y, 0.0),
            (rad_dir.z, fwd_dir.z, tan_dir.z, zc),
            (0.0,       0.0,       0.0,       1.0),
        ))
        b.push_xform(basis)
        # Optical alignment rail channel extending from Y=+5.5 to +11.9m
        b.box((5.95, 8.7, 0.0), (0.68, 6.2, 1.15), "orb4_gunmetal_dark", bucket="frame")
        b.box((6.28, 8.7, 0.0), (0.14, 5.6, 0.34), "orb4_emi_cyan", bucket="raw")
        for dy in (6.4, 8.0, 9.6, 11.2):
            b.box((6.30, dy, 0.42), (0.16, 0.42, 0.16), "orb4_emi_amber", bucket="raw")
            b.box((6.30, dy, -0.42), (0.16, 0.42, 0.16), "orb4_emi_amber", bucket="raw")
        # Exterior tubular safety-orange EVA handhold rails
        for sz in (-1.35, +1.35):
            b.sweep_polyline(
                [(5.65, 6.0, sz), (6.25, 6.3, sz), (6.25, 10.6, sz), (5.65, 10.9, sz)],
                radius=0.075, ring_segs=8, mat="orb4_accent_orange", bucket="smooth",
            )
        # Caged EVA work floodlights & red anti-collision beacon
        b.floodlight_pod((6.15, 7.6, 2.25), scale=0.82, rot=(0.0, 0.0, math.pi), emi_mat="orb4_emi_warm")
        b.sphere((6.45, 11.5, 0.0), 0.18, "orb4_emi_red", u_segs=10, v_segs=8, bucket="raw")
        b.pop_xform()

    # Forward support cradle skid legs so collar sits flush and stable on studio deck at Z=0.0
    for sx in (-4.8, +4.8):
        b.box((sx, 7.6, 0.55), (1.35, 3.8, 1.10), "orb4_gunmetal_dark", bucket="frame")
        b.tube((sx, 7.6, 1.0), (sx * 0.92, 7.6, 2.4), 0.24, "orb4_titanium_silver", segs=10)

    # 5. Star Citizen Tier-3 Micro-Engineering: Bolted Collar Rings, Drag-Chain Links, Valve Manifolds & Hatch Dogs
    b.bolt_ring((0.0, 11.88, zc), 4.48, n_bolts=32, bolt_r=0.10, bolt_h=0.18, rot=(math.pi * 0.5, 0.0, 0.0))
    b.bolt_ring((0.0, -5.05, zc), 5.65, n_bolts=32, bolt_r=0.12, bolt_h=0.22, rot=(math.pi * 0.5, 0.0, 0.0))
    b.bolt_ring((0.0, -12.15, zc), 5.95, n_bolts=32, bolt_r=0.12, bolt_h=0.22, rot=(math.pi * 0.5, 0.0, 0.0))
    # Articulated cable drag-chain links along both dorsal & ventral umbilical festoons
    for sz in (-1.0, +1.0):
        for li in range(18):
            ly = -4.6 + li * 0.56
            b.box((0.0, ly, zc + sz * 5.38), (1.42, 0.28, 0.36), "orb4_slate_armor", bucket="detail")
            b.box((0.0, ly, zc + sz * 5.58), (1.15, 0.14, 0.10), "orb4_hazard_yellow", bucket="detail")
    # Station-side bulkhead recessed mechanical valve manifolds, pressure gauges & EVA ladders
    for sx in (-1.0, +1.0):
        b.greeble_panel_bay((sx * 7.88, -9.2, zc + 1.4), 3.6, 2.8, 0.42, rot=(0.0, 0.0, sx * math.pi * 0.5), n_pipes=4, add_screen=True)
        b.greeble_panel_bay((sx * 3.8, -12.02, zc), 4.6, 4.4, 0.42, rot=(0.0, 0.0, 0.0), n_pipes=4, add_screen=False)
        b.pipe_bundle_run((sx * 5.8, -11.4, zc + 4.4), (sx * 5.8, -5.6, zc + 4.4), count=4, pipe_r=0.12, spacing=0.32, n_clamps=5)
        b.pipe_bundle_run((sx * 5.8, -11.4, zc - 4.4), (sx * 5.8, -5.6, zc - 4.4), count=4, pipe_r=0.12, spacing=0.32, n_clamps=5)
        b.catwalk_ladder((sx * 7.98, -6.0, 1.2), height=11.4, width=0.58, rot_z=sx * math.pi * 0.5, caged=False)
    # Recessed armored pressure hatch dog linkages & locking cams on the twin doors
    for sx in (-1.0, +1.0):
        for dz in (-1.65, 0.0, +1.65):
            b.chamfer_box((sx * 2.55, 10.42, zc + dz), (0.68, 0.28, 0.42), cut=0.06, mat="orb4_titanium_silver", bucket="detail")
            b.cylinder((sx * 2.15, 10.48, zc + dz), 0.11, 0.24, "orb4_gold_foil", segs=8, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    # Dorsal optical lidar tracking pod crowning the forward docking ring (keeps ventral Z>=0.0 flush!)
    b.chamfer_box((0.0, 8.2, zc + 6.22), (3.8, 3.2, 1.05), cut=0.22, mat="orb4_slate_armor", bucket="frame")
    b.louver_bank((0.0, 8.2, zc + 6.72), 2.8, 0.55, 1.4, n_blades=6, rot=(math.pi * 0.5, 0.0, 0.0))
    b.box((0.0, 9.85, zc + 6.22), (2.4, 0.18, 0.48), "orb4_obsidian_shutter", bucket="raw")
    b.box((0.0, 9.95, zc + 6.22), (1.8, 0.08, 0.14), "orb4_emi_cyan", bucket="raw")
    # Ventral compact belly sensor bar tucked cleanly above Z=0.45m
    b.chamfer_box((0.0, 8.2, 1.05), (3.4, 2.8, 0.68), cut=0.14, mat="orb4_slate_armor", bucket="frame")
    b.box((0.0, 9.64, 1.05), (2.2, 0.16, 0.28), "orb4_emi_cyan", bucket="raw")
    # Twin External Cryo Umbilical Hose Reels + Forward Latch Hydraulic Actuators + Standoff Sensor Shrouds
    for sx in (-1.0, +1.0):
        # Coiled umbilical hose reel drum mounted on station collar flank
        b.cylinder((sx * 6.8, -8.8, zc), 1.35, 1.65, "orb4_gunmetal_dark", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((sx * 7.65, -8.8, zc), 1.55, 0.65, 0.22, "orb4_hazard_yellow", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        for k in range(5):
            b.ring((sx * (6.2 + k * 0.28), -8.8, zc), 1.44, 1.26, 0.14, "orb4_accent_orange", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        # Recessed pressure-equalization manifold panels on forward collar flanks
        b.greeble_panel_bay((sx * 6.18, 7.6, zc - 2.2), 2.8, 2.2, 0.36, rot=(0.0, 0.0, sx * math.pi * 0.5), n_pipes=3, add_screen=True)
        b.greeble_panel_bay((sx * 6.18, 7.6, zc + 2.2), 2.8, 2.2, 0.36, rot=(0.0, 0.0, sx * math.pi * 0.5), n_pipes=3, add_screen=False)
        # Compact hydraulic clamping actuators for forward docking capture latches
        for sz in (-1.0, +1.0):
            b.hydraulic_piston((sx * 4.4, 7.2, zc + sz * 4.4), (sx * 4.8, 11.4, zc + sz * 4.6), r_cyl=0.22, mat_cyl="orb4_hazard_yellow", mat_rod="orb4_titanium_silver")
    # Radial hex bolt rings securing each bellows compression ring
    for bi in (1, 3, 5, 7):
        py = y_start + (bi + 0.5) * pleat_step
        b.bolt_ring((0.0, py, zc), 4.56, n_bolts=20, bolt_r=0.075, bolt_h=0.14, rot=(math.pi * 0.5, 0.0, 0.0))


# ---------------------------------------------------------------------------
# MODULE 5: `orb4_foldout_thermal_radiator_wing_120m` (120x34x10m, ~45–75k tris)
# ---------------------------------------------------------------------------
def build_orb4_foldout_thermal_radiator_wing_120m(b: OrbitalV4Builder) -> None:
    """120x34x10m Massive Star Citizen-scale accordion-hinge heat-rejection radiator array.

    Features:
      - Monumental root rotary gimbal hub & deployment gearbox housing (X=-60..-46m, Z=0..10m)
        with coolant rotary manifolds, hydraulic deployment rams & gold MLI accumulator drums.
      - Full 120m central 3D triangulated titanium/gunmetal space-frame truss spine (X=-60..+60m)
        with glowing cherry-amber primary heat-exchange coolant manifolds running end-to-end.
      - 8 pairs (16 panels) of accordion-hinged cantilevered radiator wings spanning Y=-17..+17m,
        with scissor-link hinge joints, beveled titanium perimeter frames, louvered dark-carbon
        heat-rejection fins (ZERO translucent glass!) & glowing cherry-amber feeder ribs.
      - Intermediate gold MLI thermal foil accumulator drum pods, bolted pipe elbows & tip beacons.
    """
    zc = 5.0  # Wing centerline height (total Z=0..10.0m)

    # 1. Heavy Root Rotary Gimbal Hub & Deployment Gearbox Pedestal (X=-60..-46m, Z=0..10m)
    b.chamfer_box((-54.0, 0.0, 1.15), (12.0, 11.4, 2.3), cut=1.6, mat="orb4_slate_armor", bucket="mega")
    b.chamfer_box((-55.2, 0.0, zc), (9.6, 9.8, 8.6), cut=1.5, mat="orb4_pearl_hull", bucket="mega")
    b.ring((-49.6, 0.0, zc), 4.4, 3.1, 2.2, "orb4_titanium_silver", segs=24, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((-47.8, 0.0, zc), 3.9, 2.8, 1.4, "orb4_gunmetal_dark", segs=24, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    # Root coolant rotary manifold drums wrapped in crinkled gold MLI thermal foil
    for sy in (-4.4, +4.4):
        b.cylinder((-52.5, sy, zc), 1.55, 6.2, "orb4_gold_foil", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.bolted_flange((-50.2, sy, zc), 1.58, rot=(0.0, math.pi * 0.5, 0.0), n_bolts=8)
        b.bolted_flange((-54.8, sy, zc), 1.58, rot=(0.0, math.pi * 0.5, 0.0), n_bolts=8)
        # Hydraulic wing-deployment pistons bracing the root hub into the central spine
        b.hydraulic_piston((-51.0, sy * 0.85, zc + 2.6), (-42.0, sy * 0.45, zc + 1.8), r_cyl=0.42, mat_cyl="orb4_hazard_yellow", mat_rod="orb4_titanium_silver")
        b.hydraulic_piston((-51.0, sy * 0.85, zc - 2.6), (-42.0, sy * 0.45, zc - 1.8), r_cyl=0.42, mat_cyl="orb4_hazard_yellow", mat_rod="orb4_titanium_silver")
    # Root signage & high-voltage thermal hazard stripe
    b.hazard_chevron_bar((-59.95, 0.0, 1.25), 8.2, 0.25, 0.95, n_stripes=10, axis="Y")
    b.atlas_quad((-55.2, -4.96, 6.8), 3.6, 1.05, atlas="signage", region="danger_high_voltage", facing="-Y")
    b.atlas_quad((-55.2, +4.96, 6.8), 3.6, 1.05, atlas="signage", region="danger_high_voltage", facing="+Y")
    # Root crown sensor beacon reaching Z=10.0m
    b.cylinder((-55.2, 0.0, 9.55), 0.72, 0.75, "orb4_gunmetal_dark", segs=14, bucket="smooth")
    b.sphere((-55.2, 0.0, 9.95), 0.22, "orb4_emi_red", u_segs=10, v_segs=8, bucket="raw")

    # 2. Full 120m Central 3D Triangulated Titanium Truss Spine (X=-48..+60m)
    b.truss_span((-48.0, 0.0, zc), (+59.5, 0.0, zc), 3.8, 3.8, n_bays=24, chord_r=0.28, mat="orb4_gunmetal_dark", chord_mat="orb4_titanium_silver")
    # Glowing cherry-amber primary molten-salt heat-exchange pipes running along top & bottom of spine
    for sz in (-1.25, +1.25):
        for sy in (-0.85, +0.85):
            b.tube((-49.0, sy, zc + sz), (+58.5, sy, zc + sz), 0.26, "orb4_emi_radiator", segs=10, bucket="raw")
    # Intermediate Spine Junction Nodes with Gold MLI Thermal Foil Accumulator Drums & Support Skids
    node_xs = (-32.0, -10.0, +12.0, +34.0, +56.0)
    for ni, nx in enumerate(node_xs):
        b.chamfer_box((nx, 0.0, zc), (3.4, 5.2, 4.8), cut=0.65, mat="orb4_slate_armor", bucket="shell")
        b.ring((nx, 0.0, zc), 2.85, 2.35, 3.65, "orb4_titanium_silver", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        # Twin dorsal/ventral gold MLI thermal foil drums strapped to each spine node
        for sz in (-2.75, +2.75):
            b.cylinder((nx, 0.0, zc + sz), 1.05, 4.4, "orb4_gold_foil", segs=16, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
            for sy in (-1.4, +1.4):
                b.ring((nx, sy, zc + sz), 1.14, 1.02, 0.26, "orb4_titanium_silver", segs=16, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        # Support cradle pedestal under selected nodes so 120m array rests flush at Z=0.0
        if ni in (1, 3):
            b.box((nx, 0.0, 0.65), (2.4, 4.4, 1.3), "orb4_gunmetal_dark", bucket="frame")
            b.tube((nx, -1.6, 1.2), (nx, -1.6, 2.8), 0.22, "orb4_titanium_silver", segs=8)
            b.tube((nx, +1.6, 1.2), (nx, +1.6, 2.8), 0.22, "orb4_titanium_silver", segs=8)
        # Warning amber/red beacons at tip node
        if ni == len(node_xs) - 1:
            b.chamfer_box((+58.6, 0.0, zc), (2.6, 4.6, 3.8), cut=0.55, mat="orb4_pearl_hull", bucket="shell")
            b.sphere((+60.0, 0.0, zc), 0.34, "orb4_emi_red", u_segs=10, v_segs=8, bucket="raw")
            b.rcs_thruster_pod((+58.6, 0.0, zc + 2.8), scale=0.85)

    # 3. 8 Pairs (16 Total) Accordion-Hinged Louvered Dark-Carbon Radiator Wings (Y=-17..+17m!)
    # Alternating subtle accordion fold angles (+/- 10 deg in Z) for unmistakable foldable aerospace silhouette!
    bay_centers_x = [-41.5, -26.5, -18.0, -2.5, +6.0, +21.5, +29.5, +45.5]
    panel_len_x = 11.2
    wing_span_y = 13.8  # Extends from |Y|=3.2m to |Y|=17.0m (total Y=34.0m!)

    for b_idx, bx in enumerate(bay_centers_x):
        fold_sign = 1.0 if (b_idx % 2 == 0) else -1.0
        tilt_rad = math.radians(11.0 * fold_sign)
        for sy in (-1.0, +1.0):
            # Root scissor-hinge actuator yoke connecting spine to wing bay
            y_root = sy * 2.8
            y_mid = sy * (3.2 + wing_span_y * 0.5)
            y_tip = sy * (3.2 + wing_span_y)
            b.cylinder((bx - 4.2, y_root, zc), 0.42, 1.6, "orb4_titanium_silver", segs=12, bucket="smooth")
            b.cylinder((bx + 4.2, y_root, zc), 0.42, 1.6, "orb4_titanium_silver", segs=12, bucket="smooth")
            b.tube((bx - 4.2, y_root, zc + 0.9), (bx - 1.4, sy * 6.8, zc), 0.16, "orb4_hazard_yellow", segs=8)
            b.tube((bx + 4.2, y_root, zc - 0.9), (bx + 1.4, sy * 6.8, zc), 0.16, "orb4_hazard_yellow", segs=8)

            # Accordion-angled radiator wing panel frame
            b.push_xform(Matrix.Translation(Vector((bx, y_mid, zc))) @ Matrix.Rotation(tilt_rad, 4, "Y"))
            # Heavy beveled titanium outer perimeter frame (X=panel_len_x, Y=wing_span_y, Z=0.72m)
            ft = 0.58
            b.box((0.0, -wing_span_y * 0.5 + ft * 0.5, 0.0), (panel_len_x, ft, 0.82), "orb4_titanium_silver", bucket="frame")
            b.box((0.0, +wing_span_y * 0.5 - ft * 0.5, 0.0), (panel_len_x, ft, 0.82), "orb4_titanium_silver", bucket="frame")
            b.box((-panel_len_x * 0.5 + ft * 0.5, 0.0, 0.0), (ft, wing_span_y, 0.82), "orb4_pearl_hull", bucket="frame")
            b.box((+panel_len_x * 0.5 - ft * 0.5, 0.0, 0.0), (ft, wing_span_y, 0.82), "orb4_pearl_hull", bucket="frame")
            # Mid-span structural stiffener cross-spar
            b.box((0.0, 0.0, 0.0), (panel_len_x - ft, 0.42, 0.78), "orb4_slate_armor", bucket="frame")

            # Glowing Cherry-Amber Heat-Exchange Pipe Manifolds & Deep Dark-Carbon Louvered Fin Core!
            # Recessed dark thermal cavity backing so matte dark-carbon louvers pop dramatically against cherry-red coolant pipes!
            b.box((0.0, 0.0, 0.0), (panel_len_x - 1.3, wing_span_y - 1.4, 0.14), "orb4_dark_recess", bucket="raw")
            for rx in (-3.8, -1.3, +1.3, +3.8):
                b.tube((rx, -wing_span_y * 0.46, 0.16), (rx, +wing_span_y * 0.46, 0.16), 0.18, "orb4_emi_radiator", segs=8, bucket="raw")
                b.tube((rx, -wing_span_y * 0.46, -0.16), (rx, +wing_span_y * 0.46, -0.16), 0.18, "orb4_emi_radiator", segs=8, bucket="raw")
            # Transverse glowing cherry-amber feeder manifolds at root & mid-span
            for py_h in (-wing_span_y * 0.42, 0.0, +wing_span_y * 0.42):
                b.tube((-4.2, py_h, 0.0), (+4.2, py_h, 0.0), 0.22, "orb4_emi_radiator", segs=8, bucket="raw")

            # Prominent Louvered Dark-Carbon Heat-Rejection Fin Slats (15 crisp high-relief fins per wing bay!)
            n_slats = 15
            usable_y = wing_span_y - 1.5
            for si in range(n_slats):
                fy = -usable_y * 0.5 + (si + 0.5) * (usable_y / n_slats)
                b.box(
                    (0.0, fy, 0.0),
                    (panel_len_x - 1.25, 0.42, 0.82),
                    "orb4_gunmetal_dark", bucket="detail", rot=(math.radians(32.0), 0.0, 0.0),
                )
            # Wingtip heat-rejection sensor cap & amber clearance beacon
            b.box((0.0, sy * (wing_span_y * 0.5 + 0.16), 0.0), (2.4, 0.36, 0.42), "orb4_accent_orange", bucket="detail")
            b.sphere((0.0, sy * (wing_span_y * 0.5 + 0.38), 0.0), 0.22, "orb4_emi_amber", u_segs=8, v_segs=6, bucket="raw")
            # Bolted thermal header manifold flanges & mid-rib tension tie-rods along every wing bay!
            for rx in (-2.4, +2.4):
                b.bolted_flange((rx, -sy * (wing_span_y * 0.44), 0.0), 0.19, rot=(math.pi * 0.5, 0.0, 0.0), n_bolts=6)
            for dx_r in (-4.8, 0.0, +4.8):
                b.box((dx_r, 0.0, 0.48), (0.28, wing_span_y - 1.0, 0.14), "orb4_titanium_silver", bucket="detail")
                b.box((dx_r, 0.0, -0.48), (0.28, wing_span_y - 1.0, 0.14), "orb4_titanium_silver", bucket="detail")
            b.pop_xform()
            # Articulated scissor-hinge hydraulic fold piston linking spine to wing bay root
            b.hydraulic_piston((bx, sy * 2.2, zc + 1.65), (bx, sy * 6.4, zc + 0.35), r_cyl=0.22, mat_cyl="orb4_slate_armor", mat_rod="orb4_titanium_silver")

    # 4. Star Citizen Tier-3 Root & Spine Coolant Pump Greeble Bays, Bolt Rings & Secondary Collector Pipes
    b.bolt_ring((-48.4, 0.0, zc), 3.65, n_bolts=24, bolt_r=0.14, bolt_h=0.24, rot=(0.0, math.pi * 0.5, 0.0))
    for sy in (-1.0, +1.0):
        b.greeble_panel_bay((-55.2, sy * 4.92, zc - 0.8), 5.6, 3.6, 0.52, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi), n_pipes=4, add_screen=True)
        b.pipe_bundle_run((-48.0, sy * 2.1, zc + 1.9), (+56.0, sy * 2.1, zc + 1.9), count=3, pipe_r=0.14, spacing=0.38, n_clamps=12)
        b.pipe_bundle_run((-48.0, sy * 2.1, zc - 1.9), (+56.0, sy * 2.1, zc - 1.9), count=3, pipe_r=0.14, spacing=0.38, n_clamps=12)
    for nx in node_xs:
        for sy in (-1.0, +1.0):
            b.louver_bank((nx, sy * 2.62, zc), 2.4, 2.6, 0.42, n_blades=6, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi))


# ---------------------------------------------------------------------------
# MODULE 6: `orb4_intermodal_container_gantry_60m` (28x60x32m, ~60–90k tris)
# ---------------------------------------------------------------------------
def build_orb4_intermodal_container_gantry_60m(b: OrbitalV4Builder) -> None:
    """28x60x32m Zero-G orbital cargo logistics rail gantry with 4-point magnetic ISO spreader.

    Features:
      - Full 60m twin crane rail track beds (X=±12m, Y=-30..+30m, Z=0..2.2m) with beveled
        orbital deck girders, yellow hazard curb stripes & rail bumper stops.
      - Towering twin A-frame portal gantry legs riding on 4 heavy wheeled crane rail bogies,
        connected by massive twin 60m overhead 3D box-truss bridge girders (Z=24..31m) + catwalks.
      - Overhead traveling crane trolley with dual winch drums, tension hoist cables & suspended
        yellow/gunmetal 4-point magnetic ISO container grapple spreader hoisting a container mid-air!
      - 10 colorful weathered ISO shipping containers stacked 2–3 tiers high along the bay floor
        (orange, cobalt-teal, crimson, olive-drab, pearl-white) with corrugated ribs & lock bars.
      - Mid-span elevated Customs X-Ray Scanner Bridge with glowing cyan volumetric scan bars,
        dark-obsidian inspection cabin, OLED cargo manifests & crown hazard beacons at Z=32m.
    """
    # 1. Twin 60m Precision Crane Rail Track Beds & End Bumper Stops (X=±12.2m, Y=-30..+30m, Z=0..2.4m)
    for sx in (-1.0, 1.0):
        rx = sx * 12.2
        b.chamfer_box((rx, 0.0, 0.95), (3.4, 60.0, 1.9), cut=0.35, mat="orb4_slate_armor", bucket="mega")
        # Raised precision steel crane I-rail atop track girder
        b.box((rx, 0.0, 2.08), (0.68, 59.4, 0.42), "orb4_titanium_silver", bucket="frame")
        b.box((rx, 0.0, 2.34), (0.96, 59.4, 0.18), "orb4_gunmetal_dark", bucket="frame")
        # Hazard chevron inner safety curb along rail girder
        for cy in (-22.0, -7.5, +7.5, +22.0):
            b.hazard_chevron_bar((rx - sx * 1.75, cy, 0.95), 11.0, 0.16, 0.85, n_stripes=10, axis="Y")
        # Hydraulic rail bumper stops at both ends (Y=±29.4m)
        for sy in (-1.0, 1.0):
            b.chamfer_box((rx, sy * 29.2, 2.8), (2.4, 1.6, 1.9), cut=0.28, mat="orb4_hazard_yellow", bucket="frame")
            b.cylinder((rx, sy * 28.0, 2.8), 0.36, 1.2, "orb4_gunmetal_dark", segs=12, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))

    # Ground Cargo Bay Deck Apron & Tie-Down Strip Runners (Flush Z=0..0.32m)
    b.box((0.0, 0.0, 0.16), (21.6, 58.0, 0.32), "orb4_slate_deck", bucket="mega")
    for sx in (-8.2, 0.0, +8.2):
        b.box((sx, 0.0, 0.33), (0.38, 56.0, 0.04), "orb4_emi_amber" if sx != 0.0 else "orb4_emi_cyan", bucket="raw")

    # 2. 4 Wheeled Crane Rail Bogies + Towering Portal Gantry A-Frame Towers (Y=±21m, Z=2.2..30.8m)
    tower_ys = (-21.0, +21.0)
    for ty in tower_ys:
        for sx in (-1.0, 1.0):
            rx = sx * 12.2
            # Heavy Wheeled Crane Rail Bogie Truck (8 steel drive wheels + hydraulic clamps!)
            b.chamfer_box((rx, ty, 3.6), (3.2, 9.6, 2.0), cut=0.35, mat="orb4_gunmetal_dark", bucket="shell")
            b.hazard_chevron_bar((rx + sx * 1.65, ty, 3.5), 8.2, 0.18, 0.85, n_stripes=8, axis="Y")
            for wy in (-3.6, -1.4, +1.4, +3.6):
                b.cylinder((rx, ty + wy, 2.75), 0.62, 1.65, "orb4_titanium_silver", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
                b.cylinder((rx, ty + wy, 2.75), 0.28, 2.15, "orb4_accent_orange", segs=10, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
            # Twin slanted A-frame portal truss legs rising from bogie to Z=27.5m
            b.truss_span((rx, ty - 3.6, 4.4), (rx, ty - 1.5, 27.2), 1.8, 1.8, n_bays=10, chord_r=0.22, mat="orb4_gunmetal_dark", chord_mat="orb4_titanium_silver")
            b.truss_span((rx, ty + 3.6, 4.4), (rx, ty + 1.5, 27.2), 1.8, 1.8, n_bays=10, chord_r=0.22, mat="orb4_gunmetal_dark", chord_mat="orb4_titanium_silver")
            # Horizontal tower bracing struts & caged vertical access ladder
            for tz in (10.0, 16.5, 22.8):
                b.box((rx, ty, tz), (2.2, 5.4, 0.85), "orb4_slate_armor", bucket="frame")
            b.chamfer_box((rx, ty, 27.8), (3.6, 6.2, 3.2), cut=0.45, mat="orb4_pearl_hull", bucket="mega")
            b.box((rx + sx * 1.85, ty, 27.8), (0.18, 4.4, 1.2), "orb4_accent_orange", bucket="detail")
            # Crown anti-collision hazard beacon tower reaching Z=32.0m!
            b.cylinder((rx, ty, 30.5), 0.32, 2.4, "orb4_titanium_silver", segs=10, bucket="smooth")
            b.sphere((rx, ty, 31.85), 0.32, "orb4_emi_red", u_segs=10, v_segs=8, bucket="raw")
            b.floodlight_pod((rx - sx * 1.9, ty, 25.4), scale=1.15, rot=(math.radians(-38.0), 0.0, sx * math.pi * 0.5), emi_mat="orb4_emi_warm")

        # Transverse overhead portal tie-beam linking left & right gantry towers
        b.truss_span((-11.4, ty, 28.0), (+11.4, ty, 28.0), 2.4, 2.8, n_bays=8, chord_r=0.22, mat="orb4_titanium_silver")
        b.atlas_quad((0.0, ty + (1.45 if ty > 0 else -1.45), 28.0), 5.4, 1.5, atlas="signage", region="mag_lock_deck", facing="+Y" if ty > 0 else "-Y")

    # 3. Twin 60m Longitudinal Overhead Box-Truss Bridge Girders & Inspection Catwalks (Z=25..30.6m)
    for sx in (-1.0, 1.0):
        gx = sx * 9.8
        b.truss_span((gx, -29.5, 28.2), (gx, +29.5, 28.2), 2.4, 3.2, n_bays=18, chord_r=0.22, mat="orb4_gunmetal_dark", chord_mat="orb4_titanium_silver")
        # Suspended overhead trolley travel rail under bridge girder
        b.box((gx, 0.0, 26.25), (0.85, 58.6, 0.55), "orb4_slate_armor", bucket="frame")
        # Full-length grated maintenance catwalk with restrained safety handrails
        b.box((gx + sx * 2.1, 0.0, 26.8), (1.45, 56.0, 0.22), "orb4_grate_catwalk", bucket="frame")
        b.tube((gx + sx * 2.75, -28.0, 28.0), (gx + sx * 2.75, +28.0, 28.0), 0.08, "orb4_hazard_yellow", segs=6)

    # 4. Traveling Overhead Crane Trolley & 4-Point Magnetic ISO Container Grapple Spreader (Y=-6.5m)
    ty_hoist = -6.5
    # Heavy sliding overhead crane trolley bridge spanning X=-10..+10m at Z=25.2m
    b.chamfer_box((0.0, ty_hoist, 25.2), (21.2, 5.2, 2.1), cut=0.35, mat="orb4_slate_armor", bucket="mega")
    b.chamfer_box((0.0, ty_hoist, 26.8), (9.4, 4.4, 1.9), cut=0.35, mat="orb4_hazard_yellow", bucket="shell")
    # Dual electric hoist winch drums on trolley deck
    for sx in (-2.6, +2.6):
        b.cylinder((sx, ty_hoist, 26.6), 1.05, 3.2, "orb4_gunmetal_dark", segs=18, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((sx, ty_hoist - 1.5, 26.6), 1.25, 0.45, 0.25, "orb4_accent_orange", segs=18, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((sx, ty_hoist + 1.5, 26.6), 1.25, 0.45, 0.25, "orb4_accent_orange", segs=18, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    # 4-Point Magnetic ISO Container Grapple Spreader Frame suspended at Z=15.6m!
    sp_z = 15.6
    b.chamfer_box((0.0, ty_hoist, sp_z), (4.6, 12.6, 1.25), cut=0.25, mat="orb4_hazard_yellow", bucket="shell")
    b.box((0.0, ty_hoist, sp_z + 0.72), (3.2, 8.8, 0.65), "orb4_gunmetal_dark", bucket="frame")
    # 4 heavy steel hoist cables linking trolley winch sheaves to spreader corners
    for sx in (-1.85, +1.85):
        for sy in (-5.4, +5.4):
            b.tube((sx, ty_hoist + sy * 0.55, 24.4), (sx, ty_hoist + sy, sp_z + 0.6), 0.11, "orb4_titanium_silver", segs=8)
            # Articulated corner magnetic twist-lock grapple clamp arm!
            b.chamfer_box((sx, ty_hoist + sy, sp_z - 0.55), (0.85, 0.95, 1.45), cut=0.14, mat="orb4_gunmetal_dark", bucket="frame")
            b.box((sx, ty_hoist + sy, sp_z - 1.25), (0.62, 0.62, 0.24), "orb4_emi_amber", bucket="raw")
    # Mid-Air Suspended Orbital ISO Container locked onto the 4-point spreader!
    b.iso_container((0.0, ty_hoist, sp_z - 2.35), length=11.6, width=3.4, height=3.2, mat="orb4_accent_orange", rot=(0.0, 0.0, math.pi * 0.5), sign_region="mag_lock_deck")

    # 5. Stacked Colorful Weathered ISO Shipping Containers Along Bay Floor (10 Containers in 2–3 Tiers!)
    container_layout = [
        # (cx, cy, cz, mat, sign) — aligned along Y (rot_z = pi/2), resting flush on deck Z=0.32m!
        (-5.6, -18.5, 1.92, "orb4_accent_blue",     "sector_07_transit"),
        (-5.6, -18.5, 5.18, "orb4_accent_orange",   "mag_lock_deck"),
        (-5.6, -18.5, 8.44, "orb4_pearl_hull",      "hangar_bay_01"),
        (+5.6, -18.5, 1.92, "orb4_container_olive", "restricted_access"),
        (+5.6, -18.5, 5.18, "orb4_accent_red",      "danger_high_voltage"),
        (-5.6,  -5.5, 1.92, "orb4_container_olive", "mag_lock_deck"),
        (+5.6,  -5.5, 1.92, "orb4_accent_blue",     "sector_07_transit"),
        (+5.6,  -5.5, 5.18, "orb4_pearl_hull",      "hangar_bay_01"),
        (-5.6, +18.5, 1.92, "orb4_accent_red",      "danger_high_voltage"),
        (+5.6, +18.5, 1.92, "orb4_accent_orange",   "mag_lock_deck"),
        (+5.6, +18.5, 5.18, "orb4_accent_blue",     "sector_07_transit"),
    ]
    for cx, cy, cz, cmat, sreg in container_layout:
        b.iso_container((cx, cy, cz), length=11.4, width=3.4, height=3.2, mat=cmat, rot=(0.0, 0.0, math.pi * 0.5), sign_region=sreg)

    # 6. Mid-Span Elevated Customs X-Ray Scanner Bridge & Control Cabin (Y=+8.5m, Z=0..18.5m)
    sy_scan = +8.5
    for sx in (-1.0, 1.0):
        # Armored scanner arch portal legs flanking cargo lanes
        b.chamfer_box((sx * 9.6, sy_scan, 8.2), (2.2, 3.8, 16.0), cut=0.35, mat="orb4_pearl_hull", bucket="mega")
        # Vertical glowing cyan volumetric customs scanner emitter strip facing inward!
        b.box((sx * 8.45, sy_scan, 7.6), (0.28, 1.35, 12.6), "orb4_gunmetal_dark", bucket="frame")
        b.box((sx * 8.28, sy_scan, 7.6), (0.14, 0.42, 11.8), "orb4_emi_cyan", bucket="raw")
        b.hazard_chevron_bar((sx * 9.6, sy_scan - 1.95, 1.8), 2.0, 0.16, 2.2, n_stripes=6, axis="Z")
    # Overhead Customs Bridge Deck & Angled Dark-Obsidian Inspection Control Cabin (Z=14.8..18.8m)
    b.chamfer_box((0.0, sy_scan, 16.2), (22.0, 4.4, 3.2), cut=0.55, mat="orb4_pearl_hull", bucket="mega")
    b.chamfer_box((0.0, sy_scan, 17.9), (11.6, 3.8, 2.2), cut=0.45, mat="orb4_slate_armor", bucket="shell")
    # Opaque glossy dark-obsidian overlook windows + warm backlit interior console strip
    for fdir in (-1.0, 1.0):
        b.box((0.0, sy_scan + fdir * 1.92, 17.85), (9.2, 0.18, 1.25), "orb4_obsidian_shutter", bucket="raw")
        b.box((0.0, sy_scan + fdir * 1.86, 17.55), (8.4, 0.10, 0.34), "orb4_emi_warm", bucket="raw")
        b.box((0.0, sy_scan + fdir * 2.22, 15.2), (16.2, 0.16, 0.24), "orb4_emi_cyan", bucket="raw")
    # Overhead scanner emitter bar + cargo manifest UI displays
    b.box((0.0, sy_scan, 14.52), (16.4, 0.48, 0.18), "orb4_emi_cyan", bucket="raw")
    b.atlas_quad((-5.8, sy_scan - 2.24, 16.4), 2.4, 1.4, atlas="ui", region="cargo_manifest", facing="-Y")
    b.atlas_quad((+5.8, sy_scan - 2.24, 16.4), 2.4, 1.4, atlas="ui", region="security_cam", facing="-Y")
    b.sphere((-10.2, sy_scan, 18.2), 0.28, "orb4_emi_amber", u_segs=10, v_segs=8, bucket="raw")
    b.sphere((+10.2, sy_scan, 18.2), 0.28, "orb4_emi_amber", u_segs=10, v_segs=8, bucket="raw")

    # 7. Star Citizen Tier-3 Micro-Engineering: Caged Tower Ladders, Bogie Drive Gearboxes, Cable Festoons & Customs Cooling
    for ty in tower_ys:
        for sx in (-1.0, +1.0):
            rx = sx * 12.2
            # Caged industrial vertical access ladder climbing each gantry tower leg
            b.catwalk_ladder((rx + sx * 1.65, ty + 2.8, 2.4), height=24.6, width=0.62, rot_z=sx * math.pi * 0.5, caged=True)
            # Hydraulic bogie wheel-drive gearboxes & rail clamp assemblies
            for dy_b in (-2.5, +2.5):
                b.chamfer_box((rx + sx * 1.45, ty + dy_b, 3.3), (1.1, 1.6, 1.3), cut=0.16, mat="orb4_slate_armor", bucket="frame")
                b.cylinder((rx + sx * 2.05, ty + dy_b, 3.3), 0.38, 0.55, "orb4_gold_foil", segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
            b.greeble_panel_bay((rx, ty - 4.82 if ty < 0 else ty + 4.82, 3.6), 2.6, 1.5, 0.36, rot=(0.0, 0.0, 0.0 if ty < 0 else math.pi), n_pipes=3, add_screen=False)
    # Customs scanner bridge exterior cooling louver bays, pipe conduits & roof comms dish
    for sx in (-1.0, +1.0):
        b.greeble_panel_bay((sx * 10.72, sy_scan, 6.2), 3.2, 4.6, 0.48, rot=(0.0, 0.0, sx * math.pi * 0.5), n_pipes=4, add_screen=True)
        b.louver_bank((sx * 10.72, sy_scan, 12.2), 3.2, 3.2, 0.48, n_blades=7, rot=(0.0, 0.0, sx * math.pi * 0.5))
        # Power festoon cable loops suspended below overhead bridge girder
        b.pipe_bundle_run((sx * 11.4, -27.5, 25.6), (sx * 11.4, +27.5, 25.6), count=3, pipe_r=0.11, spacing=0.30, n_clamps=12)
    b.parabolic_dish_unit((0.0, sy_scan, 19.3), radius=1.85, rot=(math.radians(24.0), 0.0, 0.0))
    # 4-Point Spreader hydraulic twist-lock corner pistons
    for sx in (-1.85, +1.85):
        for sy in (-5.4, +5.4):
            b.hydraulic_piston((sx * 0.65, ty_hoist + sy * 0.72, sp_z + 0.35), (sx, ty_hoist + sy, sp_z - 0.15), r_cyl=0.18, mat_cyl="orb4_accent_orange", mat_rod="orb4_titanium_silver")


# ---------------------------------------------------------------------------
# MODULE 7: `orb4_pressurized_galleria_concourse_48m` (48x24x14m, ~70–100k tris)
#           100% ENTERABLE WALKABLE SHELL + PAIRED `_c.glb` COLLIDER!
# ---------------------------------------------------------------------------
def build_orb4_pressurized_galleria_concourse_48m(b: OrbitalV4Builder) -> None:
    """48x24x14m Star Citizen two-tier pressurized station promenade concourse hall.

    100% ENTERABLE WALKABLE SHELL + `_c.glb`:
      - Length X = -24..+24m (48m), Width Y = -12..+12m (24m), Height Z = 0..14m.
      - Wide unobstructed 8.4m x 6.6m end portals at BOTH X=-24m and X=+24m (well above 6m!).
      - Sweeping vaulted pearl/titanium structural arch ribs (7 ribs spaced every 7.2m).
      - Recessed panoramic dark-obsidian skylight vault frames (ZERO translucent glass!) with
        warm cove-light channels & titanium cross-purlins.
      - Two-tier cantilevered mezzanine balconies along Y=±6.4..±11.4m (Z=5.2m) with dark-obsidian
        & titanium balustrades, warm soffit lighting, structural knee-braces & side stairways.
      - Suspended overhead holographic departure signage frames (`orb4_ui_screen`, `orb4_signage_plate`),
        side wall kiosks & benches (all clear of the 8.4m central promenade aisle!).
      - Sculpted exterior aerospace carapace with hull ribs, environmental ducts & dorsal antenna masts.
    """
    hx, hy, hz = 24.0, 12.0, 14.0
    floor_h = 0.32

    # 1. Flush Walkable Concourse Floor Slab & Illuminated Promenade Guidance Channels (Z=0..0.32m)
    b.box((0.0, 0.0, floor_h * 0.5), (48.0, 24.0, floor_h), "orb4_slate_deck", bucket="mega")
    b.collider.box((0.0, 0.0, floor_h * 0.5), (48.0, 24.0, floor_h))
    # Central terrazzo promenade inlay + titanium border rails + glowing cyan/warm floor guidance strips
    b.box((0.0, 0.0, floor_h + 0.015), (47.6, 7.6, 0.03), "orb4_ceramic_warm", bucket="raw")
    for sy in (-3.95, +3.95):
        b.box((0.0, sy, floor_h + 0.02), (47.6, 0.32, 0.04), "orb4_titanium_silver", bucket="raw")
        b.box((0.0, sy * 1.07, floor_h + 0.02), (46.8, 0.14, 0.04), "orb4_emi_cyan", bucket="raw")
    for sx_tile in range(-21, 22, 6):
        b.box((float(sx_tile), 0.0, floor_h + 0.025), (0.28, 7.2, 0.02), "orb4_titanium_silver", bucket="raw")

    # 2. Outer Pressurized Side Walls (Y=±11.3..±12.0m) + Exterior Aerospace Armor Shell & Interior Alcoves
    for sy in (-1.0, +1.0):
        # Structural lower & upper outer hull shell walls
        b.box((0.0, sy * 11.65, 5.6), (48.0, 0.72, 10.6), "orb4_pearl_hull", bucket="mega")
        b.box((0.0, sy * 11.20, 5.4), (47.2, 0.24, 9.8), "orb4_ceramic_warm", bucket="shell")
        # Collider for outer sidewall
        b.collider.box((0.0, sy * 11.55, 6.2), (48.0, 0.90, 12.2))

        # Exterior armored hull cladding ribs, Whipple panels & environmental HVAC ducts
        b.box((0.0, sy * 12.02, 2.2), (46.8, 0.36, 2.6), "orb4_slate_armor", bucket="shell")
        b.box((0.0, sy * 12.02, 8.6), (46.8, 0.36, 2.2), "orb4_slate_armor", bucket="shell")
        b.box((0.0, sy * 12.08, 5.4), (46.0, 0.26, 0.85), "orb4_accent_blue", bucket="frame")
        # Exterior recessed multi-deck obsidian viewport strips (opaque!)
        for vz in (3.1, 7.4):
            b.box((0.0, sy * 12.06, vz), (44.0, 0.14, 1.35), "orb4_obsidian_shutter", bucket="raw")
            b.box((0.0, sy * 12.10, vz), (43.2, 0.06, 0.42), "orb4_emi_warm", bucket="raw")
        # Exterior pressurized utility pipes & louvers
        b.tube((-23.0, sy * 12.18, 9.8), (+23.0, sy * 12.18, 9.8), 0.22, "orb4_gold_foil", segs=10)
        for lx in (-18.0, -6.0, +6.0, +18.0):
            b.louver_bank((lx, sy * 12.08, 1.25), 3.6, 1.35, 0.38, n_blades=5, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi))

    # 3. Two-Tier Mezzanine Balconies (Y=±6.4..±11.3m, Z=5.15m) + Balustrades + Knee Braces + Side Stairs
    mez_z = 5.15
    for sy in (-1.0, +1.0):
        # Cantilevered mezzanine deck slab (leaves Y ∈ [-6.2, +6.2] completely open above ground!)
        b.box((0.0, sy * 8.85, mez_z), (44.0, 4.9, 0.48), "orb4_slate_deck", bucket="mega")
        b.box((0.0, sy * 6.32, mez_z), (44.0, 0.38, 0.62), "orb4_titanium_silver", bucket="shell")
        # Warm architectural soffit cove-light running under the mezzanine overhang
        b.box((0.0, sy * 6.65, mez_z - 0.28), (43.2, 0.26, 0.12), "orb4_emi_warm", bucket="raw")
        b.box((0.0, sy * 6.26, mez_z + 0.04), (43.4, 0.10, 0.14), "orb4_emi_cyan", bucket="raw")
        # Mezzanine collider slab + safety railing
        b.collider.box((0.0, sy * 8.85, mez_z), (44.0, 4.9, 0.48))
        b.collider.box((0.0, sy * 6.35, mez_z + 0.72), (44.0, 0.24, 1.15))

        # Sculpted Mezzanine Balustrade (brushed titanium top rail + opaque obsidian modesty panels + stanchions)
        b.tube((-21.8, sy * 6.35, mez_z + 1.28), (+21.8, sy * 6.35, mez_z + 1.28), 0.085, "orb4_titanium_silver", segs=8)
        b.box((0.0, sy * 6.35, mez_z + 0.78), (43.2, 0.10, 0.78), "orb4_obsidian_shutter", bucket="raw")
        for px in range(-21, 22, 3):
            b.box((float(px), sy * 6.35, mez_z + 0.78), (0.16, 0.22, 1.08), "orb4_gunmetal_dark", bucket="detail")

        # Ground-floor tucked architectural retail kiosks, seating benches & glowing storefront frames (|Y| >= 7.6m!)
        for kx in (-16.2, -5.4, +5.4, +16.2):
            # Illuminated storefront/info alcove recessed against outer wall (|Y|=10.6m)
            b.chamfer_box((kx, sy * 10.65, 2.55), (4.8, 0.95, 3.8), cut=0.25, mat="orb4_gunmetal_dark", bucket="frame")
            b.atlas_quad((kx, sy * 10.12, 2.75), 3.2, 1.9, atlas="ui", region="flight_departures" if kx < 0 else "nav_starchart", facing="-Y" if sy > 0 else "+Y")
            b.box((kx, sy * 10.15, 4.32), (4.2, 0.16, 0.18), "orb4_emi_warm", bucket="raw")
            # Sculpted curved-profile lounge bench tucked cleanly along outer pier (|Y|=8.0m, far clear of ±4.2m aisle!)
            b.chamfer_box((kx, sy * 8.15, 0.62), (3.2, 0.95, 0.56), cut=0.14, mat="orb4_ceramic_warm", bucket="frame")
            b.box((kx, sy * 8.15, 0.42), (2.8, 0.68, 0.22), "orb4_titanium_silver", bucket="detail")
            # Upper mezzanine terminal kiosks (Z=5.4..8.4m)
            b.chamfer_box((kx, sy * 10.55, 7.2), (3.8, 0.85, 2.8), cut=0.22, mat="orb4_slate_armor", bucket="frame")
            b.atlas_quad((kx, sy * 10.08, 7.3), 2.6, 1.45, atlas="ui", region="subspace_comms" if kx > 0 else "weather_atmo", facing="-Y" if sy > 0 else "+Y")

        # Side Structural Stair Ramp connecting ground floor to mezzanine tucked cleanly at |Y|=8.4..10.8m, X=±10.8m
        for sx_st in (-1.0, +1.0):
            x_base = sx_st * 11.2
            n_steps = 12
            for si in range(n_steps):
                tf = (si + 0.5) / n_steps
                step_x = x_base - sx_st * (tf * 5.6)
                step_z = floor_h + tf * (mez_z - floor_h)
                b.box((step_x, sy * 9.5, step_z - 0.14), (0.56, 2.1, 0.26), "orb4_titanium_silver", bucket="detail")

    # 4. 7 Sweeping Monumental Vaulted Structural Arch Ribs + Recessed Panoramic Skylight Roof (Z=10..14m)
    rib_xs = [-21.6, -14.4, -7.2, 0.0, +7.2, +14.4, +21.6]
    # Build smooth arch curve from Y=-11.6, Z=0.3 -> Y=-11.2, Z=9.8 -> Y=-5.8, Z=12.8 -> Y=0, Z=13.5 -> mirrored!
    def _arch_curve(x_pos: float, inset: float = 0.0) -> list[tuple[float, float, float]]:
        pts = [
            (x_pos, -11.5 + inset, 0.35),
            (x_pos, -11.4 + inset, 5.15),
            (x_pos, -11.0 + inset, 9.6 - inset * 0.2),
            (x_pos, -8.2 + inset * 0.7, 11.9 - inset * 0.5),
            (x_pos, -4.2 + inset * 0.3, 13.15 - inset * 0.8),
            (x_pos,  0.0,               13.55 - inset * 0.9),
            (x_pos, +4.2 - inset * 0.3, 13.15 - inset * 0.8),
            (x_pos, +8.2 - inset * 0.7, 11.9 - inset * 0.5),
            (x_pos, +11.0 - inset, 9.6 - inset * 0.2),
            (x_pos, +11.4 - inset, 5.15),
            (x_pos, +11.5 - inset, 0.35),
        ]
        return pts

    for rx in rib_xs:
        b.sweep_arch_rib(_arch_curve(rx, 0.0), width=1.18, depth=0.95, mat="orb4_pearl_hull", bucket="smooth", axis_ref=(1.0, 0.0, 0.0))
        b.sweep_arch_rib(_arch_curve(rx, 0.42), width=0.58, depth=0.42, mat="orb4_titanium_silver", bucket="smooth", axis_ref=(1.0, 0.0, 0.0))
        # Structural diagonal knee-braces supporting the mezzanine from each arch rib!
        for sy in (-1.0, +1.0):
            b.beam((rx, sy * 11.1, 2.2), (rx, sy * 6.5, mez_z - 0.25), 0.42, 0.46, "orb4_titanium_silver", bucket="frame")
            b.box((rx, sy * 10.9, 5.2), (1.35, 0.55, 0.55), "orb4_gunmetal_dark", bucket="detail")
            # Warm vertical architectural cove sconce on arch pier
            b.box((rx, sy * 10.85, 3.0), (0.24, 0.16, 3.4), "orb4_emi_warm", bucket="raw")
            b.box((rx, sy * 10.85, 8.2), (0.24, 0.16, 2.8), "orb4_emi_warm", bucket="raw")

    # Vaulted Roof Carapace + Recessed Panoramic Dark-Obsidian Skylight Coffers (100% Opaque!)
    for sy in (-1.0, +1.0):
        # Solid armored roof shoulder plates (Y=±5.4..±11.8m)
        b.box((0.0, sy * 8.6, 11.95), (48.0, 6.6, 0.75), "orb4_pearl_hull", bucket="mega", rot=(sy * math.radians(-24.0), 0.0, 0.0))
        b.box((0.0, sy * 5.65, 13.05), (48.0, 0.85, 0.65), "orb4_titanium_silver", bucket="shell")
        # Warm roof cove-light channels framing the panoramic skylight!
        b.box((0.0, sy * 5.15, 12.88), (46.8, 0.28, 0.18), "orb4_emi_warm", bucket="raw")
    # Recessed Central Panoramic Skylight Vault (Y=-5.2..+5.2m, Z=13.45m, 100% Opaque Obsidian + Titanium Purlins!)
    b.box((0.0, 0.0, 13.52), (47.4, 10.4, 0.34), "orb4_obsidian_shutter", bucket="raw")
    for sy_p in (-3.4, -1.7, 0.0, +1.7, +3.4):
        b.box((0.0, sy_p, 13.56), (47.6, 0.36, 0.52), "orb4_titanium_silver", bucket="frame")
    # Roof vault collider slab (keeps Z < 12.6m completely open!)
    b.collider.box((0.0, 0.0, 13.35), (48.0, 23.6, 1.10))

    # Exterior Twin Swept Blade-Pylon Dorsal Sensor Fins flanking the vaulted dark-obsidian skylight spine!
    for sy_f in (-5.65, +5.65):
        blade_pts = [(-22.5, 13.0), (+22.5, 13.0), (+19.5, 14.35), (-19.5, 14.35)]
        b.extrude_poly(blade_pts, 0.42, axis="Y", center=(0.0, sy_f, 0.0), mat="orb4_gunmetal_dark", bucket="frame")
    for ax in (-18.0, -6.0, +6.0, +18.0):
        b.chamfer_box((ax, 0.0, 13.82), (3.8, 1.15, 0.42), cut=0.22, mat="orb4_gunmetal_dark", bucket="frame")
        b.sphere((ax, 0.0, 14.08), 0.14, "orb4_emi_cyan", u_segs=8, v_segs=6, bucket="raw")

    # 5. Suspended Overhead Holographic Signage Frames (Z=8.2..11.2m — well above 6.6m walk clearance!)
    for sx_h in (-10.8, 0.0, +10.8):
        # Twin vertical titanium suspension rods from skylight purlins
        for sy in (-2.8, +2.8):
            b.tube((sx_h, sy, 13.3), (sx_h, sy, 10.6), 0.10, "orb4_titanium_silver", segs=8)
        # Sculpted double-sided holographic transit signage frame
        b.chamfer_box((sx_h, 0.0, 9.6), (0.68, 7.6, 2.35), cut=0.28, mat="orb4_gunmetal_dark", bucket="frame")
        b.box((sx_h, 0.0, 10.82), (0.48, 7.8, 0.16), "orb4_emi_cyan", bucket="raw")
        b.box((sx_h, 0.0, 8.38), (0.48, 7.8, 0.16), "orb4_emi_cyan", bucket="raw")
        reg = "sector_07_transit" if sx_h == 0.0 else "hangar_bay_01"
        b.atlas_quad((sx_h - 0.36, 0.0, 9.6), 6.2, 1.75, atlas="signage", region=reg, facing="-X")
        b.atlas_quad((sx_h + 0.36, 0.0, 9.6), 6.2, 1.75, atlas="signage", region=reg, facing="+X")

    # 6. Monumental Sweeping Star Citizen Vaulted Arch End Portals (X=-24m & X=+24m)
    # Replaces flat boxy corners with dramatic arched chamfered wing-walls, cantilevered titanium entrance
    # brow visor, recessed dark-obsidian panoramic clerestory lunette window & 8.4m x 6.6m open portal!
    for sx in (-1.0, +1.0):
        ex = sx * 23.35
        # Sculpted tapered wing-wall portal jambs conforming to the vaulted arch silhouette (NO square corners!)
        for sy in (-1.0, +1.0):
            jamb_pts = [
                (sy * 4.45, 0.32),
                (sy * 12.0, 0.32),
                (sy * 12.0, 9.4),
                (sy * 8.6, 12.0),
                (sy * 4.45, 13.05),
                (sy * 4.45, 6.8),
            ]
            b.extrude_poly(jamb_pts, 1.35, axis="X", center=(ex, 0.0, 0.0), mat="orb4_pearl_hull", bucket="mega")
            # Stepped dark slate outer architectural buttress fin framing the portal flanks
            wing_pts = [(sy * 10.6, 0.32), (sy * 12.35, 0.32), (sy * 12.15, 9.6), (sy * 9.2, 11.9), (sy * 9.0, 9.2)]
            b.extrude_poly(wing_pts, 1.95, axis="X", center=(ex + sx * 0.35, 0.0, 0.0), mat="orb4_slate_armor", bucket="shell")
            # Brushed titanium inner portal trim & glowing cyan entry welcome light column
            b.box((ex + sx * 0.12, sy * 4.55, 3.6), (1.55, 0.42, 6.6), "orb4_titanium_silver", bucket="frame")
            b.box((ex + sx * 0.16, sy * 4.46, 3.6), (1.58, 0.14, 5.8), "orb4_emi_cyan", bucket="raw")
            # Walkable collider keeping |Y| < 4.45m 100% OPEN!
            b.collider.box((ex, sy * 8.25, 6.2), (1.45, 7.5, 11.8))

        # Cantilevered Star Citizen Titanium Entrance Brow Canopy projecting over the 8.4m entry portal (Z=6.85..7.55m)
        b.chamfer_box((ex + sx * 0.95, 0.0, 7.12), (2.4, 11.2, 0.72), cut=0.28, mat="orb4_titanium_silver", bucket="shell")
        b.box((ex + sx * 1.98, 0.0, 7.12), (0.16, 10.4, 0.16), "orb4_emi_cyan", bucket="raw")
        b.hazard_chevron_bar((ex + sx * 0.78, 0.0, 6.72), 8.6, 0.14, 0.28, n_stripes=10, axis="Y")

        # Recessed Panoramic Dark-Obsidian Vaulted Clerestory Lunette Window (Z=7.5..12.8m) with Titanium Mullions!
        lunette_pts = [(-4.5, 7.4), (+4.5, 7.4), (+4.5, 12.85), (0.0, 13.45), (-4.5, 12.85)]
        b.extrude_poly(lunette_pts, 0.45, axis="X", center=(ex - sx * 0.18, 0.0, 0.0), mat="orb4_obsidian_shutter", bucket="raw")
        # Warm golden interior gallery glow peeking softly behind lunette mullions
        b.box((ex - sx * 0.02, 0.0, 9.2), (0.14, 7.6, 1.35), "orb4_emi_warm", bucket="raw")
        for my in (-3.0, -1.5, 0.0, +1.5, +3.0):
            b.box((ex + sx * 0.18, my, 10.2), (0.36, 0.24, 5.4), "orb4_titanium_silver", bucket="frame")
        b.box((ex + sx * 0.22, 0.0, 10.3), (0.38, 9.2, 0.34), "orb4_slate_armor", bucket="frame")
        # Bold curved exterior portal crown arch rib wrapping over the lunette
        b.sweep_arch_rib(_arch_curve(ex + sx * 0.38, 0.0), width=1.15, depth=0.95, mat="orb4_titanium_silver", bucket="smooth", axis_ref=(1.0, 0.0, 0.0))
        # Crisp illuminated transit signage mounted cleanly on the cantilevered brow fascia!
        b.chamfer_box((ex + sx * 1.05, 0.0, 8.35), (0.45, 6.2, 1.85), cut=0.14, mat="orb4_gunmetal_dark", bucket="frame")
        b.atlas_quad((ex + sx * 1.30, 0.0, 8.35), 5.6, 1.52, atlas="signage", region="sector_07_transit", facing="+X" if sx > 0 else "-X")
        b.collider.box((ex, 0.0, 10.2), (1.45, 9.4, 6.8))

    # 7. Star Citizen AAA Tier-3 Architectural Richness (Clean ~88–94k Tri Budget, Zero Clutter!)
    # (a) Coffered Vaulted Skylight Cross-Purlin Truss Grid (every 3m along X)
    for px in range(-21, 22, 3):
        b.box((float(px), 0.0, 13.42), (0.28, 10.6, 0.36), "orb4_titanium_silver", bucket="frame")
        for sy_l in (-3.6, 0.0, +3.6):
            b.box((float(px), sy_l, 13.24), (0.36, 1.4, 0.16), "orb4_gunmetal_dark", bucket="detail")
    # (b) Ground-Floor & Mezzanine Wall Greeble Bays (6 bold bays per side -> super clean & hits ~90k tris!)
    bay_xs = [-18.0, -10.8, -3.6, +3.6, +10.8, +18.0]
    for sy in (-1.0, +1.0):
        for rx_s in range(-21, 22, 3):
            b.box((float(rx_s), sy * 8.8, mez_z - 0.34), (0.28, 4.7, 0.24), "orb4_titanium_silver", bucket="detail")
        for bi, bx in enumerate(bay_xs):
            b.greeble_panel_bay((bx, sy * 11.12, 2.5), 3.6, 3.6, 0.38, rot=(0.0, 0.0, math.pi if sy < 0 else 0.0), n_pipes=3, add_screen=(bi % 2 == 0))
            b.greeble_panel_bay((bx, sy * 11.12, 7.6), 3.6, 3.2, 0.38, rot=(0.0, 0.0, math.pi if sy < 0 else 0.0), n_pipes=3, add_screen=(bi % 3 == 1))
            if bi % 2 == 0:
                b.console_bank((bx, sy * 7.8, floor_h), width=2.2, rot_z=(0.0 if sy > 0 else math.pi), ui_region="flight_departures" if bi % 4 == 0 else "nav_starchart")
                b.console_bank((bx, sy * 9.8, mez_z + 0.24), width=2.2, rot_z=(0.0 if sy > 0 else math.pi), ui_region="subspace_comms")
        # Side stairway continuous tubular handrails & step stringers
        for sx_st in (-1.0, +1.0):
            x_base = sx_st * 11.2
            x_top = x_base - sx_st * 5.6
            for dy_h in (-1.02, +1.02):
                b.tube((x_base, sy * 9.5 + dy_h, floor_h + 1.05), (x_top, sy * 9.5 + dy_h, mez_z + 1.05), 0.06, "orb4_titanium_silver", segs=8)
                b.beam((x_base, sy * 9.5 + dy_h, floor_h + 0.15), (x_top, sy * 9.5 + dy_h, mez_z - 0.15), 0.14, 0.32, "orb4_gunmetal_dark", bucket="detail")
        # Exterior Aerospace Hull Carapace: Bold Sweeping Ribs, Life-Support Ducts & Pipe Runs!
        b.pipe_bundle_run((-22.8, sy * 12.20, 9.8), (+22.8, sy * 12.20, 9.8), count=3, pipe_r=0.14, spacing=0.36, n_clamps=10)
        b.pipe_bundle_run((-22.8, sy * 12.20, 1.0), (+22.8, sy * 12.20, 1.0), count=3, pipe_r=0.14, spacing=0.36, n_clamps=10)
        for ex_r in (-21.6, -14.4, -7.2, 0.0, +7.2, +14.4, +21.6):
            b.chamfer_box((ex_r, sy * 12.16, 5.2), (0.95, 0.72, 9.8), cut=0.16, mat="orb4_titanium_silver", bucket="shell")
            b.box((ex_r, sy * 12.50, 5.2), (0.36, 0.24, 7.6), "orb4_gunmetal_dark", bucket="detail")
        for gx in (-18.0, -3.6, +10.8):
            b.greeble_panel_bay((gx, sy * 12.15, 5.2), 4.2, 2.2, 0.42, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi), n_pipes=3, add_screen=False)
            b.louver_bank((gx, sy * 12.15, 8.5), 4.2, 1.4, 0.42, n_blades=5, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi))
        # Sweeping Exterior Roof Shoulder Ribs & Environmental Cooling Louvers (replaces blocky bumps!)
        for rx_p in (-18.0, -10.8, -3.6, +3.6, +10.8, +18.0):
            b.louver_bank((rx_p, sy * 8.4, 12.38), 4.4, 2.0, 0.36, n_blades=6, rot=(math.pi * 0.5 + sy * math.radians(-24.0), 0.0, 0.0))
    # End-portal exterior accent floodlights & recessed wing-wall service bays
    for sx in (-1.0, +1.0):
        ex = sx * 24.05
        for sy in (-1.0, +1.0):
            b.greeble_panel_bay((ex, sy * 7.8, 3.2), 4.2, 3.8, 0.42, rot=(0.0, 0.0, sx * math.pi * 0.5), n_pipes=3, add_screen=True)
            b.floodlight_pod((ex + sx * 0.45, sy * 5.2, 7.65), scale=0.85, rot=(math.radians(-18.0), 0.0, sx * math.pi * 0.5), emi_mat="orb4_emi_warm")


# ---------------------------------------------------------------------------
# MODULE 8: `orb4_capital_hangar_bay_64m` (64x48x24m, ~80–115k tris)
#           100% ENTERABLE WALKABLE HANGAR + `_c.glb` COLLIDER (clears wyvern_v7!)
# ---------------------------------------------------------------------------
def build_orb4_capital_hangar_bay_64m(b: OrbitalV4Builder) -> None:
    """64x48x24m Recessed multi-door orbital flight deck hangar bay clearing `wyvern_v7`.

    100% ENTERABLE WALKABLE HANGAR + `_c.glb`:
      - Length X = -32..+32m (64m), Width Y = -24..+24m (48m), Height Z = 0..24m.
      - Open interior flight deck envelope: X ∈ [-32,+32], Y ∈ [-16.8,+16.8], Z ∈ [0.38, 15.2]
        (33.6m wide x 64m deep x 14.8m clear height — clears wyvern_v7 ~22x18x8m with massive margin!).
      - Striped blast-deflector flight deck floor with central sci-fi octagonal tarmac pad
        (`orb4_pad_deck`, ZERO 'H'!), recessed hydraulic blast deflectors & amber/cyan runway
        chase-light strips.
      - 9 monumental ribbed hangar vault trusses + sculpted exterior armored hull shell + dorsal vents.
      - Full-length overhead gantry crane rails (Y=±19.2m, Z=18.8m) with high parked maintenance bridge.
      - Cantilevered recessed Flight Control Tower overlook window (Y=+19.4..+23.4m, Z=8.8..14.6m)
        with opaque glossy dark-obsidian angled windows, warm interior console glow & balcony catwalk.
      - 4 articulated sidewall fuel/power umbilical arms, cryo tanks, OLED telemetry displays &
        multi-door armored blast-door frames (retracted into side pockets) at both X=±32m!
    """
    floor_h = 0.36

    # 1. Striped Blast-Deflector Flight Deck Floor + Central Sci-Fi Pad + Runway Chase-Light Strips (Z=0..0.36m)
    b.box((0.0, 0.0, floor_h * 0.5), (64.0, 48.0, floor_h), "orb4_slate_deck", bucket="mega")
    b.collider.box((0.0, 0.0, floor_h * 0.5), (64.0, 48.0, floor_h))
    # Central sci-fi octagonal tarmac landing pad (30x30m, ZERO 'H'!)
    b.pad_deck_quad((0.0, 0.0, floor_h + 0.015), 29.0, rot_z=0.0)
    # Recessed yellow/black hazard deck perimeter border framing the landing zone
    for sy in (-15.2, +15.2):
        b.hazard_chevron_bar((0.0, sy, floor_h + 0.025), 54.0, 0.95, 0.05, n_stripes=28, axis="X")
    # Recessed Flush Amber & Cyan Runway Approach Chase-Light Strips (leading from X=-31 to +31m!)
    for sy in (-12.5, +12.5):
        b.box((0.0, sy, floor_h + 0.015), (60.0, 0.42, 0.03), "orb4_gunmetal_dark", bucket="raw")
        for cx in range(-28, 29, 4):
            em = "orb4_emi_cyan" if (abs(cx) % 8 == 0) else "orb4_emi_amber"
            b.box((float(cx), sy, floor_h + 0.03), (1.85, 0.24, 0.03), em, bucket="raw")
    # Centerline approach lead-in lights outside the central tarmac pad
    for cx in (-28.0, -24.0, -20.0, +20.0, +24.0, +28.0):
        b.box((cx, 0.0, floor_h + 0.03), (2.2, 0.36, 0.03), "orb4_emi_cyan", bucket="raw")

    # Serrated Hydraulic Blast-Deflector Shields recessed in trenches fore & aft of the pad (low-profile, flush-angled!)
    for sx in (-1.0, +1.0):
        bx = sx * 17.8
        b.box((bx, 0.0, floor_h + 0.03), (2.4, 15.6, 0.06), "orb4_dark_recess", bucket="raw")
        for dy in (-5.6, -2.8, 0.0, +2.8, +5.6):
            # Angled louvered blast-deflector plate (max Z=0.72m — sits cleanly behind exhaust zone, outside central clear box!)
            b.box((bx, dy, floor_h + 0.16), (1.65, 2.35, 0.18), "orb4_gunmetal_dark", bucket="detail", rot=(0.0, sx * math.radians(-14.0), 0.0))
            b.box((bx - sx * 0.72, dy, floor_h + 0.06), (0.18, 2.15, 0.06), "orb4_hazard_yellow", bucket="raw")

    # Grated deck drainage trenches along sidewalls (Y=±17.6m)
    for sy in (-17.6, +17.6):
        b.box((0.0, sy, floor_h + 0.02), (58.0, 1.65, 0.04), "orb4_grate_catwalk", bucket="raw")

    # 2. Monumental Outer Armored Sidewalls & Deep Mechanical Wall Bays (Y=±20.6..±24.0m)
    for sy in (-1.0, +1.0):
        # Thick structural outer shell wall + inner armored liner
        b.box((0.0, sy * 22.8, 11.4), (64.0, 2.4, 22.4), "orb4_slate_armor", bucket="mega")
        b.box((0.0, sy * 21.1, 10.6), (60.8, 1.1, 20.6), "orb4_pearl_hull", bucket="mega")
        b.collider.box((0.0, sy * 22.3, 11.8), (64.0, 3.4, 23.2))

        # Exterior Star Citizen beveled carapace armor panels, heat-vent louvers & livery stripes
        b.box((0.0, sy * 24.0, 4.4), (61.0, 0.45, 5.2), "orb4_pearl_hull", bucket="shell")
        b.box((0.0, sy * 24.0, 16.5), (61.0, 0.45, 5.2), "orb4_pearl_hull", bucket="shell")
        b.box((0.0, sy * 24.05, 10.6), (60.0, 0.35, 1.6), "orb4_accent_orange" if sy < 0 else "orb4_accent_blue", bucket="frame")
        for ex in (-22.0, -7.5, +7.5, +22.0):
            b.louver_bank((ex, sy * 24.02, 10.6), 7.8, 3.4, 0.55, n_blades=8, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi))

        # Interior Hangar Wall Recessed Equipment Alcoves, Louvers, Illuminated Bay Numbers & Floodlight Racks
        for bx in (-21.0, -7.0, +7.0, +21.0):
            b.louver_bank((bx, sy * 20.55, 5.4), 5.6, 3.6, 0.55, n_blades=7, rot=(0.0, 0.0, math.pi if sy < 0 else 0.0))
            b.atlas_quad((bx, sy * 20.42, 14.2), 4.6, 1.45, atlas="signage", region="hangar_bay_01", facing="-Y" if sy > 0 else "+Y")
            b.floodlight_pod((bx, sy * 20.1, 16.6), scale=1.25, rot=(math.radians(-32.0), 0.0, math.pi if sy > 0 else 0.0), emi_mat="orb4_emi_warm")
            # Interior telemetry screens & safety bollards tucked at |Y|=19.6m (well clear of ±16.8m!)
            b.box((bx + 2.8, sy * 20.2, 2.2), (2.2, 0.45, 1.65), "orb4_gunmetal_dark", bucket="detail")
            b.atlas_quad((bx + 2.8, sy * 19.95, 2.2), 1.85, 1.25, atlas="ui", region="flight_hud" if bx < 0 else "hull_diag", facing="-Y" if sy > 0 else "+Y")

    # 3. 9 Monumental Ribbed Hangar Structural Arch Trusses & Vaulted Armored Roof (Z=19.8..24.0m)
    rib_xs = [-28.0, -21.0, -14.0, -7.0, 0.0, +7.0, +14.0, +21.0, +28.0]
    for rx in rib_xs:
        pts_arch = [
            (rx, -20.8, 0.36),
            (rx, -20.6, 17.8),
            (rx, -16.8, 21.6),
            (rx, -8.5,  22.8),
            (rx,  0.0,  23.1),
            (rx, +8.5,  22.8),
            (rx, +16.8, 21.6),
            (rx, +20.6, 17.8),
            (rx, +20.8, 0.36),
        ]
        b.sweep_arch_rib(pts_arch, width=1.45, depth=1.35, mat="orb4_titanium_silver", bucket="smooth", axis_ref=(1.0, 0.0, 0.0))
        # Interior ceiling floodlight bars tucked between ribs at Z=21.8m
        b.box((rx, 0.0, 22.15), (0.48, 22.0, 0.24), "orb4_emi_warm", bucket="raw")
        # Exterior armored roof buttress rib crest rising to Z=24.0m
        b.chamfer_box((rx, 0.0, 23.55), (1.75, 34.0, 0.90), cut=0.25, mat="orb4_pearl_hull", bucket="shell")

    # Armored Vaulted Roof Shell (Z=22.4..23.8m) + Recessed Overhead Skylight/Ventilation Coffers
    b.box((0.0, 0.0, 23.15), (64.0, 38.0, 1.25), "orb4_slate_armor", bucket="mega")
    for sy in (-1.0, +1.0):
        b.box((0.0, sy * 20.6, 21.2), (64.0, 6.2, 1.35), "orb4_slate_armor", bucket="mega", rot=(sy * math.radians(-36.0), 0.0, 0.0))
    # Roof collider (keeps Z < 20.5m completely open for flight deck + overhead crane!)
    b.collider.box((0.0, 0.0, 22.5), (64.0, 47.0, 2.8))

    # Exterior Dorsal Hangar Sensor Spine, Ventilation Stacks & Red Aviation Corner Beacons
    for sx in (-26.0, +26.0):
        for sy in (-17.5, +17.5):
            b.cylinder((sx, sy, 23.2), 0.55, 1.4, "orb4_gunmetal_dark", segs=12, bucket="smooth")
            b.sphere((sx, sy, 23.95), 0.28, "orb4_emi_red", u_segs=10, v_segs=8, bucket="raw")

    # 4. Overhead Gantry Crane Rails (Y=±19.2m, Z=18.2m) & Parked Traveling Service Crane Bridge (X=+11.0m, Z=19.2m)
    for sy in (-1.0, +1.0):
        b.box((0.0, sy * 19.3, 18.2), (60.0, 1.35, 1.25), "orb4_hazard_yellow", bucket="shell")
        b.box((0.0, sy * 19.3, 18.92), (60.0, 0.52, 0.32), "orb4_titanium_silver", bucket="frame")
        b.box((0.0, sy * 18.6, 18.2), (59.2, 0.14, 0.24), "orb4_emi_amber", bucket="raw")
    # Traveling Overhead Maintenance Crane Bridge parked cleanly at X=+11.0m, Z=19.2..21.2m (clears Z<=17.5m!)
    cx_crane = +11.0
    b.truss_span((cx_crane, -19.2, 20.0), (cx_crane, +19.2, 20.0), 2.4, 1.85, n_bays=12, chord_r=0.18, mat="orb4_hazard_yellow", chord_mat="orb4_gunmetal_dark")
    b.chamfer_box((cx_crane, -4.5, 19.6), (3.8, 4.4, 1.65), cut=0.28, mat="orb4_slate_armor", bucket="frame")
    b.cylinder((cx_crane, -4.5, 19.4), 0.72, 2.2, "orb4_gunmetal_dark", segs=16, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    # Retracted high hoist block at Z=17.8m (zero collision with wyvern_v7!)
    b.chamfer_box((cx_crane, -4.5, 17.8), (1.35, 1.65, 0.95), cut=0.18, mat="orb4_hazard_yellow", bucket="detail")
    for dy in (-0.55, +0.55):
        b.tube((cx_crane, -4.5 + dy, 19.2), (cx_crane, -4.5 + dy, 18.1), 0.08, "orb4_titanium_silver", segs=6)

    # 5. Recessed Flight Control Tower Overlook Window (Starboard Wall Y=+19.0..+21.4m, Z=8.8..14.6m)
    b.chamfer_box((0.0, 20.0, 11.6), (22.0, 3.2, 5.8), cut=0.65, mat="orb4_slate_armor", bucket="mega")
    b.collider.box((0.0, 20.0, 11.6), (22.0, 3.2, 5.8))
    # Angled recessed opaque glossy dark-obsidian panoramic overlook windows + warm backlit interior console glow
    b.box((0.0, 18.42, 11.8), (18.6, 0.24, 3.2), "orb4_obsidian_shutter", bucket="raw", rot=(math.radians(-14.0), 0.0, 0.0))
    b.box((0.0, 18.58, 11.3), (17.8, 0.14, 0.85), "orb4_emi_warm", bucket="raw")
    for mx in (-7.5, -4.5, -1.5, +1.5, +4.5, +7.5):
        b.box((mx, 18.36, 11.8), (0.32, 0.42, 3.4), "orb4_titanium_silver", bucket="frame", rot=(math.radians(-14.0), 0.0, 0.0))
    # Overlook deck catwalk balcony & railing along Z=8.7m
    b.box((0.0, 18.0, 8.75), (21.6, 1.25, 0.26), "orb4_grate_catwalk", bucket="frame")
    b.tube((-10.6, 17.45, 9.85), (+10.6, 17.45, 9.85), 0.08, "orb4_hazard_yellow", segs=6)
    b.box((0.0, 18.35, 14.35), (19.4, 0.22, 0.22), "orb4_emi_cyan", bucket="raw")

    # 6. 4 Articulated Sidewall Fuel / Cryo Umbilical Arms & Gold MLI Cryo Storage Banks (|Y|=18.4..20.4m)
    for sy in (-1.0, +1.0):
        for ux in (-14.0, +14.0):
            # Vertical cryo storage drum pair wrapped in crinkled gold MLI foil
            b.cylinder((ux - 1.2, sy * 19.5, 3.2), 0.95, 5.4, "orb4_gold_foil", segs=16, bucket="smooth")
            b.cylinder((ux + 1.2, sy * 19.5, 3.2), 0.95, 5.4, "orb4_gold_foil", segs=16, bucket="smooth")
            b.bolted_flange((ux - 1.2, sy * 19.5, 4.6), 0.98, n_bolts=8)
            b.bolted_flange((ux + 1.2, sy * 19.5, 4.6), 0.98, n_bolts=8)
            # Articulated hinged fuel umbilical boom parked neatly against wall (clear of ±16.8m!)
            b.chamfer_box((ux, sy * 19.1, 6.2), (1.8, 1.6, 1.8), cut=0.22, mat="orb4_accent_orange", bucket="frame")
            b.hydraulic_piston((ux, sy * 19.2, 4.8), (ux, sy * 18.1, 7.6), r_cyl=0.24, mat_cyl="orb4_hazard_yellow", mat_rod="orb4_titanium_silver")
            b.sweep_polyline(
                [(ux, sy * 19.0, 6.4), (ux, sy * 17.8, 7.8), (ux + 1.8, sy * 17.6, 5.8), (ux + 1.8, sy * 18.2, 2.8)],
                radius=0.18, ring_segs=8, mat="orb4_dark_recess", bucket="smooth",
            )
            b.hazard_chevron_bar((ux, sy * 18.35, 0.72), 4.2, 0.25, 0.65, n_stripes=6, axis="X")

    # 7. Multi-Door Armored Blast-Door Frames with Dramatic Star Citizen Trapezoidal Carrier Bunker Facade!
    # Leaves 34.0m wide (Y ∈ [-17.0, +17.0]) x 15.2m tall (Z ∈ [0.36, 15.56]) 100% UNOBSTRUCTED for wyvern_v7!
    for sx in (-1.0, +1.0):
        px = sx * 30.8
        # Heavy Left & Right Sloped Trapezoidal Blast-Door Jamb Buttresses (chamfered upper shoulder!)
        for sy in (-1.0, +1.0):
            jamb_pts = [
                (sy * 17.2, 0.36),
                (sy * 24.0, 0.36),
                (sy * 24.0, 17.8),
                (sy * 18.8, 23.4),
                (sy * 17.2, 23.4),
            ]
            b.extrude_poly(jamb_pts, 2.4, axis="X", center=(px, 0.0, 0.0), mat="orb4_pearl_hull", bucket="mega")
            b.collider.box((px, sy * 20.6, 11.4), (2.6, 6.8, 22.0))
            # Retracted thick chamfered blast-door leaf edge peeking out of side pocket at |Y|=17.1..18.4m
            b.chamfer_box((px, sy * 17.75, 8.0), (1.35, 1.45, 15.1), cut=0.25, mat="orb4_gunmetal_dark", bucket="shell")
            b.hazard_chevron_bar((px + sx * 0.72, sy * 17.25, 7.8), 13.8, 0.18, 0.65, n_stripes=14, axis="Z")
            # Heavy hydraulic blast-door locking rams mounted on portal shoulders
            b.hydraulic_piston((px, sy * 22.2, 14.2), (px, sy * 18.2, 14.2), r_cyl=0.44, mat_cyl="orb4_hazard_yellow", mat_rod="orb4_titanium_silver")
            # Glowing portal clearance beacons + angled approach guidance light fins
            for bz in (3.0, 8.0, 13.0):
                b.box((px + sx * 1.25, sy * 17.3, bz), (0.18, 0.28, 1.45), "orb4_emi_cyan", bucket="raw")
            # Sleek Swept Twin Blade-Pylon Dorsal ATC/Sensor Crown Fins flanking each hangar portal shoulder (Z=21.2..24.6m)
            fin_p = [(px - sx * 7.5, 22.8), (px + sx * 1.4, 22.8), (px - sx * 0.2, 24.55), (px - sx * 6.2, 24.55)]
            b.extrude_poly(fin_p, 0.68, axis="Y", center=(0.0, sy * 16.4, 0.0), mat="orb4_gunmetal_dark", bucket="shell")
            b.box((px + sx * 0.4, sy * 16.4, 23.85), (1.8, 0.78, 0.18), "orb4_emi_cyan", bucket="raw")
            b.sphere((px - sx * 0.2, sy * 16.4, 24.64), 0.24, "orb4_emi_red", u_segs=8, v_segs=6, bucket="raw")

        # Stepped Cantilevered Armored Hangar Blast-Shield Brow Overhang (Z=15.6..23.4m — clears Z<=15.4m!)
        b.chamfer_box((px, 0.0, 19.5), (2.5, 35.8, 7.8), cut=0.85, mat="orb4_slate_armor", bucket="mega")
        b.chamfer_box((px + sx * 1.15, 0.0, 16.35), (1.9, 36.2, 1.35), cut=0.32, mat="orb4_titanium_silver", bucket="shell")
        b.box((px + sx * 2.05, 0.0, 16.35), (0.14, 34.4, 0.22), "orb4_emi_cyan", bucket="raw")
        b.collider.box((px, 0.0, 19.7), (2.6, 36.2, 8.2))
        b.hazard_chevron_bar((px + sx * 1.28, 0.0, 15.85), 32.0, 0.16, 0.55, n_stripes=20, axis="Y")
        # Recessed armored bay signage bezel + crisp illuminated "HANGAR BAY 01" sign!
        b.chamfer_box((px + sx * 1.22, 0.0, 19.4), (0.45, 11.4, 3.35), cut=0.22, mat="orb4_gunmetal_dark", bucket="frame")
        b.atlas_quad((px + sx * 1.48, 0.0, 19.4), 10.6, 2.85, atlas="signage", region="hangar_bay_01", facing="+X" if sx > 0 else "-X")
        for by in (-14.0, -8.5, +8.5, +14.0):
            b.box((px + sx * 1.32, by, 19.4), (0.28, 2.6, 2.4), "orb4_obsidian_shutter", bucket="raw")
            b.sphere((px + sx * 1.32, by, 22.3), 0.30, "orb4_emi_amber", u_segs=8, v_segs=6, bucket="raw")

    # 8. Star Citizen AAA Tier-3 Capital Hangar Engineering (Dialed Cleanly to ~100–108k Tris inside 80–115k!)
    # (a) Overhead Ceiling Catwalk Truss Grid & Longitudinal Ventilation Ducts (Z=20.8..22.4m)
    for sy_d in (-10.5, 0.0, +10.5):
        b.truss_span((-29.5, sy_d, 21.65), (+29.5, sy_d, 21.65), 1.6, 1.1, n_bays=14, chord_r=0.14, mat="orb4_gunmetal_dark", chord_mat="orb4_titanium_silver")
    b.box((0.0, -16.8, 17.6), (58.0, 1.4, 0.24), "orb4_grate_catwalk", bucket="frame")
    b.tube((-28.5, -16.2, 18.75), (+28.5, -16.2, 18.75), 0.075, "orb4_hazard_yellow", segs=6)

    # (b) Deeply Detailed Interior Hangar Sidewall Mechanical Bays, Pipe Manifolds, Safety Bollards & Service Consoles (|Y| >= 18.8m!)
    wall_bays_x = [-24.5, -14.0, -3.5, +7.0, +17.5, +24.5]
    for sy in (-1.0, +1.0):
        b.pipe_bundle_run((-29.0, sy * 20.4, 8.2), (+29.0, sy * 20.4, 8.2), count=3, pipe_r=0.18, spacing=0.50, n_clamps=10)
        b.pipe_bundle_run((-29.0, sy * 20.4, 15.6), (+29.0, sy * 20.4, 15.6), count=3, pipe_r=0.16, spacing=0.45, n_clamps=10)
        for bi, bx in enumerate(wall_bays_x):
            b.greeble_panel_bay((bx, sy * 20.48, 3.2), 4.8, 4.4, 0.58, rot=(0.0, 0.0, math.pi if sy < 0 else 0.0), n_pipes=3, add_screen=(bi % 2 == 0))
            if not (sy > 0 and abs(bx) < 11.5):
                b.greeble_panel_bay((bx, sy * 20.48, 11.4), 4.8, 4.2, 0.58, rot=(0.0, 0.0, math.pi if sy < 0 else 0.0), n_pipes=3, add_screen=False)
            for dx_b in (-1.6, +1.6):
                b.cylinder((bx + dx_b, sy * 18.65, floor_h + 0.55), 0.18, 1.10, "orb4_hazard_yellow", segs=10, bucket="smooth")
            if bi in (1, 2, 4):
                b.console_bank((bx, sy * 19.2, floor_h), width=2.8, rot_z=(0.0 if sy > 0 else math.pi), ui_region="flight_hud" if bi % 2 == 0 else "hull_diag")
        for lx in (-25.5, +25.5):
            b.catwalk_ladder((lx, sy * 20.2, floor_h), height=17.4, width=0.62, rot_z=(0.0 if sy > 0 else math.pi), caged=True)

        # (c) Sculpted Exterior Hangar Carapace tucked cleanly inside Y<=48.5m!
        b.pipe_bundle_run((-30.0, sy * 23.85, 7.6), (+30.0, sy * 23.85, 7.6), count=3, pipe_r=0.20, spacing=0.55, n_clamps=10)
        for rx_e in rib_xs:
            b.chamfer_box((rx_e, sy * 23.75, 10.6), (1.55, 0.95, 20.2), cut=0.24, mat="orb4_titanium_silver", bucket="shell")
            b.box((rx_e, sy * 24.18, 10.6), (0.65, 0.28, 16.8), "orb4_gunmetal_dark", bucket="frame")
        for gx in (-21.0, 0.0, +21.0):
            b.greeble_panel_bay((gx, sy * 23.82, 4.4), 5.6, 4.6, 0.50, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi), n_pipes=3, add_screen=False)

    # (d) Exterior Dorsal Hangar Roof Louver Banks & Compact Flush Radar Array (Z <= 24.4m!)
    for rx_t in (-21.0, -7.0, +7.0, +21.0):
        b.louver_bank((rx_t, -9.5, 23.82), 5.6, 5.8, 0.48, n_blades=6, rot=(math.pi * 0.5, 0.0, 0.0))
        b.louver_bank((rx_t, +9.5, 23.82), 5.6, 5.8, 0.48, n_blades=6, rot=(math.pi * 0.5, 0.0, 0.0))

    # (e) Flight Control Tower Balcony Console Strip & Overhead Status Monitors (Y=+18.6..+20.2m)
    for tx in (-6.0, 0.0, +6.0):
        b.console_bank((tx, 19.1, 8.9), width=3.4, rot_z=0.0, ui_region="military_radar" if tx == 0.0 else "flight_departures")
    # (f) Blast-Door Exterior Portal Service Louvers
    for sx in (-1.0, +1.0):
        px = sx * 32.02
        for sy in (-1.0, +1.0):
            b.greeble_panel_bay((px, sy * 20.6, 6.8), 4.8, 5.2, 0.48, rot=(0.0, 0.0, sx * math.pi * 0.5), n_pipes=3, add_screen=True)
            b.louver_bank((px, sy * 20.6, 15.6), 4.8, 3.8, 0.48, n_blades=6, rot=(0.0, 0.0, sx * math.pi * 0.5))


# ===========================================================================
# 6. Canonical 8-Asset Hero Catalog & Export Cache Builder
# ===========================================================================
ORBITAL_V4_CATALOG: list[dict[str, Any]] = [
    {
        "id": "orb4_armored_observatory_dome_48m",
        "builder": build_orb4_armored_observatory_dome_48m,
        "station_class": "Trade/Transit",
        "category": "Observatory Dome",
        "tier_band": "hero",
        "target_size_m": [48.0, 48.0, 26.0],
        "tri_range": [65_000, 90_000],
        "has_collider": False,
        "enterable": False,
        "pivot": "base_center",
        "desc": "48m Star Citizen armored geodesic panoramic observatory dome with heavy ribbed titanium trusses, opaque dark-obsidian sun-baffle shutters, exterior sensor fins, warm interior galleries & zenith oculus",
    },
    {
        "id": "orb4_rotating_hab_ring_segment_30deg",
        "builder": build_orb4_rotating_hab_ring_segment_30deg,
        "station_class": "Trade/Transit",
        "category": "Centrifuge Habitat",
        "tier_band": "hero",
        "target_size_m": [62.0, 26.0, 22.0],
        "tri_range": [55_000, 85_000],
        "has_collider": False,
        "enterable": False,
        "pivot": "base_center",
        "desc": "62x26x22m curved 30-degree centrifuge habitat ring arc with beveled ceramic hull armor, 3-deck warm illuminated viewport strips, standoff Whipple bumpers, umbilical docking blisters & RCS pods",
    },
    {
        "id": "orb4_ore_capture_tether_claw_64m",
        "builder": build_orb4_ore_capture_tether_claw_64m,
        "station_class": "Orbital Mining",
        "category": "Mining Grapple Boom",
        "tier_band": "hero",
        "target_size_m": [32.0, 64.0, 28.0],
        "tri_range": [65_000, 95_000],
        "has_collider": False,
        "enterable": False,
        "pivot": "base_center",
        "desc": "32x64x28m heavy orbital-mining three-jaw magnetic asteroid-capture grapple boom with hydraulic piston actuators, hazard chevrons, ore-breaker emitter array, floodlight gantries & space-frame trusses",
    },
    {
        "id": "orb4_docking_collar_airlock_16m",
        "builder": build_orb4_docking_collar_airlock_16m,
        "station_class": "Shared Orbital",
        "category": "Docking Airlock",
        "tier_band": "hero",
        "target_size_m": [16.0, 24.0, 14.0],
        "tri_range": [35_000, 55_000],
        "has_collider": False,
        "enterable": False,
        "pivot": "base_center",
        "desc": "16x24x14m hard-dock ship-to-station telescoping umbilical airlock arm with 9-rib pleated bellows, recessed glowing cyan/amber optical alignment rails, armored hatch doors, EVA handholds & floodlights",
    },
    {
        "id": "orb4_foldout_thermal_radiator_wing_120m",
        "builder": build_orb4_foldout_thermal_radiator_wing_120m,
        "station_class": "Orbital Refinery",
        "category": "Thermal Radiator",
        "tier_band": "hero",
        "target_size_m": [120.0, 34.0, 10.0],
        "tri_range": [45_000, 75_000],
        "has_collider": False,
        "enterable": False,
        "pivot": "base_center",
        "desc": "120x34x10m accordion-hinge thermal heat-rejection radiator array with central space-frame spine, glowing cherry-amber heat-exchange manifolds, louvered dark-carbon fins & gold MLI thermal foil drums",
    },
    {
        "id": "orb4_intermodal_container_gantry_60m",
        "builder": build_orb4_intermodal_container_gantry_60m,
        "station_class": "Orbital Cargo",
        "category": "Cargo Gantry",
        "tier_band": "hero",
        "target_size_m": [28.0, 60.0, 32.0],
        "tri_range": [60_000, 90_000],
        "has_collider": False,
        "enterable": False,
        "pivot": "base_center",
        "desc": "28x60x32m zero-G orbital cargo logistics rail gantry with 4-point magnetic ISO grapple spreader, 11 colorful weathered ISO containers, crane rail bogies, customs X-ray scanner bridge & hazard beacons",
    },
    {
        "id": "orb4_pressurized_galleria_concourse_48m",
        "builder": build_orb4_pressurized_galleria_concourse_48m,
        "station_class": "Trade/Transit",
        "category": "Enterable Concourse",
        "tier_band": "hero",
        "target_size_m": [48.0, 24.0, 14.0],
        "tri_range": [70_000, 100_000],
        "has_collider": True,
        "enterable": True,
        "clear_zone": {"x": (-24.0, 24.0), "y": (-4.0, 4.0), "z": (0.36, 6.2)},
        "pivot": "base_center",
        "desc": "48x24x14m enterable two-tier station promenade concourse with sweeping structural arch ribs, opaque panoramic skylight frames, mezzanine balconies, holo signage frames & 8.4m open end portals + _c.glb",
    },
    {
        "id": "orb4_capital_hangar_bay_64m",
        "builder": build_orb4_capital_hangar_bay_64m,
        "station_class": "Shared Orbital",
        "category": "Capital Hangar Bay",
        "tier_band": "hero",
        "target_size_m": [64.0, 48.0, 24.0],
        "tri_range": [80_000, 115_000],
        "has_collider": True,
        "enterable": True,
        "clear_zone": {"x": (-32.0, 32.0), "y": (-16.5, 16.5), "z": (0.40, 15.0)},
        "pivot": "base_center",
        "desc": "64x48x24m enterable multi-door orbital capital flight deck hangar bay clearing wyvern_v7 with striped blast-deflector deck, chase lights, overhead gantry crane, control tower overlook & fuel umbilicals + _c.glb",
    },
]
ORBITAL_V4_BY_ID: dict[str, dict[str, Any]] = {s["id"]: s for s in ORBITAL_V4_CATALOG}


def build_orbital_v4_specialty_cache(
    theme_mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    export_dir: str | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, Any]]:
    """Builds all 8 Orbital v4 Specialty Hero modules (or requested subset), exporting GLBs,
    paired `_c.glb` walkable colliders for enterable shells, and `orbital_v4_specialty_kit_manifest.json`."""
    mats = theme_mats if theme_mats is not None else build_orb4_materials()
    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0
    total_colliders = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    wanted = set(part_ids) if part_ids else None
    specs = [s for s in ORBITAL_V4_CATALOG if wanted is None or s["id"] in wanted]
    t0 = time.time()

    for idx, spec in enumerate(specs, 1):
        pid = spec["id"]
        fn: Callable[[OrbitalV4Builder], None] = spec["builder"]
        ob = OrbitalV4Builder(pid)
        fn(ob)
        mesh = ob.finish(mats)
        cache[pid] = mesh

        tris = mk._mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = mk._mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 3) for i in range(3)]
        slot_keys = json.loads(mesh.get("orb4_slot_keys", "[]"))
        total_tris += tris

        col_glb_name: str | None = None
        col_tris = 0
        if spec.get("has_collider") and ob.collider.boxes:
            col_mesh = ob.collider.to_mesh()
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
                "station_class": spec["station_class"],
                "category": spec["category"],
                "tier_band": spec["tier_band"],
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
                "target_size_m": spec["target_size_m"],
                "materials": slot_keys,
                "glb": f"{pid}.glb" if export_dir else None,
                "collision_glb": col_glb_name,
            }
        )
        if verbose:
            col_tag = f"+ {col_tris:3d} col" if col_tris else "no _c"
            print(
                f"[orbital_v4_specialty_kit] ({idx:02d}/{len(specs):02d}) {pid:42s} | "
                f"{tris:7,d} tris ({col_tag}) | {size[0]:.1f}x{size[1]:.1f}x{size[2]:.1f}m | "
                f"z_min={bmin[2]:+.4f} | mats={len(slot_keys)}",
                flush=True,
            )

    manifest = {
        "library": "SpaceGame_Orbital_Station_Specialty_Hero_Kit_v4",
        "version": "4.0",
        "module_count": len(manifest_parts),
        "collider_count": total_colliders,
        "total_unique_tris": total_tris,
        "avg_tris_per_module": round(total_tris / max(1, len(manifest_parts)), 1),
        "build_time_s": round(time.time() - t0, 2),
        "modules": manifest_parts,
    }
    if export_dir:
        mpath = os.path.join(export_dir, "orbital_v4_specialty_kit_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[orbital_v4_specialty_kit] Exported {len(manifest_parts)} visual GLBs + "
                f"{total_colliders} _c.glb colliders + manifest: {mpath} "
                f"({total_tris:,d} unique tris in {manifest['build_time_s']}s)",
                flush=True,
            )
    return cache, manifest


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_orb4_materials()
    build_orbital_v4_specialty_cache(mats, export_dir=ORB4_OUT_DIR, verbose=True)


if __name__ == "__main__":
    main()

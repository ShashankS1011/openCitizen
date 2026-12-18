"""SpaceGame Core Megacity v6 — New Babbage (`microTech`) Ultimate PBR Texture Polish & Bespoke Skyline (`megacity_v6_kit.py`).

Directly implements ALL FIVE Permanent Manmade Design Laws (`Docs/MODULAR_GRAMMAR.md`):
  1. Uniform High-Quality PBR Texturing Everywhere (Zero Bare/Clay Slabs):
     Every macro composite, titanium, and concrete surface uses world-space triplanar
     CC0 scanned PBR maps (`SourceAssets/pbr_library/`) with high-frequency normal bump
     (`0.55-0.85`), world-aligned architectural panel seam grids + per-panel tonal/roughness
     breakup, real 3D recessed panel expansion-seam channels, and physically based alpine
     snow/frost accumulation on upward-facing bevels, ledges & rooftop pits.
  2. Unified Purpose-Scaled Variants Over Awkward Side-by-Side Stitching:
     Unified double-wide rounded-corner civic hall (`mc6_double_wide_civic_plaza_hall_72m`)
     and ONE unified wide multi-pad waterfront starport apron (`mc6_unified_skyport_apron_180m`)
     instead of awkward narrow stitched fingers or side-by-side boxes.
  3. Extra 10% Hand-Crafted Bespoke Assembly:
     ONE unique iconic 420 m Aspire-Grand-inspired White Loop-Arch Mega-Tower, ONE sleek
     310 m Dark Blue-Steel Curved Airfoil Blade Spire with 50+ horizontal louver micro-ribs
     & cantilevered top spar, foreground bevel-hood glass monolith with violet chamfer seams,
     two distinctly proportioned cornice-crowned steel-blue pilaster towers, frosted slate
     hood slab, sweeping curved louver wing, ribbed bio-dome, and alpine corporate ziggurat.
  4. One Cohesive Architectural Culture:
     Unified New Babbage pearl-white aerospace composite + cool steel-blue brushed titanium +
     dark sky-reflecting curtain glass + subtle violet/ice-cyan chamfer slits across every scale.
  5. 80/20 Monumental Scale Hierarchy + Multi-Scale Libraries:
     Sweeping macro forms paired with concentrated 20% 3D seams, intake louvers, rooftop
     mechanical equipment wells, under-deck Warren trusses, and `micro_kit` / `micro_kit_variants`.

Exports 13 unique bespoke `.glb` modules + `megacity_v6_manifest.json` into
`SourceAssets/generated/loc_kit/megacity_v6/`.

NEVER run locally on Mac — execute via `Tools/cloud_gpu.py blender` on NVIDIA L4 GPU!
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
_PROJECT_ROOT = os.path.dirname(os.path.dirname(_PARENT_DIR))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)
import tier3_detail_lib as t3  # noqa: E402

try:
    import bmesh  # noqa: E402
    import bpy  # noqa: E402
    from mathutils import Euler, Matrix, Vector  # noqa: E402

    _HAS_BPY = True
except ImportError:
    bmesh = None  # type: ignore[assignment]
    bpy = None  # type: ignore[assignment]
    Euler = t3.Euler  # type: ignore[assignment]
    Matrix = t3.Matrix  # type: ignore[assignment]
    Vector = t3.Vector  # type: ignore[assignment]
    _HAS_BPY = False

if _HAS_BPY:
    if _PARENT_DIR not in sys.path:
        sys.path.insert(0, _PARENT_DIR)
    from loc_kit import micro_kit as mk  # noqa: E402
    from loc_kit import pbr_materials as pbr  # noqa: E402
    from loc_kit.geom import PROJECT, export_glb  # noqa: E402
else:
    PROJECT = _PROJECT_ROOT
    mk = pbr = export_glb = None  # type: ignore[assignment]

MC6_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "megacity_v6")

# ---------------------------------------------------------------------------
# Monumental Bevel Buckets & Canonical Material Slots
# ---------------------------------------------------------------------------
# (bevel_width_m, segments, sharp_angle_deg)
MEGA_BUCKETS: dict[str, tuple[float, int, float]] = {
    "mega":   (0.38, 3, 26.0),  # Colossal outer megastructure shells, piers, ziggurat hulls
    "shell":  (0.16, 3, 25.0),  # Architectural carapaces, cornice collars, bevel hoods, canopies
    "heavy":  (0.045, 2, 28.0), # Heavy Tier-3 structural footings & pylon baseplates
    "frame":  (0.06, 2, 26.0),  # Recessed seam channels, mullions, skybridge frames, trusses
    "detail": (0.022, 2, 30.0), # Fine louvers, spires, safety rails, chillers, trim inlays
    "plate":  (0.016, 2, 26.0), # Tier-3 street-level cladding plates, doors, bezels
    "mech":   (0.012, 2, 28.0), # Tier-3 valves, manifolds, gussets, louvers, junctions
    "fine":   (0.004, 1, 32.0), # Tier-3 fasteners, hex bolts, toggles, rivets
    "smooth": (0.0,  0, 58.0),  # High-res lofted curved shells, airfoil blade, bio-dome ribs
    "raw":    (0.0,  0, 32.0),  # Opaque dark curtain spandrels, emissive seams, pad decks
}

MC6_SLOTS: list[str] = [
    "mc6_pearl_cladding",      # Frosted New Babbage pearl-white architectural composite cladding (panelized + frost!)
    "mc6_pearl_trim",          # Satin aerospace pearl-silver trim, ribs & parapet caps (panelized + frost!)
    "mc6_steel_blue",          # Matte cool steel-blue aerospace titanium hull (panelized + frost!)
    "mc6_slate_armor",         # Deep weathered blue-slate composite armor (hooded slab, ziggurat, shrouds!)
    "mc6_gunmetal_mech",       # Dark gunmetal structural louvers, recessed seam channels & space trusses
    "mc6_concrete_light",      # Clean alpine architectural brutalist concrete (aprons, plazas, plinths)
    "mc6_concrete_dark",       # Heavy battered dark weathered harbor concrete (seawalls, foundations, piers)
    "mc6_brushed_champagne",   # Satin brushed titanium-champagne medallion, oculus & subtle cornice inlays
    "mc6_dark_terrazzo",       # Polished dark architectural stone/terrazzo (plaza decks & arrival terraces)
    "mc6_glass_curtain",       # Legacy index slot (NEVER emitted on Tier-3 Nanite; kept opaque!)
    "mc6_glass_atrium",        # Legacy index slot (NEVER emitted on Tier-3 Nanite; kept opaque!)
    "mc6_glass_clear",         # Legacy index slot (NEVER emitted on Tier-3 Nanite; kept opaque!)
    "mc6_pad_deck",            # Real asphalt + sci-fi octagonal landing pad reticle (ZERO helicopter 'H'!)
    "mc6_emi_cyan",            # Crisp ice-cyan architectural chamfer slit & guideway accent
    "mc6_emi_violet",          # Signature New Babbage thin violet-indigo chamfer edge light
    "mc6_emi_gold",            # Warm architectural civic atrium / canopy accent glow
    "mc6_emi_beacon",          # Crisp aviation red spire beacon
    "mc6_ui_screen",           # Real 2K ui_screens_atlas.png (departure monoliths / displays)
    "mc6_signage_plate",       # Real 2K scifi_signage_atlas.png (corporate fascia badges / hangar headers)
    "mc6_curtain_window_dark", # Opaque reflective dark architectural curtain spandrel (MI_PBR_DarkRecess)
    "mc6_emi_atrium_cyan",     # Opaque luminous ice-teal banded atrium facade (MI_Emissive_Cyan)
    "mc6_dark_recess",         # Deep shadowed street-level portal/louver recess (MI_PBR_DarkRecess)
    "mc6_hazard_yellow",       # Working-class street/utility/apron safety hazard striping (MI_PBR_HazardYellow)
    "mc6_corrugated_steel",    # Weathered corrugated steel for working-class service bays & alleys
]
MC6_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(MC6_SLOTS)}

# Socioeconomic stratification across Port Meridian / Megacity v6 (working_class / mid_tier / upscale)
MC6_WEALTH_TIERS: dict[str, str] = {
    "mc6_aspire_loop_arch_420m":            "upscale",
    "mc6_airfoil_blade_310m":               "upscale",
    "mc6_corporate_ziggurat_440m":          "upscale",
    "mc6_arcology_biodome_96m":             "upscale",
    "mc6_bevel_hood_monolith_130m":         "mid_tier",
    "mc6_cornice_pilaster_tower_175m":      "mid_tier",
    "mc6_cornice_pilaster_slim_145m":       "mid_tier",
    "mc6_double_wide_civic_plaza_hall_72m": "mid_tier",
    "mc6_curved_louver_wing_92m":           "mid_tier",
    "mc6_hooded_slate_slab_155m":           "working_class",
    "mc6_unified_skyport_apron_180m":       "working_class",
    "mc6_elevated_maglev_viaduct_64m":      "working_class",
    "mc6_harbor_seawall_quay_64m":          "working_class",
}

MC6_T3_UPSCALE_PALETTE: dict[str, str] = {
    "hull": "mc6_pearl_cladding",
    "gunmetal": "mc6_slate_armor",
    "frame": "mc6_gunmetal_mech",
    "dark": "mc6_dark_recess",
    "chrome": "mc6_pearl_trim",
    "brass": "mc6_brushed_champagne",
    "copper": "mc6_brushed_champagne",
    "rubber": "mc6_dark_recess",
    "fabric": "mc6_steel_blue",
    "wood": "mc6_brushed_champagne",
    "concrete": "mc6_concrete_light",
    "grate": "mc6_gunmetal_mech",
    "ceramic": "mc6_pearl_cladding",
    "accent": "mc6_brushed_champagne",
    "accent_red": "mc6_emi_beacon",
    "accent_blue": "mc6_steel_blue",
    "hazard": "mc6_hazard_yellow",
    "emi_cyan": "mc6_emi_cyan",
    "emi_amber": "mc6_emi_gold",
    "emi_warm": "mc6_emi_gold",
    "emi_red": "mc6_emi_beacon",
    "emi_green": "mc6_emi_cyan",
    "ui_screen": "mc6_ui_screen",
    "signage": "mc6_signage_plate",
}

MC6_T3_MID_PALETTE: dict[str, str] = {
    **MC6_T3_UPSCALE_PALETTE,
    "hull": "mc6_steel_blue",
    "concrete": "mc6_concrete_dark",
}

MC6_T3_WORKING_PALETTE: dict[str, str] = {
    **MC6_T3_UPSCALE_PALETTE,
    "hull": "mc6_corrugated_steel",
    "gunmetal": "mc6_gunmetal_mech",
    "chrome": "mc6_slate_armor",
    "brass": "mc6_hazard_yellow",
    "copper": "mc6_corrugated_steel",
    "concrete": "mc6_concrete_dark",
    "ceramic": "mc6_concrete_dark",
    "accent": "mc6_hazard_yellow",
}


# ---------------------------------------------------------------------------
# Ultimate AAA Architectural Cladding + Scanned PBR + Alpine Frost Shaders
# ZERO `dark_metal` (diamond-plate tread) anywhere!
# ---------------------------------------------------------------------------
def _make_arch_cladding_material(
    name: str,
    base_id: str,
    *,
    tint: tuple[float, float, float],
    metallic: float = 0.14,
    rough_lo: float = 0.28,
    rough_hi: float = 0.62,
    rough_bias: float = 0.0,
    scan_scale: float = 0.42,
    bump_strength: float = 0.68,
    panel_scale: float = 0.14,
    panel_seam_strength: float = 0.55,
    panel_var: float = 0.065,
    frost_amount: float = 0.52,
    grime_amount: float = 0.24,
    wet_bias: float = 0.0,
) -> bpy.types.Material:
    """World-space triplanar CC0 scanned PBR architectural cladding with:
      1. Real 2K scanned albedo + AO + roughness + normal + height bump (`0.55-0.85` crisp relief).
      2. World-aligned architectural cladding panel grid (expansion seams + per-panel tone/roughness breakup).
      3. Large-scale AO crevice weathering & subtle cold-climate streak variation.
      4. Physically driven alpine snow/frost accumulation on upward-facing bevels, ledges & rooftop pits.
    """
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mats = pbr.list_available_materials()
    spec = mats[base_id]
    maps = spec.get("maps", {})
    phys_m = float(spec.get("physical_size_m", 2.0))

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (*tint, 1.0)
    mat.metallic = metallic
    mat.roughness = 0.5 * (rough_lo + rough_hi)

    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1860, 120)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1540, 120)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.48)
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.06 if metallic < 0.35 else 0.0)
    pbr._set_input_if_exists(bsdf, "Coat Roughness", 0.32)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1620, -240)

    # World-space metric vector for 100% consistent texel density across 5m to 420m structures!
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-1320, 120)
    s_world = float(scan_scale) / max(phys_m, 0.25)
    mapping.inputs["Scale"].default_value = (s_world, s_world, s_world)
    nt.links.new(geom.outputs["Position"], mapping.inputs["Vector"])

    def _add_scan_tex(slot_key: str, colorspace: str, loc: tuple[int, int]):
        rel = maps.get(slot_key)
        if not rel:
            return None
        path = pbr.PBR_LIB_DIR / rel
        if not path.exists():
            return None
        node = nt.nodes.new("ShaderNodeTexImage")
        node.location = loc
        node.image = pbr._load_image_cached(path, colorspace=colorspace)
        node.projection = "BOX"
        node.projection_blend = 0.22
        nt.links.new(mapping.outputs["Vector"], node.inputs["Vector"])
        return node

    n_col = _add_scan_tex("col", "sRGB", (-1020, 520))
    n_ao = _add_scan_tex("ao", "Non-Color", (-1020, 220))
    n_rough = _add_scan_tex("rough", "Non-Color", (-1020, -80))
    n_nor = _add_scan_tex("nor_gl", "Non-Color", (-1020, -380))
    n_disp = _add_scan_tex("disp", "Non-Color", (-1020, -680))

    # --- 1. Base Scanned Albedo + Tint + AO ---
    if n_col is not None:
        col_sock = n_col.outputs["Color"]
        if base_id == "brushed_titanium":
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.location = (-760, 540)
            hsv.inputs["Saturation"].default_value = 0.22
            hsv.inputs["Value"].default_value = 2.60
            nt.links.new(col_sock, hsv.inputs["Color"])
            col_sock = pbr._mix_rgba(nt, "MIX", 0.34, hsv.outputs["Color"], (0.70, 0.75, 0.80), loc=(-600, 540))
        elif base_id == "painted_steel":
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.location = (-760, 540)
            hsv.inputs["Saturation"].default_value = 0.16
            hsv.inputs["Value"].default_value = 1.65
            nt.links.new(col_sock, hsv.inputs["Color"])
            col_sock = pbr._mix_rgba(nt, "MIX", 0.72, col_sock, hsv.outputs["Color"], loc=(-600, 540))
        col_sock = pbr._mix_rgba(nt, "MULTIPLY", 1.0, col_sock, tint, loc=(-440, 520))
    else:
        col_sock = tint

    if n_ao is not None:
        col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.56, col_sock, n_ao.outputs["Color"], loc=(-280, 520))

    # Macro world breakup (eliminates tiling at 400m while keeping micro grain sharp at 5m!)
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-800, 820)
    n_macro.inputs["Scale"].default_value = 0.045
    n_macro.inputs["Detail"].default_value = 5.0
    n_macro.inputs["Roughness"].default_value = 0.60
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    n_mid = nt.nodes.new("ShaderNodeTexNoise")
    n_mid.location = (-800, 1020)
    n_mid.inputs["Scale"].default_value = 0.28
    n_mid.inputs["Detail"].default_value = 6.0
    n_mid.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n_mid.inputs["Vector"])

    macro_f = pbr._mix_float(nt, 0.42, n_macro.outputs["Fac"], n_mid.outputs["Fac"], loc=(-580, 880))
    macro_tint = pbr._mix_rgba(
        nt, "MIX", macro_f,
        (0.87, 0.89, 0.92),
        (1.06, 1.05, 1.04),
        loc=(-380, 860), clamp_result=False,
    )
    col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.78, col_sock, macro_tint, loc=(-120, 540))

    # --- 2. World-Aligned Architectural Cladding Panel Seam Grid (XZ + YZ Triplanar Bricks!) ---
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-1320, -1040)
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-1320, -1260)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    # Combine XZ (facing ±Y), YZ (facing ±X), and XY (roofs/decks) into crisp architectural cladding seams!
    comb_xz = nt.nodes.new("ShaderNodeCombineXYZ")
    comb_xz.location = (-1080, -960)
    nt.links.new(sep_p.outputs["X"], comb_xz.inputs["X"])
    nt.links.new(sep_p.outputs["Z"], comb_xz.inputs["Y"])

    comb_yz = nt.nodes.new("ShaderNodeCombineXYZ")
    comb_yz.location = (-1080, -1120)
    nt.links.new(sep_p.outputs["Y"], comb_yz.inputs["X"])
    nt.links.new(sep_p.outputs["Z"], comb_yz.inputs["Y"])

    comb_xy = nt.nodes.new("ShaderNodeCombineXYZ")
    comb_xy.location = (-1080, -1280)
    nt.links.new(sep_p.outputs["X"], comb_xy.inputs["X"])
    nt.links.new(sep_p.outputs["Y"], comb_xy.inputs["Y"])

    def _make_panel_brick(vec_sock, loc):
        br = nt.nodes.new("ShaderNodeTexBrick")
        br.location = loc
        br.offset = 0.5
        br.offset_frequency = 2
        br.squash = 1.0
        br.inputs["Scale"].default_value = panel_scale
        br.inputs["Brick Width"].default_value = 1.65
        br.inputs["Row Height"].default_value = 0.78
        br.inputs["Mortar Size"].default_value = 0.010
        br.inputs["Mortar Smooth"].default_value = 0.14
        br.inputs["Color1"].default_value = (1.0 - panel_var, 1.0 - panel_var * 0.9, 1.0 - panel_var * 0.7, 1.0)
        br.inputs["Color2"].default_value = (1.0 + panel_var * 0.65, 1.0 + panel_var * 0.65, 1.0 + panel_var * 0.75, 1.0)
        br.inputs["Mortar"].default_value = (0.44, 0.48, 0.54, 1.0)
        nt.links.new(vec_sock, br.inputs["Vector"])
        return br

    br_xz = _make_panel_brick(comb_xz.outputs["Vector"], (-840, -960))
    br_yz = _make_panel_brick(comb_yz.outputs["Vector"], (-840, -1180))
    br_xy = _make_panel_brick(comb_xy.outputs["Vector"], (-840, -1400))

    abs_nx = pbr._math(nt, "ABSOLUTE", sep_n.outputs["X"], loc=(-1060, -1460))
    abs_ny = pbr._math(nt, "ABSOLUTE", sep_n.outputs["Y"], loc=(-1060, -1580))
    abs_nz = pbr._math(nt, "ABSOLUTE", sep_n.outputs["Z"], loc=(-1060, -1700))

    w_x_vs_y = pbr._map_range(nt, pbr._math(nt, "SUBTRACT", abs_nx, abs_ny, loc=(-880, -1520)), -0.18, 0.18, 0.0, 1.0, loc=(-700, -1520), interp="SMOOTHSTEP")
    w_top = pbr._map_range(nt, abs_nz, 0.52, 0.78, 0.0, 1.0, loc=(-700, -1680), interp="SMOOTHSTEP")

    wall_col = pbr._mix_rgba(nt, "MIX", w_x_vs_y, br_xz.outputs["Color"], br_yz.outputs["Color"], loc=(-500, -1040), clamp_result=False)
    panel_col = pbr._mix_rgba(nt, "MIX", w_top, wall_col, br_xy.outputs["Color"], loc=(-320, -1140), clamp_result=False)

    wall_seam = pbr._mix_float(nt, w_x_vs_y, br_xz.outputs["Fac"], br_yz.outputs["Fac"], loc=(-500, -1260))
    panel_seam = pbr._mix_float(nt, w_top, wall_seam, br_xy.outputs["Fac"], loc=(-320, -1340))

    if panel_seam_strength > 1e-3:
        col_sock = pbr._mix_rgba(nt, "MULTIPLY", min(1.0, panel_seam_strength * 1.15), col_sock, panel_col, loc=(80, 520))

    # --- 3. Roughness (Scanned + Panel Breakup + Wetness Bias) ---
    if n_rough is not None:
        r_raw = pbr._math(nt, "ADD", n_rough.outputs["Color"], rough_bias + wet_bias, loc=(-540, -80))
    else:
        r_raw = pbr._math(nt, "ADD", 0.5 * (rough_lo + rough_hi), rough_bias + wet_bias, loc=(-540, -80))
    # Add subtle roughness variation per panel & macro noise so specular reflections break up organically
    r_var = pbr._math(nt, "MULTIPLY", pbr._math(nt, "SUBTRACT", macro_f, 0.5, loc=(-420, -200)), 0.18, loc=(-260, -200))
    r_comb = pbr._math(nt, "ADD", r_raw, r_var, loc=(-120, -120))
    # Panel seam grooves are matte dark sealant
    r_seam = pbr._mix_float(nt, pbr._math(nt, "MULTIPLY", panel_seam, panel_seam_strength, loc=(20, -240), use_clamp=True), r_comb, 0.86, loc=(160, -120))
    rough_sock = pbr._map_range(nt, r_seam, rough_lo, rough_hi, rough_lo, rough_hi, loc=(320, -120), clamp=True)

    metal_sock = pbr._math(nt, "ADD", float(metallic), 0.0, loc=(320, -340), use_clamp=True)

    # --- 4. High-Frequency Crisp Scanned Normal + Height Bump + Recessed Panel Groove Bump ---
    normal_sock = None
    if n_nor is not None and bump_strength > 1e-4:
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (-520, -440)
        nmap.inputs["Strength"].default_value = bump_strength * 0.78
        nt.links.new(n_nor.outputs["Color"], nmap.inputs["Color"])
        normal_sock = nmap.outputs["Normal"]

    if n_disp is not None and bump_strength > 1e-4:
        bump_scan = nt.nodes.new("ShaderNodeBump")
        bump_scan.location = (-260, -560)
        bump_scan.inputs["Strength"].default_value = min(1.0, bump_strength * 0.62)
        bump_scan.inputs["Distance"].default_value = 0.032
        nt.links.new(n_disp.outputs["Color"], bump_scan.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, bump_scan.inputs["Normal"])
        normal_sock = bump_scan.outputs["Normal"]

    if panel_seam_strength > 1e-3:
        # Crisp inverted mortar dip creates real 3D architectural shadow catch along every panel seam!
        seam_inv = pbr._math(nt, "SUBTRACT", 1.0, panel_seam, loc=(-40, -720), use_clamp=True)
        bump_seam = nt.nodes.new("ShaderNodeBump")
        bump_seam.location = (180, -680)
        bump_seam.inputs["Strength"].default_value = min(0.92, panel_seam_strength * 0.85)
        bump_seam.inputs["Distance"].default_value = 0.045
        nt.links.new(seam_inv, bump_seam.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, bump_seam.inputs["Normal"])
        normal_sock = bump_seam.outputs["Normal"]

    # --- 5. Architectural AO Crevice Weathering + Edge Crispness ---
    ao_node = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_node.samples = 8
    ao_node.only_local = True
    ao_node.location = (220, 320)
    ao_node.inputs["Distance"].default_value = 1.65

    ao_inv = pbr._math(nt, "SUBTRACT", 1.0, ao_node.outputs["AO"], loc=(400, 320), use_clamp=True)
    ao_cav = pbr._map_range(nt, ao_inv, 0.04, 0.56, 0.0, 1.0, loc=(560, 320), interp="SMOOTHSTEP")
    grime_m = pbr._math(nt, "MULTIPLY", ao_cav, grime_amount, loc=(720, 320), use_clamp=True)
    col_sock = pbr._mix_rgba(nt, "MIX", grime_m, col_sock, (0.065, 0.082, 0.110), loc=(880, 500))
    rough_sock = pbr._mix_float(nt, grime_m, rough_sock, 0.88, loc=(880, -100))

    # --- 6. Realistic Alpine Snow & Frost Drift Accumulation on Upward Bevels, Chamfers & Ledges ---
    subsurf_sock = None
    if frost_amount > 1e-3:
        n_drift_macro = nt.nodes.new("ShaderNodeTexNoise")
        n_drift_macro.location = (180, -960)
        n_drift_macro.inputs["Scale"].default_value = 0.075
        n_drift_macro.inputs["Detail"].default_value = 6.0
        n_drift_macro.inputs["Roughness"].default_value = 0.64
        nt.links.new(geom.outputs["Position"], n_drift_macro.inputs["Vector"])

        n_drift_fine = nt.nodes.new("ShaderNodeTexNoise")
        n_drift_fine.location = (180, -1180)
        n_drift_fine.inputs["Scale"].default_value = 0.65
        n_drift_fine.inputs["Detail"].default_value = 7.0
        n_drift_fine.inputs["Roughness"].default_value = 0.72
        nt.links.new(geom.outputs["Position"], n_drift_fine.inputs["Vector"])

        drift = pbr._mix_float(nt, 0.38, n_drift_macro.outputs["Fac"], n_drift_fine.outputs["Fac"], loc=(400, -1040))
        drift_signed = pbr._math(nt, "MULTIPLY", pbr._math(nt, "SUBTRACT", drift, 0.48, loc=(560, -1040)), 0.64, loc=(700, -1040))

        # Upward chamfer/bevel/roof snow accumulation (catches 30-deg+ upper bevels like New Babbage!)
        up_mod = pbr._math(nt, "ADD", sep_n.outputs["Z"], drift_signed, loc=(840, -940))
        t_lo = 0.78 - frost_amount * 0.56
        t_hi = min(0.98, t_lo + 0.22)
        snow_slope = pbr._map_range(nt, up_mod, t_lo, t_hi, 0.0, 1.0, loc=(980, -940), interp="SMOOTHSTEP")

        # Subtle wind-scoured crystalline frost rime clinging to upper windward corners & bevels
        rime_m = pbr._math(
            nt, "MULTIPLY",
            pbr._map_range(nt, n_drift_fine.outputs["Fac"], 0.56, 0.84, 0.0, 1.0, loc=(840, -1160), interp="SMOOTHSTEP"),
            frost_amount * 0.22, loc=(980, -1160), use_clamp=True,
        )
        snow_mask = pbr._math(nt, "MAXIMUM", pbr._math(nt, "MULTIPLY", snow_slope, min(1.0, frost_amount * 1.45), loc=(1120, -940), use_clamp=True), rime_m, loc=(1240, -980), use_clamp=True)

        snow_col = pbr._mix_rgba(nt, "MIX", n_drift_fine.outputs["Fac"], (0.82, 0.88, 0.96), (0.95, 0.97, 1.00), loc=(1120, 620))
        col_sock = pbr._mix_rgba(nt, "MIX", snow_mask, col_sock, snow_col, loc=(1320, 480))
        snow_rough = pbr._map_range(nt, n_drift_fine.outputs["Fac"], 0.0, 1.0, 0.54, 0.72, loc=(1120, 40))
        rough_sock = pbr._mix_float(nt, snow_mask, rough_sock, snow_rough, loc=(1320, -80))
        metal_sock = pbr._mix_float(nt, snow_mask, metal_sock, 0.0, loc=(1320, -300))
        subsurf_sock = pbr._math(nt, "MULTIPLY", snow_mask, 0.16, loc=(1320, -480), use_clamp=True)

        if normal_sock is not None:
            snow_bump = nt.nodes.new("ShaderNodeBump")
            snow_bump.location = (1120, -680)
            snow_bump.inputs["Strength"].default_value = 0.22
            snow_bump.inputs["Distance"].default_value = 0.03
            nt.links.new(n_drift_fine.outputs["Fac"], snow_bump.inputs["Height"])
            mix_n = nt.nodes.new("ShaderNodeMix")
            mix_n.data_type = "VECTOR"
            mix_n.clamp_factor = True
            mix_n.location = (1320, -680)
            nt.links.new(pbr._math(nt, "MULTIPLY", snow_mask, 0.76, loc=(1240, -820), use_clamp=True), mix_n.inputs[0])
            nt.links.new(normal_sock, mix_n.inputs[4])
            nt.links.new(snow_bump.outputs["Normal"], mix_n.inputs[5])
            normal_sock = mix_n.outputs[1]

    nt.links.new(col_sock, bsdf.inputs["Base Color"])
    nt.links.new(rough_sock, bsdf.inputs["Roughness"])
    nt.links.new(metal_sock, bsdf.inputs["Metallic"])
    if normal_sock is not None:
        nt.links.new(normal_sock, bsdf.inputs["Normal"])
    if subsurf_sock is not None and bsdf.inputs.get("Subsurface Weight") is not None:
        nt.links.new(subsurf_sock, bsdf.inputs["Subsurface Weight"])

    return mat


def _make_mc6_curtain_glass(name: str, *, twilight: bool = False) -> bpy.types.Material:
    """Unified dark sky-reflecting architectural curtain glass with crisp transom/mullion relief & interior depth."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1080, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (700, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-960, 0)

    # Crisp horizontal architectural spandrel bands (every ~4.2m — realistic skyscraper curtain-wall depth!)
    wave_z = nt.nodes.new("ShaderNodeTexWave")
    wave_z.location = (-560, 260)
    wave_z.wave_type = "BANDS"
    wave_z.bands_direction = "Z"
    wave_z.inputs["Scale"].default_value = 0.044
    wave_z.inputs["Distortion"].default_value = 0.0
    nt.links.new(geom.outputs["Position"], wave_z.inputs["Vector"])

    # Subtle vertical mullion rib modulation
    wave_xy = nt.nodes.new("ShaderNodeTexWave")
    wave_xy.location = (-560, 20)
    wave_xy.wave_type = "BANDS"
    wave_xy.bands_direction = "DIAGONAL"
    wave_xy.inputs["Scale"].default_value = 0.055
    nt.links.new(geom.outputs["Position"], wave_xy.inputs["Vector"])

    # Large-scale organic interior office/atrium depth breakup (never uniform checkerboard!)
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-560, -220)
    n_macro.inputs["Scale"].default_value = 0.052
    n_macro.inputs["Detail"].default_value = 4.0
    n_macro.inputs["Roughness"].default_value = 0.50
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    base_dark = (0.024, 0.050, 0.082, 1.0) if not twilight else (0.012, 0.028, 0.052, 1.0)
    base_mid = (0.058, 0.112, 0.168, 1.0) if not twilight else (0.032, 0.064, 0.108, 1.0)
    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.location = (120, 240)
    nt.links.new(n_macro.outputs["Fac"], mix_col.inputs[0])
    mix_col.inputs[6].default_value = base_dark
    mix_col.inputs[7].default_value = base_mid
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    mr_rough = nt.nodes.new("ShaderNodeMapRange")
    mr_rough.location = (120, 40)
    mr_rough.inputs["From Min"].default_value = 0.0
    mr_rough.inputs["From Max"].default_value = 1.0
    mr_rough.inputs["To Min"].default_value = 0.035
    mr_rough.inputs["To Max"].default_value = 0.115
    nt.links.new(wave_z.outputs["Fac"], mr_rough.inputs["Value"])
    nt.links.new(mr_rough.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = 0.36
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.90)
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.65)
    pbr._set_input_if_exists(bsdf, "Coat Roughness", 0.025)

    bump_h = pbr._mix_float(nt, 0.25, wave_z.outputs["Fac"], wave_xy.outputs["Fac"], loc=(-60, -280))
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (260, -280)
    bump.inputs["Strength"].default_value = 0.11
    bump.inputs["Distance"].default_value = 0.025
    nt.links.new(bump_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Warm gold & cool cyan interior floor-band illumination (rich in twilight, subtle sunlit atrium bounce in day!)
    if bsdf.inputs.get("Emission Color") is not None:
        band_lit = pbr._map_range(nt, wave_z.outputs["Fac"], 0.38, 0.70, 0.0, 1.0, loc=(-180, -100), interp="SMOOTHSTEP")
        occ_lit = pbr._map_range(nt, n_macro.outputs["Fac"], 0.44 if twilight else 0.66, 0.74, 0.0, 1.0, loc=(-180, -320), interp="SMOOTHSTEP")
        lit_mask = pbr._math(nt, "MULTIPLY", band_lit, occ_lit, loc=(40, -160), use_clamp=True)
        lit_str = pbr._math(nt, "MULTIPLY", lit_mask, 3.20 if twilight else 0.14, loc=(240, -160))

        emi_col = nt.nodes.new("ShaderNodeMix")
        emi_col.data_type = "RGBA"
        emi_col.location = (380, -60)
        nt.links.new(n_macro.outputs["Fac"], emi_col.inputs[0])
        emi_col.inputs[6].default_value = (0.20, 0.72, 1.00, 1.0)
        emi_col.inputs[7].default_value = (1.00, 0.72, 0.32, 1.0)
        nt.links.new(emi_col.outputs[2], bsdf.inputs["Emission Color"])
        nt.links.new(lit_str, bsdf.inputs["Emission Strength"])

    return mat


def _make_frosted_atrium_glass(name: str, *, twilight: bool = False) -> bpy.types.Material:
    """Luminous frosted ice-teal glass for Aspire Grand's iconic vertical atrium void & skybridges."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 0.085
    nt.links.new(geom.outputs["Position"], wave.inputs["Vector"])

    bsdf.inputs["Base Color"].default_value = (0.28, 0.62, 0.78, 1.0) if not twilight else (0.14, 0.42, 0.64, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.14
    bsdf.inputs["Metallic"].default_value = 0.18
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.55)
    pbr._set_input_if_exists(bsdf, "Coat Roughness", 0.05)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.03
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    pbr._set_input_if_exists(bsdf, "Emission Color", (0.36, 0.84, 0.98, 1.0) if not twilight else (0.26, 0.78, 1.00, 1.0))
    pbr._set_input_if_exists(bsdf, "Emission Strength", 0.62 if not twilight else 2.2)
    return mat


def _make_clear_biodome_glass(name: str, tint: tuple[float, float, float] = (0.86, 0.95, 1.00)) -> bpy.types.Material:
    """Legacy index slot kept 100% opaque Nanite-safe (ZERO transparent BSDF / ZERO glass)."""
    return _make_mc6_curtain_glass(name, twilight=False)


def _make_mc6_dark_recess(name: str) -> bpy.types.Material:
    """Deep shadowed opaque architectural recess material (0% translucent)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (0.04, 0.055, 0.075, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.14
        bsdf.inputs["Roughness"].default_value = 0.88
        pbr._set_input_if_exists(bsdf, "Coat Weight", 0.0)
    return mat


def build_mc6_materials(theme: str = "alpine_day") -> dict[str, bpy.types.Material]:
    """Builds and caches all 24 Megacity v6 opaque scanned PBR + panelized + alpine frost materials."""
    twilight = (theme == "alpine_twilight")
    frost = 0.44 if twilight else 0.58
    wet = -0.10 if twilight else 0.0
    emi = 2.4 if twilight else 1.05
    pfx = f"MC6_{theme}"

    curtain_spandrel = _make_mc6_curtain_glass(f"{pfx}_curtain_window_dark", twilight=twilight)
    atrium_panel = _make_frosted_atrium_glass(f"{pfx}_emi_atrium_cyan", twilight=twilight)
    dark_recess = _make_mc6_dark_recess(f"{pfx}_dark_recess")

    return {
        "mc6_pearl_cladding": _make_arch_cladding_material(
            f"{pfx}_pearl_cladding", "interior_plaster",
            tint=(0.89, 0.92, 0.96) if not twilight else (0.68, 0.76, 0.86),
            metallic=0.10, rough_lo=0.30, rough_hi=0.66, rough_bias=-0.06,
            scan_scale=0.52, bump_strength=0.66, panel_scale=0.14,
            panel_seam_strength=0.62, panel_var=0.075, frost_amount=frost,
            grime_amount=0.28, wet_bias=wet,
        ),
        "mc6_pearl_trim": _make_arch_cladding_material(
            f"{pfx}_pearl_trim", "painted_steel",
            tint=(0.82, 0.86, 0.91) if not twilight else (0.60, 0.68, 0.78),
            metallic=0.36, rough_lo=0.24, rough_hi=0.56, rough_bias=-0.08,
            scan_scale=0.60, bump_strength=0.58, panel_scale=0.22,
            panel_seam_strength=0.45, panel_var=0.055, frost_amount=frost * 0.88,
            grime_amount=0.24, wet_bias=wet,
        ),
        "mc6_steel_blue": _make_arch_cladding_material(
            f"{pfx}_steel_blue", "brushed_titanium",
            tint=(0.30, 0.45, 0.60) if not twilight else (0.18, 0.29, 0.43),
            metallic=0.72, rough_lo=0.22, rough_hi=0.52, rough_bias=-0.06,
            scan_scale=0.48, bump_strength=0.68, panel_scale=0.16,
            panel_seam_strength=0.58, panel_var=0.070, frost_amount=frost * 0.82,
            grime_amount=0.26, wet_bias=wet,
        ),
        "mc6_slate_armor": _make_arch_cladding_material(
            f"{pfx}_slate_armor", "brushed_titanium",
            tint=(0.15, 0.22, 0.31) if not twilight else (0.10, 0.15, 0.24),
            metallic=0.74, rough_lo=0.24, rough_hi=0.56, rough_bias=-0.02,
            scan_scale=0.46, bump_strength=0.72, panel_scale=0.15,
            panel_seam_strength=0.52, panel_var=0.065, frost_amount=frost * 0.90,
            grime_amount=0.30, wet_bias=wet,
        ),
        "mc6_gunmetal_mech": _make_arch_cladding_material(
            f"{pfx}_gunmetal_mech", "brushed_titanium",
            tint=(0.18, 0.23, 0.30) if not twilight else (0.13, 0.17, 0.24),
            metallic=0.82, rough_lo=0.26, rough_hi=0.58, rough_bias=0.02,
            scan_scale=0.65, bump_strength=0.76, panel_scale=0.28,
            panel_seam_strength=0.35, panel_var=0.05, frost_amount=frost * 0.45,
            grime_amount=0.34, wet_bias=wet,
        ),
        "mc6_concrete_light": _make_arch_cladding_material(
            f"{pfx}_concrete_light", "concrete_brutalist",
            tint=(0.64, 0.69, 0.76) if not twilight else (0.34, 0.41, 0.52),
            metallic=0.02, rough_lo=0.44, rough_hi=0.86, rough_bias=0.0,
            scan_scale=0.40, bump_strength=0.78, panel_scale=0.12,
            panel_seam_strength=0.64, panel_var=0.08, frost_amount=frost * 0.92,
            grime_amount=0.32, wet_bias=wet * 1.1,
        ),
        "mc6_concrete_dark": _make_arch_cladding_material(
            f"{pfx}_concrete_dark", "concrete_brutalist",
            tint=(0.24, 0.29, 0.37) if not twilight else (0.14, 0.19, 0.27),
            metallic=0.02, rough_lo=0.46, rough_hi=0.88, rough_bias=0.04,
            scan_scale=0.38, bump_strength=0.84, panel_scale=0.12,
            panel_seam_strength=0.55, panel_var=0.08, frost_amount=frost * 0.75,
            grime_amount=0.38, wet_bias=wet * 1.2,
        ),
        "mc6_brushed_champagne": _make_arch_cladding_material(
            f"{pfx}_brushed_champagne", "brushed_titanium",
            tint=(0.82, 0.80, 0.72),
            metallic=0.94, rough_lo=0.16, rough_hi=0.36, rough_bias=-0.16,
            scan_scale=0.75, bump_strength=0.36, panel_scale=0.30,
            panel_seam_strength=0.18, panel_var=0.03, frost_amount=0.0,
            grime_amount=0.12, wet_bias=0.0,
        ),
        "mc6_dark_terrazzo": _make_arch_cladding_material(
            f"{pfx}_dark_terrazzo", "concrete_brutalist",
            tint=(0.14, 0.17, 0.22),
            metallic=0.10, rough_lo=0.18, rough_hi=0.44, rough_bias=-0.22,
            scan_scale=0.55, bump_strength=0.38, panel_scale=0.18,
            panel_seam_strength=0.45, panel_var=0.04, frost_amount=frost * 0.25,
            grime_amount=0.16, wet_bias=wet,
        ),
        "mc6_glass_curtain": curtain_spandrel,
        "mc6_glass_atrium": atrium_panel,
        "mc6_glass_clear": curtain_spandrel,
        "mc6_pad_deck": pbr.make_scifi_pad_material(
            f"{pfx}_pad_deck", climate="arctic", wealth=0.90 if not twilight else 0.80,
        ),
        "mc6_emi_cyan": pbr.get_emissive_material(f"{pfx}_emi_cyan", (0.16, 0.90, 1.00), strength=8.5 * emi),
        "mc6_emi_violet": pbr.get_emissive_material(f"{pfx}_emi_violet", (0.52, 0.42, 1.00), strength=9.5 * emi),
        "mc6_emi_gold": pbr.get_emissive_material(f"{pfx}_emi_gold", (1.00, 0.74, 0.34), strength=8.2 * emi),
        "mc6_emi_beacon": pbr.get_emissive_material(f"{pfx}_emi_beacon", (1.00, 0.12, 0.08), strength=16.0 * emi),
        "mc6_ui_screen": mk._make_atlas_material(
            f"{pfx}_ui_screen", mk.UI_ATLAS_PATH, emission_strength=3.6 * (1.35 if twilight else 1.0),
            roughness=0.12, base_mult=0.22,
        ),
        "mc6_signage_plate": mk._make_atlas_material(
            f"{pfx}_signage_plate", mk.SIGNAGE_ATLAS_PATH, emission_strength=2.2 * (1.45 if twilight else 0.85),
            roughness=0.22, base_mult=0.52,
        ),
        "mc6_curtain_window_dark": curtain_spandrel,
        "mc6_emi_atrium_cyan": atrium_panel,
        "mc6_dark_recess": dark_recess,
        "mc6_hazard_yellow": _make_arch_cladding_material(
            f"{pfx}_hazard_yellow", "painted_steel",
            tint=(0.86, 0.64, 0.12),
            metallic=0.26, rough_lo=0.38, rough_hi=0.72, rough_bias=0.04,
            scan_scale=0.65, bump_strength=0.68, panel_scale=0.28,
            panel_seam_strength=0.35, panel_var=0.05, frost_amount=frost * 0.25,
            grime_amount=0.36, wet_bias=wet,
        ),
        "mc6_corrugated_steel": _make_arch_cladding_material(
            f"{pfx}_corrugated_steel", "corrugated_rust",
            tint=(0.38, 0.42, 0.48) if not twilight else (0.24, 0.28, 0.34),
            metallic=0.60, rough_lo=0.40, rough_hi=0.82, rough_bias=0.04,
            scan_scale=0.72, bump_strength=0.92, panel_scale=0.26,
            panel_seam_strength=0.30, panel_var=0.08, frost_amount=frost * 0.45,
            grime_amount=0.42, wet_bias=wet,
        ),
    }


# ---------------------------------------------------------------------------
# 2D Sculptural Profiles & Bespoke Architectural CAD Builder (`MegaBuilderV6`)
# ---------------------------------------------------------------------------
def _rot_mat(rot: tuple[float, float, float]) -> Matrix:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


def rounded_rect_pts(wx: float, wy: float, r: float, corner_segs: int = 10) -> list[tuple[float, float]]:
    hx, hy = wx * 0.5, wy * 0.5
    rr = min(r, hx * 0.85, hy * 0.85)
    if rr <= 1e-4:
        return [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    corners = [
        (hx - rr, -hy + rr, -math.pi * 0.5, 0.0),
        (hx - rr,  hy - rr,  0.0,           math.pi * 0.5),
        (-hx + rr, hy - rr,  math.pi * 0.5, math.pi),
        (-hx + rr, -hy + rr, math.pi,       1.5 * math.pi),
    ]
    pts: list[tuple[float, float]] = []
    for cx, cy, a0, a1 in corners:
        for i in range(corner_segs + 1):
            a = a0 + (a1 - a0) * (i / corner_segs)
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    return pts


def chamfer_rect_pts(wx: float, wy: float, c: float) -> list[tuple[float, float]]:
    hx, hy = wx * 0.5, wy * 0.5
    cc = min(c, hx * 0.85, hy * 0.85)
    return [
        (-hx + cc, -hy), (hx - cc, -hy), (hx, -hy + cc), (hx, hy - cc),
        (hx - cc, hy), (-hx + cc, hy), (-hx, hy - cc), (-hx, -hy + cc),
    ]


def airfoil_pts(length_x: float, thick_y: float, n_segs: int = 56) -> list[tuple[float, float]]:
    """Sleek aerodynamic New Babbage teardrop/elliptical blade profile."""
    pts: list[tuple[float, float]] = []
    a = length_x * 0.5
    b = thick_y * 0.5
    for i in range(n_segs):
        th = 2.0 * math.pi * i / n_segs
        ct = math.cos(th)
        st = math.sin(th)
        # Rounded blunt leading edge (-X) tapering cleanly to an aerodynamic trailing fin (+X)
        taper = 1.0 - 0.38 * max(0.0, ct) ** 1.30
        pts.append((ct * a, st * b * taper))
    return pts


class MegaBuilderV6:
    """Monumental hard-surface & sculptural architectural builder for Megacity v6."""

    def __init__(self, name: str):
        self.name = name
        self.buckets: dict[str, bmesh.types.BMesh] = {}
        self.uv_quads: list[tuple[list[tuple[float, float, float]], str, tuple[float, float, float, float]]] = []
        self._xform_stack: list[Matrix] = [Matrix.Identity(4)]

    @property
    def xform(self) -> Matrix:
        return self._xform_stack[-1]

    def push_xform(self, mat4: Matrix) -> None:
        self._xform_stack.append(self._xform_stack[-1] @ mat4)

    def pop_xform(self) -> None:
        if len(self._xform_stack) > 1:
            self._xform_stack.pop()

    def _bm(self, bucket: str) -> bmesh.types.BMesh:
        bm = self.buckets.get(bucket)
        if bm is None:
            bm = bmesh.new()
            self.buckets[bucket] = bm
        return bm

    def _tag(self, faces, mat: str) -> None:
        idx = MC6_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def _xf(self, m: Matrix) -> Matrix:
        return self.xform @ m

    # -- Core Primitives --

    def box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: str = "mc6_pearl_cladding",
        bucket: str = "shell",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        sx, sy, sz = size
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
        cut: float = 0.8,
        mat: str = "mc6_pearl_cladding",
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
        mat: str = "mc6_pearl_cladding",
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
        mat: str = "mc6_pearl_cladding",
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

    def loft_xy_layers(
        self,
        layers: list[tuple[float, list[tuple[float, float]]]],
        mat: str = "mc6_pearl_cladding",
        bucket: str = "smooth",
        cap_bottom: bool = True,
        cap_top: bool = True,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        rings = [[(x, y, z) for (x, y) in pts] for (z, pts) in layers]
        self.loft_sections(rings, mat=mat, bucket=bucket, cap_bottom=cap_bottom, cap_top=cap_top, center=center, rot=rot)

    def tapered_box(
        self,
        z0: float,
        z1: float,
        w0: tuple[float, float],
        w1: tuple[float, float],
        cut0: float = 0.0,
        cut1: float = 0.0,
        off0: tuple[float, float] = (0.0, 0.0),
        off1: tuple[float, float] = (0.0, 0.0),
        mat: str = "mc6_pearl_cladding",
        bucket: str = "mega",
    ) -> None:
        if cut0 > 1e-4 or cut1 > 1e-4:
            p0 = [(x + off0[0], y + off0[1]) for x, y in chamfer_rect_pts(w0[0], w0[1], max(0.05, cut0))]
            p1 = [(x + off1[0], y + off1[1]) for x, y in chamfer_rect_pts(w1[0], w1[1], max(0.05, cut1))]
        else:
            hx0, hy0 = w0[0] * 0.5, w0[1] * 0.5
            hx1, hy1 = w1[0] * 0.5, w1[1] * 0.5
            p0 = [(-hx0 + off0[0], -hy0 + off0[1]), (hx0 + off0[0], -hy0 + off0[1]),
                  (hx0 + off0[0],  hy0 + off0[1]), (-hx0 + off0[0],  hy0 + off0[1])]
            p1 = [(-hx1 + off1[0], -hy1 + off1[1]), (hx1 + off1[0], -hy1 + off1[1]),
                  (hx1 + off1[0],  hy1 + off1[1]), (-hx1 + off1[0],  hy1 + off1[1])]
        self.loft_xy_layers([(z0, p0), (z1, p1)], mat=mat, bucket=bucket)

    def cylinder(
        self,
        center: tuple[float, float, float],
        radius: float,
        height: float,
        mat: str = "mc6_gunmetal_mech",
        segs: int = 28,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        r_top: float | None = None,
        cap_ends: bool = True,
    ) -> None:
        if radius <= 1e-4 or height <= 1e-4:
            return
        bm = self._bm(bucket)
        rt = radius if r_top is None else max(1e-4, r_top)
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        res = bmesh.ops.create_cone(
            bm, cap_ends=cap_ends, cap_tris=False, segments=segs,
            radius1=radius, radius2=rt, depth=height, matrix=m,
        )
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def ring(
        self,
        center: tuple[float, float, float],
        r_out: float,
        r_in: float,
        height: float,
        mat: str = "mc6_pearl_cladding",
        segs: int = 44,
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
            ib.append(bm.verts.new(m @ Vector((ca * r_in,  sa * r_in,  -hz))))
            it.append(bm.verts.new(m @ Vector((ca * r_in,  sa * r_in,  +hz))))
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
        mat: str = "mc6_gunmetal_mech",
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
        mat: str = "mc6_gunmetal_mech",
        segs: int = 16,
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
        mat: str = "mc6_pearl_cladding",
        u_segs: int = 36,
        v_segs: int = 20,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        bm = self._bm(bucket)
        rx, ry, rz = (radius, radius, radius) if isinstance(radius, (int, float)) else radius
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot) @ Matrix.Diagonal((rx, ry, rz, 1.0)))
        res = bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=1.0, matrix=m)
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def lathe(
        self,
        profile_rz: list[tuple[float, float]],
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        segs: int = 24,
        mat: str = "mc6_gunmetal_mech",
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        closed: bool = True,
    ) -> None:
        if len(profile_rz) < 2:
            return
        rings: list[list[tuple[float, float, float]]] = []
        for r, z in profile_rz:
            rr = max(1e-4, float(r))
            rings.append([(math.cos(2.0 * math.pi * i / segs) * rr, math.sin(2.0 * math.pi * i / segs) * rr, float(z)) for i in range(segs)])
        self.loft_sections(rings, mat=mat, bucket=bucket, cap_bottom=closed, cap_top=closed, center=center, rot=rot)

    def sweep_polyline(
        self,
        pts: list[Vector],
        radius: float,
        ring_segs: int = 12,
        mat: str = "mc6_gunmetal_mech",
        bucket: str = "smooth",
        cap_ends: bool = True,
    ) -> None:
        if len(pts) < 2 or radius <= 1e-4:
            return
        vs = [Vector(p) for p in pts]
        rings: list[list[tuple[float, float, float]]] = []
        for i, p in enumerate(vs):
            if i == 0:
                tang = (vs[1] - vs[0]).normalized()
            elif i == len(vs) - 1:
                tang = (vs[-1] - vs[-2]).normalized()
            else:
                d = vs[i + 1] - vs[i - 1]
                tang = d.normalized() if d.length > 1e-6 else (vs[i] - vs[i - 1]).normalized()
            up = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.92 else Vector((1.0, 0.0, 0.0))
            x_ax = up.cross(tang).normalized()
            y_ax = tang.cross(x_ax).normalized()
            ring = []
            for k in range(ring_segs):
                a = 2.0 * math.pi * k / ring_segs
                pt = p + (x_ax * math.cos(a) + y_ax * math.sin(a)) * radius
                ring.append((float(pt.x), float(pt.y), float(pt.z)))
            rings.append(ring)
        self.loft_sections(rings, mat=mat, bucket=bucket, cap_bottom=cap_ends, cap_top=cap_ends)

    def contoured_cushion(
        self,
        center: tuple[float, float, float],
        width: float,
        depth: float,
        thick: float,
        bolster_h: float = 0.026,
        curve_y: float = 0.018,
        nx: int = 12,
        ny: int = 12,
        mat: str = "mc6_steel_blue",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        self.chamfer_box(center, (width, depth, thick + bolster_h), cut=min(width, depth, thick) * 0.22, mat=mat, bucket="smooth", rot=rot)

    def sweep_rib(
        self,
        pts: list[tuple[float, float, float]],
        width: float,
        depth: float,
        mat: str = "mc6_pearl_cladding",
        bucket: str = "shell",
        axis_ref: tuple[float, float, float] = (0.0, 1.0, 0.0),
    ) -> None:
        if len(pts) < 2:
            return
        vs = [Vector(p) for p in pts]
        ref = Vector(axis_ref).normalized()
        rings: list[list[tuple[float, float, float]]] = []
        hw, hd = width * 0.5, depth * 0.5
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
            side = side.normalized()
            up = tang.cross(side).normalized()
            c = min(hw, hd) * 0.28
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

    # -- 3D Recessed Architectural Panel Seams, Louvers, Rails & Rooftop Equipment Wells --

    def panel_seam_grid(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        facing: str = "-Y",
        n_cols: int = 4,
        n_rows: int = 5,
        seam_w: float = 0.24,
        seam_d: float = 0.22,
        mat: str = "mc6_gunmetal_mech",
        trim_mat: str = "mc6_pearl_trim",
    ) -> None:
        """Adds crisp real 3D architectural panel expansion-seam channels & micro-frames on large facades."""
        cx, cy, cz = center
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
        self.push_xform(Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(rot_z, 4, "Z"))
        # Horizontal expansion channels
        for r in range(1, n_rows):
            rz = -height * 0.5 + height * (r / n_rows)
            self.box((0.0, -seam_d * 0.4, rz), (width, seam_d, seam_w), mat, bucket="detail")
            self.box((0.0, -seam_d * 0.25, rz + seam_w * 0.72), (width, seam_d * 0.7, seam_w * 0.45), trim_mat, bucket="detail")
        # Vertical expansion channels
        for c in range(1, n_cols):
            rx = -width * 0.5 + width * (c / n_cols)
            self.box((rx, -seam_d * 0.35, 0.0), (seam_w * 0.85, seam_d, height), mat, bucket="detail")
        self.pop_xform()

    def louver_bank(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        depth: float = 0.90,
        n_blades: int = 8,
        facing: str = "-Y",
        mat: str = "mc6_gunmetal_mech",
        frame_mat: str = "mc6_slate_armor",
    ) -> None:
        cx, cy, cz = center
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
        self.push_xform(Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(rot_z, 4, "Z"))
        self.box((0.0, depth * 0.25, 0.0), (width, depth * 0.5, height), frame_mat, bucket="frame")
        for sx in (-width * 0.48, width * 0.48):
            self.box((sx, 0.0, 0.0), (max(0.18, width * 0.05), depth, height), frame_mat, bucket="detail")
        for sz in (-height * 0.48, height * 0.48):
            self.box((0.0, 0.0, sz), (width, depth, max(0.18, height * 0.05)), frame_mat, bucket="detail")
        for i in range(n_blades):
            t = (i + 0.5) / n_blades - 0.5
            bz = t * height * 0.86
            self.box((0.0, -depth * 0.16, bz), (width * 0.90, depth * 0.62, max(0.08, height / (n_blades * 3.0))),
                     mat, bucket="detail", rot=(math.radians(24.0), 0.0, 0.0))
        self.pop_xform()

    def safety_rail_run(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        height: float = 1.15,
        post_step: float = 3.2,
        mat_post: str = "mc6_gunmetal_mech",
        mat_rail: str = "mc6_pearl_trim",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 0.5:
            return
        n_posts = max(2, int(round(L / post_step)) + 1)
        for i in range(n_posts):
            p = v0 + (v1 - v0) * (i / (n_posts - 1))
            self.box((p.x, p.y, p.z + height * 0.5), (0.12, 0.12, height), mat_post, bucket="detail")
        self.tube((v0.x, v0.y, v0.z + height), (v1.x, v1.y, v1.z + height), 0.045, mat_rail, segs=8, bucket="smooth")
        self.tube((v0.x, v0.y, v0.z + height * 0.52), (v1.x, v1.y, v1.z + height * 0.52), 0.032, mat_post, segs=8, bucket="smooth")

    def rooftop_mech_well(
        self,
        center: tuple[float, float, float],
        wx: float,
        wy: float,
        z_floor: float,
        *,
        radome: bool = True,
        n_coolers: int = 4,
        rails: bool = True,
    ) -> None:
        """Detailed recessed aerospace rooftop mechanical courtyard: chillers, piping, radome, penthouse & safety rails."""
        cx, cy, _ = center
        self.push_xform(Matrix.Translation(Vector((cx, cy, z_floor))))
        # Dark non-slip equipment floor slab
        self.box((0.0, 0.0, 0.12), (wx, wy, 0.24), "mc6_concrete_dark", bucket="frame")
        # Twin chiller / HVAC condenser units with circular fan shrouds & blades
        for i in range(n_coolers):
            fx = -wx * 0.34 + (wx * 0.68) * (i / max(1, n_coolers - 1))
            fy = -wy * 0.16
            cw = min(wx * 0.19, 6.2)
            cd = min(wy * 0.36, 5.2)
            ch = min(3.4, cw * 0.56)
            self.chamfer_box((fx, fy, ch * 0.5 + 0.2), (cw, cd, ch), cut=0.25, mat="mc6_gunmetal_mech", bucket="frame")
            self.ring((fx, fy, ch + 0.45), min(cw, cd) * 0.36, min(cw, cd) * 0.24, 0.52, "mc6_pearl_trim", segs=22, bucket="detail")
            self.cylinder((fx, fy, ch + 0.36), min(cw, cd) * 0.10, 0.42, "mc6_slate_armor", segs=12, bucket="smooth")
            for bi in range(4):
                ba = bi * math.pi * 0.5
                self.box((fx + math.cos(ba) * min(cw, cd) * 0.16, fy + math.sin(ba) * min(cw, cd) * 0.16, ch + 0.36),
                         (min(cw, cd) * 0.24, 0.16, 0.08), "mc6_gunmetal_mech", bucket="detail", rot=(0.0, 0.0, ba))
        # Pressurized flanged coolant header pipes
        self.tube((-wx * 0.38, wy * 0.18, 1.45), (wx * 0.38, wy * 0.18, 1.45), 0.40, "mc6_pearl_trim", segs=14, bucket="smooth")
        self.tube((-wx * 0.38, wy * 0.26, 0.98), (wx * 0.38, wy * 0.26, 0.98), 0.26, "mc6_brushed_champagne", segs=12, bucket="smooth")
        for fi in range(6):
            fx = -wx * 0.35 + (wx * 0.70) * (fi / 5.0)
            self.ring((fx, wy * 0.18, 1.45), 0.60, 0.38, 0.24, "mc6_slate_armor", segs=14, bucket="detail", rot=(0.0, math.pi * 0.5, 0.0))
        # Small mechanical elevator penthouse on left rear
        pw, pd, ph = min(wx * 0.24, 8.5), min(wy * 0.28, 6.2), min(4.2, wy * 0.26)
        self.chamfer_box((-wx * 0.28, wy * 0.22, ph * 0.5 + 0.2), (pw, pd, ph), cut=0.45, mat="mc6_pearl_cladding", bucket="shell")
        self.louver_bank((-wx * 0.28, wy * 0.22 - pd * 0.51, ph * 0.55), pw * 0.68, ph * 0.55, depth=0.45, n_blades=5, facing="-Y")
        if radome:
            rx = wx * 0.28
            ry = wy * 0.22
            rr = min(wx * 0.13, wy * 0.22, 3.6)
            self.cylinder((rx, ry, rr * 0.45 + 0.2), rr * 0.72, rr * 0.9, "mc6_slate_armor", segs=20, bucket="smooth", r_top=rr * 0.55)
            self.sphere((rx, ry, rr * 1.15 + 0.2), rr * 0.84, "mc6_pearl_cladding", u_segs=26, v_segs=14, bucket="smooth")
            self.ring((rx, ry, rr * 0.85 + 0.2), rr * 0.88, rr * 0.74, 0.30, "mc6_brushed_champagne", segs=22, bucket="detail")
        if rails and wx >= 16.0 and wy >= 10.0:
            hx, hy = wx * 0.46, wy * 0.46
            self.safety_rail_run((-hx, -hy, 0.24), (hx, -hy, 0.24))
            self.safety_rail_run((hx, -hy, 0.24), (hx, hy, 0.24))
            self.safety_rail_run((hx, hy, 0.24), (-hx, hy, 0.24))
            self.safety_rail_run((-hx, hy, 0.24), (-hx, -hy, 0.24))
        self.pop_xform()

    def truss_span(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        height: float,
        width: float,
        n_bays: int = 8,
        chord_r: float = 0.28,
        mat: str = "mc6_gunmetal_mech",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        L = axis.length
        if L < 1e-3:
            return
        u = axis.normalized()
        side = u.cross(Vector((0.0, 0.0, 1.0)))
        if side.length < 1e-3:
            side = Vector((1.0, 0.0, 0.0))
        side = side.normalized()
        up = side.cross(u).normalized()

        hw, hh = width * 0.5, height * 0.5
        for sy in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                off = side * (sy * hw) + up * (sz * hh)
                self.tube(tuple(v0 + off), tuple(v1 + off), chord_r, mat, segs=10, bucket="smooth")
        for i in range(n_bays):
            t0 = i / n_bays
            t1 = (i + 1) / n_bays
            c0 = v0 + (v1 - v0) * t0
            c1 = v0 + (v1 - v0) * t1
            for sy in (-1.0, 1.0):
                s_off = side * (sy * hw)
                p_b0 = c0 + s_off - up * hh
                p_t0 = c0 + s_off + up * hh
                p_b1 = c1 + s_off - up * hh
                p_t1 = c1 + s_off + up * hh
                self.tube(tuple(p_b0), tuple(p_t0), chord_r * 0.68, mat, segs=8, bucket="smooth")
                if i % 2 == 0:
                    self.tube(tuple(p_b0), tuple(p_t1), chord_r * 0.72, mat, segs=8, bucket="smooth")
                else:
                    self.tube(tuple(p_t0), tuple(p_b1), chord_r * 0.72, mat, segs=8, bucket="smooth")
            self.tube(tuple(c0 - side * hw - up * hh), tuple(c0 + side * hw - up * hh), chord_r * 0.65, mat, segs=8, bucket="smooth")

    def pad_deck_quad(self, center: tuple[float, float, float], size: float, mat: str = "mc6_pad_deck") -> None:
        cx, cy, cz = center
        hs = size * 0.5
        pts = [
            tuple(self.xform @ Vector((cx - hs, cy - hs, cz))),
            tuple(self.xform @ Vector((cx + hs, cy - hs, cz))),
            tuple(self.xform @ Vector((cx + hs, cy + hs, cz))),
            tuple(self.xform @ Vector((cx - hs, cy + hs, cz))),
        ]
        self.uv_quads.append((pts, mat, (0.0, 0.0, 1.0, 1.0)))

    def atlas_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        *,
        atlas: str = "signage",
        region: str = "sector_07_transit",
        facing: str = "-Y",
        tilt_x: float = 0.0,
        yaw_z: float = 0.0,
        roll_y: float = 0.0,
    ) -> None:
        hw, hh = width * 0.5, height * 0.5
        local_pts = [
            Vector((-hw, 0.0, -hh)),
            Vector((+hw, 0.0, -hh)),
            Vector((+hw, 0.0, +hh)),
            Vector((-hw, 0.0, +hh)),
        ]
        base_yaw = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}.get(facing, 0.0)
        if facing == "+Z":
            rot_m = Euler((-math.pi * 0.5 + tilt_x, roll_y, yaw_z), "XYZ").to_matrix()
        else:
            rot_m = Euler((tilt_x, roll_y, base_yaw + yaw_z), "XYZ").to_matrix()
        c = Vector(center)
        pts = [tuple(self.xform @ (c + (rot_m @ p))) for p in local_pts]
        if atlas == "ui":
            uv_rect = mk.get_ui_tile_uv(region)
            mat = "mc6_ui_screen"
        else:
            uv_rect = mk.get_signage_uv(region)
            mat = "mc6_signage_plate"
        self.uv_quads.append((pts, mat, uv_rect))

    def comms_spire(
        self,
        base: tuple[float, float, float],
        height: float,
        r_base: float = 0.85,
        mat: str = "mc6_pearl_trim",
        beacon: bool = True,
    ) -> None:
        bx, by, bz = base
        self.cylinder((bx, by, bz + height * 0.14), r_base, height * 0.28, mat, segs=20, bucket="smooth", r_top=r_base * 0.60)
        self.cylinder((bx, by, bz + height * 0.48), r_base * 0.54, height * 0.42, "mc6_gunmetal_mech", segs=18, bucket="smooth", r_top=r_base * 0.26)
        self.cylinder((bx, by, bz + height * 0.84), r_base * 0.22, height * 0.32, "mc6_pearl_trim", segs=14, bucket="smooth", r_top=r_base * 0.06)
        for frac, rad in ((0.28, r_base * 0.95), (0.48, r_base * 0.72), (0.66, r_base * 0.52), (0.82, r_base * 0.34)):
            self.ring((bx, by, bz + height * frac), rad, rad * 0.62, max(0.32, height * 0.016), "mc6_gunmetal_mech", segs=18, bucket="detail")
        for frac, span in ((0.38, r_base * 3.4), (0.58, r_base * 2.5), (0.74, r_base * 1.8)):
            z = bz + height * frac
            self.box((bx, by, z), (span, r_base * 0.22, r_base * 0.22), "mc6_gunmetal_mech", bucket="detail")
            self.box((bx, by, z), (r_base * 0.22, span * 0.72, r_base * 0.22), "mc6_gunmetal_mech", bucket="detail")
        if beacon:
            self.sphere((bx, by, bz + height + r_base * 0.35), max(0.38, r_base * 0.42), "mc6_emi_beacon", u_segs=14, v_segs=10, bucket="raw")

    # -- Safe Blender 5.2.1 Finalization (Save -> Clear -> Rebuild -> Remap Material Indices!) --

    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for sk in MC6_SLOTS:
            mesh.materials.append(mats[sk])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = MEGA_BUCKETS.get(bucket, MEGA_BUCKETS["plate"])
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
                    lp[uv_layer].uv = (co.x * 0.12, co.y * 0.12)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * 0.12, co.z * 0.12)
                else:
                    lp[uv_layer].uv = (co.x * 0.12, co.z * 0.12)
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
                f.material_index = MC6_SLOT_IDX[mat]
                for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_uvquads")
        bm.to_mesh(mesh)
        bm.free()
        for sk in MC6_SLOTS:
            mesh.materials.append(mats[sk])
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def sanitize_opaque_nanite_slots(self) -> int:
        """Remaps any residual glass slots onto 100% opaque Nanite-safe slots."""
        remap = {
            MC6_SLOT_IDX["mc6_glass_curtain"]: MC6_SLOT_IDX["mc6_curtain_window_dark"],
            MC6_SLOT_IDX["mc6_glass_atrium"]: MC6_SLOT_IDX["mc6_emi_atrium_cyan"],
            MC6_SLOT_IDX["mc6_glass_clear"]: MC6_SLOT_IDX["mc6_curtain_window_dark"],
        }
        count = 0
        for bm in self.buckets.values():
            for f in bm.faces:
                if f.material_index in remap:
                    f.material_index = remap[f.material_index]
                    count += 1
        return count

    def finish(self, mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
        self.sanitize_opaque_nanite_slots()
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
            raise RuntimeError(f"MegaBuilderV6 '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1:
            bpy.ops.object.join()

        joined = bpy.context.view_layer.objects.active
        mesh = joined.data

        # SAFE Blender 5.2.1 material slot compaction (save -> clear -> rebuild -> remap!)
        orig_idx = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_idx)
        used = sorted(set(orig_idx))
        remap = {old_i: new_i for new_i, old_i in enumerate(used)}
        slot_keys = [MC6_SLOTS[i] for i in used]

        mesh.materials.clear()
        for sk in slot_keys:
            mesh.materials.append(mats[sk])
        mesh.polygons.foreach_set("material_index", [remap[i] for i in orig_idx])
        mesh["mc6_slot_keys"] = json.dumps(slot_keys)

        old = bpy.data.meshes.get(self.name)
        if old is not None and old != mesh:
            old.name = f"{self.name}_old"
        mesh.name = self.name
        mesh.use_fake_user = True
        mesh.calc_loop_triangles()

        bpy.data.objects.remove(joined, do_unlink=True)
        return mesh


# ===========================================================================
# WAVE 6E TIER-3 STRATIFIED PORT MERIDIAN STREET-LEVEL & UTILITY HELPERS
# (100% Opaque Nanite-Safe — ZERO translucent glass, strict bbox parity!)
# ===========================================================================

def _mc6_adapter(b: Any, tier: str = "mid_tier") -> t3.Tier3Adapter:
    if tier == "working_class":
        pal = MC6_T3_WORKING_PALETTE
    elif tier == "upscale":
        pal = MC6_T3_UPSCALE_PALETTE
    else:
        pal = MC6_T3_MID_PALETTE
    return t3.Tier3Adapter(b, palette=pal)


def _mc6_dress_street_portal_bay(
    b: Any,
    *,
    x: float,
    y_wall: float,
    z_floor: float = 0.0,
    facing: str = "-Y",
    door_w: float = 4.2,
    door_h: float = 3.6,
    tier: str = "mid_tier",
    mfd_tile: str = "nav_starchart",
) -> None:
    """Grounded 0..8m eye-level street portal with recessed jambs, sliding track, canopy,
    keypad access, recessed MFD directory, grated entry drain & perimeter bollards."""
    a = _mc6_adapter(b, tier)
    rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
    b.push_xform(Matrix.Translation(Vector((x, y_wall, z_floor))) @ Matrix.Rotation(rot_z, 4, "Z"))
    # Recessed dark portal frame & sliding door track (tucked cleanly into wall so outer footprint never grows!)
    frame_m = "mc6_pearl_trim" if tier == "upscale" else "mc6_gunmetal_mech"
    b.box((0.0, +0.35, door_h * 0.5), (door_w, 0.24, door_h), "mc6_dark_recess", bucket="raw")
    b.box((0.0, +0.26, door_h * 0.52), (door_w - 0.8, 0.10, door_h - 0.7), "mc6_emi_gold" if tier != "working_class" else "mc6_curtain_window_dark", bucket="raw")
    for sx in (-1.0, +1.0):
        b.box((sx * (door_w * 0.5 + 0.18), +0.18, door_h * 0.5), (0.36, 0.44, door_h + 0.2), frame_m, bucket="frame")
    b.box((0.0, +0.18, door_h + 0.22), (door_w + 0.72, 0.52, 0.44), frame_m, bucket="plate")
    t3.add_sliding_door_track_and_seal(a, center=(0.0, +0.12, door_h + 0.02), length=door_w - 0.12, track_w=0.14, track_h=0.14, is_overhead=True)
    # Canopy soffit awning + tension struts (strictly shallow <= 0.85m so stays inside plinth skirt!)
    b.chamfer_box((0.0, -0.22, door_h + 0.58), (door_w + 1.2, 0.78, 0.22), cut=0.06, mat="mc6_slate_armor", bucket="plate")
    b.box((0.0, -0.45, door_h + 0.46), (door_w + 0.6, 0.14, 0.08), "mc6_emi_cyan" if tier == "upscale" else "mc6_emi_gold", bucket="raw")
    for sx in (-1.0, +1.0):
        t3.add_awning_tension_strut_and_grommet(a, p_wall=(sx * (door_w * 0.46), +0.10, door_h + 1.45), p_edge=(sx * (door_w * 0.46), -0.52, door_h + 0.66), strut_r=0.028)
    # Threshold grated drainage trench + flanking keypad & recessed MFD directory screen
    t3.add_grated_trench_frame(a, center=(0.0, -0.28, 0.04), length=door_w + 0.4, width=0.68, depth=0.08, bar_pitch=0.16)
    t3.add_keypad_access_terminal(a, center=(door_w * 0.5 + 0.56, +0.02, 1.38), width=0.26, height=0.40, depth=0.09, status_mat="emi_cyan")
    t3.add_recessed_mfd_bezel_screen(a, center=(-door_w * 0.5 - 0.82, +0.02, 1.62), width=0.82, height=0.58, depth=0.10, tile=mfd_tile, led_mat="emi_cyan")
    # Grounded pedestrian safety bollards flanking entry (leaving doorway 100% open!)
    for sx in (-1.0, +1.0):
        bx = sx * (door_w * 0.5 + 0.95)
        b.cylinder((bx, -0.42, 0.46), 0.14, 0.92, "mc6_slate_armor", segs=12, bucket="mech")
        b.ring((bx, -0.42, 0.82), 0.155, 0.135, 0.09, "mc6_emi_cyan" if tier != "working_class" else "mc6_hazard_yellow", segs=12, bucket="raw")
    b.pop_xform()


def _mc6_dress_utility_alley_wall(
    b: Any,
    *,
    x: float,
    y_wall: float,
    z_floor: float = 0.0,
    facing: str = "+Y",
    span_w: float = 12.0,
    tier: str = "working_class",
) -> None:
    """Working-class Port Meridian lower-street utility alley & service bay hardware (0..6 m):
    corrugated service door w/ hinges & latch, exposed conduit manifold & handwheel shutoff,
    angled HVAC louver grille, electrical breaker cabinet, cable gland junction box & hose loom."""
    a = _mc6_adapter(b, "working_class")
    rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
    b.push_xform(Matrix.Translation(Vector((x, y_wall, z_floor))) @ Matrix.Rotation(rot_z, 4, "Z"))
    # Corrugated metal utility service door + heavy hinge knuckles & compression latch
    t3.add_corrugated_ribbed_sheet_panel(a, center=(-span_w * 0.28, +0.02, 1.45), width=2.2, height=2.6, depth=0.10, ribs=7, sheet_mat="hull")
    for hz in (0.65, 2.25):
        t3.add_hinge_knuckle_pin(a, center=(-span_w * 0.28 - 1.05, -0.02, hz), length=0.28, leaf_w=0.10, leaf_t=0.024)
    t3.add_compression_latch_handle(a, center=(-span_w * 0.28 + 0.88, -0.04, 1.18), width=0.18, height=0.24, depth=0.06)
    # Recessed exhaust louver grille + exposed coolant pipe elbow manifold + handwheel valve
    t3.add_angled_louver_vent_grille(a, center=(0.0, +0.02, 2.65), width=2.6, height=1.35, depth=0.18, blade_count=6, plenum_mat="dark")
    t3.add_flanged_pipe_elbow_manifold(a, center=(span_w * 0.24, -0.18, 1.55), pipe_r=0.16, bend_r=0.30, angle_deg=90.0, pipe_mat="gunmetal")
    t3.add_rotary_handwheel_valve(a, center=(span_w * 0.24, -0.34, 1.62), radius=0.22, rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="hazard")
    # Electrical toggle breaker cabinet, cable gland junction box & braided utility hose loom
    t3.add_industrial_toggle_breaker_panel(a, center=(span_w * 0.36, +0.01, 1.58), width=0.62, height=0.76, depth=0.12, cols=4, rows=2)
    t3.add_cable_gland_junction_box(a, center=(span_w * 0.36 + 0.85, +0.01, 1.52), width=0.46, height=0.56, depth=0.12)
    t3.add_braided_hose_loom(
        a,
        p0=(-span_w * 0.14, -0.04, 0.72),
        p1=(-span_w * 0.04, -0.16, 1.18),
        p2=(+span_w * 0.08, -0.16, 1.18),
        p3=(+span_w * 0.18, -0.04, 0.72),
        radius=0.048,
        strands=3,
        n_clamps=4,
    )
    # Architectural drip coping cap & warning strobe above service bay
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -0.04, 3.85), length=min(span_w * 0.88, 10.5), width=0.28, height=0.16, joints=4)
    t3.add_fresnel_strobe_beacon(a, center=(-span_w * 0.28, -0.08, 3.96), radius=0.12, height=0.24, emitter_mat="emi_amber")
    b.pop_xform()


# ===========================================================================
# THE 13 BESPOKE HAND-CRAFTED NEW BABBAGE / PORT MERIDIAN ARCHITECTURE MODULES
# (100% AAA Tier-3 Nanite — ZERO translucent glass!)
# ===========================================================================

# 1. `mc6_aspire_loop_arch_420m` — SINGLE Iconic Aspire-Grand White Loop-Arch Mega-Tower!
def build_mc6_aspire_loop_arch_420m(b: MegaBuilderV6) -> None:
    """Unique 420 m Aspire-Grand-inspired White Loop-Arch Mega-Tower with sculpted beveled
    carapace, 3D recessed panel seam channels, luminous opaque atrium void, forehead medallion & Tier-3 street portals!"""
    a = _mc6_adapter(b, "upscale")
    # Sweeping snow-drifted civic arrival plinth & cantilevered pedestrian forecourt deck
    b.loft_xy_layers([
        (-26.0, rounded_rect_pts(156.0, 96.0, 20.0, 12)),
        (  0.0, rounded_rect_pts(148.0, 88.0, 18.0, 12)),
        ( 28.0, rounded_rect_pts(134.0, 76.0, 15.0, 12)),
        ( 52.0, rounded_rect_pts(120.0, 66.0, 13.0, 12)),
    ], mat="mc6_pearl_cladding", bucket="smooth")
    # Sweeping elevated snow-topped central entry approach ramp projecting toward -Y
    b.tapered_box(-6.0, 48.0, (54.0, 78.0), (44.0, 66.0), cut0=8.0, cut1=6.5,
                  off0=(0.0, -56.0), off1=(0.0, -48.0), mat="mc6_pearl_cladding", bucket="mega")
    b.box((0.0, -56.0, 48.4), (30.0, 56.0, 0.8), "mc6_concrete_light", bucket="frame")
    for sx in (-17.5, 17.5):
        b.chamfer_box((sx, -56.0, 49.4), (2.4, 58.0, 1.8), cut=0.45, mat="mc6_pearl_trim", bucket="frame", axis="Y")
        b.box((sx, -56.0, 48.8), (0.4, 54.0, 0.45), "mc6_emi_cyan", bucket="raw")
        t3.add_architectural_coping_drip_trim(a, center=(sx, -56.0, 50.32), length=52.0, width=0.52, height=0.22, joints=8, rot=(0.0, 0.0, math.pi * 0.5))

    # Tier-3 grounded 0..8m street-level arrival portals & working service alleys tucked cleanly into plinth!
    for px in (-44.0, +44.0):
        _mc6_dress_street_portal_bay(b, x=px, y_wall=-43.4, z_floor=0.0, facing="-Y", door_w=4.6, door_h=3.8, tier="upscale", mfd_tile="nav_starchart")
        t3.add_gusset_bracket_rib(a, center=(px + 5.5, -43.0, 0.15), length=0.85, height=1.45, thick=0.14, flange_w=0.26, rot=(0.0, 0.0, -math.pi * 0.5))
    _mc6_dress_utility_alley_wall(b, x=-36.0, y_wall=+43.4, z_floor=0.0, facing="+Y", span_w=14.0)
    _mc6_dress_utility_alley_wall(b, x=+36.0, y_wall=+43.4, z_floor=0.0, facing="+Y", span_w=14.0)
    # Upper arrival forecourt concierge portal at Z = 48.8m + machined anchor flanges
    _mc6_dress_street_portal_bay(b, x=0.0, y_wall=-31.5, z_floor=48.8, facing="-Y", door_w=5.4, door_h=4.2, tier="upscale", mfd_tile="nav_starchart")
    for sx in (-12.0, +12.0):
        t3.add_machined_anchor_flange(a, center=(sx, -48.0, 48.8), outer_r=0.95, inner_r=0.45, height=0.22, bolt_count=8, gusset_count=4)

    # TWO COLOSSAL SCULPTED CURVED WHITE CARAPACE LEGS framing the colossal open vertical void (Z = 50..324m)
    n_steps = 18
    z_samples = [50.0 + (324.0 - 50.0) * (i / (n_steps - 1)) for i in range(n_steps)]
    for side in (-1.0, 1.0):
        outer_layers = []
        front_groove_layers = []
        side_seam_layers = []
        inner_atrium_layers = []
        for z in z_samples:
            t = (z - 50.0) / (324.0 - 50.0)
            cx = side * (42.0 - 10.5 * (t ** 1.18))
            wx = 35.5 - 6.5 * t
            wy = 60.0 - 12.0 * t
            pts = [(x + cx, y) for x, y in rounded_rect_pts(wx, wy, 8.2 - 1.8 * t, 10)]
            outer_layers.append((z, pts))
            gr_x = side * (abs(cx) + 2.6)
            gr_pts = [(x + gr_x, y) for x, y in rounded_rect_pts(5.0, wy + 1.6, 1.0, 6)]
            front_groove_layers.append((z, gr_pts))
            fl_x = side * (abs(cx) + wx * 0.49)
            fl_pts = [(x + fl_x, y) for x, y in rounded_rect_pts(2.4, wy * 0.42, 0.6, 6)]
            side_seam_layers.append((z, fl_pts))
            in_x = side * (abs(cx) - wx * 0.485)
            g_pts = [(x + in_x, y) for x, y in rounded_rect_pts(4.6, wy * 0.76, 1.4, 6)]
            inner_atrium_layers.append((z, g_pts))

        b.loft_xy_layers(outer_layers, mat="mc6_pearl_cladding", bucket="smooth")
        b.loft_xy_layers(front_groove_layers, mat="mc6_gunmetal_mech", bucket="smooth")
        b.loft_xy_layers(side_seam_layers, mat="mc6_slate_armor", bucket="smooth")
        b.loft_xy_layers(inner_atrium_layers, mat="mc6_emi_atrium_cyan", bucket="raw")

        for k in range(1, 9):
            tk = k / 9.0
            zk = 50.0 + tk * 274.0
            cx = side * (42.0 - 10.5 * (tk ** 1.18))
            wx = 35.5 - 6.5 * tk + 0.24
            wy = 60.0 - 12.0 * tk + 0.24
            ring_pts = [(x + cx, y) for x, y in rounded_rect_pts(wx, wy, 8.2 - 1.8 * tk, 10)]
            b.loft_xy_layers([(zk - 0.18, ring_pts), (zk + 0.18, ring_pts)], mat="mc6_slate_armor", bucket="smooth")

        haunch_xz = [
            (side * 25.0, 272.0),
            (side * 25.0, 322.0),
            (side *  4.0, 322.0),
            (side * 12.0, 316.0),
            (side * 19.0, 304.0),
            (side * 23.0, 286.0),
        ]
        b.extrude_poly(haunch_xz, 46.0, axis="Y", center=(0.0, 0.0, 0.0), mat="mc6_pearl_cladding", bucket="smooth")
        haunch_in_xz = [
            (side * 23.2, 285.0),
            (side * 19.2, 303.5),
            (side * 12.2, 315.5),
            (side *  4.0, 321.6),
            (side *  4.5, 319.8),
            (side * 13.0, 313.8),
            (side * 20.4, 301.8),
            (side * 24.4, 284.0),
        ]
        b.extrude_poly(haunch_in_xz, 46.8, axis="Y", center=(0.0, 0.0, 0.0), mat="mc6_slate_armor", bucket="smooth")

        for fy in (-1.0, 1.0):
            b.beam((side * 44.5, fy * 30.6, 56.0), (side * 34.0, fy * 24.4, 316.0), 0.65, 0.65, "mc6_emi_cyan", bucket="raw")

        for pz in (88.0, 128.0, 168.0, 208.0, 248.0, 286.0):
            t = (pz - 50.0) / 274.0
            in_x = side * ((42.0 - 10.5 * (t ** 1.18)) - (35.5 - 6.5 * t) * 0.50)
            wy = (60.0 - 12.0 * t) * 0.74
            b.chamfer_box((in_x, 0.0, pz), (4.8, wy, 2.2), cut=0.45, mat="mc6_pearl_trim", bucket="frame")
            b.box((in_x - side * 2.1, 0.0, pz - 1.2), (0.45, wy * 0.88, 0.42), "mc6_emi_cyan", bucket="raw")
            b.louver_bank((in_x - side * 1.4, 0.0, pz - 4.6), wy * 0.58, 4.6, depth=1.2, n_blades=5,
                          facing=("-X" if side > 0 else "+X"))

    # Glowing Stepped Luminous Ice-Teal Atrium Bridge Deck inside the void base (Z = 50..62m — 100% opaque!)
    b.chamfer_box((0.0, 0.0, 52.0), (60.0, 52.0, 7.2), cut=6.5, mat="mc6_pearl_cladding", bucket="shell")
    b.box((0.0, 0.0, 56.0), (48.0, 44.0, 1.2), "mc6_emi_atrium_cyan", bucket="raw")
    for gx in (-16.0, -8.0, 0.0, 8.0, 16.0):
        b.box((gx, 0.0, 56.7), (0.55, 43.0, 0.45), "mc6_pearl_trim", bucket="frame")
    for gy in (-14.0, -7.0, 0.0, 7.0, 14.0):
        b.box((0.0, gy, 56.7), (47.0, 0.55, 0.45), "mc6_pearl_trim", bucket="frame")
    for ly in (-22.2, 22.2):
        b.box((0.0, ly, 55.2), (48.0, 0.85, 0.75), "mc6_emi_cyan", bucket="raw")
    for ty in (-15.0, 0.0, 15.0):
        b.truss_span((-26.0, ty, 46.8), (26.0, ty, 46.8), height=2.8, width=3.4, n_bays=10, chord_r=0.28)
    for fy, fac in ((-1.0, "-Y"), (1.0, "+Y")):
        for lx in (-46.0, 46.0):
            b.louver_bank((lx, fy * 40.2, 18.0), 22.0, 8.2, depth=1.5, n_blades=7, facing=fac)

    # COLOSSAL UNIFIED SCULPTED CROWN ARCH (Z = 316..390m)
    crown_layers = [
        (316.0, rounded_rect_pts(94.0, 49.0, 13.0, 12)),
        (336.0, rounded_rect_pts(91.0, 47.5, 12.8, 12)),
        (356.0, rounded_rect_pts(85.0, 44.5, 12.2, 12)),
        (376.0, rounded_rect_pts(76.0, 40.0, 11.2, 12)),
        (390.0, rounded_rect_pts(64.0, 34.5,  9.5, 12)),
    ]
    b.loft_xy_layers(crown_layers, mat="mc6_pearl_cladding", bucket="smooth")
    for sy in (-1.0, 1.0):
        b.box((0.0, sy * 23.2, 342.0), (42.0, 0.85, 1.2), "mc6_gunmetal_mech", bucket="frame")
        b.beam((-22.0, sy * 23.0, 342.0), (-30.0, sy * 20.5, 378.0), 1.1, 0.9, "mc6_gunmetal_mech", bucket="frame")
        b.beam(( 22.0, sy * 23.0, 342.0), ( 30.0, sy * 20.5, 378.0), 1.1, 0.9, "mc6_gunmetal_mech", bucket="frame")

    b.loft_xy_layers([
        (388.0, chamfer_rect_pts(52.0, 27.0, 6.5)),
        (394.0, chamfer_rect_pts(48.0, 24.0, 6.0)),
    ], mat="mc6_slate_armor", bucket="shell")
    b.box((0.0, 0.0, 394.4), (40.0, 19.0, 0.8), "mc6_curtain_window_dark", bucket="raw")
    b.rooftop_mech_well((0.0, 0.0, 0.0), 34.0, 15.0, 394.4, radome=True, n_coolers=3, rails=True)

    for sy in (-1.0, 1.0):
        b.cylinder((0.0, sy * 21.8, 366.0), 6.8, 1.6, "mc6_slate_armor", segs=36, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((0.0, sy * 22.6, 366.0), 6.1, 4.9, 0.75, "mc6_brushed_champagne", segs=36, bucket="detail", rot=(math.pi * 0.5, 0.0, 0.0))
        b.cylinder((0.0, sy * 22.6, 366.0), 4.6, 0.55, "mc6_emi_cyan", segs=36, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
        for pi in range(4):
            pa = pi * math.pi * 0.5 + math.pi * 0.25
            b.cylinder((math.cos(pa) * 1.75, sy * 22.95, 366.0 + math.sin(pa) * 1.75), 1.05, 0.36, "mc6_pearl_cladding",
                       segs=16, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))

    b.comms_spire(( 26.5, -2.0, 382.0), height=50.0, r_base=1.65, mat="mc6_pearl_trim", beacon=True)
    b.comms_spire((-26.5,  2.0, 382.0), height=32.0, r_base=1.20, mat="mc6_gunmetal_mech", beacon=True)


# 2. `mc6_airfoil_blade_310m` — Sleek Dark Blue-Steel Curved Airfoil Blade Spire!
def build_mc6_airfoil_blade_310m(b: MegaBuilderV6) -> None:
    """310 m Sleek Dark Blue-Steel Curved Airfoil Blade Spire with 52 horizontal louver micro-ribs & Tier-3 street podium!"""
    a = _mc6_adapter(b, "upscale")
    # Grounded dark concrete & steel-blue stepped base plinth
    b.loft_xy_layers([
        (-24.0, airfoil_pts(64.0, 44.0, 48)),
        (  0.0, airfoil_pts(60.0, 41.0, 48)),
        ( 18.0, airfoil_pts(55.0, 37.5, 48)),
    ], mat="mc6_concrete_dark", bucket="smooth")
    # Tier-3 grounded 0..8m arrival security portal on -Y cheek & utility bay on +Y rear!
    _mc6_dress_street_portal_bay(b, x=-2.0, y_wall=-19.6, z_floor=0.0, facing="-Y", door_w=4.4, door_h=3.6, tier="upscale", mfd_tile="nav_starchart")
    _mc6_dress_utility_alley_wall(b, x=-2.0, y_wall=+19.6, z_floor=0.0, facing="+Y", span_w=12.0)
    for sx in (-12.0, +10.0):
        t3.add_recessed_hex_bolt_plate(a, center=(sx, -18.5, 2.2), width=0.82, height=0.62, thick=0.06, cols=3, rows=2, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_fresnel_strobe_beacon(a, center=(sx, -17.5, 18.05), radius=0.22, height=0.44, emitter_mat="emi_cyan")

    # Main Sweeping Aerodynamic Blue-Steel Airfoil Hull (24 rings x 56 segs)
    blade_layers = []
    for i in range(24):
        t = i / 23.0
        z = 16.0 + t * 276.0
        lx = 52.0 * (1.0 - 0.44 * (t ** 1.30))
        wy = 36.0 * (1.0 - 0.36 * (t ** 1.22))
        shift_x = -6.0 * (t ** 1.45)
        pts = [(x + shift_x, y) for x, y in airfoil_pts(lx, wy, 56)]
        blade_layers.append((z, pts))
    b.loft_xy_layers(blade_layers, mat="mc6_steel_blue", bucket="smooth")

    n_ribs = 52
    for i in range(1, n_ribs):
        t = i / float(n_ribs)
        z = 22.0 + t * 256.0
        lx = 52.0 * (1.0 - 0.44 * (t ** 1.30)) + 0.95
        wy = 36.0 * (1.0 - 0.36 * (t ** 1.22)) + 0.95
        shift_x = -6.0 * (t ** 1.45)
        pts = [(x + shift_x, y) for x, y in airfoil_pts(lx, wy, 44)]
        rib_mat = "mc6_gunmetal_mech" if (i % 5 != 0) else "mc6_slate_armor"
        rib_h = 0.28 if (i % 5 != 0) else 0.62
        b.loft_xy_layers([(z - rib_h, pts), (z + rib_h, pts)], mat=rib_mat, bucket="smooth")

    # Recessed sleek vertical opaque dark curtain spandrel observation slit (ZERO glass!)
    b.tapered_box(30.0, 274.0, (9.5, 4.8), (5.2, 3.2),
                  off0=(-4.0, -17.5), off1=(-8.0, -11.4), mat="mc6_curtain_window_dark", bucket="raw")
    b.tapered_box(30.0, 274.0, (9.5, 4.8), (5.2, 3.2),
                  off0=(-4.0,  17.5), off1=(-8.0,  11.4), mat="mc6_curtain_window_dark", bucket="raw")
    b.chamfer_box((-6.5, -12.6, 264.0), (11.5, 1.2, 4.2), cut=0.35, mat="mc6_slate_armor", bucket="frame")
    b.atlas_quad((-6.5, -13.3, 264.0), 9.6, 3.2, atlas="signage", region="sector_07_transit", facing="-Y")
    b.beam((25.5, 0.0, 26.0), (9.2, 0.0, 282.0), 0.55, 0.55, "mc6_emi_cyan", bucket="raw")

    b.sphere((-6.0, 0.0, 293.0), (13.2, 11.2, 12.0), "mc6_steel_blue", u_segs=38, v_segs=20, bucket="smooth")
    b.ring((-6.0, 0.0, 293.0), 13.8, 12.2, 1.5, "mc6_gunmetal_mech", segs=38, bucket="smooth")
    b.ring((-6.0, 0.0, 299.5), 10.6, 9.4, 0.9, "mc6_pearl_trim", segs=32, bucket="smooth")
    b.comms_spire((-6.0, 0.0, 304.0), height=14.0, r_base=0.55, mat="mc6_gunmetal_mech", beacon=True)

    b.beam((2.0, 0.0, 282.5), (28.0, 0.0, 279.0), 3.0, 3.4, "mc6_slate_armor", bucket="frame")
    b.truss_span((4.0, 0.0, 280.2), (30.0, 0.0, 277.8), height=2.3, width=2.5, n_bays=8, chord_r=0.20)
    b.beam((24.0, 0.0, 278.8), (44.0, 0.0, 276.8), 0.95, 0.95, "mc6_pearl_trim", bucket="detail")
    b.sphere((44.4, 0.0, 276.8), 0.58, "mc6_emi_beacon", u_segs=14, v_segs=10, bucket="raw")


# 3. `mc6_bevel_hood_monolith_130m` — New Babbage Foreground-Right Hero + Street Transit Arcade!
def build_mc6_bevel_hood_monolith_130m(b: MegaBuilderV6) -> None:
    """130 m Frosted White Composite Bevel-Hood Monolith with Tier-3 waterfront transit arcade & ZERO glass!"""
    a = _mc6_adapter(b, "mid_tier")
    # Solid alpine battered concrete foundation plinth (Z = -20..14m) with waterfront arrival arcade!
    b.tapered_box(-20.0, 14.0, (94.0, 68.0), (88.0, 62.0), cut0=10.0, cut1=9.0, mat="mc6_concrete_dark", bucket="mega")
    b.box((0.0, -30.5, 6.2), (56.0, 4.5, 11.5), "mc6_curtain_window_dark", bucket="raw")
    for px in (-28.0, -14.0, 0.0, 14.0, 28.0):
        b.chamfer_box((px, -31.8, 6.5), (2.4, 3.8, 12.8), cut=0.45, mat="mc6_pearl_trim", bucket="shell")
        t3.add_machined_anchor_flange(a, center=(px, -31.8, 0.05), outer_r=1.35, inner_r=0.70, height=0.24, bolt_count=8, gusset_count=4)
    b.chamfer_box((0.0, -32.4, 13.0), (64.0, 5.2, 1.8), cut=0.55, mat="mc6_pearl_cladding", bucket="shell", axis="X")
    b.box((0.0, -34.2, 12.1), (58.0, 0.45, 0.45), "mc6_emi_cyan", bucket="raw")
    b.atlas_quad((0.0, -35.1, 13.2), 14.0, 3.6, atlas="signage", region="sector_07_transit", facing="-Y")
    # Tier-3 eye-level storefront transit portals inside the waterfront colonnade + rear utility service alley!
    for px in (-7.0, +7.0):
        _mc6_dress_street_portal_bay(b, x=px, y_wall=-32.5, z_floor=0.0, facing="-Y", door_w=4.6, door_h=3.6, tier="mid_tier", mfd_tile="hull_diag")
    _mc6_dress_utility_alley_wall(b, x=-18.0, y_wall=+32.4, z_floor=0.0, facing="+Y", span_w=12.0)
    _mc6_dress_utility_alley_wall(b, x=+18.0, y_wall=+32.4, z_floor=0.0, facing="+Y", span_w=12.0)

    hood_yz = [
        (-28.0,  14.0), (-31.5,  32.0), (-29.5,  92.0), (-19.5, 124.0), (-6.0, 130.0),
        ( 16.0, 130.0), ( 27.5, 112.0), ( 29.0,  32.0), ( 26.5,  14.0),
    ]
    for sx in (-1.0, 1.0):
        b.extrude_poly(hood_yz, 15.0, axis="X", center=(sx * 36.5, 0.0, 0.0), mat="mc6_pearl_cladding", bucket="mega")
        for sz in (30.0, 46.0, 62.0, 78.0, 94.0, 110.0):
            b.box((sx * 44.1, -1.0, sz), (0.38, 56.0 if sz < 100 else 38.0, 0.46), "mc6_gunmetal_mech", bucket="detail")
            b.box((sx * 44.15, -1.0, sz + 0.36), (0.24, 56.0 if sz < 100 else 38.0, 0.20), "mc6_pearl_trim", bucket="detail")
        for sy in (-16.0, 0.0, 16.0):
            b.box((sx * 44.1, sy, 68.0), (0.36, 0.44, 102.0), "mc6_gunmetal_mech", bucket="detail")
        b.box((sx * 43.8, 2.0, 68.0), (1.2, 18.0, 78.0), "mc6_slate_armor", bucket="frame")
        b.louver_bank((sx * 44.3, 2.0, 42.0), 14.0, 14.0, depth=1.1, n_blades=8, facing=("+X" if sx > 0 else "-X"))
        b.louver_bank((sx * 44.3, 2.0, 78.0), 14.0, 14.0, depth=1.1, n_blades=8, facing=("+X" if sx > 0 else "-X"))
        b.atlas_quad((sx * 44.5, 2.0, 102.0), 12.0, 3.6, atlas="signage", region="hangar_bay_01", facing=("+X" if sx > 0 else "-X"))
        b.beam((sx * 28.8, -31.4, 22.0), (sx * 28.8, -29.6, 92.0), 0.65, 0.65, "mc6_emi_violet", bucket="raw")
        b.beam((sx * 28.8, -29.6, 92.0), (sx * 28.8, -19.2, 123.6), 0.65, 0.65, "mc6_emi_violet", bucket="raw")
        b.beam((sx * 29.0, -29.4, 18.0), (sx * 29.0, -28.2, 94.0), 1.4, 1.6, "mc6_gunmetal_mech", bucket="frame")
        for tz in (24.0, 42.0, 60.0, 78.0):
            b.beam((sx * 29.0, -29.0, tz), (sx * 29.0, -22.0, tz + 14.0), 0.78, 0.78, "mc6_gunmetal_mech", bucket="detail")
            b.beam((sx * 29.0, -29.0, tz + 14.0), (sx * 29.0, -22.0, tz), 0.78, 0.78, "mc6_gunmetal_mech", bucket="detail")

    roof_yz = [
        (-29.8,  96.0), (-19.8, 124.8), (-6.0, 130.8), (16.5, 130.8), (28.0, 112.5),
        ( 28.0, 102.0), ( 16.0, 120.0), (-15.0, 120.0), (-24.5,  96.0),
    ]
    b.extrude_poly(roof_yz, 88.0, axis="X", center=(0.0, 0.0, 0.0), mat="mc6_pearl_cladding", bucket="mega")
    b.chamfer_box((0.0, -24.8, 109.8), (56.0, 1.2, 1.1), cut=0.22, mat="mc6_slate_armor", bucket="frame")
    b.box((0.0, -25.4, 109.2), (50.0, 0.28, 0.28), "mc6_emi_cyan", bucket="raw")

    # ONE MASSIVE CONTINUOUS OPAQUE CURTAIN-SPANDREL FACADE (ZERO translucent glass!)
    b.tapered_box(14.0, 96.5, (58.0, 51.0), (57.2, 46.5), cut0=3.5, cut1=3.5, mat="mc6_curtain_window_dark", bucket="raw")
    for mx in (-19.0, -6.3, 6.3, 19.0):
        b.box((mx, -24.6, 55.0), (1.05, 2.2, 81.0), "mc6_gunmetal_mech", bucket="frame")
    # Upper terrace balconies with 100% opaque stainless tension-cable guardrails (replaces mc6_glass_clear!)
    for gz, y_out in ((40.0, -26.8), (68.0, -26.2)):
        b.chamfer_box((0.0, y_out, gz), (58.5, 5.4, 2.1), cut=0.75, mat="mc6_pearl_cladding", bucket="shell", axis="X")
        b.box((0.0, y_out - 2.75, gz - 0.55), (56.0, 0.35, 0.35), "mc6_emi_cyan", bucket="raw")
        for rz in (gz + 1.25, gz + 1.60, gz + 1.98):
            b.tube((-28.0, y_out - 2.45, rz), (+28.0, y_out - 2.45, rz), 0.05, "mc6_pearl_trim", segs=8, bucket="smooth")
        for rpx in (-28.0, -18.0, -9.0, 0.0, +9.0, +18.0, +28.0):
            b.box((rpx, y_out - 2.45, gz + 1.55), (0.14, 0.16, 1.15), "mc6_gunmetal_mech", bucket="frame")
    b.panel_seam_grid((0.0, 29.2, 68.0), 76.0, 96.0, facing="+Y", n_cols=6, n_rows=7)

    b.chamfer_box((0.0, 4.0, 131.6), (52.0, 22.0, 2.6), cut=3.2, mat="mc6_slate_armor", bucket="shell")
    b.rooftop_mech_well((0.0, 4.0, 0.0), 46.0, 18.0, 132.8, radome=True, n_coolers=4, rails=True)
    b.comms_spire(( 34.0, 10.0, 130.5), height=24.0, r_base=0.78, mat="mc6_gunmetal_mech", beacon=True)
    b.comms_spire((-32.0,  8.0, 130.5), height=15.0, r_base=0.55, mat="mc6_pearl_trim", beacon=True)


# 4. `mc6_cornice_pilaster_tower_175m` — Broad Cornice-Crowned Steel-Blue Pilaster Tower!
def build_mc6_cornice_pilaster_tower_175m(b: MegaBuilderV6) -> None:
    """175 m Broad Cornice-Crowned Steel-Blue Pilaster Tower w/ Tier-3 street portals & working rear alley."""
    a = _mc6_adapter(b, "mid_tier")
    b.loft_xy_layers([
        (-20.0, rounded_rect_pts(68.0, 54.0, 10.0, 10)),
        ( 14.0, rounded_rect_pts(64.0, 50.0,  9.2, 10)),
    ], mat="mc6_concrete_dark", bucket="smooth")
    # Grounded 0..8m storefront portals on -Y + working-class service alley on +Y!
    for px in (-10.0, +10.0):
        _mc6_dress_street_portal_bay(b, x=px, y_wall=-25.5, z_floor=0.0, facing="-Y", door_w=4.4, door_h=3.6, tier="mid_tier", mfd_tile="nav_starchart")
    _mc6_dress_utility_alley_wall(b, x=0.0, y_wall=+25.5, z_floor=0.0, facing="+Y", span_w=16.0)
    t3.add_cooling_fin_heatsink_block(a, center=(-32.4, 0.0, 2.4), width=2.4, depth=0.45, height=1.5, fin_count=10, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_cooling_fin_heatsink_block(a, center=(+32.4, 0.0, 2.4), width=2.4, depth=0.45, height=1.5, fin_count=10, rot=(0.0, 0.0, +math.pi * 0.5))

    b.loft_xy_layers([
        ( 14.0, rounded_rect_pts(55.0, 42.0, 7.2, 10)),
        (158.0, rounded_rect_pts(51.0, 38.5, 6.6, 10)),
    ], mat="mc6_curtain_window_dark", bucket="raw")

    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.loft_xy_layers([
                ( 12.0, [(x + sx * 24.5, y + sy * 18.2) for x, y in rounded_rect_pts(13.0, 13.0, 4.8, 10)]),
                (160.0, [(x + sx * 22.8, y + sy * 16.5) for x, y in rounded_rect_pts(11.8, 11.8, 4.4, 10)]),
            ], mat="mc6_steel_blue", bucket="smooth")

    for sx in (-1.0, 1.0):
        b.tapered_box(14.0, 158.0, (8.0, 28.0), (6.8, 25.0), cut0=1.5, cut1=1.2,
                      off0=(sx * 27.6, 0.0), off1=(sx * 25.6, 0.0), mat="mc6_steel_blue", bucket="mega")
        b.beam((sx * 31.8, 0.0, 24.0), (sx * 29.3, 0.0, 150.0), 0.72, 0.85, "mc6_gunmetal_mech", bucket="frame")
        b.beam((sx * 32.0, 0.0, 28.0), (sx * 29.5, 0.0, 146.0), 0.35, 0.35, "mc6_emi_cyan", bucket="raw")
        for sz in (36.0, 60.0, 84.0, 108.0, 132.0):
            t = (sz - 14.0) / 144.0
            cx = sx * (31.2 - 2.0 * t)
            b.box((cx, 0.0, sz), (0.5, 24.0, 0.55), "mc6_gunmetal_mech", bucket="detail")

    for fy, fac in ((-1.0, "-Y"), (1.0, "+Y")):
        for fx in (-16.0, -8.0, 0.0, 8.0, 16.0):
            b.beam((fx, fy * 21.1, 16.0), (fx * 0.92, fy * 19.3, 144.0), 0.65, 1.05, "mc6_gunmetal_mech", bucket="frame")
        b.louver_bank((0.0, fy * 24.5, 18.0), 38.0, 6.0, depth=1.2, n_blades=7, facing=fac)

    b.loft_xy_layers([
        (142.0, rounded_rect_pts(55.5, 42.5, 7.4, 10)),
        (156.0, rounded_rect_pts(54.8, 41.8, 7.2, 10)),
    ], mat="mc6_steel_blue", bucket="smooth")
    b.atlas_quad((0.0, -21.2, 149.0), 22.0, 6.2, atlas="signage", region="sector_07_transit", facing="-Y")
    b.atlas_quad((0.0,  21.2, 149.0), 22.0, 6.2, atlas="signage", region="hangar_bay_01", facing="+Y")

    b.loft_xy_layers([
        (155.5, rounded_rect_pts(62.5, 49.5, 10.2, 12)),
        (160.5, rounded_rect_pts(64.8, 51.8, 10.6, 12)),
        (165.5, rounded_rect_pts(60.5, 47.5,  9.8, 12)),
    ], mat="mc6_steel_blue", bucket="smooth")
    b.loft_xy_layers([
        (165.2, rounded_rect_pts(61.5, 48.5, 10.0, 12)),
        (168.5, rounded_rect_pts(58.5, 45.5,  9.4, 12)),
    ], mat="mc6_pearl_cladding", bucket="smooth")
    b.loft_xy_layers([
        (154.5, rounded_rect_pts(62.8, 49.8, 10.2, 12)),
        (155.8, rounded_rect_pts(62.8, 49.8, 10.2, 12)),
    ], mat="mc6_gunmetal_mech", bucket="smooth")

    b.loft_xy_layers([
        (168.0, rounded_rect_pts(44.0, 32.0, 5.6, 10)),
        (172.0, rounded_rect_pts(42.0, 30.0, 5.2, 10)),
    ], mat="mc6_slate_armor", bucket="smooth")
    b.rooftop_mech_well((0.0, 0.0, 0.0), 36.0, 24.0, 172.0, radome=True, n_coolers=4, rails=True)
    b.comms_spire(( 14.0, 7.0, 172.0), height=22.0, r_base=0.80, mat="mc6_gunmetal_mech", beacon=True)
    b.comms_spire((-14.0, 5.0, 172.0), height=14.0, r_base=0.55, mat="mc6_pearl_trim", beacon=False)


# 5. `mc6_cornice_pilaster_slim_145m` — Slim Adapted Steel-Blue & Pearl Pilaster Tower!
def build_mc6_cornice_pilaster_slim_145m(b: MegaBuilderV6) -> None:
    """145 m Distinct Slender Adapted Cornice Tower w/ Tier-3 street portal & rear delivery alley."""
    b.loft_xy_layers([
        (-20.0, rounded_rect_pts(44.0, 48.0, 8.0, 10)),
        ( 12.0, rounded_rect_pts(41.0, 45.0, 7.5, 10)),
    ], mat="mc6_concrete_dark", bucket="smooth")
    _mc6_dress_street_portal_bay(b, x=0.0, y_wall=-22.8, z_floor=0.0, facing="-Y", door_w=4.4, door_h=3.6, tier="mid_tier", mfd_tile="hull_diag")
    _mc6_dress_utility_alley_wall(b, x=0.0, y_wall=+22.8, z_floor=0.0, facing="+Y", span_w=12.0)

    b.loft_xy_layers([
        ( 12.0, rounded_rect_pts(35.0, 39.0, 5.5, 10)),
        (132.0, rounded_rect_pts(33.0, 36.5, 5.0, 10)),
    ], mat="mc6_curtain_window_dark", bucket="raw")

    for sx in (-1.0, 1.0):
        b.loft_xy_layers([
            ( 12.0, [(x + sx * 16.5, y) for x, y in rounded_rect_pts(10.5, 42.5, 4.2, 10)]),
            (134.0, [(x + sx * 15.5, y) for x, y in rounded_rect_pts( 9.5, 40.0, 3.8, 10)]),
        ], mat="mc6_steel_blue", bucket="smooth")
        b.louver_bank((sx * 21.8, 0.0, 74.0), 14.0, 96.0, depth=0.9, n_blades=24, facing=("+X" if sx > 0 else "-X"))
        b.beam((sx * 19.6, -19.8, 16.0), (sx * 18.4, -18.5, 132.0), 1.6, 1.4, "mc6_pearl_trim", bucket="frame")

    for sz in (32.0, 50.0, 68.0, 86.0, 104.0, 120.0):
        b.chamfer_box((0.0, -19.8, sz), (24.0, 3.2, 1.4), cut=0.35, mat="mc6_pearl_trim", bucket="frame", axis="X")
        b.chamfer_box((0.0,  19.8, sz), (24.0, 3.2, 1.4), cut=0.35, mat="mc6_pearl_trim", bucket="frame", axis="X")

    b.chamfer_box((0.0, 0.0, 129.0), (37.0, 40.0, 10.0), cut=5.2, mat="mc6_slate_armor", bucket="shell")
    b.atlas_quad((0.0, -20.2, 129.0), 18.0, 5.2, atlas="signage", region="airlock_pressurized", facing="-Y")
    b.chamfer_box((0.0, 0.0, 136.5), (42.5, 45.5, 4.8), cut=6.4, mat="mc6_pearl_cladding", bucket="shell")
    b.chamfer_box((0.0, 0.0, 141.0), (34.0, 36.0, 4.4), cut=5.0, mat="mc6_steel_blue", bucket="shell")
    b.box((0.0, -21.5, 134.0), (26.0, 0.45, 0.45), "mc6_emi_cyan", bucket="raw")
    b.rooftop_mech_well((0.0, 0.0, 0.0), 26.0, 26.0, 143.2, radome=False, n_coolers=3, rails=True)
    b.comms_spire((-8.0, 6.0, 143.2), height=20.0, r_base=0.70, mat="mc6_gunmetal_mech", beacon=True)


# 6. `mc6_hooded_slate_slab_155m` — Frosted Dark-Slate Monolith Slab w/ Working-Class Street Podium!
def build_mc6_hooded_slate_slab_155m(b: MegaBuilderV6) -> None:
    """155 m Broad Frosted Dark-Slate Monolith Slab w/ working-class lower-street podium & utility bays."""
    a = _mc6_adapter(b, "working_class")
    b.tapered_box(-20.0, 16.0, (78.0, 56.0), (74.0, 52.0), cut0=8.0, cut1=7.5, mat="mc6_concrete_dark", bucket="mega")
    # Working-class lower-street podium: staff portal, corrugated utility doors, exposed pipe manifolds & breaker boxes!
    _mc6_dress_street_portal_bay(b, x=-14.0, y_wall=-26.6, z_floor=0.0, facing="-Y", door_w=4.0, door_h=3.4, tier="working_class", mfd_tile="power_grid")
    _mc6_dress_utility_alley_wall(b, x=+12.0, y_wall=-26.6, z_floor=0.0, facing="-Y", span_w=14.0)
    _mc6_dress_utility_alley_wall(b, x=0.0, y_wall=+26.6, z_floor=0.0, facing="+Y", span_w=18.0)
    for sx in (-1.0, +1.0):
        t3.add_gusset_bracket_rib(a, center=(sx * 36.8, -14.0, 0.2), length=0.85, height=1.55, thick=0.14, flange_w=0.26, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0))

    b.tapered_box(16.0, 126.0, (70.0, 46.0), (66.0, 42.0), cut0=7.0, cut1=6.5, mat="mc6_slate_armor", bucket="mega")
    b.tapered_box(126.0, 152.0, (66.0, 42.0), (48.0, 30.0), cut0=6.5, cut1=5.0, mat="mc6_slate_armor", bucket="mega")

    # Massive continuous opaque dark reflective curtain-spandrel bay (ZERO glass!)
    b.tapered_box(22.0, 124.0, (52.0, 47.4), (49.0, 43.4), cut0=2.5, cut1=2.5, mat="mc6_curtain_window_dark", bucket="raw")
    for sx in (-18.0, -6.0, 6.0, 18.0):
        b.beam((sx, -21.2, 126.5), (sx * 0.78, -15.2, 151.5), 0.45, 0.45, "mc6_gunmetal_mech", bucket="detail")
    b.box((0.0, -18.3, 139.0), (54.0, 0.5, 0.55), "mc6_gunmetal_mech", bucket="detail")

    for sx in (-1.0, 1.0):
        b.beam((sx * 33.4, -18.2, 22.0), (sx * 31.6, -16.8, 124.0), 0.60, 0.60, "mc6_emi_violet", bucket="raw")
        b.louver_bank((sx * 34.4, 0.0, 56.0), 22.0, 18.0, depth=1.2, n_blades=9, facing=("+X" if sx > 0 else "-X"))
        b.louver_bank((sx * 34.4, 0.0, 96.0), 20.0, 18.0, depth=1.2, n_blades=9, facing=("+X" if sx > 0 else "-X"))

    b.rooftop_mech_well((0.0, 0.0, 0.0), 38.0, 22.0, 152.0, radome=True, n_coolers=4, rails=True)
    b.comms_spire((16.0, 6.0, 152.0), height=28.0, r_base=0.95, mat="mc6_gunmetal_mech", beacon=True)


# 7. `mc6_double_wide_civic_plaza_hall_72m` — Unified Double-Wide Rounded-Corner Composite Civic Hall!
def build_mc6_double_wide_civic_plaza_hall_72m(b: MegaBuilderV6) -> None:
    """72 m Unified Double-Wide Civic Hall w/ clear grand arrival steps, Tier-3 storefronts & rear utility alley."""
    a = _mc6_adapter(b, "mid_tier")
    b.loft_xy_layers([
        (-18.0, rounded_rect_pts(126.0, 76.0, 14.0, 12)),
        (  0.0, rounded_rect_pts(122.0, 72.0, 13.0, 12)),
        (  8.0, rounded_rect_pts(116.0, 66.0, 12.0, 12)),
    ], mat="mc6_concrete_light", bucket="smooth")

    b.loft_xy_layers([
        ( 8.0, rounded_rect_pts(110.0, 60.0, 11.0, 12)),
        (34.0, rounded_rect_pts(106.0, 56.5, 10.5, 12)),
        (60.0, rounded_rect_pts(100.0, 52.0,  9.8, 12)),
    ], mat="mc6_pearl_cladding", bucket="smooth")

    for sz in (18.0, 28.0, 38.0, 48.0):
        t = (sz - 8.0) / 52.0
        wx = 110.0 - 10.0 * t + 0.65
        wy = 60.0 - 8.0 * t + 0.65
        pts = rounded_rect_pts(wx, wy, 11.0 - 1.2 * t, 12)
        b.loft_xy_layers([(sz - 0.42, pts), (sz + 0.42, pts)], mat="mc6_gunmetal_mech", bucket="smooth")

    b.loft_xy_layers([
        (58.5, rounded_rect_pts(104.5, 56.5, 10.5, 12)),
        (62.5, rounded_rect_pts(107.0, 59.0, 11.0, 12)),
        (66.5, rounded_rect_pts(102.0, 54.0, 10.0, 12)),
    ], mat="mc6_steel_blue", bucket="smooth")
    b.loft_xy_layers([
        (66.2, rounded_rect_pts(102.8, 54.8, 10.2, 12)),
        (69.5, rounded_rect_pts( 98.0, 50.0,  9.5, 12)),
    ], mat="mc6_pearl_cladding", bucket="smooth")
    b.loft_xy_layers([
        (57.8, rounded_rect_pts(105.0, 57.0, 10.6, 12)),
        (58.8, rounded_rect_pts(105.0, 57.0, 10.6, 12)),
    ], mat="mc6_emi_cyan", bucket="raw")

    # Grand Recessed Multi-Storey Civic Entrance Canyon (100% opaque curtain spandrels — ZERO glass!)
    for sy, fac in ((-1.0, "-Y"), (1.0, "+Y")):
        b.box((0.0, sy * 27.6, 32.0), (66.0, 6.0, 44.0), "mc6_curtain_window_dark", bucket="raw")
        for px in (-34.0, -17.0, 0.0, 17.0, 34.0):
            b.tapered_box(8.0, 58.0, (4.4, 7.2), (3.2, 5.2), cut0=0.8, cut1=0.6,
                          off0=(px, sy * 29.5), off1=(px * 0.96, sy * 27.2), mat="mc6_pearl_cladding", bucket="mega")
            t3.add_machined_anchor_flange(a, center=(px, sy * 29.5, 8.02), outer_r=2.1, inner_r=1.1, height=0.32, bolt_count=10, gusset_count=4)
        b.chamfer_box((0.0, sy * 32.5, 20.0), (44.0, 8.5, 2.4), cut=1.0, mat="mc6_slate_armor", bucket="shell")
        b.box((0.0, sy * 32.2, 18.6), (38.0, 1.6, 0.45), "mc6_emi_gold", bucket="raw")
        b.atlas_quad((0.0, sy * 36.9, 20.2), 18.0, 3.8, atlas="signage", region="hydro_dome_a", facing=fac)

    # Sweeping Grand Arrival Steps on -Y (kept 100% clear & walkable!) + flanking Tier-3 storefront portals!
    for si in range(14):
        b.box((0.0, -39.5 + si * 0.62, si * 0.56 + 0.28), (42.0, 0.72, 0.56), "mc6_concrete_light", bucket="detail")
    for sx in (-38.0, +38.0):
        _mc6_dress_street_portal_bay(b, x=sx, y_wall=-35.2, z_floor=0.0, facing="-Y", door_w=4.4, door_h=3.6, tier="mid_tier", mfd_tile="nav_starchart")
    _mc6_dress_utility_alley_wall(b, x=-34.0, y_wall=+35.2, z_floor=0.0, facing="+Y", span_w=14.0)
    _mc6_dress_utility_alley_wall(b, x=+34.0, y_wall=+35.2, z_floor=0.0, facing="+Y", span_w=14.0)
    for sx, fac in ((-1.0, "-X"), (1.0, "+X")):
        b.louver_bank((sx * 54.0, 0.0, 32.0), 28.0, 16.0, depth=1.3, n_blades=9, facing=fac)

    b.loft_xy_layers([
        (69.2, rounded_rect_pts(84.0, 38.0, 7.5, 10)),
        (72.0, rounded_rect_pts(82.0, 36.0, 7.2, 10)),
    ], mat="mc6_slate_armor", bucket="smooth")
    b.rooftop_mech_well((0.0, 0.0, 0.0), 74.0, 30.0, 71.8, radome=True, n_coolers=6, rails=True)


# 8. `mc6_curved_louver_wing_92m` — Sweeping Curved Horizontal-Louver Corporate Terrace Wing!
def build_mc6_curved_louver_wing_92m(b: MegaBuilderV6) -> None:
    """92 m Sweeping Curved Horizontal-Louver Wing w/ Tier-3 street portals & working core bays."""
    r_in, r_out = 46.0, 76.0
    n_arc = 20

    def _arc_ring(r0: float, r1: float, a_span_deg: float = 36.0) -> list[tuple[float, float]]:
        pts = []
        a0, a1 = math.radians(-a_span_deg), math.radians(a_span_deg)
        for i in range(n_arc + 1):
            ang = a0 + (a1 - a0) * (i / n_arc)
            pts.append((math.sin(ang) * r1, -math.cos(ang) * r1 + 60.0))
        for i in range(n_arc, -1, -1):
            ang = a0 + (a1 - a0) * (i / n_arc)
            pts.append((math.sin(ang) * r0, -math.cos(ang) * r0 + 60.0))
        return pts

    b.loft_xy_layers([(-18.0, _arc_ring(r_in - 3.0, r_out + 3.0, 38.0)), (10.0, _arc_ring(r_in - 1.5, r_out + 1.5, 37.5))],
                     mat="mc6_concrete_dark", bucket="smooth")
    # Opaque reflective dark curtain-spandrel core (ZERO translucent glass!)
    b.loft_xy_layers([(10.0, _arc_ring(r_in + 1.5, r_out - 2.0, 35.0)), (86.0, _arc_ring(r_in + 3.5, r_out - 4.0, 34.0))],
                     mat="mc6_curtain_window_dark", bucket="raw")
    # Tier-3 grounded street-level commercial portal on front (-Y) arc apex & utility service bay on rear (+Y)
    _mc6_dress_street_portal_bay(b, x=0.0, y_wall=-17.2, z_floor=0.0, facing="-Y", door_w=4.6, door_h=3.6, tier="mid_tier", mfd_tile="nav_starchart")
    _mc6_dress_utility_alley_wall(b, x=0.0, y_wall=+14.8, z_floor=0.0, facing="+Y", span_w=14.0)

    for k in range(10):
        zk = 14.0 + k * 7.8
        t = k / 9.0
        ro = r_out + 0.8 - 2.2 * t
        ri = r_in - 0.5 + 2.0 * t
        thick = 2.6 if (k in (0, 4, 9)) else 1.55
        b.loft_xy_layers([
            (zk - thick * 0.5, _arc_ring(ri, ro, 36.5 - 1.0 * t)),
            (zk + thick * 0.5, _arc_ring(ri, ro - 0.5, 36.5 - 1.0 * t)),
        ], mat="mc6_pearl_cladding" if (k % 3 != 1) else "mc6_pearl_trim", bucket="smooth")
        if k in (2, 6, 9):
            b.loft_xy_layers([
                (zk - thick * 0.65, _arc_ring(ro - 0.4, ro + 0.15, 35.5 - 1.0 * t)),
                (zk - thick * 0.35, _arc_ring(ro - 0.4, ro + 0.15, 35.5 - 1.0 * t)),
            ], mat="mc6_emi_cyan", bucket="raw")

    for sgn in (-1.0, 1.0):
        ang = math.radians(sgn * 36.5)
        r_mid = 0.5 * (r_in + r_out)
        ex, ey = math.sin(ang) * r_mid, -math.cos(ang) * r_mid + 60.0
        b.push_xform(Matrix.Translation(Vector((ex, ey, 0.0))) @ Matrix.Rotation(-ang, 4, "Z"))
        b.tapered_box(8.0, 92.0, (16.0, 33.0), (13.5, 29.0), cut0=2.8, cut1=2.4, mat="mc6_steel_blue", bucket="mega")
        b.louver_bank((sgn * 7.8, 0.0, 36.0), 18.0, 16.0, depth=1.1, n_blades=8, facing=("+X" if sgn > 0 else "-X"))
        b.louver_bank((sgn * 7.8, 0.0, 66.0), 16.0, 16.0, depth=1.1, n_blades=8, facing=("+X" if sgn > 0 else "-X"))
        b.rooftop_mech_well((0.0, 0.0, 0.0), 10.0, 22.0, 92.0, radome=(sgn > 0), n_coolers=2, rails=False)
        b.pop_xform()

    b.loft_xy_layers([(86.0, _arc_ring(r_in + 4.0, r_out - 4.5, 33.0)), (89.2, _arc_ring(r_in + 4.5, r_out - 5.0, 32.5))],
                     mat="mc6_slate_armor", bucket="smooth")
    b.comms_spire((0.0, 60.0 - 0.5 * (r_in + r_out), 89.2), height=20.0, r_base=0.72, mat="mc6_gunmetal_mech", beacon=True)


# 9. `mc6_arcology_biodome_96m` — Grand 96m Open-Lattice Ribbed Civic Bio-Dome (ZERO translucent glass!)
def build_mc6_arcology_biodome_96m(b: MegaBuilderV6) -> None:
    """96 m Ribbed Open-Diagrid Pearl-Composite Civic Bio-Dome (ZERO translucent glass, 100% open vista!)."""
    a = _mc6_adapter(b, "upscale")
    b.cylinder((0.0, 0.0, -9.0), 54.0, 18.0, "mc6_concrete_dark", segs=64, bucket="smooth", r_top=51.0)
    b.cylinder((0.0, 0.0, 2.0), 49.0, 4.0, "mc6_concrete_light", segs=64, bucket="smooth", r_top=47.0)
    b.cylinder((0.0, 0.0, 5.6), 45.0, 3.2, "mc6_pearl_cladding", segs=64, bucket="smooth", r_top=43.5)
    b.ring((0.0, 0.0, 7.6), 44.2, 39.2, 2.2, "mc6_pearl_cladding", segs=64, bucket="smooth")
    b.ring((0.0, 0.0, 6.4), 44.6, 43.8, 0.65, "mc6_emi_gold", segs=64, bucket="raw")

    # Grand Monumental Arrival Portal Canopy cutting cleanly into South (-Y) rim (OPEN framed portal — ZERO glass!)
    b.tapered_box(0.0, 15.5, (28.0, 18.0), (22.0, 14.0), cut0=4.0, cut1=3.2,
                  off0=(0.0, -44.0), off1=(0.0, -40.0), mat="mc6_pearl_cladding", bucket="mega")
    b.box((0.0, -47.6, 6.2), (16.0, 1.2, 11.0), "mc6_dark_recess", bucket="raw")
    for mx in (-5.5, 0.0, +5.5):
        b.box((mx, -48.6, 6.2), (0.65, 1.6, 11.2), "mc6_brushed_champagne", bucket="frame")
    b.chamfer_box((0.0, -48.2, 12.6), (22.0, 6.5, 1.4), cut=0.6, mat="mc6_brushed_champagne", bucket="frame")
    b.atlas_quad((0.0, -51.6, 13.8), 11.5, 3.8, atlas="signage", region="hydro_dome_a", facing="-Y")
    _mc6_dress_street_portal_bay(b, x=0.0, y_wall=-50.5, z_floor=0.0, facing="-Y", door_w=5.2, door_h=4.0, tier="upscale", mfd_tile="nav_starchart")
    _mc6_dress_utility_alley_wall(b, x=0.0, y_wall=+49.2, z_floor=0.0, facing="+Y", span_w=14.0)

    # 20 Sweeping Sculptural Pearl Meridian Mega-Ribs + Open Structural Diagrid Lattice (ZERO mc6_glass_clear!)
    dome_r, dome_h = 40.5, 34.5
    n_ribs = 20
    for ri in range(n_ribs):
        ang = 2.0 * math.pi * ri / n_ribs
        ang_next = 2.0 * math.pi * (ri + 1) / n_ribs
        ca, sa = math.cos(ang), math.sin(ang)
        pts = [
            (ca * (dome_r + 0.55) * math.cos(math.pi * 0.455 * (k / 13.0)),
             sa * (dome_r + 0.55) * math.cos(math.pi * 0.455 * (k / 13.0)),
             7.2 + (dome_h + 0.55) * math.sin(math.pi * 0.455 * (k / 13.0)))
            for k in range(14)
        ]
        b.sweep_rib(pts, width=1.42, depth=1.62, mat="mc6_pearl_cladding", bucket="shell", axis_ref=(-sa, ca, 0.0))
        if ri % 4 == 0:
            t3.add_machined_anchor_flange(a, center=(ca * 41.2, sa * 41.2, 8.70), outer_r=1.35, inner_r=0.65, height=0.26, bolt_count=8, gusset_count=4)
        for phi0, phi1 in ((0.18, 0.48), (0.48, 0.80), (0.80, 1.12)):
            r0, z0 = (dome_r + 0.25) * math.cos(phi0), 7.5 + (dome_h + 0.25) * math.sin(phi0)
            r1, z1 = (dome_r + 0.25) * math.cos(phi1), 7.5 + (dome_h + 0.25) * math.sin(phi1)
            b.tube((math.cos(ang) * r0, math.sin(ang) * r0, z0),
                   (math.cos(ang_next) * r1, math.sin(ang_next) * r1, z1), 0.24, "mc6_gunmetal_mech", segs=8, bucket="smooth")
            b.tube((math.cos(ang_next) * r0, math.sin(ang_next) * r0, z0),
                   (math.cos(ang) * r1, math.sin(ang) * r1, z1), 0.24, "mc6_gunmetal_mech", segs=8, bucket="smooth")

    for phi, rw, mat_r in ((0.22, 1.4, "mc6_pearl_trim"), (0.58, 1.15, "mc6_gunmetal_mech"), (0.98, 1.35, "mc6_brushed_champagne")):
        r = (dome_r + 0.45) * math.cos(phi)
        z = 7.5 + (dome_h + 0.45) * math.sin(phi)
        b.ring((0.0, 0.0, z), r + 0.6, r - 0.6, rw, mat_r, segs=56, bucket="smooth")
    b.ring((0.0, 0.0, 42.3), 9.6, 5.2, 2.2, "mc6_pearl_cladding", segs=44, bucket="smooth")
    b.ring((0.0, 0.0, 42.9), 5.6, 4.4, 0.9, "mc6_brushed_champagne", segs=44, bucket="detail")
    b.ring((0.0, 0.0, 41.4), 8.2, 7.6, 0.55, "mc6_emi_gold", segs=44, bucket="raw")

    # Illuminated Interior Civic Park Mezzanine Rings, Bullnose Park Benches & Central Spire Pavilion!
    b.cylinder((0.0, 0.0, 7.8), 38.0, 0.8, "mc6_dark_terrazzo", segs=56, bucket="smooth")
    b.ring((0.0, 0.0, 14.5), 32.0, 22.0, 1.8, "mc6_pearl_cladding", segs=56, bucket="smooth")
    b.ring((0.0, 0.0, 14.0), 22.2, 21.6, 0.55, "mc6_emi_gold", segs=56, bucket="raw")
    for ci in range(12):
        ca = 2.0 * math.pi * ci / 12.0
        b.cylinder((math.cos(ca) * 26.5, math.sin(ca) * 26.5, 11.2), 0.72, 6.8, "mc6_pearl_trim", segs=14, bucket="smooth")
        if ci % 3 == 0:
            t3.add_bullnose_slat_bench_deck(a, center=(math.cos(ca) * 27.0, math.sin(ca) * 27.0, 15.85), length=3.2, depth=0.72, thick=0.09, slat_count=5, rot=(0.0, 0.0, ca + math.pi * 0.5))
    b.cylinder((0.0, 0.0, 15.0), 6.5, 14.5, "mc6_pearl_cladding", segs=32, bucket="smooth", r_top=4.2)
    b.ring((0.0, 0.0, 22.8), 6.2, 4.6, 0.85, "mc6_emi_cyan", segs=32, bucket="raw")


# 10. `mc6_corporate_ziggurat_440m` — Distant Cohesive Alpine Corporate Ziggurat Arcology!
def build_mc6_corporate_ziggurat_440m(b: MegaBuilderV6) -> None:
    """440 m Alpine Corporate Ziggurat Arcology w/ Tier-3 street portals & buttress anchor flanges."""
    a = _mc6_adapter(b, "upscale")
    b.tapered_box(-28.0, 24.0, (196.0, 196.0), (178.0, 178.0), cut0=22.0, cut1=20.0, mat="mc6_concrete_dark", bucket="mega")
    # Street-level arrival security portals & rear utility docks tucked cleanly into the 196m plinth!
    for px in (-28.0, +28.0):
        _mc6_dress_street_portal_bay(b, x=px, y_wall=-91.5, z_floor=0.0, facing="-Y", door_w=5.0, door_h=4.0, tier="upscale", mfd_tile="nav_starchart")
    _mc6_dress_utility_alley_wall(b, x=0.0, y_wall=+91.5, z_floor=0.0, facing="+Y", span_w=18.0)

    tiers = [
        ( 24.0, 150.0, 174.0, 128.0, 20.0, 15.0),
        (158.0, 284.0, 120.0,  82.0, 14.0, 10.5),
        (292.0, 392.0,  74.0,  48.0,  9.5,  6.5),
    ]
    for idx, (z0, z1, w0, w1, c0, c1) in enumerate(tiers):
        if idx > 0:
            b.tapered_box(z0 - 8.5, z0 + 1.0, (w0 * 0.94, w0 * 0.94), (w0 * 0.96, w0 * 0.96),
                          cut0=c0 * 0.85, cut1=c0 * 0.85, mat="mc6_gunmetal_mech", bucket="shell")
            b.tapered_box(z0 - 2.2, z0 + 0.6, (w0 * 0.99, w0 * 0.99), (w0 * 1.00, w0 * 1.00),
                          cut0=c0, cut1=c0, mat="mc6_pearl_cladding", bucket="frame")
            b.tapered_box(z0 - 5.0, z0 - 3.4, (w0 * 0.965, w0 * 0.965), (w0 * 0.965, w0 * 0.965),
                          cut0=c0 * 0.9, cut1=c0 * 0.9, mat="mc6_emi_cyan", bucket="raw")
            for rot_i in range(4):
                b.push_xform(Matrix.Rotation(rot_i * math.pi * 0.5, 4, "Z"))
                for lx in (-w0 * 0.24, w0 * 0.24):
                    b.louver_bank((lx, -w0 * 0.475, z0 - 4.2), w0 * 0.22, 5.4, depth=1.5, n_blades=6, facing="-Y")
                b.pop_xform()

        b.tapered_box(z0, z1, (w0, w0), (w1, w1), cut0=c0, cut1=c1, mat="mc6_slate_armor", bucket="mega")

        for rot_i in range(4):
            b.push_xform(Matrix.Rotation(rot_i * math.pi * 0.5, 4, "Z"))
            for sx in (-1.0, 1.0):
                b.tapered_box(
                    z0 + 4.0, z1 - 4.0, (w0 * 0.30, 7.5), (w1 * 0.30, 6.2),
                    cut0=2.2, cut1=1.6, off0=(sx * w0 * 0.24, -w0 * 0.49), off1=(sx * w1 * 0.24, -w1 * 0.49),
                    mat="mc6_steel_blue" if idx == 1 else "mc6_slate_armor", bucket="mega",
                )
            b.tapered_box(z0 + 2.0, z1 - 2.0, (w0 * 0.14, 5.5), (w1 * 0.14, 4.8), cut0=0.8, cut1=0.6,
                          off0=(0.0, -w0 * 0.485), off1=(0.0, -w1 * 0.485), mat="mc6_gunmetal_mech", bucket="shell")
            b.tapered_box(z0 + 5.0, z1 - 5.0, (w0 * 0.08, 2.2), (w1 * 0.08, 2.0),
                          off0=(0.0, -w0 * 0.505), off1=(0.0, -w1 * 0.505), mat="mc6_curtain_window_dark", bucket="raw")
            for k in range(3):
                tk = (k + 0.5) / 3.0
                cz = z0 + (z1 - z0) * tk
                cw = w0 + (w1 - w0) * tk
                b.louver_bank((0.0, -cw * 0.515, cz), cw * 0.085, 5.4, depth=1.3, n_blades=5, facing="-Y")
                b.chamfer_box((0.0, -cw * 0.525, cz - 3.6), (cw * 0.12, 2.4, 0.9), cut=0.25, mat="mc6_pearl_trim", bucket="frame")
            for lx in (-1.0, 1.0):
                b.tapered_box(z0 + 6.0, z1 - 6.0, (1.0, 1.3), (0.8, 1.1),
                              off0=(lx * w0 * 0.052, -w0 * 0.512), off1=(lx * w1 * 0.052, -w1 * 0.512),
                              mat="mc6_emi_cyan", bucket="raw")
            b.pop_xform()

    for ci in range(4):
        ang = ci * math.pi * 0.5 + math.pi * 0.25
        b.push_xform(Matrix.Rotation(ang, 4, "Z"))
        b.tapered_box(-12.0, 182.0, (22.0, 36.0), (15.0, 22.0), cut0=4.2, cut1=3.0,
                      off0=(0.0, -106.0), off1=(0.0, -74.0), mat="mc6_steel_blue", bucket="mega")
        b.tapered_box(182.0, 336.0, (14.0, 20.0), (7.0, 10.5), cut0=2.6, cut1=1.4,
                      off0=(0.0, -72.0), off1=(0.0, -43.0), mat="mc6_pearl_cladding", bucket="mega")
        t3.add_recessed_hex_bolt_plate(a, center=(0.0, -109.5, 4.0), width=3.2, height=2.4, thick=0.14, cols=3, rows=2, rot=(math.pi * 0.5, 0.0, 0.0))
        for tz, dy_in, dy_out in ((92.0, -74.0, -92.0), (178.0, -56.0, -72.0), (268.0, -42.0, -54.0)):
            b.truss_span((0.0, dy_out, tz), (0.0, dy_in, tz + 6.0), height=4.0, width=4.8, n_bays=4, chord_r=0.36)
        b.pop_xform()

    b.tapered_box(392.0, 400.0, (52.0, 52.0), (56.0, 56.0), cut0=7.5, cut1=8.5, mat="mc6_pearl_cladding", bucket="shell")
    b.tapered_box(400.0, 422.0, (44.0, 44.0), (40.0, 40.0), cut0=6.5, cut1=6.0, mat="mc6_curtain_window_dark", bucket="raw")
    b.tapered_box(422.0, 434.0, (44.0, 44.0), (30.0, 30.0), cut0=6.5, cut1=4.8, mat="mc6_steel_blue", bucket="mega")
    b.tapered_box(421.0, 423.5, (46.0, 46.0), (46.0, 46.0), cut0=6.8, cut1=6.8, mat="mc6_emi_cyan", bucket="raw")
    b.rooftop_mech_well((0.0, 0.0, 0.0), 22.0, 22.0, 434.0, radome=True, n_coolers=3, rails=True)
    b.comms_spire((0.0, 0.0, 434.0), height=24.0, r_base=2.0, mat="mc6_slate_armor", beacon=True)


# 11. `mc6_unified_skyport_apron_180m` — ONE Cohesive Wide Multi-Pad Waterfront Transit Apron!
def build_mc6_unified_skyport_apron_180m(b: MegaBuilderV6) -> None:
    """188 m x 96 m UNIFIED Wide Multi-Pad Starport Apron w/ Tier-3 working flightline manifolds & tie-downs."""
    a = _mc6_adapter(b, "working_class")
    b.tapered_box(-6.8, -0.05, (176.0, 84.0), (190.0, 98.0), cut0=14.0, cut1=16.0,
                  off0=(0.0, -12.0), off1=(0.0, -12.0), mat="mc6_concrete_light", bucket="mega")
    b.chamfer_box((0.0, -14.0, -0.02), (178.0, 84.0, 0.20), cut=13.0, mat="mc6_dark_terrazzo", bucket="frame")

    b.chamfer_box((0.0, -61.5, -1.6), (160.0, 4.2, 3.6), cut=0.95, mat="mc6_pearl_cladding", bucket="shell", axis="X")
    b.box((0.0, -63.7, -0.85), (154.0, 0.48, 0.48), "mc6_emi_cyan", bucket="raw")
    for lx in (-64.0, -32.0, 0.0, 32.0, 64.0):
        b.louver_bank((lx, -62.2, -3.6), 20.0, 2.8, depth=1.2, n_blades=5, facing="-Y")
    b.truss_span((-84.0, -44.0, -9.2), (84.0, -44.0, -9.2), height=4.6, width=10.0, n_bays=18, chord_r=0.38)
    b.truss_span((-84.0,  -4.0, -9.2), (84.0,  -4.0, -9.2), height=4.6, width=10.0, n_bays=18, chord_r=0.38)
    for px in (-66.0, -22.0, 22.0, 66.0):
        b.tapered_box(-34.0, -6.5, (15.0, 22.0), (11.0, 16.0), cut0=3.0, cut1=2.2,
                      off0=(px, -38.0), off1=(px, -42.0), mat="mc6_concrete_dark", bucket="mega")
        b.beam((px, -24.0, -24.0), (px, -54.0, -5.8), 5.2, 5.2, "mc6_pearl_trim", bucket="mega")
        b.tapered_box(-34.0, -6.5, (16.0, 20.0), (12.0, 16.0), cut0=3.0, cut1=2.2,
                      off0=(px, 12.0), off1=(px, 12.0), mat="mc6_concrete_dark", bucket="mega")

    # 3 INTEGRATED OCTAGONAL LANDING PAD BAYS + Tier-3 perimeter tie-down D-rings, cryo-fuel manifolds & strobes!
    for idx, (px, py, pad_sz) in enumerate((
        (-56.0, -26.0, 32.0),
        (  0.0, -28.0, 36.0),
        ( 56.0, -26.0, 32.0),
    )):
        b.chamfer_box((px, py, 0.04), (pad_sz + 3.6, pad_sz + 3.6, 0.24), cut=(pad_sz + 3.6) * 0.24,
                      mat="mc6_gunmetal_mech", bucket="frame")
        b.pad_deck_quad((px, py, 0.18), pad_sz - 0.8, mat="mc6_pad_deck")
        for rot_i in range(4):
            ang = rot_i * math.pi * 0.5 + math.pi * 0.25
            b.push_xform(Matrix.Translation(Vector((px, py, 0.0))) @ Matrix.Rotation(ang, 4, "Z"))
            b.chamfer_box((0.0, -(pad_sz * 0.5 + 2.2), 0.36), (pad_sz * 0.34, 1.4, 0.62), cut=0.20,
                          mat="mc6_pearl_trim", bucket="detail", axis="X")
            b.box((0.0, -(pad_sz * 0.5 + 1.4), 0.42), (pad_sz * 0.24, 0.26, 0.22),
                  "mc6_emi_gold" if idx == 1 else "mc6_emi_cyan", bucket="raw")
            t3.add_tie_down_d_ring_recess(a, center=(0.0, -(pad_sz * 0.5 + 3.8), 0.10), size=0.68, depth=0.06, hazard_mat="hazard")
            t3.add_fresnel_strobe_beacon(a, center=(pad_sz * 0.16, -(pad_sz * 0.5 + 2.2), 0.68), radius=0.14, height=0.26, emitter_mat="emi_cyan")
            b.pop_xform()
        # Taxiway lead-in strip + grated drainage trench & rear cryo-fueling manifold station (pads 100% clear!)
        b.box((px, py + pad_sz * 0.5 + 11.0, 0.12), (4.6, 18.0, 0.08), "mc6_concrete_light", bucket="detail")
        b.box((px, py + pad_sz * 0.5 + 11.0, 0.17), (0.35, 16.0, 0.06), "mc6_emi_cyan", bucket="raw")
        t3.add_grated_trench_frame(a, center=(px + 5.2, py + pad_sz * 0.5 + 8.0, 0.10), length=6.0, width=0.85, depth=0.08, bar_pitch=0.22)
        t3.add_flanged_pipe_elbow_manifold(a, center=(px - 7.5, +18.0, 0.72), pipe_r=0.20, bend_r=0.36, angle_deg=90.0)
        t3.add_rotary_handwheel_valve(a, center=(px - 7.5, +17.55, 1.08), radius=0.24, rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="hazard")
        t3.add_braided_hose_loom(a, p0=(px - 7.0, +18.0, 0.45), p1=(px - 6.0, +16.8, 0.85), p2=(px - 4.8, +16.8, 0.85), p3=(px - 3.8, +18.0, 0.45), radius=0.055, strands=3, n_clamps=3)

    # Twin Sculpted Flight-Ops Control Pylons + Departure Monoliths (100% opaque — ZERO glass!)
    for sx, reg_s, reg_u in ((-88.0, "hangar_bay_01", "flight_departures"), (88.0, "sector_07_transit", "nav_starchart")):
        b.tapered_box(0.0, 18.0, (12.0, 16.0), (8.5, 11.5), cut0=2.2, cut1=1.6,
                      off0=(sx, 26.0), off1=(sx, 26.0), mat="mc6_pearl_cladding", bucket="shell")
        b.box((sx, 19.2, 10.5), (6.5, 1.8, 4.2), "mc6_curtain_window_dark", bucket="raw")
        b.atlas_quad((sx, 18.1, 5.2), 7.2, 2.2, atlas="signage", region=reg_s, facing="-Y")
        b.comms_spire((sx, 26.0, 18.0), height=20.0, r_base=0.72, mat="mc6_gunmetal_mech", beacon=True)
        t3.add_keypad_access_terminal(a, center=(sx - math.copysign(4.2, sx), 18.1, 1.45), width=0.28, height=0.42, depth=0.09)
        t3.add_industrial_toggle_breaker_panel(a, center=(sx + math.copysign(3.2, sx), 18.1, 1.65), width=0.62, height=0.76, depth=0.12)
        mx = sx * 0.36
        b.chamfer_box((mx, 16.0, 3.8), (5.2, 1.1, 7.6), cut=0.35, mat="mc6_slate_armor", bucket="shell", axis="Y")
        b.atlas_quad((mx, 15.4, 4.4), 4.2, 4.6, atlas="ui", region=reg_u, facing="-Y")
        b.atlas_quad((mx, 15.4, 1.4), 4.0, 1.0, atlas="signage", region=reg_s, facing="-Y")

    b.safety_rail_run((-78.0, -59.5, 0.08), (-34.0, -59.5, 0.08))
    b.safety_rail_run((-24.0, -59.5, 0.08), ( 24.0, -59.5, 0.08))
    b.safety_rail_run(( 34.0, -59.5, 0.08), ( 78.0, -59.5, 0.08))


# 12. `mc6_elevated_maglev_viaduct_64m` — Sculptural Elevated Maglev Viaduct on Tapered Y-Pylons!
def build_mc6_elevated_maglev_viaduct_64m(b: MegaBuilderV6) -> None:
    """64 m Elevated Maglev Viaduct w/ Tier-3 pier anchor flanges, utility junction boxes & catenary looms."""
    a = _mc6_adapter(b, "working_class")
    deck_z = 20.0
    girder_yz = [
        (-5.2, deck_z - 3.6), (-9.6, deck_z - 1.2), (-10.2, deck_z + 1.4), (-9.0, deck_z + 1.4),
        (-8.6, deck_z + 0.0), ( 8.6, deck_z + 0.0), ( 9.0, deck_z + 1.4), (10.2, deck_z + 1.4),
        ( 9.6, deck_z - 1.2), ( 5.2, deck_z - 3.6),
    ]
    b.extrude_poly(girder_yz, 64.2, axis="X", center=(0.0, 0.0, 0.0), mat="mc6_pearl_cladding", bucket="mega")
    for sx in (-24.0, -8.0, 8.0, 24.0):
        b.extrude_poly(girder_yz, 0.45, axis="X", center=(sx, 0.0, 0.0), mat="mc6_gunmetal_mech", bucket="detail")
    b.truss_span((-31.0, 0.0, deck_z - 4.6), (31.0, 0.0, deck_z - 4.6), height=2.2, width=7.5, n_bays=12, chord_r=0.26)
    b.box((0.0, 0.0, deck_z + 0.12), (64.2, 16.8, 0.26), "mc6_gunmetal_mech", bucket="frame")
    b.chamfer_box((0.0, 0.0, deck_z + 0.65), (64.2, 1.6, 1.1), cut=0.25, mat="mc6_pearl_trim", bucket="frame", axis="X")
    for cx_i in range(-30, 32, 3):
        for ty in (-5.2, 5.2):
            b.chamfer_box((float(cx_i), ty, deck_z + 0.34), (1.1, 2.8, 0.22), cut=0.05, mat="mc6_slate_armor", bucket="detail")
    for ry in (-4.4, -2.2, 2.2, 4.4):
        b.box((0.0, ry, deck_z + 0.36), (64.2, 0.36, 0.24), "mc6_emi_cyan", bucket="raw")
    for sy in (-9.6, 9.6):
        b.box((0.0, sy, deck_z - 0.55), (64.0, 0.32, 0.36), "mc6_emi_cyan", bucket="raw")
        t3.add_architectural_coping_drip_trim(a, center=(0.0, sy, deck_z + 1.44), length=62.0, width=0.45, height=0.16, joints=8)
        for lx in (-24.0, -8.0, 8.0, 24.0):
            b.beam((lx, sy, deck_z + 1.2), (lx, sy * 0.86, deck_z + 4.4), 0.32, 0.42, "mc6_slate_armor", bucket="detail")
            b.box((lx, sy * 0.84, deck_z + 4.2), (1.4, 0.22, 0.18), "mc6_emi_cyan", bucket="raw")
            t3.add_fresnel_strobe_beacon(a, center=(lx, sy * 0.92, deck_z + 1.54), radius=0.14, height=0.24, emitter_mat="emi_cyan")
    for px in (-18.0, 18.0):
        b.tapered_box(-24.0, 10.0, (7.6, 9.6), (5.2, 6.2), cut0=1.6, cut1=1.2,
                      off0=(px, 0.0), off1=(px, 0.0), mat="mc6_concrete_dark", bucket="mega")
        for sy in (-1.0, 1.0):
            b.beam((px, sy * 1.4, 8.5), (px, sy * 6.8, deck_z - 2.0), 3.6, 3.2, "mc6_pearl_cladding", bucket="mega")
            t3.add_gusset_bracket_rib(a, center=(px, sy * 3.1, 10.2), length=0.95, height=1.6, thick=0.14, flange_w=0.26, rot=(0.0, 0.0, -math.pi * 0.5 if sy < 0 else math.pi * 0.5))
        b.chamfer_box((px, 0.0, 9.8), (6.0, 7.2, 1.3), cut=1.2, mat="mc6_steel_blue", bucket="frame")
        # Street-level working transit utility boxes, corrugated inspection hatch & braided power loom on Y-pylons!
        t3.add_corrugated_ribbed_sheet_panel(a, center=(px, -3.52, 2.0), width=1.8, height=2.2, depth=0.09, ribs=6)
        t3.add_industrial_toggle_breaker_panel(a, center=(px + 1.5, -3.52, 1.8), width=0.58, height=0.72, depth=0.11)
        t3.add_cable_gland_junction_box(a, center=(px - 1.5, -3.52, 1.7), width=0.46, height=0.56, depth=0.11)
        t3.add_braided_hose_loom(a, p0=(px - 1.2, -3.45, 2.3), p1=(px - 0.4, -3.65, 5.5), p2=(px + 0.4, -3.65, 7.5), p3=(px + 1.0, -3.35, 9.5), radius=0.055, strands=3, n_clamps=4)
        t3.add_recessed_hex_bolt_plate(a, center=(px, +3.52, 2.4), width=1.4, height=1.1, thick=0.07, cols=3, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0))


# 13. `mc6_harbor_seawall_quay_64m` — Heavy Battered Alpine Harbor Seawall & Waterfront Quay!
def build_mc6_harbor_seawall_quay_64m(b: MegaBuilderV6) -> None:
    """64 m Heavy Working Harbor Seawall & Waterfront Quay w/ Tier-3 mooring hardware, bilge valves & drains."""
    a = _mc6_adapter(b, "working_class")
    wall_yz = [(-16.0, -24.0), (-11.0, -2.0), (-12.5, 0.0), (24.0, 0.0), (24.0, -24.0)]
    b.extrude_poly(wall_yz, 64.0, axis="X", center=(0.0, 0.0, 0.0), mat="mc6_concrete_dark", bucket="mega")
    b.box((0.0, 6.0, 0.12), (64.0, 35.0, 0.24), "mc6_concrete_light", bucket="shell")
    b.chamfer_box((0.0, -11.6, 0.35), (64.0, 2.2, 0.90), cut=0.35, mat="mc6_pearl_cladding", bucket="frame", axis="X")
    b.box((0.0, -12.75, -0.35), (62.0, 0.35, 0.35), "mc6_emi_cyan", bucket="raw")
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -12.45, 0.80), length=62.4, width=0.42, height=0.18, joints=8)
    # Recessed grated harbor quay drainage trench running along the apron deck
    t3.add_grated_trench_frame(a, center=(0.0, -8.5, 0.24), length=58.0, width=1.15, depth=0.10, bar_pitch=0.28)
    for px in (-24.0, 0.0, 24.0):
        b.tapered_box(-24.0, 0.4, (9.0, 12.0), (6.4, 7.5), cut0=1.6, cut1=1.2,
                      off0=(px, -14.0), off1=(px, -11.8), mat="mc6_concrete_light", bucket="mega")
        b.cylinder((px, -12.8, 1.05), 0.72, 1.15, "mc6_slate_armor", segs=18, bucket="smooth", r_top=0.88)
        b.cylinder((px, -12.8, 1.72), 0.96, 0.28, "mc6_brushed_champagne", segs=18, bucket="detail")
        t3.add_machined_anchor_flange(a, center=(px, -12.8, 0.42), outer_r=1.15, inner_r=0.70, height=0.18, bolt_count=10, gusset_count=5)
        t3.add_tie_down_d_ring_recess(a, center=(px + 2.2, -10.2, 0.24), size=0.62, depth=0.06, hazard_mat="hazard")
        t3.add_tie_down_d_ring_recess(a, center=(px - 2.2, -10.2, 0.24), size=0.62, depth=0.06, hazard_mat="hazard")
        t3.add_fresnel_strobe_beacon(a, center=(px, -11.4, 0.82), radius=0.16, height=0.34, emitter_mat="emi_amber")
        for fz in (-3.5, -7.5, -11.5):
            b.cylinder((px, -13.2 - (-fz * 0.16), fz), 0.55, 4.6, "mc6_gunmetal_mech", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    for ax in (-12.0, 12.0):
        b.box((ax, -13.0, -10.5), (14.5, 4.5, 11.0), "mc6_gunmetal_mech", bucket="shell")
        t3.add_corrugated_ribbed_sheet_panel(a, center=(ax, -15.32, -8.2), width=4.8, height=3.2, depth=0.14, ribs=9, sheet_mat="mc6_corrugated_steel")
        b.louver_bank((ax, -14.5, -9.5), 11.0, 6.2, depth=1.2, n_blades=6, facing="-Y")
        b.box((ax, -14.2, -5.2), (12.0, 0.6, 0.55), "mc6_emi_gold", bucket="raw")
        # Working quay shore-power & bilge manifold stations on deck
        t3.add_flanged_pipe_elbow_manifold(a, center=(ax - 2.5, -6.4, 0.72), pipe_r=0.18, bend_r=0.34, angle_deg=90.0)
        t3.add_rotary_handwheel_valve(a, center=(ax - 2.5, -6.82, 1.05), radius=0.24, rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="hazard")
        t3.add_industrial_toggle_breaker_panel(a, center=(ax + 1.8, -6.2, 0.88), width=0.62, height=0.76, depth=0.16)
        t3.add_cable_gland_junction_box(a, center=(ax + 2.8, -6.2, 0.82), width=0.46, height=0.56, depth=0.14)
        for pz in (-13.0, -14.4):
            b.tube((ax - 7.0, -14.6, pz), (ax + 7.0, -14.6, pz), 0.38, "mc6_pearl_trim", segs=12, bucket="smooth")
    b.safety_rail_run((-30.0, -10.8, 0.35), (30.0, -10.8, 0.35), height=1.2, post_step=4.0)


# ===========================================================================
# COMPLETE 13-MODULE REGISTRY, CACHE & INSTANCING API
# ===========================================================================
MC6_CATALOG: list[dict[str, Any]] = [
    {"id": "mc6_aspire_loop_arch_420m",            "tier": "A_hero_landmark",   "builder": build_mc6_aspire_loop_arch_420m},
    {"id": "mc6_airfoil_blade_310m",               "tier": "A_hero_landmark",   "builder": build_mc6_airfoil_blade_310m},
    {"id": "mc6_corporate_ziggurat_440m",          "tier": "A_hero_landmark",   "builder": build_mc6_corporate_ziggurat_440m},
    {"id": "mc6_bevel_hood_monolith_130m",         "tier": "B_bespoke_midrise", "builder": build_mc6_bevel_hood_monolith_130m},
    {"id": "mc6_cornice_pilaster_tower_175m",      "tier": "B_bespoke_midrise", "builder": build_mc6_cornice_pilaster_tower_175m},
    {"id": "mc6_cornice_pilaster_slim_145m",       "tier": "B_bespoke_midrise", "builder": build_mc6_cornice_pilaster_slim_145m},
    {"id": "mc6_hooded_slate_slab_155m",           "tier": "B_bespoke_midrise", "builder": build_mc6_hooded_slate_slab_155m},
    {"id": "mc6_double_wide_civic_plaza_hall_72m", "tier": "B_bespoke_civic",   "builder": build_mc6_double_wide_civic_plaza_hall_72m},
    {"id": "mc6_curved_louver_wing_92m",           "tier": "B_bespoke_civic",   "builder": build_mc6_curved_louver_wing_92m},
    {"id": "mc6_arcology_biodome_96m",             "tier": "B_bespoke_civic",   "builder": build_mc6_arcology_biodome_96m},
    {"id": "mc6_unified_skyport_apron_180m",       "tier": "B_infrastructure",  "builder": build_mc6_unified_skyport_apron_180m},
    {"id": "mc6_elevated_maglev_viaduct_64m",      "tier": "B_infrastructure",  "builder": build_mc6_elevated_maglev_viaduct_64m},
    {"id": "mc6_harbor_seawall_quay_64m",          "tier": "B_infrastructure",  "builder": build_mc6_harbor_seawall_quay_64m},
]


def _mesh_tri_count(mesh: bpy.types.Mesh) -> int:
    mesh.calc_loop_triangles()
    return len(mesh.loop_triangles)


def _mesh_bounds(mesh: bpy.types.Mesh) -> tuple[list[float], list[float]]:
    if not mesh.vertices:
        return [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    return [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)], [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)]


def build_mc6_kit_cache(
    theme: str = "alpine_day",
    *,
    export_dir: str | None = None,
    module_ids: list[str] | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, bpy.types.Material], dict[str, Any]]:
    """Builds all 13 Megacity v6 bespoke sculptural modules, optionally exporting GLBs + manifest JSON."""
    mats = build_mc6_materials(theme)
    targets = [s for s in MC6_CATALOG if (module_ids is None or s["id"] in module_ids)]
    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    cache: dict[str, bpy.types.Mesh] = {}
    manifest_mods: list[dict[str, Any]] = []
    total_tris = 0

    for idx, spec in enumerate(targets, 1):
        mid = spec["id"]
        t0 = time.time()
        b = MegaBuilderV6(mid)
        spec["builder"](b)
        mesh = b.finish(mats)
        cache[mid] = mesh

        tris = _mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = _mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 2) for i in range(3)]
        slot_keys = json.loads(mesh.get("mc6_slot_keys", "[]"))
        total_tris += tris

        if export_dir:
            tmp = bpy.data.objects.new(mid, mesh)
            bpy.context.scene.collection.objects.link(tmp)
            export_glb(tmp, os.path.join(export_dir, f"{mid}.glb"))
            bpy.data.objects.remove(tmp, do_unlink=True)

        manifest_mods.append({
            "index": idx,
            "id": mid,
            "tier": spec["tier"],
            "tris": tris,
            "verts": verts,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size,
            "materials": slot_keys,
            "glb": f"{mid}.glb" if export_dir else None,
        })
        if verbose:
            print(
                f"[megacity_v6_kit] ({idx:02d}/{len(targets):02d}) {mid:38s} | "
                f"{tris:7,d} tris | {size[0]:6.1f}x{size[1]:6.1f}x{size[2]:6.1f}m | {time.time() - t0:.2f}s",
                flush=True,
            )

    manifest = {
        "library": "SpaceGame_Megacity_v6_NewBabbageUltimate",
        "version": "6.0",
        "theme": theme,
        "module_count": len(manifest_mods),
        "total_unique_tris": total_tris,
        "avg_tris_per_module": round(total_tris / max(1, len(manifest_mods)), 1),
        "modules": manifest_mods,
    }
    if export_dir:
        mpath = os.path.join(export_dir, "megacity_v6_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[megacity_v6_kit] Manifest written: {mpath} "
                f"({len(manifest_mods)} modules, {total_tris:,d} total unique tris)",
                flush=True,
            )
    return cache, mats, manifest


def stamp_mc6(
    cache: dict[str, bpy.types.Mesh],
    module_id: str,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
    collection: bpy.types.Collection | None = None,
    mat_overrides: dict[str, bpy.types.Material] | None = None,
    name: str | None = None,
) -> bpy.types.Object:
    mesh = cache[module_id]
    obj = bpy.data.objects.new(name or module_id, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    if isinstance(scale, (int, float)):
        obj.scale = Vector((float(scale), float(scale), float(scale)))
    else:
        obj.scale = Vector(scale)

    target_col = collection if collection is not None else bpy.context.scene.collection
    target_col.objects.link(obj)

    if mat_overrides:
        slot_keys = json.loads(mesh.get("mc6_slot_keys", "[]"))
        for idx, sk in enumerate(slot_keys):
            if sk in mat_overrides and idx < len(obj.material_slots):
                obj.material_slots[idx].link = "OBJECT"
                obj.material_slots[idx].material = mat_overrides[sk]
    return obj


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build & export Megacity v6 New Babbage Ultimate kit GLBs.")
    parser.add_argument("--out-dir", default=MC6_OUT_DIR)
    parser.add_argument("--theme", default="alpine_day")
    args = parser.parse_args(argv)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    t0 = time.time()
    _, _, manifest = build_mc6_kit_cache(theme=args.theme, export_dir=args.out_dir, verbose=True)
    print(
        f"[megacity_v6_kit] DONE: {manifest['module_count']} modules, "
        f"{manifest['total_unique_tris']:,d} unique tris in {time.time() - t0:.1f}s",
        flush=True,
    )


if __name__ == "__main__":
    main()

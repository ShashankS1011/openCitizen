"""Port Meridian (Arden Capital) Bespoke Monumental Landmarks Kit (`meridian_landmarks_kit.py`).

Purpose-sculpts and exports the 2 Capital-Only Signature Monumental Landmarks of Port Meridian
(Seat of the Arden Concord) into `SourceAssets/generated/cities/arden_meridian/`:
  1. `mer_concord_spire_540m.glb`   — The Concord Spire (540 m Iconic Central Tower):
     Sweeping tri-fluted warm-limestone & brushed slate-titanium exoskeleton legs, triple glowing
     vertical atrium canyons & glazed core with 3D spandrel bands + 6 sky-garden terrace cutouts,
     cantilevered 380 m Sky-Ring Observation Gallery (92 m diameter panoramic halo), and soaring
     tri-blade orbital comms crown & aviation beacon pinnacle.
  2. `mer_concord_capitol_140m.glb` — The Arden Concord Capitol & Senate Plaza (140 m × 112 m × 72 m):
     Grand 3-tier limestone-and-slate terraced waterfront plaza with reflection pools & grand stairs,
     sweeping curved symmetrical Senate Assembly Wings, 8-column Grand Portico with real open walkable
     Capitol Atrium Lobby, 16-ribbed fluted glass-and-limestone Senate Chamber Dome + Concord Lantern
     finial, and central 18 m Glowing Concord Astrolabe Monument on the forecourt!

All Permanent Manmade Design Laws (`Docs/MODULAR_GRAMMAR.md`) enforced:
  - 100% world-aligned dual-scale CC0 scanned PBR (`SourceAssets/pbr_library/`) + triplanar
    architectural panel seam grids + temperate Arden moss/rain patina (ZERO bare slabs!)
  - ZERO `dark_metal` (diamond-plate tread) anywhere on armor/stone/trim/roofs
  - Distinct material datablocks per slot, Blender 5.2.1-safe bmesh + bevel buckets + box UVs

Usage (NEVER run local Mac Blender — run on AWS cloud worker!):
    python3 Tools/cloud_blender.py blender Tools/blender/loc_kit/meridian_landmarks_kit.py \
      --sync-out SourceAssets/generated/cities/arden_meridian
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

MER_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "cities", "arden_meridian")

# ---------------------------------------------------------------------------
# Monumental Bevel Buckets & Canonical Arden Temperate Civic Material Slots
# ---------------------------------------------------------------------------
MER_BUCKETS: dict[str, tuple[float, int, float]] = {
    "mega":   (0.32, 3, 26.0),  # Colossal exoskeleton piers, Capitol plinths, dome drum
    "shell":  (0.14, 3, 25.0),  # Architectural carapaces, cornices, wing walls, sky-ring hull
    "frame":  (0.05, 2, 26.0),  # Columns, mullions, trusses, recessed seams, astrolabe rings
    "detail": (0.018, 2, 30.0), # Fine louvers, railings, pinnacle masts, balustrades
    "smooth": (0.0,  0, 58.0),  # Lofted curved ribs, fluted dome shells, astrolabe sphere
    "raw":    (0.0,  0, 32.0),  # Curtain glass, clear glass, emissive channels, water pools
}

MER_SLOTS: list[str] = [
    "mer_limestone_cladding",  # Warm pearl-limestone civic composite (panelized + subtle Arden moss)
    "mer_limestone_trim",      # Brighter satin ivory-limestone ribs, colonnades & cornice caps
    "mer_slate_titanium",      # Satin brushed slate-titanium exoskeleton & dome structural ribs
    "mer_gunmetal_mech",       # Deep forged slate-gunmetal trusses, louvers & recessed seam reveals
    "mer_concrete_seawall",    # Heavy battered coastal seawall & retaining concrete w/ temperate moss
    "mer_concrete_plaza",      # Light warm architectural limestone-concrete terrace paving
    "mer_terrazzo_dark",       # Honed dark emerald-charcoal stone plaza inlays & Capitol lobby floor
    "mer_champagne_gold",      # Brushed champagne-gold titanium accents, Astrolabe & Spire halo trim
    "mer_cedar_soffit",        # Warm cedar wood-slat architectural soffits & interior ceiling coffers
    "mer_glass_curtain",       # Emerald-teal sky-reflecting curtain glass w/ subtle warm interior life
    "mer_glass_atrium",        # Luminous frosted emerald-gold atrium canyons & Senate dome skylights
    "mer_glass_clear",         # Ultra-clear panoramic glass (Observation Gallery & Capitol Lobby)
    "mer_pad_deck",            # Real asphalt + sci-fi octagonal pad reticle (ZERO helicopter 'H'!)
    "mer_emi_gold",            # Warm civic golden-amber cove / soffit / astrolabe glow
    "mer_emi_cyan",            # Crisp emerald-cyan vertical chamfer / transit guideway light
    "mer_emi_beacon",          # Aviation ruby-red pinnacle beacon
    "mer_foliage_emerald",     # Lush Arden emerald sky-garden & terrace greenery
    "mer_water_pool",          # Mirror-calm dark reflective Capitol forecourt water basins
]
MER_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(MER_SLOTS)}


# ---------------------------------------------------------------------------
# World-Space Dual-Scale Scanned PBR + Panel Grid + Arden Temperate Moss Shader
# ZERO `dark_metal` (diamond-plate) anywhere!
# ---------------------------------------------------------------------------
def _make_arden_civic_material(
    name: str,
    base_id: str,
    *,
    tint: tuple[float, float, float],
    metallic: float = 0.12,
    rough_lo: float = 0.30,
    rough_hi: float = 0.68,
    rough_bias: float = 0.0,
    scan_scale: float = 0.40,
    bump_strength: float = 0.72,
    panel_scale: float = 0.12,
    panel_seam_strength: float = 0.56,
    panel_var: float = 0.070,
    moss_amount: float = 0.22,
    grime_amount: float = 0.26,
) -> bpy.types.Material:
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
    out.location = (1880, 120)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1560, 120)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.48)
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.04 if metallic < 0.35 else 0.0)
    pbr._set_input_if_exists(bsdf, "Coat Roughness", 0.36)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1620, -240)

    # World-space metric mapping: consistent texel density from 2 m lobby to 540 m spire!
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
        node.projection_blend = 0.24
        nt.links.new(mapping.outputs["Vector"], node.inputs["Vector"])
        return node

    n_col = _add_scan_tex("col", "sRGB", (-1020, 520))
    n_ao = _add_scan_tex("ao", "Non-Color", (-1020, 220))
    n_rough = _add_scan_tex("rough", "Non-Color", (-1020, -80))
    n_nor = _add_scan_tex("nor_gl", "Non-Color", (-1020, -380))
    n_disp = _add_scan_tex("disp", "Non-Color", (-1020, -680))

    # 1. Base scanned albedo + tint + AO
    if n_col is not None:
        col_sock = n_col.outputs["Color"]
        if base_id == "brushed_titanium":
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.location = (-760, 540)
            hsv.inputs["Saturation"].default_value = 0.20
            hsv.inputs["Value"].default_value = 2.50
            nt.links.new(col_sock, hsv.inputs["Color"])
            col_sock = pbr._mix_rgba(nt, "MIX", 0.34, hsv.outputs["Color"], (0.72, 0.74, 0.76), loc=(-600, 540))
        elif base_id == "painted_steel":
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.location = (-760, 540)
            hsv.inputs["Saturation"].default_value = 0.18
            hsv.inputs["Value"].default_value = 1.60
            nt.links.new(col_sock, hsv.inputs["Color"])
            col_sock = pbr._mix_rgba(nt, "MIX", 0.70, col_sock, hsv.outputs["Color"], loc=(-600, 540))
        col_sock = pbr._mix_rgba(nt, "MULTIPLY", 1.0, col_sock, tint, loc=(-440, 520))
    else:
        col_sock = tint

    if n_ao is not None:
        col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.54, col_sock, n_ao.outputs["Color"], loc=(-280, 520))

    # Dual-scale macro breakup (eliminates tiling at 540 m while keeping close grain crisp!)
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-800, 820)
    n_macro.inputs["Scale"].default_value = 0.032
    n_macro.inputs["Detail"].default_value = 5.0
    n_macro.inputs["Roughness"].default_value = 0.62
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    n_mid = nt.nodes.new("ShaderNodeTexNoise")
    n_mid.location = (-800, 1020)
    n_mid.inputs["Scale"].default_value = 0.24
    n_mid.inputs["Detail"].default_value = 6.0
    n_mid.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n_mid.inputs["Vector"])

    macro_f = pbr._mix_float(nt, 0.44, n_macro.outputs["Fac"], n_mid.outputs["Fac"], loc=(-580, 880))
    macro_tint = pbr._mix_rgba(
        nt, "MIX", macro_f,
        (0.86, 0.87, 0.85),
        (1.07, 1.06, 1.03),
        loc=(-380, 860), clamp_result=False,
    )
    col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.76, col_sock, macro_tint, loc=(-120, 540))

    # 2. World-aligned triplanar architectural cladding panel seams (XZ + YZ + XY)
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-1320, -1040)
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-1320, -1260)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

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
        br.inputs["Brick Width"].default_value = 1.70
        br.inputs["Row Height"].default_value = 0.80
        br.inputs["Mortar Size"].default_value = 0.011
        br.inputs["Mortar Smooth"].default_value = 0.14
        br.inputs["Color1"].default_value = (1.0 - panel_var, 1.0 - panel_var * 0.9, 1.0 - panel_var * 0.8, 1.0)
        br.inputs["Color2"].default_value = (1.0 + panel_var * 0.65, 1.0 + panel_var * 0.62, 1.0 + panel_var * 0.55, 1.0)
        br.inputs["Mortar"].default_value = (0.38, 0.40, 0.42, 1.0)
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

    # 3. Roughness
    if n_rough is not None:
        r_raw = pbr._math(nt, "ADD", n_rough.outputs["Color"], rough_bias, loc=(-540, -80))
    else:
        r_raw = pbr._math(nt, "ADD", 0.5 * (rough_lo + rough_hi), rough_bias, loc=(-540, -80))
    r_var = pbr._math(nt, "MULTIPLY", pbr._math(nt, "SUBTRACT", macro_f, 0.5, loc=(-420, -200)), 0.18, loc=(-260, -200))
    r_comb = pbr._math(nt, "ADD", r_raw, r_var, loc=(-120, -120))
    r_seam = pbr._mix_float(nt, pbr._math(nt, "MULTIPLY", panel_seam, panel_seam_strength, loc=(20, -240), use_clamp=True), r_comb, 0.88, loc=(160, -120))
    rough_sock = pbr._map_range(nt, r_seam, rough_lo, rough_hi, rough_lo, rough_hi, loc=(320, -120), clamp=True)
    metal_sock = pbr._math(nt, "ADD", float(metallic), 0.0, loc=(320, -340), use_clamp=True)

    # 4. Crisp scanned normal + height bump + panel groove bump
    normal_sock = None
    if n_nor is not None and bump_strength > 1e-4:
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (-520, -440)
        nmap.inputs["Strength"].default_value = bump_strength * 0.78
        nt.links.new(n_nor.outputs["Color"], nmap.inputs["Color"])
        normal_sock = nmap.outputs["Normal"]
    if n_disp is not None and bump_strength > 1e-4:
        b1 = nt.nodes.new("ShaderNodeBump")
        b1.location = (-280, -560)
        b1.inputs["Strength"].default_value = bump_strength * 0.62
        b1.inputs["Distance"].default_value = 0.032
        nt.links.new(n_disp.outputs["Color"], b1.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, b1.inputs["Normal"])
        normal_sock = b1.outputs["Normal"]
    if panel_seam_strength > 1e-3:
        b2 = nt.nodes.new("ShaderNodeBump")
        b2.location = (60, -560)
        b2.invert = True
        b2.inputs["Strength"].default_value = min(0.88, panel_seam_strength * 0.92)
        b2.inputs["Distance"].default_value = 0.042
        nt.links.new(panel_seam, b2.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, b2.inputs["Normal"])
        normal_sock = b2.outputs["Normal"]

    # 5. Crevice AO weathering + Arden Temperate upward moss patina
    ao_node = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_node.samples = 8
    ao_node.only_local = True
    ao_node.location = (440, 260)
    ao_node.inputs["Distance"].default_value = 3.2
    ao_cav = pbr._map_range(nt, pbr._math(nt, "SUBTRACT", 1.0, ao_node.outputs["AO"], loc=(580, 260)), 0.08, 0.72, 0.0, 1.0, loc=(720, 260))

    if grime_amount > 1e-3:
        g_fac = pbr._math(nt, "MULTIPLY", ao_cav, grime_amount, loc=(880, 260), use_clamp=True)
        col_sock = pbr._mix_rgba(nt, "MIX", g_fac, col_sock, (0.14, 0.16, 0.14), loc=(1040, 480))
        rough_sock = pbr._mix_float(nt, g_fac, rough_sock, 0.88, loc=(1040, -120))

    if moss_amount > 1e-3:
        up_mask = pbr._map_range(nt, sep_n.outputs["Z"], 0.62, 0.90, 0.0, 1.0, loc=(580, 40), interp="SMOOTHSTEP")
        m_noise = pbr._map_range(nt, macro_f, 0.36, 0.74, 0.0, 1.0, loc=(580, -80), interp="SMOOTHSTEP")
        moss_f = pbr._math(
            nt, "MULTIPLY",
            pbr._math(nt, "MULTIPLY", up_mask, m_noise, loc=(760, 0), use_clamp=True),
            moss_amount,
            loc=(920, 0), use_clamp=True,
        )
        col_sock = pbr._mix_rgba(nt, "MIX", moss_f, col_sock, (0.14, 0.24, 0.11), loc=(1240, 460))
        rough_sock = pbr._mix_float(nt, moss_f, rough_sock, 0.92, loc=(1240, -120))
        metal_sock = pbr._mix_float(nt, moss_f, metal_sock, 0.0, loc=(1240, -300))

    nt.links.new(col_sock, bsdf.inputs["Base Color"])
    nt.links.new(rough_sock, bsdf.inputs["Roughness"])
    nt.links.new(metal_sock, bsdf.inputs["Metallic"])
    if normal_sock is not None:
        nt.links.new(normal_sock, bsdf.inputs["Normal"])

    mat.use_fake_user = True
    return mat


def _make_arden_curtain_glass(name: str, *, twilight: bool = False) -> bpy.types.Material:
    """Emerald-teal reflective curtain glass with realistic per-floor warm inhabited interior glow."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (0.05, 0.14, 0.16, 1.0)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1120, 80)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (820, 80)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Deep emerald-slate reflective architectural glazing
    bsdf.inputs["Base Color"].default_value = (0.028, 0.072, 0.088, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.72 if not twilight else 0.56
    bsdf.inputs["Roughness"].default_value = 0.055
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.55)
    pbr._set_input_if_exists(bsdf, "Coat Roughness", 0.03)
    pbr._set_input_if_exists(bsdf, "IOR", 1.52)

    # Procedural inhabited floor-window warm golden/cool interior lights!
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-780, -180)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-560, -180)
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    comb.location = (-360, -180)
    xy_sum = pbr._math(nt, "ADD", sep.outputs["X"], sep.outputs["Y"], loc=(-440, -40))
    nt.links.new(xy_sum, comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])

    br = nt.nodes.new("ShaderNodeTexBrick")
    br.location = (-140, -180)
    br.offset = 0.35
    br.inputs["Scale"].default_value = 0.28
    br.inputs["Brick Width"].default_value = 1.45
    br.inputs["Row Height"].default_value = 1.05
    br.inputs["Mortar Size"].default_value = 0.16
    br.inputs["Mortar Smooth"].default_value = 0.05
    br.inputs["Color1"].default_value = (1.00, 0.80, 0.48, 1.0)
    br.inputs["Color2"].default_value = (0.58, 0.88, 0.86, 1.0)
    br.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(comb.outputs["Vector"], br.inputs["Vector"])

    # Vary lit offices organically via coarse 3D noise
    n_occ = nt.nodes.new("ShaderNodeTexNoise")
    n_occ.location = (-140, -460)
    n_occ.inputs["Scale"].default_value = 0.11
    n_occ.inputs["Detail"].default_value = 3.0
    nt.links.new(geom.outputs["Position"], n_occ.inputs["Vector"])

    occ_mask = pbr._map_range(
        nt, n_occ.outputs["Fac"],
        0.46 if not twilight else 0.34,
        0.64 if not twilight else 0.56,
        0.0, 1.0, loc=(120, -420), interp="SMOOTHSTEP",
    )
    not_mortar = pbr._math(nt, "SUBTRACT", 1.0, br.outputs["Fac"], loc=(120, -220), use_clamp=True)
    lit_mask = pbr._math(nt, "MULTIPLY", occ_mask, not_mortar, loc=(320, -300), use_clamp=True)
    emi_str = pbr._math(nt, "MULTIPLY", lit_mask, 1.15 if not twilight else 5.20, loc=(520, -300))

    if bsdf.inputs.get("Emission Color") is not None:
        nt.links.new(br.outputs["Color"], bsdf.inputs["Emission Color"])
    if bsdf.inputs.get("Emission Strength") is not None:
        nt.links.new(emi_str, bsdf.inputs["Emission Strength"])

    mat.use_fake_user = True
    return mat


def _make_clear_arch_glass(name: str, tint=(0.74, 0.90, 0.88), roughness=0.04) -> bpy.types.Material:
    """Anti-reflective clear architectural glass with 100% transparent Cycles shadow pass."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (420, 0)
    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (120, 260)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (120, 80)
    transp.inputs["Color"].default_value = (0.94, 0.98, 0.97, 1.0)
    glass = nt.nodes.new("ShaderNodeBsdfPrincipled")
    glass.location = (80, -180)
    glass.inputs["Base Color"].default_value = (*tint, 1.0)
    glass.inputs["Roughness"].default_value = roughness
    pbr._set_input_if_exists(glass, "Transmission Weight", 0.88)
    pbr._set_input_if_exists(glass, "IOR", 1.48)
    pbr._set_input_if_exists(glass, "Alpha", 0.34)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(glass.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    mat.use_fake_user = True
    return mat


def _make_reflection_pool_water(name: str) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (0.015, 0.075, 0.082, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.025
    bsdf.inputs["Metallic"].default_value = 0.05
    pbr._set_input_if_exists(bsdf, "IOR", 1.333)
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.90)
    pbr._set_input_if_exists(bsdf, "Coat Roughness", 0.02)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-440, -160)
    n_rip = nt.nodes.new("ShaderNodeTexNoise")
    n_rip.location = (-220, -160)
    n_rip.inputs["Scale"].default_value = 1.8
    n_rip.inputs["Detail"].default_value = 4.0
    nt.links.new(geom.outputs["Position"], n_rip.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (20, -160)
    bump.inputs["Strength"].default_value = 0.04
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(n_rip.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mat.use_fake_user = True
    return mat


def _make_arden_atrium_glass(name: str, *, twilight: bool = False) -> bpy.types.Material:
    """Glossy architectural emerald-teal atrium & Senate dome skylight glass:
    deep reflective emerald architectural glass in daylight with warm inner depth,
    transforming into a radiant warm-gold civic beacon in blue-hour twilight!"""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (340, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (0.035, 0.145, 0.165, 1.0) if not twilight else (0.14, 0.20, 0.22, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.65 if not twilight else 0.20
    bsdf.inputs["Roughness"].default_value = 0.06
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.85)
    pbr._set_input_if_exists(bsdf, "Coat Roughness", 0.025)
    if bsdf.inputs.get("Emission Color") is not None:
        bsdf.inputs["Emission Color"].default_value = (1.00, 0.80, 0.44, 1.0) if twilight else (0.28, 0.72, 0.68, 1.0)
    if bsdf.inputs.get("Emission Strength") is not None:
        bsdf.inputs["Emission Strength"].default_value = 5.8 if twilight else 0.28
    mat.use_fake_user = True
    return mat


def build_meridian_materials(*, twilight: bool = False) -> dict[str, bpy.types.Material]:
    """Builds the unified Arden Temperate Coastal Civic PBR material palette."""
    suf = "_Tw" if twilight else "_Day"
    emi_mult = 2.6 if twilight else 1.0
    mats: dict[str, bpy.types.Material] = {
        "mer_limestone_cladding": _make_arden_civic_material(
            f"MER_LimestoneClad{suf}", "concrete_brutalist",
            tint=(0.86, 0.82, 0.75), metallic=0.06, rough_lo=0.38, rough_hi=0.72,
            scan_scale=0.38, bump_strength=0.74, panel_scale=0.11, panel_seam_strength=0.60,
            panel_var=0.068, moss_amount=0.14, grime_amount=0.24,
        ),
        "mer_limestone_trim": _make_arden_civic_material(
            f"MER_LimestoneTrim{suf}", "adobe_plaster",
            tint=(0.93, 0.90, 0.83), metallic=0.08, rough_lo=0.28, rough_hi=0.58,
            scan_scale=0.45, bump_strength=0.60, panel_scale=0.16, panel_seam_strength=0.48,
            panel_var=0.048, moss_amount=0.08, grime_amount=0.18,
        ),
        "mer_slate_titanium": _make_arden_civic_material(
            f"MER_SlateTitanium{suf}", "brushed_titanium",
            tint=(0.24, 0.30, 0.35), metallic=0.78, rough_lo=0.24, rough_hi=0.48,
            scan_scale=0.52, bump_strength=0.56, panel_scale=0.14, panel_seam_strength=0.54,
            panel_var=0.060, moss_amount=0.05, grime_amount=0.22,
        ),
        "mer_gunmetal_mech": _make_arden_civic_material(
            f"MER_GunmetalMech{suf}", "brushed_titanium",
            tint=(0.13, 0.16, 0.19), metallic=0.84, rough_lo=0.32, rough_hi=0.58,
            scan_scale=0.60, bump_strength=0.64, panel_scale=0.20, panel_seam_strength=0.45,
            panel_var=0.050, moss_amount=0.04, grime_amount=0.32,
        ),
        "mer_concrete_seawall": _make_arden_civic_material(
            f"MER_ConcreteSeawall{suf}", "concrete_brutalist",
            tint=(0.40, 0.43, 0.39), metallic=0.0, rough_lo=0.62, rough_hi=0.92,
            scan_scale=0.34, bump_strength=0.88, panel_scale=0.09, panel_seam_strength=0.64,
            panel_var=0.080, moss_amount=0.42, grime_amount=0.44,
        ),
        "mer_concrete_plaza": _make_arden_civic_material(
            f"MER_ConcretePlaza{suf}", "sandstone_block",
            tint=(0.74, 0.72, 0.67), metallic=0.0, rough_lo=0.52, rough_hi=0.82,
            scan_scale=0.42, bump_strength=0.72, panel_scale=0.18, panel_seam_strength=0.56,
            panel_var=0.060, moss_amount=0.12, grime_amount=0.20,
        ),
        "mer_terrazzo_dark": _make_arden_civic_material(
            f"MER_TerrazzoDark{suf}", "concrete_brutalist",
            tint=(0.18, 0.22, 0.22), metallic=0.06, rough_lo=0.18, rough_hi=0.40,
            scan_scale=0.55, bump_strength=0.38, panel_scale=0.22, panel_seam_strength=0.44,
            panel_var=0.045, moss_amount=0.0, grime_amount=0.14,
        ),
        "mer_champagne_gold": _make_arden_civic_material(
            f"MER_ChampagneGold{suf}", "brushed_titanium",
            tint=(0.82, 0.68, 0.40), metallic=0.88, rough_lo=0.18, rough_hi=0.38,
            scan_scale=0.65, bump_strength=0.42, panel_scale=0.20, panel_seam_strength=0.32,
            panel_var=0.035, moss_amount=0.0, grime_amount=0.12,
        ),
        "mer_cedar_soffit": _make_arden_civic_material(
            f"MER_CedarSoffit{suf}", "weathered_wood",
            tint=(0.56, 0.36, 0.22), metallic=0.0, rough_lo=0.52, rough_hi=0.80,
            scan_scale=0.68, bump_strength=0.66, panel_scale=0.30, panel_seam_strength=0.28,
            panel_var=0.050, moss_amount=0.0, grime_amount=0.16,
        ),
        "mer_glass_curtain": _make_arden_curtain_glass(f"MER_GlassCurtain{suf}", twilight=twilight),
        "mer_glass_atrium": _make_arden_atrium_glass(f"MER_GlassAtrium{suf}", twilight=twilight),
        "mer_glass_clear": _make_clear_arch_glass(f"MER_GlassClear{suf}"),
        "mer_pad_deck": pbr.make_scifi_pad_material(f"MER_PadDeck{suf}", climate="temperate", wealth=0.90),
        "mer_emi_gold": pbr.get_emissive_material(f"MER_EmiGold{suf}", (1.00, 0.78, 0.38), strength=7.5 * emi_mult),
        "mer_emi_cyan": pbr.get_emissive_material(f"MER_EmiCyan{suf}", (0.18, 0.94, 0.88), strength=7.2 * emi_mult),
        "mer_emi_beacon": pbr.get_emissive_material(f"MER_EmiBeacon{suf}", (1.00, 0.16, 0.08), strength=14.0 * emi_mult),
        "mer_foliage_emerald": _make_arden_civic_material(
            f"MER_FoliageEmerald{suf}", "desert_dirt",
            tint=(0.09, 0.24, 0.08), metallic=0.0, rough_lo=0.66, rough_hi=0.92,
            scan_scale=1.20, bump_strength=0.75, panel_scale=0.0, panel_seam_strength=0.0,
            moss_amount=0.35, grime_amount=0.10,
        ),
        "mer_water_pool": _make_reflection_pool_water(f"MER_WaterPool{suf}"),
    }
    return mats


# ---------------------------------------------------------------------------
# Monumental BMesh Builder Utility
# ---------------------------------------------------------------------------
class MonumentBuilder:
    def __init__(self, name: str, mats: dict[str, bpy.types.Material]) -> None:
        self.name = name
        self.mats = mats
        self.buckets: dict[str, bmesh.types.BMesh] = {k: bmesh.new() for k in MER_BUCKETS}

    def bm(self, bucket: str) -> bmesh.types.BMesh:
        return self.buckets[bucket]

    def _slot(self, mat_slot: str) -> int:
        return MER_SLOT_IDX[mat_slot]

    def add_box(
        self,
        bucket: str,
        mat_slot: str,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        bm = self.bm(bucket)
        mat_i = self._slot(mat_slot)
        m = (
            Matrix.Translation(Vector(center))
            @ Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix().to_4x4()
            @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
        )
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        for f in bm.faces:
            if all(v in verts for v in f.verts):
                f.material_index = mat_i

    def add_prism(
        self,
        bucket: str,
        mat_slot: str,
        center: tuple[float, float, float],
        r_bot: float,
        r_top: float,
        height: float,
        segments: int = 12,
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        bm = self.bm(bucket)
        mat_i = self._slot(mat_slot)
        m = (
            Matrix.Translation(Vector(center))
            @ Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix().to_4x4()
        )
        res = bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=False,
            segments=segments,
            radius1=r_bot,
            radius2=r_top,
            depth=height,
            matrix=m,
        )
        verts = set(res["verts"])
        for f in bm.faces:
            if all(v in verts for v in f.verts):
                f.material_index = mat_i

    def add_loft(
        self,
        bucket: str,
        mat_slot: str,
        rings: list[list[tuple[float, float, float]]],
        *,
        cap_bottom: bool = True,
        cap_top: bool = True,
    ) -> None:
        """Lofts a watertight polyhedral shell through ordered vertex rings."""
        bm = self.bm(bucket)
        mat_i = self._slot(mat_slot)
        bm_rings = [[bm.verts.new(Vector(p)) for p in ring] for ring in rings]
        n = len(bm_rings[0])
        for r0, r1 in zip(bm_rings[:-1], bm_rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                try:
                    f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
                    f.material_index = mat_i
                except ValueError:
                    pass
        if cap_bottom and n >= 3:
            try:
                f = bm.faces.new(list(reversed(bm_rings[0])))
                f.material_index = mat_i
            except ValueError:
                pass
        if cap_top and n >= 3:
            try:
                f = bm.faces.new(bm_rings[-1])
                f.material_index = mat_i
            except ValueError:
                pass

    def add_ring_band(
        self,
        bucket: str,
        mat_slot: str,
        center_z: float,
        r_in_bot: float,
        r_out_bot: float,
        r_in_top: float,
        r_out_top: float,
        height: float,
        segments: int = 36,
        cx: float = 0.0,
        cy: float = 0.0,
        phase_rad: float = 0.0,
    ) -> None:
        """Watertight annular ring band (for Sky-Ring Observation Gallery, Astrolabe rings, Dome collars)."""
        bm = self.bm(bucket)
        mat_i = self._slot(mat_slot)
        z0 = center_z - 0.5 * height
        z1 = center_z + 0.5 * height
        vi0, vo0, vi1, vo1 = [], [], [], []
        for s in range(segments):
            th = phase_rad + 2.0 * math.pi * s / segments
            ct, st = math.cos(th), math.sin(th)
            vi0.append(bm.verts.new(Vector((cx + r_in_bot * ct, cy + r_in_bot * st, z0))))
            vo0.append(bm.verts.new(Vector((cx + r_out_bot * ct, cy + r_out_bot * st, z0))))
            vi1.append(bm.verts.new(Vector((cx + r_in_top * ct, cy + r_in_top * st, z1))))
            vo1.append(bm.verts.new(Vector((cx + r_out_top * ct, cy + r_out_top * st, z1))))
        for s in range(segments):
            ns = (s + 1) % segments
            quads = [
                (vo0[s], vo0[ns], vo1[ns], vo1[s]),  # outer
                (vi0[ns], vi0[s], vi1[s], vi1[ns]),  # inner
                (vi1[s], vo1[s], vo1[ns], vi1[ns]),  # top
                (vo0[s], vi0[s], vi0[ns], vo0[ns]),  # bottom
            ]
            for q in quads:
                try:
                    f = bm.faces.new(q)
                    f.material_index = mat_i
                except ValueError:
                    pass

    def add_arc_wall(
        self,
        bucket: str,
        mat_slot: str,
        cx: float,
        cy: float,
        r_in: float,
        r_out: float,
        z0: float,
        z1: float,
        ang0_deg: float,
        ang1_deg: float,
        steps: int = 16,
    ) -> None:
        """Curved architectural arc wing solid."""
        bm = self.bm(bucket)
        mat_i = self._slot(mat_slot)
        vi0, vo0, vi1, vo1 = [], [], [], []
        for k in range(steps + 1):
            t = k / steps
            th = math.radians(ang0_deg + (ang1_deg - ang0_deg) * t)
            ct, st = math.cos(th), math.sin(th)
            vi0.append(bm.verts.new(Vector((cx + r_in * ct, cy + r_in * st, z0))))
            vo0.append(bm.verts.new(Vector((cx + r_out * ct, cy + r_out * st, z0))))
            vi1.append(bm.verts.new(Vector((cx + r_in * ct, cy + r_in * st, z1))))
            vo1.append(bm.verts.new(Vector((cx + r_out * ct, cy + r_out * st, z1))))
        for k in range(steps):
            quads = [
                (vo0[k], vo0[k + 1], vo1[k + 1], vo1[k]),
                (vi0[k + 1], vi0[k], vi1[k], vi1[k + 1]),
                (vi1[k], vo1[k], vo1[k + 1], vi1[k + 1]),
                (vo0[k], vi0[k], vi0[k + 1], vo0[k + 1]),
            ]
            for q in quads:
                try:
                    f = bm.faces.new(q)
                    f.material_index = mat_i
                except ValueError:
                    pass
        # End caps
        for q in (
            (vi0[0], vo0[0], vo1[0], vi1[0]),
            (vo0[-1], vi0[-1], vi1[-1], vo1[-1]),
        ):
            try:
                f = bm.faces.new(q)
                f.material_index = mat_i
            except ValueError:
                pass

    def _project_box_uvs(self, mesh: bpy.types.Mesh, scale: float = 0.25) -> None:
        uv_layer = mesh.uv_layers.active or mesh.uv_layers.new(name="UVMap")
        verts = mesh.vertices
        for poly in mesh.polygons:
            nx, ny, nz = abs(poly.normal.x), abs(poly.normal.y), abs(poly.normal.z)
            for li in poly.loop_indices:
                co = verts[mesh.loops[li].vertex_index].co
                if nz >= nx and nz >= ny:
                    uv_layer.data[li].uv = (co.x * scale, co.y * scale)
                elif nx >= ny:
                    uv_layer.data[li].uv = (co.y * scale, co.z * scale)
                else:
                    uv_layer.data[li].uv = (co.x * scale, co.z * scale)

    def finish(self, collection: bpy.types.Collection | None = None) -> bpy.types.Object:
        target_col = collection or bpy.context.scene.collection
        bucket_objs: list[bpy.types.Object] = []

        for kind, bm in sorted(self.buckets.items()):
            if len(bm.verts) == 0:
                bm.free()
                continue
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            mesh = bpy.data.meshes.new(f"{self.name}_{kind}")
            bm.to_mesh(mesh)
            bm.free()
            for slot in MER_SLOTS:
                mesh.materials.append(self.mats[slot])
            obj = bpy.data.objects.new(mesh.name, mesh)
            target_col.objects.link(obj)

            width, segs, angle = MER_BUCKETS[kind]
            if width > 0.0:
                mod = obj.modifiers.new(name="Bevel", type="BEVEL")
                mod.width = width
                mod.segments = segs
                mod.limit_method = "ANGLE"
                mod.angle_limit = math.radians(angle)
                mod.use_clamp_overlap = True
                mod.harden_normals = False
                bpy.ops.object.select_all(action="DESELECT")
                obj.select_set(True)
                bpy.context.view_layer.objects.active = obj
                bpy.ops.object.modifier_apply(modifier=mod.name)

            obj.data.shade_smooth()
            if hasattr(obj.data, "set_sharp_from_angle"):
                obj.data.set_sharp_from_angle(angle=math.radians(angle if width == 0.0 else max(angle, 40.0)))
            bucket_objs.append(obj)

        self.buckets.clear()
        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()
        obj = bpy.context.view_layer.objects.active
        obj.name = self.name
        obj.data.name = self.name
        bpy.ops.object.material_slot_remove_unused()
        self._project_box_uvs(obj.data, scale=0.20)
        obj.data.calc_loop_triangles()
        return obj


# ===========================================================================
# LANDMARK 1: THE CONCORD SPIRE (540 m Iconic Capital Central Tower)
# ===========================================================================
def build_concord_spire_540m(
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Sculpts the 540 m Concord Spire with sweeping chamfered tri-fluted warm-limestone &
    brushed slate-titanium exoskeleton legs, triple glowing vertical atrium canyons, cantilevered
    380 m Sky-Ring Observation Gallery, and soaring orbital comms crown!"""
    b = MonumentBuilder("mer_concord_spire_540m", mats)

    # -----------------------------------------------------------------------
    # 1. Grand Stepped Civic Podium & Subterranean Foundation Skirt (Z = -12 .. +34 m)
    # -----------------------------------------------------------------------
    b.add_prism("mega", "mer_concrete_seawall", (0, 0, -5.0), 62.0, 58.0, 14.0, segments=12)
    b.add_prism("mega", "mer_limestone_cladding", (0, 0, 7.0), 56.0, 50.0, 12.0, segments=12)
    b.add_prism("shell", "mer_terrazzo_dark", (0, 0, 13.4), 50.8, 50.4, 0.8, segments=12)
    b.add_prism("mega", "mer_limestone_cladding", (0, 0, 21.5), 46.0, 40.0, 15.5, segments=12)
    b.add_prism("shell", "mer_limestone_trim", (0, 0, 29.8), 41.2, 39.2, 2.2, segments=12)
    # Recessed dark shadow reveal collar around podium
    b.add_ring_band("frame", "mer_gunmetal_mech", 13.0, 48.0, 51.2, 48.0, 51.2, 1.4, segments=24)
    b.add_ring_band("raw", "mer_emi_gold", 14.2, 49.4, 50.2, 49.4, 50.2, 0.35, segments=24)
    b.add_ring_band("raw", "mer_emi_cyan", 30.8, 39.6, 40.4, 39.6, 40.4, 0.42, segments=24)

    # 3 Monumental Recessed Civic Entry Arches (120 deg apart, between the 3 primary legs)
    for k in range(3):
        ang = k * 120.0 + 60.0
        rad = math.radians(ang)
        cx, cy = 44.0 * math.cos(rad), 44.0 * math.sin(rad)
        # Flanking entry pylons + cantilevered stone canopy + warm glowing portal recess
        b.add_box("mega", "mer_limestone_cladding", (cx, cy, 14.0), (14.0, 22.0, 26.0), rot_deg=(0, 0, ang))
        b.add_box("frame", "mer_slate_titanium", (49.0 * math.cos(rad), 49.0 * math.sin(rad), 24.5), (10.0, 24.0, 2.8), rot_deg=(0, 0, ang))
        b.add_box("raw", "mer_glass_atrium", (48.0 * math.cos(rad), 48.0 * math.sin(rad), 11.5), (4.5, 13.5, 19.0), rot_deg=(0, 0, ang))
        b.add_box("raw", "mer_emi_gold", (50.8 * math.cos(rad), 50.8 * math.sin(rad), 22.8), (2.2, 18.0, 0.5), rot_deg=(0, 0, ang))
        # Podium sky-garden planter terraces
        gx, gy = 54.5 * math.cos(rad), 54.5 * math.sin(rad)
        b.add_box("shell", "mer_concrete_seawall", (gx, gy, 3.0), (8.0, 24.0, 6.0), rot_deg=(0, 0, ang))
        b.add_box("smooth", "mer_foliage_emerald", (gx, gy, 6.8), (6.2, 21.0, 2.2), rot_deg=(0, 0, ang))

    # -----------------------------------------------------------------------
    # 2. Central Faceted Curtain-Glass Core Shaft + 3D Spandrels & Sky-Gardens (Z = 24 .. 446 m)
    # -----------------------------------------------------------------------
    # Tapered 12-sided glass core rising smoothly through the tower
    core_zs = [24.0, 90.0, 175.0, 265.0, 355.0, 410.0, 446.0]
    core_rs = [27.5, 24.5, 21.5, 18.8, 16.4, 14.5, 11.8]
    core_rings = []
    for z, r in zip(core_zs, core_rs):
        ring = []
        for s in range(18):
            th = 2.0 * math.pi * s / 18
            ring.append((r * math.cos(th), r * math.sin(th), z))
        core_rings.append(ring)
    b.add_loft("raw", "mer_glass_curtain", core_rings, cap_bottom=True, cap_top=True)

    # Real 3D Horizontal Structural Spandrel Bands every 14 m + Vertical Titanium Mullions!
    def _core_r(z_val: float) -> float:
        for i in range(len(core_zs) - 1):
            if core_zs[i] <= z_val <= core_zs[i + 1]:
                t = (z_val - core_zs[i]) / (core_zs[i + 1] - core_zs[i])
                return core_rs[i] + t * (core_rs[i + 1] - core_rs[i])
        return core_rs[-1]

    for z_sp in range(36, 444, 14):
        if 366 <= z_sp <= 400:
            continue  # Sky-Ring Gallery zone handled separately
        r = _core_r(float(z_sp))
        b.add_ring_band("frame", "mer_slate_titanium", float(z_sp), r - 0.6, r + 1.05, r - 0.6, r + 0.85, 1.45, segments=18)

    # 18 continuous vertical titanium mullions wrapping the core
    for s in range(18):
        th = 2.0 * math.pi * s / 18
        ct, st = math.cos(th), math.sin(th)
        for z0, z1 in zip(core_zs[:-1], core_zs[1:]):
            r0 = _core_r(z0) + 0.7
            r1 = _core_r(z1) + 0.7
            zm = 0.5 * (z0 + z1)
            rm = 0.5 * (r0 + r1)
            dz = z1 - z0
            dr = r0 - r1
            tilt = math.degrees(math.atan2(dr, dz))
            # Rotate radial bar cleanly
            b.add_box("frame", "mer_gunmetal_mech", (rm * ct, rm * st, zm), (0.85, 0.75, dz + 0.6), rot_deg=(0.0, -tilt, math.degrees(th)))

    # Triple Glowing Vertical Atrium Canyons (between the 3 legs, Z = 32 .. 426 m) + 6 Sky-Garden Notches
    for k in range(3):
        ang = k * 120.0 + 60.0
        rad = math.radians(ang)
        ct, st = math.cos(rad), math.sin(rad)
        for z_seg in range(44, 360, 56):
            r_mid = _core_r(float(z_seg + 20))
            # Recessed glowing vertical atrium canyon bay
            b.add_box("raw", "mer_glass_atrium", ((r_mid + 0.8) * ct, (r_mid + 0.8) * st, z_seg + 18.0), (2.4, 9.5, 42.0), rot_deg=(0, 0, ang))
            # Sky-garden cantilevered limestone terrace deck + greenery + warm soffit light!
            b.add_box("shell", "mer_limestone_trim", ((r_mid + 4.0) * ct, (r_mid + 4.0) * st, z_seg - 2.0), (8.2, 13.5, 2.4), rot_deg=(0, 0, ang))
            b.add_box("smooth", "mer_foliage_emerald", ((r_mid + 4.5) * ct, (r_mid + 4.5) * st, z_seg + 0.2), (5.5, 10.2, 2.4), rot_deg=(0, 0, ang))
            b.add_box("raw", "mer_emi_gold", ((r_mid + 4.2) * ct, (r_mid + 4.2) * st, z_seg - 3.4), (5.0, 11.0, 0.45), rot_deg=(0, 0, ang))

    # -----------------------------------------------------------------------
    # 3. Three Sweeping Chamfered Fluted Exoskeleton Buttress Legs (Z = 14 .. 448 m)
    # -----------------------------------------------------------------------
    # Hyperbolic-parabolic architectural taper curve: bold flared base -> graceful tapered shaft!
    leg_zs = [14.0, 48.0, 102.0, 168.0, 240.0, 312.0, 366.0, 408.0, 448.0]
    leg_r_in  = [23.0, 21.5, 19.5, 17.5, 15.5, 14.0, 13.0, 11.5, 8.8]
    leg_r_out = [45.5, 39.0, 34.0, 29.8, 26.2, 23.0, 20.6, 17.8, 13.5]
    leg_half_w = [12.5, 10.6, 9.2, 8.2, 7.2, 6.3, 5.5, 4.6, 3.3]

    for k in range(3):
        ang = k * 120.0
        rad = math.radians(ang)
        ct, st = math.cos(rad), math.sin(rad)
        tx, ty = -st, ct  # tangent unit vector

        # Main chamfered warm-limestone outer carapace loft (8-point chamfered octagon cross-section)
        rings_main: list[list[tuple[float, float, float]]] = []
        rings_spine: list[list[tuple[float, float, float]]] = []
        for z, ri, ro, hw in zip(leg_zs, leg_r_in, leg_r_out, leg_half_w):
            rm = 0.5 * (ri + ro)
            ch = hw * 0.62
            # 8-point chamfered aero-pier profile
            pts_local = [
                (ri, -hw * 0.85),
                (rm, -hw),
                (ro - 2.6, -ch),
                (ro, -ch * 0.42),
                (ro, +ch * 0.42),
                (ro - 2.6, +ch),
                (rm, +hw),
                (ri, +hw * 0.85),
            ]
            ring_w = [
                (p[0] * ct + p[1] * tx, p[0] * st + p[1] * ty, z)
                for p in pts_local
            ]
            rings_main.append(ring_w)

            # Sculpted outer fluted brushed slate-titanium spine rib projecting slightly proud
            sp_w = ch * 0.34
            pts_sp = [
                (ro - 0.8, -sp_w),
                (ro + 1.9, -sp_w * 0.65),
                (ro + 1.9, +sp_w * 0.65),
                (ro - 0.8, +sp_w),
            ]
            rings_spine.append([
                (p[0] * ct + p[1] * tx, p[0] * st + p[1] * ty, z)
                for p in pts_sp
            ])

        b.add_loft("mega", "mer_limestone_cladding", rings_main, cap_bottom=True, cap_top=True)
        b.add_loft("shell", "mer_slate_titanium", rings_spine, cap_bottom=True, cap_top=True)

        # Crisp 3D horizontal architectural expansion-seam collars & chamfer light slits along each leg!
        for i in range(len(leg_zs) - 1):
            z_a, z_b = leg_zs[i], leg_zs[i + 1]
            sub_steps = max(2, int((z_b - z_a) / 22.0))
            for ss in range(sub_steps):
                t = (ss + 0.5) / sub_steps
                z = z_a + t * (z_b - z_a)
                ri = leg_r_in[i] + t * (leg_r_in[i + 1] - leg_r_in[i])
                ro = leg_r_out[i] + t * (leg_r_out[i + 1] - leg_r_out[i])
                hw = leg_half_w[i] + t * (leg_half_w[i + 1] - leg_half_w[i])
                rm = 0.5 * (ri + ro)
                # Recessed horizontal shadow seam collar
                b.add_box(
                    "frame", "mer_gunmetal_mech",
                    (rm * ct, rm * st, z),
                    ((ro - ri) + 1.2, hw * 2.06, 1.35),
                    rot_deg=(0, 0, ang),
                )
                # Subtle champagne-gold chamfer bevel trim band every second collar
                if ss % 2 == 0:
                    b.add_box(
                        "detail", "mer_champagne_gold",
                        ((ro + 0.2) * ct, (ro + 0.2) * st, z + 0.85),
                        (1.2, hw * 1.30, 0.42),
                        rot_deg=(0, 0, ang),
                    )
            # Continuous thin vertical glowing emerald-cyan architectural reveal strips flanking the spine!
            zm = 0.5 * (z_a + z_b)
            ro_m = 0.5 * (leg_r_out[i] + leg_r_out[i + 1])
            hw_m = 0.5 * (leg_half_w[i] + leg_half_w[i + 1])
            dz = z_b - z_a
            dro = leg_r_out[i] - leg_r_out[i + 1]
            tilt = math.degrees(math.atan2(dro, dz))
            for sgn in (-1.0, 1.0):
                off_t = sgn * hw_m * 0.44
                px = (ro_m - 0.1) * ct + off_t * tx
                py = (ro_m - 0.1) * st + off_t * ty
                b.add_box("raw", "mer_emi_cyan", (px, py, zm), (0.65, 0.55, dz + 0.5), rot_deg=(0, -tilt, ang))

    # -----------------------------------------------------------------------
    # 4. Suspended 380 m Sky-Ring Observation Gallery (Z = 366 .. 398 m, Outer Dia = 92 m!)
    # -----------------------------------------------------------------------
    # 6 Tapered structural cantilever bridge trusses connecting Core/Legs to the Sky-Ring
    for s in range(6):
        ang = s * 60.0
        rad = math.radians(ang)
        ct, st = math.cos(rad), math.sin(rad)
        b.add_box("mega", "mer_slate_titanium", (26.0 * ct, 26.0 * st, 372.5), (26.0, 4.6, 5.2), rot_deg=(0, 0, ang))
        b.add_box("frame", "mer_gunmetal_mech", (26.0 * ct, 26.0 * st, 368.5), (24.0, 3.2, 2.2), rot_deg=(0, 0, ang))
        b.add_box("raw", "mer_emi_gold", (27.0 * ct, 27.0 * st, 367.2), (20.0, 1.2, 0.45), rot_deg=(0, 0, ang))

    # Lower coffered limestone & slate-titanium aerodynamic under-hull (Z = 368 .. 377 m)
    b.add_ring_band("mega", "mer_slate_titanium", 371.0, 29.0, 38.0, 27.5, 45.0, 6.0, segments=36)
    b.add_ring_band("shell", "mer_limestone_cladding", 375.5, 27.0, 45.0, 27.5, 46.5, 3.2, segments=36)
    # Crisp cyan underside nav-light halo
    b.add_ring_band("raw", "mer_emi_cyan", 367.8, 34.0, 35.8, 34.0, 35.8, 0.65, segments=36)

    # 360-degree Panoramic Observation Gallery (Z = 377 .. 388 m)
    # Warm glowing inner gallery promenade backing + clear outer panoramic glass + 24 structural ribs!
    b.add_ring_band("raw", "mer_glass_atrium", 382.5, 30.0, 35.0, 30.0, 35.0, 9.6, segments=36)
    b.add_ring_band("raw", "mer_glass_clear", 382.5, 44.2, 45.2, 44.2, 45.2, 10.6, segments=36)
    b.add_ring_band("shell", "mer_terrazzo_dark", 377.4, 28.0, 44.8, 28.0, 44.8, 1.0, segments=36)
    for s in range(24):
        th = 2.0 * math.pi * s / 24
        b.add_box("frame", "mer_slate_titanium", (45.3 * math.cos(th), 45.3 * math.sin(th), 382.5), (1.4, 1.2, 11.4), rot_deg=(0, 0, math.degrees(th)))

    # Sculpted Aero-Beveled Upper Crown Halo & Champagne-Gold Rim (Z = 388 .. 398 m)
    b.add_ring_band("shell", "mer_limestone_trim", 390.0, 27.5, 46.8, 28.5, 44.2, 4.2, segments=36)
    b.add_ring_band("mega", "mer_slate_titanium", 394.2, 29.0, 43.8, 31.5, 37.5, 4.4, segments=36)
    b.add_ring_band("detail", "mer_champagne_gold", 388.4, 45.8, 47.4, 45.8, 47.4, 1.1, segments=36)
    b.add_ring_band("raw", "mer_emi_gold", 396.8, 34.5, 35.6, 34.5, 35.6, 0.55, segments=36)

    # -----------------------------------------------------------------------
    # 5. Soaring Orbital Comms Crown, Crystal Lantern & 540 m Pinnacle (Z = 435 .. 540 m)
    # -----------------------------------------------------------------------
    # Illuminated faceted crystal crown lantern (Z = 442 .. 488 m)
    b.add_prism("raw", "mer_glass_atrium", (0, 0, 464.0), 10.6, 5.8, 44.0, segments=12)
    b.add_ring_band("detail", "mer_champagne_gold", 448.0, 10.2, 12.6, 10.2, 12.6, 1.8, segments=24)
    b.add_ring_band("detail", "mer_champagne_gold", 468.0, 8.2, 10.6, 8.2, 10.6, 1.6, segments=24)
    b.add_ring_band("raw", "mer_emi_cyan", 485.0, 6.0, 7.6, 6.0, 7.6, 1.4, segments=24)

    # 3 Soaring Curved Titanium Crown Blades framing the lantern up to Z = 508 m
    for k in range(3):
        ang = k * 120.0
        rad = math.radians(ang)
        ct, st = math.cos(rad), math.sin(rad)
        tx, ty = -st, ct
        blade_zs = [436.0, 458.0, 482.0, 502.0, 514.0]
        blade_ri = [10.0, 8.6, 6.4, 3.6, 1.4]
        blade_ro = [15.5, 13.8, 10.2, 5.4, 2.2]
        blade_hw = [3.6, 2.9, 2.1, 1.2, 0.5]
        b_rings = []
        for z, ri, ro, hw in zip(blade_zs, blade_ri, blade_ro, blade_hw):
            pts = [(ri, -hw), (ro, -hw * 0.55), (ro, +hw * 0.55), (ri, +hw)]
            b_rings.append([(p[0] * ct + p[1] * tx, p[0] * st + p[1] * ty, z) for p in pts])
        b.add_loft("shell", "mer_slate_titanium", b_rings, cap_bottom=True, cap_top=True)

    # Multi-tier Orbital Comms Spire Needle reaching exact Z = 540.0 m!
    b.add_prism("frame", "mer_slate_titanium", (0, 0, 502.0), 4.6, 2.2, 32.0, segments=12)
    b.add_prism("detail", "mer_champagne_gold", (0, 0, 526.0), 2.1, 0.55, 24.0, segments=12)
    # Orbital relay rings & ruby aviation beacon at Z = 540.0 m
    b.add_ring_band("detail", "mer_champagne_gold", 506.0, 5.8, 7.4, 5.8, 7.4, 1.0, segments=24)
    b.add_ring_band("detail", "mer_slate_titanium", 522.0, 3.6, 4.8, 3.6, 4.8, 0.8, segments=24)
    b.add_prism("raw", "mer_emi_beacon", (0, 0, 539.0), 0.95, 0.35, 2.2, segments=12)

    return b.finish(collection=collection)


# ===========================================================================
# LANDMARK 2: THE ARDEN CONCORD CAPITOL & SENATE PLAZA (140 m × 112 m × 72 m)
# ===========================================================================
def build_concord_capitol_140m(
    mats: dict[str, bpy.types.Material],
    collection: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Sculpts the Arden Concord Capitol & Senate Plaza (Government Seat of Power):
      - Grand 3-tier limestone-and-slate terraced waterfront plaza & ceremonial stairs
      - Symmetrical curved Senate Assembly Wings with deep recessed colonnades
      - 8-column Monumental Portico opening into a REAL walkable Capitol Atrium Lobby
      - 16-ribbed fluted glass-and-limestone Senate Chamber Dome + Concord Lantern finial (72 m)
      - Central 18 m Glowing Concord Astrolabe Monument on the forecourt reflection plaza!
    Front faces -Y (toward Arden's bayfront promenade & Capitol Plaza!).
    """
    b = MonumentBuilder("mer_concord_capitol_140m", mats)

    # -----------------------------------------------------------------------
    # 1. Grand 3-Tier Limestone & Honed-Slate Ceremonial Plaza (140 m × 112 m, Z = -8 .. +6 m)
    # -----------------------------------------------------------------------
    # Deep foundation seawall skirt so it blends cleanly into coastal slope
    b.add_box("mega", "mer_concrete_seawall", (0.0, 0.0, -4.0), (142.0, 112.0, 8.0))
    # Tier 1 Forecourt Promenade Deck (Z = 0.0 .. +2.0 m)
    b.add_box("mega", "mer_concrete_plaza", (0.0, -8.0, 1.0), (138.0, 96.0, 2.0))
    # Dark honed terrazzo ceremonial axis carpet & flanking reflection pools!
    b.add_box("shell", "mer_terrazzo_dark", (0.0, -34.0, 2.08), (28.0, 44.0, 0.22))
    for sgn in (-1.0, 1.0):
        # Twin Forecourt Reflection Pools framed in warm limestone coping
        b.add_box("shell", "mer_limestone_trim", (sgn * 36.0, -36.0, 2.35), (34.0, 22.0, 0.70))
        b.add_box("raw", "mer_water_pool", (sgn * 36.0, -36.0, 2.62), (31.0, 19.0, 0.24))
        b.add_box("raw", "mer_emi_gold", (sgn * 36.0, -25.4, 2.55), (30.5, 0.35, 0.18))
        # Terraced emerald coastal garden planters flanking the plaza edge
        b.add_box("shell", "mer_concrete_seawall", (sgn * 60.0, -28.0, 2.8), (12.0, 42.0, 1.6))
        b.add_box("smooth", "mer_foliage_emerald", (sgn * 60.0, -28.0, 4.1), (9.6, 38.0, 1.4))

    # Tier 2 Mid Terrace (Z = 2.0 .. +4.0 m) & Tier 3 Capitol Podium (Z = 4.0 .. +6.0 m)
    b.add_box("mega", "mer_limestone_cladding", (0.0, 14.0, 3.0), (130.0, 62.0, 2.0))
    b.add_box("mega", "mer_limestone_cladding", (0.0, 20.0, 5.0), (118.0, 50.0, 2.0))
    b.add_box("shell", "mer_terrazzo_dark", (0.0, 20.0, 6.06), (114.0, 46.0, 0.16))

    # Grand Central Ceremonial Staircase (walkable 16-tread flight from Z=2.0 to Z=6.0!)
    for st_i in range(16):
        t = st_i / 16.0
        step_y = -17.0 + st_i * 0.95
        step_z = 2.0 + (st_i + 0.5) * 0.25
        b.add_box("shell", "mer_limestone_trim", (0.0, step_y, step_z), (26.0, 1.10, 0.26))
        if st_i % 4 == 0:
            b.add_box("raw", "mer_emi_gold", (0.0, step_y - 0.52, step_z + 0.08), (24.5, 0.12, 0.08))
    # Sculpted flanking stair cheek walls with glowing bronze-gold balustrades
    for sgn in (-1.0, 1.0):
        b.add_box("mega", "mer_limestone_cladding", (sgn * 14.2, -9.5, 4.3), (2.4, 16.5, 4.6))
        b.add_box("detail", "mer_champagne_gold", (sgn * 14.2, -9.5, 6.8), (1.0, 16.0, 0.45))

    # -----------------------------------------------------------------------
    # 2. Central Rotunda Base + REAL Walkable Open Capitol Atrium Lobby (Z = 6 .. 28 m)
    # -----------------------------------------------------------------------
    # Open central lobby enclosure: Left wall, Right wall, Rear apse wall, Front wall with WIDE 14m open portal!
    # Interior floor at Z = 6.15 m, Lobby width 36 m (X in [-18, +18]), depth 28 m (Y in [2, 30]), ceiling Z = 19.5 m!
    b.add_box("mega", "mer_limestone_cladding", (-21.0, 17.0, 15.0), (6.0, 32.0, 18.0))  # West lobby wall
    b.add_box("mega", "mer_limestone_cladding", (+21.0, 17.0, 15.0), (6.0, 32.0, 18.0))  # East lobby wall
    b.add_box("mega", "mer_limestone_cladding", (0.0, 33.5, 15.5), (48.0, 5.0, 19.0))    # Rear Senate wall
    # Front wall flanks leaving a real 14 m wide × 9.5 m tall walkable grand entrance doorway!
    for sgn in (-1.0, 1.0):
        b.add_box("mega", "mer_limestone_cladding", (sgn * 13.5, 2.0, 15.0), (13.0, 3.2, 18.0))
        b.add_box("raw", "mer_glass_clear", (sgn * 13.5, 0.5, 13.5), (8.0, 0.4, 11.0))
    # Lintel above the open 14 m × 9.5 m entrance portal
    b.add_box("mega", "mer_limestone_cladding", (0.0, 2.0, 20.0), (16.0, 3.8, 8.8))
    b.add_box("detail", "mer_champagne_gold", (0.0, 0.0, 15.8), (15.2, 0.9, 0.7))
    # Interior coffered cedar-and-gold lobby ceiling + glowing interior reception dais & Senate steps!
    b.add_box("shell", "mer_cedar_soffit", (0.0, 17.0, 19.8), (38.0, 30.0, 1.2))
    for rx in (-12.0, -4.0, 4.0, 12.0):
        b.add_box("frame", "mer_champagne_gold", (rx, 17.0, 19.0), (0.8, 28.0, 0.7))
        b.add_box("raw", "mer_emi_gold", (rx, 17.0, 18.6), (0.35, 26.0, 0.22))
    # Lobby floor medallion & Senate Reception Dais inside the open lobby
    b.add_prism("shell", "mer_champagne_gold", (0.0, 15.0, 6.22), 7.2, 7.0, 0.16, segments=24)
    b.add_box("shell", "mer_terrazzo_dark", (0.0, 25.0, 6.9), (14.0, 5.5, 1.4))
    b.add_box("raw", "mer_emi_cyan", (0.0, 22.1, 7.2), (10.5, 0.3, 0.5))

    # Monumental 8-Column Grand Colonnade Portico & Aero-Beveled Pediment Canopy (Y = -7 .. +2 m)
    for col_x in (-21.0, -15.0, -9.0, -4.2, +4.2, +9.0, +15.0, +21.0):
        # Tapered fluted limestone column + champagne-gold base & capital rings
        b.add_prism("shell", "mer_limestone_trim", (col_x, -5.5, 14.5), 1.35, 1.05, 16.5, segments=12)
        b.add_prism("frame", "mer_champagne_gold", (col_x, -5.5, 6.5), 1.65, 1.45, 0.9, segments=12)
        b.add_prism("frame", "mer_champagne_gold", (col_x, -5.5, 22.5), 1.15, 1.70, 1.1, segments=12)
    # Grand cantilevered portico canopy with warm coffered cedar soffit & golden brow line
    b.add_box("mega", "mer_limestone_cladding", (0.0, -2.5, 24.4), (50.0, 13.5, 3.0))
    b.add_box("shell", "mer_slate_titanium", (0.0, -2.5, 26.6), (52.0, 14.8, 1.8))
    b.add_box("shell", "mer_cedar_soffit", (0.0, -2.5, 22.7), (46.0, 11.2, 0.5))
    b.add_box("raw", "mer_emi_gold", (0.0, -9.3, 24.2), (48.0, 0.45, 0.45))

    # -----------------------------------------------------------------------
    # 3. Sweeping Symmetrical Curved East & West Senate Assembly Wings (132 m total span!)
    # -----------------------------------------------------------------------
    for sgn in (-1.0, 1.0):
        # Curved forward-embracing wing geometry (arc centered slightly behind the plaza)
        cx_w = sgn * 22.0
        cy_w = -28.0
        a0, a1 = (18.0, 82.0) if sgn > 0 else (98.0, 162.0)
        # Battered stone wing plinth + recessed dark shadow reveal
        b.add_arc_wall("mega", "mer_limestone_cladding", cx_w, cy_w, 30.0, 48.0, 4.0, 9.5, a0, a1, steps=12)
        # Recessed emerald curtain glass core of the 3-storey Senate wings
        b.add_arc_wall("raw", "mer_glass_curtain", cx_w, cy_w, 32.0, 46.2, 9.5, 25.5, a0 + 1.5, a1 - 1.5, steps=12)
        # 3D Horizontal architectural spandrel bands + cantilevered aero-wing roof canopy!
        b.add_arc_wall("shell", "mer_limestone_trim", cx_w, cy_w, 30.5, 47.8, 14.5, 16.0, a0, a1, steps=12)
        b.add_arc_wall("shell", "mer_limestone_trim", cx_w, cy_w, 30.5, 47.8, 20.0, 21.5, a0, a1, steps=12)
        b.add_arc_wall("mega", "mer_limestone_cladding", cx_w, cy_w, 29.0, 49.5, 25.5, 29.2, a0 - 1.5, a1 + 1.5, steps=12)
        b.add_arc_wall("shell", "mer_slate_titanium", cx_w, cy_w, 31.0, 47.5, 29.2, 31.0, a0, a1, steps=12)
        b.add_arc_wall("raw", "mer_emi_gold", cx_w, cy_w, 48.2, 49.0, 25.1, 25.55, a0, a1, steps=12)

        # Sculpted vertical limestone-and-titanium colonnade fins wrapping each curved wing!
        for fi in range(11):
            ang_f = a0 + (a1 - a0) * (fi / 10.0)
            rad_f = math.radians(ang_f)
            fx = cx_w + 47.6 * math.cos(rad_f)
            fy = cy_w + 47.6 * math.sin(rad_f)
            b.add_box("frame", "mer_limestone_trim", (fx, fy, 17.5), (2.2, 1.35, 17.0), rot_deg=(0, 0, ang_f))
            b.add_box("detail", "mer_slate_titanium", (cx_w + 48.6 * math.cos(rad_f), cy_w + 48.6 * math.sin(rad_f), 17.5), (0.7, 0.55, 16.5), rot_deg=(0, 0, ang_f))

        # Wing end-cap monumental pavilions embracing the forecourt
        end_ang = a0 if sgn > 0 else a1
        er = math.radians(end_ang)
        ex, ey = cx_w + 39.0 * math.cos(er), cy_w + 39.0 * math.sin(er)
        b.add_box("mega", "mer_limestone_cladding", (ex, ey, 17.5), (18.0, 9.0, 25.5), rot_deg=(0, 0, end_ang))
        b.add_box("frame", "mer_slate_titanium", (ex, ey, 31.0), (19.5, 10.2, 2.2), rot_deg=(0, 0, end_ang))

    # -----------------------------------------------------------------------
    # 4. Monumental 16-Ribbed Senate Chamber Dome & Concord Lantern Finial (Z = 24 .. 72 m)
    # -----------------------------------------------------------------------
    dome_cx, dome_cy = 0.0, 17.0
    # Lower Rotunda Podium & 24-Bay Clerestory Drum (Z = 22 .. 36 m)
    b.add_prism("mega", "mer_limestone_cladding", (dome_cx, dome_cy, 26.0), 27.5, 26.0, 8.0, segments=24)
    b.add_prism("raw", "mer_glass_atrium", (dome_cx, dome_cy, 33.5), 24.4, 24.0, 7.5, segments=24)
    b.add_ring_band("shell", "mer_limestone_trim", 37.8, 22.8, 26.8, 22.8, 25.8, 2.2, segments=32, cx=dome_cx, cy=dome_cy)
    b.add_ring_band("raw", "mer_emi_gold", 36.8, 25.4, 26.2, 25.4, 26.2, 0.50, segments=32, cx=dome_cx, cy=dome_cy)
    # 24 vertical drum buttress pilasters around the clerestory windows
    for s in range(24):
        th = 2.0 * math.pi * s / 24
        b.add_box("frame", "mer_limestone_trim", (dome_cx + 25.3 * math.cos(th), dome_cy + 25.3 * math.sin(th), 33.5), (2.2, 1.2, 8.2), rot_deg=(0, 0, math.degrees(th)))

    # Sculpted Ogival/Parabolic Fluted Senate Dome Shell (Z = 38.5 .. 61.5 m, R = 24.2 m -> 5.2 m)
    dome_steps = 10
    dome_rings_glass: list[list[tuple[float, float, float]]] = []
    dome_rings_shell: list[list[tuple[float, float, float]]] = []
    for i in range(dome_steps + 1):
        t = i / dome_steps
        phi = t * (math.pi * 0.44)  # 0 to ~79 deg
        r_g = 23.6 * math.cos(phi) + 1.8 * (1.0 - t)
        z_g = 38.5 + 23.5 * math.sin(phi)
        r_s = r_g + 0.55
        rg_pts, rs_pts = [], []
        for s in range(32):
            th = 2.0 * math.pi * s / 32
            # Subtle 16-lobe architectural fluting!
            flute = 1.0 + 0.028 * math.cos(16.0 * th)
            rg_pts.append((dome_cx + r_g * math.cos(th), dome_cy + r_g * math.sin(th), z_g))
            rs_pts.append((dome_cx + r_s * flute * math.cos(th), dome_cy + r_s * flute * math.sin(th), z_g))
        dome_rings_glass.append(rg_pts)
        dome_rings_shell.append(rs_pts)

    # Inner softly glowing Senate dome skylight shell
    b.add_loft("raw", "mer_glass_atrium", dome_rings_glass, cap_bottom=False, cap_top=True)

    # 16 Sculpted Exterior Sweeping Champagne-Gold & Limestone Structural Dome Ribs (leaving glowing skylight slices between!)
    for r_idx in range(16):
        th = 2.0 * math.pi * r_idx / 16
        ct, st = math.cos(th), math.sin(th)
        tx, ty = -st, ct
        rib_rings = []
        gold_rings = []
        for i in range(dome_steps + 1):
            t = i / dome_steps
            phi = t * (math.pi * 0.44)
            r_base = 23.6 * math.cos(phi) + 1.8 * (1.0 - t)
            z_base = 38.5 + 23.5 * math.sin(phi)
            hw = 1.45 * (1.0 - 0.55 * t)
            pts_rib = [
                (r_base - 0.4, -hw),
                (r_base + 1.45, -hw * 0.58),
                (r_base + 1.45, +hw * 0.58),
                (r_base - 0.4, +hw),
            ]
            rib_rings.append([(dome_cx + p[0] * ct + p[1] * tx, dome_cy + p[0] * st + p[1] * ty, z_base) for p in pts_rib])
            pts_g = [
                (r_base + 1.35, -hw * 0.30),
                (r_base + 1.95, -hw * 0.18),
                (r_base + 1.95, +hw * 0.18),
                (r_base + 1.35, +hw * 0.30),
            ]
            gold_rings.append([(dome_cx + p[0] * ct + p[1] * tx, dome_cy + p[0] * st + p[1] * ty, z_base) for p in pts_g])
        b.add_loft("shell", "mer_limestone_trim", rib_rings, cap_bottom=True, cap_top=True)
        b.add_loft("frame", "mer_champagne_gold", gold_rings, cap_bottom=True, cap_top=True)

    # Horizontal dome tension rings
    for t_ring in (0.32, 0.64, 0.94):
        phi = t_ring * (math.pi * 0.44)
        rr = 23.6 * math.cos(phi) + 1.8 * (1.0 - t_ring)
        zz = 38.5 + 23.5 * math.sin(phi)
        b.add_ring_band("frame", "mer_slate_titanium", zz, rr - 0.2, rr + 1.2, rr - 0.2, rr + 1.2, 0.95, segments=32, cx=dome_cx, cy=dome_cy)

    # Open Tiered Concord Lantern & Spire Finial peaking at Z = 72 m
    b.add_ring_band("shell", "mer_limestone_trim", 62.6, 4.2, 6.8, 4.2, 6.2, 2.0, segments=24, cx=dome_cx, cy=dome_cy)
    b.add_prism("raw", "mer_glass_atrium", (dome_cx, dome_cy, 65.5), 4.4, 3.6, 4.4, segments=16)
    for s in range(8):
        th = 2.0 * math.pi * s / 8
        b.add_box("detail", "mer_champagne_gold", (dome_cx + 4.8 * math.cos(th), dome_cy + 4.8 * math.sin(th), 65.5), (0.6, 0.6, 4.8), rot_deg=(0, 0, math.degrees(th)))
    b.add_prism("shell", "mer_champagne_gold", (dome_cx, dome_cy, 69.2), 5.2, 1.1, 3.2, segments=16)
    b.add_prism("raw", "mer_emi_gold", (dome_cx, dome_cy, 71.4), 0.75, 0.25, 1.8, segments=12)

    # -----------------------------------------------------------------------
    # 5. Central Glowing Concord Astrolabe Monument (Forecourt Plaza: (0, -36, 2.0), H = 18 m)
    # -----------------------------------------------------------------------
    ax, ay, az = 0.0, -36.0, 2.0
    # Stepped octagonal pedestal & water basin
    b.add_prism("shell", "mer_limestone_trim", (ax, ay, az + 0.6), 9.6, 9.2, 1.2, segments=8)
    b.add_prism("raw", "mer_water_pool", (ax, ay, az + 1.15), 8.2, 8.2, 0.2, segments=8)
    b.add_prism("mega", "mer_slate_titanium", (ax, ay, az + 2.6), 4.4, 2.8, 3.2, segments=8)
    b.add_prism("frame", "mer_champagne_gold", (ax, ay, az + 4.4), 3.2, 2.4, 0.6, segments=16)

    # 3 Interlocking Tilted Orbital Rings (created via tilted polygonal torus loops)
    orb_z = az + 11.2
    ring_specs = [
        (5.6, 0.45, (28.0, 14.0, 0.0), "mer_champagne_gold"),
        (4.5, 0.38, (-34.0, 42.0, 30.0), "mer_slate_titanium"),
        (3.4, 0.28, (64.0, -22.0, 15.0), "mer_emi_gold"),
    ]
    for r_orb, thick, rot_d, slot_name in ring_specs:
        rot_m = Euler(tuple(math.radians(a) for a in rot_d), "XYZ").to_matrix()
        bm = b.bm("frame" if slot_name != "mer_emi_gold" else "raw")
        mat_i = MER_SLOT_IDX[slot_name]
        segs_u, segs_v = 32, 8
        torus_rings = []
        for u in range(segs_u):
            th = 2.0 * math.pi * u / segs_u
            c_dir = Vector((math.cos(th), math.sin(th), 0.0))
            ring_v = []
            for v in range(segs_v):
                ph = 2.0 * math.pi * v / segs_v
                p_loc = c_dir * (r_orb + thick * math.cos(ph)) + Vector((0.0, 0.0, thick * math.sin(ph)))
                p_w = rot_m @ p_loc + Vector((ax, ay, orb_z))
                ring_v.append(bm.verts.new(p_w))
            torus_rings.append(ring_v)
        for u in range(segs_u):
            nu = (u + 1) % segs_u
            for v in range(segs_v):
                nv = (v + 1) % segs_v
                try:
                    f = bm.faces.new((torus_rings[u][v], torus_rings[nu][v], torus_rings[nu][nv], torus_rings[u][nv]))
                    f.material_index = mat_i
                except ValueError:
                    pass

    # Radiant Central Concord Planetary Sphere
    bm_s = b.bm("raw")
    res_s = bmesh.ops.create_icosphere(
        bm_s, subdivisions=3, radius=1.85,
        matrix=Matrix.Translation(Vector((ax, ay, orb_z))),
    )
    sv = set(res_s["verts"])
    mi_c = MER_SLOT_IDX["mer_emi_cyan"]
    for f in bm_s.faces:
        if all(v in sv for v in f.verts):
            f.material_index = mi_c

    return b.finish(collection=collection)


# ===========================================================================
# Standalone Export Runner (Exports both GLBs + meridian_landmarks_manifest.json)
# ===========================================================================
def export_all_landmarks(out_dir: str = MER_OUT_DIR) -> dict[str, Any]:
    os.makedirs(out_dir, exist_ok=True)
    # Clean scene
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    mats = build_meridian_materials(twilight=False)
    manifest: dict[str, Any] = {
        "schema_version": "1.0.0",
        "city_id": "arden_port_meridian",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "ue_content_folder": "/Game/Art/Cities/ArdenMeridian",
        "landmarks": [],
    }

    builders = [
        ("mer_concord_spire_540m", "The Concord Spire (540 m Iconic Capital Central Tower)", build_concord_spire_540m),
        ("mer_concord_capitol_140m", "The Arden Concord Capitol & Senate Plaza (140 m Seat of Government)", build_concord_capitol_140m),
    ]

    for lid, desc, fn in builders:
        t0 = time.time()
        obj = fn(mats)
        glb_path = os.path.join(out_dir, f"{lid}.glb")
        export_glb(obj, glb_path)
        mesh = obj.data
        mesh.calc_loop_triangles()
        tris = len(mesh.loop_triangles)
        verts = len(mesh.vertices)
        xs = [v.co.x for v in mesh.vertices]
        ys = [v.co.y for v in mesh.vertices]
        zs = [v.co.z for v in mesh.vertices]
        rec = {
            "id": lid,
            "description": desc,
            "visual_glb": os.path.relpath(glb_path, PROJECT).replace(os.sep, "/"),
            "ue_static_mesh": f"/Game/Art/Cities/ArdenMeridian/SM_{lid}.SM_{lid}",
            "triangles": tris,
            "vertices": verts,
            "size_bytes": os.path.getsize(glb_path),
            "bounds_min": [round(min(xs), 2), round(min(ys), 2), round(min(zs), 2)],
            "bounds_max": [round(max(xs), 2), round(max(ys), 2), round(max(zs), 2)],
            "material_slots": [m.name for m in mesh.materials if m is not None],
            "build_s": round(time.time() - t0, 2),
        }
        manifest["landmarks"].append(rec)
        print(
            f"[meridian_landmarks_kit] Exported {lid}.glb | tris={tris:,} | "
            f"bounds_z=[{rec['bounds_min'][2]}, {rec['bounds_max'][2]}] | {rec['size_bytes']//1024} KB | {rec['build_s']}s",
            flush=True,
        )
        bpy.data.objects.remove(obj, do_unlink=True)

    man_path = os.path.join(out_dir, "meridian_landmarks_manifest.json")
    with open(man_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    print(f"[meridian_landmarks_kit] Wrote manifest: {man_path}", flush=True)
    return manifest


if __name__ == "__main__":
    export_all_landmarks()

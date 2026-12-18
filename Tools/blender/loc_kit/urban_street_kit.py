"""SpaceGame Modular Sci-Fi Urban Concourse & Superblock Kit (`urban_street_kit.py`).

Purpose-sculpts 16 cohesive, dual-scale scanned-PBR modular sci-fi urban concourse,
pedestrian promenade, mag-transit skyway, storefront, stairway, service alley, waterfront,
dense mid-rise, courtyard, transit concourse, commercial galleria, and freight rail-yard
assets for **Port Meridian V4** (and all reusable `CityArchitect` cities on Arden & beyond):

  1.  `urb_boulevard_4lane_32m`      — 32×32m Sci-Fi Grand Pedestrian Promenade & Raised Mag-Transit Concourse (ZERO car lanes!)
  2.  `urb_intersection_plaza_32m`   — 32×32m Architectural Civic Concourse Junction & Octagonal Plaza Square w/ Canopy & Holo Kiosk
  3.  `urb_side_street_24m`          — 24×12m Intimate Sci-Fi Pedestrian Arcade & Service Lane w/ cable-trench grates & LED curbing
  4.  `urb_back_alley_16m`           — 16×6m gritty concrete service alley w/ central drain trench, pipes, transformers, shutters & cables
  5.  `urb_city_block_plinth_48m`    — 48×48m paved granite/terrazzo superblock deck slab w/ curbed perimeter & -14m battered retaining skirt
  6.  `urb_highway_viaduct_48m`      — 48×18m Elevated Mag-Transit & Skyway Viaduct (Z=+14m, -28m deep bedrock/sea piers) w/ twin mag-rails
  7.  `urb_highway_onramp_40m`       — 40×10.5m sloped Mag-Skyway Guideway Ramp bridging smoothly Z=+14m -> Z=0m
  8.  `urb_shopfront_arcade_24m`     — 24×8m ground-floor glazed storefront arcade w/ varied signage atlas, multi-tone awnings & warm interiors
  9.  `urb_grand_civic_stairs_16m`   — 16×20m monumental 2-flight civic stairway (+8m rise) w/ step lighting, landing & parallel ramp
  10. `urb_pedestrian_skywalk_24m`   — 24×5.2m enclosed glass-and-titanium elevated pedestrian skybridge linking urban terraces
  11. `urb_harbor_promenade_quay_48m`— 48×24m clean heavy poured-concrete marine seawall, docking quay, wide stairs & upper boardwalk
  12. `urb_dense_midrise_row_48m`    — 48×26m continuous 3-building shoulder-to-shoulder mid-rise city block over 7 varied ground-floor shops
  13. `urb_courtyard_block_48m`      — 48×48m perimeter courtyard block w/ hollow sunken pedestrian plaza, skylight atrium & stepped 4-7F wings
  14. `urb_transit_hub_plaza_48m`    — 48×48m enterable multi-modal transit concourse w/ vaulted glass-titanium canopy, holo boards & escalators
  15. `urb_commercial_galleria_48m`  — 48×48m terraced shopping galleria block w/ stepped rooftop promenades, clerestory roof & double-height arcades
  16. `urb_freight_rail_yard_48m`    — 48×48m Heavy Concrete & Gunmetal industrial freight depot, mag-rail tracks & twin traveling gantry cranes

Design Laws enforced:
  - 100% world-aligned dual-scale CC0 scanned PBR (`SourceAssets/pbr_library/`)
  - ZERO 2024 modern car asphalt lanes, ZERO dashed yellow lines, ZERO white zebra crosswalks, ZERO traffic lights!
  - ZERO `dark_metal` (diamond-plate) bleed anywhere
  - Preserved exact 2K `scifi_signage_atlas.png` & `ui_screens_atlas.png` UV regions (6-8 distinct tiles!)
  - Balanced inhabited window emission (rich amber/gold/cyan in twilight, NEVER blown-out white cubes)
  - Blender 5.2.1-safe bmesh + angle-limited bevel buckets + GLB export + in-memory cache API

Usage (ALWAYS run on AWS Cloud GPU/Blender worker — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/urban_street_kit.py \
      --sync-out SourceAssets/generated/loc_kit/urban_street_kit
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

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

# 100% Opaque Nanite-safe Tier-3 semantic material palette for UrbanStreetBuilder (ZERO glass!)
_URB_T3_PALETTE: dict[str, str] = {
    "hull": "urb_slate_titanium",
    "gunmetal": "urb_gunmetal_mech",
    "frame": "urb_slate_titanium",
    "dark": "urb_terrazzo_dark",
    "chrome": "urb_champagne_gold",
    "brass": "urb_champagne_gold",
    "copper": "urb_champagne_gold",
    "rubber": "urb_rubber_fender",
    "fabric": "urb_awning_fabric",
    "wood": "urb_concourse_wood",
    "concrete": "urb_curb_stone",
    "grate": "urb_grate_steel",
    "ceramic": "urb_limestone_trim",
    "accent": "urb_champagne_gold",
    "accent_red": "urb_awning_terracotta",
    "accent_blue": "urb_slate_titanium",
    "hazard": "urb_lane_amber",
    "emi_cyan": "urb_emi_cyan",
    "emi_amber": "urb_emi_amber",
    "emi_warm": "urb_emi_warm_lamp",
    "emi_red": "urb_emi_amber",
    "emi_green": "urb_emi_emerald",
    "ui_screen": "urb_ui_screen",
    "signage": "urb_signage_plate",
}

_URB_T3_BUCKET_MAP: dict[str, str] = {
    "heavy": "shell",
    "plate": "shell",
    "mech": "frame",
    "fine": "detail",
    "smooth": "smooth",
    "raw": "raw",
}

URB_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "urban_street_kit")
URB_UE_FOLDER = "/Game/Art/Modular/UrbanStreetKit"

# ---------------------------------------------------------------------------
# Bevel Buckets & Canonical Material Slots
# ---------------------------------------------------------------------------
URB_BUCKETS: dict[str, tuple[float, int, float]] = {
    "mega":   (0.18,  2, 26.0),  # Retaining walls, viaduct piers, building carapaces, heavy curbs
    "shell":  (0.065, 2, 25.0),  # Sidewalks, parapets, canopies, planters, colonnade piers, steps
    "frame":  (0.025, 2, 26.0),  # Streetlamp masts, trusses, mullions, pipes, handrails, bollards
    "detail": (0.010, 1, 30.0),  # Fine louvers, fixtures, valve wheels, transformers, trim
    "smooth": (0.0,   0, 56.0),  # Cylinders, cables, sculpted planter canopy foliage
    "raw":    (0.0,   0, 32.0),  # Road paint markings, glazing, emissive strips, grate planes
    "atlas":  (0.0,   0, 32.0),  # Exact UV-mapped 2K signage & UI atlas quads (never box-overwritten!)
}

URB_SLOTS: list[str] = [
    "urb_asphalt_road",       # 0: Real scanned dark weathered coastal urban asphalt (`asphalt_pad`)
    "urb_sidewalk_granite",   # 1: Architectural granite-concrete sidewalk pavers (`sandstone_block`)
    "urb_curb_stone",         # 2: Chamfered pale-limestone road curbstones & treads (`adobe_plaster`)
    "urb_retaining_concrete", # 3: Heavy battered board-formed terraced retaining wall concrete (`concrete_brutalist`)
    "urb_terrazzo_dark",      # 4: Honed dark emerald-charcoal civic plaza & skywalk deck inlay
    "urb_limestone_facade",   # 5: Warm Arden pearl-limestone cladding (`concrete_brutalist`)
    "urb_limestone_trim",     # 6: Brighter ivory-limestone cornices, fascias & arcade piers (`adobe_plaster`)
    "urb_slate_titanium",     # 7: Satin brushed slate-titanium girders, lamps, mullions (`brushed_titanium`)
    "urb_gunmetal_mech",      # 8: Forged dark slate-gunmetal pipes, transformers, trusses (`brushed_titanium`)
    "urb_champagne_gold",     # 9: Brushed champagne-gold handrails, canopy trim, bollards (`brushed_titanium`)
    "urb_lane_white",         # 10: Crisp weathered retro-reflective white lane / crosswalk paint
    "urb_lane_amber",         # 11: Crisp amber-gold double centerline & tactile curb warning paint
    "urb_grate_steel",        # 12: Cast-iron storm drain & alley trench grating (`rusty_grate` ONLY on grates!)
    "urb_glass_shop",         # 13: Clear/tinted storefront & skywalk architectural glass
    "urb_glass_curtain",      # 14: Balanced reflective tower curtain glass (realistic inhabited windows!)
    "urb_shop_interior_glow", # 15: Warm inviting illuminated retail interior backdrop & display glow
    "urb_emi_warm_lamp",      # 16: Warm 3200K civic streetlamp / canopy / stair nosing LED glow
    "urb_emi_cyan",           # 17: Crisp cyan transit / highway rail / traffic signal glow
    "urb_emi_amber",          # 18: Warm amber highway strip / alley sconce / caution beacon glow
    "urb_signage_plate",      # 19: Real 2K `scifi_signage_atlas.png` illuminated commercial signage
    "urb_ui_screen",          # 20: Real 2K `ui_screens_atlas.png` kiosks, vending & transit displays
    "urb_awning_fabric",      # 21: Woven teal-slate architectural shop awning (`canvas_tarp`)
    "urb_planter_foliage",    # 22: Lush manicured emerald greenery strictly inside curbed stone planters
    "urb_rubber_fender",      # 23: Dark weathered marine dock rubber bumper / cable insulation
    "urb_awning_terracotta",  # 24: Warm burnt-terracotta woven architectural cafe awning (`canvas_tarp`)
    "urb_awning_ivory",       # 25: Warm pearl-ivory civic architectural storefront awning (`canvas_tarp`)
    "urb_emi_emerald",        # 26: Crisp emerald-mint storefront boutique accent LED glow
    "urb_concourse_wood",     # 27: Warm architectural fluted cedar/oak concourse ceiling & bench trim
    "urb_obsidian_glaze",     # 28: Opaque Nanite-safe reflective inhabited obsidian curtain wall (ZERO glass!)
    "urb_obsidian_cavity",    # 29: Opaque Nanite-safe dark anodized storefront & balustrade recess (ZERO glass!)
]
URB_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(URB_SLOTS)}


# ---------------------------------------------------------------------------
# World-Aligned Dual-Scale Scanned PBR Shader Builders (ZERO dark_metal!)
# ---------------------------------------------------------------------------
def _make_world_pbr_mat(
    name: str,
    base_id: str,
    *,
    tint: tuple[float, float, float],
    metallic: float = 0.0,
    rough_lo: float = 0.35,
    rough_hi: float = 0.78,
    scan_scale: float = 0.45,
    bump_strength: float = 0.72,
    panel_scale: float = 0.25,
    panel_seam_strength: float = 0.42,
    panel_var: float = 0.055,
    moss_amount: float = 0.08,
    grime_amount: float = 0.24,
    coat_weight: float = 0.0,
    coat_rough: float = 0.30,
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
    out.location = (1820, 120)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1500, 120)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.46)
    if coat_weight > 1e-3:
        pbr._set_input_if_exists(bsdf, "Coat Weight", coat_weight)
        pbr._set_input_if_exists(bsdf, "Coat Roughness", coat_rough)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1620, -240)

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-1320, 120)
    s_world = float(scan_scale) / max(phys_m, 0.25)
    mapping.inputs["Scale"].default_value = (s_world, s_world, s_world)
    nt.links.new(geom.outputs["Position"], mapping.inputs["Vector"])

    def _scan_tex(slot_key: str, cs: str, loc: tuple[int, int]):
        rel = maps.get(slot_key)
        if not rel:
            return None
        path = pbr.PBR_LIB_DIR / rel
        if not path.exists():
            return None
        n = nt.nodes.new("ShaderNodeTexImage")
        n.location = loc
        n.image = pbr._load_image_cached(path, colorspace=cs)
        n.projection = "BOX"
        n.projection_blend = 0.24
        nt.links.new(mapping.outputs["Vector"], n.inputs["Vector"])
        return n

    n_col = _scan_tex("col", "sRGB", (-1020, 520))
    n_ao = _scan_tex("ao", "Non-Color", (-1020, 220))
    n_rough = _scan_tex("rough", "Non-Color", (-1020, -80))
    n_nor = _scan_tex("nor_gl", "Non-Color", (-1020, -380))
    n_disp = _scan_tex("disp", "Non-Color", (-1020, -680))

    if n_col is not None:
        col_sock = n_col.outputs["Color"]
        if base_id == "brushed_titanium":
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.location = (-760, 540)
            hsv.inputs["Saturation"].default_value = 0.20
            hsv.inputs["Value"].default_value = 2.40
            nt.links.new(col_sock, hsv.inputs["Color"])
            col_sock = pbr._mix_rgba(nt, "MIX", 0.34, hsv.outputs["Color"], (0.72, 0.74, 0.76), loc=(-600, 540))
        elif base_id == "asphalt_pad":
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.location = (-760, 540)
            hsv.inputs["Saturation"].default_value = 0.25
            hsv.inputs["Value"].default_value = 1.15
            nt.links.new(col_sock, hsv.inputs["Color"])
            col_sock = hsv.outputs["Color"]
        col_sock = pbr._mix_rgba(nt, "MULTIPLY", 1.0, col_sock, tint, loc=(-440, 520))
    else:
        col_sock = tint

    if n_ao is not None:
        col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.50, col_sock, n_ao.outputs["Color"], loc=(-280, 520))

    # Dual-scale macro breakup (eliminates tiling across kilometer-long avenues!)
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-800, 820)
    n_macro.inputs["Scale"].default_value = 0.045
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.64
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    n_mid = nt.nodes.new("ShaderNodeTexNoise")
    n_mid.location = (-800, 1020)
    n_mid.inputs["Scale"].default_value = 0.28
    n_mid.inputs["Detail"].default_value = 6.0
    n_mid.inputs["Roughness"].default_value = 0.66
    nt.links.new(geom.outputs["Position"], n_mid.inputs["Vector"])

    macro_f = pbr._mix_float(nt, 0.45, n_macro.outputs["Fac"], n_mid.outputs["Fac"], loc=(-580, 880))
    macro_tint = pbr._mix_rgba(
        nt, "MIX", macro_f,
        (0.84, 0.85, 0.84),
        (1.08, 1.07, 1.05),
        loc=(-380, 860), clamp_result=False,
    )
    col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.78, col_sock, macro_tint, loc=(-120, 540))

    # Triplanar architectural paver / concrete panel seam grid
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-1320, -1040)
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-1320, -1260)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    panel_seam = None
    if panel_seam_strength > 1e-3 and panel_scale > 1e-4:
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

        def _brick(vec_sock, loc):
            br = nt.nodes.new("ShaderNodeTexBrick")
            br.location = loc
            br.offset = 0.5
            br.offset_frequency = 2
            br.squash = 1.0
            br.inputs["Scale"].default_value = panel_scale
            br.inputs["Brick Width"].default_value = 1.50
            br.inputs["Row Height"].default_value = 0.85
            br.inputs["Mortar Size"].default_value = 0.012
            br.inputs["Mortar Smooth"].default_value = 0.14
            br.inputs["Color1"].default_value = (1.0 - panel_var, 1.0 - panel_var * 0.9, 1.0 - panel_var * 0.8, 1.0)
            br.inputs["Color2"].default_value = (1.0 + panel_var * 0.65, 1.0 + panel_var * 0.62, 1.0 + panel_var * 0.55, 1.0)
            br.inputs["Mortar"].default_value = (0.34, 0.36, 0.38, 1.0)
            nt.links.new(vec_sock, br.inputs["Vector"])
            return br

        br_xz = _brick(comb_xz.outputs["Vector"], (-840, -960))
        br_yz = _brick(comb_yz.outputs["Vector"], (-840, -1180))
        br_xy = _brick(comb_xy.outputs["Vector"], (-840, -1400))

        abs_nx = pbr._math(nt, "ABSOLUTE", sep_n.outputs["X"], loc=(-1060, -1460))
        abs_ny = pbr._math(nt, "ABSOLUTE", sep_n.outputs["Y"], loc=(-1060, -1580))
        abs_nz = pbr._math(nt, "ABSOLUTE", sep_n.outputs["Z"], loc=(-1060, -1700))

        w_xy = pbr._map_range(nt, pbr._math(nt, "SUBTRACT", abs_nx, abs_ny, loc=(-880, -1520)), -0.18, 0.18, 0.0, 1.0, loc=(-700, -1520), interp="SMOOTHSTEP")
        w_top = pbr._map_range(nt, abs_nz, 0.52, 0.78, 0.0, 1.0, loc=(-700, -1680), interp="SMOOTHSTEP")

        w_col = pbr._mix_rgba(nt, "MIX", w_xy, br_xz.outputs["Color"], br_yz.outputs["Color"], loc=(-500, -1040), clamp_result=False)
        p_col = pbr._mix_rgba(nt, "MIX", w_top, w_col, br_xy.outputs["Color"], loc=(-320, -1140), clamp_result=False)
        w_seam = pbr._mix_float(nt, w_xy, br_xz.outputs["Fac"], br_yz.outputs["Fac"], loc=(-500, -1260))
        panel_seam = pbr._mix_float(nt, w_top, w_seam, br_xy.outputs["Fac"], loc=(-320, -1340))
        col_sock = pbr._mix_rgba(nt, "MULTIPLY", min(1.0, panel_seam_strength * 1.12), col_sock, p_col, loc=(80, 520))

    # Roughness with subtle damp-coastal variation
    r_base = n_rough.outputs["Color"] if n_rough is not None else 0.5 * (rough_lo + rough_hi)
    r_var = pbr._math(nt, "MULTIPLY", pbr._math(nt, "SUBTRACT", macro_f, 0.5, loc=(-420, -200)), 0.22, loc=(-260, -200))
    r_comb = pbr._math(nt, "ADD", r_base, r_var, loc=(-120, -120))
    if panel_seam is not None:
        r_comb = pbr._mix_float(nt, pbr._math(nt, "MULTIPLY", panel_seam, panel_seam_strength, loc=(20, -240), use_clamp=True), r_comb, 0.90, loc=(160, -120))
    rough_sock = pbr._map_range(nt, r_comb, 0.10, 0.95, rough_lo, rough_hi, loc=(320, -120), clamp=True)
    metal_sock = pbr._math(nt, "ADD", float(metallic), 0.0, loc=(320, -340), use_clamp=True)

    # Normal + displacement bump + seam groove bump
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
        b1.inputs["Strength"].default_value = bump_strength * 0.58
        b1.inputs["Distance"].default_value = 0.028
        nt.links.new(n_disp.outputs["Color"], b1.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, b1.inputs["Normal"])
        normal_sock = b1.outputs["Normal"]
    if panel_seam is not None:
        b2 = nt.nodes.new("ShaderNodeBump")
        b2.location = (60, -560)
        b2.invert = True
        b2.inputs["Strength"].default_value = min(0.85, panel_seam_strength * 0.88)
        b2.inputs["Distance"].default_value = 0.032
        nt.links.new(panel_seam, b2.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, b2.inputs["Normal"])
        normal_sock = b2.outputs["Normal"]

    # Crevice AO grime & subtle moss on upward concrete edges
    ao_node = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_node.samples = 8
    ao_node.only_local = True
    ao_node.location = (440, 260)
    ao_node.inputs["Distance"].default_value = 2.4
    ao_cav = pbr._map_range(nt, pbr._math(nt, "SUBTRACT", 1.0, ao_node.outputs["AO"], loc=(580, 260)), 0.08, 0.72, 0.0, 1.0, loc=(720, 260))

    if grime_amount > 1e-3:
        g_fac = pbr._math(nt, "MULTIPLY", ao_cav, grime_amount, loc=(880, 260), use_clamp=True)
        col_sock = pbr._mix_rgba(nt, "MIX", g_fac, col_sock, (0.11, 0.13, 0.12), loc=(1040, 480))
        rough_sock = pbr._mix_float(nt, g_fac, rough_sock, 0.88, loc=(1040, -120))

    if moss_amount > 1e-3:
        up_m = pbr._map_range(nt, sep_n.outputs["Z"], 0.65, 0.92, 0.0, 1.0, loc=(580, 40), interp="SMOOTHSTEP")
        m_n = pbr._map_range(nt, macro_f, 0.42, 0.76, 0.0, 1.0, loc=(580, -80), interp="SMOOTHSTEP")
        mf = pbr._math(nt, "MULTIPLY", pbr._math(nt, "MULTIPLY", up_m, m_n, loc=(760, 0), use_clamp=True), moss_amount, loc=(920, 0), use_clamp=True)
        col_sock = pbr._mix_rgba(nt, "MIX", mf, col_sock, (0.12, 0.21, 0.10), loc=(1240, 460))
        rough_sock = pbr._mix_float(nt, mf, rough_sock, 0.92, loc=(1240, -120))

    nt.links.new(col_sock, bsdf.inputs["Base Color"])
    nt.links.new(rough_sock, bsdf.inputs["Roughness"])
    nt.links.new(metal_sock, bsdf.inputs["Metallic"])
    if normal_sock is not None:
        nt.links.new(normal_sock, bsdf.inputs["Normal"])

    mat.use_fake_user = True
    return mat


def _make_balanced_urban_window_glass(name: str, *, twilight: bool = False) -> bpy.types.Material:
    """Realistic reflective architectural glazing with balanced inhabited warm/cool rooms.
    Explicitly tuned so twilight cities sparkle with crisp jewel-like amber/gold/cyan windows
    (NEVER blown-out solid white cubes!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (0.04, 0.10, 0.13, 1.0)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1220, 80)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (900, 80)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Base Color"].default_value = (0.025, 0.058, 0.074, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.70 if not twilight else 0.58
    bsdf.inputs["Roughness"].default_value = 0.06
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.65)
    pbr._set_input_if_exists(bsdf, "Coat Roughness", 0.03)
    pbr._set_input_if_exists(bsdf, "IOR", 1.52)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-880, -180)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-660, -180)
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    # Combine horizontal facade coordinate (X + Y) and vertical floor height (Z)
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    comb.location = (-440, -180)
    xy_sum = pbr._math(nt, "ADD", sep.outputs["X"], sep.outputs["Y"], loc=(-540, -40))
    nt.links.new(xy_sum, comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])

    # Fine-pitched architectural window mullions (~3.4 m floor-to-floor, 2.2 m bays!)
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.location = (-200, -180)
    br.offset = 0.0
    br.inputs["Scale"].default_value = 0.34
    br.inputs["Brick Width"].default_value = 0.92
    br.inputs["Row Height"].default_value = 1.12
    br.inputs["Mortar Size"].default_value = 0.22   # Crisp dark floor spandrels & vertical mullions!
    br.inputs["Mortar Smooth"].default_value = 0.04
    br.inputs["Color1"].default_value = (1.00, 0.72, 0.34, 1.0)  # Warm golden-amber inhabited interior
    br.inputs["Color2"].default_value = (0.64, 0.88, 0.92, 1.0)  # Cool soft cyan-white office interior
    br.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(comb.outputs["Vector"], br.inputs["Vector"])

    # Per-room cellular occupancy (Voronoi cell hash -> ~32% of individual rooms lit!)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-200, -460)
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 0.22
    vor.inputs["Randomness"].default_value = 0.25
    nt.links.new(geom.outputs["Position"], vor.inputs["Vector"])

    sep_c = nt.nodes.new("ShaderNodeSeparateColor")
    sep_c.location = (0, -460)
    nt.links.new(vor.outputs["Color"], sep_c.inputs["Color"])

    # Only rooms with hash > threshold light up -> realistic sparse architectural sparkle!
    occ = pbr._map_range(
        nt, sep_c.outputs["Red"],
        0.64 if not twilight else 0.56,
        0.72 if not twilight else 0.68,
        0.0, 1.0, loc=(200, -420), interp="SMOOTHSTEP",
    )
    not_mullion = pbr._math(nt, "SUBTRACT", 1.0, br.outputs["Fac"], loc=(200, -220), use_clamp=True)
    # Vary brightness per lit room (0.35 .. 1.0) so it never flattens into uniform glare
    room_dim = pbr._map_range(nt, sep_c.outputs["Green"], 0.0, 1.0, 0.35, 1.0, loc=(200, -600))
    lit_mask = pbr._math(
        nt, "MULTIPLY",
        pbr._math(nt, "MULTIPLY", occ, not_mullion, loc=(380, -300), use_clamp=True),
        room_dim,
        loc=(520, -340), use_clamp=True,
    )
    emi_str = pbr._math(nt, "MULTIPLY", lit_mask, 0.55 if not twilight else 2.15, loc=(680, -340))

    if bsdf.inputs.get("Emission Color") is not None:
        nt.links.new(br.outputs["Color"], bsdf.inputs["Emission Color"])
    if bsdf.inputs.get("Emission Strength") is not None:
        nt.links.new(emi_str, bsdf.inputs["Emission Strength"])

    mat.use_fake_user = True
    return mat


def _make_storefront_clear_glass(name: str) -> bpy.types.Material:
    """Crystal-clear low-iron architectural glass (storefronts, skywalks & vaulted concourses)
    with crisp grazing Fresnel reflection and ZERO milky haze."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (560, 0)
    mix_fres = nt.nodes.new("ShaderNodeMixShader")
    mix_fres.location = (300, -140)

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (120, 260)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (20, 60)
    transp.inputs["Color"].default_value = (0.97, 0.99, 1.00, 1.0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-160, -80)
    lw.inputs["Blend"].default_value = 0.14
    fres_fac = pbr._map_range(nt, lw.outputs["Fresnel"], 0.0, 1.0, 0.06, 0.42, loc=(40, -100), clamp=True)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.location = (20, -280)
    glossy.inputs["Color"].default_value = (0.82, 0.94, 0.98, 1.0)
    glossy.inputs["Roughness"].default_value = 0.025

    nt.links.new(fres_fac, mix_fres.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_fres.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_fres.inputs[2])

    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_fres.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    mat.use_fake_user = True
    return mat


def _make_paint_mat(name: str, rgb: tuple[float, float, float], rough: float = 0.58) -> bpy.types.Material:
    """Photorealistic weathered thermoplastic road paint with subtle asphalt-grain roughness & tire wear."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (*rgb, 1.0)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (480, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.36)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-680, 0)
    noise_wear = nt.nodes.new("ShaderNodeTexNoise")
    noise_wear.location = (-400, 140)
    noise_wear.inputs["Scale"].default_value = 0.85
    noise_wear.inputs["Detail"].default_value = 7.0
    noise_wear.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], noise_wear.inputs["Vector"])

    noise_grit = nt.nodes.new("ShaderNodeTexNoise")
    noise_grit.location = (-400, -140)
    noise_grit.inputs["Scale"].default_value = 18.0
    noise_grit.inputs["Detail"].default_value = 8.0
    noise_grit.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], noise_grit.inputs["Vector"])

    # Tire-wear dark asphalt bleed + retro-reflective matte paint variation
    scuff = pbr._mix_float(nt, 0.38, noise_wear.outputs["Fac"], noise_grit.outputs["Fac"], loc=(-160, 80))
    wear = pbr._mix_rgba(
        nt, "MIX", scuff,
        (rgb[0] * 0.60, rgb[1] * 0.60, rgb[2] * 0.60),
        (rgb[0] * 0.94, rgb[1] * 0.94, rgb[2] * 0.94),
        loc=(140, 140),
    )
    nt.links.new(wear, bsdf.inputs["Base Color"])

    rough_var = pbr._map_range(nt, scuff, 0.15, 0.85, max(0.38, rough - 0.16), min(0.86, rough + 0.18), loc=(140, -60), clamp=True)
    nt.links.new(rough_var, bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.0

    # Subtle asphalt aggregate micro-bump showing right through the thin painted line
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (180, -240)
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.012
    nt.links.new(noise_grit.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    mat.use_fake_user = True
    return mat


def _make_shop_interior_shader(name: str, *, twilight: bool = False) -> bpy.types.Material:
    """Warm architectural illuminated retail interior backdrop with subtle vertical boutique
    shelving & warm golden/amber/teal depth bands (NEVER flat blown-out white planes!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (860, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (540, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-740, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-520, 0)
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    comb.location = (-300, 60)
    xy = pbr._math(nt, "ADD", sep.outputs["X"], sep.outputs["Y"], loc=(-410, 140))
    nt.links.new(xy, comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])

    br = nt.nodes.new("ShaderNodeTexBrick")
    br.location = (-80, 60)
    br.offset = 0.0
    br.inputs["Scale"].default_value = 0.85
    br.inputs["Brick Width"].default_value = 0.95
    br.inputs["Row Height"].default_value = 0.55
    br.inputs["Mortar Size"].default_value = 0.16
    br.inputs["Mortar Smooth"].default_value = 0.08
    br.inputs["Color1"].default_value = (0.98, 0.74, 0.42, 1.0)
    br.inputs["Color2"].default_value = (0.86, 0.76, 0.60, 1.0)
    br.inputs["Mortar"].default_value = (0.14, 0.12, 0.10, 1.0)
    nt.links.new(comb.outputs["Vector"], br.inputs["Vector"])

    # Vary shop warmth smoothly across street bays
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-280, -240)
    vor.inputs["Scale"].default_value = 0.14
    nt.links.new(geom.outputs["Position"], vor.inputs["Vector"])
    sep_c = nt.nodes.new("ShaderNodeSeparateColor")
    sep_c.location = (-80, -240)
    nt.links.new(vor.outputs["Color"], sep_c.inputs["Color"])

    tint = pbr._mix_rgba(
        nt, "MIX", sep_c.outputs["Red"],
        (1.00, 0.78, 0.48),
        (0.76, 0.92, 0.88),
        loc=(140, -160),
    )
    col = pbr._mix_rgba(nt, "MULTIPLY", 0.55, br.outputs["Color"], tint, loc=(280, 60))
    nt.links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.45
    if bsdf.inputs.get("Emission Color") is not None:
        nt.links.new(col, bsdf.inputs["Emission Color"])
    if bsdf.inputs.get("Emission Strength") is not None:
        shelf_lum = pbr._map_range(nt, br.outputs["Fac"], 0.0, 1.0, 1.55 if not twilight else 3.4, 0.18, loc=(280, -180))
        nt.links.new(shelf_lum, bsdf.inputs["Emission Strength"])

    mat.use_fake_user = True
    return mat


def build_urban_street_materials(*, twilight: bool = False) -> dict[str, bpy.types.Material]:
    """Builds all 28 dual-scale scanned-PBR materials for Port Meridian's 16-Module Urban Street Kit."""
    suf = "_Tw" if twilight else "_Day"
    emi_m = 2.1 if twilight else 1.0
    return {
        "urb_asphalt_road": _make_world_pbr_mat(
            f"URB_AsphaltRoad{suf}", "asphalt_pad",
            tint=(0.24, 0.26, 0.29), metallic=0.0, rough_lo=0.42, rough_hi=0.78,
            scan_scale=0.55, bump_strength=0.78, panel_scale=0.0, panel_seam_strength=0.0,
            moss_amount=0.0, grime_amount=0.28, coat_weight=0.14 if twilight else 0.06, coat_rough=0.28,
        ),
        "urb_sidewalk_granite": _make_world_pbr_mat(
            f"URB_SidewalkGranite{suf}", "sandstone_block",
            tint=(0.68, 0.67, 0.63), metallic=0.0, rough_lo=0.52, rough_hi=0.80,
            scan_scale=0.52, bump_strength=0.68, panel_scale=0.45, panel_seam_strength=0.48,
            panel_var=0.055, moss_amount=0.04, grime_amount=0.22,
        ),
        "urb_curb_stone": _make_world_pbr_mat(
            f"URB_CurbStone{suf}", "adobe_plaster",
            tint=(0.82, 0.80, 0.74), metallic=0.0, rough_lo=0.48, rough_hi=0.76,
            scan_scale=0.58, bump_strength=0.62, panel_scale=0.38, panel_seam_strength=0.38,
            panel_var=0.045, moss_amount=0.04, grime_amount=0.24,
        ),
        "urb_retaining_concrete": _make_world_pbr_mat(
            f"URB_RetainingConcrete{suf}", "concrete_brutalist",
            tint=(0.44, 0.46, 0.43), metallic=0.0, rough_lo=0.62, rough_hi=0.90,
            scan_scale=0.34, bump_strength=0.88, panel_scale=0.14, panel_seam_strength=0.60,
            panel_var=0.070, moss_amount=0.22, grime_amount=0.40,
        ),
        "urb_terrazzo_dark": _make_world_pbr_mat(
            f"URB_TerrazzoDark{suf}", "concrete_brutalist",
            tint=(0.24, 0.27, 0.29), metallic=0.04, rough_lo=0.38, rough_hi=0.58,
            scan_scale=0.58, bump_strength=0.42, panel_scale=0.32, panel_seam_strength=0.44,
            panel_var=0.045, moss_amount=0.0, grime_amount=0.16, coat_weight=0.06, coat_rough=0.36,
        ),
        "urb_limestone_facade": _make_world_pbr_mat(
            f"URB_LimestoneFacade{suf}", "concrete_brutalist",
            tint=(0.86, 0.82, 0.75), metallic=0.06, rough_lo=0.38, rough_hi=0.70,
            scan_scale=0.40, bump_strength=0.72, panel_scale=0.15, panel_seam_strength=0.56,
            panel_var=0.062, moss_amount=0.06, grime_amount=0.22,
        ),
        "urb_limestone_trim": _make_world_pbr_mat(
            f"URB_LimestoneTrim{suf}", "adobe_plaster",
            tint=(0.93, 0.90, 0.83), metallic=0.08, rough_lo=0.30, rough_hi=0.58,
            scan_scale=0.48, bump_strength=0.58, panel_scale=0.20, panel_seam_strength=0.46,
            panel_var=0.045, moss_amount=0.04, grime_amount=0.16,
        ),
        "urb_slate_titanium": _make_world_pbr_mat(
            f"URB_SlateTitanium{suf}", "brushed_titanium",
            tint=(0.24, 0.30, 0.35), metallic=0.78, rough_lo=0.24, rough_hi=0.48,
            scan_scale=0.55, bump_strength=0.52, panel_scale=0.18, panel_seam_strength=0.48,
            panel_var=0.055, moss_amount=0.0, grime_amount=0.20,
        ),
        "urb_gunmetal_mech": _make_world_pbr_mat(
            f"URB_GunmetalMech{suf}", "brushed_titanium",
            tint=(0.13, 0.16, 0.19), metallic=0.84, rough_lo=0.32, rough_hi=0.58,
            scan_scale=0.65, bump_strength=0.62, panel_scale=0.24, panel_seam_strength=0.38,
            panel_var=0.045, moss_amount=0.0, grime_amount=0.32,
        ),
        "urb_champagne_gold": _make_world_pbr_mat(
            f"URB_ChampagneGold{suf}", "brushed_titanium",
            tint=(0.82, 0.68, 0.40), metallic=0.88, rough_lo=0.18, rough_hi=0.38,
            scan_scale=0.68, bump_strength=0.40, panel_scale=0.24, panel_seam_strength=0.28,
            panel_var=0.032, moss_amount=0.0, grime_amount=0.12,
        ),
        "urb_lane_white": _make_paint_mat(f"URB_LaneWhite{suf}", (0.86, 0.85, 0.81), rough=0.60),
        "urb_lane_amber": _make_paint_mat(f"URB_LaneAmber{suf}", (0.92, 0.64, 0.12), rough=0.54),
        "urb_grate_steel": _make_world_pbr_mat(
            f"URB_GrateSteel{suf}", "rusty_grate",
            tint=(0.42, 0.45, 0.47), metallic=0.76, rough_lo=0.36, rough_hi=0.66,
            scan_scale=1.35, bump_strength=0.92, panel_scale=0.0, panel_seam_strength=0.0,
            moss_amount=0.0, grime_amount=0.36,
        ),
        "urb_glass_shop": _make_storefront_clear_glass(f"URB_GlassShop{suf}"),
        "urb_glass_curtain": _make_balanced_urban_window_glass(f"URB_GlassCurtain{suf}", twilight=twilight),
        "urb_shop_interior_glow": _make_shop_interior_shader(f"URB_ShopInteriorGlow{suf}", twilight=twilight),
        "urb_emi_warm_lamp": pbr.get_emissive_material(
            f"URB_EmiWarmLamp{suf}", (1.00, 0.84, 0.54), strength=6.8 * emi_m,
        ),
        "urb_emi_cyan": pbr.get_emissive_material(
            f"URB_EmiCyan{suf}", (0.16, 0.92, 0.88), strength=5.0 * emi_m,
        ),
        "urb_emi_amber": pbr.get_emissive_material(
            f"URB_EmiAmber{suf}", (1.00, 0.56, 0.14), strength=5.4 * emi_m,
        ),
        "urb_signage_plate": mk._make_atlas_material(
            f"URB_SignagePlate{suf}", mk.SIGNAGE_ATLAS_PATH,
            emission_strength=2.2 * emi_m, roughness=0.26, base_mult=0.40,
        ),
        "urb_ui_screen": mk._make_atlas_material(
            f"URB_UIScreen{suf}", mk.UI_ATLAS_PATH,
            emission_strength=2.8 * emi_m, roughness=0.14, base_mult=0.25,
        ),
        "urb_awning_fabric": _make_world_pbr_mat(
            f"URB_AwningFabric{suf}", "canvas_tarp",
            tint=(0.14, 0.34, 0.36), metallic=0.0, rough_lo=0.78, rough_hi=0.95,
            scan_scale=1.60, bump_strength=0.72, panel_scale=0.0, panel_seam_strength=0.0,
            moss_amount=0.0, grime_amount=0.18,
        ),
        "urb_planter_foliage": _make_world_pbr_mat(
            f"URB_PlanterFoliage{suf}", "canvas_tarp",
            tint=(0.06, 0.22, 0.07), metallic=0.0, rough_lo=0.72, rough_hi=0.94,
            scan_scale=2.20, bump_strength=0.68, panel_scale=0.0, panel_seam_strength=0.0,
            moss_amount=0.45, grime_amount=0.14,
        ),
        "urb_rubber_fender": _make_world_pbr_mat(
            f"URB_RubberFender{suf}", "asphalt_pad",
            tint=(0.08, 0.09, 0.10), metallic=0.0, rough_lo=0.62, rough_hi=0.86,
            scan_scale=1.20, bump_strength=0.55, panel_scale=0.0, panel_seam_strength=0.0,
            moss_amount=0.0, grime_amount=0.25,
        ),
        "urb_awning_terracotta": _make_world_pbr_mat(
            f"URB_AwningTerracotta{suf}", "canvas_tarp",
            tint=(0.56, 0.22, 0.14), metallic=0.0, rough_lo=0.76, rough_hi=0.94,
            scan_scale=1.60, bump_strength=0.72, panel_scale=0.0, panel_seam_strength=0.0,
            moss_amount=0.0, grime_amount=0.18,
        ),
        "urb_awning_ivory": _make_world_pbr_mat(
            f"URB_AwningIvory{suf}", "canvas_tarp",
            tint=(0.82, 0.77, 0.66), metallic=0.0, rough_lo=0.74, rough_hi=0.92,
            scan_scale=1.60, bump_strength=0.70, panel_scale=0.0, panel_seam_strength=0.0,
            moss_amount=0.0, grime_amount=0.14,
        ),
        "urb_emi_emerald": pbr.get_emissive_material(
            f"URB_EmiEmerald{suf}", (0.16, 0.90, 0.56), strength=4.8 * emi_m,
        ),
        "urb_concourse_wood": _make_world_pbr_mat(
            f"URB_ConcourseWood{suf}", "adobe_plaster",
            tint=(0.48, 0.30, 0.18), metallic=0.0, rough_lo=0.38, rough_hi=0.62,
            scan_scale=0.90, bump_strength=0.48, panel_scale=0.65, panel_seam_strength=0.36,
            panel_var=0.05, moss_amount=0.0, grime_amount=0.12, coat_weight=0.18, coat_rough=0.28,
        ),
        "urb_obsidian_glaze": _make_balanced_urban_window_glass(
            f"URB_ObsidianGlaze{suf}", twilight=twilight,
        ),
        "urb_obsidian_cavity": _make_world_pbr_mat(
            f"URB_ObsidianCavity{suf}", "brushed_titanium",
            tint=(0.04, 0.09, 0.12), metallic=0.76, rough_lo=0.08, rough_hi=0.18,
            scan_scale=0.72, bump_strength=0.14, panel_scale=0.35, panel_seam_strength=0.28,
            panel_var=0.03, moss_amount=0.0, grime_amount=0.08, coat_weight=0.55, coat_rough=0.06,
        ),
    }


# ---------------------------------------------------------------------------
# Urban Street BMesh Builder Utility (Preserves Exact Atlas UVs!)
# ---------------------------------------------------------------------------
class UrbanStreetBuilder:
    def __init__(self, name: str, mats: dict[str, bpy.types.Material]) -> None:
        self.name = name
        self.mats = mats
        self.buckets: dict[str, bmesh.types.BMesh] = {k: bmesh.new() for k in URB_BUCKETS}
        self._xform_stack: list[Matrix] = [Matrix.Identity(4)]

    @property
    def xform(self) -> Matrix:
        return self._xform_stack[-1]

    def push_xform(self, mat4: Matrix) -> None:
        self._xform_stack.append(self._xform_stack[-1] @ mat4)

    def pop_xform(self) -> None:
        if len(self._xform_stack) > 1:
            self._xform_stack.pop()

    def _t3_bm(self, bucket: str) -> bmesh.types.BMesh:
        return self.bm(_URB_T3_BUCKET_MAP.get(bucket, "detail"))

    def _tag_faces(self, faces, mat_slot: str) -> None:
        mi = self._slot(mat_slot)
        for f in faces:
            f.material_index = mi

    @staticmethod
    def _rot_rad(rot: tuple[float, float, float]) -> Matrix:
        if rot == (0.0, 0.0, 0.0):
            return Matrix.Identity(4)
        return Euler(rot, "XYZ").to_matrix().to_4x4()

    # -- Wave 0 `Tier3Adapter` CAD Primitives (100% closed/watertight BMesh) --

    def box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: str = "urb_slate_titanium",
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        sx, sy, sz = size
        if sx <= 1e-5 or sy <= 1e-5 or sz <= 1e-5:
            return
        bm = self._t3_bm(bucket)
        m = self.xform @ Matrix.Translation(Vector(center)) @ self._rot_rad(rot) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        vset = set(res["verts"])
        self._tag_faces([f for f in bm.faces if all(v in vset for v in f.verts)], mat)

    def chamfer_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        cut: float = 0.02,
        mat: str = "urb_slate_titanium",
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        axis: str = "Z",
    ) -> None:
        sx, sy, sz = size
        if axis == "Z":
            hx, hy, c = sx * 0.5, sy * 0.5, min(cut, sx * 0.42, sy * 0.42)
            pts = [(-hx + c, -hy), (hx - c, -hy), (hx, -hy + c), (hx, hy - c), (hx - c, hy), (-hx + c, hy), (-hx, hy - c), (-hx, -hy + c)]
            self.extrude_poly(pts, sz, axis="Z", center=center, mat=mat, bucket=bucket, rot=rot)
        elif axis == "Y":
            hx, hz, c = sx * 0.5, sz * 0.5, min(cut, sx * 0.42, sz * 0.42)
            pts = [(-hx + c, -hz), (hx - c, -hz), (hx, -hz + c), (hx, hz - c), (hx - c, hz), (-hx + c, hz), (-hx, hz - c), (-hx, -hz + c)]
            self.extrude_poly(pts, sy, axis="Y", center=center, mat=mat, bucket=bucket, rot=rot)
        else:
            hy, hz, c = sy * 0.5, sz * 0.5, min(cut, sy * 0.42, sz * 0.42)
            pts = [(-hy + c, -hz), (hy - c, -hz), (hy, -hz + c), (hy, hz - c), (hy - c, hz), (-hy + c, hz), (-hy, hz - c), (-hy, -hz + c)]
            self.extrude_poly(pts, sx, axis="X", center=center, mat=mat, bucket=bucket, rot=rot)

    def extrude_poly(
        self,
        pts_2d: list[tuple[float, float]],
        depth: float,
        axis: str = "Y",
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "urb_slate_titanium",
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        n = len(pts_2d)
        if n < 3 or depth <= 1e-5:
            return
        area = sum(pts_2d[i][0] * pts_2d[(i + 1) % n][1] - pts_2d[(i + 1) % n][0] * pts_2d[i][1] for i in range(n))
        pts = list(pts_2d) if area >= 0.0 else list(reversed(pts_2d))
        hd = depth * 0.5
        m = self.xform @ Matrix.Translation(Vector(center)) @ self._rot_rad(rot)
        bm = self._t3_bm(bucket)

        def _p3(a: float, b_: float, d: float) -> Vector:
            if axis == "Z":
                return m @ Vector((a, b_, d))
            if axis == "Y":
                return m @ Vector((a, d, b_))
            return m @ Vector((d, a, b_))

        v0 = [bm.verts.new(_p3(a, b_, -hd)) for a, b_ in pts]
        v1 = [bm.verts.new(_p3(a, b_, +hd)) for a, b_ in pts]
        faces = []
        for cap in (list(reversed(v0)) if axis != "Y" else v0, v1 if axis != "Y" else list(reversed(v1))):
            try:
                faces.append(bm.faces.new(cap))
            except ValueError:
                pass
        for i in range(n):
            j = (i + 1) % n
            try:
                faces.append(bm.faces.new([v0[i], v0[j], v1[j], v1[i]] if axis != "Y" else [v0[i], v1[i], v1[j], v0[j]]))
            except ValueError:
                pass
        self._tag_faces(faces, mat)

    def cylinder(
        self,
        center: tuple[float, float, float],
        radius: float,
        height: float,
        mat: str = "urb_gunmetal_mech",
        segs: int = 20,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        r_top: float | None = None,
        cap_ends: bool = True,
    ) -> None:
        if radius <= 1e-5 or height <= 1e-5:
            return
        bm = self._t3_bm(bucket)
        m = self.xform @ Matrix.Translation(Vector(center)) @ self._rot_rad(rot)
        res = bmesh.ops.create_cone(
            bm, cap_ends=cap_ends, cap_tris=False, segments=segs,
            radius1=radius, radius2=(radius if r_top is None else max(1e-5, r_top)),
            depth=height, matrix=m,
        )
        vset = set(res["verts"])
        self._tag_faces([f for f in bm.faces if all(v in vset for v in f.verts)], mat)

    def sphere(
        self,
        center: tuple[float, float, float],
        radius: float | tuple[float, float, float],
        mat: str = "urb_slate_titanium",
        u_segs: int = 18,
        v_segs: int = 12,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        bm = self._t3_bm(bucket)
        rx, ry, rz = (float(radius), float(radius), float(radius)) if isinstance(radius, (int, float)) else (float(radius[0]), float(radius[1]), float(radius[2]))
        m = self.xform @ Matrix.Translation(Vector(center)) @ self._rot_rad(rot) @ Matrix.Diagonal((rx, ry, rz, 1.0))
        res = bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=1.0, matrix=m)
        vset = set(res["verts"])
        self._tag_faces([f for f in bm.faces if all(v in vset for v in f.verts)], mat)

    def beam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        depth: float,
        mat: str = "urb_slate_titanium",
        bucket: str = "mech",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-4:
            return
        q = d.normalized().to_track_quat("Z", "Y")
        m = self.xform @ Matrix.Translation((v0 + v1) * 0.5) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((width, depth, length, 1.0))
        bm = self._t3_bm(bucket)
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        vset = set(res["verts"])
        self._tag_faces([f for f in bm.faces if all(v in vset for v in f.verts)], mat)

    def tube(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float,
        mat: str = "urb_gunmetal_mech",
        segs: int = 16,
        bucket: str = "smooth",
        r1: float | None = None,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-4:
            return
        q = d.normalized().to_track_quat("Z", "Y")
        m = self.xform @ Matrix.Translation((v0 + v1) * 0.5) @ q.to_matrix().to_4x4()
        bm = self._t3_bm(bucket)
        res = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=radius, radius2=(radius if r1 is None else r1),
            depth=length, matrix=m,
        )
        vset = set(res["verts"])
        self._tag_faces([f for f in bm.faces if all(v in vset for v in f.verts)], mat)

    def ring(
        self,
        center: tuple[float, float, float],
        r_out: float,
        r_in: float,
        height: float,
        mat: str = "urb_gunmetal_mech",
        segs: int = 24,
        bucket: str = "mech",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        if r_out <= r_in + 1e-4 or height <= 1e-5:
            return
        m = self.xform @ Matrix.Translation(Vector(center)) @ self._rot_rad(rot)
        bm = self._t3_bm(bucket)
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
            for quad in ((ob[i], ob[j], ot[j], ot[i]), (ib[j], ib[i], it[i], it[j]), (ot[i], ot[j], it[j], it[i]), (ib[i], ib[j], ob[j], ob[i])):
                try:
                    faces.append(bm.faces.new(quad))
                except ValueError:
                    pass
        self._tag_faces(faces, mat)

    def lathe(
        self,
        profile_rz: list[tuple[float, float]],
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        segs: int = 24,
        mat: str = "urb_gunmetal_mech",
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        closed: bool = True,
    ) -> None:
        if len(profile_rz) < 2:
            return
        m = self.xform @ Matrix.Translation(Vector(center)) @ self._rot_rad(rot)
        bm = self._t3_bm(bucket)
        rings = []
        for r, z in profile_rz:
            rr = max(0.001, float(r))
            rings.append([bm.verts.new(m @ Vector((math.cos(2.0 * math.pi * i / segs) * rr, math.sin(2.0 * math.pi * i / segs) * rr, z))) for i in range(segs)])
        faces = []
        n_rings = len(rings)
        for ri in range(n_rings if closed else n_rings - 1):
            r0, r1 = rings[ri], rings[(ri + 1) % n_rings]
            for i in range(segs):
                j = (i + 1) % segs
                try:
                    faces.append(bm.faces.new([r0[i], r0[j], r1[j], r1[i]]))
                except ValueError:
                    pass
        if not closed:
            for cap in (list(reversed(rings[0])), rings[-1]):
                try:
                    faces.append(bm.faces.new(cap))
                except ValueError:
                    pass
        self._tag_faces(faces, mat)

    def sweep_polyline(
        self,
        pts: list[Vector],
        radius: float,
        ring_segs: int = 12,
        mat: str = "urb_rubber_fender",
        bucket: str = "smooth",
        cap_ends: bool = True,
    ) -> None:
        if len(pts) < 2:
            return
        bm = self._t3_bm(bucket)
        tangents = []
        for i, p in enumerate(pts):
            t = (pts[1] - pts[0]) if i == 0 else ((pts[-1] - pts[-2]) if i == len(pts) - 1 else (pts[i + 1] - pts[i - 1]))
            tangents.append(t.normalized() if t.length > 1e-6 else Vector((0.0, 0.0, 1.0)))
        t0 = tangents[0]
        ref = Vector((0.0, 0.0, 1.0)) if abs(t0.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        u = t0.cross(ref).normalized()
        v = t0.cross(u).normalized()
        rings = []
        for idx, (p, t) in enumerate(zip(pts, tangents)):
            if idx > 0:
                axis = tangents[idx - 1].cross(t)
                if axis.length > 1e-6:
                    ang = math.acos(max(-1.0, min(1.0, tangents[idx - 1].dot(t))))
                    u = (Matrix.Rotation(ang, 3, axis.normalized()) @ u).normalized()
                    v = t.cross(u).normalized()
            rings.append([bm.verts.new(self.xform @ (p + (u * math.cos(2.0 * math.pi * s / ring_segs) + v * math.sin(2.0 * math.pi * s / ring_segs)) * radius)) for s in range(ring_segs)])
        faces = []
        for ri in range(len(rings) - 1):
            r0, r1 = rings[ri], rings[ri + 1]
            for s in range(ring_segs):
                sn = (s + 1) % ring_segs
                try:
                    faces.append(bm.faces.new([r0[s], r0[sn], r1[sn], r1[s]]))
                except ValueError:
                    pass
        if cap_ends:
            for cap in (list(reversed(rings[0])), rings[-1]):
                try:
                    faces.append(bm.faces.new(cap))
                except ValueError:
                    pass
        self._tag_faces(faces, mat)

    def contoured_cushion(
        self,
        center: tuple[float, float, float],
        width: float,
        depth: float,
        thick: float,
        bolster_h: float = 0.025,
        curve_y: float = 0.018,
        nx: int = 10,
        ny: int = 10,
        mat: str = "urb_awning_fabric",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        self.chamfer_box(center, (width, depth, thick), cut=min(width, depth, thick) * 0.22, mat=mat, bucket="smooth", rot=rot)

    def atlas_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        atlas: str = "ui",
        region: str = "nav_starchart",
        facing: str = "-Y",
        tilt_x: float = 0.0,
        yaw_z: float = 0.0,
        roll_y: float = 0.0,
    ) -> None:
        bm = self.bm("atlas")
        uv_layer = bm.loops.layers.uv.verify()
        if atlas == "ui":
            u0, v0, u1, v1 = mk.get_ui_tile_uv(region)
            mat_i = self._slot("urb_ui_screen")
        else:
            u0, v0, u1, v1 = mk.get_signage_uv(region)
            mat_i = self._slot("urb_signage_plate")
        hw, hh = width * 0.5, height * 0.5
        local_pts = [(-hw, 0.0, -hh), (hw, 0.0, -hh), (hw, 0.0, hh), (-hw, 0.0, hh)]
        base_yaw = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}.get(facing, 0.0)
        m = self.xform @ Matrix.Translation(Vector(center)) @ Euler((tilt_x, roll_y, base_yaw + yaw_z), "XYZ").to_matrix().to_4x4()
        vs = [bm.verts.new(m @ Vector(p)) for p in local_pts]
        try:
            f = bm.faces.new(vs)
            f.material_index = mat_i
            for loop, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                loop[uv_layer].uv = uv
        except ValueError:
            pass

    def bm(self, bucket: str) -> bmesh.types.BMesh:
        return self.buckets[bucket]

    def _slot(self, mat_slot: str) -> int:
        return URB_SLOT_IDX[mat_slot]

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

    def add_pipe(
        self,
        bucket: str,
        mat_slot: str,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float,
        segments: int = 8,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-4:
            return
        mid = 0.5 * (v0 + v1)
        quat = d.normalized().to_track_quat("Z", "X")
        bm = self.bm(bucket)
        mat_i = self._slot(mat_slot)
        m = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
        res = bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=False,
            segments=segments,
            radius1=radius,
            radius2=radius,
            depth=length,
            matrix=m,
        )
        verts = set(res["verts"])
        for f in bm.faces:
            if all(v in verts for v in f.verts):
                f.material_index = mat_i

    def add_atlas_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        *,
        atlas: str = "signage",
        region: str = "sector_07_transit",
        facing: str = "-Y",
    ) -> None:
        """Adds an exact UV-mapped quad bound to 2K `scifi_signage_atlas.png` or `ui_screens_atlas.png`."""
        bm = self.bm("atlas")
        uv_layer = bm.loops.layers.uv.verify()
        if atlas == "ui":
            u0, v0, u1, v1 = mk.get_ui_tile_uv(region)
            mat_i = self._slot("urb_ui_screen")
        else:
            u0, v0, u1, v1 = mk.get_signage_uv(region)
            mat_i = self._slot("urb_signage_plate")

        cx, cy, cz = center
        hw, hh = 0.5 * width, 0.5 * height
        if facing == "-Y":
            pts = [(cx - hw, cy, cz - hh), (cx + hw, cy, cz - hh), (cx + hw, cy, cz + hh), (cx - hw, cy, cz + hh)]
        elif facing == "+Y":
            pts = [(cx + hw, cy, cz - hh), (cx - hw, cy, cz - hh), (cx - hw, cy, cz + hh), (cx + hw, cy, cz + hh)]
        elif facing == "+X":
            pts = [(cx, cy - hw, cz - hh), (cx, cy + hw, cz - hh), (cx, cy + hw, cz + hh), (cx, cy - hw, cz + hh)]
        else:  # "-X"
            pts = [(cx, cy + hw, cz - hh), (cx, cy - hw, cz - hh), (cx, cy - hw, cz + hh), (cx, cy + hw, cz + hh)]

        vs = [bm.verts.new(Vector(p)) for p in pts]
        try:
            f = bm.faces.new(vs)
            f.material_index = mat_i
            uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv
        except ValueError:
            pass

    # Reusable architectural street-furniture helpers
    def add_streetlamp_dual(self, x: float, y: float, z: float, *, height: float = 6.6, arm_span: float = 2.1, rot_z: float = 0.0) -> None:
        """Sculpted twin-arm Arden boulevard streetlamp with warm 3200K LED luminaires."""
        r = math.radians(rot_z)
        ca, sa = math.cos(r), math.sin(r)

        def _p(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
            return (x + lx * ca - ly * sa, y + lx * sa + ly * ca, z + lz)

        self.add_prism("shell", "urb_slate_titanium", _p(0, 0, 0.45), 0.28, 0.20, 0.90, segments=8)
        self.add_prism("frame", "urb_champagne_gold", _p(0, 0, 0.96), 0.21, 0.19, 0.14, segments=8)
        self.add_prism("frame", "urb_slate_titanium", _p(0, 0, 0.90 + (height - 0.90) * 0.5), 0.14, 0.09, height - 0.90, segments=8)
        for sgn in (-1.0, 1.0):
            self.add_pipe("frame", "urb_slate_titanium", _p(0, 0, height - 0.35), _p(0, sgn * arm_span, height + 0.18), 0.055, segments=8)
            self.add_box("shell", "urb_slate_titanium", _p(0, sgn * arm_span, height + 0.20), (0.58, 1.15, 0.16), rot_deg=(0, 0, rot_z))
            self.add_box("raw", "urb_emi_warm_lamp", _p(0, sgn * arm_span, height + 0.10), (0.44, 0.92, 0.05), rot_deg=(0, 0, rot_z))

    def add_streetlamp_single(self, x: float, y: float, z: float, *, height: float = 5.6, arm_y: float = 1.65, rot_z: float = 0.0) -> None:
        """Sleek single-arm arched sidewalk streetlamp."""
        r = math.radians(rot_z)
        ca, sa = math.cos(r), math.sin(r)

        def _p(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
            return (x + lx * ca - ly * sa, y + lx * sa + ly * ca, z + lz)

        self.add_prism("shell", "urb_slate_titanium", _p(0, 0, 0.38), 0.24, 0.17, 0.76, segments=8)
        self.add_prism("frame", "urb_champagne_gold", _p(0, 0, 0.82), 0.18, 0.16, 0.12, segments=8)
        self.add_prism("frame", "urb_slate_titanium", _p(0, 0, 0.82 + (height - 0.82) * 0.5), 0.12, 0.08, height - 0.82, segments=8)
        self.add_pipe("frame", "urb_slate_titanium", _p(0, 0, height - 0.25), _p(0, arm_y, height + 0.22), 0.052, segments=8)
        self.add_box("shell", "urb_slate_titanium", _p(0, arm_y, height + 0.22), (0.48, 0.95, 0.14), rot_deg=(0, 0, rot_z))
        self.add_box("raw", "urb_emi_warm_lamp", _p(0, arm_y, height + 0.13), (0.36, 0.78, 0.05), rot_deg=(0, 0, rot_z))

    def add_bollard(self, x: float, y: float, z: float, *, cyan: bool = True) -> None:
        self.add_prism("frame", "urb_slate_titanium", (x, y, z + 0.44), 0.13, 0.11, 0.88, segments=8)
        self.add_prism("raw", "urb_emi_cyan" if cyan else "urb_emi_warm_lamp", (x, y, z + 0.78), 0.118, 0.118, 0.09, segments=8)
        self.add_prism("detail", "urb_champagne_gold", (x, y, z + 0.91), 0.11, 0.09, 0.08, segments=8)

    def add_curbed_planter(self, x: float, y: float, z: float, sx: float, sy: float, *, tree: bool = True) -> None:
        """Sleek architectural stone-walled civic planter box with low manicured emerald hedge
        and architectural accent bollard lighting (ZERO blocky low-poly cone trees!)."""
        self.add_box("shell", "urb_curb_stone", (x, y, z + 0.28), (sx, sy, 0.56))
        self.add_box("detail", "urb_champagne_gold", (x, y, z + 0.58), (sx + 0.08, sy + 0.08, 0.05))
        self.add_box("raw", "urb_terrazzo_dark", (x, y, z + 0.52), (sx - 0.34, sy - 0.34, 0.14))
        # Low sculpted manicured ornamental hedge beds (keeps storefronts & sightlines crisp!)
        self.add_box("shell", "urb_planter_foliage", (x, y, z + 0.72), (sx - 0.50, sy - 0.50, 0.36))
        if tree:
            # Subtle twin architectural ornamental shrub mounds + warm planter uplight strip
            off = min(0.65, sx * 0.24)
            self.add_box("shell", "urb_planter_foliage", (x - off, y, z + 0.96), (min(0.95, sx * 0.34), min(0.95, sy * 0.55), 0.32))
            self.add_box("shell", "urb_planter_foliage", (x + off, y, z + 0.92), (min(0.85, sx * 0.30), min(0.85, sy * 0.50), 0.26))
            self.add_box("raw", "urb_emi_warm_lamp", (x, y - sy * 0.50 - 0.02, z + 0.48), (sx * 0.75, 0.04, 0.05))

    def add_road_paint_strip(
        self,
        mat_slot: str,
        cx: float,
        cy: float,
        sx: float,
        sy: float,
        *,
        z_surface: float = 0.0,
        thickness: float = 0.004,
        rot_z: float = 0.0,
    ) -> None:
        """Adds a razor-thin road-flush painted stripe (top at Z = z_surface + 0.004 m,
        bottom embedded at z_surface -> ZERO floating plank drop-shadows!)."""
        self.add_box(
            "raw",
            mat_slot,
            (cx, cy, z_surface + 0.5 * thickness),
            (sx, sy, thickness),
            rot_deg=(0.0, 0.0, rot_z),
        )

    def add_storm_drain(self, x: float, y: float, z: float, *, rot_z: float = 0.0) -> None:
        self.add_box("frame", "urb_gunmetal_mech", (x, y, z + 0.015), (1.35, 0.62, 0.06), rot_deg=(0, 0, rot_z))
        self.add_box("raw", "urb_grate_steel", (x, y, z + 0.035), (1.16, 0.46, 0.03), rot_deg=(0, 0, rot_z))

    def _project_box_uvs_preserving_atlas(self, mesh: bpy.types.Mesh, scale: float = 0.25) -> None:
        uv_layer = mesh.uv_layers.active or mesh.uv_layers.new(name="UVMap")
        verts = mesh.vertices
        # Identify material slot indices that carry exact 2K atlas UVs
        atlas_mat_indices = set()
        for mi, m in enumerate(mesh.materials):
            if m is not None and ("SignagePlate" in m.name or "UIScreen" in m.name):
                atlas_mat_indices.add(mi)
        for poly in mesh.polygons:
            if poly.material_index in atlas_mat_indices:
                continue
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
            for slot in URB_SLOTS:
                mesh.materials.append(self.mats[slot])
            obj = bpy.data.objects.new(mesh.name, mesh)
            target_col.objects.link(obj)

            width, segs, angle = URB_BUCKETS[kind]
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
        self._project_box_uvs_preserving_atlas(obj.data, scale=0.22)
        obj.data.calc_loop_triangles()
        return obj


# ===========================================================================
# 1. `urb_boulevard_4lane_32m` — 32m × 32m Sci-Fi Grand Pedestrian Promenade & Mag-Transit Concourse
# ===========================================================================
def build_urb_boulevard_4lane_32m(mats: dict[str, bpy.types.Material], collection=None) -> bpy.types.Object:
    """Futuristic Sci-Fi Grand Pedestrian Promenade & Raised Mag-Transit Concourse (32m × 32m):
    Wide terraced pale granite & dark basalt architectural stone concourse, central recessed
    glowing maglev/hover-transit guideway channel framed by architectural titanium planters,
    low glass-and-brass guardrails, linear warm edge lighting, and recessed steel drainage grates.
    ZERO 2024 asphalt car lanes, ZERO painted dashes, ZERO zebra crosswalks!"""
    b = UrbanStreetBuilder("urb_boulevard_4lane_32m", mats)

    # Deep -14m concrete retaining sub-base (matching 48m superblock plinths on hillside terraces!)
    b.add_box("mega", "urb_retaining_concrete", (0.0, 0.0, -7.10), (32.0, 32.0, 13.8))

    # --- CENTRAL RECESSED GLOWING MAG-TRANSIT / HOVER GUIDEWAY CHANNEL (Y in [-3.4, +3.4]) ---
    # Sunken dark basalt guideway trough (deck top Z = -0.18m)
    b.add_box("shell", "urb_terrazzo_dark", (0.0, 0.0, -0.34), (32.0, 6.8, 0.32))
    # Central brushed slate-titanium mag-induction divider spine w/ warm amber-gold energy channel
    b.add_box("shell", "urb_slate_titanium", (0.0, 0.0, 0.02), (32.0, 0.86, 0.42))
    b.add_box("frame", "urb_champagne_gold", (0.0, 0.0, 0.24), (32.0, 0.38, 0.05))
    b.add_box("raw", "urb_emi_amber", (0.0, 0.0, 0.27), (31.8, 0.14, 0.04))
    # Twin recessed steel-grate mag-levitation induction rail beds + glowing cyan guide strips!
    for sgn in (-1.0, 1.0):
        ty = sgn * 1.88
        b.add_box("raw", "urb_grate_steel", (0.0, ty, -0.155), (31.8, 1.50, 0.04))
        for roff in (-0.68, +0.68):
            b.add_box("frame", "urb_slate_titanium", (0.0, ty + roff, -0.11), (32.0, 0.18, 0.12))
            b.add_box("raw", "urb_emi_cyan", (0.0, ty + roff, -0.04), (31.8, 0.08, 0.04))
        # Rhythmic transverse mag-induction coil ribs every 4m
        for rx in (-14.0, -10.0, -6.0, -2.0, +2.0, +6.0, +10.0, +14.0):
            b.add_box("detail", "urb_gunmetal_mech", (rx, ty, -0.14), (0.34, 1.80, 0.06))
        # Flush steel utility storm-grate strips running down outer channel gutter
        b.add_box("raw", "urb_grate_steel", (0.0, sgn * 3.05, -0.155), (31.8, 0.46, 0.04))

    # --- WIDE TERRACED ARCHITECTURAL STONE PEDESTRIAN CONCOURSES (Y in [±3.4, ±16.0], Z = +0.22m!) ---
    for sgn in (-1.0, 1.0):
        # Pale architectural granite promenade slab (12.6m wide per flank!)
        b.add_box("shell", "urb_sidewalk_granite", (0.0, sgn * 9.70, 0.02), (32.0, 12.60, 0.40))
        # Beveled pale-limestone inner channel retaining curb + outer perimeter edge curb
        b.add_box("shell", "urb_curb_stone", (0.0, sgn * 3.56, 0.08), (32.0, 0.42, 0.36))
        b.add_box("shell", "urb_curb_stone", (0.0, sgn * 15.72, 0.08), (32.0, 0.56, 0.34))
        # Warm linear architectural LED cove lighting tucked under inner channel lip!
        b.add_box("raw", "urb_emi_warm_lamp", (0.0, sgn * 3.36, 0.06), (31.8, 0.08, 0.08))

        # Geometric dark honed basalt promenade walkway inlays + recessed champagne-gold brass bands!
        b.add_road_paint_strip("urb_terrazzo_dark", 0.0, sgn * 9.40, 31.8, 3.80, z_surface=0.22, thickness=0.005)
        b.add_road_paint_strip("urb_champagne_gold", 0.0, sgn * 7.42, 31.8, 0.14, z_surface=0.224, thickness=0.004)
        b.add_road_paint_strip("urb_champagne_gold", 0.0, sgn * 11.38, 31.8, 0.14, z_surface=0.224, thickness=0.004)
        for tx in (-12.0, -4.0, +4.0, +12.0):
            b.add_road_paint_strip("urb_terrazzo_dark", tx, sgn * 9.70, 0.85, 11.4, z_surface=0.221, thickness=0.004)
            b.add_road_paint_strip("urb_champagne_gold", tx, sgn * 9.70, 0.10, 11.4, z_surface=0.225, thickness=0.004)

        # Low Glass-and-Champagne-Gold Safety Guardrails framing the sunken Mag-Transit Channel!
        # Left clean 4.6m open architectural pedestrian crossing gap at center X in [-2.3, +2.3]
        for gx0, gx1 in ((-15.6, -2.5), (+2.5, +15.6)):
            gcx = 0.5 * (gx0 + gx1)
            gw = gx1 - gx0
            b.add_box("frame", "urb_slate_titanium", (gcx, sgn * 3.68, 0.30), (gw, 0.20, 0.18))
            b.add_box("frame", "urb_obsidian_cavity", (gcx, sgn * 3.68, 0.76), (gw - 0.16, 0.06, 0.78))
            b.add_pipe("frame", "urb_champagne_gold", (gx0, sgn * 3.68, 1.18), (gx1, sgn * 3.68, 1.18), 0.042, segments=8)
            for px in (gx0 + 0.3, gcx - gw * 0.25, gcx + gw * 0.25, gx1 - 0.3):
                b.add_box("frame", "urb_slate_titanium", (px, sgn * 3.68, 0.72), (0.10, 0.12, 0.94))

        # Sculpted Architectural Titanium & Limestone Planter Islands + Warm Cedar Promenade Benches!
        for px in (-9.6, +9.6):
            b.add_curbed_planter(px, sgn * 5.25, 0.22, 4.4, 1.95, tree=True)
            # Fluted cedar & limestone promenade bench tucked right beside each planter
            b.add_box("shell", "urb_curb_stone", (px, sgn * 6.55, 0.44), (3.4, 0.68, 0.44))
            b.add_box("shell", "urb_concourse_wood", (px, sgn * 6.55, 0.69), (3.55, 0.76, 0.10))
            b.add_box("raw", "urb_emi_warm_lamp", (px, sgn * 6.92, 0.32), (3.0, 0.04, 0.05))

        # Recessed Steel Utility Drainage Grates & Sleek Sci-Fi Promenade Bollards
        for gx in (-11.0, 0.0, +11.0):
            b.add_storm_drain(gx, sgn * 13.6, 0.20)
        for bx in (-14.0, -2.5, +2.5, +14.0):
            b.add_bollard(bx, sgn * 4.45, 0.22, cyan=(sgn > 0))
            b.add_bollard(bx, sgn * 13.2, 0.22, cyan=False)

    # Flush Architectural Steel-Terrazzo Pedestrian Transfer Deck spanning smoothly across channel at X=0!
    b.add_box("shell", "urb_slate_titanium", (0.0, 0.0, 0.10), (4.4, 7.1, 0.24))
    b.add_box("raw", "urb_terrazzo_dark", (0.0, 0.0, 0.225), (3.9, 6.8, 0.02))
    b.add_box("raw", "urb_emi_cyan", (-2.15, 0.0, 0.23), (0.10, 6.6, 0.03))
    b.add_box("raw", "urb_emi_cyan", (+2.15, 0.0, 0.23), (0.10, 6.6, 0.03))

    # Sculpted Twin-Arm Arched Futuristic Promenade Luminaires along the central spine & outer terrace
    b.add_streetlamp_dual(-8.5, 0.0, 0.24, height=6.8, arm_span=2.35)
    b.add_streetlamp_dual(+8.5, 0.0, 0.24, height=6.8, arm_span=2.35)
    b.add_streetlamp_single(0.0, -12.6, 0.22, height=6.0, arm_y=+1.75, rot_z=0.0)
    b.add_streetlamp_single(0.0, +12.6, 0.22, height=6.0, arm_y=+1.75, rot_z=180.0)

    # Wave 6F Tier-3 Working-Class + Civic Boulevard Infrastructure (Hero >= 35k tris, walkway & transfer deck 100% clear)
    a = t3.Tier3Adapter(b, palette=_URB_T3_PALETTE)
    for sgn in (-1.0, 1.0):
        # 1. Flush bolted storm-drain trench frames along outer curb gutters & guideway channel
        for dx in (-11.0, 0.0, 11.0):
            t3.add_grated_trench_frame(
                a, center=(dx, sgn * 14.35, 0.215), length=3.20, width=0.44, depth=0.08, bar_pitch=0.14,
                frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
            )
        # 2. Bullnose cedar-slat bench decks over promenade benches
        for px in (-9.6, 9.6):
            t3.add_bullnose_slat_bench_deck(
                a, center=(px, sgn * 6.55, 0.72), length=3.40, depth=0.70, thick=0.075, slat_count=5,
                slat_mat="wood", rail_mat="gunmetal", bolt_mat="chrome", spacer_mat="dark",
            )
            # Utility inspection hatches flush behind planters (working-class street infrastructure)
            t3.add_recessed_hex_bolt_plate(
                a, center=(px, sgn * 14.95, 0.225), width=0.72, height=0.56, thick=0.018,
                cols=3, rows=2, bolt_r=0.016, plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
        # 3. Machined guardrail stanchion anchor flanges flanking the open pedestrian transfer crossing
        for gx in (-15.3, -9.0, -2.8, 2.8, 9.0, 15.3):
            t3.add_machined_anchor_flange(
                a, center=(gx, sgn * 3.68, 0.22), outer_r=0.15, inner_r=0.07, height=0.055,
                bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
        # 4. Concrete curb coping drip trims along inner transit trough edge
        for gx in (-9.0, 9.0):
            t3.add_architectural_coping_drip_trim(
                a, center=(gx, sgn * 3.56, 0.26), length=12.6, width=0.38, height=0.07, joints=4,
                coping_mat="concrete", trim_mat="frame", drip_mat="dark", cleat_mat="chrome",
            )
        # 5. Streetlamp & transit control NEMA junction boxes + Fresnel crossing warning beacons
        t3.add_cable_gland_junction_box(
            a, center=(0.0, sgn * 12.88, 1.35), width=0.32, height=0.26, depth=0.11, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, 0.0 if sgn > 0 else math.pi), box_mat="gunmetal", lid_mat="frame", led_mat="emi_amber",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(-2.5, sgn * 4.45, 1.18), radius=0.085, height=0.16,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(+2.5, sgn * 4.45, 1.18), radius=0.085, height=0.16,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_cyan",
        )
    # 6. Central spine mag-induction utility junction boxes & bolted inspection covers
    for sx in (-12.5, -5.0, 5.0, 12.5):
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx, 0.0, 0.26), width=0.64, height=0.46, thick=0.022,
            cols=3, rows=2, bolt_r=0.015, plate_mat="frame", bolt_mat="chrome", recess_mat="dark",
        )

    return b.finish(collection=collection)


# ===========================================================================
# 2. `urb_intersection_plaza_32m` — 32m × 32m Architectural Civic Concourse Junction & Octagonal Plaza
# ===========================================================================
def build_urb_intersection_plaza_32m(mats: dict[str, bpy.types.Material], collection=None) -> bpy.types.Object:
    """Architectural Civic Concourse Junction & Octagonal Plaza Square (32m × 32m):
    Sculpted geometric limestone/granite/dark-basalt mosaic plaza with central sunken
    architectural water-monument & holo transit kiosk island, 4 sweeping curved titanium
    canopy ribs with glowing oculus, and recessed LED mag-transit guide channels.
    ZERO 4-way car intersection markings, ZERO traffic lights, ZERO zebra crosswalks!"""
    b = UrbanStreetBuilder("urb_intersection_plaza_32m", mats)

    # Deep -14m concrete foundation skirt
    b.add_box("mega", "urb_retaining_concrete", (0.0, 0.0, -7.10), (32.0, 32.0, 13.8))
    # Continuous pale granite architectural plaza deck (Z = +0.22m)
    b.add_box("shell", "urb_sidewalk_granite", (0.0, 0.0, 0.02), (32.0, 32.0, 0.40))

    # Sculpted Geometric Concentric Octagonal Dark Basalt, Limestone & Champagne-Gold Mosaic Floor!
    b.add_prism("raw", "urb_terrazzo_dark", (0.0, 0.0, 0.224), 14.2, 14.2, 0.012, segments=8, rot_deg=(0, 0, 22.5))
    b.add_prism("raw", "urb_curb_stone", (0.0, 0.0, 0.228), 11.4, 11.4, 0.012, segments=8, rot_deg=(0, 0, 22.5))
    b.add_prism("raw", "urb_terrazzo_dark", (0.0, 0.0, 0.232), 8.2, 8.2, 0.012, segments=8, rot_deg=(0, 0, 22.5))
    # Radial champagne-gold brass plaza compass inlays
    for ang in (0.0, 45.0, 90.0, 135.0):
        b.add_road_paint_strip("urb_champagne_gold", 0.0, 0.0, 29.5, 0.16, z_surface=0.234, thickness=0.005, rot_z=ang)

    # Recessed LED Mag-Transit Guideway Stub Channels meeting incoming promenades cleanly on all 4 sides!
    for rot_z in (0.0, 90.0):
        r = math.radians(rot_z)
        ca, sa = math.cos(r), math.sin(r)
        for end_sgn in (-1.0, 1.0):
            ex, ey = end_sgn * 11.8 * ca, end_sgn * 11.8 * sa
            b.add_box("shell", "urb_terrazzo_dark", (ex, ey, 0.14), (8.4, 5.6, 0.18), rot_deg=(0, 0, rot_z))
            b.add_box("raw", "urb_grate_steel", (ex, ey, 0.232), (8.0, 1.2, 0.02), rot_deg=(0, 0, rot_z))
            for lane_s in (-1.9, +1.9):
                lx = ex - lane_s * sa
                ly = ey + lane_s * ca
                b.add_box("raw", "urb_emi_cyan", (lx, ly, 0.235), (8.2, 0.12, 0.03), rot_deg=(0, 0, rot_z))

    # --- CENTRAL OCTAGONAL SUNKEN ARCHITECTURAL MONUMENT / FOUNTAIN & TRANSIT KIOSK ISLAND ---
    # Stepped limestone curb ring + luminous cyan reflection water moat + central dark terrazzo plinth
    b.add_prism("shell", "urb_curb_stone", (0.0, 0.0, 0.42), 5.35, 5.15, 0.44, segments=8, rot_deg=(0, 0, 22.5))
    b.add_prism("frame", "urb_champagne_gold", (0.0, 0.0, 0.66), 5.20, 5.20, 0.06, segments=8, rot_deg=(0, 0, 22.5))
    b.add_prism("raw", "urb_emi_cyan", (0.0, 0.0, 0.48), 4.45, 4.45, 0.16, segments=8, rot_deg=(0, 0, 22.5))
    b.add_prism("shell", "urb_terrazzo_dark", (0.0, 0.0, 0.62), 3.15, 2.95, 0.48, segments=8, rot_deg=(0, 0, 22.5))
    b.add_prism("shell", "urb_limestone_trim", (0.0, 0.0, 0.96), 2.35, 2.10, 0.28, segments=8, rot_deg=(0, 0, 22.5))

    # Central Sculpted 4-Sided Sci-Fi Transit Holo-Kiosk Totem (`ui_screens_atlas`)
    b.add_box("shell", "urb_slate_titanium", (0.0, 0.0, 2.45), (1.75, 1.75, 2.85))
    b.add_box("frame", "urb_champagne_gold", (0.0, 0.0, 3.95), (1.92, 1.92, 0.16))
    b.add_box("raw", "urb_emi_warm_lamp", (0.0, 0.0, 4.10), (1.45, 1.45, 0.14))
    b.add_atlas_quad((0.0, -0.90, 2.55), 1.38, 1.88, atlas="ui", region="nav_starchart", facing="-Y")
    b.add_atlas_quad((0.0, +0.90, 2.55), 1.38, 1.88, atlas="ui", region="flight_departures", facing="+Y")
    b.add_atlas_quad((-0.90, 0.0, 2.55), 1.38, 1.88, atlas="ui", region="weather_atmo", facing="-X")
    b.add_atlas_quad((+0.90, 0.0, 2.55), 1.38, 1.88, atlas="ui", region="subspace_comms", facing="+X")

    # 4 Sweeping Curved Brushed Slate-Titanium Architectural Canopy Ribs + Glowing Glass Oculus!
    for ang_deg in (45.0, 135.0, 225.0, 315.0):
        ar = math.radians(ang_deg)
        ca, sa = math.cos(ar), math.sin(ar)
        rib_pts = [
            (5.15 * ca, 5.15 * sa, 0.45),
            (5.45 * ca, 5.45 * sa, 2.60),
            (4.65 * ca, 4.65 * sa, 4.75),
            (2.85 * ca, 2.85 * sa, 6.25),
        ]
        for p0, p1 in zip(rib_pts[:-1], rib_pts[1:]):
            b.add_pipe("frame", "urb_slate_titanium", p0, p1, 0.24, segments=8)
            b.add_pipe("raw", "urb_emi_warm_lamp", (p0[0] * 0.93, p0[1] * 0.93, p0[2]), (p1[0] * 0.93, p1[1] * 0.93, p1[2]), 0.06, segments=6)
        b.add_prism("shell", "urb_limestone_trim", (5.15 * ca, 5.15 * sa, 0.72), 0.62, 0.48, 0.95, segments=8)

    # Overhead Canopy Ring Beam (Champagne Gold + Slate Titanium + Opaque Anodized Louvered Oculus Disc!)
    for k in range(12):
        a0 = math.radians(k * 30.0)
        a1 = math.radians((k + 1) * 30.0)
        b.add_pipe("frame", "urb_slate_titanium", (3.2 * math.cos(a0), 3.2 * math.sin(a0), 6.25), (3.2 * math.cos(a1), 3.2 * math.sin(a1), 6.25), 0.20, segments=8)
        b.add_pipe("frame", "urb_champagne_gold", (2.6 * math.cos(a0), 2.6 * math.sin(a0), 6.45), (2.6 * math.cos(a1), 2.6 * math.sin(a1), 6.45), 0.11, segments=8)
        b.add_pipe("raw", "urb_emi_warm_lamp", (2.9 * math.cos(a0), 2.9 * math.sin(a0), 6.08), (2.9 * math.cos(a1), 2.9 * math.sin(a1), 6.08), 0.06, segments=6)
    b.add_prism("shell", "urb_obsidian_cavity", (0.0, 0.0, 6.42), 3.10, 2.75, 0.12, segments=12)

    # 4 Spacious Open Pedestrian Corner Terraces w/ Planters, Benches & Sculptural Vertical Light Pylons!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            # Manicured architectural planter box + fluted cedar bench
            b.add_curbed_planter(sx * 12.2, sy * 12.2, 0.22, 4.2, 4.2, tree=True)
            b.add_box("shell", "urb_curb_stone", (sx * 12.2, sy * 9.2, 0.44), (3.2, 0.72, 0.44))
            b.add_box("shell", "urb_concourse_wood", (sx * 12.2, sy * 9.2, 0.70), (3.35, 0.80, 0.10))
            # Sleek vertical sculptural plaza light column (ZERO traffic signal arms!)
            lx, ly = sx * 8.6, sy * 8.6
            b.add_prism("shell", "urb_slate_titanium", (lx, ly, 0.65), 0.34, 0.24, 0.90, segments=8)
            b.add_prism("frame", "urb_champagne_gold", (lx, ly, 1.18), 0.26, 0.24, 0.16, segments=8)
            b.add_prism("frame", "urb_slate_titanium", (lx, ly, 3.65), 0.17, 0.12, 4.8, segments=8)
            b.add_prism("raw", "urb_emi_warm_lamp", (lx, ly, 5.85), 0.20, 0.16, 0.95, segments=8)
            b.add_prism("shell", "urb_champagne_gold", (lx, ly, 6.45), 0.32, 0.12, 0.28, segments=8)
            # Corner bollards & recessed storm drains
            b.add_bollard(sx * 6.8, sy * 6.8, 0.22, cyan=True)
            b.add_storm_drain(sx * 13.8, sy * 5.6, 0.20)
            b.add_storm_drain(sx * 5.6, sy * 13.8, 0.20, rot_z=90.0)

    # Wave 6F Tier-3 Civic Junction & Working Utility Infrastructure (Hero >= 35k tris, 4-way plaza lanes 100% open)
    a = t3.Tier3Adapter(b, palette=_URB_T3_PALETTE)
    # 1. Central kiosk recessed MFD bezels + transit access keypad
    for ang_deg, tile_id in ((0.0, "nav_starchart"), (180.0, "flight_departures"), (90.0, "subspace_comms"), (-90.0, "weather_atmo")):
        ar = math.radians(ang_deg)
        t3.add_recessed_mfd_bezel_screen(
            a, center=(0.88 * math.sin(ar), -0.88 * math.cos(ar), 2.55), width=1.18, height=1.42, depth=0.075,
            tile=tile_id, hood_depth=0.045, rot=(0.0, 0.0, ar),
            bezel_mat="brass", recess_mat="dark", key_mat="ceramic", led_mat="emi_cyan",
        )
    # 2. Canopy rib structural gusset brackets + machined pylon anchor flanges
    for ang_deg in (45.0, 135.0, 225.0, 315.0):
        ar = math.radians(ang_deg)
        ca, sa = math.cos(ar), math.sin(ar)
        t3.add_machined_anchor_flange(
            a, center=(5.15 * ca, 5.15 * sa, 0.24), outer_r=0.58, inner_r=0.34, height=0.14,
            bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_gusset_bracket_rib(
            a, center=(4.85 * ca, 4.85 * sa, 1.35), length=0.65, height=0.58, thick=0.05, flange_w=0.14,
            lightening_holes=2, rot=(0.0, 0.0, ar + math.pi), mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
    # 3. Four corner bullnose cedar bench decks, flush storm-drain trench grates, light-column flanges & utility hatches
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            t3.add_bullnose_slat_bench_deck(
                a, center=(sx * 12.2, sy * 9.2, 0.72), length=3.20, depth=0.72, thick=0.075, slat_count=5,
                slat_mat="wood", rail_mat="gunmetal", bolt_mat="chrome", spacer_mat="dark",
            )
            t3.add_machined_anchor_flange(
                a, center=(sx * 8.6, sy * 8.6, 0.22), outer_r=0.36, inner_r=0.22, height=0.09,
                bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
            t3.add_grated_trench_frame(
                a, center=(sx * 13.8, sy * 5.6, 0.215), length=2.80, width=0.44, depth=0.08, bar_pitch=0.14,
                frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
            )
            t3.add_recessed_hex_bolt_plate(
                a, center=(sx * 5.6, sy * 13.8, 0.225), width=0.74, height=0.58, thick=0.018,
                cols=3, rows=2, bolt_r=0.016, plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
            t3.add_cable_gland_junction_box(
                a, center=(sx * 8.6, sy * 8.28, 1.55), width=0.28, height=0.24, depth=0.10, glands_bottom=3, glands_side=1,
                rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi), box_mat="gunmetal", lid_mat="frame", led_mat="emi_cyan",
            )

    return b.finish(collection=collection)


# ===========================================================================
# 3. `urb_side_street_24m` — 24m × 12m Intimate Sci-Fi Pedestrian Arcade & Service Lane
# ===========================================================================
def build_urb_side_street_24m(mats: dict[str, bpy.types.Material], collection=None) -> bpy.types.Object:
    """Intimate Sci-Fi Pedestrian Arcade & Service Lane (24m × 12m):
    Flagged architectural concrete & stone walkway with central recessed cable-trench steel
    grates, sleek futuristic bollards, and warm linear curb lighting. ZERO car lanes or paint!"""
    b = UrbanStreetBuilder("urb_side_street_24m", mats)
    b.add_box("mega", "urb_retaining_concrete", (0.0, 0.0, -6.10), (24.0, 12.0, 11.8))
    # Continuous flagged architectural stone walkway (Z = +0.20m)
    b.add_box("shell", "urb_sidewalk_granite", (0.0, 0.0, 0.02), (24.0, 12.0, 0.36))
    # Dark honed basalt central corridor inlay & transverse stone flag joints
    b.add_road_paint_strip("urb_terrazzo_dark", 0.0, 0.0, 23.8, 5.6, z_surface=0.20, thickness=0.005)
    for tx in (-9.0, -3.0, +3.0, +9.0):
        b.add_road_paint_strip("urb_curb_stone", tx, 0.0, 0.45, 11.4, z_surface=0.204, thickness=0.004)
    # Central recessed steel utility & cable-trench drainage grating (1.15m wide)
    b.add_box("frame", "urb_gunmetal_mech", (0.0, 0.0, 0.14), (24.0, 1.38, 0.14))
    b.add_box("raw", "urb_grate_steel", (0.0, 0.0, 0.21), (23.8, 1.08, 0.03))
    for sgn in (-1.0, 1.0):
        # Chamfered limestone outer curb + warm linear curb LED edge lighting!
        b.add_box("shell", "urb_curb_stone", (0.0, sgn * 5.72, 0.14), (24.0, 0.56, 0.26))
        b.add_box("raw", "urb_emi_warm_lamp", (0.0, sgn * 3.12, 0.208), (23.6, 0.09, 0.03))
        b.add_box("raw", "urb_champagne_gold", (0.0, sgn * 2.92, 0.206), (23.6, 0.12, 0.02))
        for bx in (-9.5, -3.2, +3.2, +9.5):
            b.add_bollard(bx, sgn * 3.85, 0.20, cyan=(sgn > 0))

    # Staggered single-arm architectural promenade lamps + planter box + sci-fi wayfinding terminal
    b.add_streetlamp_single(-5.5, -4.35, 0.20, height=5.5, arm_y=+1.65, rot_z=0.0)
    b.add_streetlamp_single(+5.5, +4.35, 0.20, height=5.5, arm_y=+1.65, rot_z=180.0)
    b.add_curbed_planter(-6.2, +4.45, 0.20, 3.2, 1.45, tree=False)
    b.add_box("shell", "urb_slate_titanium", (+1.8, -4.55, 1.18), (0.96, 0.46, 1.96))
    b.add_atlas_quad((+1.8, -4.30, 1.38), 0.74, 0.96, atlas="ui", region="nav_starchart", facing="+Y")
    b.add_box("raw", "urb_emi_cyan", (+1.8, -4.55, 2.20), (0.98, 0.48, 0.06))

    # Wave 4B Tier-3 AAA Urban Streetscape Sub-Assemblies (Hero >= 35k tris, strictly within [-12..12, -6..6, -12..5.99])
    a = t3.Tier3Adapter(b, palette=_URB_T3_PALETTE)
    # 1. Six sequential 3D open-bar load-bearing steel cable-trench drainage grates spanning the central channel
    for gx in (-9.6, -5.8, -2.0, 2.0, 5.8, 9.6):
        t3.add_grated_trench_frame(
            a, center=(gx, 0.0, 0.20), length=3.40, width=1.18, depth=0.095, bar_pitch=0.14,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
    # 2. Machined bollard anchor flanges & Fresnel optical light crowns on all 8 sidewalk bollards
    for sgn in (-1.0, 1.0):
        for bx in (-9.5, -3.2, 3.2, 9.5):
            t3.add_machined_anchor_flange(
                a, center=(bx, sgn * 3.85, 0.20), outer_r=0.20, inner_r=0.11, height=0.065,
                bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
            t3.add_fresnel_strobe_beacon(
                a, center=(bx, sgn * 3.85, 1.00), radius=0.095, height=0.22, guard_posts=4,
                base_mat="frame", cage_mat="dark", reflector_mat="chrome",
                emitter_mat="emi_cyan" if sgn > 0 else "emi_warm",
            )
    # 3. Streetlamp base anchor flanges, arm structural gussets, LED heatsinks & pole junction boxes
    for lx, ly, rot_y in ((-5.5, -4.35, 0.0), (5.5, 4.35, math.pi)):
        t3.add_machined_anchor_flange(
            a, center=(lx, ly, 0.20), outer_r=0.34, inner_r=0.20, height=0.09,
            bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_cable_gland_junction_box(
            a, center=(lx, ly + (0.24 if ly < 0 else -0.24), 1.45), width=0.26, height=0.24, depth=0.09,
            glands_bottom=3, glands_side=1, rot=(0.0, 0.0, rot_y),
            box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
        )
        t3.add_gusset_bracket_rib(
            a, center=(lx, ly + (0.14 if ly < 0 else -0.14), 5.20), length=0.46, height=0.34, thick=0.036,
            flange_w=0.09, lightening_holes=2, rot=(0.0, 0.0, math.pi * 0.5 if ly < 0 else -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_cooling_fin_heatsink_block(
            a, center=(lx, ly + (1.65 if ly < 0 else -1.65), 5.84), width=0.44, depth=0.14, height=0.12,
            fin_count=10, rot=(math.pi * 0.5, 0.0, rot_y),
            fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
    # 4. Wayfinding holo-kiosk Tier-3 upgrade: recessed MFD bezel, keypad, breaker panel & base flange
    t3.add_machined_anchor_flange(
        a, center=(1.8, -4.55, 0.20), outer_r=0.52, inner_r=0.34, height=0.075,
        bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_recessed_mfd_bezel_screen(
        a, center=(1.8, -4.82, 1.44), width=0.72, height=0.56, depth=0.085,
        tile="flight_departures", hood_depth=0.055, bezel_mat="frame", recess_mat="dark", key_mat="ceramic", led_mat="emi_cyan",
    )
    t3.add_keypad_access_terminal(
        a, center=(1.8, -4.82, 0.96), width=0.22, height=0.30, depth=0.055,
        housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_green",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(2.32, -4.55, 1.12), width=0.32, height=0.24, depth=0.048, cols=4, rows=2,
        rot=(0.0, 0.0, math.pi * 0.5), panel_mat="ceramic", frame_mat="gunmetal",
        lever_mat="chrome", guard_mat="accent_red", led_mat="emi_cyan",
    )
    # 5. Recessed curb utility inspection hex-bolt plates, flush tie-down hoist recesses & curb coping drip trim
    for sx in (-1.0, 1.0):
        t3.add_architectural_coping_drip_trim(
            a, center=(0.0, sx * 5.66, 0.28), length=23.4, width=0.48, height=0.10, joints=5,
            coping_mat="concrete", trim_mat="gunmetal", drip_mat="dark", cleat_mat="chrome",
        )
        for ix in (-7.2, 7.2):
            t3.add_recessed_hex_bolt_plate(
                a, center=(ix, sx * 4.55, 0.205), width=0.58, height=0.42, thick=0.020, cols=3, rows=2,
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
            t3.add_tie_down_d_ring_recess(
                a, center=(ix * 0.55, sx * 1.95, 0.215), size=0.24, depth=0.042, ring_r=0.066,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )

    return b.finish(collection=collection)


# ===========================================================================
# 4. `urb_back_alley_16m` — 16m × 6m Gritty Concrete Sci-Fi Service Alley
# ===========================================================================
def build_urb_back_alley_16m(mats: dict[str, bpy.types.Material], collection=None) -> bpy.types.Object:
    b = UrbanStreetBuilder("urb_back_alley_16m", mats)
    b.add_box("mega", "urb_retaining_concrete", (0.0, 0.0, -4.15), (16.0, 6.0, 7.9))
    # Weathered dark concrete/basalt service alley slabs flanking central sunken drainage trench!
    b.add_box("shell", "urb_terrazzo_dark", (0.0, -1.68, -0.09), (16.0, 2.64, 0.20))
    b.add_box("shell", "urb_terrazzo_dark", (0.0, +1.68, -0.09), (16.0, 2.64, 0.20))
    # Central recessed steel-grate drainage channel (0.72m wide)
    b.add_box("frame", "urb_gunmetal_mech", (0.0, 0.0, -0.14), (16.0, 0.74, 0.14))
    b.add_box("raw", "urb_grate_steel", (0.0, 0.0, -0.02), (15.8, 0.58, 0.04))
    for gx in (-6.0, -2.0, +2.0, +6.0):
        b.add_box("detail", "urb_gunmetal_mech", (gx, 0.0, 0.01), (0.12, 0.72, 0.03))

    # Flanking concrete alley guard curbs & low utility plinth walls (Y = +-2.72m)
    for sgn in (-1.0, 1.0):
        b.add_box("shell", "urb_retaining_concrete", (0.0, sgn * 2.74, 0.14), (16.0, 0.52, 0.36))
        # Structural steel alley pilasters & multi-pipe wall conduit racks!
        for px in (-6.8, -1.8, +3.2, +7.2):
            b.add_box("frame", "urb_gunmetal_mech", (px, sgn * 2.84, 2.45), (0.28, 0.32, 4.9))
        # 3 stacked horizontal service conduits along both walls
        for pz, prad in ((1.65, 0.085), (2.10, 0.068), (2.55, 0.055)):
            b.add_pipe("smooth", "urb_gunmetal_mech", (-7.9, sgn * 2.68, pz), (+7.9, sgn * 2.68, pz), prad, segments=8)
            for fx in (-6.8, -1.8, +3.2, +7.2):
                b.add_box("detail", "urb_champagne_gold", (fx, sgn * 2.68, pz), (0.14, 0.22, 0.22))

    # North wall (+Y): HV Electrical Transformer Substation w/ cooling fins & high-voltage signage!
    b.add_box("shell", "urb_slate_titanium", (-4.2, +2.38, 1.15), (2.6, 0.88, 1.95))
    for fi in range(9):
        b.add_box("detail", "urb_gunmetal_mech", (-5.2 + fi * 0.25, +1.90, 1.18), (0.06, 0.14, 1.45))
    b.add_atlas_quad((-4.2, +1.86, 1.65), 1.45, 0.52, atlas="signage", region="danger_high_voltage", facing="-Y")
    b.add_pipe("smooth", "urb_rubber_fender", (-3.2, +2.35, 2.12), (-3.2, +2.68, 3.85), 0.06, segments=8)
    b.add_pipe("smooth", "urb_rubber_fender", (-4.8, +2.35, 2.12), (-4.8, +2.68, 3.85), 0.06, segments=8)

    # North wall (+Y): Recessed Armored Roll-Up Service Loading Shutter (partially open!)
    b.add_box("frame", "urb_gunmetal_mech", (+3.8, +2.62, 1.85), (4.2, 0.58, 3.45))
    b.add_box("raw", "urb_shop_interior_glow", (+3.8, +2.82, 0.95), (3.4, 0.10, 1.65))
    for si in range(6):
        b.add_box("shell", "urb_slate_titanium", (+3.8, +2.50, 2.02 + si * 0.22), (3.55, 0.14, 0.18))
    b.add_box("raw", "urb_emi_amber", (+3.8, +2.30, 3.45), (3.6, 0.12, 0.10))

    # South wall (-Y): Dual Civic Recycling Compactor Bins + Service Cargo Crates
    for bx in (-4.8, -3.1):
        b.add_box("shell", "urb_slate_titanium", (bx, -2.26, 0.72), (1.35, 0.88, 1.15))
        b.add_box("frame", "urb_gunmetal_mech", (bx, -2.24, 1.32), (1.38, 0.92, 0.14), rot_deg=(12.0, 0.0, 0.0))
        b.add_box("raw", "urb_emi_cyan" if bx < -4.0 else "urb_emi_amber", (bx, -1.80, 1.05), (0.65, 0.04, 0.08))
    # Stacked delivery crates + wall-mounted HVAC exhaust louver
    b.add_box("shell", "urb_retaining_concrete", (+4.6, -2.28, 0.56), (1.45, 0.92, 0.88))
    b.add_box("shell", "urb_slate_titanium", (+4.4, -2.30, 1.32), (0.95, 0.78, 0.65))
    b.add_box("frame", "urb_gunmetal_mech", (+1.2, -2.56, 2.85), (2.2, 0.56, 1.25))
    for li in range(5):
        b.add_box("detail", "urb_slate_titanium", (+1.2, -2.28, 2.40 + li * 0.22), (1.95, 0.12, 0.08), rot_deg=(-22.0, 0.0, 0.0))

    # Overhead Utility Pipe Bridges, Catenary Service Cables & Warm Amber Alley Wall Sconces!
    for gx in (-5.2, +0.4, +5.8):
        b.add_box("frame", "urb_gunmetal_mech", (gx, 0.0, 4.75), (0.36, 5.9, 0.36))
        b.add_pipe("smooth", "urb_slate_titanium", (gx + 0.35, -2.85, 4.95), (gx + 0.35, +2.85, 4.95), 0.08, segments=8)
        # Warm glowing industrial caged alley light mounted on gantry underside
        b.add_box("frame", "urb_gunmetal_mech", (gx, 0.0, 4.46), (0.55, 0.55, 0.18))
        b.add_box("raw", "urb_emi_amber", (gx, 0.0, 4.34), (0.38, 0.38, 0.09))
    # Sagging catenary cables crisscrossing overhead
    for c_i, (x0, x1, z_end) in enumerate(((-7.6, +1.2, 4.35), (-1.4, +7.6, 4.55), (-6.0, +6.0, 5.15))):
        segs = 8
        for s in range(segs):
            t0, t1 = s / segs, (s + 1) / segs
            p0 = (x0 + (x1 - x0) * t0, -2.75 + 5.5 * t0, z_end - 0.55 * math.sin(math.pi * t0))
            p1 = (x0 + (x1 - x0) * t1, -2.75 + 5.5 * t1, z_end - 0.55 * math.sin(math.pi * t1))
            b.add_pipe("smooth", "urb_rubber_fender", p0, p1, 0.028, segments=6)

    # Wave 4B Tier-3 AAA Industrial Utility Sub-Assemblies (Hero >= 35k tris, strictly within [-8..8, -3..3, -8.10..5.17])
    a = t3.Tier3Adapter(b, palette=_URB_T3_PALETTE)
    # 1. Five sequential 3D open-bar steel alley drainage trenches spanning the 16m central gutter
    for gx in (-6.2, -3.1, 0.0, 3.1, 6.2):
        t3.add_grated_trench_frame(
            a, center=(gx, 0.0, -0.02), length=2.85, width=0.68, depth=0.085, bar_pitch=0.11,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
    # 2. HV Electrical Transformer Substation Tier-3 detail (-4.2, +2.38): heatsinks, breaker bank, glands, looms & strobe
    for hx in (-5.0, -3.4):
        t3.add_cooling_fin_heatsink_block(
            a, center=(hx, 1.88, 1.05), width=0.68, depth=0.16, height=0.92, fin_count=14,
            fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-4.2, 1.88, 1.10), width=0.48, height=0.34, depth=0.06, cols=5, rows=2,
        panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
    )
    for jx in (-5.3, -3.1):
        t3.add_cable_gland_junction_box(
            a, center=(jx, 1.92, 1.92), width=0.30, height=0.24, depth=0.11, glands_bottom=3, glands_side=1,
            box_mat="frame", lid_mat="gunmetal", led_mat="emi_amber",
        )
    for bx in (-4.8, -3.5):
        t3.add_braided_hose_loom(
            a,
            p0=(bx, 2.18, 2.08), p1=(bx - 0.14, 2.38, 2.82),
            p2=(bx + 0.12, 2.52, 3.45), p3=(bx, 2.66, 4.10),
            radius=0.028, strands=2, segs=18, ring_segs=10, n_clamps=3,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
    t3.add_fresnel_strobe_beacon(
        a, center=(-4.2, 2.24, 2.14), radius=0.11, height=0.28, guard_posts=4,
        base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
    )
    # 3. Armored Roll-Up Loading Shutter (+3.8, +2.62): overhead track, keypad, latches, hinges & dock strobe
    t3.add_sliding_door_track_and_seal(
        a, center=(3.8, 2.42, 3.32), length=3.60, track_w=0.20, track_h=0.11, is_overhead=True,
        track_mat="gunmetal", rail_mat="chrome", seal_mat="rubber", carriage_mat="frame",
    )
    t3.add_keypad_access_terminal(
        a, center=(1.55, 2.56, 1.42), width=0.20, height=0.30, depth=0.055,
        housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_green",
    )
    t3.add_compression_latch_handle(
        a, center=(6.05, 2.56, 1.42), width=0.18, height=0.24, depth=0.045,
        housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
    )
    for hz in (0.92, 2.35):
        t3.add_hinge_knuckle_pin(
            a, center=(1.88, 2.42, hz), length=0.32, leaf_w=0.10, leaf_t=0.016,
            knuckle_r=0.024, knuckles=5, mat="gunmetal", pin_mat="chrome", dark_mat="dark",
        )
    t3.add_fresnel_strobe_beacon(
        a, center=(5.75, 2.42, 3.56), radius=0.10, height=0.26, guard_posts=4,
        base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
    )
    # 4. Wall pipe conduit elbows, handwheel shutoff valves, south HVAC vents, overhead gantry gussets & deck anchors
    for px, sgn, rz in ((-1.4, 1.0, 0.0), (1.4, -1.0, math.pi)):
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(px, sgn * 2.52, 1.65), pipe_r=0.078, bend_r=0.22, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, rz), pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(px + 0.55, sgn * 2.48, 2.10), radius=0.16, spokes=5, stem_h=0.16,
            rot=(sgn * math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
    for vx in (-0.4, 1.2):
        t3.add_angled_louver_vent_grille(
            a, center=(vx, -2.38, 2.85), width=1.12, height=0.86, depth=0.10,
            blade_count=8, angle_deg=28.0, rot=(0.0, 0.0, math.pi),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
    for gx in (-5.2, 0.4, 5.8):
        for sy in (-1.0, 1.0):
            t3.add_gusset_bracket_rib(
                a, center=(gx, sy * 2.68, 4.18), length=0.48, height=0.42, thick=0.036, flange_w=0.09,
                lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5 if sy > 0 else math.pi * 0.5),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
    for dx in (-2.4, 3.8):
        t3.add_tie_down_d_ring_recess(
            a, center=(dx, 1.45, 0.01), size=0.26, depth=0.044, ring_r=0.072,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
        )
    for px in (-6.8, 3.2):
        t3.add_rivet_seam_strip(
            a, p0=(px, -2.66, 0.45), p1=(px, -2.66, 4.45),
            width=0.062, thick=0.012, pitch=0.16, up=(0.0, 1.0, 0.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="chrome",
        )

    return b.finish(collection=collection)


# ===========================================================================
# 5. `urb_city_block_plinth_48m` — 48m × 48m Seamless Superblock Deck Plinth
# ===========================================================================
def build_urb_city_block_plinth_48m(mats: dict[str, bpy.types.Material], collection=None) -> bpy.types.Object:
    b = UrbanStreetBuilder("urb_city_block_plinth_48m", mats)
    # Massive -14m battered concrete retaining skirt (48×48m top -> 50.2×50.2m bottom)
    # Ensures stepped hillside superblocks NEVER float or expose raw grass underneath!
    ring_bot = [(-25.1, -25.1, -14.0), (+25.1, -25.1, -14.0), (+25.1, +25.1, -14.0), (-25.1, +25.1, -14.0)]
    ring_top = [(-24.0, -24.0, +0.04), (+24.0, -24.0, +0.04), (+24.0, +24.0, +0.04), (-24.0, +24.0, +0.04)]
    b.add_loft("mega", "urb_retaining_concrete", [ring_bot, ring_top])

    # Horizontal architectural concrete pour-seam shadow channels & vertical buttress ribs on all 4 retaining faces!
    for hz in (-2.5, -5.5, -8.5, -11.5):
        t = (-hz) / 14.0
        half = 24.0 + 1.1 * t + 0.14
        b.add_box("frame", "urb_gunmetal_mech", (0.0, -half, hz), (half * 2.0, 0.22, 0.24))
        b.add_box("frame", "urb_gunmetal_mech", (0.0, +half, hz), (half * 2.0, 0.22, 0.24))
        b.add_box("frame", "urb_gunmetal_mech", (-half, 0.0, hz), (0.22, half * 2.0, 0.24))
        b.add_box("frame", "urb_gunmetal_mech", (+half, 0.0, hz), (0.22, half * 2.0, 0.24))
    for rx in (-18.0, -6.0, +6.0, +18.0):
        for sgn in (-1.0, 1.0):
            b.add_box("mega", "urb_retaining_concrete", (rx, sgn * 24.55, -7.0), (1.6, 1.1, 13.8))
            b.add_box("mega", "urb_retaining_concrete", (sgn * 24.55, rx, -7.0), (1.1, 1.6, 13.8))

    # Continuous paved granite & architectural terrazzo superblock deck (top at Z = +0.22m matching concourses!)
    b.add_box("shell", "urb_sidewalk_granite", (0.0, 0.0, 0.11), (48.0, 48.0, 0.22))
    # Subtle flush limestone border trim (tiles cleanly edge-to-edge across 4×4 superblocks!)
    for sgn in (-1.0, 1.0):
        b.add_box("shell", "urb_curb_stone", (0.0, sgn * 23.72, 0.13), (48.0, 0.56, 0.24))
        b.add_box("shell", "urb_curb_stone", (sgn * 23.72, 0.0, 0.13), (0.56, 47.0, 0.24))
    # Dark honed terrazzo architectural inlay cross-walks & perimeter bands
    b.add_box("raw", "urb_terrazzo_dark", (0.0, 0.0, 0.224), (42.0, 2.2, 0.014))
    b.add_box("raw", "urb_terrazzo_dark", (0.0, 0.0, 0.224), (2.2, 42.0, 0.014))
    for sgn in (-1.0, 1.0):
        b.add_box("raw", "urb_terrazzo_dark", (0.0, sgn * 21.2, 0.224), (43.5, 1.2, 0.014))
        b.add_box("raw", "urb_terrazzo_dark", (sgn * 21.2, 0.0, 0.224), (1.2, 43.5, 0.014))
    # Flush corner utility drainage grates (ZERO protruding bollards inside superblocks!)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.add_storm_drain(sx * 21.8, sy * 22.4, 0.20)

    # Wave 6F Tier-3 Superblock Plinth Retaining-Wall & Flush Utility Infrastructure
    # (Hero >= 35k tris, strictly inside [-25.15..25.15, -25.15..25.15, -14.0..0.25], deck top 100% flat & walkable!)
    a = t3.Tier3Adapter(b, palette=_URB_T3_PALETTE)
    # 1. Flush perimeter drainage trench frames & bolted utility vault covers on top deck (Z <= 0.245)
    for sgn in (-1.0, 1.0):
        for dx in (-16.0, -4.0, 4.0, 16.0):
            t3.add_grated_trench_frame(
                a, center=(dx, sgn * 22.8, 0.215), length=3.60, width=0.44, depth=0.08, bar_pitch=0.14,
                frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
            )
            t3.add_recessed_hex_bolt_plate(
                a, center=(sgn * 22.8, dx, 0.222), width=0.82, height=0.64, thick=0.018,
                cols=3, rows=2, bolt_r=0.016, plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
        # 2. Flush perimeter concrete coping drip trims along retaining lip (Z top = 0.245)
        t3.add_architectural_coping_drip_trim(
            a, center=(0.0, sgn * 23.72, 0.215), length=46.8, width=0.52, height=0.06, joints=8,
            coping_mat="concrete", trim_mat="frame", drip_mat="dark", cleat_mat="chrome",
        )
        # 3. Heavy bolted retaining-wall tieback anchor plates, gusset ribs & weep-vent grilles on skirt walls
        for rx in (-18.0, -6.0, 6.0, 18.0):
            t3.add_recessed_hex_bolt_plate(
                a, center=(rx, sgn * 24.48, -2.5), width=1.10, height=0.85, thick=0.045,
                cols=3, rows=2, bolt_r=0.025, rot=(math.pi * 0.5 if sgn < 0 else -math.pi * 0.5, 0.0, 0.0),
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
            t3.add_gusset_bracket_rib(
                a, center=(rx, sgn * 24.35, -5.5), length=0.62, height=0.85, thick=0.065, flange_w=0.18,
                lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5 if sgn < 0 else math.pi * 0.5),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
        # 4. Retaining-wall drainage louver vents, flanged conduit elbows & NEMA utility boxes on all 4 skirt walls
        for vx in (-12.0, 0.0, 12.0):
            t3.add_angled_louver_vent_grille(
                a, center=(vx, sgn * 24.22, -1.6), width=1.60, height=0.72, depth=0.12,
                blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, 0.0 if sgn < 0 else math.pi),
                frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
            )
            t3.add_flanged_pipe_elbow_manifold(
                a, center=(sgn * 24.28, vx, -3.4), pipe_r=0.14, bend_r=0.34, angle_deg=90.0, bolt_count=6,
                rot=(0.0, 0.0, 0.0 if sgn > 0 else math.pi),
                pipe_mat="gunmetal", flange_mat="frame", gasket_mat="dark", bolt_mat="chrome",
            )
        t3.add_cable_gland_junction_box(
            a, center=(0.0, sgn * 24.25, -4.0), width=0.44, height=0.36, depth=0.14, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, 0.0 if sgn < 0 else math.pi), box_mat="gunmetal", lid_mat="frame", led_mat="emi_amber",
        )
        t3.add_tie_down_d_ring_recess(
            a, center=(sgn * 21.8, -sgn * 21.8, 0.222), size=0.42, depth=0.04, ring_r=0.12,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
        )

    return b.finish(collection=collection)


# ===========================================================================
# 6. `urb_highway_viaduct_48m` — 48m Futuristic Elevated Mag-Transit & Skyway Viaduct (Z=+14m)
# ===========================================================================
def build_urb_highway_viaduct_48m(mats: dict[str, bpy.types.Material], collection=None) -> bpy.types.Object:
    """Sleek Futuristic Elevated Mag-Transit & Hover-Skyway Viaduct (48m × 18m, deck Z = +14m):
    Twin recessed glowing mag-induction rail troughs on brushed titanium & dark basalt guideway
    decks, aerodynamic glass-baffled acoustic parapets, sculpted central luminaire masts, and
    deep -28m bedrock/seabed concrete piers for spanning mountain gorges & shipping straits!
    ZERO 2024 dashed asphalt car lanes!"""
    b = UrbanStreetBuilder("urb_highway_viaduct_48m", mats)
    deck_z = 14.0

    # Twin sculpted chamfered concrete piers at X = -15m, +15m plunging deeply down to Z = -28m!
    # Guarantees solid underwater seabed & deep alpine-valley anchorage with ZERO floating piers!
    for px in (-15.0, +15.0):
        for py in (-4.6, +4.6):
            b.add_prism("mega", "urb_retaining_concrete", (px, py, -8.5), 2.75, 1.85, 39.0, segments=8)
            b.add_prism("shell", "urb_slate_titanium", (px, py, 10.6), 2.10, 2.10, 1.0, segments=8)
            b.add_prism("raw", "urb_emi_cyan", (px, py, 9.85), 2.02, 2.02, 0.24, segments=8)
        # Connecting structural cross-strut & flared hammerhead pier cap
        b.add_box("mega", "urb_retaining_concrete", (px, 0.0, 11.45), (3.8, 15.6, 1.75))
        b.add_box("frame", "urb_gunmetal_mech", (px, 0.0, 12.42), (3.2, 14.8, 0.35))

    # Aerodynamic hollow box-girder spine + winged brushed-titanium guideway deck (Z = 12.2 .. 14.0m)
    b.add_box("mega", "urb_retaining_concrete", (0.0, 0.0, 13.05), (48.0, 12.6, 1.55))
    b.add_box("shell", "urb_slate_titanium", (0.0, 0.0, 13.76), (48.0, 18.4, 0.56))
    # Underside steel Warren utility ribs & dual suspended power conduits
    for tx in range(-22, 23, 4):
        b.add_box("frame", "urb_slate_titanium", (float(tx), 0.0, 12.05), (0.38, 15.0, 0.45))
        b.add_pipe("frame", "urb_gunmetal_mech", (float(tx), -6.2, 12.1), (float(tx), -8.6, 13.48), 0.14, segments=6)
        b.add_pipe("frame", "urb_gunmetal_mech", (float(tx), +6.2, 12.1), (float(tx), +8.6, 13.48), 0.14, segments=6)
    for cy in (-2.4, +2.4):
        b.add_pipe("smooth", "urb_gunmetal_mech", (-24.0, cy, 11.85), (+24.0, cy, 11.85), 0.24, segments=8)

    # Dark Honed Basalt & Brushed Titanium Elevated Mag-Transit Guideway Surface (ZERO car asphalt!)
    b.add_box("shell", "urb_terrazzo_dark", (0.0, 0.0, deck_z + 0.04), (48.0, 16.4, 0.16))
    # Twin Recessed Glowing Mag-Induction Guideway Troughs (Y = -4.3m & Y = +4.3m)
    for sgn in (-1.0, 1.0):
        gy = sgn * 4.30
        b.add_box("raw", "urb_grate_steel", (0.0, gy, deck_z + 0.13), (47.8, 3.6, 0.04))
        for roff in (-1.45, +1.45):
            b.add_box("frame", "urb_slate_titanium", (0.0, gy + roff, deck_z + 0.18), (48.0, 0.34, 0.16))
            b.add_box("raw", "urb_emi_cyan", (0.0, gy + roff, deck_z + 0.27), (47.8, 0.14, 0.05))
        # Center induction power-rail spine inside each mag-trough
        b.add_box("frame", "urb_champagne_gold", (0.0, gy, deck_z + 0.16), (48.0, 0.28, 0.10))
        b.add_box("raw", "urb_emi_amber", (0.0, gy, deck_z + 0.22), (47.8, 0.12, 0.04))
        # Transverse induction coil plates every 6m
        for rx in (-21.0, -15.0, -9.0, -3.0, +3.0, +9.0, +15.0, +21.0):
            b.add_box("detail", "urb_gunmetal_mech", (rx, gy, deck_z + 0.14), (0.48, 3.8, 0.06))

    # Central Brushed-Titanium Mag-Spine Divider + Glowing Warm-Gold Crest + 3 Sculptural Skyway Light Masts!
    b.add_box("shell", "urb_slate_titanium", (0.0, 0.0, deck_z + 0.56), (48.0, 1.10, 1.04))
    b.add_box("frame", "urb_champagne_gold", (0.0, 0.0, deck_z + 1.10), (48.0, 0.42, 0.08))
    b.add_box("raw", "urb_emi_amber", (0.0, 0.0, deck_z + 1.16), (47.8, 0.22, 0.08))
    for lx in (-16.0, 0.0, +16.0):
        b.add_streetlamp_dual(lx, 0.0, deck_z + 1.14, height=6.4, arm_span=2.8)

    # Sleek Aerodynamic Outer Acoustic Parapets + Opaque Anodized Obsidian Wind-Baffles + Continuous Cyan Guide Ribbons!
    for sgn in (-1.0, 1.0):
        b.add_box("shell", "urb_limestone_trim", (0.0, sgn * 8.68, deck_z + 0.54), (48.0, 0.88, 1.08))
        b.add_box("frame", "urb_obsidian_cavity", (0.0, sgn * 8.75, deck_z + 1.48), (47.6, 0.08, 0.82))
        b.add_box("frame", "urb_slate_titanium", (0.0, sgn * 8.78, deck_z + 1.92), (48.0, 0.22, 0.14))
        b.add_box("raw", "urb_emi_cyan", (0.0, sgn * 8.20, deck_z + 0.96), (47.8, 0.14, 0.18))
        b.add_box("raw", "urb_emi_cyan", (0.0, sgn * 9.16, deck_z + 0.35), (47.8, 0.12, 0.26))
        for px in range(-22, 23, 6):
            b.add_box("frame", "urb_champagne_gold", (float(px), sgn * 8.76, deck_z + 1.48), (0.14, 0.18, 0.88))

    # Wave 6F Tier-3 Viaduct Structural Engineering & Skyway Utility Detail (Hero >= 35k tris, dual deck lanes 100% open)
    a = t3.Tier3Adapter(b, palette=_URB_T3_PALETTE)
    # 1. Pier hammerhead seismic bearing anchor flanges & heavy splice plates on concrete piers
    for px in (-15.0, 15.0):
        for py in (-4.6, 4.6):
            t3.add_machined_anchor_flange(
                a, center=(px, py, 10.65), outer_r=2.05, inner_r=1.40, height=0.24,
                bolt_count=12, gusset_count=6, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
            t3.add_recessed_hex_bolt_plate(
                a, center=(px, py + (2.05 if py > 0 else -2.05), 4.5), width=1.10, height=0.85, thick=0.05,
                cols=3, rows=2, bolt_r=0.024, rot=(math.pi * 0.5 if py < 0 else -math.pi * 0.5, 0.0, 0.0),
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
        # Pier cap steel gusset ribs supporting cantilevered wings
        for sgn in (-1.0, 1.0):
            t3.add_gusset_bracket_rib(
                a, center=(px, sgn * 6.8, 12.75), length=1.40, height=0.95, thick=0.08, flange_w=0.24,
                lightening_holes=3, rot=(0.0, 0.0, -math.pi * 0.5 if sgn < 0 else math.pi * 0.5),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
    # 2. Deck expansion-joint drainage trenches at both ends & parapet coping drip trims
    for ex in (-22.6, 22.6):
        for sgn in (-1.0, 1.0):
            t3.add_grated_trench_frame(
                a, center=(ex, sgn * 4.30, deck_z + 0.13), length=0.58, width=3.40, depth=0.09, bar_pitch=0.14,
                frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
            )
    for sgn in (-1.0, 1.0):
        t3.add_architectural_coping_drip_trim(
            a, center=(0.0, sgn * 8.68, deck_z + 1.12), length=47.2, width=0.72, height=0.11, joints=8,
            coping_mat="concrete", trim_mat="frame", drip_mat="dark", cleat_mat="chrome",
        )
        # Underside braided high-voltage traction feeder cable looms + flanged hydraulic conduit elbows
        t3.add_braided_hose_loom(
            a, p0=(-22.0, sgn * 3.6, 11.85), p1=(-7.5, sgn * 3.6, 11.45),
            p2=(+7.5, sgn * 3.6, 11.45), p3=(22.0, sgn * 3.6, 11.85),
            radius=0.085, strands=3, n_clamps=6, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(0.0, sgn * 5.8, 12.25), pipe_r=0.16, bend_r=0.38, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, -math.pi * 0.5 if sgn < 0 else math.pi * 0.5),
            pipe_mat="gunmetal", flange_mat="frame", gasket_mat="dark", bolt_mat="chrome",
        )
        # Skyway control junction boxes & Fresnel amber edge beacons on parapet ends
        t3.add_cable_gland_junction_box(
            a, center=(0.0, sgn * 8.20, deck_z + 0.62), width=0.38, height=0.28, depth=0.12, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, math.pi if sgn < 0 else 0.0), box_mat="gunmetal", lid_mat="frame", led_mat="emi_cyan",
        )
        for bx in (-22.5, 22.5):
            t3.add_fresnel_strobe_beacon(
                a, center=(bx, sgn * 8.78, deck_z + 2.02), radius=0.10, height=0.18,
                base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
            )

    return b.finish(collection=collection)


# ===========================================================================
# 7. `urb_highway_onramp_40m` — 40m Sloped Futuristic Mag-Skyway Guideway Ramp (Z=+14m -> Z=0m)
# ===========================================================================
def build_urb_highway_onramp_40m(mats: dict[str, bpy.types.Material], collection=None) -> bpy.types.Object:
    """Sloped Mag-Skyway Guideway Ramp bridging smoothly from elevated Z = +14.0m down to Z = 0.0m
    with brushed-titanium deck, recessed glowing cyan/amber mag-rails & glass acoustic baffles!
    ZERO asphalt or painted dashed white car lines!"""
    b = UrbanStreetBuilder("urb_highway_onramp_40m", mats)
    steps = 16
    half_w = 5.25  # 10.5m total width (dual mag-guideway tracks + sleek parapets!)

    def _ramp_z(t: float) -> float:
        s = 0.72 * (1.0 - t) + 0.28 * (1.0 - (3.0 * t * t - 2.0 * t * t * t))
        return 14.0 * s

    girder_rings = []
    deck_rings = []
    rail_l_rings = []
    rail_r_rings = []
    parapet_l_rings = []
    parapet_r_rings = []
    cyan_l_rings = []
    cyan_r_rings = []

    for i in range(steps + 1):
        t = i / steps
        x = -20.0 + 40.0 * t
        z = _ramp_z(t)
        girder_rings.append([
            (x, -half_w + 0.8, z - 1.55),
            (x, +half_w - 0.8, z - 1.55),
            (x, +half_w, z - 0.12),
            (x, -half_w, z - 0.12),
        ])
        deck_rings.append([
            (x, -4.4, z - 0.12),
            (x, +4.4, z - 0.12),
            (x, +4.4, z + 0.06),
            (x, -4.4, z + 0.06),
        ])
        for rr, sgn in ((rail_l_rings, -1.0), (rail_r_rings, +1.0)):
            yc = sgn * 2.15
            rr.append([
                (x, yc - 0.16, z + 0.06),
                (x, yc + 0.16, z + 0.06),
                (x, yc + 0.16, z + 0.18),
                (x, yc - 0.16, z + 0.18),
            ])
        for rings, sgn in ((parapet_l_rings, -1.0), (parapet_r_rings, +1.0)):
            y0, y1 = sgn * 4.42, sgn * half_w
            if y0 > y1:
                y0, y1 = y1, y0
            rings.append([
                (x, y0, z - 0.05),
                (x, y1, z - 0.05),
                (x, y1, z + 1.18),
                (x, y0, z + 1.18),
            ])
        for rings, sgn in ((cyan_l_rings, -1.0), (cyan_r_rings, +1.0)):
            yc = sgn * 4.38
            rings.append([
                (x, yc - 0.06, z + 0.78),
                (x, yc + 0.06, z + 0.78),
                (x, yc + 0.06, z + 0.96),
                (x, yc - 0.06, z + 0.96),
            ])

    b.add_loft("mega", "urb_retaining_concrete", girder_rings)
    b.add_loft("shell", "urb_terrazzo_dark", deck_rings)
    b.add_loft("raw", "urb_emi_cyan", rail_l_rings)
    b.add_loft("raw", "urb_emi_cyan", rail_r_rings)
    b.add_loft("shell", "urb_limestone_trim", parapet_l_rings)
    b.add_loft("shell", "urb_limestone_trim", parapet_r_rings)
    b.add_loft("raw", "urb_emi_cyan", cyan_l_rings)
    b.add_loft("raw", "urb_emi_amber", cyan_r_rings)

    # Brushed titanium central spine + warm induction guide strip (ZERO painted white dashes!)
    spine_rings = []
    for i in range(steps + 1):
        t = i / steps
        x = -20.0 + 40.0 * t
        z = _ramp_z(t)
        spine_rings.append([(x, -0.22, z + 0.06), (x, +0.22, z + 0.06), (x, +0.22, z + 0.24), (x, -0.22, z + 0.24)])
    b.add_loft("frame", "urb_slate_titanium", spine_rings)

    # Graduated deep support piers on upper half + solid retaining abutment wall on lower half!
    for px in (-14.5, -3.0):
        t = (px + 20.0) / 40.0
        pz = _ramp_z(t)
        h = (pz - 1.3) - (-16.0)
        b.add_prism("mega", "urb_retaining_concrete", (px, 0.0, -16.0 + 0.5 * h), 2.35, 1.75, h, segments=8)
        b.add_box("mega", "urb_retaining_concrete", (px, 0.0, pz - 1.55), (2.8, 8.8, 1.15))

    # Solid concrete abutment wall from X = +4m to X = +20m plunging down to Z = -12m
    abut_rings = []
    for k in range(7):
        tk = 0.60 + 0.40 * (k / 6.0)
        xk = -20.0 + 40.0 * tk
        zk = _ramp_z(tk)
        abut_rings.append([
            (xk, -half_w - 0.3, -12.0),
            (xk, +half_w + 0.3, -12.0),
            (xk, +half_w - 0.2, zk - 0.15),
            (xk, -half_w + 0.2, zk - 0.15),
        ])
    b.add_loft("mega", "urb_retaining_concrete", abut_rings)

    # 3 graduated vertical skyway luminaire masts stepping cleanly down the ramp!
    for lx in (-13.0, 0.0, +13.0):
        t = (lx + 20.0) / 40.0
        lz = _ramp_z(t)
        b.add_streetlamp_single(lx, -4.85, lz + 1.10, height=5.8, arm_y=+2.1, rot_z=0.0)

    # Wave 6F Tier-3 Sloped Skyway Ramp Engineering & Working Infrastructure (Hero >= 35k tris, sloped roadway 100% open)
    a = t3.Tier3Adapter(b, palette=_URB_T3_PALETTE)
    # 1. Pier cap seismic bearing anchor flanges & structural gusset ribs under upper ramp piers
    for px in (-14.5, -3.0):
        t_p = (px + 20.0) / 40.0
        pz = _ramp_z(t_p)
        t3.add_machined_anchor_flange(
            a, center=(px, 0.0, pz - 2.15), outer_r=1.85, inner_r=1.25, height=0.22,
            bolt_count=12, gusset_count=6, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        for sgn in (-1.0, 1.0):
            t3.add_gusset_bracket_rib(
                a, center=(px, sgn * 3.85, pz - 1.55), length=1.10, height=0.78, thick=0.075, flange_w=0.22,
                lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5 if sgn < 0 else math.pi * 0.5),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
    # 2. Recessed hex bolt splice plates & abutment drainage louver grilles along lower concrete abutment
    for ax in (6.5, 11.5, 16.5):
        for sgn in (-1.0, 1.0):
            t3.add_recessed_hex_bolt_plate(
                a, center=(ax, sgn * 5.20, -2.8), width=1.05, height=0.78, thick=0.045,
                cols=3, rows=2, bolt_r=0.022, rot=(math.pi * 0.5 if sgn < 0 else -math.pi * 0.5, 0.0, 0.0),
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
            t3.add_angled_louver_vent_grille(
                a, center=(ax, sgn * 5.18, -5.2), width=1.40, height=0.68, depth=0.12,
                blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, 0.0 if sgn < 0 else math.pi),
                frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
            )
    # 3. Underside braided mag-power cable looms sloping beneath upper girder + flanged drain elbows
    for sgn in (-1.0, 1.0):
        t3.add_braided_hose_loom(
            a, p0=(-18.5, sgn * 2.4, _ramp_z(0.0375) - 1.65),
            p1=(-11.5, sgn * 2.4, _ramp_z(0.2125) - 1.85),
            p2=(-4.5, sgn * 2.4, _ramp_z(0.3875) - 1.85),
            p3=(2.5, sgn * 2.4, _ramp_z(0.5625) - 1.65),
            radius=0.075, strands=3, n_clamps=6, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(-8.5, sgn * 3.8, _ramp_z(0.2875) - 1.60), pipe_r=0.14, bend_r=0.34, angle_deg=90.0, bolt_count=6,
            rot=(0.0, 0.0, -math.pi * 0.5 if sgn < 0 else math.pi * 0.5),
            pipe_mat="gunmetal", flange_mat="frame", gasket_mat="dark", bolt_mat="chrome",
        )
    # 4. Luminaire mast anchor flanges, NEMA control boxes, Fresnel ramp entry/exit beacons & expansion grates
    for lx in (-13.0, 0.0, 13.0):
        t_l = (lx + 20.0) / 40.0
        lz = _ramp_z(t_l)
        t3.add_machined_anchor_flange(
            a, center=(lx, -4.85, lz + 1.15), outer_r=0.32, inner_r=0.16, height=0.09,
            bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_cable_gland_junction_box(
            a, center=(lx, -4.52, lz + 1.75), width=0.28, height=0.24, depth=0.10, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, math.pi), box_mat="gunmetal", lid_mat="frame", led_mat="emi_amber",
        )
    for ex, ez in ((-19.2, _ramp_z(0.02)), (19.2, _ramp_z(0.98))):
        t3.add_grated_trench_frame(
            a, center=(ex, 0.0, ez + 0.05), length=0.55, width=7.6, depth=0.08, bar_pitch=0.15,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
        for sgn in (-1.0, 1.0):
            t3.add_fresnel_strobe_beacon(
                a, center=(ex, sgn * 4.85, ez + 1.24), radius=0.095, height=0.17,
                base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
            )

    return b.finish(collection=collection)


# ===========================================================================
# 8. `urb_shopfront_arcade_24m` — 24m Ground-Floor Commercial Storefront Arcade
# ===========================================================================
_SHOP_ARCADE_VARIANTS: list[dict[str, Any]] = [
    {
        "fascia": ["sector_07_transit", "mag_lock_deck", "airlock_pressurized", "hangar_bay_01"],
        "blades": ["deep_core_bore", "hydro_dome_a"],
        "ui": ["flight_departures", "cargo_manifest"],
        "awnings": ["urb_awning_fabric", "urb_awning_terracotta"],
        "accents": ["urb_emi_warm_lamp", "urb_emi_cyan", "urb_emi_amber", "urb_emi_emerald"],
    },
    {
        "fascia": ["hangar_bay_01", "hydro_dome_a", "deep_core_bore", "sector_07_transit"],
        "blades": ["airlock_pressurized", "mag_lock_deck"],
        "ui": ["nav_starchart", "hydroponic"],
        "awnings": ["urb_awning_ivory", "urb_awning_fabric"],
        "accents": ["urb_emi_amber", "urb_emi_emerald", "urb_emi_warm_lamp", "urb_emi_cyan"],
    },
    {
        "fascia": ["airlock_pressurized", "deep_core_bore", "sector_07_transit", "mag_lock_deck"],
        "blades": ["hangar_bay_01", "restricted_access"],
        "ui": ["weather_atmo", "subspace_comms"],
        "awnings": ["urb_awning_terracotta", "urb_awning_ivory"],
        "accents": ["urb_emi_cyan", "urb_emi_warm_lamp", "urb_emi_emerald", "urb_emi_amber"],
    },
]


def build_urb_shopfront_arcade_24m(
    mats: dict[str, bpy.types.Material],
    collection=None,
    *,
    sign_variant: int = 0,
) -> bpy.types.Object:
    cfg = _SHOP_ARCADE_VARIANTS[sign_variant % len(_SHOP_ARCADE_VARIANTS)]
    obj_name = "urb_shopfront_arcade_24m" if sign_variant == 0 else f"urb_shopfront_arcade_24m__v{sign_variant}"
    b = UrbanStreetBuilder(obj_name, mats)
    # Deep -6m concrete foundation skirt + raised granite sidewalk apron (Y in [-4.0, +4.0], front faces -Y)
    b.add_box("mega", "urb_retaining_concrete", (0.0, 0.0, -3.10), (24.0, 8.0, 6.0))
    b.add_box("shell", "urb_sidewalk_granite", (0.0, 0.0, 0.11), (24.0, 8.0, 0.22))
    b.add_box("shell", "urb_curb_stone", (0.0, -3.86, 0.12), (24.0, 0.28, 0.24))
    b.add_road_paint_strip("urb_terrazzo_dark", 0.0, -1.70, 23.6, 1.35, z_surface=0.22, thickness=0.004)

    # Solid limestone-and-slate arcade superstructure roof/backwall + 5 chamfered facade colonnade piers
    b.add_box("mega", "urb_limestone_facade", (0.0, +3.72, 3.55), (24.0, 0.56, 6.7))
    b.add_box("mega", "urb_limestone_facade", (0.0, +1.85, 6.05), (24.0, 4.30, 1.75))
    b.add_box("shell", "urb_limestone_trim", (0.0, -0.35, 6.72), (24.2, 0.72, 0.44))
    for pi, px in enumerate((-11.6, -5.8, 0.0, +5.8, +11.6)):
        b.add_box("shell", "urb_limestone_trim", (px, -0.10, 3.35), (0.88, 1.15, 6.25))
        b.add_box("frame", "urb_slate_titanium", (px, -0.68, 3.35), (0.34, 0.18, 5.85))
        b.add_box("raw", cfg["accents"][pi % 4], (px, -0.78, 3.35), (0.08, 0.04, 3.2))

    # 4 Deeply Recessed Glazed Commercial Storefronts w/ Distinct Signage Atlas Tiles, Warm Interiors & Accents!
    sign_regions = cfg["fascia"]
    ui_regions = cfg["ui"]
    for bi in range(4):
        bx = -8.7 + bi * 5.8
        bay_accent = cfg["accents"][bi % 4]
        # Warm architectural interior shop backwall & warm ceiling soffit luminaire
        b.add_box("raw", "urb_shop_interior_glow", (bx, +3.30, 2.35), (4.85, 0.12, 3.85))
        b.add_box("raw", "urb_emi_warm_lamp", (bx, +1.85, 4.18), (4.4, 2.1, 0.08))
        # Interior 3D retail counter, display shelves & cafe table silhouettes visible through glass!
        b.add_box("shell", "urb_limestone_trim" if bi % 2 == 0 else "urb_concourse_wood", (bx - 0.6, +2.05, 0.68), (2.8, 0.78, 0.92))
        b.add_box("frame", "urb_champagne_gold", (bx + 1.2, +2.45, 1.45), (1.1, 0.55, 2.2))
        # Recessed dark-anodized obsidian storefront cavity + chamfered brushed titanium mullions (ZERO glass!)
        b.add_box("frame", "urb_obsidian_cavity", (bx, +0.28, 2.25), (4.88, 0.08, 3.95))
        b.add_box("frame", "urb_slate_titanium", (bx, +0.20, 0.44), (4.92, 0.24, 0.44))
        b.add_box("frame", "urb_slate_titanium", (bx, +0.20, 4.16), (4.92, 0.24, 0.22))
        b.add_box("frame", "urb_slate_titanium", (bx - 0.95, +0.20, 2.25), (0.14, 0.22, 3.85))
        b.add_box("frame", "urb_slate_titanium", (bx + 0.95, +0.20, 2.25), (0.14, 0.22, 3.85))
        b.add_box("raw", "urb_shop_interior_glow", (bx, +0.22, 2.30), (1.68, 0.04, 3.10))
        b.add_box("detail", "urb_champagne_gold", (bx + 0.72, +0.10, 1.30), (0.06, 0.14, 0.72))  # Door handle!

        # Crisp 2K `scifi_signage_atlas` illuminated fascia sign crowning each storefront (4 DISTINCT tiles!)
        b.add_box("frame", "urb_gunmetal_mech", (bx, -0.46, 5.45), (4.85, 0.34, 1.18))
        b.add_atlas_quad((bx, -0.65, 5.45), 4.55, 0.96, atlas="signage", region=sign_regions[bi], facing="-Y")
        # Unique per-bay colored LED accent trim bar under each storefront canopy bay!
        b.add_box("raw", bay_accent, (bx, -2.92, 4.24), (5.20, 0.12, 0.06))

    # Continuous Cantilevered Architectural Rain Canopy projecting over sidewalk (Y = -0.3 .. -3.0m, Z = 4.35m)
    b.add_box("shell", "urb_slate_titanium", (0.0, -1.65, 4.38), (24.0, 2.75, 0.24))
    b.add_box("frame", "urb_champagne_gold", (0.0, -3.02, 4.38), (24.0, 0.12, 0.28))
    b.add_box("raw", "urb_emi_warm_lamp", (0.0, -1.55, 4.24), (22.8, 0.28, 0.05))
    # Varied multi-tone ribbed woven architectural cafe awnings projecting beneath canopy!
    b.add_box("shell", cfg["awnings"][0], (-2.9, -1.55, 3.86), (4.8, 2.15, 0.10), rot_deg=(-16.0, 0.0, 0.0))
    b.add_box("shell", cfg["awnings"][1], (+2.9, -1.55, 3.86), (4.8, 2.15, 0.10), rot_deg=(-16.0, 0.0, 0.0))

    # 2 Double-Sided Cantilevered Illuminated Blade Signs (2 MORE distinct tiles -> 6 distinct per 24m!)
    for sx, reg in ((-5.8, cfg["blades"][0]), (+5.8, cfg["blades"][1])):
        b.add_box("frame", "urb_gunmetal_mech", (sx, -1.95, 5.55), (0.24, 1.95, 1.10))
        b.add_atlas_quad((sx - 0.14, -1.95, 5.55), 1.75, 0.88, atlas="signage", region=reg, facing="-X")
        b.add_atlas_quad((sx + 0.14, -1.95, 5.55), 1.75, 0.88, atlas="signage", region=reg, facing="+X")

    # Built-in Sidewalk Commercial Hardware: Sci-Fi Vending Unit, Cafe Kiosk Counter, Planters & Bollards!
    b.add_box("shell", "urb_slate_titanium", (-10.4, -0.65, 1.38), (1.32, 0.78, 2.32))
    b.add_atlas_quad((-10.4, -1.06, 1.62), 0.96, 1.18, atlas="ui", region=ui_regions[0], facing="-Y")
    b.add_box("raw", cfg["accents"][1], (-10.4, -1.06, 2.38), (1.12, 0.06, 0.10))
    b.add_box("shell", "urb_limestone_trim", (+8.8, -1.65, 0.74), (3.4, 1.10, 1.04))
    b.add_box("frame", "urb_champagne_gold", (+8.8, -1.65, 1.28), (3.55, 1.24, 0.08))
    b.add_atlas_quad((+8.8, -2.22, 0.78), 1.65, 0.68, atlas="ui", region=ui_regions[1], facing="-Y")
    b.add_curbed_planter(-5.8, -2.85, 0.22, 1.65, 1.25, tree=False)
    b.add_curbed_planter(+5.8, -2.85, 0.22, 1.65, 1.25, tree=False)
    for bx in (-10.2, -2.0, +2.0, +10.2):
        b.add_bollard(bx, -3.55, 0.22, cyan=False)

    # Wave 4B Tier-3 AAA Commercial Arcade Sub-Assemblies (Hero >= 35k tris, strictly within [-12.1..12.1, -4..4, -6.1..6.94])
    a = t3.Tier3Adapter(b, palette=_URB_T3_PALETTE)
    # 1. Six architectural awning tension struts with stainless turnbuckles & brass grommets supporting cafe awnings
    for ax in (-5.1, -2.9, -0.7, 0.7, 2.9, 5.1):
        t3.add_awning_tension_strut_and_grommet(
            a, p_wall=(ax, -0.35, 4.18), p_edge=(ax, -2.48, 3.58),
            strut_r=0.024, wire_r=0.007, mat="frame", hardware_mat="chrome", grommet_mat="brass", bracket_mat="gunmetal",
        )
    # 2. Five heavy cantilevered structural gusset bracket ribs supporting the 24m rain canopy at each colonnade pier
    for px in (-11.6, -5.8, 0.0, 5.8, 11.6):
        t3.add_gusset_bracket_rib(
            a, center=(px, -0.62, 3.68), length=0.68, height=0.58, thick=0.048, flange_w=0.14,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
    # 3. Four recessed storefront sliding-door tracks & overhead HVAC air-curtain louver grilles
    for bi in range(4):
        bx = -8.7 + bi * 5.8
        t3.add_sliding_door_track_and_seal(
            a, center=(bx, 0.14, 3.92), length=1.88, track_w=0.16, track_h=0.085, is_overhead=True,
            track_mat="gunmetal", rail_mat="chrome", seal_mat="rubber", carriage_mat="frame",
        )
        t3.add_angled_louver_vent_grille(
            a, center=(bx, -0.40, 4.66), width=1.65, height=0.34, depth=0.075,
            blade_count=6, angle_deg=26.0, frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
    # 4. Four sidewalk recessed open-bar storm drain trenches + 4 machined bollard anchor flanges + 2 Fresnel crowns
    for dx in (-8.4, -3.4, 3.4, 8.4):
        t3.add_grated_trench_frame(
            a, center=(dx, -3.32, 0.215), length=2.40, width=0.38, depth=0.075, bar_pitch=0.11,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
    for bx in (-10.2, -2.0, 2.0, 10.2):
        t3.add_machined_anchor_flange(
            a, center=(bx, -3.55, 0.22), outer_r=0.20, inner_r=0.11, height=0.065,
            bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
    for bx in (-2.0, 2.0):
        t3.add_fresnel_strobe_beacon(
            a, center=(bx, -3.55, 1.04), radius=0.095, height=0.22, guard_posts=4,
            base_mat="frame", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_warm",
        )
    # 5. Vending unit & cafe counter Tier-3 upgrade: recessed MFD bezels, keypads, breaker panel & cooling fins
    t3.add_recessed_mfd_bezel_screen(
        a, center=(-10.4, -1.04, 1.62), width=0.92, height=0.68, depth=0.085,
        tile=ui_regions[0], hood_depth=0.055, bezel_mat="frame", recess_mat="dark", key_mat="ceramic", led_mat="emi_cyan",
    )
    t3.add_keypad_access_terminal(
        a, center=(-10.4, -1.05, 0.96), width=0.22, height=0.30, depth=0.055,
        housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_green",
    )
    t3.add_cooling_fin_heatsink_block(
        a, center=(-9.72, -0.65, 1.56), width=0.52, depth=0.10, height=0.44, fin_count=12,
        rot=(0.0, 0.0, math.pi * 0.5), fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
    )
    t3.add_recessed_mfd_bezel_screen(
        a, center=(8.8, -2.20, 0.80), width=1.24, height=0.52, depth=0.075,
        tile=ui_regions[1], hood_depth=0.045, bezel_mat="brass", recess_mat="dark", key_mat="ceramic", led_mat="emi_warm",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-5.8, -0.70, 1.48), width=0.36, height=0.26, depth=0.048, cols=4, rows=2,
        panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_cyan",
    )
    t3.add_cable_gland_junction_box(
        a, center=(5.8, -0.70, 1.48), width=0.28, height=0.22, depth=0.10, glands_bottom=3, glands_side=1,
        box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
    )
    # 6. Roof cornice coping drip trim & vertical pier rivet splice seams
    t3.add_architectural_coping_drip_trim(
        a, center=(0.0, -0.35, 6.86), length=23.6, width=0.58, height=0.12, joints=5,
        coping_mat="ceramic", trim_mat="gunmetal", drip_mat="dark", cleat_mat="chrome",
    )
    for sx in (-11.6, 11.6):
        t3.add_rivet_seam_strip(
            a, p0=(sx, -0.72, 0.45), p1=(sx, -0.72, 6.20),
            width=0.068, thick=0.012, pitch=0.22, up=(0.0, -1.0, 0.0),
            strip_mat="brass", groove_mat="dark", rivet_mat="chrome",
        )

    return b.finish(collection=collection)


# ===========================================================================
# 9. `urb_grand_civic_stairs_16m` — 16m Wide Terraced Stairway (+8m Rise) & Ramp
# ===========================================================================
def build_urb_grand_civic_stairs_16m(mats: dict[str, bpy.types.Material], collection=None) -> bpy.types.Object:
    b = UrbanStreetBuilder("urb_grand_civic_stairs_16m", mats)
    # Massive -8m concrete foundation base spanning full 16m × 20m footprint (Y = -10..+10m)
    # Rises cleanly from Z = 0.0m (south, Y = -10m) to Z = +8.0m (north, Y = +10m)!
    b.add_box("mega", "urb_retaining_concrete", (0.0, 0.0, -4.05), (16.0, 20.0, 8.1))

    # Solid concrete support core strictly beneath the mid-landing (Y in [-2.4, +1.8]) and upper deck
    # (Y in [+9.0, +10.0]) — NEVER protruding forward over the stepped granite stair flights!
    b.add_box("mega", "urb_retaining_concrete", (-2.2, -0.3, 1.9), (9.8, 4.2, 3.8))
    b.add_box("mega", "urb_retaining_concrete", (-2.2, +9.5, 3.9), (9.8, 1.0, 7.8))

    # Lower Flight: 20 crisp granite steps (Y = -9.6 -> -2.4, Z = 0.0 -> 4.0m)
    n_steps = 20
    for i in range(n_steps):
        z_top = (i + 1) * (4.0 / n_steps)
        y_front = -9.6 + i * (7.2 / n_steps)
        step_d = 7.2 / n_steps + 0.08
        b.add_box("shell", "urb_curb_stone", (-2.2, y_front + 0.5 * step_d, 0.5 * z_top), (9.8, step_d, z_top))
        if i % 2 == 0:
            b.add_box("raw", "urb_emi_warm_lamp", (-2.2, y_front - 0.01, z_top - 0.05), (9.4, 0.05, 0.05))

    # Intermediate Panoramic Landing Terrace (Y = -2.4 -> +1.8, Z = +4.0m)
    b.add_box("shell", "urb_sidewalk_granite", (-2.2, -0.30, 3.88), (10.0, 4.25, 0.26))
    b.add_box("raw", "urb_terrazzo_dark", (-2.2, -0.30, 4.02), (8.4, 2.6, 0.02))

    # Upper Flight: 20 crisp granite steps (Y = +1.8 -> +9.0, Z = +4.0 -> +8.0m, solid down to Z=0!)
    for i in range(n_steps):
        z_top = 4.0 + (i + 1) * (4.0 / n_steps)
        y_front = +1.8 + i * (7.2 / n_steps)
        step_d = 7.2 / n_steps + 0.08
        b.add_box("shell", "urb_curb_stone", (-2.2, y_front + 0.5 * step_d, 0.5 * z_top), (9.8, step_d, z_top))
        if i % 2 == 0:
            b.add_box("raw", "urb_emi_warm_lamp", (-2.2, y_front - 0.01, z_top - 0.05), (9.4, 0.05, 0.05))

    # Upper Terrace Deck Apron (Y = +9.0 -> +10.0, Z = +8.0m)
    b.add_box("shell", "urb_sidewalk_granite", (-2.2, +9.50, 7.86), (10.0, 1.15, 0.28))

    # Triple Brushed Champagne-Gold & Slate-Titanium Handrails (Left, Center, Right of stairs)
    for hx in (-6.95, -2.20, +2.55):
        # Lower flight sloped rail + stanchions
        b.add_pipe("frame", "urb_champagne_gold", (hx, -9.6, 1.05), (hx, -2.4, 5.05), 0.045, segments=8)
        b.add_pipe("frame", "urb_slate_titanium", (hx, -9.6, 0.65), (hx, -2.4, 4.65), 0.032, segments=8)
        for t in (0.0, 0.33, 0.66, 1.0):
            b.add_pipe("frame", "urb_slate_titanium", (hx, -9.6 + 7.2 * t, 4.0 * t), (hx, -9.6 + 7.2 * t, 4.0 * t + 1.05), 0.038, segments=8)
        # Upper flight sloped rail + stanchions
        b.add_pipe("frame", "urb_champagne_gold", (hx, +1.8, 5.05), (hx, +9.2, 9.05), 0.045, segments=8)
        b.add_pipe("frame", "urb_slate_titanium", (hx, +1.8, 4.65), (hx, +9.2, 8.65), 0.032, segments=8)
        for t in (0.0, 0.33, 0.66, 1.0):
            b.add_pipe("frame", "urb_slate_titanium", (hx, +1.8 + 7.2 * t, 4.0 + 4.0 * t), (hx, +1.8 + 7.2 * t, 5.05 + 4.0 * t), 0.038, segments=8)

    # Integrated 4.0m Wide Sloped Pedestrian/Cargo Accessibility Ramp alongside the stairs (X in [+3.2, +7.2])!
    ramp_rings = []
    terrazzo_rings = []
    for k in range(11):
        t = k / 10.0
        yk = -10.0 + 20.0 * t
        zk = 8.0 * t
        ramp_rings.append([(+3.1, yk, -0.2), (+7.3, yk, -0.2), (+7.3, yk, zk), (+3.1, yk, zk)])
        terrazzo_rings.append([(+3.45, yk, zk), (+6.95, yk, zk), (+6.95, yk, zk + 0.06), (+3.45, yk, zk + 0.06)])
    b.add_loft("mega", "urb_retaining_concrete", ramp_rings)
    b.add_loft("raw", "urb_terrazzo_dark", terrazzo_rings)
    # Ramp handrails + glowing guide light strips + amber tactile ramp landings
    for rx in (+3.30, +7.10):
        b.add_pipe("frame", "urb_champagne_gold", (rx, -9.8, 1.05), (rx, +9.8, 9.05), 0.045, segments=8)
        b.add_pipe("raw", "urb_emi_cyan", (rx, -9.6, 0.25), (rx, +9.6, 8.25), 0.035, segments=6)
        for k in range(6):
            tk = k / 5.0
            b.add_pipe("frame", "urb_slate_titanium", (rx, -9.8 + 19.6 * tk, 8.0 * tk), (rx, -9.8 + 19.6 * tk, 8.0 * tk + 1.05), 0.038, segments=8)
    b.add_box("frame", "urb_champagne_gold", (+5.2, -9.55, 0.06), (3.4, 0.65, 0.03))
    b.add_box("frame", "urb_champagne_gold", (+5.2, +9.55, 8.06), (3.4, 0.65, 0.03))

    # Stepped Battered Concrete Flanking Retaining Cheek Walls (X = -7.6m and X = +7.6m) w/ Terraced Planters!
    for sx, cx in ((-1.0, -7.60), (+1.0, +7.60)):
        cheek = [
            [(cx - 0.45, -10.0, 0.0), (cx + 0.45, -10.0, 0.0), (cx + 0.45, -10.0, 1.6), (cx - 0.45, -10.0, 1.6)],
            [(cx - 0.45, +10.0, 0.0), (cx + 0.45, +10.0, 0.0), (cx + 0.45, +10.0, 9.4), (cx - 0.45, +10.0, 9.4)],
        ]
        b.add_loft("mega", "urb_retaining_concrete", cheek)
        # Stairhead & stairfoot glowing civic pillar lamps
        b.add_streetlamp_single(cx, -9.2, 1.6, height=4.2, arm_y=0.6, rot_z=0.0 if sx < 0 else 180.0)
        b.add_streetlamp_single(cx, +9.2, 9.2, height=4.2, arm_y=0.6, rot_z=0.0 if sx < 0 else 180.0)
    # Terraced stone planter box separating stairs and ramp at mid-landing
    b.add_curbed_planter(+2.85, -0.30, 4.02, 0.72, 3.8, tree=False)

    # Wave 6F Tier-3 Grand Civic Stairs & Working Utility Detail (Hero >= 35k tris, all 40 steps & ramp 100% open)
    a = t3.Tier3Adapter(b, palette=_URB_T3_PALETTE)
    # 1. Flush grated drainage trenches at stairfoot, mid-landing, and upper deck apron
    t3.add_grated_trench_frame(
        a, center=(-2.2, -9.80, -0.01), length=9.40, width=0.34, depth=0.07, bar_pitch=0.14,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    t3.add_grated_trench_frame(
        a, center=(-2.2, -2.05, 4.00), length=9.40, width=0.34, depth=0.07, bar_pitch=0.14,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    t3.add_grated_trench_frame(
        a, center=(+5.2, -9.78, 0.01), length=3.40, width=0.34, depth=0.07, bar_pitch=0.14,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    # 2. Handrail stanchion machined anchor flanges along stairs and accessibility ramp
    for hx in (-6.95, -2.20, +2.55):
        for hy, hz in ((-9.6, 0.0), (-2.4, 4.0), (+1.8, 4.0), (+9.2, 8.0)):
            t3.add_machined_anchor_flange(
                a, center=(hx, hy, hz), outer_r=0.13, inner_r=0.055, height=0.045,
                bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
    for rx in (+3.30, +7.10):
        for ry, rz in ((-9.8, 0.0), (0.0, 4.0), (+9.8, 8.0)):
            t3.add_machined_anchor_flange(
                a, center=(rx, ry, rz), outer_r=0.13, inner_r=0.055, height=0.045,
                bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
    # 3. Flanking cheek wall recessed bolt plates, NEMA lamp junction boxes, weep vents & Fresnel wayfinding beacons
    for sx, cx in ((-1.0, -7.60), (+1.0, +7.60)):
        for cy, cz in ((-6.0, 1.4), (0.0, 3.2), (+6.0, 5.2)):
            t3.add_recessed_hex_bolt_plate(
                a, center=(cx + sx * 0.44, cy, cz), width=0.82, height=0.62, thick=0.036,
                cols=3, rows=2, bolt_r=0.020, rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0),
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
        t3.add_angled_louver_vent_grille(
            a, center=(cx + sx * 0.44, 0.0, -2.0), width=1.80, height=0.72, depth=0.12,
            blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
        t3.add_cable_gland_junction_box(
            a, center=(cx, -8.55, 2.25), width=0.28, height=0.24, depth=0.10, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, 0.0), box_mat="gunmetal", lid_mat="frame", led_mat="emi_amber",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(cx, -9.82, 1.66), radius=0.09, height=0.16,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    # 4. Mid-landing cantilevered bullnose resting bench along west cheek wall (clear of stair tread flow)
    t3.add_bullnose_slat_bench_deck(
        a, center=(-6.45, -0.30, 4.46), length=0.62, depth=3.20, thick=0.072, slat_count=5,
        rot=(0.0, 0.0, math.pi * 0.5), slat_mat="wood", rail_mat="gunmetal", bolt_mat="chrome", spacer_mat="dark",
    )

    return b.finish(collection=collection)


# ===========================================================================
# 10. `urb_pedestrian_skywalk_24m` — 24m Enclosed Glass & Titanium Skybridge
# ===========================================================================
def build_urb_pedestrian_skywalk_24m(mats: dict[str, bpy.types.Material], collection=None) -> bpy.types.Object:
    b = UrbanStreetBuilder("urb_pedestrian_skywalk_24m", mats)
    # Sculpted chamfered structural underside box-girder (Z = -1.15 .. 0.0m)
    girder = [
        [(-12.0, -1.9, -1.15), (-12.0, +1.9, -1.15), (-12.0, +2.65, 0.0), (-12.0, -2.65, 0.0)],
        [(+12.0, -1.9, -1.15), (+12.0, +1.9, -1.15), (+12.0, +2.65, 0.0), (+12.0, -2.65, 0.0)],
    ]
    b.add_loft("shell", "urb_slate_titanium", girder)
    # Underside warm architectural uplight channels & structural cross-ribs
    for sy in (-1.55, +1.55):
        b.add_box("raw", "urb_emi_warm_lamp", (0.0, sy, -1.18), (23.2, 0.14, 0.06))
    for rx in range(-10, 11, 4):
        b.add_box("frame", "urb_gunmetal_mech", (float(rx), 0.0, -0.62), (0.32, 4.6, 0.95))

    # Walkable dark terrazzo interior floor deck (Z = 0.0m, 4.4m clear interior width)
    b.add_box("shell", "urb_terrazzo_dark", (0.0, 0.0, 0.04), (24.0, 4.5, 0.12))
    for sy in (-2.05, +2.05):
        b.add_box("raw", "urb_emi_cyan", (0.0, sy, 0.11), (23.6, 0.08, 0.04))
        b.add_pipe("frame", "urb_champagne_gold", (-11.8, sy, 1.05), (+11.8, sy, 1.05), 0.042, segments=8)

    # 9 Rhythmic Arched Titanium Portal Ribs + Floor-to-Ceiling Panoramic Glass Enclosure!
    for i in range(9):
        rx = -12.0 + i * 3.0
        for sgn in (-1.0, 1.0):
            b.add_box("frame", "urb_slate_titanium", (rx, sgn * 2.48, 1.75), (0.28, 0.34, 3.5))
            b.add_box("frame", "urb_limestone_trim", (rx, sgn * 2.66, 1.75), (0.16, 0.14, 3.3))
        b.add_box("frame", "urb_slate_titanium", (rx, 0.0, 3.62), (0.28, 5.25, 0.30))
        b.add_box("raw", "urb_emi_warm_lamp", (rx, 0.0, 3.44), (0.12, 3.8, 0.06))

    # Longitudinal roof fascia spine + opaque dark-anodized architectural side spandrels & louvered sky-roof bays (ZERO glass!)
    b.add_box("shell", "urb_limestone_trim", (0.0, 0.0, 3.82), (24.0, 2.2, 0.24))
    for sgn in (-1.0, 1.0):
        # Lower opaque architectural knee-wall spandrel (Z = 0.12 .. 1.05m) + upper opaque sunshade transom (Z = 2.95 .. 3.50m)
        # Leaves scenic open-air framed panoramic viewing apertures at eye level while keeping ZERO translucent glass!
        b.add_box("frame", "urb_obsidian_cavity", (0.0, sgn * 2.38, 0.58), (23.8, 0.08, 0.92))
        b.add_box("frame", "urb_obsidian_cavity", (0.0, sgn * 2.38, 3.22), (23.8, 0.08, 0.52))
        b.add_box("frame", "urb_obsidian_cavity", (0.0, sgn * 1.68, 3.68), (23.8, 1.35, 0.08))
        b.add_box("frame", "urb_champagne_gold", (0.0, sgn * 2.58, 3.55), (24.0, 0.14, 0.14))

    # Crisp 2K `scifi_signage_atlas` transit signage bands along outer skywalk flanks!
    for sgn, face in ((-1.0, "-Y"), (+1.0, "+Y")):
        b.add_box("frame", "urb_gunmetal_mech", (0.0, sgn * 2.64, -0.35), (6.4, 0.18, 0.92))
        b.add_atlas_quad((0.0, sgn * 2.75, -0.35), 6.0, 0.76, atlas="signage", region="sector_07_transit", facing=face)

    # Wave 6F Tier-3 Skywalk Structural Trusses, Conduits & Transit Details (Hero >= 35k tris, 4.4m walkable deck 100% clear!)
    a = t3.Tier3Adapter(b, palette=_URB_T3_PALETTE)
    for sgn in (-1.0, 1.0):
        # 1. Underside braided utility cable looms & flanged HVAC pipe manifolds slung cleanly under girder
        t3.add_braided_hose_loom(
            a, p0=(-11.2, sgn * 1.15, -1.08), p1=(-3.8, sgn * 1.15, -1.16),
            p2=(+3.8, sgn * 1.15, -1.16), p3=(11.2, sgn * 1.15, -1.08),
            radius=0.055, strands=3, n_clamps=6, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(0.0, sgn * 1.72, -0.82), pipe_r=0.10, bend_r=0.26, angle_deg=90.0, bolt_count=6,
            rot=(0.0, 0.0, -math.pi * 0.5 if sgn < 0 else math.pi * 0.5),
            pipe_mat="gunmetal", flange_mat="frame", gasket_mat="dark", bolt_mat="chrome",
        )
        # 2. Structural portal-rib gusset brackets & machined base anchor flanges (tucked against Y=±2.42m ribs!)
        for rx in (-9.0, -3.0, +3.0, +9.0):
            t3.add_gusset_bracket_rib(
                a, center=(rx, sgn * 2.26, 3.18), length=0.44, height=0.42, thick=0.042, flange_w=0.12,
                lightening_holes=2, rot=(0.0, 0.0, math.pi * 0.5 if sgn < 0 else -math.pi * 0.5),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
            t3.add_machined_anchor_flange(
                a, center=(rx, sgn * 2.48, 0.12), outer_r=0.18, inner_r=0.09, height=0.055,
                bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
            t3.add_recessed_hex_bolt_plate(
                a, center=(rx, sgn * 2.66, 0.58), width=0.38, height=0.32, thick=0.022,
                cols=2, rows=2, bolt_r=0.014, rot=(math.pi * 0.5 if sgn < 0 else -math.pi * 0.5, 0.0, 0.0),
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
        # 3. Exterior coping drip trims along roof eaves & angled exhaust louvers on underside fascia
        t3.add_architectural_coping_drip_trim(
            a, center=(0.0, sgn * 2.52, 3.72), length=23.6, width=0.26, height=0.08, joints=7,
            coping_mat="frame", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
        )
        for lx in (-6.0, +6.0):
            t3.add_angled_louver_vent_grille(
                a, center=(lx, sgn * 2.55, -0.45), width=1.40, height=0.48, depth=0.09,
                blade_count=5, angle_deg=26.0, rot=(0.0, 0.0, 0.0 if sgn < 0 else math.pi),
                frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
            )
        # 4. Recessed wall-mounted transit MFD & NEMA junction box at portal mid-span (flush with side spandrel)
        t3.add_recessed_mfd_bezel_screen(
            a, center=(0.0, sgn * 2.34, 1.55), width=0.86, height=0.56, depth=0.065,
            tile="flight_departures", hood_depth=0.035, rot=(0.0, 0.0, math.pi if sgn < 0 else 0.0),
            bezel_mat="frame", recess_mat="dark", key_mat="ceramic", led_mat="emi_cyan",
        )
        t3.add_cable_gland_junction_box(
            a, center=(6.0, sgn * 2.34, 0.65), width=0.26, height=0.22, depth=0.09, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, math.pi if sgn < 0 else 0.0), box_mat="gunmetal", lid_mat="frame", led_mat="emi_amber",
        )
    # 5. Flush entry threshold drainage grates at X = ±11.6m
    for ex in (-11.6, +11.6):
        t3.add_grated_trench_frame(
            a, center=(ex, 0.0, 0.095), length=0.42, width=3.90, depth=0.06, bar_pitch=0.13,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )

    return b.finish(collection=collection)


# ===========================================================================
# 11. `urb_harbor_promenade_quay_48m` — 48m Tiered Waterfront Seawall & Boardwalk
# ===========================================================================
def build_urb_harbor_promenade_quay_48m(mats: dict[str, bpy.types.Material], collection=None) -> bpy.types.Object:
    b = UrbanStreetBuilder("urb_harbor_promenade_quay_48m", mats)
    # Faces bay water toward -Y (Y = -12m), joins city avenues toward +Y (Y = +12m)!
    # Lower concrete seawall plunging to Z = -10.0m underwater; lower docking apron at Z = +0.50m
    b.add_box("mega", "urb_retaining_concrete", (0.0, -8.25, -4.75), (48.0, 7.6, 10.5))
    b.add_box("shell", "urb_curb_stone", (0.0, -11.75, 0.42), (48.0, 0.56, 0.34))

    # Heavy marine dock bumper fenders, mooring bollards & cyan docking guide lights along waterline!
    for fx in range(-21, 22, 6):
        b.add_box("shell", "urb_rubber_fender", (float(fx), -12.15, -0.55), (1.35, 0.44, 1.85))
        b.add_prism("frame", "urb_gunmetal_mech", (float(fx) + 3.0, -11.15, 0.85), 0.24, 0.20, 0.72, segments=10)
        b.add_prism("detail", "urb_champagne_gold", (float(fx) + 3.0, -11.15, 1.24), 0.30, 0.28, 0.14, segments=10)
    b.add_box("raw", "urb_emi_cyan", (0.0, -11.98, 0.48), (47.2, 0.10, 0.12))

    # Upper Tier Seawall Retaining Riser (Y in [-4.5, +12.0], top boardwalk Z = +3.20m)
    # Split around central 12m wide recessed waterfront civic stairs (X in [-6.0, +6.0])!
    b.add_box("mega", "urb_retaining_concrete", (-15.0, +3.75, -3.45), (18.0, 16.5, 13.1))
    b.add_box("mega", "urb_retaining_concrete", (+15.0, +3.75, -3.45), (18.0, 16.5, 13.1))
    b.add_box("mega", "urb_retaining_concrete", (0.0, +6.25, -3.45), (12.2, 11.5, 13.1))
    # Upper boardwalk honed granite & dark terrazzo deck (Z = +3.20m)
    b.add_box("shell", "urb_sidewalk_granite", (-15.0, +3.75, 3.08), (18.0, 16.5, 0.26))
    b.add_box("shell", "urb_sidewalk_granite", (+15.0, +3.75, 3.08), (18.0, 16.5, 0.26))
    b.add_box("shell", "urb_sidewalk_granite", (0.0, +6.25, 3.08), (12.2, 11.5, 0.26))
    b.add_box("raw", "urb_terrazzo_dark", (0.0, +4.20, 3.22), (47.6, 3.2, 0.02))
    b.add_box("raw", "urb_emi_warm_lamp", (-15.0, -4.40, 3.22), (17.6, 0.14, 0.04))
    b.add_box("raw", "urb_emi_warm_lamp", (+15.0, -4.40, 3.22), (17.6, 0.14, 0.04))

    # Wide Recessed Central Waterfront Civic Stairs (12m wide, 14 steps from Z = +0.50m -> +3.20m!)
    n_st = 14
    for i in range(n_st):
        z_t = 0.50 + (i + 1) * (2.70 / n_st)
        y_f = -4.5 + i * (5.0 / n_st)
        b.add_box("shell", "urb_curb_stone", (0.0, y_f + 0.24, 0.50 + 0.5 * (z_t - 0.50)), (11.8, 0.48, z_t - 0.50))
        if i % 2 == 0:
            b.add_box("raw", "urb_emi_warm_lamp", (0.0, y_f + 0.02, z_t - 0.04), (11.2, 0.04, 0.04))
    for hx in (-5.7, 0.0, +5.7):
        b.add_pipe("frame", "urb_champagne_gold", (hx, -4.4, 1.50), (hx, +0.5, 4.20), 0.045, segments=8)

    # Upper Bayfront Opaque Obsidian & Titanium Balustrade Railings (flanking central stairs, ZERO glass!)
    for x0, x1 in ((-24.0, -6.2), (+6.2, +24.0)):
        cx = 0.5 * (x0 + x1)
        w = x1 - x0
        b.add_box("frame", "urb_slate_titanium", (cx, -4.32, 3.30), (w, 0.22, 0.18))
        b.add_box("frame", "urb_obsidian_cavity", (cx, -4.32, 3.82), (w - 0.2, 0.06, 0.92))
        b.add_pipe("frame", "urb_champagne_gold", (x0, -4.32, 4.30), (x1, -4.32, 4.30), 0.042, segments=8)
        for px in range(int(x0) + 1, int(x1), 3):
            b.add_box("frame", "urb_slate_titanium", (float(px), -4.32, 3.80), (0.10, 0.12, 1.05))

    # 4 Arched Waterfront Promenade Streetlamps + Curbed Coastal Planter Trees + Stone Benches
    for lx in (-19.0, -7.5, +7.5, +19.0):
        b.add_streetlamp_single(lx, -3.55, 3.20, height=5.8, arm_y=+1.55, rot_z=0.0)
    for px in (-14.0, +14.0):
        b.add_curbed_planter(px, -0.80, 3.20, 4.4, 2.2, tree=True)
        # Sculpted limestone promenade bench facing the bay
        b.add_box("shell", "urb_curb_stone", (px, -2.55, 3.58), (3.4, 0.72, 0.46))

    # Wave 6F Tier-3 Working Marine Seawall, Quay Mooring Hardware & Boardwalk Detail (Hero >= 35k tris, stairs & quay clear!)
    a = t3.Tier3Adapter(b, palette=_URB_T3_PALETTE)
    # 1. Heavy marine mooring tie-down D-rings & bolted bollard anchor flanges along lower quay apron
    for fx in (-18.0, -12.0, -6.0, 0.0, 6.0, 12.0, 18.0):
        t3.add_tie_down_d_ring_recess(
            a, center=(fx, -10.85, 0.56), size=0.52, depth=0.06, ring_r=0.15,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
        )
        t3.add_machined_anchor_flange(
            a, center=(fx + 3.0 if fx < 18.0 else -21.0, -11.15, 0.56), outer_r=0.38, inner_r=0.22, height=0.09,
            bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
    # 2. Seawall concrete face bolted tieback plates, shore-power pipe elbows & drainage sluice louvers
    for sx in (-20.0, -10.0, 10.0, 20.0):
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx, -4.52, 1.85), width=1.10, height=0.80, thick=0.045,
            cols=3, rows=2, bolt_r=0.022, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx + 2.2, -4.55, 1.40), pipe_r=0.14, bend_r=0.32, angle_deg=90.0, bolt_count=6,
            rot=(0.0, 0.0, -math.pi * 0.5), pipe_mat="gunmetal", flange_mat="frame", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_angled_louver_vent_grille(
            a, center=(sx - 2.2, -4.52, 1.65), width=1.30, height=0.62, depth=0.11,
            blade_count=5, angle_deg=26.0, rot=(0.0, 0.0, 0.0),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
    # 3. Upper promenade cedar bench decks, storm-drain trenches, balustrade coping & shore-power NEMA boxes
    for px in (-14.0, 14.0):
        t3.add_bullnose_slat_bench_deck(
            a, center=(px, -2.55, 3.84), length=3.40, depth=0.72, thick=0.075, slat_count=5,
            slat_mat="wood", rail_mat="gunmetal", bolt_mat="chrome", spacer_mat="dark",
        )
        t3.add_grated_trench_frame(
            a, center=(px, +8.5, 3.20), length=4.20, width=0.46, depth=0.08, bar_pitch=0.14,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
        t3.add_cable_gland_junction_box(
            a, center=(px, -4.18, 3.55), width=0.34, height=0.28, depth=0.12, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, math.pi), box_mat="gunmetal", lid_mat="frame", led_mat="emi_cyan",
        )
    for x_mid in (-15.1, +15.1):
        t3.add_architectural_coping_drip_trim(
            a, center=(x_mid, -4.32, 3.24), length=17.4, width=0.44, height=0.08, joints=5,
            coping_mat="concrete", trim_mat="frame", drip_mat="dark", cleat_mat="chrome",
        )
    # 4. Harbor navigation Fresnel warning beacons flanking the central stairhead & lower dock ends
    for bx in (-6.2, +6.2):
        t3.add_fresnel_strobe_beacon(
            a, center=(bx, -4.32, 4.38), radius=0.10, height=0.18,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_cyan",
        )
    for bx in (-23.2, +23.2):
        t3.add_fresnel_strobe_beacon(
            a, center=(bx, -11.55, 0.62), radius=0.11, height=0.20,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )

    return b.finish(collection=collection)


# ===========================================================================
# 12. `urb_dense_midrise_row_48m` — 48m Shoulder-to-Shoulder Continuous Mid-Rise City Row
# ===========================================================================
def build_urb_dense_midrise_row_48m(mats: dict[str, bpy.types.Material], collection=None) -> bpy.types.Object:
    """3 unified Arden slate-and-limestone mid-rise buildings seamlessly joined over a
    continuous 48m ground-floor illuminated shopfront arcade & -12m battered retaining plinth.
    Built specifically so Ring 2 & Ring 3 form 100% continuous dense urban canyons (ZERO village-on-grass!)."""
    b = UrbanStreetBuilder("urb_dense_midrise_row_48m", mats)

    # Continuous 48m × 26m paved block plinth w/ -12m deep battered concrete retaining skirt!
    ring_b = [(-24.6, -13.6, -12.0), (+24.6, -13.6, -12.0), (+24.6, +13.6, -12.0), (-24.6, +13.6, -12.0)]
    ring_t = [(-24.0, -13.0, +0.04), (+24.0, -13.0, +0.04), (+24.0, +13.0, +0.04), (-24.0, +13.0, +0.04)]
    b.add_loft("mega", "urb_retaining_concrete", [ring_b, ring_t])
    b.add_box("shell", "urb_sidewalk_granite", (0.0, 0.0, 0.11), (48.0, 26.0, 0.22))
    b.add_box("shell", "urb_curb_stone", (0.0, -12.84, 0.12), (48.0, 0.32, 0.24))
    b.add_box("raw", "urb_terrazzo_dark", (0.0, -11.10, 0.23), (47.4, 1.25, 0.02))

    # Continuous 48m Ground-Floor Commercial Shopfront Arcade (front faces -Y, sidewalk Y in [-13.0, -9.4])
    # Leaves a recessed 3.4m wide arched pedestrian pass-through alley portal at X in [+6.2, +9.6]!
    b.add_box("shell", "urb_slate_titanium", (0.0, -10.45, 4.75), (48.0, 2.55, 0.26))
    b.add_box("frame", "urb_champagne_gold", (0.0, -11.72, 4.75), (48.0, 0.12, 0.28))
    b.add_box("raw", "urb_emi_warm_lamp", (0.0, -10.55, 4.58), (46.8, 0.30, 0.06))

    # Shopfront bays on ground floor (Z = 0.22 .. 4.9m) — 7 DISTINCT signage plates + varied awnings & accents!
    shop_centers = [-20.4, -14.8, -9.2, -3.6, +2.2, +13.4, +19.8]
    sign_list = [
        "sector_07_transit",
        "mag_lock_deck",
        "hangar_bay_01",
        "airlock_pressurized",
        "deep_core_bore",
        "hydro_dome_a",
        "restricted_access",
    ]
    row_awnings = ["urb_awning_fabric", "urb_awning_terracotta", "urb_awning_ivory"]
    row_accents = ["urb_emi_warm_lamp", "urb_emi_cyan", "urb_emi_amber", "urb_emi_emerald"]
    for idx, sx in enumerate(shop_centers):
        w_bay = 5.0 if sx < 6.0 else 5.6
        b.add_box("raw", "urb_shop_interior_glow", (sx, -7.8, 2.35), (w_bay - 0.5, 0.18, 3.8))
        b.add_box("frame", "urb_obsidian_cavity", (sx, -9.15, 2.35), (w_bay - 0.3, 0.08, 3.85))
        b.add_box("frame", "urb_slate_titanium", (sx, -9.22, 0.42), (w_bay, 0.24, 0.42))
        b.add_box("frame", "urb_slate_titanium", (sx - w_bay * 0.24, -9.22, 2.35), (0.14, 0.20, 3.80))
        b.add_box("frame", "urb_slate_titanium", (sx + w_bay * 0.24, -9.22, 2.35), (0.14, 0.20, 3.80))
        b.add_box("frame", "urb_gunmetal_mech", (sx, -9.35, 5.45), (w_bay - 0.4, 0.28, 0.96))
        b.add_atlas_quad((sx, -9.52, 5.45), w_bay - 0.7, 0.78, atlas="signage", region=sign_list[idx % len(sign_list)], facing="-Y")
        b.add_box("raw", row_accents[idx % 4], (sx, -11.62, 4.62), (w_bay - 0.4, 0.10, 0.06))
        if idx % 2 == 1:
            b.add_box("shell", row_awnings[idx % 3], (sx, -10.35, 4.10), (w_bay - 0.6, 1.85, 0.10), rot_deg=(-15.0, 0.0, 0.0))
    # Recessed dark basalt pass-through alley portal lining at X = +7.9m (Z = 0.22..5.0m)
    b.add_box("shell", "urb_terrazzo_dark", (+7.9, +1.5, 0.15), (3.4, 21.5, 0.18))
    b.add_box("raw", "urb_emi_amber", (+7.9, -8.9, 4.55), (2.8, 0.18, 0.12))

    # Sidewalk streetlamps, storm drains & bollards along the 48m urban frontage!
    for lx in (-18.0, -2.0, +16.0):
        b.add_streetlamp_single(lx, -12.15, 0.22, height=5.8, arm_y=-1.45, rot_z=0.0)
    for bx in range(-21, 22, 6):
        b.add_bollard(float(bx), -12.45, 0.22, cyan=(bx % 12 == 0))
    b.add_storm_drain(-12.0, -12.60, 0.20)
    b.add_storm_drain(+12.0, -12.60, 0.20)

    # --- BUILDING A (West: X in [-23.8, -8.2], 15.6m wide × 20m deep × 31m tall) ---
    # Warm Arden pearl-limestone commercial mid-rise w/ vertical pilasters & stepped penthouse!
    b.add_box("mega", "urb_limestone_facade", (-16.0, +1.2, 13.8), (15.6, 20.4, 27.2))
    b.add_box("raw", "urb_obsidian_glaze", (-16.0, +1.2, 16.0), (13.4, 21.1, 19.8))
    b.add_box("raw", "urb_obsidian_glaze", (-16.0, +1.2, 16.0), (16.3, 14.5, 19.8))
    for px in (-23.2, -19.6, -16.0, -12.4, -8.8):
        b.add_box("shell", "urb_limestone_trim", (px, -9.15, 16.4), (1.15, 0.95, 22.8))
    for hz in (11.5, 17.5, 23.5, 27.6):
        b.add_box("shell", "urb_limestone_trim", (-16.0, +1.2, hz), (16.5, 21.4, 0.95))
    # Stepped rooftop penthouse & HVAC mechanical deck
    b.add_box("mega", "urb_slate_titanium", (-16.0, +2.4, 29.8), (11.2, 13.5, 4.4))
    b.add_box("raw", "urb_emi_warm_lamp", (-16.0, -4.5, 27.9), (12.6, 0.25, 0.25))
    b.add_box("frame", "urb_gunmetal_mech", (-18.5, -5.2, 28.8), (3.4, 2.2, 1.8))

    # --- BUILDING B (Center Hero: X in [-8.2, +6.2], 14.4m wide × 21.2m deep × 44m tall) ---
    # Tall brushed slate-titanium & limestone tower w/ recessed mechanical sky-band & hooded crown!
    b.add_box("mega", "urb_slate_titanium", (-1.0, +1.4, 20.0), (14.4, 21.2, 39.6))
    b.add_box("raw", "urb_obsidian_glaze", (-1.0, +1.4, 21.5), (12.2, 21.9, 31.5))
    for sx in (-7.6, +5.6):
        b.add_box("shell", "urb_limestone_facade", (sx, +1.4, 21.5), (1.9, 22.2, 38.8))
    # Dark recessed mechanical sky-band at Z = 23m
    b.add_box("frame", "urb_gunmetal_mech", (-1.0, +1.4, 23.0), (14.8, 21.8, 2.2))
    # Chamfered crown hood & glowing cyan architectural crest + rooftop comms spire
    b.add_box("mega", "urb_limestone_trim", (-1.0, +1.4, 41.6), (14.8, 21.6, 4.2))
    b.add_box("raw", "urb_emi_cyan", (-1.0, -9.55, 39.8), (12.8, 0.24, 0.34))
    b.add_prism("frame", "urb_slate_titanium", (-1.0, +1.4, 46.8), 0.32, 0.08, 6.8, segments=8)

    # --- BUILDING C (East: X in [+6.2, +23.8], bridges cleanly above the alley portal at Z=5.2..35m!) ---
    # Warm limestone-and-slate corner apartment/commercial block w/ recessed loggia balconies & roof garden!
    b.add_box("mega", "urb_limestone_facade", (+16.7, +1.2, 17.5), (14.2, 20.4, 34.6))
    # Bridge wing over the 3.4m pass-through alley (X in [+6.2, +9.6], Z in [5.4, 29.0])
    b.add_box("mega", "urb_limestone_facade", (+7.9, +1.2, 17.2), (3.8, 19.6, 23.6))
    b.add_box("raw", "urb_obsidian_glaze", (+15.4, +1.2, 19.5), (15.8, 21.1, 25.5))
    b.add_box("raw", "urb_obsidian_glaze", (+16.7, +1.2, 19.5), (14.9, 15.2, 25.5))
    for hz in (10.5, 16.0, 21.5, 27.0, 32.5):
        b.add_box("shell", "urb_slate_titanium", (+15.6, +1.2, hz), (17.8, 21.8, 1.05))
    # Sloped slate-titanium roof crown + manicured rooftop planter terrace
    b.add_box("mega", "urb_slate_titanium", (+16.7, +3.0, 36.2), (12.6, 13.8, 3.4))
    b.add_box("smooth", "urb_planter_foliage", (+16.7, -6.4, 35.4), (10.8, 3.8, 1.4))
    b.add_box("raw", "urb_emi_warm_lamp", (+16.7, -9.4, 34.2), (13.6, 0.24, 0.28))

    # Wave 4B Tier-3 AAA Urban Midrise Sub-Assemblies (Hero >= 35k tris, strictly within [-24.59..24.59, -14.07..13.59, -12..50.2])
    a = t3.Tier3Adapter(b, palette=_URB_T3_PALETTE)
    # 1. Six architectural awning tension struts supporting ground-floor retail awnings
    for ax in (-16.2, -13.4, -5.0, -2.2, 11.8, 15.0):
        t3.add_awning_tension_strut_and_grommet(
            a, p_wall=(ax, -9.25, 4.46), p_edge=(ax, -11.18, 3.86),
            strut_r=0.026, wire_r=0.008, mat="frame", hardware_mat="chrome", grommet_mat="brass", bracket_mat="gunmetal",
        )
    # 2. Five heavy cantilevered structural gusset bracket ribs beneath the 48m arcade rain canopy
    for gx in (-21.8, -11.6, -1.0, 10.6, 21.8):
        t3.add_gusset_bracket_rib(
            a, center=(gx, -9.38, 4.02), length=0.72, height=0.60, thick=0.052, flange_w=0.14,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
    # 3. Four sidewalk open-bar storm drain trenches + 3 streetlamp anchor flanges + 4 Fresnel bollard crowns
    for dx in (-18.0, -6.0, 6.0, 18.0):
        t3.add_grated_trench_frame(
            a, center=(dx, -12.35, 0.215), length=3.20, width=0.42, depth=0.08, bar_pitch=0.13,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
    for lx in (-18.0, -2.0, 16.0):
        t3.add_machined_anchor_flange(
            a, center=(lx, -12.15, 0.22), outer_r=0.34, inner_r=0.20, height=0.085,
            bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
    for bx in (-15.0, -3.0, 3.0, 15.0):
        t3.add_fresnel_strobe_beacon(
            a, center=(bx, -12.45, 1.04), radius=0.095, height=0.22, guard_posts=4,
            base_mat="frame", cage_mat="dark", reflector_mat="chrome",
            emitter_mat="emi_cyan" if abs(bx) < 6.0 else "emi_warm",
        )
    # 4. Ground-floor arcade concierge MFD displays, biometric keypads, breaker panels & junction boxes
    for mx, tile in ((-17.6, "flight_departures"), (0.0, "nav_starchart"), (16.4, "weather_atmo")):
        t3.add_recessed_mfd_bezel_screen(
            a, center=(mx, -9.30, 1.65), width=0.86, height=0.58, depth=0.08,
            tile=tile, hood_depth=0.045, bezel_mat="frame", recess_mat="dark", key_mat="ceramic", led_mat="emi_cyan",
        )
    for kx in (-6.4, 9.8):
        t3.add_keypad_access_terminal(
            a, center=(kx, -9.32, 1.42), width=0.20, height=0.30, depth=0.055,
            housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_green",
        )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(6.1, -9.30, 1.52), width=0.42, height=0.30, depth=0.052, cols=5, rows=2,
        panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
    )
    t3.add_cable_gland_junction_box(
        a, center=(9.6, -9.30, 2.25), width=0.32, height=0.26, depth=0.11, glands_bottom=3, glands_side=1,
        box_mat="frame", lid_mat="gunmetal", led_mat="emi_amber",
    )
    # 5. Mechanical sky-band HVAC louver vents, rooftop chiller heatsinks & flanged rooftop pipe elbows
    for lx in (-4.4, -1.0, 2.4):
        t3.add_angled_louver_vent_grille(
            a, center=(lx, -9.52, 23.0), width=2.40, height=1.35, depth=0.14,
            blade_count=8, angle_deg=28.0, frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
    t3.add_cooling_fin_heatsink_block(
        a, center=(-18.5, -6.35, 28.8), width=2.40, depth=0.26, height=1.20, fin_count=16,
        fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
    )
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(-16.2, -5.2, 29.2), pipe_r=0.12, bend_r=0.34, angle_deg=90.0, bolt_count=8,
        pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    # 6. Arcade canopy coping drip trim & pass-through alley overhead sliding security gate track
    t3.add_architectural_coping_drip_trim(
        a, center=(0.0, -11.52, 4.92), length=47.0, width=0.44, height=0.12, joints=7,
        coping_mat="ceramic", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
    )
    t3.add_sliding_door_track_and_seal(
        a, center=(7.9, -8.85, 4.68), length=3.20, track_w=0.22, track_h=0.12, is_overhead=True,
        track_mat="gunmetal", rail_mat="chrome", seal_mat="rubber", carriage_mat="frame",
    )

    return b.finish(collection=collection)


# ===========================================================================
# 13. `urb_courtyard_block_48m` — 48m × 48m Perimeter Courtyard Block
# ===========================================================================
def build_urb_courtyard_block_48m(mats: dict[str, bpy.types.Material], collection=None) -> bpy.types.Object:
    """48×48m European/sci-fi perimeter courtyard block featuring a hollow central sunken
    pedestrian plaza w/ glazed skylight atrium & stepped 4-7 storey wings (16-36m) so aerial
    roofscapes break up dramatically with sunlit inner courts & cascading terraces."""
    b = UrbanStreetBuilder("urb_courtyard_block_48m", mats)

    # -14m battered concrete retaining skirt + flush 48×48m paved granite deck
    ring_b = [(-25.0, -25.0, -14.0), (+25.0, -25.0, -14.0), (+25.0, +25.0, -14.0), (-25.0, +25.0, -14.0)]
    ring_t = [(-24.0, -24.0, +0.04), (+24.0, -24.0, +0.04), (+24.0, +24.0, +0.04), (-24.0, +24.0, +0.04)]
    b.add_loft("mega", "urb_retaining_concrete", [ring_b, ring_t])
    b.add_box("shell", "urb_sidewalk_granite", (0.0, 0.0, 0.11), (48.0, 48.0, 0.22))
    for sgn in (-1.0, 1.0):
        b.add_box("shell", "urb_curb_stone", (0.0, sgn * 23.75, 0.14), (48.0, 0.50, 0.26))
        b.add_box("shell", "urb_curb_stone", (sgn * 23.75, 0.0, 0.14), (0.50, 47.0, 0.26))

    # --- HOLLOW CENTRAL SUNKEN PEDESTRIAN COURTYARD PLAZA (22m × 22m open interior court!) ---
    b.add_road_paint_strip("urb_terrazzo_dark", 0.0, 0.0, 21.0, 21.0, z_surface=0.22, thickness=0.006)
    b.add_box("shell", "urb_curb_stone", (0.0, 0.0, 0.34), (16.4, 16.4, 0.24))
    b.add_box("shell", "urb_sidewalk_granite", (0.0, 0.0, 0.42), (14.8, 14.8, 0.14))
    # Central Skylight Atrium Pavilion rising cleanly inside the courtyard (8.6×8.6×5.8m, ZERO glass!)
    b.add_box("frame", "urb_slate_titanium", (0.0, 0.0, 1.35), (8.8, 8.8, 1.8))
    b.add_box("raw", "urb_shop_interior_glow", (0.0, 0.0, 1.45), (7.6, 7.6, 1.4))
    b.add_prism("shell", "urb_obsidian_cavity", (0.0, 0.0, 3.65), 6.2, 2.2, 2.9, segments=4, rot_deg=(0.0, 0.0, 45.0))
    for ang_deg in (45.0, 135.0, 225.0, 315.0):
        ar = math.radians(ang_deg)
        b.add_pipe(
            "frame", "urb_champagne_gold",
            (6.1 * math.cos(ar), 6.1 * math.sin(ar), 2.2),
            (1.9 * math.cos(ar), 1.9 * math.sin(ar), 5.1),
            0.12, segments=6,
        )
    b.add_box("raw", "urb_emi_warm_lamp", (0.0, 0.0, 5.15), (2.4, 2.4, 0.16))
    # 4 Manicured Curbed Courtyard Planter Beds & Warm Bollards framing the skylight court
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.add_curbed_planter(sx * 7.8, sy * 7.8, 0.48, 3.8, 3.8, tree=True)
            b.add_bollard(sx * 5.2, sy * 5.2, 0.48, cyan=False)

    # --- STEPPED 4-7 STOREY PERIMETER WINGS (Asymmetric heights break up aerial roofscape!) ---
    # 1. NORTH HERO WING (7 storeys, 34m tall — brushed slate-titanium w/ warm limestone penthouse & terrace)
    b.add_box("mega", "urb_slate_titanium", (0.0, +16.4, 15.8), (44.0, 11.2, 31.2))
    b.add_box("raw", "urb_obsidian_glaze", (0.0, +16.4, 17.5), (39.5, 11.9, 23.0))
    for hz in (9.5, 16.0, 22.5, 29.0, 31.5):
        b.add_box("shell", "urb_limestone_trim", (0.0, +16.4, hz), (44.8, 12.0, 0.95))
    b.add_box("mega", "urb_limestone_facade", (-7.0, +17.2, 34.4), (20.0, 8.6, 5.4))
    b.add_box("raw", "urb_obsidian_glaze", (-7.0, +17.2, 34.6), (17.5, 9.2, 3.2))
    b.add_box("smooth", "urb_planter_foliage", (+11.5, +16.0, 32.6), (14.0, 6.4, 1.4))
    b.add_box("raw", "urb_emi_cyan", (0.0, +22.2, 31.2), (38.0, 0.24, 0.30))

    # 2. WEST WING (5 storeys, 23.5m tall — warm pearl-limestone w/ rhythmic pilasters & roof pergolas)
    b.add_box("mega", "urb_limestone_facade", (-16.6, -1.5, 11.6), (10.8, 25.2, 22.8))
    b.add_box("raw", "urb_obsidian_glaze", (-16.6, -1.5, 13.0), (11.5, 21.5, 16.5))
    for py in (-11.0, -5.0, +1.0, +7.0):
        b.add_box("shell", "urb_limestone_trim", (-22.1, py, 12.0), (0.9, 1.1, 22.0))
    b.add_box("shell", "urb_slate_titanium", (-16.6, -1.5, 23.4), (11.4, 25.8, 1.2))
    b.add_box("smooth", "urb_planter_foliage", (-16.6, +3.0, 24.4), (6.5, 11.0, 1.2))
    b.add_box("frame", "urb_gunmetal_mech", (-16.6, -8.5, 24.8), (5.8, 6.4, 2.0))

    # 3. EAST WING (6 storeys stepped down to 4 storeys, 27.5m -> 18.5m — ivory limestone & slate bands!)
    b.add_box("mega", "urb_limestone_facade", (+16.6, +2.0, 13.4), (10.8, 18.2, 26.4))
    b.add_box("raw", "urb_obsidian_glaze", (+16.6, +2.0, 14.5), (11.5, 15.0, 19.5))
    b.add_box("shell", "urb_slate_titanium", (+16.6, +2.0, 27.0), (11.4, 18.8, 1.3))
    b.add_box("mega", "urb_limestone_trim", (+16.6, -11.5, 9.2), (10.8, 11.2, 18.0))
    b.add_box("raw", "urb_obsidian_glaze", (+16.6, -11.5, 10.2), (11.5, 8.6, 12.0))
    b.add_box("smooth", "urb_planter_foliage", (+16.6, -11.5, 18.8), (7.6, 8.2, 1.2))

    # 4. SOUTH ENTRANCE GALLERY WING (4 storeys, 16.5m tall, bridging cleanly over 8.4m arched courtyard portal!)
    b.add_box("mega", "urb_limestone_facade", (-13.6, -17.2, 8.2), (16.8, 9.6, 16.0))
    b.add_box("mega", "urb_limestone_facade", (+13.6, -17.2, 8.2), (16.8, 9.6, 16.0))
    b.add_box("mega", "urb_limestone_facade", (0.0, -17.2, 11.8), (11.2, 9.6, 9.0))  # Arch bridge above Z=7.3m!
    b.add_box("raw", "urb_obsidian_glaze", (0.0, -17.2, 12.2), (38.0, 10.3, 6.8))
    b.add_box("shell", "urb_slate_titanium", (0.0, -17.2, 16.6), (44.6, 10.2, 1.1))
    b.add_box("raw", "urb_emi_warm_lamp", (0.0, -22.2, 7.2), (10.4, 0.25, 0.18))
    b.add_box("frame", "urb_champagne_gold", (0.0, -22.2, 7.6), (10.8, 0.35, 0.30))

    # Ground-floor varied commercial storefronts flanking the South courtyard archway!
    c_signs = ["airlock_pressurized", "sector_07_transit", "hangar_bay_01", "mag_lock_deck"]
    for idx, sx in enumerate((-18.2, -10.8, +10.8, +18.2)):
        b.add_box("raw", "urb_shop_interior_glow", (sx, -21.2, 2.3), (5.8, 0.18, 3.6))
        b.add_box("frame", "urb_obsidian_cavity", (sx, -22.1, 2.3), (6.0, 0.08, 3.7))
        b.add_box("frame", "urb_slate_titanium", (sx - 1.5, -22.16, 2.3), (0.14, 0.18, 3.65))
        b.add_box("frame", "urb_slate_titanium", (sx + 1.5, -22.16, 2.3), (0.14, 0.18, 3.65))
        b.add_box("frame", "urb_gunmetal_mech", (sx, -22.3, 5.15), (5.4, 0.28, 0.96))
        b.add_atlas_quad((sx, -22.46, 5.15), 5.0, 0.78, atlas="signage", region=c_signs[idx], facing="-Y")
    b.add_box("shell", "urb_awning_terracotta", (-14.5, -22.8, 4.15), (12.8, 1.85, 0.12), rot_deg=(-14.0, 0.0, 0.0))
    b.add_box("shell", "urb_awning_fabric", (+14.5, -22.8, 4.15), (12.8, 1.85, 0.12), rot_deg=(-14.0, 0.0, 0.0))
    for lx in (-18.0, -6.5, +6.5, +18.0):
        b.add_bollard(lx, -23.1, 0.22, cyan=(abs(lx) < 10.0))

    # Wave 4B Tier-3 AAA Courtyard Block Sub-Assemblies (Hero >= 35k tris, strictly within [-24.99..24.99, -24.99..24.99, -14..37.1])
    a = t3.Tier3Adapter(b, palette=_URB_T3_PALETTE)
    # 1. Four recessed courtyard plaza drainage trenches + 4 sculpted bullnose-slat benches around skylight court
    for sx in (-1.0, 1.0):
        t3.add_grated_trench_frame(
            a, center=(0.0, sx * 5.8, 0.48), length=4.80, width=0.42, depth=0.08, bar_pitch=0.14,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
        t3.add_grated_trench_frame(
            a, center=(sx * 5.8, 0.0, 0.48), length=4.80, width=0.42, depth=0.08, bar_pitch=0.14,
            rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
        t3.add_bullnose_slat_bench_deck(
            a, center=(0.0, sx * 6.9, 0.92), length=3.60, depth=0.62, thick=0.075, slat_count=5,
            slat_mat="wood", rail_mat="gunmetal", bolt_mat="chrome", spacer_mat="dark",
        )
        t3.add_bullnose_slat_bench_deck(
            a, center=(sx * 6.9, 0.0, 0.92), length=3.60, depth=0.62, thick=0.075, slat_count=5,
            rot=(0.0, 0.0, math.pi * 0.5), slat_mat="wood", rail_mat="gunmetal", bolt_mat="chrome", spacer_mat="dark",
        )
    # 2. Four awning tension struts on south storefronts + 4 courtyard/entry bollard anchor flanges & Fresnel crowns
    for ax in (-18.2, -10.8, 10.8, 18.2):
        t3.add_awning_tension_strut_and_grommet(
            a, p_wall=(ax, -21.95, 4.46), p_edge=(ax, -23.62, 3.88),
            strut_r=0.026, wire_r=0.008, mat="frame", hardware_mat="chrome", grommet_mat="brass", bracket_mat="gunmetal",
        )
    for lx in (-18.0, -6.5, 6.5, 18.0):
        t3.add_machined_anchor_flange(
            a, center=(lx, -23.1, 0.22), outer_r=0.20, inner_r=0.11, height=0.065,
            bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(lx, -23.1, 1.04), radius=0.095, height=0.22, guard_posts=4,
            base_mat="frame", cage_mat="dark", reflector_mat="chrome",
            emitter_mat="emi_cyan" if abs(lx) < 10.0 else "emi_warm",
        )
    # 3. South archway entry directory MFD screens, keypads, NEMA junction boxes & archway coping drip trim
    for sx in (-1.0, 1.0):
        t3.add_recessed_mfd_bezel_screen(
            a, center=(sx * 5.6, -22.05, 1.72), width=0.88, height=0.62, depth=0.085,
            tile="nav_starchart" if sx < 0 else "flight_departures", hood_depth=0.05,
            bezel_mat="frame", recess_mat="dark", key_mat="ceramic", led_mat="emi_cyan",
        )
        t3.add_keypad_access_terminal(
            a, center=(sx * 5.6, -22.06, 1.06), width=0.20, height=0.30, depth=0.055,
            housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_green",
        )
        t3.add_cable_gland_junction_box(
            a, center=(sx * 5.4, -13.2, 1.48), width=0.32, height=0.26, depth=0.11, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
        )
        t3.add_gusset_bracket_rib(
            a, center=(sx * 4.9, -21.8, 6.45), length=0.72, height=0.65, thick=0.055, flange_w=0.16,
            lightening_holes=2, rot=(0.0, 0.0, 0.0 if sx < 0 else math.pi),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
    # 4. Rooftop mechanical HVAC louver vents, chiller cooling-fin banks, flanged pipe elbow & parapet coping trims
    for vx in (-16.6, -13.8):
        t3.add_angled_louver_vent_grille(
            a, center=(vx, -11.72, 24.8), width=2.10, height=1.35, depth=0.14,
            blade_count=8, angle_deg=28.0, frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
    t3.add_cooling_fin_heatsink_block(
        a, center=(-16.6, -5.22, 24.8), width=3.20, depth=0.28, height=1.25, fin_count=16,
        rot=(0.0, 0.0, math.pi), fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
    )
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(-14.0, -8.5, 25.4), pipe_r=0.14, bend_r=0.36, angle_deg=90.0, bolt_count=8,
        pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_architectural_coping_drip_trim(
        a, center=(0.0, -22.0, 17.2), length=43.0, width=0.52, height=0.14, joints=7,
        coping_mat="ceramic", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
    )

    return b.finish(collection=collection)


# ===========================================================================
# 14. `urb_transit_hub_plaza_48m` — 48m × 48m Enterable Vaulted Transit Concourse
# ===========================================================================
def build_urb_transit_hub_plaza_48m(mats: dict[str, bpy.types.Material], collection=None) -> bpy.types.Object:
    """48×48m multi-modal metro/maglev neighborhood station & ENTERABLE Grand Transit Concourse:
    soaring 19.2m parabolic arched titanium-and-glass vaulted canopy with warm wood acoustic ribs
    & LED coves, honed limestone & dark terrazzo floor w/ champagne-gold inlays, monumental open
    portals + floor-to-ceiling panoramic glass on both -Y and +Y facades, mezzanine galleries w/
    escalators/stairs, sculpted seating & planter islands, and suspended + floor-standing 2K
    `ui_screens_atlas` holo departure boards (`PRT-03 // FLIGHT DEPARTURES`, `NAV-01 // STAR-CHART`)."""
    b = UrbanStreetBuilder("urb_transit_hub_plaza_48m", mats)

    # -14m battered concrete retaining skirt + honed limestone/terrazzo concourse deck (Z = +0.22m)
    ring_b = [(-25.0, -25.0, -14.0), (+25.0, -25.0, -14.0), (+25.0, +25.0, -14.0), (-25.0, +25.0, -14.0)]
    ring_t = [(-24.0, -24.0, +0.04), (+24.0, -24.0, +0.04), (+24.0, +24.0, +0.04), (-24.0, +24.0, +0.04)]
    b.add_loft("mega", "urb_retaining_concrete", [ring_b, ring_t])
    b.add_box("shell", "urb_sidewalk_granite", (0.0, 0.0, 0.11), (48.0, 48.0, 0.22))
    # Interior Architectural Flooring: warm limestone central nave flanked by dark honed terrazzo & brass inlays!
    b.add_road_paint_strip("urb_terrazzo_dark", 0.0, 0.0, 34.0, 38.0, z_surface=0.22, thickness=0.005)
    b.add_road_paint_strip("urb_limestone_trim", 0.0, 0.0, 14.2, 44.0, z_surface=0.223, thickness=0.005)
    for gx in (-7.2, -3.4, +3.4, +7.2):
        b.add_road_paint_strip("urb_champagne_gold", gx, 0.0, 0.18, 43.0, z_surface=0.227, thickness=0.004)
    for gy in (-13.5, -4.5, +4.5, +13.5):
        b.add_road_paint_strip("urb_champagne_gold", 0.0, gy, 32.0, 0.18, z_surface=0.227, thickness=0.004)
    # Stepped civic entrance plaza curb edges on -Y and +Y thresholds
    for sgn in (-1.0, 1.0):
        b.add_box("shell", "urb_curb_stone", (0.0, sgn * 23.72, 0.14), (48.0, 0.56, 0.26))
        b.add_box("raw", "urb_emi_warm_lamp", (0.0, sgn * 18.2, 0.23), (15.0, 0.12, 0.03))

    # --- PARABOLIC ARCHED TITANIUM & GLASS VAULTED ROOF CANOPY (Apex Z = +19.2m!) ---
    arch_span = 17.6
    arch_spring_z = 6.0
    arch_rise = 13.2
    n_seg = 14

    def _arch_pt(u: float, r_off: float = 0.0) -> tuple[float, float]:
        # Parabolic arch curve x(u) = span*u, z(u) = spring + rise*(1 - u^2), offset outward along normal
        x = arch_span * u
        z = arch_spring_z + arch_rise * (1.0 - u * u)
        dx = arch_span
        dz = -2.0 * arch_rise * u
        ln = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / ln, dx / ln
        return (x + nx * r_off, z + nz * r_off)

    # 9 Monumental Arched Structural Ribs (Y = -18.0 .. +18.0 every 4.5m) + Side Pier Buttresses!
    rib_ys = [-18.0 + i * 4.5 for i in range(9)]
    for ry in rib_ys:
        # Paired vertical limestone & brushed slate-titanium spring piers at X = ±17.6m
        for sgn in (-1.0, 1.0):
            b.add_box("shell", "urb_limestone_trim", (sgn * arch_span, ry, 3.2), (1.35, 1.15, 6.2))
            b.add_box("frame", "urb_slate_titanium", (sgn * (arch_span - 0.55), ry, 3.2), (0.45, 0.90, 6.0))
            b.add_box("raw", "urb_emi_warm_lamp", (sgn * (arch_span - 0.80), ry, 3.2), (0.08, 0.16, 4.4))

        # Lofted steel-titanium structural arch rib + inner warm architectural wood soffit + recessed cove LED!
        rib_rings = []
        wood_rings = []
        led_rings = []
        for k in range(n_seg + 1):
            u = -1.0 + 2.0 * (k / n_seg)
            xi, zi = _arch_pt(u, -0.45)
            xo, zo = _arch_pt(u, +0.48)
            xw, zw = _arch_pt(u, -0.52)
            xl, zl = _arch_pt(u, -0.58)
            rib_rings.append([(xi, ry - 0.34, zi), (xi, ry + 0.34, zi), (xo, ry + 0.34, zo), (xo, ry - 0.34, zo)])
            wood_rings.append([(xw, ry - 0.24, zw), (xw, ry + 0.24, zw), (xi, ry + 0.24, zi), (xi, ry - 0.24, zi)])
            led_rings.append([(xl, ry - 0.06, zl), (xl, ry + 0.06, zl), (xw, ry + 0.06, zw), (xw, ry - 0.06, zw)])
        b.add_loft("shell", "urb_slate_titanium", rib_rings)
        b.add_loft("shell", "urb_concourse_wood", wood_rings)
        b.add_loft("raw", "urb_emi_warm_lamp", led_rings)

    # Curved Opaque Obsidian-Ribbed Barrel-Vault Roof Skin + Longitudinal Titanium Purlins & Gold Spine (ZERO glass!)
    for k in range(n_seg):
        u0 = -1.0 + 2.0 * (k / n_seg)
        u1 = -1.0 + 2.0 * ((k + 1) / n_seg)
        x0, z0 = _arch_pt(u0, +0.42)
        x1, z1 = _arch_pt(u1, +0.42)
        seg_w = math.hypot(x1 - x0, z1 - z0)
        ang_y = -math.degrees(math.atan2(z1 - z0, x1 - x0))
        b.add_box(
            "frame", "urb_obsidian_cavity",
            (0.5 * (x0 + x1), 0.0, 0.5 * (z0 + z1)),
            (seg_w + 0.08, 37.2, 0.08),
            rot_deg=(0.0, ang_y, 0.0),
        )
    for pu in (-0.72, -0.36, 0.0, +0.36, +0.72):
        px, pz = _arch_pt(pu, +0.52)
        slot = "urb_champagne_gold" if abs(pu) < 0.01 else "urb_slate_titanium"
        b.add_box("frame", slot, (px, 0.0, pz), (0.34 if abs(pu) < 0.01 else 0.22, 38.0, 0.28))

    # --- MONUMENTAL OPEN PORTALS & OPAQUE ANODIZED FRAMED TRANSPARENT-FREE END FAÇADES (-Y and +Y Ends!) ---
    for sgn, out_face, in_face in ((-1.0, "-Y", "+Y"), (+1.0, "+Y", "-Y")):
        ey = sgn * 18.0
        # Slim structural portal frame columns flanking wide 15.6m unobstructed open pedestrian portal!
        for px in (-7.9, +7.9):
            b.add_box("shell", "urb_limestone_trim", (px, ey, 5.4), (0.85, 0.95, 10.4))
            b.add_box("frame", "urb_champagne_gold", (px, ey - sgn * 0.48, 5.4), (0.18, 0.14, 10.0))
        # Sleek arched portal transom header at Z = 10.65m (open underneath from Z = 0.22..10.4m!)
        b.add_box("frame", "urb_slate_titanium", (0.0, ey, 10.68), (34.8, 0.50, 0.44))
        b.add_box("frame", "urb_champagne_gold", (0.0, ey + sgn * 0.28, 10.68), (15.8, 0.08, 0.16))
        # Illuminated Transit Station Sign Plate mounted cleanly above the portal transom!
        b.add_box("frame", "urb_gunmetal_mech", (0.0, ey, 11.35), (5.8, 0.34, 0.96))
        b.add_atlas_quad((0.0, ey + sgn * 0.19, 11.35), 5.4, 0.78, atlas="signage", region="sector_07_transit", facing=out_face)
        b.add_atlas_quad((0.0, ey - sgn * 0.19, 11.35), 5.4, 0.78, atlas="signage", region="sector_07_transit", facing=in_face)

        # Flanking opaque obsidian-glaze curtain bays (|X| in [8.3, 17.0]) + slim mullions (ZERO glass!)
        for xsgn in (-1.0, 1.0):
            for mx in (11.4, 14.5):
                u_m = (xsgn * mx) / arch_span
                _, zm = _arch_pt(u_m, -0.35)
                b.add_box("frame", "urb_slate_titanium", (xsgn * mx, ey, 0.5 * zm), (0.20, 0.26, zm - 0.3))
            b.add_box("frame", "urb_obsidian_cavity", (xsgn * 12.7, ey, 5.4), (8.7, 0.06, 10.4))
        # Upper clerestory opaque obsidian-glaze panel above the portal transom (Z = 10.9 .. 18.6m)
        b.add_box("frame", "urb_obsidian_glaze", (0.0, ey, 14.7), (22.0, 0.06, 7.4))
        for mx in (-4.4, +4.4):
            u_m = mx / arch_span
            _, zm = _arch_pt(u_m, -0.35)
            b.add_box("frame", "urb_slate_titanium", (mx, ey, 10.9 + 0.5 * (zm - 10.9)), (0.16, 0.22, zm - 10.9))

    # --- FLANKING MEZZANINE GALLERIES, ESCALATORS & SIDE SERVICE ARCADES (|X| in [17.8, 23.8]) ---
    for xsgn in (-1.0, 1.0):
        # Side architectural wall enclosure w/ recessed concourse panels & limestone cladding
        b.add_box("mega", "urb_limestone_facade", (xsgn * 23.3, 0.0, 4.4), (1.2, 38.0, 8.4))
        b.add_box("shell", "urb_slate_titanium", (xsgn * 20.6, 0.0, 8.65), (6.4, 38.6, 0.75))
        # Mezzanine overlook balcony deck at Z = +5.4m
        b.add_box("shell", "urb_limestone_trim", (xsgn * 20.4, 0.0, 5.32), (5.8, 34.0, 0.36))
        b.add_box("raw", "urb_emi_warm_lamp", (xsgn * 17.55, 0.0, 5.14), (0.14, 33.4, 0.08))
        # Mezzanine opaque anodized obsidian & champagne-gold balustrade (ZERO glass!)
        b.add_box("frame", "urb_obsidian_cavity", (xsgn * 17.65, 0.0, 6.05), (0.08, 33.2, 1.05))
        b.add_pipe("frame", "urb_champagne_gold", (xsgn * 17.65, -16.6, 6.62), (xsgn * 17.65, +16.6, 6.62), 0.048, segments=8)
        # Sloped Glass-Walled Entry Escalator rising smoothly from Z=0.22 -> Z=5.4m along side aisle!
        esc_x = xsgn * 16.0
        esc_rings = [
            [(esc_x - 0.85, -13.5, 0.22), (esc_x + 0.85, -13.5, 0.22), (esc_x + 0.85, -13.5, 0.95), (esc_x - 0.85, -13.5, 0.95)],
            [(esc_x - 0.85, -4.5, 4.65), (esc_x + 0.85, -4.5, 4.65), (esc_x + 0.85, -4.5, 5.45), (esc_x - 0.85, -4.5, 5.45)],
        ]
        b.add_loft("frame", "urb_slate_titanium", esc_rings)
        b.add_pipe("frame", "urb_champagne_gold", (esc_x - 0.82, -13.5, 1.85), (esc_x - 0.82, -4.5, 6.35), 0.045, segments=8)
        b.add_pipe("frame", "urb_champagne_gold", (esc_x + 0.82, -13.5, 1.85), (esc_x + 0.82, -4.5, 6.35), 0.045, segments=8)
        b.add_pipe("raw", "urb_emi_cyan", (esc_x, -13.2, 0.65), (esc_x, -4.8, 5.15), 0.04, segments=6)

    # --- RICH INTERIOR CONCOURSE FURNISHINGS: SEATING, PLANTERS, CONCIERGE & HOLO DEPARTURE BOARDS! ---
    # 4 Sculpted Concourse Seating & Planter Islands (warm fluted wood benches + limestone + emerald planters)
    for sx in (-1.0, 1.0):
        for sy in (-10.2, +2.8):
            bx = sx * 10.6
            b.add_box("shell", "urb_limestone_trim", (bx, sy, 0.44), (2.6, 5.8, 0.44))
            b.add_box("shell", "urb_concourse_wood", (bx, sy, 0.72), (2.75, 5.95, 0.14))
            b.add_box("raw", "urb_emi_warm_lamp", (bx - sx * 1.32, sy, 0.28), (0.06, 5.4, 0.06))
            # Integrated central planter bed inside each seating island
            b.add_box("shell", "urb_terrazzo_dark", (bx, sy, 0.84), (1.35, 2.8, 0.28))
            b.add_box("shell", "urb_planter_foliage", (bx, sy, 1.15), (1.15, 2.5, 0.46))

    # Twin Monumental Suspended Double-Sided `ui_screens_atlas` Holo Departure Boards (Z = +5.6m)!
    # Positioned cleanly at X = ±9.6m, Y = -8.5m so they frame the central vista WITHOUT blocking the Spire!
    for sx, ui_reg in ((-1.0, "flight_departures"), (+1.0, "nav_starchart")):
        hx = sx * 9.8
        hy = -8.5
        hz = 5.45
        u_h = hx / arch_span
        _, z_ceil = _arch_pt(u_h, -0.45)
        # Twin vertical titanium suspension rods up to the vaulted arch!
        b.add_pipe("frame", "urb_slate_titanium", (hx - 1.8, hy, hz + 1.5), (hx - 1.8, hy, z_ceil), 0.065, segments=8)
        b.add_pipe("frame", "urb_slate_titanium", (hx + 1.8, hy, hz + 1.5), (hx + 1.8, hy, z_ceil), 0.065, segments=8)
        # Sleek brushed gunmetal & champagne-gold display housing
        b.add_box("shell", "urb_gunmetal_mech", (hx, hy, hz), (4.85, 0.36, 3.05))
        b.add_box("frame", "urb_champagne_gold", (hx, hy, hz + 1.56), (4.95, 0.42, 0.10))
        b.add_box("raw", "urb_emi_cyan", (hx, hy, hz - 1.56), (4.70, 0.40, 0.08))
        # Double-sided 2K `ui_screens_atlas` holo departures display!
        b.add_atlas_quad((hx, hy + 0.20, hz), 4.45, 2.68, atlas="ui", region=ui_reg, facing="+Y")
        b.add_atlas_quad((hx, hy - 0.20, hz), 4.45, 2.68, atlas="ui", region=ui_reg, facing="-Y")

    # Floor-Standing Transit Info & Ticket Concierge Desk at X = +6.4m, Y = -1.2m (visible in Shot 6 foreground-left!)
    b.add_box("shell", "urb_limestone_trim", (+6.8, -1.2, 0.72), (2.2, 5.4, 1.02))
    b.add_box("shell", "urb_concourse_wood", (+6.8, -1.2, 1.26), (2.4, 5.6, 0.12))
    b.add_box("raw", "urb_emi_warm_lamp", (+5.68, -1.2, 0.30), (0.06, 5.0, 0.08))
    b.add_box("frame", "urb_slate_titanium", (+6.8, -1.2, 2.25), (0.35, 3.6, 1.85))
    b.add_atlas_quad((+6.60, -1.2, 2.28), 2.85, 1.48, atlas="ui", region="flight_departures", facing="-X")
    b.add_atlas_quad((+7.00, -1.2, 2.28), 2.85, 1.48, atlas="ui", region="weather_atmo", facing="+X")

    # Floor-Standing Interactive Departures Totem on Opposite Flank (X = -6.8m, Y = -3.8m, facing inward +Y & +X!)
    b.add_box("shell", "urb_slate_titanium", (-6.8, -3.8, 1.65), (1.95, 0.52, 2.85))
    b.add_box("frame", "urb_champagne_gold", (-6.8, -3.8, 3.12), (2.05, 0.58, 0.10))
    b.add_box("raw", "urb_emi_cyan", (-7.80, -3.8, 1.65), (0.06, 0.44, 2.40))
    b.add_box("raw", "urb_emi_cyan", (-5.80, -3.8, 1.65), (0.06, 0.44, 2.40))
    b.add_atlas_quad((-6.8, -3.52, 1.78), 1.62, 2.15, atlas="ui", region="flight_departures", facing="+Y")
    b.add_atlas_quad((-6.8, -4.08, 1.78), 1.62, 2.15, atlas="ui", region="nav_starchart", facing="-Y")

    # Exterior Stepped Civic Entry Plaza Furniture (lamps, curbed planters, bollards on -Y and +Y aprons)
    for sgn in (-1.0, 1.0):
        for lx in (-19.5, -10.5, +10.5, +19.5):
            b.add_bollard(lx, sgn * 22.8, 0.22, cyan=(abs(lx) < 12.0))
        b.add_curbed_planter(-14.0, sgn * 21.2, 0.22, 4.6, 2.4, tree=True)
        b.add_curbed_planter(+14.0, sgn * 21.2, 0.22, 4.6, 2.4, tree=True)
        b.add_streetlamp_single(-19.5, sgn * 21.5, 0.22, height=6.2, arm_y=-sgn * 1.4, rot_z=0.0)
        b.add_streetlamp_single(+19.5, sgn * 21.5, 0.22, height=6.2, arm_y=-sgn * 1.4, rot_z=0.0)

    # Wave 6F Tier-3 Grand Transit Concourse Sub-Assemblies (Hero >= 35k tris, 15.6m portals & central nave 100% clear!)
    a = t3.Tier3Adapter(b, palette=_URB_T3_PALETTE)
    # 1. Bullnose cedar bench decks on all 4 seating islands
    for sx in (-1.0, 1.0):
        for sy in (-10.2, +2.8):
            t3.add_bullnose_slat_bench_deck(
                a, center=(sx * 10.6, sy, 0.76), length=2.45, depth=5.60, thick=0.075, slat_count=5,
                slat_mat="wood", rail_mat="gunmetal", bolt_mat="chrome", spacer_mat="dark",
            )
    # 2. Structural arch-spring gusset ribs, base anchor flanges & HVAC louvers along side mezzanine walls
    for xsgn in (-1.0, 1.0):
        for ry in (-13.5, -4.5, +4.5, +13.5):
            t3.add_gusset_bracket_rib(
                a, center=(xsgn * (arch_span - 0.85), ry, 6.10), length=0.82, height=0.72, thick=0.06, flange_w=0.18,
                lightening_holes=2, rot=(0.0, 0.0, math.pi if xsgn > 0 else 0.0),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
            t3.add_machined_anchor_flange(
                a, center=(xsgn * arch_span, ry, 0.22), outer_r=0.68, inner_r=0.40, height=0.14,
                bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
        for ly in (-9.0, 0.0, +9.0):
            t3.add_angled_louver_vent_grille(
                a, center=(xsgn * 22.65, ly, 2.8), width=2.40, height=1.20, depth=0.14,
                blade_count=7, angle_deg=26.0, rot=(0.0, 0.0, -math.pi * 0.5 if xsgn > 0 else math.pi * 0.5),
                frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
            )
        t3.add_architectural_coping_drip_trim(
            a, center=(xsgn * 20.6, 0.0, 9.04), length=37.6, width=0.52, height=0.10, joints=7,
            rot=(0.0, 0.0, math.pi * 0.5), coping_mat="concrete", trim_mat="frame", drip_mat="dark", cleat_mat="chrome",
        )
    # 3. Portal entry grated drainage trenches, concierge MFD bezels, access keypads & NEMA boxes
    for sgn in (-1.0, 1.0):
        t3.add_grated_trench_frame(
            a, center=(0.0, sgn * 18.8, 0.215), length=14.4, width=0.46, depth=0.08, bar_pitch=0.15,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
        t3.add_cable_gland_junction_box(
            a, center=(-7.9, sgn * 18.52, 1.45), width=0.34, height=0.28, depth=0.11, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, 0.0 if sgn < 0 else math.pi), box_mat="gunmetal", lid_mat="frame", led_mat="emi_cyan",
        )
        t3.add_keypad_access_terminal(
            a, center=(+7.9, sgn * 18.52, 1.42), width=0.24, height=0.32, depth=0.06,
            rot=(0.0, 0.0, 0.0 if sgn < 0 else math.pi),
            housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_green",
        )
    t3.add_recessed_mfd_bezel_screen(
        a, center=(+6.56, -1.2, 2.28), width=2.40, height=1.28, depth=0.08,
        tile="flight_departures", hood_depth=0.05, rot=(0.0, 0.0, -math.pi * 0.5),
        bezel_mat="brass", recess_mat="dark", key_mat="ceramic", led_mat="emi_cyan",
    )
    t3.add_recessed_mfd_bezel_screen(
        a, center=(-6.8, -3.50, 1.78), width=1.45, height=1.85, depth=0.08,
        tile="nav_starchart", hood_depth=0.05, rot=(0.0, 0.0, math.pi),
        bezel_mat="brass", recess_mat="dark", key_mat="ceramic", led_mat="emi_cyan",
    )

    return b.finish(collection=collection)


# ===========================================================================
# 15. `urb_commercial_galleria_48m` — 48m × 48m Terraced Shopping Galleria Block
# ===========================================================================
def build_urb_commercial_galleria_48m(mats: dict[str, bpy.types.Material], collection=None) -> bpy.types.Object:
    """48×48m terraced shopping galleria block w/ double-height street arcades, 3 cascading
    stepped rooftop promenades, glass balustrades, manicured roof planters & dramatic central
    glazed clerestory skylight lantern."""
    b = UrbanStreetBuilder("urb_commercial_galleria_48m", mats)

    # -14m battered concrete retaining skirt + 48×48m paved granite deck
    ring_b = [(-25.0, -25.0, -14.0), (+25.0, -25.0, -14.0), (+25.0, +25.0, -14.0), (-25.0, +25.0, -14.0)]
    ring_t = [(-24.0, -24.0, +0.04), (+24.0, -24.0, +0.04), (+24.0, +24.0, +0.04), (-24.0, +24.0, +0.04)]
    b.add_loft("mega", "urb_retaining_concrete", [ring_b, ring_t])
    b.add_box("shell", "urb_sidewalk_granite", (0.0, 0.0, 0.11), (48.0, 48.0, 0.22))

    # --- TIER 1 PODIUM: Double-Height Street Arcades (44×44m, Z = 0.22 .. 9.6m) ---
    b.add_box("mega", "urb_limestone_facade", (0.0, 0.0, 4.9), (42.4, 42.4, 9.4))
    b.add_box("shell", "urb_limestone_trim", (0.0, 0.0, 9.75), (44.4, 44.4, 0.72))
    # Continuous cantilevered double-height arcade rain canopy & varied shop bays on -Y & +Y fronts
    gal_signs = [
        "sector_07_transit", "hangar_bay_01", "airlock_pressurized",
        "mag_lock_deck", "hydro_dome_a", "deep_core_bore",
    ]
    gal_accents = ["urb_emi_warm_lamp", "urb_emi_cyan", "urb_emi_amber", "urb_emi_emerald"]
    gal_awnings = ["urb_awning_ivory", "urb_awning_terracotta", "urb_awning_fabric"]
    for sgn, face in ((-1.0, "-Y"), (+1.0, "+Y")):
        b.add_box("shell", "urb_slate_titanium", (0.0, sgn * 22.4, 5.2), (44.2, 2.6, 0.28))
        b.add_box("frame", "urb_champagne_gold", (0.0, sgn * 23.65, 5.2), (44.2, 0.12, 0.28))
        for bi in range(6):
            sx = -17.5 + bi * 7.0
            b.add_box("raw", "urb_shop_interior_glow", (sx, sgn * 20.6, 3.8), (5.8, 0.18, 6.8))
            b.add_box("frame", "urb_obsidian_cavity", (sx, sgn * 21.25, 3.8), (6.0, 0.08, 7.0))
            b.add_box("frame", "urb_slate_titanium", (sx - 1.5, sgn * 21.30, 3.8), (0.14, 0.18, 6.9))
            b.add_box("frame", "urb_slate_titanium", (sx + 1.5, sgn * 21.30, 3.8), (0.14, 0.18, 6.9))
            b.add_box("frame", "urb_gunmetal_mech", (sx, sgn * 21.5, 8.2), (5.4, 0.28, 1.02))
            b.add_atlas_quad((sx, sgn * 21.66, 8.2), 5.0, 0.82, atlas="signage", region=gal_signs[(bi + (0 if sgn < 0 else 3)) % 6], facing=face)
            b.add_box("raw", gal_accents[bi % 4], (sx, sgn * 23.5, 5.04), (6.2, 0.12, 0.06))
            if bi % 2 == 0:
                b.add_box("shell", gal_awnings[bi % 3], (sx, sgn * 22.3, 4.45), (5.8, 1.95, 0.10), rot_deg=(-sgn * 14.0, 0.0, 0.0))

    # --- TIER 2 SETBACK PROMENADE TERRACE (33×33m, Z = 9.7 .. 17.6m) ---
    b.add_road_paint_strip("urb_terrazzo_dark", 0.0, 0.0, 42.4, 42.4, z_surface=10.12, thickness=0.008)
    # Opaque dark-anodized obsidian & champagne-gold balustrade wrapping Tier 1 rooftop promenade (ZERO glass!)
    for sgn in (-1.0, 1.0):
        b.add_box("frame", "urb_obsidian_cavity", (0.0, sgn * 21.6, 10.72), (43.2, 0.08, 1.1))
        b.add_box("frame", "urb_obsidian_cavity", (sgn * 21.6, 0.0, 10.72), (0.08, 43.2, 1.1))
        b.add_pipe("frame", "urb_champagne_gold", (-21.6, sgn * 21.6, 11.30), (+21.6, sgn * 21.6, 11.30), 0.05, segments=6)
        b.add_pipe("frame", "urb_champagne_gold", (sgn * 21.6, -21.6, 11.30), (sgn * 21.6, +21.6, 11.30), 0.05, segments=6)
        b.add_curbed_planter(-12.0, sgn * 19.2, 10.12, 7.2, 2.4, tree=True)
        b.add_curbed_planter(+12.0, sgn * 19.2, 10.12, 7.2, 2.4, tree=True)
    b.add_box("mega", "urb_limestone_facade", (0.0, 0.0, 13.8), (33.0, 33.0, 7.6))
    b.add_box("raw", "urb_obsidian_glaze", (0.0, 0.0, 14.0), (33.7, 27.5, 5.4))
    b.add_box("raw", "urb_obsidian_glaze", (0.0, 0.0, 14.0), (27.5, 33.7, 5.4))
    b.add_box("shell", "urb_slate_titanium", (0.0, 0.0, 17.85), (34.4, 34.4, 0.65))
    b.add_box("raw", "urb_emi_warm_lamp", (0.0, -17.25, 17.65), (32.0, 0.14, 0.14))
    b.add_box("raw", "urb_emi_warm_lamp", (0.0, +17.25, 17.65), (32.0, 0.14, 0.14))

    # --- TIER 3 UPPER GALLERY TERRACE (22×26m, Z = 18.0 .. 24.8m) ---
    for sgn in (-1.0, 1.0):
        b.add_curbed_planter(0.0, sgn * 14.6, 18.18, 12.0, 2.4, tree=False)
    b.add_box("mega", "urb_slate_titanium", (0.0, 0.0, 21.4), (22.4, 26.0, 6.6))
    b.add_box("raw", "urb_obsidian_glaze", (0.0, 0.0, 21.5), (23.0, 22.0, 4.6))
    b.add_box("shell", "urb_limestone_trim", (0.0, 0.0, 24.95), (23.4, 27.0, 0.62))

    # --- DRAMATIC CLERESTORY SKYLIGHT ROOF LANTERN (Closed/Watertight, ZERO glass, Z = 25.2 -> 31.8m!) ---
    b.add_box("raw", "urb_shop_interior_glow", (0.0, 0.0, 26.2), (14.0, 20.0, 1.8))
    ring_sk0 = [(-8.6, -11.6, 25.2), (+8.6, -11.6, 25.2), (+8.6, +11.6, 25.2), (-8.6, +11.6, 25.2)]
    ring_sk1 = [(-1.8, -9.8, 31.4), (+1.8, -9.8, 31.4), (+1.8, +9.8, 31.4), (-1.8, +9.8, 31.4)]
    b.add_loft("shell", "urb_obsidian_cavity", [ring_sk0, ring_sk1], cap_bottom=True, cap_top=True)
    # Rhythmic brushed titanium skylight roof ribs + champagne-gold ridge beam
    for ry in (-10.8, -7.2, -3.6, 0.0, +3.6, +7.2, +10.8):
        b.add_pipe("frame", "urb_slate_titanium", (-8.6, ry, 25.2), (-1.8, ry * 0.85, 31.45), 0.18, segments=6)
        b.add_pipe("frame", "urb_slate_titanium", (+8.6, ry, 25.2), (+1.8, ry * 0.85, 31.45), 0.18, segments=6)
    b.add_box("frame", "urb_champagne_gold", (0.0, 0.0, 31.6), (3.8, 20.2, 0.36))
    b.add_box("raw", "urb_emi_cyan", (0.0, 0.0, 31.85), (0.35, 19.6, 0.18))

    # Wave 4B Tier-3 AAA Commercial Galleria Sub-Assemblies (Hero >= 35k tris, strictly within [-24.99..24.99, -24.99..24.99, -14..31.94])
    a = t3.Tier3Adapter(b, palette=_URB_T3_PALETTE)
    # 1. Six architectural awning tension struts on -Y & +Y storefronts + 4 heavy arcade canopy gusset ribs
    for sgn in (-1.0, 1.0):
        for ax in (-17.5, -3.5, 10.5):
            t3.add_awning_tension_strut_and_grommet(
                a, p_wall=(ax, sgn * 21.35, 4.90), p_edge=(ax, sgn * 23.15, 4.22),
                strut_r=0.026, wire_r=0.008, mat="frame", hardware_mat="chrome", grommet_mat="brass", bracket_mat="gunmetal",
            )
        for gx in (-14.0, 14.0):
            t3.add_gusset_bracket_rib(
                a, center=(gx, sgn * 21.35, 4.46), length=0.72, height=0.60, thick=0.052, flange_w=0.15,
                lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5 if sgn < 0 else math.pi * 0.5),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
        # 2. Sidewalk open-bar storm drain trenches + rooftop balustrade machined anchor flanges + rooftop benches
        for dx in (-10.5, 10.5):
            t3.add_grated_trench_frame(
                a, center=(dx, sgn * 22.9, 0.215), length=3.60, width=0.42, depth=0.08, bar_pitch=0.14,
                frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
            )
            t3.add_machined_anchor_flange(
                a, center=(dx, sgn * 21.4, 10.12), outer_r=0.22, inner_r=0.12, height=0.075,
                bolt_count=6, gusset_count=3, mat="brass", gasket_mat="dark", bolt_mat="chrome",
            )
        for bx in (-4.0, 4.0):
            t3.add_bullnose_slat_bench_deck(
                a, center=(bx, sgn * 19.2, 10.56), length=3.20, depth=0.62, thick=0.075, slat_count=5,
                slat_mat="wood", rail_mat="gunmetal", bolt_mat="chrome", spacer_mat="dark",
            )
        # 3. Arcade concierge MFD screens, biometric keypads, NEMA junction boxes & cornice coping drip trims
        t3.add_recessed_mfd_bezel_screen(
            a, center=(0.0, sgn * 21.38, 1.85), width=1.10, height=0.72, depth=0.09,
            tile="flight_departures" if sgn < 0 else "nav_starchart", hood_depth=0.055,
            rot=(0.0, 0.0, 0.0 if sgn < 0 else math.pi),
            bezel_mat="brass", recess_mat="dark", key_mat="ceramic", led_mat="emi_cyan",
        )
        t3.add_keypad_access_terminal(
            a, center=(3.5, sgn * 21.38, 1.48), width=0.22, height=0.30, depth=0.055,
            rot=(0.0, 0.0, 0.0 if sgn < 0 else math.pi),
            housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_green",
        )
        t3.add_cable_gland_junction_box(
            a, center=(-3.5, sgn * 21.38, 1.48), width=0.30, height=0.24, depth=0.11, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, 0.0 if sgn < 0 else math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
        )
        t3.add_architectural_coping_drip_trim(
            a, center=(0.0, sgn * 22.0, 10.16), length=43.2, width=0.52, height=0.12, joints=7,
            coping_mat="ceramic", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
        )
    # 4. Upper Tier-3 terrace HVAC louver vents, chiller cooling-fin banks & flanged chilled-water pipe elbows
    for sx in (-1.0, 1.0):
        t3.add_angled_louver_vent_grille(
            a, center=(sx * 11.4, -8.0, 21.4), width=2.40, height=1.30, depth=0.14,
            blade_count=8, angle_deg=28.0, rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
        t3.add_cooling_fin_heatsink_block(
            a, center=(sx * 11.4, 8.0, 21.4), width=2.40, depth=0.24, height=1.20, fin_count=16,
            rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx * 9.8, 0.0, 25.4), pipe_r=0.14, bend_r=0.36, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
            pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )

    return b.finish(collection=collection)


# ===========================================================================
# 16. `urb_freight_rail_yard_48m` — 48m × 48m Industrial Freight Depot & Gantry Dock
# ===========================================================================
def build_urb_freight_rail_yard_48m(mats: dict[str, bpy.types.Material], collection=None) -> bpy.types.Object:
    """48×48m Heavy Concrete & Gunmetal industrial freight rail depot & twin overhead traveling
    gantry crane dock — purpose-built for East Industrial Docks & Citadel Meridian logistics."""
    b = UrbanStreetBuilder("urb_freight_rail_yard_48m", mats)

    # -14m heavy battered brutalist concrete skirt + dark reinforced weathered yard tarmac deck
    ring_b = [(-25.0, -25.0, -14.0), (+25.0, -25.0, -14.0), (+25.0, +25.0, -14.0), (-25.0, +25.0, -14.0)]
    ring_t = [(-24.0, -24.0, +0.04), (+24.0, -24.0, +0.04), (+24.0, +24.0, +0.04), (-24.0, +24.0, +0.04)]
    b.add_loft("mega", "urb_retaining_concrete", [ring_b, ring_t])
    b.add_box("shell", "urb_retaining_concrete", (0.0, 0.0, 0.08), (48.0, 48.0, 0.22))
    for sgn in (-1.0, 1.0):
        b.add_box("shell", "urb_retaining_concrete", (0.0, sgn * 23.6, 0.24), (48.0, 0.8, 0.42))

    # --- DUAL RECESSED STEEL MAG-RAIL FREIGHT TRACKS (Y = -12.0m & Y = -4.2m, full 48m length!) ---
    for ty in (-12.0, -4.2):
        # Recessed industrial grate bed & concrete cross-sleepers
        b.add_box("raw", "urb_grate_steel", (0.0, ty, 0.20), (47.8, 2.8, 0.04))
        for ry in (-1.15, +1.15):
            b.add_box("frame", "urb_gunmetal_mech", (0.0, ty + ry, 0.28), (48.0, 0.18, 0.18))
        for sx in range(-22, 23, 3):
            b.add_box("detail", "urb_retaining_concrete", (float(sx), ty, 0.21), (0.42, 3.2, 0.06))
        # Beveled brushed-steel industrial clearance curbing along rail edge (ZERO car paint!)
        b.add_box("frame", "urb_champagne_gold", (0.0, ty - 1.95, 0.205), (47.0, 0.22, 0.03))
        b.add_box("frame", "urb_champagne_gold", (0.0, ty + 1.95, 0.205), (47.0, 0.22, 0.03))

    # --- HEAVY CONCRETE & GUNMETAL FREIGHT DEPOT SHED (North half: Y in [+5.5, +21.5], 44×16×14.5m) ---
    b.add_box("mega", "urb_retaining_concrete", (0.0, +13.5, 4.0), (43.6, 16.0, 7.6))
    b.add_box("mega", "urb_slate_titanium", (0.0, +13.5, 10.6), (44.2, 16.6, 5.8))
    # Sawtooth industrial roof monitor skylights (opaque obsidian-glaze louvers, ZERO glass!)
    for mx in (-14.0, 0.0, +14.0):
        b.add_box("shell", "urb_gunmetal_mech", (mx, +13.5, 14.4), (11.5, 14.2, 2.2))
        b.add_box("frame", "urb_obsidian_glaze", (mx, +6.3, 14.4), (10.2, 0.35, 1.5))
    # Heavy vertical gunmetal structural ribs & 4 armored roll-up freight loading docks on -Y face!
    for rx in (-20.0, -10.0, 0.0, +10.0, +20.0):
        b.add_box("frame", "urb_gunmetal_mech", (rx, +5.2, 7.0), (1.1, 1.0, 13.6))
    f_signs = ["mag_lock_deck", "hangar_bay_01", "danger_high_voltage", "deep_core_bore"]
    for bi, bx in enumerate((-15.0, -5.0, +5.0, +15.0)):
        b.add_box("frame", "urb_gunmetal_mech", (bx, +5.4, 3.3), (6.6, 0.65, 6.2))
        for si in range(5):
            b.add_box("shell", "urb_slate_titanium", (bx, +5.55, 2.6 + si * 0.72), (5.8, 0.22, 0.52))
        b.add_box("raw", "urb_emi_amber", (bx, +5.05, 6.6), (6.2, 0.16, 0.14))
        b.add_box("frame", "urb_gunmetal_mech", (bx, +5.15, 8.4), (5.6, 0.30, 1.15))
        b.add_atlas_quad((bx, +4.98, 8.4), 5.2, 0.94, atlas="signage", region=f_signs[bi], facing="-Y")
    # Industrial hazard stripe band & overhead utility conduits along freight shed facade
    b.add_atlas_quad((0.0, +5.02, 10.6), 38.0, 0.78, atlas="signage", region="hazard_trim", facing="-Y")
    b.add_pipe("smooth", "urb_gunmetal_mech", (-21.5, +4.85, 11.8), (+21.5, +4.85, 11.8), 0.28, segments=8)

    # --- TWIN HEAVY TRAVELING OVERHEAD GANTRY CRANE BRIDGES (Spanning across rail tracks!) ---
    for gx in (-13.5, +11.5):
        # Twin angled portal A-frame legs standing cleanly on south (-19.2) & north (+3.2) rail crane tracks
        for ly in (-19.0, +2.6):
            b.add_box("mega", "urb_gunmetal_mech", (gx, ly, 1.0), (5.2, 1.8, 1.6))
            b.add_pipe("frame", "urb_gunmetal_mech", (gx - 1.8, ly, 1.6), (gx - 0.5, ly, 17.6), 0.42, segments=8)
            b.add_pipe("frame", "urb_gunmetal_mech", (gx + 1.8, ly, 1.6), (gx + 0.5, ly, 17.6), 0.42, segments=8)
        # Massive double-girder gantry bridge beam in weathered champagne-gold/ochre industrial steel!
        b.add_box("shell", "urb_champagne_gold", (gx - 0.75, -8.2, 18.2), (0.85, 25.4, 2.2))
        b.add_box("shell", "urb_champagne_gold", (gx + 0.75, -8.2, 18.2), (0.85, 25.4, 2.2))
        b.add_box("frame", "urb_gunmetal_mech", (gx, -8.2, 19.5), (2.6, 24.0, 0.55))
        # Hanging container spreader trolley + amber warning beacon
        ty_trol = -12.0 if gx < 0 else -4.2
        b.add_box("shell", "urb_slate_titanium", (gx, ty_trol, 16.2), (3.4, 3.6, 1.8))
        b.add_box("frame", "urb_gunmetal_mech", (gx, ty_trol, 11.8), (6.4, 2.6, 0.65))
        for cx_off in (-2.6, +2.6):
            b.add_pipe("frame", "urb_rubber_fender", (gx + cx_off, ty_trol, 15.5), (gx + cx_off, ty_trol, 12.0), 0.06, segments=6)
        b.add_box("raw", "urb_emi_amber", (gx, -20.8, 19.2), (1.8, 0.45, 0.45))
        b.add_box("raw", "urb_emi_amber", (gx, +4.4, 19.2), (1.8, 0.45, 0.45))

    # --- STACKED MULTI-TONE ISO INTERMODAL SHIPPING CONTAINERS & YARD FLOODLIGHT MASTS ---
    containers = [
        (-13.5, -12.0, 1.65, "urb_slate_titanium"),
        (-13.5, -12.0, 4.45, "urb_awning_terracotta"),
        (+11.5, -4.2, 1.65, "urb_champagne_gold"),
        (-1.5, -18.5, 1.65, "urb_slate_titanium"),
        (-1.5, -18.5, 4.45, "urb_retaining_concrete"),
        (+18.5, -18.5, 1.65, "urb_awning_terracotta"),
        (-19.5, -4.2, 1.65, "urb_gunmetal_mech"),
    ]
    for cx, cy, cz, cmat in containers:
        b.add_box("shell", cmat, (cx, cy, cz), (6.4, 2.6, 2.65))
        b.add_box("frame", "urb_gunmetal_mech", (cx, cy, cz), (6.52, 2.72, 0.25))
    # Corner tall industrial yard floodlight towers
    for fx in (-22.0, +22.0):
        b.add_prism("frame", "urb_gunmetal_mech", (fx, -22.0, 7.5), 0.42, 0.22, 14.8, segments=8)
        b.add_box("shell", "urb_slate_titanium", (fx, -22.0, 15.0), (2.2, 0.8, 0.65))
        b.add_box("raw", "urb_emi_warm_lamp", (fx, -21.55, 14.9), (1.9, 0.14, 0.42))

    # Wave 6F Tier-3 Working-Class Heavy Freight Rail Yard & Gantry Dock Engineering (Hero >= 35k tris, tracks clear!)
    a = t3.Tier3Adapter(b, palette=_URB_T3_PALETTE)
    # 1. Heavy bolted splice anchor plates, hydraulic manifolds, rotary valves & breaker panels on freight shed wall
    for rx in (-20.0, -10.0, 0.0, +10.0, +20.0):
        t3.add_recessed_hex_bolt_plate(
            a, center=(rx, +4.68, 2.2), width=0.92, height=0.72, thick=0.04,
            cols=3, rows=2, bolt_r=0.022, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_gusset_bracket_rib(
            a, center=(rx, +4.72, 11.2), length=0.78, height=0.68, thick=0.06, flange_w=0.18,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
    for px in (-10.0, +10.0):
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(px, +4.78, 11.8), pipe_r=0.22, bend_r=0.44, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, -math.pi * 0.5), pipe_mat="gunmetal", flange_mat="frame", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(px + 1.2, +4.82, 1.55), radius=0.22, spokes=5, stem_h=0.20,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_industrial_toggle_breaker_panel(
            a, center=(px - 1.2, +4.90, 1.65), width=0.52, height=0.68, depth=0.14, cols=4, rows=2,
            rot=(0.0, 0.0, 0.0), panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
        )
        t3.add_corrugated_ribbed_sheet_panel(
            a, center=(px, +5.02, 12.6), width=8.2, height=2.2, depth=0.12, ribs=16,
            rot=(0.0, 0.0, 0.0), sheet_mat="frame", frame_mat="gunmetal", rivet_mat="chrome",
        )
    # 2. Gantry crane A-frame machined base flanges, upper Fresnel beacons & braided hoist power looms
    for gx in (-13.5, +11.5):
        for ly in (-19.0, +2.6):
            t3.add_machined_anchor_flange(
                a, center=(gx - 1.8, ly, 1.82), outer_r=0.62, inner_r=0.38, height=0.14,
                bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
            t3.add_machined_anchor_flange(
                a, center=(gx + 1.8, ly, 1.82), outer_r=0.62, inner_r=0.38, height=0.14,
                bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
        t3.add_fresnel_strobe_beacon(
            a, center=(gx, -19.8, 19.62), radius=0.14, height=0.22,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(gx, +3.6, 19.62), radius=0.14, height=0.22,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
        t3.add_braided_hose_loom(
            a, p0=(gx, -18.0, 17.5), p1=(gx, -11.5, 16.9),
            p2=(gx, -4.8, 16.9), p3=(gx, +1.8, 17.5),
            radius=0.075, strands=3, n_clamps=6, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
        )
    # 3. Flush yard storm-drain trenches along freight apron & recessed container tie-down D-rings
    for dx in (-16.0, 0.0, +16.0):
        t3.add_grated_trench_frame(
            a, center=(dx, +0.4, 0.19), length=5.20, width=0.52, depth=0.09, bar_pitch=0.15,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
        t3.add_tie_down_d_ring_recess(
            a, center=(dx, -8.1, 0.19), size=0.56, depth=0.06, ring_r=0.16,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
        )

    return b.finish(collection=collection)


# ===========================================================================
# Catalog, In-Memory Cache API & Standalone GLB Export (16 Modules!)
# ===========================================================================
URBAN_STREET_CATALOG: list[dict[str, Any]] = [
    {"id": "urb_boulevard_4lane_32m",       "builder": build_urb_boulevard_4lane_32m,       "desc": "32×32m Sci-Fi Grand Pedestrian Promenade & Raised Mag-Transit Concourse w/ recessed glowing mag-rails, titanium planters & glass-brass guardrails (ZERO car lanes/crosswalks!)"},
    {"id": "urb_intersection_plaza_32m",    "builder": build_urb_intersection_plaza_32m,    "desc": "32×32m Architectural Civic Concourse Junction & Octagonal Plaza Square w/ curved titanium canopy ribs, central water-monument & holo kiosk (ZERO traffic lights/crosswalks!)"},
    {"id": "urb_side_street_24m",           "builder": build_urb_side_street_24m,           "desc": "24×12m Intimate Sci-Fi Pedestrian Arcade & Service Lane w/ flagged stone deck, central cable-trench grates & warm curb LEDs (ZERO car paint!)"},
    {"id": "urb_back_alley_16m",            "builder": build_urb_back_alley_16m,            "desc": "16×6m gritty concrete service alley w/ central drain trench, pipes, transformers, shutters & cables"},
    {"id": "urb_city_block_plinth_48m",     "builder": build_urb_city_block_plinth_48m,     "desc": "48×48m seamless paved granite/terrazzo superblock deck slab w/ flush perimeter curb & -14m battered retaining skirt"},
    {"id": "urb_highway_viaduct_48m",       "builder": build_urb_highway_viaduct_48m,       "desc": "48×18m Futuristic Elevated Mag-Transit & Skyway Viaduct (Z=+14m, -28m deep bedrock/seabed piers) w/ twin recessed glowing mag-rails & glass baffles"},
    {"id": "urb_highway_onramp_40m",        "builder": build_urb_highway_onramp_40m,        "desc": "40×10.5m sloped Mag-Skyway Guideway Ramp bridging smoothly Z=+14m -> Z=0m w/ glowing mag-rails"},
    {"id": "urb_shopfront_arcade_24m",      "builder": build_urb_shopfront_arcade_24m,      "desc": "24×8m ground-floor glazed storefront arcade w/ 6 distinct signage tiles, multi-tone awnings & warm interiors"},
    {"id": "urb_grand_civic_stairs_16m",    "builder": build_urb_grand_civic_stairs_16m,    "desc": "16×20m monumental 2-flight civic stairway (+8m rise) w/ step lighting, landing & parallel ramp"},
    {"id": "urb_pedestrian_skywalk_24m",    "builder": build_urb_pedestrian_skywalk_24m,    "desc": "24×5.2m enclosed glass-and-titanium elevated pedestrian skybridge linking urban terraces"},
    {"id": "urb_harbor_promenade_quay_48m", "builder": build_urb_harbor_promenade_quay_48m, "desc": "48×24m clean heavy poured-concrete marine seawall, lower docking quay, wide stairs & upper boardwalk"},
    {"id": "urb_dense_midrise_row_48m",     "builder": build_urb_dense_midrise_row_48m,     "desc": "48×26m continuous 3-building shoulder-to-shoulder mid-rise city block over 7 varied ground-floor shops"},
    {"id": "urb_courtyard_block_48m",       "builder": build_urb_courtyard_block_48m,       "desc": "48×48m perimeter courtyard block w/ hollow sunken pedestrian plaza, skylight atrium & stepped 4-7F wings"},
    {"id": "urb_transit_hub_plaza_48m",     "builder": build_urb_transit_hub_plaza_48m,     "desc": "48×48m enterable multi-modal transit concourse w/ vaulted glass-titanium canopy, holo departures & escalators"},
    {"id": "urb_commercial_galleria_48m",   "builder": build_urb_commercial_galleria_48m,   "desc": "48×48m terraced shopping galleria block w/ stepped rooftop promenades, glazed clerestory roof & arcades"},
    {"id": "urb_freight_rail_yard_48m",     "builder": build_urb_freight_rail_yard_48m,     "desc": "48×48m Heavy Concrete & Gunmetal industrial freight depot, mag-rail tracks & twin traveling gantry cranes"},
]


def build_urban_street_cache(*, twilight: bool = False) -> dict[str, bpy.types.Mesh]:
    """Builds all 16 Urban Street Kit meshes (+ 2 storefront signage/awning render permutations)
    IN-MEMORY with 100% live scanned PBR shaders."""
    mats = build_urban_street_materials(twilight=twilight)
    cache: dict[str, bpy.types.Mesh] = {}
    for spec in URBAN_STREET_CATALOG:
        pid = spec["id"]
        obj = spec["builder"](mats)
        mesh = obj.data
        mesh.use_fake_user = True
        cache[pid] = mesh
        bpy.data.objects.remove(obj, do_unlink=True)
    # Build 2 additional storefront signage/awning UV permutations so adjacent shopfront arcades NEVER repeat!
    for v_idx in (1, 2):
        obj = build_urb_shopfront_arcade_24m(mats, sign_variant=v_idx)
        mesh = obj.data
        mesh.use_fake_user = True
        cache[f"urb_shopfront_arcade_24m__v{v_idx}"] = mesh
        bpy.data.objects.remove(obj, do_unlink=True)
    return cache


def export_all_urban_street_kit(
    out_dir: str = URB_OUT_DIR,
    part_ids: list[str] | None = None,
) -> dict[str, Any]:
    os.makedirs(out_dir, exist_ok=True)
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    wanted = set(part_ids) if part_ids else None
    mats = build_urban_street_materials(twilight=False)
    manifest: dict[str, Any] = {
        "schema_version": "1.0.0",
        "kit_id": "urban_street_kit",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "ue_content_folder": URB_UE_FOLDER,
        "parts": [],
    }

    for spec in URBAN_STREET_CATALOG:
        pid = spec["id"]
        if wanted is not None and pid not in wanted:
            continue
        t0 = time.time()
        obj = spec["builder"](mats)
        glb_path = os.path.join(out_dir, f"{pid}.glb")
        export_glb(obj, glb_path)
        mesh = obj.data
        mesh.calc_loop_triangles()
        tris = len(mesh.loop_triangles)
        verts = len(mesh.vertices)
        xs = [v.co.x for v in mesh.vertices]
        ys = [v.co.y for v in mesh.vertices]
        zs = [v.co.z for v in mesh.vertices]
        rec = {
            "id": pid,
            "description": spec["desc"],
            "visual_glb": os.path.relpath(glb_path, PROJECT).replace(os.sep, "/"),
            "ue_static_mesh": f"{URB_UE_FOLDER}/SM_{pid}.SM_{pid}",
            "triangles": tris,
            "vertices": verts,
            "size_bytes": os.path.getsize(glb_path),
            "bounds_min": [round(min(xs), 2), round(min(ys), 2), round(min(zs), 2)],
            "bounds_max": [round(max(xs), 2), round(max(ys), 2), round(max(zs), 2)],
            "material_slots": [m.name for m in mesh.materials if m is not None],
            "build_s": round(time.time() - t0, 2),
        }
        manifest["parts"].append(rec)
        print(
            f"[urban_street_kit] Exported {pid}.glb | tris={tris:,} | "
            f"bounds_x=[{rec['bounds_min'][0]}, {rec['bounds_max'][0]}] "
            f"bounds_y=[{rec['bounds_min'][1]}, {rec['bounds_max'][1]}] "
            f"bounds_z=[{rec['bounds_min'][2]}, {rec['bounds_max'][2]}] | "
            f"{rec['size_bytes']//1024} KB | {rec['build_s']}s",
            flush=True,
        )
        bpy.data.objects.remove(obj, do_unlink=True)

    man_path = os.path.join(out_dir, "urban_street_kit_manifest.json")
    with open(man_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    print(f"[urban_street_kit] Wrote manifest ({len(manifest['parts'])} parts): {man_path}", flush=True)
    return manifest


if __name__ == "__main__":
    export_all_urban_street_kit()

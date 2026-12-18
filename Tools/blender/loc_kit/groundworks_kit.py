"""Engineered Groundworks & Earth-Sculpting Modular PBR Kit (`groundworks_kit.py`).

Builds and exports 12 high-detail, world-aligned dual-scale scanned-PBR ground-design
and earth-sculpting modules into `SourceAssets/generated/loc_kit/groundworks_kit/`:
  1.  gw_concrete_terrace_pad_24m      - 24m x 24m poured-concrete terrace deck w/ -8m battered skirt & curbs
  2.  gw_concrete_terrace_pad_12m      - 12m x 12m compact battered concrete terrace pad w/ -6m retaining skirt
  3.  gw_paved_road_straight_16m       - 16m x 9m asphalt road w/ raised concrete sidewalks, gutters & -3m skirt
  4.  gw_paved_road_intersection_16m   - 16m x 16m 4-way paved intersection, crosswalks, ramps & storm grates
  5.  gw_metal_walkway_deck_8m         - 8m x 3m bolted steel & rusty-grate elevated walkway w/ -6m piers
  6.  gw_concrete_grand_stairs_8m      - 8m wide x 4m rise battered concrete terraced stairs w/ handrails & lights
  7.  gw_access_ramp_12m               - 12m x 6m heavy vehicle/cargo ramp (3.6m rise) w/ anti-slip treads & -5m walls
  8.  gw_gravel_dirt_track_16m         - 16m x 6m frontier gravel/earth approach road w/ concrete track ties & bollards
  9.  gw_retaining_embankment_wall_16m - 16m x 8m tall stepped battered concrete retaining wall w/ buttresses & rail
  10. gw_plaza_courtyard_tile_16m      - 16m x 16m stone-and-concrete paved courtyard plaza w/ linear lights & drains
  11. gw_perimeter_security_fence_12m  - 12m Jersey-barrier base + brushed-steel security fence + floodlight posts
  12. gw_culvert_footbridge_12m        - 12m concrete-and-steel pedestrian/utility gully bridge w/ -5.5m abutments

All 5 Permanent Manmade Design Laws (`Docs/MODULAR_GRAMMAR.md`) enforced 100%:
  - Dual-scale world-aligned CC0 scanned PBR (`concrete_brutalist`, `asphalt_pad`,
    `brushed_titanium`, `rusty_grate`, `sandstone_block`, `desert_dirt`, `weathered_wood`,
    `painted_steel`) with Arden temperate moss/rain weathering & crisp bevels
  - ZERO bare/clay slabs, ZERO `dark_metal` (diamond-plate) bleed anywhere
  - Distinct material datablock per slot + Blender 5.2.1-safe bmesh + box UVs

ALWAYS run on AWS GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/groundworks_kit.py \\
      --sync-out SourceAssets/generated/loc_kit/groundworks_kit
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

from loc_kit import greeble_detail_lib as gdl  # noqa: E402
from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

# 100% Opaque Nanite-safe Tier-3 semantic material palette for GroundworksBuilder (ZERO glass!)
_GW_T3_PALETTE: dict[str, str] = {
    "hull": "gw_titanium_satin",
    "gunmetal": "gw_titanium_forged",
    "frame": "gw_titanium_satin",
    "dark": "gw_seam_dark",
    "chrome": "gw_titanium_satin",
    "brass": "gw_paint_amber",
    "copper": "gw_paint_amber",
    "rubber": "gw_seam_dark",
    "fabric": "gw_concrete_retaining",
    "wood": "gw_weathered_timber",
    "concrete": "gw_concrete_curb",
    "grate": "gw_rusty_grate",
    "ceramic": "gw_plaza_stone",
    "accent": "gw_paint_amber",
    "accent_red": "gw_paint_amber",
    "accent_blue": "gw_titanium_satin",
    "hazard": "gw_paint_amber",
    "emi_cyan": "gw_emi_cyan",
    "emi_amber": "gw_emi_amber",
    "emi_warm": "gw_emi_warm",
    "emi_red": "gw_emi_amber",
    "emi_green": "gw_emi_cyan",
    "ui_screen": "gw_signage_plate",
    "signage": "gw_signage_plate",
}

_GW_T3_BUCKET_MAP: dict[str, str] = {
    "heavy": "heavy",
    "plate": "slab",
    "mech": "steel",
    "fine": "fine",
    "smooth": "raw",
    "raw": "raw",
}

GW_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "groundworks_kit")
GW_UE_FOLDER = "/Game/Art/Modular/groundworks_kit"

# ---------------------------------------------------------------------------
# 1. Bevel Buckets & Canonical Material Slots (100% Distinct Datablocks!)
# ---------------------------------------------------------------------------
# (bevel_width_m, bevel_segments, sharp_angle_deg)
GW_BUCKETS: dict[str, tuple[float, int, float]] = {
    "heavy":  (0.048, 2, 26.0),  # Battered retaining walls, terrace plinths, abutments, Jersey barriers
    "slab":   (0.022, 2, 26.0),  # Concrete deck slabs, sidewalks, stair treads, curbs, stone pavers
    "steel":  (0.014, 2, 28.0),  # I-beams, stanchions, handrails, fence posts, utility conduits
    "fine":   (0.006, 1, 30.0),  # Drain grate bars, tie-down lugs, bollards, light housings, bolts
    "raw":    (0.0,   0, 34.0),  # Painted road stripes, emissive strips, signage plates, smooth earth
}

GW_SLOTS: list[str] = [
    "gw_concrete_deck",       # Board-formed architectural poured concrete deck & slabs (concrete_brutalist)
    "gw_concrete_retaining",  # Darker damp mossy battered retaining skirt & embankment concrete (concrete_brutalist)
    "gw_concrete_curb",       # Lighter chamfered precast concrete curbs, sidewalks & stair treads (concrete_brutalist)
    "gw_asphalt_road",        # Weathered cracked tarmac / industrial freight carriageway (asphalt_pad)
    "gw_plaza_stone",         # Honed warm-slate architectural courtyard stone slabs (sandstone_block)
    "gw_gravel_earth",        # Compacted frontier gravel & crushed-rock roadbed (desert_dirt + temperate earth tint)
    "gw_titanium_satin",      # Satin brushed architectural titanium handrails, bridge rails & fence posts (brushed_titanium)
    "gw_titanium_forged",     # Dark forged structural steel I-beams, piers, brackets & caps (brushed_titanium)
    "gw_rusty_grate",         # Real CC0 scanned industrial metal grating strictly for drain grates & catwalks (rusty_grate)
    "gw_weathered_timber",    # Weathered dark cedar/timber frontier approach road bollards (weathered_wood)
    "gw_paint_amber",         # Weathered industrial safety yellow-ochre lane dashes & curb markings (painted_steel)
    "gw_paint_white",         # Worn traffic-paint white crosswalk bars & lane edge lines (painted_steel)
    "gw_seam_dark",           # Deep recessed expansion-joint & shadow-groove sealant (concrete_brutalist dark)
    "gw_emi_amber",           # Warm amber LED bollard rings, step-nosing lights & warning reflectors
    "gw_emi_warm",            # Crisp warm-white architectural plaza strip & security floodlight lenses
    "gw_emi_cyan",            # Subtle recessed Arden Concord slate-cyan plaza accent channel
    "gw_signage_plate",       # Crisp scifi_signage_atlas.png warning stencils (ZERO blank screens!)
]
GW_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(GW_SLOTS)}


# ---------------------------------------------------------------------------
# 2. World-Aligned Dual-Scale Scanned PBR Shader System (ZERO dark_metal!)
# ---------------------------------------------------------------------------
def _make_gw_world_pbr(
    name: str,
    base_id: str,
    *,
    tint: tuple[float, float, float] = (1.0, 1.0, 1.0),
    macro_scale: float = 0.12,
    detail_scale: float = 0.40,
    detail_blend: float = 0.50,
    metallic: float = 0.0,
    rough_lo: float = 0.58,
    rough_hi: float = 0.94,
    rough_bias: float = 0.0,
    bump_strength: float = 0.92,
    bump_distance: float = 0.09,
    moss_amount: float = 0.24,
    rain_streak: float = 0.18,
    ao_distance: float = 2.0,
    ao_strength: float = 0.68,
    edge_wear: float = 0.28,
    desat_raw: float | None = None,
    val_boost: float = 1.0,
    is_metal: bool = False,
) -> bpy.types.Material:
    """Dual-scale world-aligned box-projected scanned CC0 PBR material tuned for Arden."""
    assert base_id != "dark_metal", "FORBIDDEN: dark_metal diamond-plate bleed is banned!"
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mats_meta = pbr.list_available_materials()
    spec = mats_meta[base_id]
    maps = spec.get("maps", {})

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (
        max(0.0, min(1.0, tint[0])),
        max(0.0, min(1.0, tint[1])),
        max(0.0, min(1.0, tint[2])),
        1.0,
    )
    mat.metallic = metallic
    mat.roughness = 0.5 * (rough_lo + rough_hi)

    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1700, 120)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1380, 120)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.42 if not is_metal else 0.52)
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.0)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1620, 0)

    mp_m = nt.nodes.new("ShaderNodeMapping")
    mp_m.location = (-1320, 320)
    mp_m.inputs["Scale"].default_value = (macro_scale, macro_scale, macro_scale)
    nt.links.new(geom.outputs["Position"], mp_m.inputs["Vector"])

    mp_d = nt.nodes.new("ShaderNodeMapping")
    mp_d.location = (-1320, -40)
    mp_d.inputs["Scale"].default_value = (detail_scale, detail_scale, detail_scale)
    nt.links.new(geom.outputs["Position"], mp_d.inputs["Vector"])

    def _box_tex(slot_key: str, cs: str, vec_out, loc):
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
        n.projection_blend = 0.26
        nt.links.new(vec_out, n.inputs["Vector"])
        return n

    col_m = _box_tex("col", "sRGB", mp_m.outputs["Vector"], (-1020, 520))
    col_d = _box_tex("col", "sRGB", mp_d.outputs["Vector"], (-1020, 220))
    ao_d = _box_tex("ao", "Non-Color", mp_d.outputs["Vector"], (-1020, -80))
    rgh_m = _box_tex("rough", "Non-Color", mp_m.outputs["Vector"], (-1020, -380))
    rgh_d = _box_tex("rough", "Non-Color", mp_d.outputs["Vector"], (-1020, -640))
    nor_d = _box_tex("nor_gl", "Non-Color", mp_d.outputs["Vector"], (-1020, -920))
    dsp_m = _box_tex("disp", "Non-Color", mp_m.outputs["Vector"], (-1020, -1180))
    dsp_d = _box_tex("disp", "Non-Color", mp_d.outputs["Vector"], (-1020, -1440))

    # Macro world breakup noise (kills tiling across 16m-24m slabs and long roads!)
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-740, 820)
    n_macro.inputs["Scale"].default_value = 0.095
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.64
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    n_mid = nt.nodes.new("ShaderNodeTexNoise")
    n_mid.location = (-740, 1020)
    n_mid.inputs["Scale"].default_value = 0.42
    n_mid.inputs["Detail"].default_value = 7.0
    n_mid.inputs["Roughness"].default_value = 0.68
    nt.links.new(geom.outputs["Position"], n_mid.inputs["Vector"])

    macro_f = pbr._mix_float(nt, 0.45, n_macro.outputs["Fac"], n_mid.outputs["Fac"], loc=(-520, 880))

    # 1. Dual-scale scanned albedo + tint + AO
    if col_m is not None and col_d is not None:
        raw_col = pbr._mix_rgba(nt, "MIX", detail_blend, col_m.outputs["Color"], col_d.outputs["Color"], loc=(-680, 420))
    elif col_d is not None:
        raw_col = col_d.outputs["Color"]
    elif col_m is not None:
        raw_col = col_m.outputs["Color"]
    else:
        raw_col = tint

    if not isinstance(raw_col, tuple) and (desat_raw is not None or abs(val_boost - 1.0) > 1e-3):
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.location = (-480, 420)
        hsv.inputs["Saturation"].default_value = 1.0 if desat_raw is None else float(desat_raw)
        hsv.inputs["Value"].default_value = float(val_boost)
        nt.links.new(raw_col, hsv.inputs["Color"])
        raw_col = hsv.outputs["Color"]

    col_sock = pbr._mix_rgba(nt, "MULTIPLY", 1.0, raw_col, tint, loc=(-280, 420))
    if ao_d is not None:
        col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.52, col_sock, ao_d.outputs["Color"], loc=(-100, 420))

    # Organic macro weathering modulation (breaks up long road & pad runs)
    macro_tint = pbr._mix_rgba(
        nt, "MIX", macro_f,
        (0.84, 0.85, 0.82),
        (1.09, 1.08, 1.04),
        loc=(-100, 740), clamp_result=False,
    )
    col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.72, col_sock, macro_tint, loc=(120, 460))

    # 2. Roughness
    if rgh_m is not None and rgh_d is not None:
        r_base = pbr._mix_float(nt, detail_blend, rgh_m.outputs["Color"], rgh_d.outputs["Color"], loc=(-580, -480))
    elif rgh_d is not None:
        r_base = rgh_d.outputs["Color"]
    else:
        r_base = 0.5 * (rough_lo + rough_hi)
    r_add = pbr._math(nt, "ADD", r_base, rough_bias, loc=(-360, -480))
    r_var = pbr._math(nt, "MULTIPLY", pbr._math(nt, "SUBTRACT", macro_f, 0.5, loc=(-360, -300)), 0.22, loc=(-200, -300))
    r_comb = pbr._math(nt, "ADD", r_add, r_var, loc=(-40, -440))
    rough_sock = pbr._map_range(nt, r_comb, rough_lo, rough_hi, rough_lo, rough_hi, loc=(160, -440), clamp=True)
    metal_sock = pbr._math(nt, "ADD", float(metallic), 0.0, loc=(160, -620), use_clamp=True)

    # 3. Normal & Dual-Scale Relief Bump
    normal_sock = None
    if nor_d is not None and bump_strength > 1e-4:
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (-560, -920)
        nmap.inputs["Strength"].default_value = bump_strength * 0.75
        nt.links.new(nor_d.outputs["Color"], nmap.inputs["Color"])
        normal_sock = nmap.outputs["Normal"]
    if dsp_m is not None and bump_strength > 1e-4:
        bm1 = nt.nodes.new("ShaderNodeBump")
        bm1.location = (-320, -1080)
        bm1.inputs["Strength"].default_value = bump_strength * 0.62
        bm1.inputs["Distance"].default_value = bump_distance * 1.4
        nt.links.new(dsp_m.outputs["Color"], bm1.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, bm1.inputs["Normal"])
        normal_sock = bm1.outputs["Normal"]
    if dsp_d is not None and bump_strength > 1e-4:
        bm2 = nt.nodes.new("ShaderNodeBump")
        bm2.location = (-80, -1180)
        bm2.inputs["Strength"].default_value = bump_strength * 0.52
        bm2.inputs["Distance"].default_value = bump_distance * 0.55
        nt.links.new(dsp_d.outputs["Color"], bm2.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, bm2.inputs["Normal"])
        normal_sock = bm2.outputs["Normal"]

    # 4. Crevice AO Grime + Edge Wear + Arden Temperate Moss & Vertical Rain Streaks
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (120, 60)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    ao_node = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_node.samples = 8
    ao_node.only_local = True
    ao_node.location = (320, 260)
    ao_node.inputs["Distance"].default_value = ao_distance
    ao_cav = pbr._map_range(
        nt, pbr._math(nt, "SUBTRACT", 1.0, ao_node.outputs["AO"], loc=(480, 260)),
        0.08, 0.72, 0.0, 1.0, loc=(640, 260),
    )

    if ao_strength > 1e-3:
        g_fac = pbr._math(nt, "MULTIPLY", ao_cav, ao_strength * 0.56, loc=(800, 260), use_clamp=True)
        col_sock = pbr._mix_rgba(nt, "MIX", g_fac, col_sock, (0.09, 0.10, 0.09), loc=(980, 440))
        rough_sock = pbr._mix_float(nt, g_fac, rough_sock, 0.92, loc=(980, -380))

    if edge_wear > 1e-3:
        ew = pbr._map_range(nt, geom.outputs["Pointiness"], 0.515, 0.60, 0.0, edge_wear * 0.45, loc=(640, 680))
        ew_col = (0.76, 0.78, 0.80) if is_metal else (0.64, 0.63, 0.60)
        col_sock = pbr._mix_rgba(nt, "MIX", ew, col_sock, ew_col, loc=(1140, 500))
        if is_metal:
            rough_sock = pbr._mix_float(nt, ew, rough_sock, 0.24, loc=(1140, -300))

    # Subtle vertical rain-streaking on walls & retaining skirts
    if rain_streak > 1e-3:
        mp_r = nt.nodes.new("ShaderNodeMapping")
        mp_r.location = (120, -140)
        mp_r.inputs["Scale"].default_value = (0.85, 0.85, 0.14)
        nt.links.new(geom.outputs["Position"], mp_r.inputs["Vector"])
        n_rain = nt.nodes.new("ShaderNodeTexNoise")
        n_rain.location = (320, -140)
        n_rain.inputs["Scale"].default_value = 1.4
        n_rain.inputs["Detail"].default_value = 5.0
        nt.links.new(mp_r.outputs["Vector"], n_rain.inputs["Vector"])
        abs_nz = pbr._math(nt, "ABSOLUTE", sep_n.outputs["Z"], loc=(320, 40))
        vert_mask = pbr._map_range(nt, abs_nz, 0.22, 0.62, 1.0, 0.0, loc=(480, 40), interp="SMOOTHSTEP")
        r_mask = pbr._map_range(nt, n_rain.outputs["Fac"], 0.44, 0.76, 0.0, 1.0, loc=(480, -140), interp="SMOOTHSTEP")
        rain_f = pbr._math(
            nt, "MULTIPLY",
            pbr._math(nt, "MULTIPLY", vert_mask, r_mask, loc=(660, -60), use_clamp=True),
            rain_streak, loc=(820, -60), use_clamp=True,
        )
        col_sock = pbr._mix_rgba(nt, "MIX", rain_f, col_sock, (0.08, 0.09, 0.08), loc=(1180, 320))
        rough_sock = pbr._mix_float(nt, rain_f, rough_sock, 0.48, loc=(1180, -480))

    # Arden temperate mossy weathering in crevices & damp edges
    if moss_amount > 1e-3:
        up_m = pbr._map_range(nt, sep_n.outputs["Z"], 0.48, 0.88, 0.0, 1.0, loc=(480, 120), interp="SMOOTHSTEP")
        m_n = pbr._map_range(nt, macro_f, 0.42, 0.76, 0.0, 1.0, loc=(480, -240), interp="SMOOTHSTEP")
        # Concentrate moss near joints & crevices + outer slopes
        moss_f = pbr._math(
            nt, "MULTIPLY",
            pbr._math(nt, "MULTIPLY", up_m, m_n, loc=(680, 100), use_clamp=True),
            moss_amount, loc=(860, 100), use_clamp=True,
        )
        col_sock = pbr._mix_rgba(nt, "MIX", moss_f, col_sock, (0.09, 0.16, 0.07), loc=(1260, 420))
        rough_sock = pbr._mix_float(nt, moss_f, rough_sock, 0.93, loc=(1260, -420))
        metal_sock = pbr._mix_float(nt, moss_f, metal_sock, 0.0, loc=(1260, -620))

    nt.links.new(col_sock, bsdf.inputs["Base Color"])
    nt.links.new(rough_sock, bsdf.inputs["Roughness"])
    nt.links.new(metal_sock, bsdf.inputs["Metallic"])
    if normal_sock is not None:
        nt.links.new(normal_sock, bsdf.inputs["Normal"])

    mat.use_fake_user = True
    return mat


def build_groundworks_materials(prefix: str = "GW") -> dict[str, bpy.types.Material]:
    """Builds all 17 distinct groundworks scanned-PBR material datablocks (ZERO clay / ZERO dark_metal!)."""
    mats: dict[str, bpy.types.Material] = {}

    mats["gw_concrete_deck"] = _make_gw_world_pbr(
        f"{prefix}_concrete_deck", "concrete_brutalist",
        tint=(0.56, 0.56, 0.54), macro_scale=0.11, detail_scale=0.36, detail_blend=0.52,
        metallic=0.0, rough_lo=0.62, rough_hi=0.94, rough_bias=0.02,
        bump_strength=0.96, bump_distance=0.09, moss_amount=0.18, rain_streak=0.16,
        ao_distance=2.2, ao_strength=0.70, edge_wear=0.30, desat_raw=0.45, val_boost=1.18,
    )
    mats["gw_concrete_retaining"] = _make_gw_world_pbr(
        f"{prefix}_concrete_retaining", "concrete_brutalist",
        tint=(0.40, 0.41, 0.39), macro_scale=0.09, detail_scale=0.30, detail_blend=0.54,
        metallic=0.0, rough_lo=0.60, rough_hi=0.95, rough_bias=0.02,
        bump_strength=1.10, bump_distance=0.13, moss_amount=0.38, rain_streak=0.34,
        ao_distance=2.8, ao_strength=0.76, edge_wear=0.26, desat_raw=0.40, val_boost=1.08,
    )
    mats["gw_concrete_curb"] = _make_gw_world_pbr(
        f"{prefix}_concrete_curb", "concrete_brutalist",
        tint=(0.68, 0.67, 0.64), macro_scale=0.14, detail_scale=0.44, detail_blend=0.50,
        metallic=0.0, rough_lo=0.60, rough_hi=0.92, rough_bias=0.0,
        bump_strength=0.86, bump_distance=0.075, moss_amount=0.14, rain_streak=0.14,
        ao_distance=1.6, ao_strength=0.65, edge_wear=0.34, desat_raw=0.42, val_boost=1.22,
    )
    mats["gw_asphalt_road"] = _make_gw_world_pbr(
        f"{prefix}_asphalt_road", "asphalt_pad",
        tint=(0.24, 0.25, 0.27), macro_scale=0.10, detail_scale=0.38, detail_blend=0.55,
        metallic=0.0, rough_lo=0.68, rough_hi=0.96, rough_bias=0.02,
        bump_strength=1.05, bump_distance=0.085, moss_amount=0.08, rain_streak=0.06,
        ao_distance=1.8, ao_strength=0.64, edge_wear=0.14, desat_raw=0.32, val_boost=1.15,
    )
    mats["gw_plaza_stone"] = _make_gw_world_pbr(
        f"{prefix}_plaza_stone", "sandstone_block",
        tint=(0.54, 0.55, 0.52), macro_scale=0.14, detail_scale=0.42, detail_blend=0.50,
        metallic=0.0, rough_lo=0.58, rough_hi=0.90, rough_bias=-0.02,
        bump_strength=0.92, bump_distance=0.07, moss_amount=0.16, rain_streak=0.10,
        ao_distance=1.8, ao_strength=0.64, edge_wear=0.22, desat_raw=0.36, val_boost=1.10,
    )
    mats["gw_gravel_earth"] = _make_gw_world_pbr(
        f"{prefix}_gravel_earth", "desert_dirt",
        tint=(0.30, 0.28, 0.23), macro_scale=0.12, detail_scale=0.46, detail_blend=0.56,
        metallic=0.0, rough_lo=0.78, rough_hi=0.98, rough_bias=0.04,
        bump_strength=1.12, bump_distance=0.11, moss_amount=0.24, rain_streak=0.06,
        ao_distance=1.6, ao_strength=0.62, edge_wear=0.08, desat_raw=0.54, val_boost=0.92,
    )
    mats["gw_titanium_satin"] = _make_gw_world_pbr(
        f"{prefix}_titanium_satin", "brushed_titanium",
        tint=(0.64, 0.68, 0.72), macro_scale=0.20, detail_scale=0.56, detail_blend=0.34,
        metallic=0.82, rough_lo=0.24, rough_hi=0.56, rough_bias=-0.06,
        bump_strength=0.60, bump_distance=0.04, moss_amount=0.05, rain_streak=0.08,
        ao_distance=1.4, ao_strength=0.58, edge_wear=0.38, desat_raw=0.22, val_boost=2.10, is_metal=True,
    )
    mats["gw_titanium_forged"] = _make_gw_world_pbr(
        f"{prefix}_titanium_forged", "brushed_titanium",
        tint=(0.20, 0.23, 0.26), macro_scale=0.20, detail_scale=0.54, detail_blend=0.34,
        metallic=0.86, rough_lo=0.28, rough_hi=0.64, rough_bias=-0.04,
        bump_strength=0.68, bump_distance=0.045, moss_amount=0.08, rain_streak=0.10,
        ao_distance=1.6, ao_strength=0.62, edge_wear=0.44, desat_raw=0.20, val_boost=1.95, is_metal=True,
    )
    mats["gw_rusty_grate"] = _make_gw_world_pbr(
        f"{prefix}_rusty_grate", "rusty_grate",
        tint=(0.56, 0.50, 0.46), macro_scale=0.36, detail_scale=1.10, detail_blend=0.62,
        metallic=0.72, rough_lo=0.38, rough_hi=0.86, rough_bias=0.02,
        bump_strength=1.15, bump_distance=0.065, moss_amount=0.10, rain_streak=0.08,
        ao_distance=1.2, ao_strength=0.68, edge_wear=0.40, desat_raw=0.72, val_boost=1.18, is_metal=True,
    )
    mats["gw_weathered_timber"] = _make_gw_world_pbr(
        f"{prefix}_weathered_timber", "weathered_wood",
        tint=(0.44, 0.34, 0.24), macro_scale=0.28, detail_scale=0.72, detail_blend=0.55,
        metallic=0.0, rough_lo=0.64, rough_hi=0.94, rough_bias=0.02,
        bump_strength=0.96, bump_distance=0.06, moss_amount=0.22, rain_streak=0.14,
        ao_distance=1.2, ao_strength=0.58, edge_wear=0.18, desat_raw=0.65, val_boost=1.02,
    )
    mats["gw_paint_amber"] = _make_gw_world_pbr(
        f"{prefix}_paint_amber", "painted_steel",
        tint=(0.86, 0.56, 0.10), macro_scale=0.28, detail_scale=0.72, detail_blend=0.48,
        metallic=0.08, rough_lo=0.52, rough_hi=0.86, rough_bias=0.04,
        bump_strength=0.52, bump_distance=0.03, moss_amount=0.04, rain_streak=0.04,
        ao_distance=1.0, ao_strength=0.42, edge_wear=0.24, desat_raw=0.28, val_boost=1.65,
    )
    mats["gw_paint_white"] = _make_gw_world_pbr(
        f"{prefix}_paint_white", "painted_steel",
        tint=(0.82, 0.82, 0.78), macro_scale=0.28, detail_scale=0.72, detail_blend=0.48,
        metallic=0.04, rough_lo=0.56, rough_hi=0.90, rough_bias=0.06,
        bump_strength=0.50, bump_distance=0.03, moss_amount=0.04, rain_streak=0.04,
        ao_distance=1.0, ao_strength=0.40, edge_wear=0.20, desat_raw=0.18, val_boost=1.70,
    )
    mats["gw_seam_dark"] = _make_gw_world_pbr(
        f"{prefix}_seam_dark", "concrete_brutalist",
        tint=(0.10, 0.11, 0.11), macro_scale=0.16, detail_scale=0.50, detail_blend=0.50,
        metallic=0.0, rough_lo=0.78, rough_hi=0.98, rough_bias=0.08,
        bump_strength=0.80, bump_distance=0.06, moss_amount=0.14, rain_streak=0.0,
        ao_distance=1.4, ao_strength=0.70, edge_wear=0.0, desat_raw=0.25, val_boost=0.85,
    )
    mats["gw_emi_amber"] = pbr.get_emissive_material(f"{prefix}_emi_amber", (1.00, 0.62, 0.18), strength=6.5)
    mats["gw_emi_warm"] = pbr.get_emissive_material(f"{prefix}_emi_warm", (1.00, 0.88, 0.64), strength=5.8)
    mats["gw_emi_cyan"] = pbr.get_emissive_material(f"{prefix}_emi_cyan", (0.28, 0.84, 0.96), strength=5.2)
    mats["gw_signage_plate"] = mk._make_atlas_material(
        f"{prefix}_signage_plate", mk.SIGNAGE_ATLAS_PATH,
        emission_strength=1.8, roughness=0.34, base_mult=0.55,
    )

    for m in mats.values():
        m.use_fake_user = True
    return mats


# ---------------------------------------------------------------------------
# 3. Hard-Surface Groundworks Mesh Builder (Blender 5.2.1-Safe)
# ---------------------------------------------------------------------------
class GroundworksBuilder:
    """Builds a single finished Groundworks mesh with bevel buckets, weighted normals & box UVs."""

    def __init__(self, name: str, mats: dict[str, bpy.types.Material]) -> None:
        self.name = name
        self.mats = mats
        self.buckets: dict[str, bmesh.types.BMesh] = {}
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
        return self.bm(_GW_T3_BUCKET_MAP.get(bucket, "fine"))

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
        mat: str = "gw_titanium_satin",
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
        self._assign_mat([f for f in bm.faces if all(v in vset for v in f.verts)], mat)

    def chamfer_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        cut: float = 0.02,
        mat: str = "gw_titanium_satin",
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
        mat: str = "gw_titanium_satin",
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
        self._assign_mat(faces, mat)

    def cylinder(
        self,
        center: tuple[float, float, float],
        radius: float,
        height: float,
        mat: str = "gw_titanium_forged",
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
        self._assign_mat([f for f in bm.faces if all(v in vset for v in f.verts)], mat)

    def sphere(
        self,
        center: tuple[float, float, float],
        radius: float | tuple[float, float, float],
        mat: str = "gw_titanium_forged",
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
        self._assign_mat([f for f in bm.faces if all(v in vset for v in f.verts)], mat)

    def beam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        depth: float,
        mat: str = "gw_titanium_satin",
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
        self._assign_mat([f for f in bm.faces if all(v in vset for v in f.verts)], mat)

    def tube(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float,
        mat: str = "gw_titanium_forged",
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
        self._assign_mat([f for f in bm.faces if all(v in vset for v in f.verts)], mat)

    def ring(
        self,
        center: tuple[float, float, float],
        r_out: float,
        r_in: float,
        height: float,
        mat: str = "gw_titanium_forged",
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
        self._assign_mat(faces, mat)

    def lathe(
        self,
        profile_rz: list[tuple[float, float]],
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        segs: int = 24,
        mat: str = "gw_titanium_forged",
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
        self._assign_mat(faces, mat)

    def sweep_polyline(
        self,
        pts: list[Vector],
        radius: float,
        ring_segs: int = 12,
        mat: str = "gw_seam_dark",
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
        self._assign_mat(faces, mat)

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
        mat: str = "gw_concrete_retaining",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        self.chamfer_box(center, (width, depth, thick), cut=min(width, depth, thick) * 0.22, mat=mat, bucket="raw", rot=rot)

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
        base_yaw = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}.get(facing, 0.0)
        self.box(center, (width, 0.008, height), mat="gw_signage_plate", bucket="raw", rot=(tilt_x, roll_y, base_yaw + yaw_z))

    def bm(self, bucket: str) -> bmesh.types.BMesh:
        b = self.buckets.get(bucket)
        if b is None:
            b = bmesh.new()
            self.buckets[bucket] = b
        return b

    def _assign_mat(self, faces, slot: str) -> None:
        mi = GW_SLOT_IDX[slot]
        for f in faces:
            f.material_index = mi

    def add_box(
        self,
        bucket: str,
        slot: str,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        sx, sy, sz = size
        if sx <= 1e-4 or sy <= 1e-4 or sz <= 1e-4:
            return
        bm = self.bm(bucket)
        mat = (
            Matrix.Translation(Vector(center))
            @ Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix().to_4x4()
            @ Matrix.Diagonal((sx, sy, sz, 1.0))
        )
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
        vset = set(res["verts"])
        self._assign_mat([f for f in bm.faces if all(v in vset for v in f.verts)], slot)

    def add_box_bounds(
        self,
        bucket: str,
        slot: str,
        x0: float,
        y0: float,
        z0: float,
        x1: float,
        y1: float,
        z1: float,
    ) -> None:
        cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
        sx, sy, sz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
        self.add_box(bucket, slot, (cx, cy, cz), (sx, sy, sz))

    def add_frustum_box(
        self,
        bucket: str,
        slot: str,
        z0: float,
        z1: float,
        bot_bounds: tuple[float, float, float, float],
        top_bounds: tuple[float, float, float, float],
    ) -> None:
        """Battered rectangular frustum from bottom (x0,y0,x1,y1) at z0 to top (x0,y0,x1,y1) at z1."""
        bx0, by0, bx1, by1 = bot_bounds
        tx0, ty0, tx1, ty1 = top_bounds
        pts = [
            (bx0, by0, z0), (bx1, by0, z0), (bx1, by1, z0), (bx0, by1, z0),
            (tx0, ty0, z1), (tx1, ty0, z1), (tx1, ty1, z1), (tx0, ty1, z1),
        ]
        faces_idx = (
            (0, 3, 2, 1),
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (2, 3, 7, 6),
            (0, 4, 7, 3),
            (1, 2, 6, 5),
        )
        bm = self.bm(bucket)
        vs = [bm.verts.new(Vector(p)) for p in pts]
        mi = GW_SLOT_IDX[slot]
        for fi in faces_idx:
            try:
                f = bm.faces.new([vs[i] for i in fi])
                f.material_index = mi
            except ValueError:
                pass

    def add_prism_xy(
        self,
        bucket: str,
        slot: str,
        poly_xy: list[tuple[float, float]],
        z0: float,
        z1: float,
    ) -> None:
        n = len(poly_xy)
        if n < 3 or abs(z1 - z0) < 1e-4:
            return
        if z0 > z1:
            z0, z1 = z1, z0
        bm = self.bm(bucket)
        bot = [bm.verts.new(Vector((x, y, z0))) for (x, y) in poly_xy]
        top = [bm.verts.new(Vector((x, y, z1))) for (x, y) in poly_xy]
        mi = GW_SLOT_IDX[slot]
        for fverts in [list(reversed(bot)), top]:
            try:
                f = bm.faces.new(fverts)
                f.material_index = mi
            except ValueError:
                pass
        for i in range(n):
            j = (i + 1) % n
            try:
                f = bm.faces.new((bot[i], bot[j], top[j], top[i]))
                f.material_index = mi
            except ValueError:
                pass

    def add_prism_xz(
        self,
        bucket: str,
        slot: str,
        poly_xz: list[tuple[float, float]],
        y0: float,
        y1: float,
    ) -> None:
        n = len(poly_xz)
        if n < 3 or abs(y1 - y0) < 1e-4:
            return
        if y0 > y1:
            y0, y1 = y1, y0
        bm = self.bm(bucket)
        v0 = [bm.verts.new(Vector((x, y0, z))) for (x, z) in poly_xz]
        v1 = [bm.verts.new(Vector((x, y1, z))) for (x, z) in poly_xz]
        mi = GW_SLOT_IDX[slot]
        for fverts in [v0, list(reversed(v1))]:
            try:
                f = bm.faces.new(fverts)
                f.material_index = mi
            except ValueError:
                pass
        for i in range(n):
            j = (i + 1) % n
            try:
                f = bm.faces.new((v0[i], v1[i], v1[j], v0[j]))
                f.material_index = mi
            except ValueError:
                pass

    def add_prism_yz(
        self,
        bucket: str,
        slot: str,
        poly_yz: list[tuple[float, float]],
        x0: float,
        x1: float,
    ) -> None:
        n = len(poly_yz)
        if n < 3 or abs(x1 - x0) < 1e-4:
            return
        if x0 > x1:
            x0, x1 = x1, x0
        bm = self.bm(bucket)
        v0 = [bm.verts.new(Vector((x0, y, z))) for (y, z) in poly_yz]
        v1 = [bm.verts.new(Vector((x1, y, z))) for (y, z) in poly_yz]
        mi = GW_SLOT_IDX[slot]
        for fverts in [list(reversed(v0)), v1]:
            try:
                f = bm.faces.new(fverts)
                f.material_index = mi
            except ValueError:
                pass
        for i in range(n):
            j = (i + 1) % n
            try:
                f = bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
                f.material_index = mi
            except ValueError:
                pass

    def add_cylinder(
        self,
        bucket: str,
        slot: str,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        r0: float,
        r1: float | None = None,
        segs: int = 12,
    ) -> None:
        if r1 is None:
            r1 = r0
        a = Vector(p0)
        b = Vector(p1)
        axis = b - a
        if axis.length < 1e-5:
            return
        d = axis.normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        e1 = d.cross(ref).normalized()
        e2 = d.cross(e1).normalized()
        bm = self.bm(bucket)
        mi = GW_SLOT_IDX[slot]
        r_bot, r_top = [], []
        for i in range(segs):
            th = math.tau * i / segs
            ca, sa = math.cos(th), math.sin(th)
            rad_v = e1 * ca + e2 * sa
            r_bot.append(bm.verts.new(a + rad_v * r0))
            r_top.append(bm.verts.new(b + rad_v * r1))
        for fverts in [list(reversed(r_bot)), r_top]:
            try:
                f = bm.faces.new(fverts)
                f.material_index = mi
            except ValueError:
                pass
        for i in range(segs):
            j = (i + 1) % segs
            try:
                f = bm.faces.new((r_bot[i], r_bot[j], r_top[j], r_top[i]))
                f.material_index = mi
            except ValueError:
                pass

    def add_grate_panel(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        z_top: float,
        *,
        bar_along: str = "x",
        bar_pitch: float = 0.24,
        depth: float = 0.14,
    ) -> None:
        """Recessed drainage trench / steel grating with real 3D slotted bars & perimeter frame."""
        # Dark trough bottom + side steel frame rim
        self.add_box_bounds("raw", "gw_seam_dark", x0, y0, z_top - depth, x1, y1, z_top - depth + 0.03)
        ft = 0.055
        self.add_box_bounds("fine", "gw_titanium_forged", x0, y0, z_top - 0.06, x1, y0 + ft, z_top)
        self.add_box_bounds("fine", "gw_titanium_forged", x0, y1 - ft, z_top - 0.06, x1, y1, z_top)
        self.add_box_bounds("fine", "gw_titanium_forged", x0, y0, z_top - 0.06, x0 + ft, y1, z_top)
        self.add_box_bounds("fine", "gw_titanium_forged", x1 - ft, y0, z_top - 0.06, x1, y1, z_top)
        # Solid grated plate slightly recessed + physical steel cross-bars
        self.add_box_bounds("raw", "gw_rusty_grate", x0 + ft, y0 + ft, z_top - 0.045, x1 - ft, y1 - ft, z_top - 0.012)
        if bar_along == "x":
            span = max(0.2, y1 - y0 - 2 * ft)
            n_bars = max(2, int(span / bar_pitch))
            for k in range(1, n_bars):
                yy = y0 + ft + (span * k / n_bars)
                self.add_box_bounds("fine", "gw_rusty_grate", x0 + ft, yy - 0.022, z_top - 0.055, x1 - ft, yy + 0.022, z_top - 0.002)
        else:
            span = max(0.2, x1 - x0 - 2 * ft)
            n_bars = max(2, int(span / bar_pitch))
            for k in range(1, n_bars):
                xx = x0 + ft + (span * k / n_bars)
                self.add_box_bounds("fine", "gw_rusty_grate", xx - 0.022, y0 + ft, z_top - 0.055, xx + 0.022, y1 - ft, z_top - 0.002)

    def add_bollard(
        self,
        x: float,
        y: float,
        z_base: float,
        *,
        height: float = 0.95,
        radius: float = 0.13,
        lit: bool = True,
        timber: bool = False,
    ) -> None:
        """Sculpted architectural safety bollard with bolted base plate & optional warm amber ring."""
        self.add_cylinder("fine", "gw_titanium_forged", (x, y, z_base - 0.06), (x, y, z_base + 0.06), radius * 1.45, radius * 1.35, segs=10)
        body_slot = "gw_weathered_timber" if timber else "gw_titanium_satin"
        self.add_cylinder("steel", body_slot, (x, y, z_base + 0.05), (x, y, z_base + height - 0.14), radius, radius * 0.92, segs=10)
        if lit:
            self.add_cylinder("raw", "gw_emi_amber", (x, y, z_base + height - 0.14), (x, y, z_base + height - 0.06), radius * 0.95, radius * 0.95, segs=10)
        else:
            self.add_cylinder("fine", "gw_paint_amber", (x, y, z_base + height - 0.16), (x, y, z_base + height - 0.07), radius * 0.96, radius * 0.96, segs=10)
        self.add_cylinder("fine", "gw_titanium_forged", (x, y, z_base + height - 0.06), (x, y, z_base + height), radius * 0.98, radius * 0.72, segs=10)

    def add_railing_run(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        *,
        height: float = 1.12,
        post_spacing: float = 2.0,
        kickplate: bool = True,
        under_light: bool = False,
    ) -> None:
        """Industrial brushed-titanium handrail run (supports flat OR sloped stairs/ramps!)."""
        a = Vector(p0)
        b = Vector(p1)
        delta = b - a
        length = delta.length
        if length < 0.25:
            return
        n_spans = max(1, int(round(length / post_spacing)))
        # Vertical stanchions
        for k in range(n_spans + 1):
            t = k / n_spans
            base = a.lerp(b, t)
            self.add_box("fine", "gw_titanium_forged", (base.x, base.y, base.z + 0.03), (0.16, 0.16, 0.06))
            self.add_cylinder("steel", "gw_titanium_forged", tuple(base), (base.x, base.y, base.z + height), 0.038, 0.035, segs=8)
        # Top handrail + 2 horizontal knee rails
        self.add_cylinder("steel", "gw_titanium_satin", (a.x, a.y, a.z + height), (b.x, b.y, b.z + height), 0.042, 0.042, segs=10)
        self.add_cylinder("fine", "gw_titanium_satin", (a.x, a.y, a.z + height * 0.62), (b.x, b.y, b.z + height * 0.62), 0.024, 0.024, segs=8)
        self.add_cylinder("fine", "gw_titanium_satin", (a.x, a.y, a.z + height * 0.32), (b.x, b.y, b.z + height * 0.32), 0.022, 0.022, segs=8)
        if kickplate:
            self.add_cylinder("fine", "gw_titanium_forged", (a.x, a.y, a.z + 0.09), (b.x, b.y, b.z + 0.09), 0.035, 0.035, segs=6)
        if under_light:
            self.add_cylinder("raw", "gw_emi_amber", (a.x, a.y, a.z + height - 0.06), (b.x, b.y, b.z + height - 0.06), 0.015, 0.015, segs=6)

    def _apply_mod(self, obj: bpy.types.Object, kind: str, **kwargs) -> None:
        mod = obj.modifiers.new(kind, kind)
        for k, v in kwargs.items():
            setattr(mod, k, v)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)

    def _project_box_uvs(self, mesh: bpy.types.Mesh) -> None:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        uv_layer = bm.loops.layers.uv.verify()
        sign_mi = GW_SLOT_IDX["gw_signage_plate"]
        for f in bm.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            if f.material_index == sign_mi:
                # Map cleanly onto warning stencil region of scifi_signage_atlas.png
                coords = [l.vert.co for l in f.loops]
                if ax >= ay and ax >= az:
                    us, vs = [c.y for c in coords], [c.z for c in coords]
                elif ay >= az:
                    us, vs = [c.x for c in coords], [c.z for c in coords]
                else:
                    us, vs = [c.x for c in coords], [c.y for c in coords]
                u0, u1 = min(us), max(us)
                v0, v1 = min(vs), max(vs)
                du, dv = max(u1 - u0, 1e-4), max(v1 - v0, 1e-4)
                for l, cu, cv in zip(f.loops, us, vs):
                    # Crisp industrial caution / sector banner panel (top-left quadrant of signage atlas)
                    l[uv_layer].uv = (0.04 + 0.42 * ((cu - u0) / du), 0.54 + 0.42 * ((cv - v0) / dv))
            else:
                for l in f.loops:
                    c = l.vert.co
                    if az >= ax and az >= ay:
                        l[uv_layer].uv = (c.x * 0.5, c.y * 0.5)
                    elif ax >= ay:
                        l[uv_layer].uv = (c.y * 0.5, c.z * 0.5)
                    else:
                        l[uv_layer].uv = (c.x * 0.5, c.z * 0.5)
        bm.to_mesh(mesh)
        bm.free()

    def finish(self) -> bpy.types.Mesh:
        """Applies per-bucket angle bevels, smooth/weighted normals, joins cleanly, and projects UVs."""
        bucket_objs: list[bpy.types.Object] = []
        for bname, bm in sorted(self.buckets.items()):
            if len(bm.verts) == 0:
                bm.free()
                continue
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            mesh = bpy.data.meshes.new(f"{self.name}_{bname}")
            bm.to_mesh(mesh)
            bm.free()
            for slot in GW_SLOTS:
                mesh.materials.append(self.mats[slot])
            obj = bpy.data.objects.new(mesh.name, mesh)
            bpy.context.scene.collection.objects.link(obj)

            width, segs, angle = GW_BUCKETS[bname]
            if width > 0.0:
                self._apply_mod(
                    obj, "BEVEL",
                    width=width, segments=segs, limit_method="ANGLE",
                    angle_limit=math.radians(angle), use_clamp_overlap=True, harden_normals=False,
                )
            obj.data.shade_smooth()
            if hasattr(obj.data, "set_sharp_from_angle"):
                obj.data.set_sharp_from_angle(angle=math.radians(max(angle, 38.0)))
            try:
                self._apply_mod(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=65, mode="FACE_AREA")
            except Exception:
                pass
            bucket_objs.append(obj)

        self.buckets.clear()
        if not bucket_objs:
            raise RuntimeError(f"GroundworksBuilder '{self.name}' emitted zero geometry!")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()
        obj = bpy.context.view_layer.objects.active
        bpy.ops.object.material_slot_remove_unused()

        mesh = obj.data
        mesh.name = self.name
        self._project_box_uvs(mesh)
        mesh.calc_loop_triangles()
        mesh.use_fake_user = True
        bpy.data.objects.remove(obj, do_unlink=True)
        return mesh


# ---------------------------------------------------------------------------
# 4. Twelve Engineered Groundworks Module Builders
# ---------------------------------------------------------------------------

def _build_terrace_pad(
    b: GroundworksBuilder,
    *,
    half_w: float,
    skirt_depth: float,
    flare: float,
    grid_n: int,
    opening_w: float,
    rib_count_side: int,
) -> None:
    """Shared sculpted concrete terrace pad generator (24m & 12m variants)."""
    # 1. Deep battered retaining concrete skirt plunging smoothly into hillsides!
    b.add_frustum_box(
        "heavy", "gw_concrete_retaining",
        z0=-skirt_depth, z1=-0.42,
        bot_bounds=(-half_w - flare, -half_w - flare, half_w + flare, half_w + flare),
        top_bounds=(-half_w, -half_w, half_w, half_w),
    )
    # Recessed dark expansion-seam sub-base immediately beneath deck tiles
    b.add_box_bounds("raw", "gw_seam_dark", -half_w, -half_w, -0.45, half_w, half_w, -0.04)

    # 2. Chamfered individual poured-concrete deck slabs separated by crisp 6cm expansion seams!
    tile_w = (2.0 * half_w) / grid_n
    seam = 0.035
    for ix in range(grid_n):
        for iy in range(grid_n):
            x0 = -half_w + ix * tile_w + seam
            x1 = -half_w + (ix + 1) * tile_w - seam
            y0 = -half_w + iy * tile_w + seam
            y1 = -half_w + (iy + 1) * tile_w - seam
            b.add_box_bounds("slab", "gw_concrete_deck", x0, y0, -0.42, x1, y1, 0.0)

    # 3. Tapered exterior concrete counterfort buttress ribs along all 4 skirt flanks
    rib_span = 2.0 * half_w - 2.4
    for i in range(rib_count_side):
        pos = -0.5 * rib_span + (rib_span * i / max(1, rib_count_side - 1))
        # South (-Y) & North (+Y) ribs
        for sgn in (-1.0, 1.0):
            poly_yz = [
                (sgn * (half_w + flare * 1.18), -skirt_depth),
                (sgn * (half_w + 0.45), -0.45),
                (sgn * (half_w - 0.15), -0.45),
                (sgn * (half_w - 0.15), -skirt_depth),
            ]
            if sgn < 0:
                poly_yz.reverse()
            b.add_prism_yz("heavy", "gw_concrete_retaining", poly_yz, pos - 0.36, pos + 0.36)
            # Steel drainage weep-pipe stub near mid-height
            b.add_cylinder(
                "fine", "gw_titanium_forged",
                (pos, sgn * (half_w + flare * 0.48), -skirt_depth * 0.48),
                (pos, sgn * (half_w + flare * 0.72), -skirt_depth * 0.50),
                0.11, 0.11, segs=8,
            )
        # West (-X) & East (+X) ribs
        for sgn in (-1.0, 1.0):
            poly_xz = [
                (sgn * (half_w + flare * 1.18), -skirt_depth),
                (sgn * (half_w + 0.45), -0.45),
                (sgn * (half_w - 0.15), -0.45),
                (sgn * (half_w - 0.15), -skirt_depth),
            ]
            if sgn < 0:
                poly_xz.reverse()
            b.add_prism_xz("heavy", "gw_concrete_retaining", poly_xz, pos - 0.36, pos + 0.36)
            # Track M1: Steel drainage weep-pipe stub on East/West flanks too!
            b.add_cylinder(
                "fine", "gw_titanium_forged",
                (sgn * (half_w + flare * 0.48), pos, -skirt_depth * 0.48),
                (sgn * (half_w + flare * 0.72), pos, -skirt_depth * 0.50),
                0.11, 0.11, segs=8,
            )
    # Track M1: Multi-course formwork reveal grooves, tie-rod anchor plates, bolted steel buttress caps
    # & continuous perimeter under-lip utility conduits on ALL 4 battered concrete retaining flanks!
    for sgn in (-1.0, 1.0):
        gdl.gw_add_formwork_and_conduit_strip(
            b, -half_w + 0.4, +half_w - 0.4,
            sgn * half_w, sgn * (half_w + flare), -0.45, -skirt_depth + 0.35,
            facing="+Y" if sgn > 0 else "-Y", add_conduit=True,
        )
        gdl.gw_add_formwork_and_conduit_strip(
            b, -half_w + 0.4, +half_w - 0.4,
            sgn * half_w, sgn * (half_w + flare), -0.45, -skirt_depth + 0.35,
            facing="+X" if sgn > 0 else "-X", add_conduit=True,
        )
        # Forged-titanium collar plates anchoring the top of every counterfort rib
        for i in range(rib_count_side):
            pos = -0.5 * rib_span + (rib_span * i / max(1, rib_count_side - 1))
            b.add_box("steel", "gw_titanium_forged", (pos, sgn * (half_w + 0.25), -0.55), (0.86, 0.56, 0.26))
            b.add_box("steel", "gw_titanium_forged", (sgn * (half_w + 0.25), pos, -0.55), (0.56, 0.86, 0.26))

    # 4. Perimeter beveled safety curbs with clean cardinal vehicle/walkway openings!
    curb_w = 0.56
    curb_h = 0.34
    ho = 0.5 * opening_w
    for sgn in (-1.0, 1.0):
        # X-parallel curbs (North/South) split around centered opening
        y_lo = half_w - curb_w if sgn > 0 else -half_w
        y_hi = half_w if sgn > 0 else -half_w + curb_w
        for (x_a, x_b) in ((-half_w, -ho), (ho, half_w)):
            b.add_box_bounds("slab", "gw_concrete_curb", x_a, y_lo, -0.04, x_b, y_hi, curb_h)
            # Weathered yellow safety curb cap near entry lip
            lip_x = x_b - 0.85 if x_b < 0 else x_a
            b.add_box_bounds("raw", "gw_paint_amber", lip_x, y_lo + 0.06, curb_h - 0.005, lip_x + 0.85, y_hi - 0.06, curb_h + 0.014)
        # Y-parallel curbs (East/West) split around centered opening
        x_lo = half_w - curb_w if sgn > 0 else -half_w
        x_hi = half_w if sgn > 0 else -half_w + curb_w
        for (y_a, y_b) in ((-half_w + curb_w, -ho), (ho, half_w - curb_w)):
            b.add_box_bounds("slab", "gw_concrete_curb", x_lo, y_a, -0.04, x_hi, y_b, curb_h)
            lip_y = y_b - 0.85 if y_b < 0 else y_a
            b.add_box_bounds("raw", "gw_paint_amber", x_lo + 0.06, lip_y, curb_h - 0.005, x_hi - 0.06, lip_y + 0.85, curb_h + 0.014)

    # 5. Recessed perimeter storm-drain grates along all 4 sides
    drain_off = half_w - 1.18
    drain_len = min(4.2, (half_w - ho) * 0.68)
    for sgn in (-1.0, 1.0):
        b.add_grate_panel(-drain_len * 0.5, sgn * drain_off - 0.28, drain_len * 0.5, sgn * drain_off + 0.28, 0.005, bar_along="y")
        b.add_grate_panel(sgn * drain_off - 0.28, -drain_len * 0.5, sgn * drain_off + 0.28, drain_len * 0.5, 0.005, bar_along="x")

    # 6. Four corner safety bollards & tie-down steel anchor plates
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cx, cy = sx * (half_w - 0.85), sy * (half_w - 0.85)
            b.add_bollard(cx, cy, 0.0, height=0.92, radius=0.14, lit=True)
            # Corner deck tie-down pit frame
            b.add_box("fine", "gw_titanium_forged", (sx * (half_w - 2.2), sy * (half_w - 2.2), 0.015), (0.65, 0.65, 0.05))


def build_gw_concrete_terrace_pad_24m(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    b = GroundworksBuilder("gw_concrete_terrace_pad_24m", mats)
    _build_terrace_pad(b, half_w=12.0, skirt_depth=8.0, flare=1.9, grid_n=4, opening_w=8.0, rib_count_side=5)
    # Extra central utility manhole & cross-trench drainage channel on 24m pad
    b.add_cylinder("fine", "gw_titanium_forged", (0.0, 0.0, -0.02), (0.0, 0.0, 0.025), 0.72, 0.72, segs=14)

    # Wave 6F Tier-3 AAA 24m Terrace Pad Working Infrastructure (Hero >= 35k tris, strictly inside [-14.2..14.2, -14.2..14.2, -8.0..0.92])
    a = t3.Tier3Adapter(b, palette=_GW_T3_PALETTE)
    # 1. Four cardinal perimeter grated storm-drainage trenches flush at deck openings (Z=0.0)
    for sgn in (-1.0, 1.0):
        t3.add_grated_trench_frame(
            a, center=(0.0, sgn * 10.6, 0.0), length=5.20, width=0.54, depth=0.09, bar_pitch=0.14,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
        t3.add_grated_trench_frame(
            a, center=(sgn * 10.6, 0.0, 0.0), length=5.20, width=0.54, depth=0.09, bar_pitch=0.14,
            rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
    # 2. Corner machined anchor flanges & flush recessed cargo tie-down D-rings
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            t3.add_machined_anchor_flange(
                a, center=(sx * 10.8, sy * 10.8, 0.0), outer_r=0.28, inner_r=0.15, height=0.08,
                bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
            t3.add_tie_down_d_ring_recess(
                a, center=(sx * 8.4, sy * 8.4, 0.02), size=0.44, depth=0.06, ring_r=0.12,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )
            t3.add_recessed_hex_bolt_plate(
                a, center=(sx * 4.2, sy * 4.2, 0.008), width=0.78, height=0.58, thick=0.020, cols=3, rows=2,
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
    # 3. Battered retaining-wall gussets, flanged weep-pipe manifolds, louver vents, coping trims & NEMA boxes
    for sgn in (-1.0, 1.0):
        for rx in (-6.0, 0.0, 6.0):
            t3.add_gusset_bracket_rib(
                a, center=(rx, sgn * 12.42, -2.2), length=0.82, height=0.74, thick=0.06, flange_w=0.18,
                lightening_holes=2, rot=(0.0, 0.0, math.pi * 0.5 if sgn > 0 else -math.pi * 0.5),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sgn * 6.0, -12.8, -3.6), pipe_r=0.14, bend_r=0.32, angle_deg=90.0, bolt_count=8,
            rot=(math.pi * 0.5, 0.0, 0.0), pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_angled_louver_vent_grille(
            a, center=(0.0, sgn * 12.55, -2.6), width=1.90, height=0.82, depth=0.13,
            blade_count=7, angle_deg=26.0, rot=(0.0, 0.0, 0.0 if sgn < 0 else math.pi),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
        t3.add_architectural_coping_drip_trim(
            a, center=(sgn * 8.0, -11.72, 0.34), length=7.40, width=0.54, height=0.10, joints=3,
            coping_mat="concrete", trim_mat="gunmetal", drip_mat="dark", cleat_mat="chrome",
        )
        t3.add_architectural_coping_drip_trim(
            a, center=(sgn * 8.0, +11.72, 0.34), length=7.40, width=0.54, height=0.10, joints=3,
            coping_mat="concrete", trim_mat="gunmetal", drip_mat="dark", cleat_mat="chrome",
        )
        t3.add_cable_gland_junction_box(
            a, center=(sgn * 12.40, 0.0, -1.65), width=0.38, height=0.30, depth=0.12, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, math.pi * 0.5 if sgn > 0 else -math.pi * 0.5),
            box_mat="frame", lid_mat="gunmetal", led_mat="emi_amber",
        )
    return b.finish()


def build_gw_concrete_terrace_pad_12m(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    b = GroundworksBuilder("gw_concrete_terrace_pad_12m", mats)
    _build_terrace_pad(b, half_w=6.0, skirt_depth=6.0, flare=1.35, grid_n=2, opening_w=4.8, rib_count_side=3)

    # Wave 4B Tier-3 AAA Groundworks Sub-Assemblies (Hero >= 35k tris, strictly within [-7.58..7.58, -7.58..7.58, -6.00..0.92])
    a = t3.Tier3Adapter(b, palette=_GW_T3_PALETTE)
    # 1. Four recessed 3D open-bar perimeter storm-drainage trenches along all 4 cardinal openings
    for sgn in (-1.0, 1.0):
        t3.add_grated_trench_frame(
            a, center=(0.0, sgn * 4.82, 0.0), length=2.40, width=0.52, depth=0.09, bar_pitch=0.11,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
        t3.add_grated_trench_frame(
            a, center=(sgn * 4.82, 0.0, 0.0), length=2.40, width=0.52, depth=0.09, bar_pitch=0.11,
            rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
    # 2. Four corner machined bollard anchor flanges & flush deck cargo tie-down D-ring recesses
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            t3.add_machined_anchor_flange(
                a, center=(sx * 5.15, sy * 5.15, 0.0), outer_r=0.24, inner_r=0.13, height=0.075,
                bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
            t3.add_tie_down_d_ring_recess(
                a, center=(sx * 3.80, sy * 3.80, 0.025), size=0.38, depth=0.06, ring_r=0.105,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )
    # 3. Four battered retaining flank structural gussets + flanged weep-pipe elbows + coping drip trims
    for sgn in (-1.0, 1.0):
        t3.add_gusset_bracket_rib(
            a, center=(0.0, sgn * 6.20, -1.65), length=0.72, height=0.68, thick=0.055, flange_w=0.16,
            lightening_holes=2, rot=(0.0, 0.0, math.pi * 0.5 if sgn > 0 else -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sgn * 2.80, -6.55, -2.88), pipe_r=0.11, bend_r=0.28, angle_deg=90.0, bolt_count=8,
            rot=(math.pi * 0.5, 0.0, 0.0), pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(6.55, sgn * 2.80, -2.88), pipe_r=0.11, bend_r=0.28, angle_deg=90.0, bolt_count=8,
            rot=(math.pi * 0.5, 0.0, math.pi * 0.5), pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_architectural_coping_drip_trim(
            a, center=(sgn * 4.20, -5.72, 0.34), length=3.40, width=0.52, height=0.10, joints=2,
            coping_mat="concrete", trim_mat="gunmetal", drip_mat="dark", cleat_mat="chrome",
        )
        t3.add_architectural_coping_drip_trim(
            a, center=(sgn * 4.20, 5.72, 0.34), length=3.40, width=0.52, height=0.10, joints=2,
            coping_mat="concrete", trim_mat="gunmetal", drip_mat="dark", cleat_mat="chrome",
        )
    # 4. Central recessed hex-bolt utility service hatches, side louver relief vents & NEMA utility boxes
    for sx in (-1.0, 1.0):
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 1.15, 0.0, 0.005), width=0.72, height=0.54, thick=0.022, cols=3, rows=2,
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_angled_louver_vent_grille(
            a, center=(0.0, sx * 6.38, -1.95), width=1.45, height=0.68, depth=0.12,
            blade_count=7, angle_deg=26.0, rot=(0.0, 0.0, 0.0 if sx < 0 else math.pi),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
        t3.add_cable_gland_junction_box(
            a, center=(sx * 6.24, 0.0, -1.25), width=0.36, height=0.28, depth=0.12, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            box_mat="frame", lid_mat="gunmetal", led_mat="emi_amber",
        )
    return b.finish()


def build_gw_paved_road_straight_16m(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """16m long (X: -8..+8) x 8.4m wide (Y: -4.2..+4.2) Concord Civic sci-fi pedestrian concourse.

    ZERO 21st-century car asphalt, ZERO yellow dashed car lanes, ZERO suburban sidewalks!
    Clean interlocking architectural stone-and-concrete pedestrian slabs, recessed grated utility
    channels, subtle recessed warm-white architectural edge guide-strips & chamfered low kerbs.
    """
    b = GroundworksBuilder("gw_paved_road_straight_16m", mats)
    # 1. Deep -3m battered concrete foundation skirt (vertical X ends for seamless tiling!)
    b.add_frustum_box(
        "heavy", "gw_concrete_retaining",
        z0=-3.0, z1=-0.24,
        bot_bounds=(-8.0, -5.4, 8.0, 5.4),
        top_bounds=(-8.0, -4.25, 8.0, 4.25),
    )
    # Recessed dark expansion-seam sub-base
    b.add_box_bounds("raw", "gw_seam_dark", -8.0, -4.20, -0.26, 8.0, 4.20, -0.04)

    # 2. Central Architectural Honed-Stone Pedestrian Promenade (Y: -2.28..+2.28, 4 large chamfered 4m bays!)
    for i in range(4):
        xa = -8.0 + i * 4.0 + 0.045
        xb = xa + 3.91
        # Split into 2 crisp asymmetric architectural paver courses (subtle modern sci-fi rhythm!)
        b.add_box_bounds("slab", "gw_plaza_stone", xa, -2.26, -0.18, xb, -0.04, 0.0)
        b.add_box_bounds("slab", "gw_plaza_stone", xa, 0.04, -0.18, xb, 2.26, 0.0)
        # Subtle recessed forged-steel inlay strip every 4m bay joint
        b.add_box_bounds("fine", "gw_titanium_forged", xa - 0.04, -2.26, -0.03, xa + 0.01, 2.26, 0.004)

    # 3. Recessed Slotted Utility & Stormwater Drainage Channels (Y = +-2.30..+-2.72) + Stepped Outer Deck Margins!
    for sgn in (-1.0, 1.0):
        gy0, gy1 = min(sgn * 2.28, sgn * 2.74), max(sgn * 2.28, sgn * 2.74)
        for bx in (-6.0, -2.0, 2.0, 6.0):
            b.add_grate_panel(bx - 1.92, gy0, bx + 1.92, gy1, 0.002, bar_along="x", bar_pitch=0.18, depth=0.12)
        # Subtle recessed brushed-steel channel + thin architectural warm LED guide strip along promenade border
        ly = sgn * 2.82
        b.add_box_bounds("fine", "gw_titanium_forged", -8.0, ly - 0.06, -0.04, 8.0, ly + 0.06, 0.008)
        for lx in (-4.0, 4.0):
            b.add_box_bounds("raw", "gw_emi_warm", lx - 1.35, ly - 0.024, -0.005, lx + 1.35, ly + 0.024, 0.012)
        # Clean chamfered architectural concrete outer promenade border (Y = +-2.88..+-4.22, flush stepped +0.06m -> +0.12m)
        my0, my1 = min(sgn * 2.88, sgn * 3.84), max(sgn * 2.88, sgn * 3.84)
        ky0, ky1 = min(sgn * 3.84, sgn * 4.22), max(sgn * 3.84, sgn * 4.22)
        for i in range(4):
            xa = -8.0 + i * 4.0 + 0.03
            xb = xa + 3.94
            b.add_box_bounds("slab", "gw_concrete_deck", xa, my0, -0.18, xb, my1, 0.04)
            b.add_box_bounds("slab", "gw_concrete_curb", xa, ky0, -0.16, xb, ky1, 0.14)
        # Minimal architectural low light-bollard only once per 16m bay edge (clean uncluttered silhouette!)
        b.add_bollard(0.0, sgn * 3.98, 0.14, height=0.72, radius=0.095, lit=True)

    # 4. Subtle recessed central utility access plate
    b.add_box_bounds("fine", "gw_titanium_forged", -0.55, -0.55, -0.02, 0.55, 0.55, 0.012)
    b.add_box_bounds("raw", "gw_seam_dark", -0.42, -0.42, -0.01, 0.42, 0.42, 0.016)

    # Wave 6F Tier-3 Working-Class Concourse Drainage, Expansion Hardware & Retaining Utility Detail
    # (Hero >= 35k tris, strictly inside [-8.0..8.0, -5.38..5.38, -3.0..0.86], full walking promenade 100% open!)
    a = t3.Tier3Adapter(b, palette=_GW_T3_PALETTE)
    for sgn in (-1.0, 1.0):
        # 1. Flush 3D open-bar storm-drain trench frames along both drainage gutters (Y = ±2.51)
        for bx in (-6.0, -2.0, 2.0, 6.0):
            t3.add_grated_trench_frame(
                a, center=(bx, sgn * 2.51, 0.0), length=3.70, width=0.44, depth=0.09, bar_pitch=0.14,
                frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
            )
        # 2. Curb coping drip trims, bollard anchor flanges & Fresnel low-profile marker caps (z <= 0.85)
        t3.add_architectural_coping_drip_trim(
            a, center=(0.0, sgn * 4.03, 0.14), length=15.6, width=0.36, height=0.06, joints=4,
            coping_mat="concrete", trim_mat="gunmetal", drip_mat="dark", cleat_mat="chrome",
        )
        t3.add_machined_anchor_flange(
            a, center=(0.0, sgn * 3.98, 0.14), outer_r=0.18, inner_r=0.095, height=0.055,
            bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        # 3. Retaining-skirt buttress gussets, flanged weep-pipe elbows, braided utility looms & NEMA boxes
        for gx in (-4.8, 4.8):
            t3.add_gusset_bracket_rib(
                a, center=(gx, sgn * 4.46, -1.15), length=0.52, height=0.56, thick=0.046, flange_w=0.14,
                lightening_holes=2, rot=(0.0, 0.0, math.pi * 0.5 if sgn > 0 else -math.pi * 0.5),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(0.0, sgn * 4.60, -1.35), pipe_r=0.10, bend_r=0.24, angle_deg=90.0, bolt_count=6,
            rot=(math.pi * 0.5, 0.0, 0.0 if sgn < 0 else math.pi),
            pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_braided_hose_loom(
            a, p0=(-6.5, sgn * 4.48, -0.78), p1=(-2.2, sgn * 4.58, -0.92),
            p2=(2.2, sgn * 4.58, -0.92), p3=(6.5, sgn * 4.48, -0.78),
            radius=0.026, strands=2, segs=20, ring_segs=10, n_clamps=4,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="accent",
        )
        t3.add_cable_gland_junction_box(
            a, center=(2.4, sgn * 4.48, -0.85), width=0.32, height=0.26, depth=0.10, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, 0.0 if sgn < 0 else math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_amber",
        )
    # 4. Flush bolted utility inspection covers along promenade centerline & ends
    for hx in (-4.0, 0.0, 4.0):
        t3.add_recessed_hex_bolt_plate(
            a, center=(hx, 0.0, 0.006), width=0.72, height=0.56, thick=0.018, cols=3, rows=2,
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
    return b.finish()


def build_gw_paved_road_intersection_16m(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """16m x 16m Concord Civic architectural pedestrian concourse plaza node (ZERO zebra crosswalks!).

    Seamlessly links `gw_paved_road_straight_16m` on all 4 cardinal arms with chamfered stone paving,
    inlaid steel-and-grate octagonal drainage ring, subtle architectural glow channels & corner plinths.
    """
    b = GroundworksBuilder("gw_paved_road_intersection_16m", mats)
    # 1. Deep -3m foundation skirt matching concourse profiles
    b.add_frustum_box(
        "heavy", "gw_concrete_retaining",
        z0=-3.0, z1=-0.24,
        bot_bounds=(-8.8, -8.8, 8.8, 8.8),
        top_bounds=(-8.0, -8.0, 8.0, 8.0),
    )
    b.add_box_bounds("raw", "gw_seam_dark", -8.0, -8.0, -0.26, 8.0, 8.0, -0.04)

    # 2. Architectural Stone Concourse Field (4x4 clean chamfered stone slabs, Z=0.0)
    for ix in range(4):
        for iy in range(4):
            xa = -7.96 + ix * 3.98 + 0.04
            xb = xa + 3.90
            ya = -7.96 + iy * 3.98 + 0.04
            yb = ya + 3.90
            b.add_box_bounds("slab", "gw_plaza_stone", xa, ya, -0.18, xb, yb, 0.0)

    # 3. Four Chamfered Corner Architectural Kerb Plinths matching Y/X = +-2.88..+-8.0 seamlessly!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            outer_pts = [
                (sx * 2.88, sy * 8.0),
                (sx * 8.0,  sy * 8.0),
                (sx * 8.0,  sy * 2.88),
                (sx * 4.60, sy * 2.88),
                (sx * 2.88, sy * 4.60),
            ]
            if sx * sy < 0:
                outer_pts.reverse()
            b.add_prism_xy("slab", "gw_concrete_deck", outer_pts, -0.18, 0.04)

            curb_pts = [
                (sx * 3.84, sy * 8.0),
                (sx * 8.0,  sy * 8.0),
                (sx * 8.0,  sy * 3.84),
                (sx * 5.20, sy * 3.84),
                (sx * 3.84, sy * 5.20),
            ]
            if sx * sy < 0:
                curb_pts.reverse()
            b.add_prism_xy("slab", "gw_concrete_curb", curb_pts, -0.14, 0.14)

            # Diagonal recessed warm-white architectural edge accent along chamfered plaza corner
            b.add_box(
                "raw", "gw_emi_warm",
                (sx * 4.46, sy * 4.46, 0.06),
                (1.65, 0.055, 0.04),
                rot_deg=(0.0, 0.0, math.degrees(math.atan2(sy, sx)) + 90.0),
            )
            # Single clean architectural corner bollard
            b.add_bollard(sx * 4.68, sy * 4.68, 0.14, height=0.78, radius=0.10, lit=True)

            # Recessed matching drainage grates connecting into cardinal arms
            b.add_grate_panel(
                min(sx * 5.2, sx * 7.8), min(sy * 2.28, sy * 2.74),
                max(sx * 5.2, sx * 7.8), max(sy * 2.28, sy * 2.74),
                0.002, bar_along="x", bar_pitch=0.18, depth=0.12,
            )
            b.add_grate_panel(
                min(sx * 2.28, sx * 2.74), min(sy * 5.2, sy * 7.8),
                max(sx * 2.28, sx * 2.74), max(sy * 5.2, sy * 7.8),
                0.002, bar_along="y", bar_pitch=0.18, depth=0.12,
            )

    # 4. Sculpted Central Octagonal Architectural Medallion (forged steel ring + cyan/slate accent inlay)
    oct_pts = [(1.85 * math.cos(math.tau * k / 8.0 + math.pi / 8.0), 1.85 * math.sin(math.tau * k / 8.0 + math.pi / 8.0)) for k in range(8)]
    b.add_prism_xy("fine", "gw_titanium_forged", oct_pts, -0.04, 0.015)
    inner_oct = [(1.45 * math.cos(math.tau * k / 8.0 + math.pi / 8.0), 1.45 * math.sin(math.tau * k / 8.0 + math.pi / 8.0)) for k in range(8)]
    b.add_prism_xy("slab", "gw_concrete_curb", inner_oct, -0.02, 0.024)
    b.add_cylinder("fine", "gw_titanium_satin", (0.0, 0.0, 0.0), (0.0, 0.0, 0.032), 0.56, 0.56, segs=8)
    b.add_cylinder("raw", "gw_emi_cyan", (0.0, 0.0, 0.020), (0.0, 0.0, 0.035), 0.30, 0.30, segs=8)

    # Wave 6F Tier-3 Concourse Plaza Node Utility Hardware (Hero >= 35k tris, strictly inside [-8.78..8.78, -8.78..8.78, -3.0..0.92])
    a = t3.Tier3Adapter(b, palette=_GW_T3_PALETTE)
    # 1. Eight flush grated drainage trench frames connecting all 4 cardinal arms
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            t3.add_grated_trench_frame(
                a, center=(sx * 6.5, sy * 2.51, 0.0), length=2.45, width=0.44, depth=0.09, bar_pitch=0.14,
                frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
            )
            t3.add_grated_trench_frame(
                a, center=(sx * 2.51, sy * 6.5, 0.0), length=2.45, width=0.44, depth=0.09, bar_pitch=0.14,
                rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
            )
            # Corner bollard machined anchor flanges + bolted utility inspection covers
            t3.add_machined_anchor_flange(
                a, center=(sx * 4.68, sy * 4.68, 0.14), outer_r=0.19, inner_r=0.10, height=0.055,
                bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
            t3.add_recessed_hex_bolt_plate(
                a, center=(sx * 6.2, sy * 6.2, 0.145), width=0.68, height=0.52, thick=0.018, cols=3, rows=2,
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
            t3.add_tie_down_d_ring_recess(
                a, center=(sx * 3.2, sy * 3.2, 0.01), size=0.34, depth=0.05, ring_r=0.09,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )
    # 2. Retaining skirt gusset ribs, flanged drainage elbows & NEMA utility boxes on all 4 flanks
    for sgn in (-1.0, 1.0):
        t3.add_gusset_bracket_rib(
            a, center=(0.0, sgn * 8.18, -1.25), length=0.50, height=0.56, thick=0.048, flange_w=0.14,
            lightening_holes=2, rot=(0.0, 0.0, math.pi * 0.5 if sgn > 0 else -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sgn * 8.22, 0.0, -1.35), pipe_r=0.10, bend_r=0.24, angle_deg=90.0, bolt_count=6,
            rot=(math.pi * 0.5, 0.0, math.pi * 0.5 if sgn > 0 else -math.pi * 0.5),
            pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_cable_gland_junction_box(
            a, center=(0.0, sgn * 8.20, -0.82), width=0.32, height=0.26, depth=0.10, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, 0.0 if sgn < 0 else math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
        )
    return b.finish()


def build_gw_metal_walkway_deck_8m(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """8m long (X: -4..+4) x 3m wide (Y: -1.5..+1.5) elevated steel & rusty-grate walkway w/ -6m piers."""
    b = GroundworksBuilder("gw_metal_walkway_deck_8m", mats)
    # 1. Twin side structural I-beam stringers (Y = ±1.42)
    for sgn in (-1.0, 1.0):
        yc = sgn * 1.42
        b.add_box_bounds("steel", "gw_titanium_forged", -4.0, yc - 0.11, -0.04, 4.0, yc + 0.11, 0.04)    # top flange
        b.add_box_bounds("steel", "gw_titanium_forged", -4.0, yc - 0.11, -0.42, 4.0, yc + 0.11, -0.34)   # bottom flange
        b.add_box_bounds("steel", "gw_titanium_forged", -4.0, yc - 0.035, -0.34, 4.0, yc + 0.035, -0.04) # web
        # Yellow safety edge kick-lip along walkway deck border
        b.add_box_bounds("raw", "gw_paint_amber", -4.0, sgn * 1.28 - 0.04, 0.002, 4.0, sgn * 1.28 + 0.04, 0.025)

    # 2. Cross-floor joists every 1.0m + 4 modular bolted rusty_grate deck panels
    for ix in range(-4, 5):
        b.add_box_bounds("steel", "gw_titanium_forged", ix - 0.06, -1.36, -0.34, ix + 0.06, 1.36, -0.04)
    for bay in range(4):
        xa = -3.96 + bay * 2.0
        xb = xa + 1.92
        b.add_grate_panel(xa, -1.26, xb, 1.26, 0.0, bar_along="x", bar_pitch=0.22, depth=0.12)

    # 3. Full 1.12m brushed-titanium safety railings on both sides w/ warm under-rail LED guide strip!
    b.add_railing_run((-3.9, -1.42, 0.04), (3.9, -1.42, 0.04), height=1.12, post_spacing=2.0, kickplate=True, under_light=True)
    b.add_railing_run((-3.9,  1.42, 0.04), (3.9,  1.42, 0.04), height=1.12, post_spacing=2.0, kickplate=True, under_light=True)

    # 4. Four vertical cross-braced steel stanchion piers plunging -6.0m into terrain slopes!
    for px in (-2.6, 2.6):
        for sy in (-1.0, 1.0):
            py = sy * 1.26
            # Heavy steel H-column pier
            b.add_box_bounds("steel", "gw_titanium_forged", px - 0.16, py - 0.16, -6.0, px + 0.16, py + 0.16, -0.34)
            # Bolted concrete pedestal collar near -5.2..-6.0m
            b.add_box_bounds("heavy", "gw_concrete_retaining", px - 0.42, py - 0.42, -6.0, px + 0.42, py + 0.42, -5.0)
            # Diagonal knee-brace up to main longitudinal stringer
            b.add_cylinder("steel", "gw_titanium_forged", (px, py, -1.85), (px - (0.9 if px > 0 else -0.9), py, -0.36), 0.075, 0.075, segs=8)
        # Transverse X-bracing between left & right piers at Z = -1.2..-3.6 and -3.6..-5.4
        b.add_cylinder("fine", "gw_titanium_satin", (px, -1.24, -1.0), (px, 1.24, -3.2), 0.055, 0.055, segs=8)
        b.add_cylinder("fine", "gw_titanium_satin", (px,  1.24, -1.0), (px, -1.24, -3.2), 0.055, 0.055, segs=8)
        b.add_cylinder("fine", "gw_titanium_satin", (px, -1.24, -3.2), (px, 1.24, -5.2), 0.055, 0.055, segs=8)
        b.add_cylinder("fine", "gw_titanium_satin", (px,  1.24, -3.2), (px, -1.24, -5.2), 0.055, 0.055, segs=8)

    # Wave 4B Tier-3 AAA Elevated Walkway Sub-Assemblies (Hero >= 35k tris, strictly within [-4.06..4.06, -1.68..1.68, -6.00..1.20])
    a = t3.Tier3Adapter(b, palette=_GW_T3_PALETTE)
    # 1. Four full-bay 3D open-bar load-bearing grated deck frames across the 8m span
    for gx in (-2.96, -0.98, 0.98, 2.96):
        t3.add_grated_trench_frame(
            a, center=(gx, 0.0, -0.02), length=1.84, width=2.36, depth=0.09, bar_pitch=0.14,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
    # 2. Twin deep structural support pylon trusses reinforcing both -6m pier bays (strictly Z in [-5.80..-0.36])
    for px in (-2.6, 2.6):
        t3.add_structural_support_pylon_truss(
            a, center=(px, 0.0, -0.36), top_w=0.68, top_d=1.65, height=5.40, spread=1.18, bays=3,
            anchor_top=True, steel_mat="frame", concrete_mat="concrete", gusset_mat="gunmetal",
            bolt_mat="chrome", hazard_mat="hazard",
        )
    # 3. Four heavy I-beam stringer gusset bracket ribs + 4 handrail stanchion machined anchor flanges
    for px in (-2.6, 2.6):
        for sy in (-1.0, 1.0):
            t3.add_gusset_bracket_rib(
                a, center=(px, sy * 1.24, -0.96), length=0.58, height=0.52, thick=0.042, flange_w=0.12,
                lightening_holes=2, rot=(0.0, 0.0, 0.0 if px < 0 else math.pi),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
            t3.add_machined_anchor_flange(
                a, center=(px, sy * 1.42, 0.04), outer_r=0.14, inner_r=0.06, height=0.055,
                bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
    # 4. Twin full-length aerospace rivet splice strips along both outer I-beam webs
    for sy in (-1.0, 1.0):
        t3.add_rivet_seam_strip(
            a, p0=(-3.88, sy * 1.50, -0.20), p1=(3.88, sy * 1.50, -0.20),
            width=0.072, thick=0.012, pitch=0.18, up=(0.0, sy, 0.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="chrome",
        )
    # 5. Underside flanged utility pipe elbows, braided conduit looms, NEMA junction box & breaker panel
    for sx in (-1.0, 1.0):
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sx * 2.20, -0.82, -0.58), pipe_r=0.065, bend_r=0.18, angle_deg=90.0, bolt_count=6,
            rot=(0.0, math.pi * 0.5, 0.0), pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_braided_hose_loom(
            a,
            p0=(-2.40, sx * 0.92, -0.46), p1=(-0.80, sx * 0.98, -0.64),
            p2=(0.80, sx * 0.98, -0.64), p3=(2.40, sx * 0.92, -0.46),
            radius=0.022, strands=2, segs=18, ring_segs=10, n_clamps=3,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="accent",
        )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, -1.46, -0.22), width=0.34, height=0.26, depth=0.11, glands_bottom=3, glands_side=1,
        box_mat="frame", lid_mat="gunmetal", led_mat="emi_amber",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.0, 1.46, -0.22), width=0.38, height=0.26, depth=0.052, cols=4, rows=2,
        rot=(0.0, 0.0, math.pi), panel_mat="ceramic", frame_mat="gunmetal",
        lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
    )
    return b.finish()


def build_gw_concrete_grand_stairs_8m(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """8m wide (Y: -4..+4) x 12m run (X: -6..+6) x 4.0m vertical rise concrete grand stairway."""
    b = GroundworksBuilder("gw_concrete_grand_stairs_8m", mats)
    # Solid battered foundation monolith under the entire stair run (plunges to Z=-4.5m -> zero floating!)
    # Profile in XZ: bottom landing X=-6..-5.2 at Z=0, flight1 X=-5.2..-1.2 rising 0->2.0,
    # mid landing X=-1.2..+1.2 at Z=2.0, flight2 X=+1.2..+5.2 rising 2.0->4.0, top landing X=+5.2..+6.0 at Z=4.0
    sub_poly_xz = [
        (-6.2, -4.5), (6.2, -4.5), (6.0, 3.82), (5.1, 3.82),
        (1.1, 1.82), (-1.2, 1.82), (-5.2, -0.18), (-6.0, -0.18),
    ]
    b.add_prism_xz("heavy", "gw_concrete_retaining", sub_poly_xz, -4.0, 4.0)

    # Bottom, middle & top landing slabs
    b.add_box_bounds("slab", "gw_concrete_curb", -6.0, -3.55, -0.25, -5.18, 3.55, 0.0)
    b.add_box_bounds("slab", "gw_concrete_curb", -1.22, -3.55, 1.72, 1.22, 3.55, 2.0)
    b.add_box_bounds("slab", "gw_concrete_curb", 5.18, -3.55, 3.72, 6.0, 3.55, 4.0)

    # Flight 1: 10 steps from X=-5.2.. -1.2 (step run = 0.40m, rise = 0.20m)
    # Flight 2: 10 steps from X=+1.2.. +5.2 (step run = 0.40m, rise = 0.20m)
    for flight, (x_start, z_start) in enumerate(((-5.2, 0.0), (1.2, 2.0))):
        for s in range(10):
            xa = x_start + s * 0.40
            xb = xa + 0.44
            zt = z_start + (s + 1) * 0.20
            b.add_box_bounds("slab", "gw_concrete_curb", xa, -3.55, zt - 0.26, xb, 3.55, zt)
            # Brushed-titanium anti-slip tread nosing bar on every step
            b.add_box_bounds("fine", "gw_titanium_forged", xa - 0.01, -3.48, zt - 0.025, xa + 0.06, 3.48, zt + 0.008)
            # Warm recessed LED step-edge cove strip every 3rd step & at flight transitions!
            if s in (0, 3, 6, 9):
                b.add_box_bounds("raw", "gw_emi_amber", xa - 0.018, -3.35, zt - 0.065, xa + 0.005, 3.35, zt - 0.025)

    # Heavy battered stepped side retaining cheek walls (Y = ±3.55..±4.45)
    cheek_xz = [
        (-6.3, -4.5), (6.3, -4.5), (6.0, 4.75), (5.0, 4.75),
        (1.2, 2.85), (-1.2, 2.85), (-5.2, 0.85), (-6.0, 0.85),
    ]
    for sgn in (-1.0, 1.0):
        ya = 3.55 if sgn > 0 else -4.45
        yb = 4.45 if sgn > 0 else -3.55
        b.add_prism_xz("heavy", "gw_concrete_retaining", cheek_xz, ya, yb)
        # Capping trim strip along top of cheek wall
        b.add_cylinder("steel", "gw_titanium_satin", (-5.9, sgn * 4.0, 0.90), (-5.2, sgn * 4.0, 0.90), 0.06, 0.06, segs=8)
        b.add_cylinder("steel", "gw_titanium_satin", (-5.2, sgn * 4.0, 0.90), (-1.2, sgn * 4.0, 2.90), 0.06, 0.06, segs=8)
        b.add_cylinder("steel", "gw_titanium_satin", (-1.2, sgn * 4.0, 2.90), (1.2, sgn * 4.0, 2.90), 0.06, 0.06, segs=8)
        b.add_cylinder("steel", "gw_titanium_satin", (1.2, sgn * 4.0, 2.90), (5.0, sgn * 4.0, 4.80), 0.06, 0.06, segs=8)
        b.add_cylinder("steel", "gw_titanium_satin", (5.0, sgn * 4.0, 4.80), (5.9, sgn * 4.0, 4.80), 0.06, 0.06, segs=8)
        # Entry & top lighting bollards
        b.add_bollard(-5.65, sgn * 4.0, 0.85, height=0.72, radius=0.12, lit=True)
        b.add_bollard(5.55, sgn * 4.0, 4.75, height=0.72, radius=0.12, lit=True)

    # Three continuous brushed-titanium handrails: left, central divider, right!
    for hy in (-3.32, 0.0, 3.32):
        b.add_railing_run((-5.3, hy, 0.02), (-1.2, hy, 2.02), height=0.98, post_spacing=2.1, kickplate=False)
        b.add_railing_run((-1.2, hy, 2.02), (1.2, hy, 2.02), height=0.98, post_spacing=2.4, kickplate=False)
        b.add_railing_run((1.2, hy, 2.02), (5.3, hy, 4.02), height=0.98, post_spacing=2.1, kickplate=False)

    # Bottom landing recessed drainage grate spanning stair width
    b.add_grate_panel(-5.85, -3.40, -5.35, 3.40, 0.005, bar_along="x", bar_pitch=0.16)

    # Wave 6F Tier-3 Grand Stairs Structural & Drainage Infrastructure (Hero >= 35k tris, all 20 steps & landings 100% open!)
    a = t3.Tier3Adapter(b, palette=_GW_T3_PALETTE)
    # 1. Flush runoff drainage trenches at bottom landing (Z=0.0) & mid landing (Z=2.0)
    t3.add_grated_trench_frame(
        a, center=(-5.60, 0.0, 0.0), length=6.40, width=0.46, depth=0.09, bar_pitch=0.14,
        rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    t3.add_grated_trench_frame(
        a, center=(-0.92, 0.0, 2.0), length=6.40, width=0.42, depth=0.08, bar_pitch=0.14,
        rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    # 2. Handrail base machined anchor flanges along all 3 rail runs
    for hy in (-3.32, 0.0, 3.32):
        for hx, hz in ((-5.3, 0.0), (-1.2, 2.0), (1.2, 2.0), (5.3, 4.0)):
            t3.add_machined_anchor_flange(
                a, center=(hx, hy, hz), outer_r=0.12, inner_r=0.055, height=0.045,
                bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
    # 3. Cheek-wall flank recessed hex-bolt tieback plates, gusset ribs, weep pipe elbows, louvers & NEMA boxes
    #    (Strictly tucked inside |Y| <= 4.44m so exact 8.90m footprint parity is preserved!)
    for sgn in (-1.0, 1.0):
        for bx, bz in ((-3.4, -0.8), (0.0, 0.2), (3.4, 1.4)):
            t3.add_recessed_hex_bolt_plate(
                a, center=(bx, sgn * 4.38, bz), width=0.78, height=0.58, thick=0.026, cols=3, rows=2,
                rot=(math.pi * 0.5 if sgn < 0 else -math.pi * 0.5, 0.0, 0.0),
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
        t3.add_gusset_bracket_rib(
            a, center=(0.0, sgn * 3.92, -1.65), length=0.52, height=0.60, thick=0.05, flange_w=0.14,
            lightening_holes=2, rot=(0.0, 0.0, math.pi * 0.5 if sgn > 0 else -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(2.4, sgn * 3.96, -1.85), pipe_r=0.10, bend_r=0.22, angle_deg=90.0, bolt_count=6,
            rot=(math.pi * 0.5, 0.0, 0.0 if sgn < 0 else math.pi),
            pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_angled_louver_vent_grille(
            a, center=(-2.2, sgn * 4.34, -2.1), width=1.40, height=0.62, depth=0.10,
            blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, 0.0 if sgn < 0 else math.pi),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
        t3.add_cable_gland_junction_box(
            a, center=(4.2, sgn * 4.34, 2.2), width=0.30, height=0.24, depth=0.09, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, 0.0 if sgn < 0 else math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_amber",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(-5.65, sgn * 4.0, 1.44), radius=0.09, height=0.18,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    return b.finish()


def build_gw_access_ramp_12m(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """12m long (X: -6..+6) x 6m wide (Y: -3..+3) heavy cargo/vehicle ramp rising Z=0.0 -> 3.6m."""
    b = GroundworksBuilder("gw_access_ramp_12m", mats)
    # 1. Massive battered concrete foundation core plunging to Z = -5.0m
    core_xz = [(-6.2, -5.0), (6.2, -5.0), (6.0, 3.6), (5.2, 3.6), (-5.2, 0.0), (-6.0, 0.0)]
    b.add_prism_xz("heavy", "gw_concrete_retaining", core_xz, -3.25, 3.25)

    # 2. Sloped concrete-and-steel ramp deck (X=-5.2..+5.2, Z=0.0..+3.6 -> slope 19.1 deg)
    ramp_len = math.hypot(10.4, 3.6)
    slope_deg = -math.degrees(math.atan2(3.6, 10.4))
    b.add_box("slab", "gw_concrete_deck", (0.0, 0.0, 1.72), (ramp_len, 5.10, 0.24), rot_deg=(0.0, slope_deg, 0.0))
    # Level approach aprons at bottom & top
    b.add_box_bounds("slab", "gw_concrete_deck", -6.0, -2.55, -0.24, -5.12, 2.55, 0.0)
    b.add_box_bounds("slab", "gw_concrete_deck", 5.12, -2.55, 3.36, 6.0, 2.55, 3.6)

    # 3. 20 Transverse anti-slip steel traction tread ribs & subtle recessed side marker studs (NO car dashes!)
    for i in range(20):
        t = (i + 0.5) / 20.0
        rx = -5.1 + t * 10.2
        rz = t * 3.6
        b.add_box("fine", "gw_titanium_forged", (rx, 0.0, rz + 0.015), (0.14, 4.70, 0.04), rot_deg=(0.0, slope_deg, 0.0))
        if i in (2, 7, 12, 17):
            for sy in (-2.22, 2.22):
                b.add_box("raw", "gw_emi_amber", (rx, sy, rz + 0.024), (0.28, 0.09, 0.02), rot_deg=(0.0, slope_deg, 0.0))

    # 4. Heavy concrete side wheel-guide curbs + brushed-steel rub rails + side drainage weeps
    curb_xz = [(-6.0, -0.2), (6.0, 3.4), (6.0, 4.18), (5.2, 4.18), (-5.2, 0.58), (-6.0, 0.58)]
    for sgn in (-1.0, 1.0):
        ya = 2.52 if sgn > 0 else -3.05
        yb = 3.05 if sgn > 0 else -2.52
        b.add_prism_xz("slab", "gw_concrete_curb", curb_xz, ya, yb)
        # Steel rub-rail & amber hazard chevrons along inner curb face
        b.add_cylinder("steel", "gw_titanium_satin", (-5.2, sgn * 2.52, 0.42), (5.2, sgn * 2.52, 4.02), 0.055, 0.055, segs=8)
        b.add_bollard(-5.65, sgn * 2.78, 0.58, height=0.74, radius=0.11, lit=True)
        b.add_bollard(5.65, sgn * 2.78, 4.18, height=0.74, radius=0.11, lit=True)
        # Side buttress ribs along foundation skirt
        for bx in (-3.5, 0.0, 3.5):
            zh = max(0.3, (bx + 5.2) / 10.4 * 3.6)
            b.add_box("heavy", "gw_concrete_retaining", (bx, sgn * 3.22, 0.5 * (zh - 5.0)), (0.65, 0.48, zh + 5.0))
            b.add_box("steel", "gw_titanium_forged", (bx, sgn * 3.36, zh - 0.15), (0.78, 0.36, 0.24))
        # Track M1: Formwork reveal grooves, tie-rod anchor plates & under-curb utility conduit along ramp flanks!
        gdl.gw_add_formwork_and_conduit_strip(
            b, -5.8, +5.8, sgn * 3.25, sgn * 3.25, -0.20, -4.85,
            facing="+Y" if sgn > 0 else "-Y", add_conduit=True,
        )
        # Sloped armored conduit pipe hugging the upper concrete flank beneath the wheel-guide curb
        b.add_cylinder("steel", "gw_titanium_satin", (-5.4, sgn * 3.28, -0.35), (+5.4, sgn * 3.28, 3.25), 0.10, 0.10, segs=8)

    # Bottom storm-drain grate catching ramp runoff
    b.add_grate_panel(-5.85, -2.42, -5.30, 2.42, 0.005, bar_along="x", bar_pitch=0.16)

    # Wave 4B Tier-3 AAA Access Ramp Sub-Assemblies (Hero >= 35k tris, strictly within [-6.20..6.20, -3.58..3.58, -5.00..4.92])
    a = t3.Tier3Adapter(b, palette=_GW_T3_PALETTE)
    # 1. Twin full-width 3D open-bar runoff drainage trenches at bottom (Z=0.0) & top (Z=3.60) ramp aprons
    t3.add_grated_trench_frame(
        a, center=(-5.58, 0.0, 0.0), length=4.60, width=0.52, depth=0.09, bar_pitch=0.13,
        rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    t3.add_grated_trench_frame(
        a, center=(5.58, 0.0, 3.60), length=4.60, width=0.52, depth=0.09, bar_pitch=0.13,
        rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    # 2. Four bollard machined anchor flanges + 4 Fresnel warning strobe crowns (strictly z <= 4.90m!)
    for bx, bz in ((-5.65, 0.58), (5.65, 4.18)):
        for sy in (-1.0, 1.0):
            t3.add_machined_anchor_flange(
                a, center=(bx, sy * 2.78, bz), outer_r=0.20, inner_r=0.10, height=0.065,
                bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
            t3.add_fresnel_strobe_beacon(
                a, center=(bx, sy * 2.78, bz + 0.52), radius=0.095, height=0.20, guard_posts=4,
                base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
            )
    # 3. Four structural buttress gussets + 4 flanged flank conduit elbows + 2 braided utility hose looms
    for sgn in (-1.0, 1.0):
        for bx in (-3.5, 3.5):
            zh = max(0.3, (bx + 5.2) / 10.4 * 3.6)
            t3.add_gusset_bracket_rib(
                a, center=(bx, sgn * 3.18, zh - 1.15), length=0.38, height=0.62, thick=0.045, flange_w=0.12,
                lightening_holes=2, rot=(0.0, 0.0, math.pi * 0.5 if sgn > 0 else -math.pi * 0.5),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
            t3.add_flanged_pipe_elbow_manifold(
                a, center=(bx, sgn * 3.24, zh - 2.15), pipe_r=0.095, bend_r=0.24, angle_deg=90.0, bolt_count=6,
                rot=(0.0, math.pi * 0.5, 0.0), pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
        t3.add_braided_hose_loom(
            a,
            p0=(-4.8, sgn * 3.28, -0.52), p1=(-1.6, sgn * 3.36, 0.54),
            p2=(1.6, sgn * 3.36, 1.66), p3=(4.8, sgn * 3.28, 2.72),
            radius=0.032, strands=2, segs=20, ring_segs=10, n_clamps=4,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="accent",
        )
        t3.add_rivet_seam_strip(
            a, p0=(-5.1, sgn * 3.06, 0.36), p1=(5.1, sgn * 3.06, 3.96),
            width=0.072, thick=0.012, pitch=0.22, up=(0.0, sgn, 0.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="chrome",
        )
    # 4. Flush cargo tie-down D-rings on bottom/top aprons, recessed hex-bolt flank plates & NEMA ramp controls
    for bx, bz in ((-5.55, 0.005), (5.55, 3.605)):
        for sy in (-1.85, 1.85):
            t3.add_tie_down_d_ring_recess(
                a, center=(bx, sy, bz), size=0.30, depth=0.05, ring_r=0.082,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )
    for sx in (-1.0, 1.0):
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 1.80, -3.26, -1.65), width=0.68, height=0.46, thick=0.022, cols=3, rows=2,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-4.85, -3.26, -0.65), width=0.42, height=0.30, depth=0.055, cols=4, rows=2,
        panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
    )
    t3.add_cable_gland_junction_box(
        a, center=(4.85, -3.26, 2.55), width=0.34, height=0.28, depth=0.11, glands_bottom=3, glands_side=1,
        box_mat="frame", lid_mat="gunmetal", led_mat="emi_amber",
    )
    return b.finish()


def build_gw_gravel_dirt_track_16m(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """16m long (X: -8..+8) x 5.2m wide organic compacted frontier gravel footpath w/ stepping flagstones & timber sleepers.

    ZERO boxy asphalt road slab! Gently feathered natural earth/gravel shoulders, subtly varied
    weathered stepping-stone slabs & cedar timber edge sleepers blending seamlessly into Arden forest terrain.
    """
    b = GroundworksBuilder("gw_gravel_dirt_track_16m", mats)
    # 1. Softly flared compacted earth/gravel bed plunging -1.6m (feathers cleanly into terrain!)
    b.add_frustum_box(
        "raw", "gw_gravel_earth",
        z0=-1.6, z1=-0.12,
        bot_bounds=(-8.0, -3.6, 8.0, 3.6),
        top_bounds=(-8.0, -2.4, 8.0, 2.4),
    )
    profile_yz = [
        (-2.55, -0.18), (-2.10, -0.05), (-1.20, 0.01),
        (0.0, 0.03), (1.20, 0.01), (2.10, -0.05), (2.55, -0.18),
        (2.55, -0.38), (-2.55, -0.38),
    ]
    b.add_prism_yz("raw", "gw_gravel_earth", profile_yz, -8.0, 8.0)

    # 2. Organic stepped weathered concrete/stone footpath flagstones (slightly varied sizes & offsets!)
    slab_pattern = [
        (-6.8, -0.18, 1.45, 2.15), (-5.0,  0.14, 1.35, 1.95), (-3.2, -0.08, 1.55, 2.20),
        (-1.3,  0.16, 1.30, 1.85), ( 0.5, -0.12, 1.50, 2.10), ( 2.3,  0.10, 1.40, 2.00),
        ( 4.2, -0.16, 1.45, 2.15), ( 6.1,  0.08, 1.55, 1.95),
    ]
    for sx, sy, sw, sd in slab_pattern:
        b.add_box_bounds("slab", "gw_plaza_stone", sx - sw * 0.5, sy - sd * 0.5, -0.09, sx + sw * 0.5, sy + sd * 0.5, 0.042)

    # 3. Irregular weathered cedar timber edge sleepers & sparse trail lanterns (organic frontier hand-built feel!)
    for idx, tx in enumerate((-6.4, -3.6, -0.6, 2.4, 5.4)):
        sy = 1.0 if idx % 2 == 0 else -1.0
        b.add_box("slab", "gw_weathered_timber", (tx, sy * 1.72, -0.01), (2.25, 0.24, 0.16), rot_deg=(0.0, 0.0, sy * 3.5))
        b.add_box("slab", "gw_weathered_timber", (tx + 0.9, -sy * 1.68, -0.02), (1.85, 0.22, 0.15), rot_deg=(0.0, 0.0, -sy * 2.5))

    # Sparse weathered cedar trail posts (only 2 per 16m span — uncluttered wilderness feel!)
    b.add_bollard(-4.2, -2.05, -0.04, height=0.80, radius=0.095, lit=True, timber=True)
    b.add_bollard(4.4, 2.05, -0.04, height=0.76, radius=0.095, lit=False, timber=True)

    # Wave 6F Tier-3 Frontier Trail Culvert, Timber Tie-Plate & Utility Infrastructure
    # (Hero >= 35k tris, strictly inside [-8.0..8.0, -3.6..3.6, -1.6..0.76], dirt footpath 100% open!)
    a = t3.Tier3Adapter(b, palette=_GW_T3_PALETTE)
    # 1. Flush bolted iron culvert drainage grates crossing trail bed at X = -5.8m & +5.8m
    for cx in (-5.8, 5.8):
        t3.add_grated_trench_frame(
            a, center=(cx, 0.0, 0.01), length=2.80, width=0.42, depth=0.08, bar_pitch=0.13,
            rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
    # 2. Bolted frontier iron tie-plates clamping timber edge sleepers into the compacted gravel shoulder
    for idx, tx in enumerate((-6.4, -3.6, -0.6, 2.4, 5.4)):
        sy = 1.0 if idx % 2 == 0 else -1.0
        t3.add_recessed_hex_bolt_plate(
            a, center=(tx, sy * 1.72, 0.075), width=0.36, height=0.22, thick=0.016, cols=2, rows=2,
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_rivet_seam_strip(
            a, p0=(tx - 0.85, sy * 1.84, 0.0), p1=(tx + 0.85, sy * 1.84, 0.0),
            width=0.055, thick=0.010, pitch=0.18, up=(0.0, sy, 0.0),
            strip_mat="gunmetal", groove_mat="dark", rivet_mat="chrome",
        )
    # 3. Trail post machined base anchor collars, buried culvert drainage elbows, junction box & low trail beacon
    for px, py in ((-4.2, -2.05), (4.4, 2.05)):
        t3.add_machined_anchor_flange(
            a, center=(px, py, -0.04), outer_r=0.17, inner_r=0.095, height=0.055,
            bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
    for sgn in (-1.0, 1.0):
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(0.0, sgn * 2.55, -0.42), pipe_r=0.12, bend_r=0.26, angle_deg=90.0, bolt_count=6,
            rot=(math.pi * 0.5, 0.0, 0.0 if sgn < 0 else math.pi),
            pipe_mat="gunmetal", flange_mat="frame", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_braided_hose_loom(
            a, p0=(-5.5, sgn * 2.28, -0.18), p1=(-1.8, sgn * 2.38, -0.26),
            p2=(1.8, sgn * 2.38, -0.26), p3=(5.5, sgn * 2.28, -0.18),
            radius=0.024, strands=2, segs=20, ring_segs=10, n_clamps=4,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="accent",
        )
    t3.add_cable_gland_junction_box(
        a, center=(-4.2, -2.20, 0.28), width=0.24, height=0.20, depth=0.09, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, 0.0), box_mat="gunmetal", lid_mat="frame", led_mat="emi_amber",
    )
    t3.add_tie_down_d_ring_recess(
        a, center=(0.0, -2.10, -0.02), size=0.30, depth=0.045, ring_r=0.08,
        pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
    )
    return b.finish()


def build_gw_retaining_embankment_wall_16m(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """16m long (X: -8..+8) x 8m tall (Z=-7.5..+0.5m) heavy battered concrete retaining wall w/ buttresses & rail."""
    b = GroundworksBuilder("gw_retaining_embankment_wall_16m", mats)
    # 1. Main heavy battered poured-concrete retaining wall (front battered face slopes -Y from -0.7m at top to -2.6m at base;
    # solid back earth-anchor terrace slab extends to +Y=+4.6m at Z=0.0!)
    wall_yz = [
        (-2.65, -7.5), (4.6, -7.5), (4.6, 0.0), (-0.72, 0.0), (-1.05, -1.6),
    ]
    b.add_prism_yz("heavy", "gw_concrete_retaining", wall_yz, -8.0, 8.0)

    # Upper concrete terrace deck surface strip (Z=0.0, Y=-0.7..+4.6)
    for ix in range(4):
        xa = -8.0 + ix * 4.0 + 0.03
        xb = xa + 3.94
        b.add_box_bounds("slab", "gw_concrete_deck", xa, -0.68, -0.35, xb, 4.6, 0.0)

    # 2. Five massive tapered vertical counterfort buttress ribs along front battered face
    for bx in (-6.4, -3.2, 0.0, 3.2, 6.4):
        butt_yz = [
            (-3.45, -7.5), (-0.65, -7.5), (-0.65, 0.18), (-1.15, 0.18), (-1.45, -1.4),
        ]
        b.add_prism_yz("heavy", "gw_concrete_retaining", butt_yz, bx - 0.48, bx + 0.48)
        # Beveled coping cap over each buttress pier
        b.add_box_bounds("slab", "gw_concrete_curb", bx - 0.56, -1.25, 0.0, bx + 0.56, -0.42, 0.30)

    # 3. Horizontal architectural formwork reveal bands + 8 steel drainage weep-pipes
    for rz in (-2.2, -4.6):
        b.add_box_bounds("raw", "gw_seam_dark", -8.0, -2.1 + (rz + 4.6) * 0.25, rz - 0.06, 8.0, -0.7, rz + 0.06)
    # Track M1: Multi-course formwork tie-rod anchor grids, continuous utility conduit & steel buttress spine caps!
    gdl.gw_add_formwork_and_conduit_strip(
        b, -7.8, +7.8, -0.78, -2.65, -0.35, -7.35,
        facing="-Y", add_conduit=True,
    )
    for bx in (-6.4, -3.2, 0.0, 3.2, 6.4):
        b.add_cylinder("steel", "gw_titanium_forged", (bx, -1.42, -1.35), (bx, -3.45, -7.35), 0.14, 0.14, segs=8)
        b.add_box("steel", "gw_titanium_forged", (bx, -1.25, -0.55), (1.06, 0.42, 0.34))
    for wx in (-4.8, -1.6, 1.6, 4.8):
        for (wz, wy) in ((-2.4, -1.35), (-5.2, -2.05)):
            b.add_cylinder("fine", "gw_titanium_forged", (wx, wy + 0.55, wz + 0.05), (wx, wy - 0.42, wz - 0.04), 0.12, 0.12, segs=10)
            b.add_cylinder("fine", "gw_titanium_satin", (wx, wy - 0.08, wz), (wx, wy - 0.16, wz - 0.01), 0.16, 0.16, segs=10)
        # Recessed armored stormwater relief louver pocket centered between buttresses
        b.add_box("fine", "gw_titanium_forged", (wx, -1.68, -3.55), (1.55, 0.32, 0.88))
        b.add_box("raw", "gw_seam_dark", (wx, -1.78, -3.55), (1.28, 0.18, 0.64))
        for lz in (-3.76, -3.55, -3.34):
            b.add_box("fine", "gw_titanium_satin", (wx, -1.84, lz), (1.24, 0.14, 0.06), rot_deg=(22.0, 0.0, 0.0))

    # 4. Upper perimeter concrete parapet curb + brushed-titanium safety guardrail (Z=0.0..1.25m)
    b.add_box_bounds("slab", "gw_concrete_curb", -8.0, -0.92, -0.05, 8.0, -0.48, 0.24)
    b.add_railing_run((-7.8, -0.70, 0.24), (7.8, -0.70, 0.24), height=1.08, post_spacing=2.6, kickplate=True, under_light=True)

    # Wave 4B Tier-3 AAA Retaining Embankment Sub-Assemblies (Hero >= 35k tris, strictly within [-8..8, -3.58..4.60, -7.50..1.36])
    a = t3.Tier3Adapter(b, palette=_GW_T3_PALETTE)
    # 1. Continuous sloped watershed architectural coping drip trim along parapet crest
    t3.add_architectural_coping_drip_trim(
        a, center=(0.0, -0.70, 0.25), length=15.6, width=0.48, height=0.11, joints=4,
        coping_mat="concrete", trim_mat="gunmetal", drip_mat="dark", cleat_mat="chrome",
    )
    # 2. Four recessed armored stormwater relief louver grilles + 4 flanged weep-pipe elbows + 2 handwheel drain valves
    for wx in (-4.8, -1.6, 1.6, 4.8):
        t3.add_angled_louver_vent_grille(
            a, center=(wx, -1.78, -3.55), width=1.42, height=0.76, depth=0.14,
            blade_count=7, angle_deg=26.0, frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(wx, -2.18, -5.20), pipe_r=0.11, bend_r=0.26, angle_deg=90.0, bolt_count=6,
            rot=(math.pi * 0.5, 0.0, 0.0), pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
    for vx in (-4.8, 4.8):
        t3.add_rotary_handwheel_valve(
            a, center=(vx, -1.62, -2.40), radius=0.18, spokes=5, stem_h=0.18,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
    # 3. Five buttress structural gusset ribs + 5 upper railing stanchion machined anchor flanges
    for bx in (-6.4, -3.2, 0.0, 3.2, 6.4):
        t3.add_gusset_bracket_rib(
            a, center=(bx, -1.32, -1.25), length=0.58, height=0.68, thick=0.052, flange_w=0.14,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_machined_anchor_flange(
            a, center=(bx, -0.70, 0.24), outer_r=0.14, inner_r=0.06, height=0.055,
            bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
    # 4. Upper terrace recessed drainage trenches, formwork hex-bolt plates, rivet splice strips & NEMA instrumentation
    for tx in (-4.2, 4.2):
        t3.add_grated_trench_frame(
            a, center=(tx, 0.45, 0.0), length=4.80, width=0.46, depth=0.085, bar_pitch=0.14,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(tx, -1.25, -1.45), width=0.64, height=0.42, thick=0.020, cols=3, rows=2,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_cable_gland_junction_box(
            a, center=(tx, -1.06, -0.82), width=0.34, height=0.28, depth=0.11, glands_bottom=3, glands_side=1,
            box_mat="frame", lid_mat="gunmetal", led_mat="emi_amber",
        )
    for rx in (-3.2, 3.2):
        t3.add_rivet_seam_strip(
            a, p0=(rx, -1.48, -1.55), p1=(rx, -3.38, -7.15),
            width=0.078, thick=0.014, pitch=0.26, up=(0.0, -1.0, 0.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="chrome",
        )
    return b.finish()


def build_gw_plaza_courtyard_tile_16m(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """16m x 16m architectural stone-and-concrete paved courtyard plaza w/ recessed linear lights & drains."""
    b = GroundworksBuilder("gw_plaza_courtyard_tile_16m", mats)
    # 1. Deep -4.0m battered concrete foundation plinth
    b.add_frustum_box(
        "heavy", "gw_concrete_retaining",
        z0=-4.0, z1=-0.32,
        bot_bounds=(-9.2, -9.2, 9.2, 9.2),
        top_bounds=(-8.0, -8.0, 8.0, 8.0),
    )
    # Sub-base concrete architectural banding deck
    b.add_box_bounds("slab", "gw_concrete_deck", -8.0, -8.0, -0.34, 8.0, 8.0, -0.03)

    # 2. 4x4 grid of beveled architectural stone paver panels (gw_plaza_stone) framed by concrete borders
    for ix in range(4):
        for iy in range(4):
            xa = -7.6 + ix * 3.8 + 0.16
            xb = xa + 3.48
            ya = -7.6 + iy * 3.8 + 0.16
            yb = ya + 3.48
            # Skip very center 2m square for recessed drainage grate feature
            b.add_box_bounds("slab", "gw_plaza_stone", xa, ya, -0.05, xb, yb, 0.0)

    # 3. Crisp architectural concrete border & recessed linear warm/cyan light channels along cross-axes!
    for sgn in (-1.0, 1.0):
        b.add_box_bounds("slab", "gw_concrete_curb", -8.0, sgn * 7.82 - 0.18, -0.08, 8.0, sgn * 7.82 + 0.18, 0.03)
        b.add_box_bounds("slab", "gw_concrete_curb", sgn * 7.82 - 0.18, -8.0, -0.08, sgn * 7.82 + 0.18, 8.0, 0.03)
        # Recessed linear light channels inset into the cross banding
        b.add_box_bounds("fine", "gw_titanium_forged", -7.2, sgn * 3.80 - 0.08, -0.035, 7.2, sgn * 3.80 + 0.08, 0.005)
        b.add_box_bounds("raw", "gw_emi_warm", -7.0, sgn * 3.80 - 0.035, -0.01, 7.0, sgn * 3.80 + 0.035, 0.008)
        b.add_box_bounds("fine", "gw_titanium_forged", sgn * 3.80 - 0.08, -7.2, -0.035, sgn * 3.80 + 0.08, 7.2, 0.005)
        b.add_box_bounds("raw", "gw_emi_cyan", sgn * 3.80 - 0.035, -7.0, -0.01, sgn * 3.80 + 0.035, 7.0, 0.008)

    # 4. Recessed linear storm-drainage trenches on central axes with real slotted rusty_grate bars
    b.add_grate_panel(-2.4, -0.22, 2.4, 0.22, 0.004, bar_along="y", bar_pitch=0.16)
    b.add_grate_panel(-0.22, -2.4, 0.22, 2.4, 0.004, bar_along="x", bar_pitch=0.16)

    # 5. Four subtle architectural corner light bollards
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.add_bollard(sx * 7.25, sy * 7.25, 0.0, height=0.82, radius=0.11, lit=True)

    # Wave 6F Tier-3 Courtyard Plaza Drainage & Retaining Utility Hardware
    # (Hero >= 35k tris, strictly inside [-9.18..9.18, -9.18..9.18, -4.0..0.82], plaza deck 100% open & walkable!)
    a = t3.Tier3Adapter(b, palette=_GW_T3_PALETTE)
    # 1. Central cross-axis 3D open-bar grated storm-drainage trenches
    t3.add_grated_trench_frame(
        a, center=(0.0, 0.0, 0.0), length=4.60, width=0.44, depth=0.09, bar_pitch=0.14,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    t3.add_grated_trench_frame(
        a, center=(0.0, 0.0, 0.0), length=4.60, width=0.44, depth=0.09, bar_pitch=0.14,
        rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    # 2. Corner bollard anchor flanges, flush utility inspection hatches & flush tie-down D-rings
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            t3.add_machined_anchor_flange(
                a, center=(sx * 7.25, sy * 7.25, 0.0), outer_r=0.20, inner_r=0.11, height=0.055,
                bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
            t3.add_recessed_hex_bolt_plate(
                a, center=(sx * 5.6, sy * 5.6, 0.006), width=0.68, height=0.52, thick=0.018, cols=3, rows=2,
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
            t3.add_tie_down_d_ring_recess(
                a, center=(sx * 2.8, sy * 2.8, 0.008), size=0.34, depth=0.05, ring_r=0.09,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )
    # 3. Retaining plinth flank gusset ribs, flanged weep-pipe manifolds, louver vents & NEMA junction boxes
    for sgn in (-1.0, 1.0):
        t3.add_gusset_bracket_rib(
            a, center=(0.0, sgn * 8.32, -1.65), length=0.58, height=0.64, thick=0.05, flange_w=0.14,
            lightening_holes=2, rot=(0.0, 0.0, math.pi * 0.5 if sgn > 0 else -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(sgn * 8.35, 0.0, -1.85), pipe_r=0.11, bend_r=0.26, angle_deg=90.0, bolt_count=6,
            rot=(math.pi * 0.5, 0.0, math.pi * 0.5 if sgn > 0 else -math.pi * 0.5),
            pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_angled_louver_vent_grille(
            a, center=(sgn * 4.0, -8.35, -1.55), width=1.40, height=0.62, depth=0.11,
            blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, 0.0),
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
        )
        t3.add_cable_gland_junction_box(
            a, center=(0.0, sgn * 8.32, -0.92), width=0.32, height=0.26, depth=0.10, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, 0.0 if sgn < 0 else math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
        )
    return b.finish()


def build_gw_perimeter_security_fence_12m(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """12m long (X: -6..+6) modular concrete Jersey-barrier base + steel security fence + floodlight posts."""
    b = GroundworksBuilder("gw_perimeter_security_fence_12m", mats)
    # 1. Buried concrete footing skirt (Z = -1.6..0.0) so fence never floats on uneven terrain!
    b.add_frustum_box(
        "heavy", "gw_concrete_retaining",
        z0=-1.6, z1=0.0,
        bot_bounds=(-6.0, -0.78, 6.0, 0.78),
        top_bounds=(-6.0, -0.48, 6.0, 0.48),
    )
    # 2. Three interlocked 4.0m beveled concrete Jersey barriers (Z = 0.0..1.18m)
    jersey_yz = [
        (-0.46, 0.0), (0.46, 0.0), (0.42, 0.26), (0.24, 0.48),
        (0.18, 1.18), (-0.18, 1.18), (-0.24, 0.48), (-0.42, 0.26),
    ]
    for i in range(3):
        xa = -6.0 + i * 4.0 + 0.03
        xb = xa + 3.94
        b.add_prism_yz("heavy", "gw_concrete_curb", jersey_yz, xa, xb)
        # Weathered yellow safety stripes on both Jersey barrier faces
        for sgn in (-1.0, 1.0):
            b.add_box("raw", "gw_paint_amber", (0.5 * (xa + xb), sgn * 0.23, 0.72), (3.4, 0.03, 0.14))

    # 3. Structural brushed-steel vertical fence posts (X = -5.8, -3.0, 0.0, +3.0, +5.8) + outward outrigger arms
    for px in (-5.8, -3.0, 0.0, 3.0, 5.8):
        b.add_box_bounds("steel", "gw_titanium_forged", px - 0.11, -0.14, 1.12, px + 0.11, 0.14, 1.24)
        b.add_box_bounds("steel", "gw_titanium_satin", px - 0.065, -0.075, 1.18, px + 0.065, 0.075, 3.45)
        # Outward angled security outrigger arm (facing exterior -Y)
        b.add_box("steel", "gw_titanium_forged", (px, -0.28, 3.68), (0.08, 0.68, 0.08), rot_deg=(36.0, 0.0, 0.0))

    # Horizontal steel fence transom rails + crisp vertical industrial picket slats
    for rz in (1.42, 2.35, 3.35):
        b.add_box_bounds("steel", "gw_titanium_forged", -5.85, -0.045, rz - 0.045, 5.85, 0.045, rz + 0.045)
    for k in range(32):
        sx = -5.58 + k * (11.16 / 31.0)
        if min(abs(sx - p) for p in (-5.8, -3.0, 0.0, 3.0, 5.8)) < 0.15:
            continue
        b.add_box_bounds("fine", "gw_titanium_satin", sx - 0.022, -0.024, 1.42, sx + 0.022, 0.024, 3.35)
    # Triple tension security cables strung across outrigger arms
    for (wy, wz) in ((-0.18, 3.62), (-0.36, 3.74), (-0.54, 3.86)):
        b.add_cylinder("fine", "gw_titanium_satin", (-5.9, wy, wz), (5.9, wy, wz), 0.014, 0.014, segs=6)

    # 4. Twin integrated floodlight posts at X = ±4.5m rising to Z = 4.9m
    for fx in (-4.5, 4.5):
        b.add_cylinder("steel", "gw_titanium_forged", (fx, 0.14, 1.15), (fx, 0.14, 4.85), 0.075, 0.055, segs=10)
        b.add_box("steel", "gw_titanium_forged", (fx, -0.10, 4.78), (0.95, 0.34, 0.22), rot_deg=(-22.0, 0.0, 0.0))
        b.add_box("raw", "gw_emi_warm", (fx, -0.18, 4.71), (0.82, 0.18, 0.06), rot_deg=(-22.0, 0.0, 0.0))

    # 5. Industrial warning stencil plate mounted cleanly at center bay
    b.add_box_bounds("fine", "gw_titanium_forged", -1.15, -0.11, 1.88, 1.15, 0.11, 2.82)
    b.add_box_bounds("raw", "gw_signage_plate", -1.06, -0.125, 1.96, 1.06, -0.105, 2.74)
    b.add_box_bounds("raw", "gw_signage_plate", -1.06, 0.105, 1.96, 1.06, 0.125, 2.74)

    # Wave 4B Tier-3 AAA Perimeter Security Fence Sub-Assemblies (Hero >= 35k tris, strictly within [-6..6, -0.77..0.77, -1.60..4.94])
    a = t3.Tier3Adapter(b, palette=_GW_T3_PALETTE)
    # 1. Six sloped ballistic reactive armor shield tiles reinforcing the 3 Jersey barrier bays (front & rear)
    for bx in (-4.0, 0.0, 4.0):
        for sgn, rz in ((-1.0, 0.0), (1.0, math.pi)):
            t3.add_ballistic_reactive_armor_tile(
                a, center=(bx, sgn * 0.24, 0.72), width=1.12, height=0.54, thick=0.085,
                rot=(0.0, 0.0, rz), tile_mat="concrete", frame_mat="gunmetal",
                backing_mat="dark", bolt_mat="chrome", stripe_mat="hazard",
            )
    # 2. Five machined fence-post anchor flanges along Jersey crest (Z=1.18m) + 4 outrigger gusset brackets
    for px in (-5.8, -3.0, 0.0, 3.0, 5.8):
        t3.add_machined_anchor_flange(
            a, center=(px, 0.0, 1.18), outer_r=0.145, inner_r=0.068, height=0.055,
            bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
    for px in (-5.8, -3.0, 3.0, 5.8):
        t3.add_gusset_bracket_rib(
            a, center=(px, -0.06, 3.16), length=0.34, height=0.32, thick=0.028, flange_w=0.08,
            lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
    # 3. Twin floodlight mast anchor flanges, LED driver cooling-fin heatsinks & Fresnel security strobes (z <= 4.92!)
    for fx in (-4.5, 4.5):
        t3.add_machined_anchor_flange(
            a, center=(fx, 0.14, 1.18), outer_r=0.14, inner_r=0.068, height=0.055,
            bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_cooling_fin_heatsink_block(
            a, center=(fx, 0.10, 4.78), width=0.68, depth=0.12, height=0.18, fin_count=12,
            rot=(math.radians(-22.0), 0.0, math.pi), fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(fx, 0.14, 3.88), radius=0.095, height=0.24, guard_posts=4,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    # 4. Security checkpoint electronics cluster at center bay: keypad, toggle breaker panel, junction box & cable loom
    t3.add_keypad_access_terminal(
        a, center=(-1.62, -0.08, 1.62), width=0.20, height=0.30, depth=0.055,
        housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_green",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(1.62, -0.08, 1.62), width=0.38, height=0.28, depth=0.052, cols=4, rows=2,
        panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.14, 1.56), width=0.30, height=0.24, depth=0.10, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
    )
    t3.add_braided_hose_loom(
        a,
        p0=(-4.5, 0.16, 1.55), p1=(-2.4, 0.24, 1.48),
        p2=(2.4, 0.24, 1.48), p3=(4.5, 0.16, 1.55),
        radius=0.022, strands=2, segs=22, ring_segs=10, n_clamps=4,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="accent",
    )
    # 5. Jersey barrier splice hex-bolt plates & twin full-length horizontal transom rivet splice strips
    for jx in (-2.0, 2.0):
        for sgn, rz in ((-1.0, 0.0), (1.0, math.pi)):
            t3.add_recessed_hex_bolt_plate(
                a, center=(jx, sgn * 0.23, 0.72), width=0.42, height=0.34, thick=0.018, cols=2, rows=2,
                rot=(math.pi * 0.5, 0.0, rz), plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
    for rz in (1.42, 3.35):
        t3.add_rivet_seam_strip(
            a, p0=(-5.75, -0.06, rz), p1=(5.75, -0.06, rz),
            width=0.056, thick=0.010, pitch=0.22, up=(0.0, -1.0, 0.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="chrome",
        )
    return b.finish()


def build_gw_culvert_footbridge_12m(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """12m span (X: -6..+6) x 4.4m wide (Y: -2.2..+2.2) concrete-and-steel pedestrian/utility gully bridge."""
    b = GroundworksBuilder("gw_culvert_footbridge_12m", mats)
    # 1. Twin heavy battered concrete bridge abutments plunging to Z = -5.5m (leaving 7.2m open culvert arch!)
    for sgn in (-1.0, 1.0):
        abut_xz = [
            (sgn * 6.4, -5.5), (sgn * 3.1, -5.5), (sgn * 3.4, -2.0),
            (sgn * 4.2, -0.45), (sgn * 6.0, -0.45),
        ]
        if sgn < 0:
            abut_xz.reverse()
        b.add_prism_xz("heavy", "gw_concrete_retaining", abut_xz, -2.55, 2.55)
        # Splayed retaining wing walls flaring outward on both sides of abutment
        for wy in (-1.0, 1.0):
            b.add_box(
                "heavy", "gw_concrete_retaining",
                (sgn * 5.2, wy * 2.75, -2.3),
                (1.8, 0.72, 5.2),
                rot_deg=(0.0, 0.0, sgn * wy * -22.0),
            )

    # 2. Twin arched structural steel bridge girders spanning X = -4.6..+4.6 beneath deck
    arch_xz = [
        (-4.6, -1.65), (-3.5, -1.55), (-2.2, -0.82), (0.0, -0.68),
        (2.2, -0.82), (3.5, -1.55), (4.6, -1.65),
        (4.6, -0.32), (-4.6, -0.32),
    ]
    for sy in (-1.0, 1.0):
        b.add_prism_xz("steel", "gw_titanium_forged", arch_xz, sy * 1.48 - 0.18, sy * 1.48 + 0.18)

    # 3. Architectural poured-concrete pedestrian deck (6 beveled 2m slabs, 3.1m clear walking width!)
    for i in range(6):
        xa = -6.0 + i * 2.0 + 0.025
        xb = xa + 1.95
        b.add_box_bounds("slab", "gw_concrete_deck", xa, -1.55, -0.36, xb, 1.55, 0.0)

    # 4. Cantilevered side rusty_grate utility service troughs carrying insulated steel utility conduits!
    for sy in (-1.0, 1.0):
        ya = 1.56 if sy > 0 else -2.22
        yb = 2.22 if sy > 0 else -1.56
        b.add_grate_panel(-5.9, ya, 5.9, yb, -0.02, bar_along="x", bar_pitch=0.22, depth=0.14)
        # Outer steel fascia stringer beam
        b.add_box_bounds("steel", "gw_titanium_forged", -6.0, sy * 2.22 - 0.07, -0.40, 6.0, sy * 2.22 + 0.07, 0.08)
        # Dual insulated brushed-steel utility conduit pipes tucked along outer bridge flank
        b.add_cylinder("fine", "gw_titanium_satin", (-6.0, sy * 2.34, -0.14), (6.0, sy * 2.34, -0.14), 0.085, 0.085, segs=10)
        b.add_cylinder("fine", "gw_titanium_forged", (-6.0, sy * 2.34, -0.32), (6.0, sy * 2.34, -0.32), 0.065, 0.065, segs=10)
        # Angled brushed-titanium guardrails along both bridge edges w/ warm LED guide strip
        b.add_railing_run((-5.8, sy * 2.16, 0.08), (5.8, sy * 2.16, 0.08), height=1.12, post_spacing=2.3, kickplate=True, under_light=True)
        # Warm entry abutment bollards
        b.add_bollard(-5.65, sy * 1.85, 0.0, height=0.86, radius=0.11, lit=True)
        b.add_bollard(5.65, sy * 1.85, 0.0, height=0.86, radius=0.11, lit=True)

    # Wave 6F Tier-3 Culvert Footbridge Structural Arch & Utility Engineering
    # (Hero >= 35k tris, strictly inside [-6.39..6.39, -3.40..3.40, -5.5..1.24], 3.1m walking deck & 7.2m arch 100% open!)
    a = t3.Tier3Adapter(b, palette=_GW_T3_PALETTE)
    # 1. Flush expansion-joint grated drainage trenches at both bridge entry aprons
    for ex in (-5.20, 5.20):
        t3.add_grated_trench_frame(
            a, center=(ex, 0.0, 0.0), length=2.85, width=0.42, depth=0.08, bar_pitch=0.13,
            rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
    for sy in (-1.0, 1.0):
        # 2. Arch girder bearing gusset brackets, conduit pipe elbows, braided service looms & handwheel shutoff valves
        for ax in (-3.6, 3.6):
            t3.add_gusset_bracket_rib(
                a, center=(ax, sy * 1.65, -1.25), length=0.58, height=0.62, thick=0.048, flange_w=0.14,
                lightening_holes=2, rot=(0.0, 0.0, math.pi * 0.5 if sy > 0 else -math.pi * 0.5),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
            t3.add_recessed_hex_bolt_plate(
                a, center=(ax + (1.3 if ax > 0 else -1.3), sy * 2.54, -1.65), width=0.72, height=0.54, thick=0.028,
                cols=3, rows=2, rot=(math.pi * 0.5 if sy < 0 else -math.pi * 0.5, 0.0, 0.0),
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(0.0, sy * 2.30, -0.32), pipe_r=0.09, bend_r=0.22, angle_deg=90.0, bolt_count=6,
            rot=(math.pi * 0.5, 0.0, 0.0 if sy < 0 else math.pi),
            pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(1.2, sy * 2.38, -0.20), radius=0.14, spokes=5, stem_h=0.13,
            rot=(sy * math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_braided_hose_loom(
            a, p0=(-5.2, sy * 2.26, -0.36), p1=(-1.8, sy * 2.34, -0.46),
            p2=(1.8, sy * 2.34, -0.46), p3=(5.2, sy * 2.26, -0.36),
            radius=0.024, strands=2, segs=20, ring_segs=10, n_clamps=4,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="accent",
        )
        # 3. Guardrail post anchor flanges, fascia rivet splice strip & abutment NEMA junction box
        for rx in (-5.65, -2.0, 2.0, 5.65):
            t3.add_machined_anchor_flange(
                a, center=(rx, sy * 2.16, 0.08), outer_r=0.13, inner_r=0.055, height=0.045,
                bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
        t3.add_rivet_seam_strip(
            a, p0=(-5.8, sy * 2.26, -0.08), p1=(5.8, sy * 2.26, -0.08),
            width=0.062, thick=0.011, pitch=0.22, up=(0.0, sy, 0.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="chrome",
        )
        t3.add_cable_gland_junction_box(
            a, center=(-4.8, sy * 2.54, -1.05), width=0.30, height=0.24, depth=0.10, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_amber",
        )
    return b.finish()


def build_gw_industrial_deckway_16m(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """16m long (X: -8..+8) x 7.4m wide Heavy Industrial ribbed steel & brutalist concrete equipment deckway.

    Built for mines, fortresses, refineries & cargo yards — ZERO modern car stripes or suburban curbs!
    Features monolithic concrete slabs, twin recessed grated cable/pipe trenches, forged-steel side
    bumper guide-rails, industrial expansion joints & low recessed amber deck markers.
    """
    b = GroundworksBuilder("gw_industrial_deckway_16m", mats)
    # 1. Heavy battered retaining concrete sub-base (-3.5m skirt)
    b.add_frustum_box(
        "heavy", "gw_concrete_retaining",
        z0=-3.5, z1=-0.26,
        bot_bounds=(-8.0, -4.9, 8.0, 4.9),
        top_bounds=(-8.0, -3.75, 8.0, 3.75),
    )
    b.add_box_bounds("raw", "gw_seam_dark", -8.0, -3.72, -0.28, 8.0, 3.72, -0.05)

    # 2. Central heavy cast brutalist concrete cargo/equipment deck (Y = -1.95..+1.95) in 4 heavy slabs
    for i in range(4):
        xa = -8.0 + i * 4.0 + 0.05
        xb = xa + 3.90
        b.add_box_bounds("slab", "gw_concrete_deck", xa, -1.94, -0.22, xb, 1.94, 0.0)
        # Bolted forged-steel expansion plate strips every 4m
        b.add_box_bounds("fine", "gw_titanium_forged", xa - 0.06, -1.94, -0.03, xa + 0.04, 1.94, 0.012)
        # Subtle ribbed steel center traction guide strip (industrial loader/foot track — NOT a car lane line!)
        b.add_box_bounds("fine", "gw_titanium_forged", xa + 0.65, -0.18, -0.01, xb - 0.65, 0.18, 0.014)

    # 3. Twin Recessed Industrial Grated Utility & Conduit Trenches (Y = +-1.96..+-2.86) + Steel Guide Rails!
    for sgn in (-1.0, 1.0):
        ty0, ty1 = min(sgn * 1.98, sgn * 2.86), max(sgn * 1.98, sgn * 2.86)
        for bx in (-6.0, -2.0, 2.0, 6.0):
            b.add_grate_panel(bx - 1.94, ty0, bx + 1.94, ty1, 0.004, bar_along="x", bar_pitch=0.20, depth=0.18)
        # Exposed steel utility conduit pipe visible inside the recessed trench beneath grate!
        b.add_cylinder("fine", "gw_titanium_satin", (-8.0, sgn * 2.42, -0.11), (8.0, sgn * 2.42, -0.11), 0.075, 0.075, segs=8)
        # Heavy battered concrete edge wheel/equipment bumper kerb + bolted forged-steel rub rail
        ky0, ky1 = min(sgn * 2.90, sgn * 3.72), max(sgn * 2.90, sgn * 3.72)
        b.add_box_bounds("heavy", "gw_concrete_retaining", -8.0, ky0, -0.22, 8.0, ky1, 0.28)
        # Steel rub-bar + subtle recessed amber deck edge marker pucks
        b.add_box_bounds("steel", "gw_titanium_forged", -8.0, sgn * 2.96 - 0.07, 0.14, 8.0, sgn * 2.96 + 0.07, 0.25)
        for mx in (-6.0, 0.0, 6.0):
            b.add_box_bounds("raw", "gw_emi_amber", mx - 0.28, sgn * 3.12 - 0.05, 0.26, mx + 0.28, sgn * 3.12 + 0.05, 0.295)
            # Heavy steel tie-down / bumper clamp bracket
            b.add_box_bounds("steel", "gw_titanium_forged", mx - 0.24, ky0 + 0.04, 0.24, mx + 0.24, ky1 - 0.04, 0.34)

    # Wave 4B Tier-3 AAA Industrial Deckway Sub-Assemblies (Hero >= 35k tris, strictly within [-8.01..8.00, -4.88..4.88, -3.50..0.34])
    a = t3.Tier3Adapter(b, palette=_GW_T3_PALETTE)
    # 1. Eight modular 3D open-bar grated utility conduit trench frames (4 per flank along Y = ±2.42)
    for sgn in (-1.0, 1.0):
        for bx in (-6.0, -2.0, 2.0, 6.0):
            t3.add_grated_trench_frame(
                a, center=(bx, sgn * 2.42, 0.0), length=3.65, width=0.82, depth=0.11, bar_pitch=0.14,
                frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
            )
    # 2. Four flanged pressurized utility pipe elbows & 4 rotary shutoff handwheel valves recessed into side kerb bays
    for sgn in (-1.0, 1.0):
        for vx in (-4.0, 4.0):
            t3.add_flanged_pipe_elbow_manifold(
                a, center=(vx, sgn * 3.88, -0.95), pipe_r=0.11, bend_r=0.26, angle_deg=90.0, bolt_count=6,
                rot=(math.pi * 0.5, 0.0, 0.0 if sgn < 0 else math.pi),
                pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
            t3.add_rotary_handwheel_valve(
                a, center=(vx + 0.65, sgn * 3.92, -0.62), radius=0.15, spokes=5, stem_h=0.14,
                rot=(sgn * math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
            )
    # 3. Six recessed hex-bolt expansion-joint deck anchor plates & 6 flush heavy cargo tie-down D-ring recesses
    for ex in (-4.0, 0.0, 4.0):
        for sy in (-1.0, 1.0):
            t3.add_recessed_hex_bolt_plate(
                a, center=(ex, sy * 1.12, 0.006), width=0.58, height=0.42, thick=0.020, cols=3, rows=2,
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
            t3.add_tie_down_d_ring_recess(
                a, center=(ex + 1.85 if ex < 4.0 else -5.85, sy * 1.56, 0.008), size=0.28, depth=0.048, ring_r=0.078,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )
    # 4. Side retaining skirt structural gusset ribs, kerb coping drip trims, rivet splice strips, junction boxes & hose looms
    for sgn in (-1.0, 1.0):
        for gx in (-5.2, 5.2):
            t3.add_gusset_bracket_rib(
                a, center=(gx, sgn * 3.82, -1.55), length=0.62, height=0.58, thick=0.048, flange_w=0.14,
                lightening_holes=2, rot=(0.0, 0.0, math.pi * 0.5 if sgn > 0 else -math.pi * 0.5),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
        t3.add_architectural_coping_drip_trim(
            a, center=(0.0, sgn * 3.31, 0.28), length=15.6, width=0.68, height=0.10, joints=4,
            coping_mat="concrete", trim_mat="gunmetal", drip_mat="dark", cleat_mat="chrome",
        )
        t3.add_rivet_seam_strip(
            a, p0=(-7.8, sgn * 2.94, 0.19), p1=(7.8, sgn * 2.94, 0.19),
            width=0.064, thick=0.012, pitch=0.24, up=(0.0, -sgn, 0.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="chrome",
        )
        t3.add_cable_gland_junction_box(
            a, center=(0.0, sgn * 3.96, -0.75), width=0.34, height=0.28, depth=0.11, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, 0.0 if sgn < 0 else math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_amber",
        )
        t3.add_braided_hose_loom(
            a,
            p0=(-6.5, sgn * 3.88, -0.52), p1=(-2.2, sgn * 3.98, -0.68),
            p2=(2.2, sgn * 3.98, -0.68), p3=(6.5, sgn * 3.88, -0.52),
            radius=0.028, strands=2, segs=22, ring_segs=10, n_clamps=4,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="accent",
        )

    return b.finish()


def build_gw_industrial_junction_16m(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """16m x 16m Heavy Industrial steel-plate & grated utility junction matching gw_industrial_deckway_16m.

    ZERO zebra crosswalks or traffic paint! Heavy brutalist concrete deck, forged-steel octagonal
    maintenance hatch centerpiece, connecting grated cable trenches & corner armored bumper bollards.
    """
    b = GroundworksBuilder("gw_industrial_junction_16m", mats)
    b.add_frustum_box(
        "heavy", "gw_concrete_retaining",
        z0=-3.5, z1=-0.26,
        bot_bounds=(-8.8, -8.8, 8.8, 8.8),
        top_bounds=(-8.0, -8.0, 8.0, 8.0),
    )
    b.add_box_bounds("raw", "gw_seam_dark", -8.0, -8.0, -0.28, 8.0, 8.0, -0.05)

    # 4x4 heavy industrial concrete deck slabs
    for ix in range(4):
        for iy in range(4):
            xa = -7.96 + ix * 3.98 + 0.05
            xb = xa + 3.88
            ya = -7.96 + iy * 3.98 + 0.05
            yb = ya + 3.88
            b.add_box_bounds("slab", "gw_concrete_deck", xa, ya, -0.22, xb, yb, 0.0)

    # Corner armored concrete kerb blocks matching Y/X = +-2.90..+-8.0 seamlessly
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            pts = [
                (sx * 2.90, sy * 8.0),
                (sx * 8.0,  sy * 8.0),
                (sx * 8.0,  sy * 2.90),
                (sx * 4.55, sy * 2.90),
                (sx * 2.90, sy * 4.55),
            ]
            if sx * sy < 0:
                pts.reverse()
            b.add_prism_xy("heavy", "gw_concrete_retaining", pts, -0.20, 0.28)
            # Corner steel guard bumper & single heavy industrial bollard
            b.add_bollard(sx * 4.35, sy * 4.35, 0.28, height=0.82, radius=0.13, lit=True)
            # Matching grated utility trench stubs connecting smoothly to all 4 arms
            b.add_grate_panel(
                min(sx * 4.6, sx * 7.8), min(sy * 1.98, sy * 2.86),
                max(sx * 4.6, sx * 7.8), max(sy * 1.98, sy * 2.86),
                0.004, bar_along="x", bar_pitch=0.20, depth=0.16,
            )
            b.add_grate_panel(
                min(sx * 1.98, sx * 2.86), min(sy * 4.6, sy * 7.8),
                max(sx * 1.98, sx * 2.86), max(sy * 4.6, sy * 7.8),
                0.004, bar_along="y", bar_pitch=0.20, depth=0.16,
            )

    # Heavy industrial bolted steel central service plate & recessed perimeter grating ring
    oct_pts = [(2.25 * math.cos(math.tau * k / 8.0 + math.pi / 8.0), 2.25 * math.sin(math.tau * k / 8.0 + math.pi / 8.0)) for k in range(8)]
    b.add_prism_xy("steel", "gw_titanium_forged", oct_pts, -0.04, 0.022)
    inner_oct = [(1.70 * math.cos(math.tau * k / 8.0 + math.pi / 8.0), 1.70 * math.sin(math.tau * k / 8.0 + math.pi / 8.0)) for k in range(8)]
    b.add_prism_xy("raw", "gw_rusty_grate", inner_oct, -0.02, 0.028)
    for k in range(4):
        ang = k * math.pi * 0.5 + math.pi * 0.25
        b.add_box("raw", "gw_emi_amber", (2.05 * math.cos(ang), 2.05 * math.sin(ang), 0.028), (0.42, 0.10, 0.016), rot_deg=(0.0, 0.0, math.degrees(ang) + 90.0))

    # Wave 6F Tier-3 Industrial Junction Heavy Utility & Service Vault Detail
    # (Hero >= 35k tris, strictly inside [-8.78..8.78, -8.78..8.78, -3.5..1.10], 4-way corridor 100% open!)
    a = t3.Tier3Adapter(b, palette=_GW_T3_PALETTE)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            # 1. Matching 3D open-bar grated cable/pipe trench frames on all 4 arms
            t3.add_grated_trench_frame(
                a, center=(sx * 6.2, sy * 2.42, 0.0), length=3.05, width=0.82, depth=0.10, bar_pitch=0.14,
                frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
            )
            t3.add_grated_trench_frame(
                a, center=(sx * 2.42, sy * 6.2, 0.0), length=3.05, width=0.82, depth=0.10, bar_pitch=0.14,
                rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
            )
            # 2. Corner bollard machined anchor flanges, cargo tie-down D-rings & bolted utility access plates
            t3.add_machined_anchor_flange(
                a, center=(sx * 4.35, sy * 4.35, 0.28), outer_r=0.22, inner_r=0.13, height=0.065,
                bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
            t3.add_tie_down_d_ring_recess(
                a, center=(sx * 3.1, sy * 3.1, 0.008), size=0.34, depth=0.05, ring_r=0.09,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )
            t3.add_recessed_hex_bolt_plate(
                a, center=(sx * 6.2, sy * 6.2, 0.285), width=0.72, height=0.56, thick=0.020, cols=3, rows=2,
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
    # 3. Retaining-skirt pressurized pipe manifolds, rotary shutoff valves, gusset ribs & NEMA boxes
    for sgn in (-1.0, 1.0):
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(0.0, sgn * 8.20, -1.25), pipe_r=0.12, bend_r=0.26, angle_deg=90.0, bolt_count=6,
            rot=(math.pi * 0.5, 0.0, 0.0 if sgn < 0 else math.pi),
            pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(0.85, sgn * 8.24, -0.92), radius=0.16, spokes=5, stem_h=0.14,
            rot=(sgn * math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_gusset_bracket_rib(
            a, center=(sgn * 8.18, 0.0, -1.55), length=0.56, height=0.60, thick=0.05, flange_w=0.14,
            lightening_holes=2, rot=(0.0, 0.0, 0.0 if sgn > 0 else math.pi),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_cable_gland_junction_box(
            a, center=(sgn * 8.22, 1.6, -0.82), width=0.34, height=0.28, depth=0.11, glands_bottom=3, glands_side=1,
            rot=(0.0, 0.0, math.pi * 0.5 if sgn > 0 else -math.pi * 0.5),
            box_mat="frame", lid_mat="gunmetal", led_mat="emi_amber",
        )
    return b.finish()


def build_gw_frontier_boardwalk_12m(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """12m long (X: -6..+6) x 3.8m wide weathered cedar-timber & forged-steel frontier boardwalk/alley deck.

    Authentic frontier_timber_concrete & seedier back-alley walkway: weathered horizontal timber
    deck planks with real plank seams, dark forged-steel side stringers & brackets, concrete/timber
    support pilings plunging -3.8m into sloped forest earth, low timber curb beams & sparse warm lanterns.
    """
    b = GroundworksBuilder("gw_frontier_boardwalk_12m", mats)
    # 1. Twin dark forged-steel structural longitudinal stringers (Y = +-1.65)
    for sy in (-1.0, 1.0):
        yc = sy * 1.65
        b.add_box_bounds("steel", "gw_titanium_forged", -6.0, yc - 0.10, -0.34, 6.0, yc + 0.10, -0.06)
        # Weathered cedar edge curb timber bolted on top of planks
        b.add_box_bounds("slab", "gw_weathered_timber", -6.0, sy * 1.78 - 0.12, -0.04, 6.0, sy * 1.78 + 0.12, 0.14)
        # Forged-steel tie-down brackets every 2m along edge curb
        for bx in (-5.0, -3.0, -1.0, 1.0, 3.0, 5.0):
            b.add_box_bounds("fine", "gw_titanium_forged", bx - 0.08, sy * 1.78 - 0.15, 0.02, bx + 0.08, sy * 1.78 + 0.15, 0.165)

    # 2. Thirty-six individual chamfered weathered cedar deck planks (X: -6..+6, 0.33m pitch w/ crisp plank gaps!)
    for i in range(36):
        xa = -6.0 + i * (12.0 / 36.0) + 0.015
        xb = xa + (12.0 / 36.0) - 0.032
        # Subtle 8mm organic height/grain stagger so planks catch raking sunlight!
        dz = 0.008 if (i % 3 == 0) else (-0.005 if (i % 2 == 0) else 0.0)
        b.add_box_bounds("slab", "gw_weathered_timber", xa, -1.68, -0.10, xb, 1.68, 0.0 + dz)

    # 3. Cross-joists + deep -3.8m battered concrete-footing & timber pilings (zero floating on slopes!)
    for px in (-4.8, -1.6, 1.6, 4.8):
        b.add_box_bounds("steel", "gw_titanium_forged", px - 0.09, -1.78, -0.38, px + 0.09, 1.78, -0.10)
        for sy in (-1.0, 1.0):
            py = sy * 1.56
            b.add_cylinder("slab", "gw_weathered_timber", (px, py, -2.6), (px, py, -0.34), 0.14, 0.14, segs=8)
            b.add_box_bounds("heavy", "gw_concrete_retaining", px - 0.34, py - 0.34, -3.8, px + 0.34, py + 0.34, -2.2)

    # 4. Sparse warm cedar-and-steel low lantern posts on alternating sides
    b.add_bollard(-4.0, -1.78, 0.14, height=0.84, radius=0.095, lit=True, timber=True)
    b.add_bollard(4.0, 1.78, 0.14, height=0.84, radius=0.095, lit=True, timber=True)

    # Wave 6F Tier-3 Working-Class Frontier Boardwalk Hardware: Bolted Iron Joist Hangers, Pilings & Utility Lines
    # (Hero >= 35k tris, strictly inside [-6.0..6.0, -1.93..1.93, -3.8..0.98], timber deck planks 100% open & walkable!)
    a = t3.Tier3Adapter(b, palette=_GW_T3_PALETTE)
    # 1. Bolted iron piling collar flanges & structural knee-brace gussets under every piling bent
    for px in (-4.8, -1.6, 1.6, 4.8):
        for sy in (-1.0, 1.0):
            t3.add_machined_anchor_flange(
                a, center=(px, sy * 1.56, -2.20), outer_r=0.24, inner_r=0.14, height=0.075,
                bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
            t3.add_gusset_bracket_rib(
                a, center=(px, sy * 1.48, -0.58), length=0.36, height=0.38, thick=0.032, flange_w=0.09,
                lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5 if sy > 0 else math.pi * 0.5),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
    # 2. Curb-beam bolted iron tie-down plates, stringer rivet strips, under-deck pipe & braided conduit loom
    for sy in (-1.0, 1.0):
        for bx in (-5.0, -1.0, 3.0):
            t3.add_recessed_hex_bolt_plate(
                a, center=(bx, sy * 1.78, 0.162), width=0.28, height=0.22, thick=0.015, cols=2, rows=2,
                plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
        t3.add_rivet_seam_strip(
            a, p0=(-5.8, sy * 1.76, -0.20), p1=(5.8, sy * 1.76, -0.20),
            width=0.060, thick=0.010, pitch=0.20, up=(0.0, sy, 0.0),
            strip_mat="gunmetal", groove_mat="dark", rivet_mat="chrome",
        )
        t3.add_braided_hose_loom(
            a, p0=(-5.2, sy * 1.25, -0.34), p1=(-1.8, sy * 1.25, -0.44),
            p2=(1.8, sy * 1.25, -0.44), p3=(5.2, sy * 1.25, -0.34),
            radius=0.022, strands=2, segs=20, ring_segs=10, n_clamps=4,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="accent",
        )
    # 3. Underside drainage pipe elbow, lantern post anchor flanges, NEMA junction box & entry grate frames
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(0.0, -1.20, -0.45), pipe_r=0.085, bend_r=0.20, angle_deg=90.0, bolt_count=6,
        rot=(math.pi * 0.5, 0.0, 0.0), pipe_mat="gunmetal", flange_mat="frame", gasket_mat="dark", bolt_mat="chrome",
    )
    for lx, ly in ((-4.0, -1.78), (4.0, 1.78)):
        t3.add_machined_anchor_flange(
            a, center=(lx, ly, 0.14), outer_r=0.14, inner_r=0.09, height=0.045,
            bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
    t3.add_cable_gland_junction_box(
        a, center=(-4.0, -1.62, -0.58), width=0.26, height=0.22, depth=0.09, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, 0.0), box_mat="gunmetal", lid_mat="frame", led_mat="emi_amber",
    )
    for ex in (-5.55, 5.55):
        t3.add_grated_trench_frame(
            a, center=(ex, 0.0, 0.0), length=2.90, width=0.38, depth=0.07, bar_pitch=0.13,
            rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
    return b.finish()


# ---------------------------------------------------------------------------
# 5. Canonical 15-Module Registry, Cache Builder & GLB Exporter
# ---------------------------------------------------------------------------
GROUNDWORKS_SPECS: list[tuple[str, str, Callable[[dict[str, bpy.types.Material]], bpy.types.Mesh]]] = [
    ("gw_concrete_terrace_pad_24m",      "24m x 24m poured-concrete terrace deck w/ -8m battered retaining skirt & curbs",    build_gw_concrete_terrace_pad_24m),
    ("gw_concrete_terrace_pad_12m",      "12m x 12m compact battered concrete foundation pad w/ -6m retaining skirt",         build_gw_concrete_terrace_pad_12m),
    ("gw_paved_road_straight_16m",       "16m x 8.4m Concord Civic sci-fi stone pedestrian concourse w/ grated drains",       build_gw_paved_road_straight_16m),
    ("gw_paved_road_intersection_16m",   "16m x 16m Concord Civic architectural stone plaza node (ZERO car crosswalks!)",     build_gw_paved_road_intersection_16m),
    ("gw_metal_walkway_deck_8m",         "8m x 3m bolted steel & rusty-grate elevated walkway w/ -6m braced piers",           build_gw_metal_walkway_deck_8m),
    ("gw_concrete_grand_stairs_8m",      "8m wide x 4m rise battered concrete grand stairs w/ handrails & step lights",       build_gw_concrete_grand_stairs_8m),
    ("gw_access_ramp_12m",               "12m x 6m heavy cargo/pedestrian deck ramp (3.6m rise) w/ steel traction ribs",      build_gw_access_ramp_12m),
    ("gw_gravel_dirt_track_16m",         "16m x 5.2m organic frontier crushed-gravel footpath w/ stepping flagstones & logs", build_gw_gravel_dirt_track_16m),
    ("gw_retaining_embankment_wall_16m", "16m x 8m tall stepped battered concrete retaining wall w/ buttresses & rail",       build_gw_retaining_embankment_wall_16m),
    ("gw_plaza_courtyard_tile_16m",      "16m x 16m stone-and-concrete paved courtyard plaza w/ linear lights & drains",      build_gw_plaza_courtyard_tile_16m),
    ("gw_perimeter_security_fence_12m",  "12m Jersey-barrier base + brushed-steel security fence + floodlight posts",         build_gw_perimeter_security_fence_12m),
    ("gw_culvert_footbridge_12m",        "12m concrete-and-steel pedestrian/utility gully bridge w/ -5.5m abutments",         build_gw_culvert_footbridge_12m),
    ("gw_industrial_deckway_16m",        "16m x 7.4m heavy industrial concrete & grated cable-trench equipment deckway",      build_gw_industrial_deckway_16m),
    ("gw_industrial_junction_16m",       "16m x 16m heavy industrial steel-plate & grated utility corridor junction",         build_gw_industrial_junction_16m),
    ("gw_frontier_boardwalk_12m",        "12m x 3.8m weathered cedar-timber & forged-steel frontier boardwalk / alley deck",  build_gw_frontier_boardwalk_12m),
]


def build_groundworks_kit_cache(
    mats: dict[str, bpy.types.Material] | None = None,
    *,
    export_dir: str | None = None,
    part_ids: list[str] | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, Any]]:
    """Builds all 12 Groundworks PBR meshes in memory and optionally exports `.glb` + manifest."""
    if mats is None:
        mats = build_groundworks_materials()
    if export_dir is not None:
        os.makedirs(export_dir, exist_ok=True)

    wanted = set(part_ids) if part_ids else None
    cache: dict[str, bpy.types.Mesh] = {}
    records: list[dict[str, Any]] = []
    t_all = time.time()
    total_tris = 0

    for idx, (pid, desc, fn) in enumerate(GROUNDWORKS_SPECS, start=1):
        if wanted is not None and pid not in wanted:
            continue
        t0 = time.time()
        mesh = fn(mats)
        cache[pid] = mesh

        tris = len(mesh.loop_triangles)
        verts = len(mesh.vertices)
        total_tris += tris
        xs = [v.co.x for v in mesh.vertices]
        ys = [v.co.y for v in mesh.vertices]
        zs = [v.co.z for v in mesh.vertices]
        bmin = [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)]
        bmax = [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)]
        size_m = [round(bmax[i] - bmin[i], 3) for i in range(3)]
        mat_names = [m.name for m in mesh.materials if m is not None]

        glb_rel = f"SourceAssets/generated/loc_kit/groundworks_kit/{pid}.glb"
        size_bytes = 0
        if export_dir is not None:
            glb_path = os.path.join(export_dir, f"{pid}.glb")
            tmp_obj = bpy.data.objects.new(pid, mesh)
            bpy.context.scene.collection.objects.link(tmp_obj)
            export_glb(tmp_obj, glb_path)
            bpy.data.objects.remove(tmp_obj, do_unlink=True)
            size_bytes = os.path.getsize(glb_path)
            glb_rel = os.path.relpath(glb_path, PROJECT).replace(os.sep, "/")

        rec = {
            "index": idx,
            "id": pid,
            "desc": desc,
            "visual_glb": glb_rel,
            "glb": f"{pid}.glb",
            "ue_static_mesh": f"{GW_UE_FOLDER}/SM_{pid}.SM_{pid}",
            "triangles": tris,
            "tris": tris,
            "vertices": verts,
            "verts": verts,
            "size_bytes": size_bytes,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size_m,
            "materials": mat_names,
            "build_s": round(time.time() - t0, 2),
        }
        records.append(rec)
        if verbose:
            print(
                f"  [GW {idx:02d}/{len(GROUNDWORKS_SPECS):02d}] {pid:34s} | tris={tris:6,d} | "
                f"size={size_m[0]:5.1f}x{size_m[1]:5.1f}x{size_m[2]:4.1f}m | z=[{bmin[2]:5.1f},{bmax[2]:4.1f}] | "
                f"{size_bytes // 1024:4d} KB | {rec['build_s']:.2f}s",
                flush=True,
            )

    manifest: dict[str, Any] = {
        "schema_version": "1.1.0",
        "kit": "groundworks_kit",
        "culture": "groundworks_kit",
        "display_name": "Engineered Groundworks & Sci-Fi Pathways Kit (15 Concrete, Stone Concourse, Industrial Deckway, Timber Boardwalk & Retaining Modules)",
        "tier": "tier2_3_flagship_nanite",
        "ue_content_folder": GW_UE_FOLDER,
        "biome": "arden_temperate_universal",
        "design_laws": "Docs/MODULAR_GRAMMAR.md (5 Permanent Manmade Design Laws — ZERO dark_metal, ZERO clay)",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "module_count": len(records),
        "total_unique_tris": total_tris,
        "build_elapsed_s": round(time.time() - t_all, 2),
        "modules": records,
        "parts": records,
    }

    if export_dir is not None:
        man_path = os.path.join(export_dir, "groundworks_kit_manifest.json")
        with open(man_path, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[groundworks_kit] Exported {len(records)} GLBs ({total_tris:,d} unique tris) -> {man_path} "
                f"in {manifest['build_elapsed_s']:.2f}s",
                flush=True,
            )
    return cache, manifest


def main() -> None:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    mats = build_groundworks_materials()
    build_groundworks_kit_cache(mats, export_dir=GW_OUT_DIR, verbose=True)


if __name__ == "__main__":
    main()

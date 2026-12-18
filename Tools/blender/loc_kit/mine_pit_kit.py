"""Engineered Open-Pit Mine Retaining Walls, Walkable Scaffolding & Bore Chamber Kit (`mine_pit_kit.py`).

Builds and exports 6 high-detail, world-aligned dual-scale scanned-PBR industrial mining
excavation modules into `SourceAssets/generated/loc_kit/mine_pit_kit/`:

  1. mp_pit_retaining_bench_32m          — 32m x 16m-drop battered rock-bolted concrete/steel pit wall w/ -4m toe embed
  2. mp_pit_corner_buttress_16m          — 16m x 16m x 16m-drop octagonal corner buttress pier w/ floodlight rig
  3. mp_scaffolding_switchback_descent_16m — 100% WALKABLE 16m-drop grated-steel switchback stair tower w/ work-lamps
  4. mp_scaffolding_catwalk_span_24m     — 24m cantilevered grated pit-wall catwalk, ore pipes, cables & floodlights
  5. mp_pit_floor_bore_chamber_48m       — 48m x 48m pit-floor extraction deck w/ glowing plasma-bore collar & hoppers
  6. mp_ore_conveyor_incline_32m         — Steep 16m-rise enclosed steel-truss ore conveyor & bucket-hoist spine

Snap Contract (exact millimeter alignment across stepped -48m pits!):
  - Pit wall benches run X in [-16, +16], top inner lip at (Y = 0, Z = 0), battered front face
    flares toward +Y (into pit) to Y = +3.0m at Z = -16m (buttress noses to Y = +3.7m), back
    embeds to Y = -5.5m, toe embeds to Z = -20.0m.
  - Switchback scaffolding & cantilevered catwalks anchor at the same wall line (Y = 0, Z = 0)
    with their walkable stair/catwalk envelope at Y in [+3.8, +9.4] (100% clear of battered wall!)
    and steel tie-back struts + top entry gangway reaching back to Y = -2.2m.
  - Side portals of `mp_scaffolding_switchback_descent_16m` (X = +-7.0, Y in [+3.8, +6.6]) snap
    dead-flush to `mp_scaffolding_catwalk_span_24m` (X = +-12.0, Y in [+3.8, +6.6])!
  - `mp_ore_conveyor_incline_32m` climbs exact +16.0m Z over +21.0m X run so 3 chained end-to-end
    climb smoothly from Z = -48m -> -32m -> -16m -> 0m clearing every stepped bench lip!

ALWAYS run on AWS NVIDIA GPU (NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/mine_pit_kit.py \\
      --sync-out SourceAssets/generated/loc_kit/mine_pit_kit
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
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

MP_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "mine_pit_kit")
MP_UE_FOLDER = "/Game/Art/Modular/mine_pit_kit"

_MP_T3_BUCKET_MAP: dict[str, str] = {
    "heavy": "heavy",
    "mega": "heavy",
    "monolith": "heavy",
    "struct": "steel",
    "plate": "slab",
    "mech": "steel",
    "fine": "fine",
    "smooth": "fine",
    "raw": "raw",
}

_MP_T3_PALETTE: dict[str, str] = {
    "hull": "mp_steel_forged",
    "gunmetal": "mp_steel_forged",
    "frame": "mp_steel_forged",
    "dark": "mp_seam_dark",
    "chrome": "mp_steel_satin",
    "brass": "mp_mining_ochre",
    "copper": "mp_corrugated_rust",
    "rubber": "mp_rubber_belt",
    "fabric": "mp_rubber_belt",
    "wood": "mp_corrugated_rust",
    "concrete": "mp_concrete_wall",
    "grate": "mp_rusty_grate",
    "ceramic": "mp_concrete_deck",
    "accent": "mp_mining_ochre",
    "accent_red": "mp_mining_ochre",
    "accent_blue": "mp_steel_satin",
    "hazard": "mp_safety_amber",
    "emi_cyan": "mp_emi_plasma_cyan",
    "emi_amber": "mp_emi_worklamp",
    "emi_warm": "mp_emi_worklamp",
    "emi_red": "mp_emi_beacon",
    "emi_green": "mp_emi_plasma_cyan",
    "ui_screen": "mp_emi_plasma_cyan",
    "signage": "mp_signage_plate",
}

# ---------------------------------------------------------------------------
# 1. Bevel Buckets & Canonical Material Slots (100% Distinct Datablocks!)
# ---------------------------------------------------------------------------
# (bevel_width_m, bevel_segments, sharp_angle_deg)
MP_BUCKETS: dict[str, tuple[float, int, float]] = {
    "heavy":  (0.085, 2, 26.0),  # Massive battered pit retaining walls, buttresses, floor bore collar
    "slab":   (0.032, 2, 26.0),  # Concrete bench coping, terrace slabs, hoppers, lift plinths
    "steel":  (0.016, 2, 28.0),  # H-columns, trusses, I-beam stringers, handrails, tie-back beams
    "fine":   (0.007, 1, 30.0),  # Rock-bolt plates, grate bars, lamp cages, pipes, ladder rungs
    "raw":    (0.0,   0, 38.0),  # Emissives, signage, basalt ore mounds, conveyor belt rubber
}

MP_SLOTS: list[str] = [
    "mp_concrete_wall",       # Dark damp battered pit-wall retaining concrete (concrete_brutalist)
    "mp_concrete_deck",       # Weathered poured-concrete extraction floor & coping slabs (concrete_brutalist)
    "mp_steel_forged",        # Heavy dark forged-steel columns, trusses, rock-bolt plates (brushed_titanium)
    "mp_steel_satin",         # Brushed galvanized titanium handrails, pipes & guardrails (brushed_titanium)
    "mp_rusty_grate",         # Real CC0 scanned industrial steel grating for stairs & catwalks (rusty_grate)
    "mp_mining_ochre",        # Heavy weathered caterpillar mining ochre equipment frames (painted_steel)
    "mp_corrugated_rust",     # Weathered corrugated steel conveyor hoods & ore chutes (corrugated_rust)
    "mp_safety_amber",        # High-visibility weathered yellow-amber safety coping & stair nosing (painted_steel)
    "mp_basalt_ore",          # Dark crushed basalt quarry rock & ore mounds (cliff_rock)
    "mp_rubber_belt",         # Heavy dark industrial ribbed conveyor belt (asphalt_pad)
    "mp_seam_dark",           # Deep recessed expansion-joint shadow channels & wet sump interiors
    "mp_emi_worklamp",        # Warm industrial 3000K caged work-lamp tungsten/amber glow
    "mp_emi_flood",           # Bright crisp floodlight lens face
    "mp_emi_plasma_cyan",     # Electric-cyan plasma-bore collar containment glow
    "mp_emi_geothermal",      # Deep molten-amber geothermal bore-shaft glow
    "mp_emi_beacon",          # Red-orange industrial warning beacon strobe
    "mp_signage_plate",       # Crisp scifi_signage_atlas.png industrial hazard stencils
]
MP_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(MP_SLOTS)}


# ---------------------------------------------------------------------------
# 2. World-Aligned Dual-Scale Scanned PBR Shader System (ZERO dark_metal!)
# ---------------------------------------------------------------------------
def _make_mp_world_pbr(
    name: str,
    base_id: str,
    *,
    tint: tuple[float, float, float] = (1.0, 1.0, 1.0),
    macro_scale: float = 0.09,
    detail_scale: float = 0.34,
    detail_blend: float = 0.50,
    metallic: float = 0.0,
    rough_lo: float = 0.56,
    rough_hi: float = 0.94,
    rough_bias: float = 0.0,
    bump_strength: float = 0.96,
    bump_distance: float = 0.10,
    moss_amount: float = 0.14,
    rain_streak: float = 0.28,
    ao_distance: float = 2.4,
    ao_strength: float = 0.72,
    edge_wear: float = 0.32,
    desat_raw: float | None = None,
    val_boost: float = 1.0,
    is_metal: bool = False,
) -> bpy.types.Material:
    """Dual-scale world-aligned box-projected CC0 scanned PBR shader tuned for deep open-pit mines."""
    assert base_id != "dark_metal", "FORBIDDEN: dark_metal diamond-plate is banned!"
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
    out.location = (1720, 120)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1380, 120)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.42 if not is_metal else 0.54)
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

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-740, 820)
    n_macro.inputs["Scale"].default_value = 0.085
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    n_mid = nt.nodes.new("ShaderNodeTexNoise")
    n_mid.location = (-740, 1020)
    n_mid.inputs["Scale"].default_value = 0.38
    n_mid.inputs["Detail"].default_value = 7.0
    n_mid.inputs["Roughness"].default_value = 0.68
    nt.links.new(geom.outputs["Position"], n_mid.inputs["Vector"])

    macro_f = pbr._mix_float(nt, 0.45, n_macro.outputs["Fac"], n_mid.outputs["Fac"], loc=(-520, 880))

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
        col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.54, col_sock, ao_d.outputs["Color"], loc=(-100, 420))

    macro_tint = pbr._mix_rgba(
        nt, "MIX", macro_f,
        (0.82, 0.83, 0.81),
        (1.10, 1.08, 1.05),
        loc=(-100, 740), clamp_result=False,
    )
    col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.72, col_sock, macro_tint, loc=(120, 460))

    if rgh_m is not None and rgh_d is not None:
        r_base = pbr._mix_float(nt, detail_blend, rgh_m.outputs["Color"], rgh_d.outputs["Color"], loc=(-580, -480))
    elif rgh_d is not None:
        r_base = rgh_d.outputs["Color"]
    else:
        r_base = 0.5 * (rough_lo + rough_hi)
    r_add = pbr._math(nt, "ADD", r_base, rough_bias, loc=(-360, -480))
    r_var = pbr._math(nt, "MULTIPLY", pbr._math(nt, "SUBTRACT", macro_f, 0.5, loc=(-360, -300)), 0.24, loc=(-200, -300))
    r_comb = pbr._math(nt, "ADD", r_add, r_var, loc=(-40, -440))
    rough_sock = pbr._map_range(nt, r_comb, rough_lo, rough_hi, rough_lo, rough_hi, loc=(160, -440), clamp=True)
    metal_sock = pbr._math(nt, "ADD", float(metallic), 0.0, loc=(160, -620), use_clamp=True)

    normal_sock = None
    if nor_d is not None and bump_strength > 1e-4:
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (-560, -920)
        nmap.inputs["Strength"].default_value = bump_strength * 0.78
        nt.links.new(nor_d.outputs["Color"], nmap.inputs["Color"])
        normal_sock = nmap.outputs["Normal"]
    if dsp_m is not None and bump_strength > 1e-4:
        bm1 = nt.nodes.new("ShaderNodeBump")
        bm1.location = (-320, -1080)
        bm1.inputs["Strength"].default_value = bump_strength * 0.65
        bm1.inputs["Distance"].default_value = bump_distance * 1.45
        nt.links.new(dsp_m.outputs["Color"], bm1.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, bm1.inputs["Normal"])
        normal_sock = bm1.outputs["Normal"]
    if dsp_d is not None and bump_strength > 1e-4:
        bm2 = nt.nodes.new("ShaderNodeBump")
        bm2.location = (-80, -1180)
        bm2.inputs["Strength"].default_value = bump_strength * 0.54
        bm2.inputs["Distance"].default_value = bump_distance * 0.55
        nt.links.new(dsp_d.outputs["Color"], bm2.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, bm2.inputs["Normal"])
        normal_sock = bm2.outputs["Normal"]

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
        g_fac = pbr._math(nt, "MULTIPLY", ao_cav, ao_strength * 0.58, loc=(800, 260), use_clamp=True)
        col_sock = pbr._mix_rgba(nt, "MIX", g_fac, col_sock, (0.07, 0.08, 0.08), loc=(980, 440))
        rough_sock = pbr._mix_float(nt, g_fac, rough_sock, 0.92, loc=(980, -380))

    if edge_wear > 1e-3:
        ew = pbr._map_range(nt, geom.outputs["Pointiness"], 0.515, 0.60, 0.0, edge_wear * 0.48, loc=(640, 680))
        ew_col = (0.76, 0.78, 0.80) if is_metal else (0.60, 0.59, 0.56)
        col_sock = pbr._mix_rgba(nt, "MIX", ew, col_sock, ew_col, loc=(1140, 500))
        if is_metal:
            rough_sock = pbr._mix_float(nt, ew, rough_sock, 0.24, loc=(1140, -300))

    if rain_streak > 1e-3:
        mp_r = nt.nodes.new("ShaderNodeMapping")
        mp_r.location = (120, -140)
        mp_r.inputs["Scale"].default_value = (0.75, 0.75, 0.11)
        nt.links.new(geom.outputs["Position"], mp_r.inputs["Vector"])
        n_rain = nt.nodes.new("ShaderNodeTexNoise")
        n_rain.location = (320, -140)
        n_rain.inputs["Scale"].default_value = 1.5
        n_rain.inputs["Detail"].default_value = 5.0
        nt.links.new(mp_r.outputs["Vector"], n_rain.inputs["Vector"])
        abs_nz = pbr._math(nt, "ABSOLUTE", sep_n.outputs["Z"], loc=(320, 40))
        vert_mask = pbr._map_range(nt, abs_nz, 0.22, 0.66, 1.0, 0.0, loc=(480, 40), interp="SMOOTHSTEP")
        r_mask = pbr._map_range(nt, n_rain.outputs["Fac"], 0.42, 0.74, 0.0, 1.0, loc=(480, -140), interp="SMOOTHSTEP")
        rain_f = pbr._math(
            nt, "MULTIPLY",
            pbr._math(nt, "MULTIPLY", vert_mask, r_mask, loc=(660, -60), use_clamp=True),
            rain_streak, loc=(820, -60), use_clamp=True,
        )
        col_sock = pbr._mix_rgba(nt, "MIX", rain_f, col_sock, (0.06, 0.07, 0.07), loc=(1180, 320))
        rough_sock = pbr._mix_float(nt, rain_f, rough_sock, 0.44, loc=(1180, -480))

    if moss_amount > 1e-3:
        up_m = pbr._map_range(nt, sep_n.outputs["Z"], 0.50, 0.88, 0.0, 1.0, loc=(480, 120), interp="SMOOTHSTEP")
        m_n = pbr._map_range(nt, macro_f, 0.44, 0.78, 0.0, 1.0, loc=(480, -240), interp="SMOOTHSTEP")
        moss_f = pbr._math(
            nt, "MULTIPLY",
            pbr._math(nt, "MULTIPLY", up_m, m_n, loc=(680, 100), use_clamp=True),
            moss_amount, loc=(860, 100), use_clamp=True,
        )
        col_sock = pbr._mix_rgba(nt, "MIX", moss_f, col_sock, (0.08, 0.14, 0.07), loc=(1260, 420))
        rough_sock = pbr._mix_float(nt, moss_f, rough_sock, 0.94, loc=(1260, -420))
        metal_sock = pbr._mix_float(nt, moss_f, metal_sock, 0.0, loc=(1260, -620))

    nt.links.new(col_sock, bsdf.inputs["Base Color"])
    nt.links.new(rough_sock, bsdf.inputs["Roughness"])
    nt.links.new(metal_sock, bsdf.inputs["Metallic"])
    if normal_sock is not None:
        nt.links.new(normal_sock, bsdf.inputs["Normal"])

    mat.use_fake_user = True
    return mat


def build_mine_pit_materials(prefix: str = "MP") -> dict[str, bpy.types.Material]:
    """Builds all 17 distinct open-pit engineering scanned-PBR material datablocks."""
    mats: dict[str, bpy.types.Material] = {}

    mats["mp_concrete_wall"] = _make_mp_world_pbr(
        f"{prefix}_concrete_wall", "concrete_brutalist",
        tint=(0.44, 0.44, 0.43), macro_scale=0.075, detail_scale=0.28, detail_blend=0.54,
        metallic=0.0, rough_lo=0.60, rough_hi=0.95, rough_bias=0.02,
        bump_strength=1.18, bump_distance=0.14, moss_amount=0.22, rain_streak=0.42,
        ao_distance=3.0, ao_strength=0.78, edge_wear=0.30, desat_raw=0.36, val_boost=1.16,
    )
    mats["mp_concrete_deck"] = _make_mp_world_pbr(
        f"{prefix}_concrete_deck", "concrete_brutalist",
        tint=(0.54, 0.53, 0.50), macro_scale=0.10, detail_scale=0.34, detail_blend=0.52,
        metallic=0.0, rough_lo=0.60, rough_hi=0.94, rough_bias=0.01,
        bump_strength=1.02, bump_distance=0.10, moss_amount=0.14, rain_streak=0.18,
        ao_distance=2.4, ao_strength=0.72, edge_wear=0.32, desat_raw=0.40, val_boost=1.20,
    )
    mats["mp_steel_forged"] = _make_mp_world_pbr(
        f"{prefix}_steel_forged", "brushed_titanium",
        tint=(0.20, 0.23, 0.26), macro_scale=0.18, detail_scale=0.50, detail_blend=0.36,
        metallic=0.86, rough_lo=0.28, rough_hi=0.64, rough_bias=-0.04,
        bump_strength=0.72, bump_distance=0.05, moss_amount=0.04, rain_streak=0.14,
        ao_distance=1.8, ao_strength=0.66, edge_wear=0.48, desat_raw=0.20, val_boost=2.00, is_metal=True,
    )
    mats["mp_steel_satin"] = _make_mp_world_pbr(
        f"{prefix}_steel_satin", "brushed_titanium",
        tint=(0.62, 0.66, 0.70), macro_scale=0.22, detail_scale=0.58, detail_blend=0.34,
        metallic=0.84, rough_lo=0.24, rough_hi=0.56, rough_bias=-0.06,
        bump_strength=0.60, bump_distance=0.04, moss_amount=0.02, rain_streak=0.08,
        ao_distance=1.4, ao_strength=0.58, edge_wear=0.42, desat_raw=0.20, val_boost=2.12, is_metal=True,
    )
    mats["mp_rusty_grate"] = _make_mp_world_pbr(
        f"{prefix}_rusty_grate", "rusty_grate",
        tint=(0.58, 0.50, 0.44), macro_scale=0.38, detail_scale=1.15, detail_blend=0.64,
        metallic=0.74, rough_lo=0.36, rough_hi=0.84, rough_bias=0.0,
        bump_strength=1.18, bump_distance=0.065, moss_amount=0.06, rain_streak=0.10,
        ao_distance=1.2, ao_strength=0.68, edge_wear=0.46, desat_raw=0.70, val_boost=1.28, is_metal=True,
    )
    mats["mp_mining_ochre"] = _make_mp_world_pbr(
        f"{prefix}_mining_ochre", "painted_steel",
        tint=(0.68, 0.42, 0.14), macro_scale=0.16, detail_scale=0.48, detail_blend=0.44,
        metallic=0.32, rough_lo=0.42, rough_hi=0.82, rough_bias=0.02,
        bump_strength=0.72, bump_distance=0.05, moss_amount=0.04, rain_streak=0.16,
        ao_distance=1.6, ao_strength=0.60, edge_wear=0.44, desat_raw=0.45, val_boost=1.48, is_metal=False,
    )
    mats["mp_corrugated_rust"] = _make_mp_world_pbr(
        f"{prefix}_corrugated_rust", "corrugated_rust",
        tint=(0.56, 0.44, 0.36), macro_scale=0.22, detail_scale=0.64, detail_blend=0.56,
        metallic=0.58, rough_lo=0.44, rough_hi=0.88, rough_bias=0.02,
        bump_strength=1.10, bump_distance=0.075, moss_amount=0.06, rain_streak=0.22,
        ao_distance=1.6, ao_strength=0.64, edge_wear=0.38, desat_raw=0.72, val_boost=1.20, is_metal=True,
    )
    mats["mp_safety_amber"] = _make_mp_world_pbr(
        f"{prefix}_safety_amber", "painted_steel",
        tint=(0.92, 0.62, 0.10), macro_scale=0.26, detail_scale=0.68, detail_blend=0.46,
        metallic=0.10, rough_lo=0.48, rough_hi=0.84, rough_bias=0.02,
        bump_strength=0.52, bump_distance=0.03, moss_amount=0.02, rain_streak=0.06,
        ao_distance=1.0, ao_strength=0.44, edge_wear=0.28, desat_raw=0.26, val_boost=1.68,
    )
    mats["mp_basalt_ore"] = _make_mp_world_pbr(
        f"{prefix}_basalt_ore", "cliff_rock",
        tint=(0.26, 0.24, 0.22), macro_scale=0.16, detail_scale=0.52, detail_blend=0.56,
        metallic=0.05, rough_lo=0.72, rough_hi=0.98, rough_bias=0.04,
        bump_strength=1.22, bump_distance=0.14, moss_amount=0.02, rain_streak=0.08,
        ao_distance=1.8, ao_strength=0.70, edge_wear=0.18, desat_raw=0.50, val_boost=0.98,
    )
    mats["mp_rubber_belt"] = _make_mp_world_pbr(
        f"{prefix}_rubber_belt", "asphalt_pad",
        tint=(0.14, 0.15, 0.16), macro_scale=0.24, detail_scale=0.72, detail_blend=0.58,
        metallic=0.0, rough_lo=0.66, rough_hi=0.94, rough_bias=0.02,
        bump_strength=0.90, bump_distance=0.05, moss_amount=0.0, rain_streak=0.04,
        ao_distance=1.2, ao_strength=0.58, edge_wear=0.10, desat_raw=0.24, val_boost=0.96,
    )
    mats["mp_seam_dark"] = _make_mp_world_pbr(
        f"{prefix}_seam_dark", "concrete_brutalist",
        tint=(0.08, 0.09, 0.09), macro_scale=0.16, detail_scale=0.50, detail_blend=0.50,
        metallic=0.0, rough_lo=0.78, rough_hi=0.98, rough_bias=0.08,
        bump_strength=0.80, bump_distance=0.06, moss_amount=0.06, rain_streak=0.0,
        ao_distance=1.4, ao_strength=0.72, edge_wear=0.0, desat_raw=0.22, val_boost=0.82,
    )
    mats["mp_emi_worklamp"] = pbr.get_emissive_material(f"{prefix}_emi_worklamp", (1.00, 0.72, 0.30), strength=14.0)
    mats["mp_emi_flood"] = pbr.get_emissive_material(f"{prefix}_emi_flood", (1.00, 0.92, 0.78), strength=16.0)
    mats["mp_emi_plasma_cyan"] = pbr.get_emissive_material(f"{prefix}_emi_plasma_cyan", (0.14, 0.88, 1.00), strength=18.0)
    mats["mp_emi_geothermal"] = pbr.get_emissive_material(f"{prefix}_emi_geothermal", (1.00, 0.44, 0.10), strength=12.0)
    mats["mp_emi_beacon"] = pbr.get_emissive_material(f"{prefix}_emi_beacon", (1.00, 0.24, 0.08), strength=14.0)
    mats["mp_signage_plate"] = mk._make_atlas_material(
        f"{prefix}_signage_plate", mk.SIGNAGE_ATLAS_PATH,
        emission_strength=1.8, roughness=0.34, base_mult=0.55,
    )

    for m in mats.values():
        m.use_fake_user = True
    return mats


# ---------------------------------------------------------------------------
# 3. Hard-Surface Open-Pit Mesh Builder (Blender 5.2.1-Safe)
# ---------------------------------------------------------------------------
class MinePitBuilder:
    """Builds a finished Mine Pit module with per-bucket bevels, weighted normals & box UVs."""

    def __init__(self, name: str, mats: dict[str, bpy.types.Material]) -> None:
        self.name = name
        self.mats = mats
        self.buckets: dict[str, bmesh.types.BMesh] = {}
        self._xform_stack: list[Matrix] = [Matrix.Identity(4)]

    @property
    def xform(self) -> Matrix:
        return self._xform_stack[-1]

    def push_xform(self, mat: Matrix) -> None:
        self._xform_stack.append(self._xform_stack[-1] @ mat)

    def pop_xform(self) -> None:
        if len(self._xform_stack) > 1:
            self._xform_stack.pop()

    def _t3_bm(self, bucket: str) -> bmesh.types.BMesh:
        return self.bm(_MP_T3_BUCKET_MAP.get(bucket, "fine"))

    @staticmethod
    def _rot_rad(rot: tuple[float, float, float]) -> Matrix:
        if rot == (0.0, 0.0, 0.0):
            return Matrix.Identity(4)
        return Euler(rot, "XYZ").to_matrix().to_4x4()

    # -- Tier3Adapter CAD Primitives (100% closed/watertight BMesh) --

    def box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: str = "mp_steel_forged",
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
        mat: str = "mp_steel_forged",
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
        mat: str = "mp_steel_forged",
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
        mat: str = "mp_steel_forged",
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
        mat: str = "mp_steel_forged",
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
        mat: str = "mp_steel_forged",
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
        mat: str = "mp_steel_forged",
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
        mat: str = "mp_steel_forged",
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
        mat: str = "mp_steel_forged",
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
        mat: str = "mp_rubber_belt",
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

    def bm(self, bucket: str) -> bmesh.types.BMesh:
        b = self.buckets.get(bucket)
        if b is None:
            b = bmesh.new()
            self.buckets[bucket] = b
        return b

    def _assign_mat(self, faces, slot: str) -> None:
        mi = MP_SLOT_IDX[slot]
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

    def add_beam(
        self,
        bucket: str,
        slot: str,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        w: float,
        h: float | None = None,
    ) -> None:
        """Oriented rectangular structural beam / diagonal strut between any two 3D points."""
        if h is None:
            h = w
        a = Vector(p0)
        b = Vector(p1)
        delta = b - a
        L = delta.length
        if L < 1e-4:
            return
        d = delta.normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.94 else Vector((0.0, 1.0, 0.0))
        e1 = d.cross(ref).normalized()
        e2 = e1.cross(d).normalized()
        bm = self.bm(bucket)
        mi = MP_SLOT_IDX[slot]
        hw, hh = w * 0.5, h * 0.5
        offs = [
            (-hw, -hh), (+hw, -hh), (+hw, +hh), (-hw, +hh),
        ]
        v0 = [bm.verts.new(a + e1 * ox + e2 * oy) for ox, oy in offs]
        v1 = [bm.verts.new(b + e1 * ox + e2 * oy) for ox, oy in offs]
        for fverts in [list(reversed(v0)), v1]:
            try:
                f = bm.faces.new(fverts)
                f.material_index = mi
            except ValueError:
                pass
        for i in range(4):
            j = (i + 1) % 4
            try:
                f = bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
                f.material_index = mi
            except ValueError:
                pass

    def add_frustum_box(
        self,
        bucket: str,
        slot: str,
        z0: float,
        z1: float,
        bot_bounds: tuple[float, float, float, float],
        top_bounds: tuple[float, float, float, float],
    ) -> None:
        bx0, by0, bx1, by1 = bot_bounds
        tx0, ty0, tx1, ty1 = top_bounds
        pts = [
            (bx0, by0, z0), (bx1, by0, z0), (bx1, by1, z0), (bx0, by1, z0),
            (tx0, ty0, z1), (tx1, ty0, z1), (tx1, ty1, z1), (tx0, ty1, z1),
        ]
        faces_idx = (
            (0, 3, 2, 1), (4, 5, 6, 7),
            (0, 1, 5, 4), (2, 3, 7, 6),
            (0, 4, 7, 3), (1, 2, 6, 5),
        )
        bm = self.bm(bucket)
        vs = [bm.verts.new(Vector(p)) for p in pts]
        mi = MP_SLOT_IDX[slot]
        for fi in faces_idx:
            try:
                f = bm.faces.new([vs[i] for i in fi])
                f.material_index = mi
            except ValueError:
                pass

    def add_tapered_poly(
        self,
        bucket: str,
        slot: str,
        bot_xy: list[tuple[float, float]],
        top_xy: list[tuple[float, float]],
        z0: float,
        z1: float,
    ) -> None:
        n = len(bot_xy)
        assert n == len(top_xy) and n >= 3
        bm = self.bm(bucket)
        mi = MP_SLOT_IDX[slot]
        vb = [bm.verts.new(Vector((x, y, z0))) for x, y in bot_xy]
        vt = [bm.verts.new(Vector((x, y, z1))) for x, y in top_xy]
        for fverts in [list(reversed(vb)), vt]:
            try:
                f = bm.faces.new(fverts)
                f.material_index = mi
            except ValueError:
                pass
        for i in range(n):
            j = (i + 1) % n
            try:
                f = bm.faces.new((vb[i], vb[j], vt[j], vt[i]))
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
        a, b = Vector(p0), Vector(p1)
        axis = b - a
        if axis.length < 1e-5:
            return
        d = axis.normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        e1 = d.cross(ref).normalized()
        e2 = d.cross(e1).normalized()
        bm = self.bm(bucket)
        mi = MP_SLOT_IDX[slot]
        r_bot, r_top = [], []
        for i in range(segs):
            th = math.tau * i / segs
            rad_v = e1 * math.cos(th) + e2 * math.sin(th)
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

    def add_grate_deck(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        z_top: float,
        *,
        bar_along: str = "x",
        bar_pitch: float = 0.28,
        thickness: float = 0.14,
    ) -> None:
        """Heavy industrial bolted steel grating deck panel with side steel frame & real 3D ribs."""
        ft = 0.08
        self.add_box_bounds("steel", "mp_steel_forged", x0, y0, z_top - thickness, x1, y0 + ft, z_top)
        self.add_box_bounds("steel", "mp_steel_forged", x0, y1 - ft, z_top - thickness, x1, y1, z_top)
        self.add_box_bounds("steel", "mp_steel_forged", x0, y0, z_top - thickness, x0 + ft, y1, z_top)
        self.add_box_bounds("steel", "mp_steel_forged", x1 - ft, y0, z_top - thickness, x1, y1, z_top)
        # Main industrial rusty-grate surface plate
        self.add_box_bounds("raw", "mp_rusty_grate", x0 + ft, y0 + ft, z_top - 0.07, x1 - ft, y1 - ft, z_top - 0.015)
        # Physical 3D steel grating ribs catching grazing sunlight
        if bar_along == "x":
            span = max(0.3, y1 - y0 - 2 * ft)
            n = max(2, min(14, int(span / bar_pitch)))
            for k in range(1, n):
                yy = y0 + ft + span * k / n
                self.add_box_bounds("fine", "mp_rusty_grate", x0 + ft, yy - 0.025, z_top - 0.09, x1 - ft, yy + 0.025, z_top)
        else:
            span = max(0.3, x1 - x0 - 2 * ft)
            n = max(2, min(14, int(span / bar_pitch)))
            for k in range(1, n):
                xx = x0 + ft + span * k / n
                self.add_box_bounds("fine", "mp_rusty_grate", xx - 0.025, y0 + ft, z_top - 0.09, xx + 0.025, y1 - ft, z_top)

    def add_railing_run(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        *,
        height: float = 1.15,
        post_spacing: float = 2.0,
        safety_kick: bool = True,
    ) -> None:
        """Double brushed-steel industrial handrail with stanchions & safety-amber kickplate."""
        a, b = Vector(p0), Vector(p1)
        length = (b - a).length
        if length < 0.25:
            return
        n_spans = max(1, int(round(length / post_spacing)))
        for k in range(n_spans + 1):
            base = a.lerp(b, k / n_spans)
            self.add_box("fine", "mp_steel_forged", (base.x, base.y, base.z + 0.03), (0.16, 0.16, 0.06))
            self.add_cylinder("steel", "mp_steel_forged", tuple(base), (base.x, base.y, base.z + height), 0.042, 0.038, segs=8)
        self.add_cylinder("steel", "mp_steel_satin", (a.x, a.y, a.z + height), (b.x, b.y, b.z + height), 0.046, 0.046, segs=8)
        self.add_cylinder("fine", "mp_steel_satin", (a.x, a.y, a.z + height * 0.56), (b.x, b.y, b.z + height * 0.56), 0.028, 0.028, segs=8)
        if safety_kick:
            self.add_beam("fine", "mp_safety_amber", (a.x, a.y, a.z + 0.10), (b.x, b.y, b.z + 0.10), 0.045, 0.16)

    def add_caged_worklamp(self, x: float, y: float, z: float, *, bracket_dir: tuple[float, float] = (0.0, -1.0)) -> None:
        """Warm industrial caged work-lamp on wall/post bracket (casts crisp warm hero accents!)."""
        bx, by = bracket_dir
        self.add_beam("steel", "mp_steel_forged", (x, y, z + 0.35), (x + bx * 0.45, y + by * 0.45, z + 0.35), 0.08, 0.08)
        # Protective steel reflector hood
        self.add_cylinder("steel", "mp_mining_ochre", (x, y, z + 0.22), (x, y, z + 0.36), 0.28, 0.14, segs=10)
        # Glowing tungsten bulb core
        self.add_cylinder("raw", "mp_emi_worklamp", (x, y, z - 0.10), (x, y, z + 0.22), 0.14, 0.13, segs=10)
        # Protective wire cage bars
        for k in range(4):
            ang = k * math.pi * 0.5 + math.pi * 0.25
            rx, ry = 0.18 * math.cos(ang), 0.18 * math.sin(ang)
            self.add_cylinder("fine", "mp_steel_forged", (x + rx, y + ry, z - 0.16), (x + rx, y + ry, z + 0.22), 0.018, 0.018, segs=6)
        self.add_cylinder("fine", "mp_steel_forged", (x, y, z - 0.18), (x, y, z - 0.13), 0.19, 0.19, segs=10)

    def add_floodlight_head(self, x: float, y: float, z: float, yaw_deg: float, pitch_deg: float = -35.0) -> None:
        """Heavy industrial quarry floodlight housing angled down into the pit."""
        self.add_box("steel", "mp_steel_forged", (x, y, z), (0.95, 0.46, 0.56), rot_deg=(pitch_deg, 0.0, yaw_deg))
        rad_y = math.radians(yaw_deg)
        rad_p = math.radians(pitch_deg)
        fwd = Vector((-math.sin(rad_y) * math.cos(rad_p), math.cos(rad_y) * math.cos(rad_p), math.sin(rad_p)))
        lc = Vector((x, y, z)) + fwd * 0.24
        self.add_box("raw", "mp_emi_flood", tuple(lc), (0.82, 0.08, 0.42), rot_deg=(pitch_deg, 0.0, yaw_deg))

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
        sign_mi = MP_SLOT_IDX["mp_signage_plate"]
        for f in bm.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            if f.material_index == sign_mi:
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
                    l[uv_layer].uv = (0.04 + 0.42 * ((cu - u0) / du), 0.54 + 0.42 * ((cv - v0) / dv))
            else:
                for l in f.loops:
                    c = l.vert.co
                    if az >= ax and az >= ay:
                        l[uv_layer].uv = (c.x * 0.35, c.y * 0.35)
                    elif ax >= ay:
                        l[uv_layer].uv = (c.y * 0.35, c.z * 0.35)
                    else:
                        l[uv_layer].uv = (c.x * 0.35, c.z * 0.35)
        bm.to_mesh(mesh)
        bm.free()

    def finish(self) -> bpy.types.Mesh:
        bucket_objs: list[bpy.types.Object] = []
        for bname, bm in sorted(self.buckets.items()):
            if len(bm.verts) == 0:
                bm.free()
                continue
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            mesh = bpy.data.meshes.new(f"{self.name}_{bname}")
            bm.to_mesh(mesh)
            bm.free()
            for slot in MP_SLOTS:
                mesh.materials.append(self.mats[slot])
            obj = bpy.data.objects.new(mesh.name, mesh)
            bpy.context.scene.collection.objects.link(obj)

            width, segs, angle = MP_BUCKETS[bname]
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
            raise RuntimeError(f"MinePitBuilder '{self.name}' emitted zero geometry!")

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
# 4. Six High-Detail Open-Pit Engineering Modules
# ---------------------------------------------------------------------------

def _oct_ring(r: float) -> list[tuple[float, float]]:
    return [
        (r * math.cos(math.tau * k / 8.0 + math.pi / 8.0), r * math.sin(math.tau * k / 8.0 + math.pi / 8.0))
        for k in range(8)
    ]


def build_mp_pit_retaining_bench_32m(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """32m wide (X: -16..+16) x 16m visible drop (Z: 0..-16) + -4m toe embed rock-bolted pit wall."""
    b = MinePitBuilder("mp_pit_retaining_bench_32m", mats)

    # 1. Massive battered concrete retaining slab (Y = -5.5 back embed -> Y = 0.0 top / +3.0 toe at Z = -16m)
    b.add_frustum_box(
        "heavy", "mp_concrete_wall",
        z0=-16.0, z1=-0.45,
        bot_bounds=(-16.0, -5.5, 16.0, 3.0),
        top_bounds=(-16.0, -5.5, 16.0, 0.0),
    )
    # Deep -4.0m toe embed footing (Z = -20..-16m) preventing ANY terrain gap on stepped quarry benches!
    b.add_box_bounds("heavy", "mp_concrete_wall", -16.0, -5.5, -20.0, 16.0, 3.35, -16.0)

    # Recessed architectural pour-lift expansion grooves across the 32m battered face
    for kz in (-3.2, -6.4, -9.6, -12.8):
        t = abs(kz) / 16.0
        yf = 3.0 * t
        b.add_box_bounds("raw", "mp_seam_dark", -16.0, yf - 0.14, kz - 0.10, 16.0, yf + 0.04, kz + 0.10)

    # 2. Four monumental tapered concrete buttress ribs (X = -12, -4, +4, +12m) with forged-steel cap shoes!
    for bx in (-12.0, -4.0, 4.0, 12.0):
        b.add_frustum_box(
            "heavy", "mp_concrete_wall",
            z0=-16.2, z1=-0.35,
            bot_bounds=(bx - 1.05, 1.4, bx + 1.05, 3.70),
            top_bounds=(bx - 0.80, -0.35, bx + 0.80, 0.85),
        )
        # Toe footing extension on buttress
        b.add_box_bounds("heavy", "mp_concrete_wall", bx - 1.15, 2.2, -20.0, bx + 1.15, 3.85, -16.0)
        # Forged-steel buttress armor nose & tie-collar brackets
        for cz in (-1.2, -6.2, -11.4):
            t = abs(cz) / 16.0
            yn = 0.85 + (3.70 - 0.85) * t
            b.add_box_bounds("steel", "mp_steel_forged", bx - 0.92, yn - 0.38, cz - 0.36, bx + 0.92, yn + 0.10, cz + 0.36)
        # Track M1 Overhaul: Diagonal bolted tie-back steel shear gussets & vertical dewatering riser pipes flanking buttresses!
        b.add_beam("steel", "mp_steel_forged", (bx + 1.05, 0.45, -1.6), (bx + 1.05, 3.15, -14.8), 0.22, 0.24)
        if bx in (-12.0, 4.0):
            b.add_cylinder("steel", "mp_mining_ochre", (bx - 1.32, 0.48, -0.5), (bx - 1.32, 3.15, -15.6), 0.18, 0.18, segs=10)
            b.add_cylinder("fine", "mp_steel_satin", (bx - 1.72, 0.46, -0.5), (bx - 1.72, 3.12, -15.6), 0.13, 0.13, segs=8)
            for cz_c in (-3.6, -8.4, -13.2):
                tc = abs(cz_c) / 16.0
                yc = 0.48 + (3.15 - 0.48) * tc
                b.add_box_bounds("fine", "mp_steel_forged", bx - 1.92, yc - 0.28, cz_c - 0.18, bx - 1.06, yc + 0.24, cz_c + 0.18)
        # Armored electrical/pneumatic junction box recessed beside upper wale girder
        if bx in (-4.0, 12.0):
            b.add_box_bounds("steel", "mp_steel_forged", bx - 2.6, 0.32, -3.1, bx - 1.4, 0.95, -1.5)
            b.add_box_bounds("raw", "mp_emi_worklamp", bx - 2.3, 0.92, -1.9, bx - 1.7, 0.99, -1.72)

    # 3. Three horizontal forged-steel rock-anchor tie-back girder tiers + octagonal rock-anchor plates & bolts!
    for tz in (-3.6, -8.4, -13.2):
        t = abs(tz) / 16.0
        yf = 3.0 * t
        # Continuous horizontal H-girder wale beam bolted across the concrete face
        b.add_box_bounds("steel", "mp_steel_forged", -16.0, yf - 0.15, tz - 0.34, 16.0, yf + 0.28, tz + 0.34)
        b.add_box_bounds("steel", "mp_mining_ochre", -16.0, yf + 0.20, tz - 0.16, 16.0, yf + 0.34, tz + 0.16)
        # Rock-anchor bearing plates & giant hex rock-bolts in every bay between buttresses
        for ax in (-14.0, -10.0, -8.0, -6.0, -2.0, 0.0, 2.0, 6.0, 8.0, 10.0, 14.0):
            if abs(ax % 8.0 - 4.0) < 0.2:
                continue  # skip buttress centerlines
            b.add_box("fine", "mp_steel_forged", (ax, yf + 0.26, tz), (0.86, 0.22, 0.86), rot_deg=(0.0, 45.0, 0.0))
            b.add_cylinder("fine", "mp_steel_satin", (ax, yf + 0.22, tz), (ax, yf + 0.56, tz), 0.14, 0.12, segs=6)

    # 4. Weeping drainage pipe manifold rows discharging seepage out of the rock face!
    for dz in (-5.6, -11.0):
        t = abs(dz) / 16.0
        yf = 3.0 * t
        for px in (-14.8, -8.0, 0.0, 8.0, 14.8):
            b.add_cylinder("fine", "mp_steel_satin", (px, yf - 0.3, dz + 0.08), (px, yf + 0.58, dz - 0.06), 0.14, 0.12, segs=8)
            b.add_cylinder("fine", "mp_steel_forged", (px, yf - 0.05, dz + 0.05), (px, yf + 0.18, dz + 0.02), 0.24, 0.24, segs=8)
            # Dark damp seepage streak plate recessed slightly on wall face below weep spout
            b.add_box_bounds("raw", "mp_seam_dark", px - 0.22, yf + 0.01, dz - 1.65, px + 0.22, yf + 0.05, dz - 0.10)

    # 5. Top Walkable Bench Coping Slab (Z = 0.0), Safety-Amber Ledge Strip, Curbs & Downward Pit Lights!
    for i in range(4):
        xa = -16.0 + i * 8.0 + 0.05
        xb = xa + 7.90
        b.add_box_bounds("slab", "mp_concrete_deck", xa, -5.5, -0.45, xb, 0.22, 0.0)
        # High-visibility weathered yellow-amber safety ledge stripe along pit lip!
        b.add_box_bounds("fine", "mp_safety_amber", xa, -0.58, -0.02, xb, 0.08, 0.04)
    # Recessed amber LED lip guide bar + industrial wheel-stop concrete curb blocks (with open center pass!)
    for cx in (-13.5, -8.0, 8.0, 13.5):
        b.add_box_bounds("slab", "mp_concrete_deck", cx - 1.9, -0.85, 0.0, cx + 1.9, -0.10, 0.42)
        b.add_box_bounds("fine", "mp_safety_amber", cx - 1.75, -0.12, 0.24, cx + 1.75, -0.04, 0.38)
    for lx in (-12.0, -4.0, 4.0, 12.0):
        b.add_box_bounds("raw", "mp_emi_worklamp", lx - 0.55, 0.12, -0.30, lx + 0.55, 0.28, -0.16)
    # Twin cantilevered wall floodlight booms casting light down into the pit!
    for fx in (-12.0, 12.0):
        b.add_beam("steel", "mp_steel_forged", (fx, -0.25, -0.25), (fx, 1.35, -0.65), 0.16, 0.16)
        b.add_floodlight_head(fx, 1.48, -0.78, yaw_deg=0.0, pitch_deg=-52.0)

    # Caution stencil signage plate mounted centrally on upper wall face
    b.add_box_bounds("raw", "mp_signage_plate", -2.2, 0.22, -2.55, 2.2, 0.34, -1.15)

    # Wave 6F Tier-3 Open-Pit Retaining Bench Rock-Anchor Plates, Dewatering Valves, Coping Drain & Beacons
    a = t3.Tier3Adapter(b, palette=_MP_T3_PALETTE)
    for bx in (-12.0, -4.0, 4.0, 12.0):
        t3.add_recessed_hex_bolt_plate(
            a, center=(bx, 1.85, -6.2), width=1.45, height=1.10, thick=0.08,
            cols=3, rows=2, bolt_r=0.036, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_gusset_bracket_rib(
            a, center=(bx, 0.45, -1.1), length=0.95, height=0.80, thick=0.09, flange_w=0.22,
            lightening_holes=2, rot=(0.0, 0.0, math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
    for px in (-13.3, 2.7):
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(px, 1.15, -3.6), pipe_r=0.18, bend_r=0.40, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, 0.0), pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(px, 1.45, -4.6), radius=0.24, spokes=5, stem_h=0.22,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent", body_mat="gunmetal", stem_mat="chrome",
        )
    for sx in (-1.0, 1.0):
        t3.add_corrugated_ribbed_sheet_panel(
            a, center=(sx * 8.0, 1.55, -7.8), width=4.2, height=2.2, depth=0.10, ribs=10,
            rot=(0.0, 0.0, 0.0), sheet_mat="copper", frame_mat="gunmetal", rivet_mat="chrome",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(sx * 14.8, -0.45, 0.44), radius=0.14, height=0.26,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    t3.add_grated_trench_frame(
        a, center=(0.0, -2.6, 0.01), length=18.0, width=0.52, depth=0.07, bar_pitch=0.16,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-6.2, 0.85, -2.3), width=0.68, height=0.52, depth=0.10, cols=4, rows=2,
        rot=(0.0, 0.0, 0.0), panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome",
        guard_mat="accent", led_mat="emi_amber",
    )
    return b.finish()


def build_mp_pit_corner_buttress_16m(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """16m x 16m octagonal rock-bolted corner buttress pier (Z: 0..-16m + -4m embed) w/ floodlight rig."""
    b = MinePitBuilder("mp_pit_corner_buttress_16m", mats)

    # 1. Massive octagonal battered concrete corner bastion (R=7.8m top -> R=9.8m toe at -16m)
    b.add_tapered_poly("heavy", "mp_concrete_wall", _oct_ring(9.8), _oct_ring(7.8), -16.0, -0.45)
    # Deep -4m toe embed
    b.add_tapered_poly("heavy", "mp_concrete_wall", _oct_ring(10.2), _oct_ring(9.9), -20.0, -16.0)

    # 2. Stepped horizontal forged-steel structural tie-back collar rings & rock-anchor bosses
    for kz in (-3.6, -8.4, -13.2):
        t = abs(kz) / 16.0
        rk = 7.8 + 2.0 * t
        b.add_tapered_poly("steel", "mp_steel_forged", _oct_ring(rk + 0.36), _oct_ring(rk + 0.32), kz - 0.45, kz + 0.45)
        b.add_tapered_poly("steel", "mp_mining_ochre", _oct_ring(rk + 0.44), _oct_ring(rk + 0.44), kz - 0.16, kz + 0.16)
        for k in range(8):
            ang = math.tau * k / 8.0
            ax, ay = (rk + 0.25) * math.cos(ang), (rk + 0.25) * math.sin(ang)
            b.add_cylinder("fine", "mp_steel_satin", (ax * 0.94, ay * 0.94, kz), (ax * 1.05, ay * 1.05, kz), 0.20, 0.16, segs=6)

    # 4 heavy diagonal concrete-and-steel corner fin buttresses gripping all 4 orthogonal wall junctions
    for k in range(4):
        ang = k * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        b.add_beam("heavy", "mp_concrete_wall", (ca * 9.8, sa * 9.8, -16.0), (ca * 7.6, sa * 7.6, -0.4), 2.1, 2.2)
        b.add_beam("steel", "mp_steel_forged", (ca * 10.3, sa * 10.3, -15.5), (ca * 8.1, sa * 8.1, -0.5), 0.55, 0.55)
        # Track M1 Overhaul: Diagonal steel X-brace tie frames & twin slurry/drainage risers on flat octagonal faces!
        ang_f = k * math.pi * 0.5
        cf, sf = math.cos(ang_f), math.sin(ang_f)
        tx, ty = -sf, cf
        for za, zb in ((-3.6, -8.4), (-8.4, -13.2)):
            ra = 7.8 + 2.0 * (abs(za) / 16.0) + 0.22
            rb = 7.8 + 2.0 * (abs(zb) / 16.0) + 0.22
            b.add_beam("fine", "mp_steel_forged", (cf * ra - tx * 2.2, sf * ra - ty * 2.2, za), (cf * rb + tx * 2.2, sf * rb + ty * 2.2, zb), 0.18, 0.18)
            b.add_beam("fine", "mp_steel_forged", (cf * ra + tx * 2.2, sf * ra + ty * 2.2, za), (cf * rb - tx * 2.2, sf * rb - ty * 2.2, zb), 0.18, 0.18)
        # Vertical pressurized drainage pipe riser + flange collars climbing each cardinal face
        b.add_cylinder("steel", "mp_mining_ochre", (cf * 9.95 + tx * 1.6, sf * 9.95 + ty * 1.6, -15.6),
                       (cf * 8.05 + tx * 1.6, sf * 8.05 + ty * 1.6, -0.5), 0.22, 0.22, segs=10)
        b.add_cylinder("fine", "mp_steel_satin", (cf * 9.90 + tx * 2.1, sf * 9.90 + ty * 2.1, -15.6),
                       (cf * 8.00 + tx * 2.1, sf * 8.00 + ty * 2.1, -0.5), 0.14, 0.14, segs=8)
        # Recessed armored inspection hatch near upper tier
        b.add_box("steel", "mp_steel_forged", (cf * 8.42, sf * 8.42, -5.8), (0.35, 2.2, 2.8), rot_deg=(0.0, 0.0, math.degrees(ang_f)))
        b.add_box("raw", "mp_seam_dark", (cf * 8.56, sf * 8.56, -5.8), (0.14, 1.7, 2.2), rot_deg=(0.0, 0.0, math.degrees(ang_f)))

    # 3. Top Octagonal Observation & Rigging Deck (Z = 0.0) w/ safety-amber trim & perimeter handrail
    b.add_tapered_poly("slab", "mp_concrete_deck", _oct_ring(7.95), _oct_ring(7.85), -0.45, 0.0)
    b.add_tapered_poly("fine", "mp_safety_amber", _oct_ring(7.98), _oct_ring(7.98), -0.14, 0.03)
    b.add_tapered_poly("slab", "mp_concrete_deck", _oct_ring(7.35), _oct_ring(7.35), -0.02, 0.05)

    # Bolted octagonal safety parapet railing around outer facets
    pts_top = _oct_ring(7.35)
    for k in range(8):
        p0 = pts_top[k]
        p1 = pts_top[(k + 1) % 8]
        b.add_railing_run((p0[0], p0[1], 0.05), (p1[0], p1[1], 0.05), height=1.15, post_spacing=2.6)

    # 4. Towering 7.8m Heavy Industrial Steel Floodlight & Tie-Back Crane Mast!
    b.add_box_bounds("slab", "mp_concrete_deck", -2.2, -2.2, 0.0, 2.2, 2.2, 0.85)
    for sx in (-1.35, 1.35):
        for sy in (-1.35, 1.35):
            b.add_beam("steel", "mp_steel_forged", (sx, sy, 0.8), (sx * 0.62, sy * 0.62, 6.8), 0.24, 0.24)
    # Cross-bracing on floodlight tower
    for hz in (2.2, 4.2, 6.2):
        s = 1.35 - 0.52 * ((hz - 0.8) / 6.0)
        for sx in (-s, s):
            b.add_beam("fine", "mp_steel_forged", (sx, -s, hz), (sx, s, hz), 0.12, 0.12)
        for sy in (-s, s):
            b.add_beam("fine", "mp_steel_forged", (-s, sy, hz), (s, sy, hz), 0.12, 0.12)
    # Upper floodlight ring frame & 4 heavy industrial quarry floodlights aiming radially into pit!
    b.add_box_bounds("steel", "mp_mining_ochre", -1.45, -1.45, 6.65, 1.45, 1.45, 7.25)
    for ang_d in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(ang_d)
        fx, fy = -1.65 * math.sin(rad), 1.65 * math.cos(rad)
        b.add_floodlight_head(fx, fy, 6.95, yaw_deg=ang_d, pitch_deg=-38.0)
    # Red-orange aerial warning beacon on mast crown
    b.add_cylinder("steel", "mp_steel_forged", (0.0, 0.0, 7.25), (0.0, 0.0, 8.15), 0.16, 0.12, segs=8)
    b.add_cylinder("raw", "mp_emi_beacon", (0.0, 0.0, 8.15), (0.0, 0.0, 8.55), 0.20, 0.18, segs=10)

    # Wave 6F Tier-3 Corner Buttress Rock-Anchor Plates, Slurry Valves, Mast Flange & Warning Beacons
    a = t3.Tier3Adapter(b, palette=_MP_T3_PALETTE)
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.88), outer_r=1.55, inner_r=0.95, height=0.22,
        bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    for k in range(4):
        ang_f = k * math.pi * 0.5
        cf, sf = math.cos(ang_f), math.sin(ang_f)
        tx, ty = -sf, cf
        t3.add_recessed_hex_bolt_plate(
            a, center=(cf * 8.45, sf * 8.45, -2.2), width=1.45, height=1.10, thick=0.08,
            cols=3, rows=2, bolt_r=0.036, rot=(0.0, math.pi * 0.5, ang_f),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(cf * 8.6 + tx * 1.6, sf * 8.6 + ty * 1.6, -4.2),
            pipe_r=0.20, bend_r=0.44, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, ang_f), pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(cf * 8.9 + tx * 1.6, sf * 8.9 + ty * 1.6, -5.2),
            radius=0.24, spokes=5, stem_h=0.22, rot=(0.0, math.pi * 0.5, ang_f),
            wheel_mat="accent", body_mat="gunmetal", stem_mat="chrome",
        )
        t3.add_fresnel_strobe_beacon(
            a, center=(cf * 6.8, sf * 6.8, 1.24), radius=0.15, height=0.28,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    t3.add_corrugated_ribbed_sheet_panel(
        a, center=(0.0, 8.9, -10.8), width=3.8, height=2.2, depth=0.10, ribs=9,
        rot=(0.0, 0.0, 0.0), sheet_mat="copper", frame_mat="gunmetal", rivet_mat="chrome",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.0, 2.25, 1.45), width=0.68, height=0.52, depth=0.10, cols=4, rows=2,
        rot=(0.0, 0.0, 0.0), panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome",
        guard_mat="accent", led_mat="emi_amber",
    )
    return b.finish()


def build_mp_scaffolding_switchback_descent_16m(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """100% WALKABLE 16m-drop grated-steel switchback stair & scaffolding tower (Z = 0 -> -16m).

    Anchors at the pit retaining wall line (Y = 0, Z = 0); stair envelope sits cleanly in
    Y in [+3.8, +9.4] (100% clear of battered wall + buttresses!) with top entry bridge
    reaching back to Y = -2.2m and steel tie-back struts bolting into the rock wall every 4m!
    """
    b = MinePitBuilder("mp_scaffolding_switchback_descent_16m", mats)

    # 1. Six Massive Vertical Steel H-Columns (X = -7.0, -3.6, +3.6, +7.0; Y = +3.85 & +9.35)
    col_xs = (-6.95, -3.60, 3.60, 6.95)
    col_ys = (3.85, 9.35)
    for cx in col_xs:
        for cy in col_ys:
            # Main H-beam column plunging down to -18.5m into lower terrace concrete footpad!
            b.add_box_bounds("steel", "mp_steel_forged", cx - 0.18, cy - 0.18, -18.2, cx + 0.18, cy + 0.18, 1.65)
            # Flanged column base footpad at Z = -16.0..-18.6m
            b.add_box_bounds("slab", "mp_concrete_deck", cx - 0.52, cy - 0.52, -18.6, cx + 0.52, cy + 0.52, -16.12)

    # Horizontal ledger girders + Structural Diagonal X-Bracing on outer (+Y = 9.35) & end bays!
    tier_zs = (0.0, -4.0, -8.0, -12.0, -16.0)
    for tz in tier_zs:
        # Longitudinal girders along front & back
        for cy in col_ys:
            b.add_box_bounds("steel", "mp_steel_forged", -7.0, cy - 0.14, tz - 0.34, 7.0, cy + 0.14, tz - 0.04)
        # Transverse tie beams at every column line
        for cx in col_xs:
            b.add_box_bounds("steel", "mp_steel_forged", cx - 0.14, 3.85, tz - 0.34, cx + 0.14, 9.35, tz - 0.04)
        # Heavy Rock-Wall Tie-Back Cantilever Struts bolting back into the battered retaining bench (Y = -2.2m)!
        for cx in (-6.95, -3.60, 3.60, 6.95):
            b.add_box_bounds("steel", "mp_steel_forged", cx - 0.15, -2.4, tz - 0.36, cx + 0.15, 3.85, tz - 0.06)
            # Diagonal underside knee-brace to rock wall
            if tz > -16.0:
                b.add_beam("steel", "mp_mining_ochre", (cx, -1.8, tz - 2.6), (cx, 3.85, tz - 0.25), 0.18, 0.18)
            # Rock-anchor steel bearing plate on wall back
            b.add_box_bounds("fine", "mp_steel_forged", cx - 0.42, -2.55, tz - 0.65, cx + 0.42, -2.25, tz + 0.22)

    # Crisp Diagonal X-Bracing along outer pit face (Y = +9.35) and center inner dividers
    for ti in range(4):
        za, zb = tier_zs[ti], tier_zs[ti + 1]
        # Outer central bay X-brace (between X = -3.6 and +3.6 on Y = +9.35)
        b.add_beam("fine", "mp_steel_forged", (-3.5, 9.35, za - 0.2), (3.5, 9.35, zb - 0.1), 0.11, 0.11)
        b.add_beam("fine", "mp_steel_forged", (3.5, 9.35, za - 0.2), (-3.5, 9.35, zb - 0.1), 0.11, 0.11)
        # Side end-bay X-braces on East (+7.0) and West (-7.0, skip portal levels 0, -8, -16 on West!)
        b.add_beam("fine", "mp_steel_forged", (6.95, 3.9, za - 0.2), (6.95, 9.3, zb - 0.1), 0.10, 0.10)
        b.add_beam("fine", "mp_steel_forged", (6.95, 9.3, za - 0.2), (6.95, 3.9, zb - 0.1), 0.10, 0.10)
        # Back-face bracing (Y = +3.85)
        b.add_beam("fine", "mp_steel_forged", (-3.5, 3.85, za - 0.2), (3.5, 3.85, zb - 0.1), 0.10, 0.10)
        b.add_beam("fine", "mp_steel_forged", (3.5, 3.85, za - 0.2), (-3.5, 3.85, zb - 0.1), 0.10, 0.10)

    # 2. Top Entry Bridge & Platform (Z = 0.0, X in [-7.0, -3.6], bridging Y = -2.2 .. +9.4!)
    b.add_grate_deck(-7.0, -2.2, -3.6, 9.4, 0.0, bar_along="y", bar_pitch=0.30)
    # Entry bridge handrails (open at Y = -2.2 back rim entry, open at X = -7.0 Y=[3.8..6.6] catwalk portal!)
    b.add_railing_run((-3.6, -2.2, 0.0), (-3.6, 6.6, 0.0))
    b.add_railing_run((-7.0, -2.2, 0.0), (-7.0, 3.8, 0.0))
    b.add_railing_run((-7.0, 6.6, 0.0), (-7.0, 9.4, 0.0))
    b.add_railing_run((-7.0, 9.4, 0.0), (-3.6, 9.4, 0.0))
    # Overhead steel entry gantry portal header + signage plate at rim entry!
    b.add_box_bounds("steel", "mp_mining_ochre", -7.05, -1.9, 2.85, -3.55, -1.55, 3.35)
    b.add_box_bounds("steel", "mp_steel_forged", -7.05, -1.85, 0.0, -6.80, -1.60, 3.35)
    b.add_box_bounds("steel", "mp_steel_forged", -3.80, -1.85, 0.0, -3.55, -1.60, 3.35)
    b.add_box_bounds("raw", "mp_signage_plate", -6.5, -1.98, 2.90, -4.1, -1.90, 3.30)

    # 3. Switchback Landings at Z = -4.0 (East), Z = -8.0 (West + Equipment Alcove!), Z = -12.0 (East), Z = -16.0 (West Exit!)
    # Landing 1 (East, Z = -4.0)
    b.add_grate_deck(3.6, 3.85, 7.0, 9.35, -4.0, bar_along="x", bar_pitch=0.30)
    b.add_railing_run((3.6, 9.35, -4.0), (7.0, 9.35, -4.0))
    b.add_railing_run((7.0, 3.85, -4.0), (7.0, 9.35, -4.0))
    b.add_railing_run((3.6, 3.85, -4.0), (7.0, 3.85, -4.0))

    # Mid-Landing 2 (West, Z = -8.0) + Industrial Equipment Alcove (switchgear + tool box + open X=-7.0 catwalk portal!)
    b.add_grate_deck(-7.0, 3.85, -3.6, 9.35, -8.0, bar_along="x", bar_pitch=0.30)
    b.add_railing_run((-7.0, 9.35, -8.0), (-3.6, 9.35, -8.0))
    b.add_railing_run((-7.0, 6.65, -8.0), (-7.0, 9.35, -8.0))
    b.add_railing_run((-7.0, 3.85, -8.0), (-3.6, 3.85, -8.0))
    # Equipment alcove cabinet & emergency comms console tucked cleanly at (-6.3, 8.5, -8.0)
    b.add_box_bounds("steel", "mp_mining_ochre", -6.65, 7.85, -8.0, -5.05, 8.95, -5.85)
    b.add_box_bounds("fine", "mp_steel_forged", -6.55, 7.75, -7.85, -5.15, 7.88, -6.05)
    b.add_box_bounds("raw", "mp_emi_plasma_cyan", -6.30, 7.72, -6.70, -5.40, 7.78, -6.28)
    b.add_box_bounds("raw", "mp_signage_plate", -6.6, 7.72, -5.80, -5.1, 7.78, -5.35)

    # Landing 3 (East, Z = -12.0)
    b.add_grate_deck(3.6, 3.85, 7.0, 9.35, -12.0, bar_along="x", bar_pitch=0.30)
    b.add_railing_run((3.6, 9.35, -12.0), (7.0, 9.35, -12.0))
    b.add_railing_run((7.0, 3.85, -12.0), (7.0, 9.35, -12.0))
    b.add_railing_run((3.6, 3.85, -12.0), (7.0, 3.85, -12.0))

    # Bottom Exit Platform (West, Z = -16.0) — extends outward to Y = +10.8m (open front +Y exit onto Terrace Bench & open X=-7.0 portal!)
    b.add_grate_deck(-7.0, 3.85, -3.6, 10.85, -16.0, bar_along="x", bar_pitch=0.30)
    b.add_railing_run((-3.6, 6.6, -16.0), (-3.6, 10.85, -16.0))
    b.add_railing_run((-7.0, 6.65, -16.0), (-7.0, 10.85, -16.0))
    b.add_railing_run((-7.0, 3.85, -16.0), (-3.6, 3.85, -16.0))
    # Safety-amber exit threshold strip at Y = +10.85
    b.add_box_bounds("fine", "mp_safety_amber", -6.95, 10.55, -16.05, -3.65, 10.88, -15.96)

    # 4. FOUR WALKABLE GRATED-STEEL SWITCHBACK STAIR FLIGHTS (16 steps each, 0.25m rise x 0.45m run!)
    flights = [
        # (z_top, z_bot, x_start, x_end, y0, y1)
        (0.0,   -4.0, -3.6,  3.6, 6.75, 9.25),   # Flight 1: Outer lane heading +X
        (-4.0,  -8.0,  3.6, -3.6, 4.00, 6.50),   # Flight 2: Inner lane heading -X
        (-8.0, -12.0, -3.6,  3.6, 6.75, 9.25),   # Flight 3: Outer lane heading +X
        (-12.0, -16.0, 3.6, -3.6, 4.00, 6.50),   # Flight 4: Inner lane heading -X
    ]
    n_steps = 16
    for zt, zb, xs, xe, y0, y1 in flights:
        # Twin heavy I-beam inclined stair stringers along both edges
        b.add_beam("steel", "mp_steel_forged", (xs, y0 + 0.06, zt - 0.16), (xe, y0 + 0.06, zb - 0.16), 0.12, 0.34)
        b.add_beam("steel", "mp_steel_forged", (xs, y1 - 0.06, zt - 0.16), (xe, y1 - 0.06, zb - 0.16), 0.12, 0.34)
        # Double brushed-steel handrails climbing alongside BOTH sides of every stair flight!
        b.add_railing_run((xs, y0 + 0.08, zt), (xe, y0 + 0.08, zb), height=1.12, post_spacing=2.4)
        b.add_railing_run((xs, y1 - 0.08, zt), (xe, y1 - 0.08, zb), height=1.12, post_spacing=2.4)
        # 16 Individual bolted grated-steel stair treads w/ safety-amber front nosing strips!
        dx = (xe - xs) / n_steps
        dz = (zb - zt) / n_steps
        for si in range(n_steps):
            xa = xs + si * dx
            xb = xs + (si + 1) * dx
            xlo, xhi = min(xa, xb), max(xa, xb)
            step_z = zt + (si + 0.5) * dz
            b.add_box_bounds("raw", "mp_rusty_grate", xlo + 0.02, y0 + 0.12, step_z - 0.065, xhi - 0.02, y1 - 0.12, step_z)
            # Crisp yellow safety nosing lip on leading edge of each tread
            nose_x = xb if xe > xs else xa
            b.add_box_bounds("fine", "mp_safety_amber", nose_x - 0.04, y0 + 0.12, step_z - 0.04, nose_x + 0.04, y1 - 0.12, step_z + 0.015)

    # 5. Industrial Utility Conduit Risers & 6 Glowing Warm Caged Work-Lamps illuminating the descent!
    for rx in (-3.35, 3.35):
        b.add_cylinder("fine", "mp_steel_satin", (rx, 3.65, -16.4), (rx, 3.65, 1.2), 0.10, 0.10, segs=8)
        b.add_cylinder("fine", "mp_mining_ochre", (rx + 0.24, 3.65, -16.4), (rx + 0.24, 3.65, 1.2), 0.075, 0.075, segs=8)

    lamp_coords = [
        (-5.3, 9.10, 2.35, (0.0, 1.0)),
        (5.3,  9.10, -1.65, (0.0, 1.0)),
        (-5.3, 9.10, -5.65, (0.0, 1.0)),
        (5.3,  9.10, -9.65, (0.0, 1.0)),
        (-5.3, 9.10, -13.65, (0.0, 1.0)),
        (0.0,  6.60, -7.85, (0.0, -1.0)),
    ]
    for lx, ly, lz, bdir in lamp_coords:
        b.add_caged_worklamp(lx, ly, lz, bracket_dir=bdir)

    # Wave 6F Tier-3 Switchback Scaffolding Rock-Anchor Plates, Column Flanges, Conduit Valves & Alcove Breaker
    # (ALL 4 stair flights, ALL 5 landings, rim entry bridge & catwalk portals kept 100% OPEN!)
    a = t3.Tier3Adapter(b, palette=_MP_T3_PALETTE)
    for cx in (-6.95, 6.95):
        for cy in (3.85, 9.35):
            t3.add_machined_anchor_flange(
                a, center=(cx, cy, -16.10), outer_r=0.44, inner_r=0.24, height=0.14,
                bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
        t3.add_recessed_hex_bolt_plate(
            a, center=(cx, -2.25, -4.2), width=0.95, height=0.78, thick=0.06,
            cols=2, rows=2, bolt_r=0.028, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_gusset_bracket_rib(
            a, center=(cx, 3.65, -8.35), length=0.78, height=0.68, thick=0.07, flange_w=0.18,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
    for rx in (-3.35, 3.35):
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(rx, 3.55, -8.2), pipe_r=0.11, bend_r=0.26, angle_deg=90.0, bolt_count=6,
            rot=(0.0, 0.0, 0.0), pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(rx, 3.45, -7.2), radius=0.18, spokes=5, stem_h=0.16,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent", body_mat="gunmetal", stem_mat="chrome",
        )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-5.85, 7.72, -6.95), width=0.64, height=0.48, depth=0.08, cols=4, rows=2,
        rot=(0.0, 0.0, math.pi), panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome",
        guard_mat="accent", led_mat="emi_amber",
    )
    t3.add_braided_hose_loom(
        a, p0=(-6.8, 3.7, -4.3), p1=(-2.2, 3.6, -4.6), p2=(+2.2, 3.6, -4.6), p3=(+6.8, 3.7, -4.3),
        radius=0.06, strands=2, n_clamps=4, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
    )
    for bx_g in (-6.85, -3.75):
        t3.add_fresnel_strobe_beacon(
            a, center=(bx_g, -1.72, 3.42), radius=0.14, height=0.26,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    return b.finish()


def build_mp_scaffolding_catwalk_span_24m(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """24m cantilevered grated pit-wall catwalk (X: -12..+12, Y: +3.8..+6.6, Z=0) w/ pipes, cables & lights."""
    b = MinePitBuilder("mp_scaffolding_catwalk_span_24m", mats)

    y0, y1 = 3.80, 6.60
    ym = 0.5 * (y0 + y1)

    # 1. Walkable 24m Grated Steel Catwalk Deck in 4 bolted 6m bays (exact portal match to switchback tower!)
    for i in range(4):
        xa = -12.0 + i * 6.0 + 0.04
        xb = xa + 5.92
        b.add_grate_deck(xa, y0, xb, y1, 0.0, bar_along="x", bar_pitch=0.28, thickness=0.16)

    # Continuous twin heavy steel underside I-beam stringers & Warren underside truss (Z = -1.65 .. -0.14)
    for sy in (y0 + 0.12, y1 - 0.12):
        b.add_box_bounds("steel", "mp_steel_forged", -12.0, sy - 0.11, -0.36, 12.0, sy + 0.11, -0.10)
        b.add_box_bounds("steel", "mp_steel_forged", -12.0, sy - 0.10, -1.68, 12.0, sy + 0.10, -1.46)
        # Diagonal Warren truss web members every 3m
        for k in range(8):
            xa = -12.0 + k * 3.0
            xb = xa + 3.0
            if k % 2 == 0:
                b.add_beam("fine", "mp_steel_forged", (xa, sy, -0.25), (xb, sy, -1.55), 0.10, 0.10)
            else:
                b.add_beam("fine", "mp_steel_forged", (xa, sy, -1.55), (xb, sy, -0.25), 0.10, 0.10)
            b.add_beam("fine", "mp_steel_forged", (xa, sy, -0.25), (xa, sy, -1.55), 0.10, 0.10)
        b.add_beam("fine", "mp_steel_forged", (12.0, sy, -0.25), (12.0, sy, -1.55), 0.10, 0.10)

    # 2. Four Heavy Cantilevered Rock-Wall Anchor Brackets & Knee-Braces gripping back into Y = -2.2m!
    for bx in (-9.0, -3.0, 3.0, 9.0):
        # Upper horizontal tie-back I-beam reaching back into battered retaining bench
        b.add_box_bounds("steel", "mp_steel_forged", bx - 0.16, -2.2, -0.44, bx + 0.16, y1, -0.12)
        # Lower horizontal strut
        b.add_box_bounds("steel", "mp_steel_forged", bx - 0.14, -1.8, -1.72, bx + 0.14, y1, -1.44)
        # Deep diagonal knee-brace transferring load into the concrete wall at Z = -4.2m!
        b.add_beam("steel", "mp_mining_ochre", (bx, -1.5, -4.2), (bx, y1 - 0.2, -1.55), 0.24, 0.26)
        # Heavy wall anchor bearing plate
        b.add_box_bounds("fine", "mp_steel_forged", bx - 0.48, -2.35, -0.82, bx + 0.48, -2.05, 0.22)
        b.add_box_bounds("fine", "mp_steel_forged", bx - 0.48, -1.70, -4.60, bx + 0.48, -1.35, -3.70)

    # 3. Double Brushed-Steel Guardrails along BOTH edges (open walkable portals at X = -12 and +12!)
    b.add_railing_run((-12.0, y0 + 0.08, 0.0), (12.0, y0 + 0.08, 0.0), height=1.15, post_spacing=2.4)
    b.add_railing_run((-12.0, y1 - 0.08, 0.0), (12.0, y1 - 0.08, 0.0), height=1.15, post_spacing=2.4)

    # 4. Twin Heavy Flanged Ore-Slurry / Compressed-Air Pipe Gantry slung beneath deck + Hanging Catenary Cables!
    for py, r_pipe, pslot in ((4.55, 0.26, "mp_mining_ochre"), (5.80, 0.20, "mp_steel_satin")):
        b.add_cylinder("steel", pslot, (-12.0, py, -0.95), (12.0, py, -0.95), r_pipe, r_pipe, segs=12)
        for fx in (-9.0, -3.0, 3.0, 9.0):
            b.add_cylinder("fine", "mp_steel_forged", (fx - 0.14, py, -0.95), (fx + 0.14, py, -0.95), r_pipe + 0.09, r_pipe + 0.09, segs=12)

    # Catenary hanging power cable loops under outer catwalk lip (Y = +6.55)
    for span_i in range(4):
        xa = -12.0 + span_i * 6.0
        n_seg = 6
        for k in range(n_seg):
            t0 = k / n_seg
            t1 = (k + 1) / n_seg
            x_a = xa + t0 * 6.0
            x_b = xa + t1 * 6.0
            z_a = -1.65 - 0.85 * math.sin(math.pi * t0)
            z_b = -1.65 - 0.85 * math.sin(math.pi * t1)
            b.add_cylinder("fine", "mp_rubber_belt", (x_a, y1 - 0.05, z_a), (x_b, y1 - 0.05, z_b), 0.055, 0.055, segs=6)

    # 5. Three Overhead Lamp Stanchion Arches + Caged Work-Lamps + Downward Pit Floodlights!
    for ax in (-8.0, 0.0, 8.0):
        b.add_box_bounds("steel", "mp_steel_forged", ax - 0.10, y0, 0.0, ax + 0.10, y0 + 0.18, 3.25)
        b.add_box_bounds("steel", "mp_steel_forged", ax - 0.10, y1 - 0.18, 0.0, ax + 0.10, y1, 3.25)
        b.add_box_bounds("steel", "mp_mining_ochre", ax - 0.12, y0, 3.08, ax + 0.12, y1, 3.30)
        b.add_caged_worklamp(ax, ym, 2.86, bracket_dir=(0.0, 0.0))
        # Downward quarry floodlight pod slung off outer catwalk face
        b.add_floodlight_head(ax, y1 + 0.34, -0.52, yaw_deg=0.0, pitch_deg=-58.0)

    # Wave 6F Tier-3 Cantilevered Catwalk Rock-Anchor Plates, Under-Deck Slurry Elbows, Gussets & Stanchion Beacons
    # (Full 24m walkable catwalk deck Y=3.8..6.6, Z=0..2.6m & X=+-12m portals kept 100% OPEN!)
    a = t3.Tier3Adapter(b, palette=_MP_T3_PALETTE)
    for bx in (-9.0, -3.0, 3.0, 9.0):
        t3.add_recessed_hex_bolt_plate(
            a, center=(bx, -2.08, -0.35), width=0.92, height=0.78, thick=0.06,
            cols=2, rows=2, bolt_r=0.028, rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_gusset_bracket_rib(
            a, center=(bx, 3.65, -1.55), length=0.82, height=0.70, thick=0.08, flange_w=0.20,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
    for px_v in (-6.0, 6.0):
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(px_v, 4.55, -0.95), pipe_r=0.22, bend_r=0.46, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, 0.0), pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(px_v, 6.45, -0.95), radius=0.22, spokes=5, stem_h=0.20,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent", body_mat="gunmetal", stem_mat="chrome",
        )
    t3.add_braided_hose_loom(
        a, p0=(-11.5, 5.2, -1.65), p1=(-4.0, 5.2, -2.10), p2=(+4.0, 5.2, -2.10), p3=(+11.5, 5.2, -1.65),
        radius=0.07, strands=3, n_clamps=5, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.0, 6.66, 1.35), width=0.62, height=0.48, depth=0.08, cols=4, rows=2,
        rot=(0.0, 0.0, 0.0), panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome",
        guard_mat="accent", led_mat="emi_amber",
    )
    for ax in (-8.0, 0.0, 8.0):
        t3.add_fresnel_strobe_beacon(
            a, center=(ax, y1 + 0.14, 2.86), radius=0.14, height=0.26,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    return b.finish()


def build_mp_pit_floor_bore_chamber_48m(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """48m x 48m engineered bottom-of-pit extraction deck (Z = 0 walkable, -5m skirt) w/ plasma-bore collar."""
    b = MinePitBuilder("mp_pit_floor_bore_chamber_48m", mats)

    # 1. Massive 48m x 48m poured-concrete extraction base (-5.0m battered skirt)
    b.add_frustum_box(
        "heavy", "mp_concrete_wall",
        z0=-5.0, z1=-0.45,
        bot_bounds=(-25.8, -25.8, 25.8, 25.8),
        top_bounds=(-24.0, -24.0, 24.0, 24.0),
    )
    # Recessed expansion-joint base
    b.add_box_bounds("raw", "mp_seam_dark", -24.0, -24.0, -0.45, 24.0, 24.0, -0.10)
    # 4 corner concrete deck pads leaving central bore shaft and 4 radiating walkway trenches clean
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            x0, x1 = min(sx * 2.8, sx * 23.8), max(sx * 2.8, sx * 23.8)
            y0, y1 = min(sy * 2.8, sy * 23.8), max(sy * 2.8, sy * 23.8)
            b.add_box_bounds("slab", "mp_concrete_deck", x0, y0, -0.32, x1, y1, 0.0)
            # Perimeter safety-amber deck lip stripe
            b.add_box_bounds("fine", "mp_safety_amber", x0, sy * 23.5 - 0.25, -0.02, x1, sy * 23.5 + 0.25, 0.04)
            b.add_box_bounds("fine", "mp_safety_amber", sx * 23.5 - 0.25, y0, -0.02, sx * 23.5 + 0.25, y1, 0.04)

    # 2. CENTRAL ARMORED PLASMA-BORE COLLAR (R = 9.5m Octagonal Thermal Containment Ring!)
    # Outer battered armored concrete containment collar (Z = 0.0 -> +2.4m)
    b.add_tapered_poly("heavy", "mp_concrete_wall", _oct_ring(10.6), _oct_ring(9.2), -0.4, 2.2)
    b.add_tapered_poly("steel", "mp_steel_forged", _oct_ring(9.4), _oct_ring(8.6), 2.1, 2.75)
    # Inner glowing electric-cyan plasma aperture ring + deep molten geothermal core pit!
    b.add_tapered_poly("raw", "mp_seam_dark", _oct_ring(7.4), _oct_ring(7.4), -5.0, 0.4)
    b.add_tapered_poly("raw", "mp_emi_geothermal", _oct_ring(5.6), _oct_ring(5.6), -4.4, -0.8)
    b.add_tapered_poly("raw", "mp_emi_plasma_cyan", _oct_ring(7.9), _oct_ring(7.6), 1.65, 2.35)
    # 8 Monumental Radial Hydraulic Stabilizer Pistons, Radiator Fins & Armored Blast Shields!
    for k in range(8):
        ang = math.tau * k / 8.0 + math.pi / 8.0
        ca, sa = math.cos(ang), math.sin(ang)
        # Massive armored radial pier buttress
        b.add_beam("steel", "mp_steel_forged", (ca * 11.4, sa * 11.4, 0.0), (ca * 8.4, sa * 8.4, 3.2), 1.55, 1.80)
        b.add_beam("steel", "mp_mining_ochre", (ca * 11.8, sa * 11.8, 0.6), (ca * 8.6, sa * 8.6, 3.55), 0.72, 0.72)
        # Chrome/satin hydraulic bore-stabilizer piston angled into the shaft
        b.add_cylinder("fine", "mp_steel_satin", (ca * 9.8, sa * 9.8, 2.9), (ca * 6.4, sa * 6.4, 1.3), 0.24, 0.20, segs=10)
        # glowing cyan plasma emitter lens pod on each rib
        b.add_box("raw", "mp_emi_plasma_cyan", (ca * 8.2, sa * 8.2, 2.9), (0.65, 0.65, 0.45), rot_deg=(0.0, 0.0, math.degrees(ang)))

    # 3. FOUR RADIATING WALKABLE GRATED-STEEL APPROACH WALKWAYS (+-X and +-Y, 4.8m wide, open portals at +-24m!)
    for sx in (-1.0, 1.0):
        xa, xb = min(sx * 10.6, sx * 24.0), max(sx * 10.6, sx * 24.0)
        b.add_grate_deck(xa, -2.4, xb, 2.4, 0.06, bar_along="y", bar_pitch=0.30)
        b.add_box_bounds("fine", "mp_safety_amber", xa, -2.55, 0.02, xb, -2.36, 0.12)
        b.add_box_bounds("fine", "mp_safety_amber", xa, 2.36, 0.02, xb, 2.55, 0.12)
        b.add_box_bounds("raw", "mp_emi_worklamp", xa + 1.5, -2.46, 0.08, xb - 1.5, -2.40, 0.13)
        b.add_box_bounds("raw", "mp_emi_worklamp", xa + 1.5, 2.40, 0.08, xb - 1.5, 2.46, 0.13)
    for sy in (-1.0, 1.0):
        ya, yb = min(sy * 10.6, sy * 24.0), max(sy * 10.6, sy * 24.0)
        b.add_grate_deck(-2.4, ya, 2.4, yb, 0.06, bar_along="x", bar_pitch=0.30)
        b.add_box_bounds("fine", "mp_safety_amber", -2.55, ya, 0.02, -2.36, yb, 0.12)
        b.add_box_bounds("fine", "mp_safety_amber", 2.36, ya, 0.02, 2.55, yb, 0.12)
        b.add_box_bounds("raw", "mp_emi_worklamp", -2.46, ya + 1.5, 0.08, -2.40, yb - 1.5, 0.13)
        b.add_box_bounds("raw", "mp_emi_worklamp", 2.40, ya + 1.5, 0.08, 2.46, yb - 1.5, 0.13)

    # Circular walkable service ring around the bore collar (R = 10.6 .. 13.4m)
    ring_pts_out = _oct_ring(13.4)
    for k in range(8):
        p0 = ring_pts_out[k]
        p1 = ring_pts_out[(k + 1) % 8]
        # Skip railing where 4 cardinal walkways meet ring
        if k in (0, 2, 4, 6):
            continue
        b.add_railing_run((p0[0] * 0.84, p0[1] * 0.84, 0.05), (p1[0] * 0.84, p1[1] * 0.84, 0.05), height=1.15, post_spacing=2.4)

    # 4. NE & SE QUADRANTS: TWIN HEAVY ROCK-CRUSHER ORE HOPPERS (+15.5, +-15.5)
    for sy in (-1.0, 1.0):
        hx, hy = 15.8, sy * 15.8
        # Heavy concrete foundation cradle & 4 forged-steel support legs
        b.add_box_bounds("slab", "mp_concrete_deck", hx - 5.2, hy - 5.2, 0.0, hx + 5.2, hy + 5.2, 0.75)
        for dx in (-3.8, 3.8):
            for dy in (-3.8, 3.8):
                b.add_box_bounds("steel", "mp_steel_forged", hx + dx - 0.45, hy + dy - 0.45, 0.7, hx + dx + 0.45, hy + dy + 0.45, 4.4)
        # Battered inverted-pyramid steel & ochre hopper funnel (Z = 2.4 -> 7.6m)
        b.add_frustum_box(
            "steel", "mp_mining_ochre",
            z0=2.2, z1=7.6,
            bot_bounds=(hx - 2.4, hy - 2.4, hx + 2.4, hy + 2.4),
            top_bounds=(hx - 4.8, hy - 4.8, hx + 4.8, hy + 4.8),
        )
        # Track M1 Overhaul: External vertical hopper stiffener ribs, horizontal tie collars & diagonal leg X-bracing!
        for rz_h, r_h in ((3.8, 3.2), (5.8, 4.1), (7.3, 4.92)):
            b.add_box_bounds("steel", "mp_steel_forged", hx - r_h, hy - r_h, rz_h - 0.18, hx + r_h, hy + r_h, rz_h + 0.18)
        for sd_x in (-1.0, 1.0):
            for sd_y in (-1.0, 1.0):
                b.add_beam("steel", "mp_steel_forged", (hx + sd_x * 2.45, hy + sd_y * 2.45, 2.2),
                           (hx + sd_x * 4.85, hy + sd_y * 4.85, 7.6), 0.36, 0.36)
            # Diagonal X-bracing between hopper steel support legs
            b.add_beam("fine", "mp_steel_forged", (hx + sd_x * 3.8, hy - 3.8, 0.8), (hx + sd_x * 3.8, hy + 3.8, 4.2), 0.16, 0.16)
            b.add_beam("fine", "mp_steel_forged", (hx + sd_x * 3.8, hy + 3.8, 0.8), (hx + sd_x * 3.8, hy - 3.8, 4.2), 0.16, 0.16)
        # Hydraulic vibrator/dump actuator cylinders bracing hopper throat
        b.add_cylinder("fine", "mp_steel_satin", (hx - 3.8, hy, 1.2), (hx - 2.6, hy, 3.6), 0.18, 0.14, segs=10)
        b.add_cylinder("fine", "mp_steel_satin", (hx, hy - 3.8, 1.2), (hx, hy - 2.6, 3.6), 0.18, 0.14, segs=10)
        # Heavy forged-steel grizzly sorting grate bars across hopper mouth + basalt ore mound!
        for gx in (-3.6, -2.4, -1.2, 0.0, 1.2, 2.4, 3.6):
            b.add_box_bounds("fine", "mp_steel_forged", hx + gx - 0.10, hy - 4.5, 7.45, hx + gx + 0.10, hy + 4.5, 7.75)
        b.add_tapered_poly("raw", "mp_basalt_ore", [(hx + p[0], hy + p[1]) for p in _oct_ring(4.1)],
                           [(hx + p[0], hy + p[1]) for p in _oct_ring(1.6)], 6.6, 8.6)
        # Discharge conveyor chute stub extending toward +X edge (+23.5m) to feed inclined ore conveyors!
        b.add_box_bounds("steel", "mp_corrugated_rust", hx + 1.8, hy - 1.65, 1.4, 23.6, hy + 1.65, 3.2)
        b.add_box_bounds("raw", "mp_signage_plate", hx - 4.9, hy - 1.8, 4.8, hx - 4.78, hy + 1.8, 6.2)

    # 5. NW QUADRANT: PRESSURIZED EXCAVATION LIFT BASE (-15.8, +15.8)
    lx, ly = -15.8, 15.8
    b.add_box_bounds("slab", "mp_concrete_deck", lx - 5.4, ly - 5.4, 0.0, lx + 5.4, ly + 5.4, 0.65)
    # 4 Tall Armored Lift Guide-Tower Columns (rising 14.5m high) w/ yellow-ochre cross-trusses
    for dx in (-4.4, 4.4):
        for dy in (-4.4, 4.4):
            b.add_box_bounds("steel", "mp_steel_forged", lx + dx - 0.45, ly + dy - 0.45, 0.6, lx + dx + 0.45, ly + dy + 0.45, 14.5)
    for hz in (4.5, 9.0, 13.8):
        b.add_box_bounds("steel", "mp_mining_ochre", lx - 4.6, ly - 4.6, hz - 0.35, lx + 4.6, ly - 4.2, hz + 0.35)
        b.add_box_bounds("steel", "mp_mining_ochre", lx - 4.6, ly + 4.2, hz - 0.35, lx + 4.6, ly + 4.6, hz + 0.35)
        b.add_box_bounds("steel", "mp_mining_ochre", lx - 4.6, ly - 4.6, hz - 0.35, lx - 4.2, ly + 4.6, hz + 0.35)
        b.add_box_bounds("steel", "mp_mining_ochre", lx + 4.2, ly - 4.6, hz - 0.35, lx + 4.6, ly + 4.6, hz + 0.35)
    # Track M1 Overhaul: Full diagonal X-bracing on NW lift guide tower + hoist sheave wheelhouse + radial coolant pipes!
    for za, zb in ((0.8, 4.5), (4.5, 9.0), (9.0, 13.8)):
        # Bracing on back (+Y) and outer (-X) faces, keeping front (-Y) and inner (+X) loading faces open
        b.add_beam("fine", "mp_steel_forged", (lx - 4.4, ly + 4.4, za), (lx + 4.4, ly + 4.4, zb), 0.16, 0.16)
        b.add_beam("fine", "mp_steel_forged", (lx + 4.4, ly + 4.4, za), (lx - 4.4, ly + 4.4, zb), 0.16, 0.16)
        b.add_beam("fine", "mp_steel_forged", (lx - 4.4, ly - 4.4, za), (lx - 4.4, ly + 4.4, zb), 0.16, 0.16)
        b.add_beam("fine", "mp_steel_forged", (lx - 4.4, ly + 4.4, za), (lx - 4.4, ly - 4.4, zb), 0.16, 0.16)
    # Overhead hoist sheave drums & wire cables descending to lift cage roof
    b.add_cylinder("steel", "mp_steel_satin", (lx - 2.0, ly, 13.9), (lx + 2.0, ly, 13.9), 0.82, 0.82, segs=14)
    for cx_c in (-1.4, +1.4):
        b.add_cylinder("fine", "mp_steel_satin", (lx + cx_c, ly, 5.7), (lx + cx_c, ly, 13.8), 0.08, 0.08, segs=8)
    # Four radial armored pressurized plasma-coolant surface pipe manifolds feeding central bore collar!
    for diag_a in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(diag_a)
        ca, sa = math.cos(rad), math.sin(rad)
        tx, ty = -sa, ca
        for off_p, r_p, slot_p in ((-0.55, 0.28, "mp_mining_ochre"), (+0.55, 0.22, "mp_steel_satin")):
            p_in = (ca * 10.6 + tx * off_p, sa * 10.6 + ty * off_p, 0.42)
            p_out = (ca * 22.8 + tx * off_p, sa * 22.8 + ty * off_p, 0.42)
            b.add_cylinder("steel", slot_p, p_in, p_out, r_p, r_p, segs=10)
            for rr_c in (12.8, 16.5, 20.2):
                pc = (ca * rr_c + tx * off_p, sa * rr_c + ty * off_p, 0.42)
                b.add_box("fine", "mp_steel_forged", pc, (0.36, 0.72, 0.72), rot_deg=(0.0, 0.0, diag_a))
    # Armored outer perimeter battered buttress ribs around the -5m floor skirt
    for sb_i in (-18.0, -9.0, 0.0, 9.0, 18.0):
        for sgn in (-1.0, 1.0):
            b.add_beam("heavy", "mp_concrete_wall", (sb_i, sgn * 25.9, -5.0), (sb_i, sgn * 24.1, -0.3), 1.1, 1.1)
            b.add_beam("heavy", "mp_concrete_wall", (sgn * 25.9, sb_i, -5.0), (sgn * 24.1, sb_i, -0.3), 1.1, 1.1)
    # Armored Freight Lift Cage parked at floor loading bay!
    b.add_grate_deck(lx - 3.8, ly - 3.8, lx + 3.8, ly + 3.8, 0.85, bar_along="x", bar_pitch=0.35)
    b.add_box_bounds("steel", "mp_corrugated_rust", lx - 3.9, ly + 3.5, 0.85, lx + 3.9, ly + 3.9, 5.4)
    b.add_box_bounds("steel", "mp_corrugated_rust", lx - 3.9, ly - 3.9, 0.85, lx - 3.5, ly + 3.9, 5.4)
    b.add_box_bounds("steel", "mp_steel_forged", lx - 4.0, ly - 4.0, 5.2, lx + 4.0, ly + 4.0, 5.75)
    # Twin red-orange lift safety beacons on crown
    b.add_cylinder("raw", "mp_emi_beacon", (lx - 4.4, ly - 4.4, 14.5), (lx - 4.4, ly - 4.4, 15.1), 0.24, 0.20, segs=8)
    b.add_cylinder("raw", "mp_emi_beacon", (lx + 4.4, ly - 4.4, 14.5), (lx + 4.4, ly - 4.4, 15.1), 0.24, 0.20, segs=8)

    # 6. SW QUADRANT: DRAINAGE SUMP GRATE BASIN & DEWATERING PUMP MANIFOLD (-15.8, -15.8)
    sx, sy = -15.8, -15.8
    # Deep recessed dark sump trench covered by heavy grated steel floor
    b.add_box_bounds("raw", "mp_seam_dark", sx - 5.2, sy - 5.2, -2.0, sx + 5.2, sy + 5.2, -0.35)
    b.add_grate_deck(sx - 5.0, sy - 5.0, sx + 5.0, sy + 5.0, 0.04, bar_along="y", bar_pitch=0.32)
    # Twin Heavy Dewatering Turbine Pump Skids & Pressurized Manifold Risers
    for px in (sx - 2.6, sx + 2.4):
        b.add_cylinder("steel", "mp_steel_forged", (px, sy - 3.2, 1.35), (px, sy + 2.2, 1.35), 1.05, 1.05, segs=14)
        b.add_cylinder("steel", "mp_mining_ochre", (px, sy - 1.2, 1.35), (px, sy + 0.6, 1.35), 1.16, 1.16, segs=14)
        b.add_cylinder("steel", "mp_steel_satin", (px, sy + 2.2, 1.35), (px, sy + 2.2, 6.2), 0.44, 0.44, segs=10)
    # Cross-header discharge pipe
    b.add_cylinder("steel", "mp_steel_satin", (sx - 3.4, sy + 2.2, 5.6), (sx + 3.4, sy + 2.2, 5.6), 0.48, 0.48, segs=10)

    # 7. Eight Perimeter Safety-Beacon Floodlight Stanchions illuminating the entire -48m pit floor!
    for fx, fy, fyaw in (
        (-22.5, -22.5, -45.0), (22.5, -22.5, 45.0),
        (-22.5,  22.5, -135.0), (22.5,  22.5, 135.0),
        (-22.5,  -4.2, -90.0), (22.5,  -4.2, 90.0),
        (-4.2,  -22.5, 0.0),   (-4.2,  22.5, 180.0),
    ):
        b.add_cylinder("steel", "mp_steel_forged", (fx, fy, 0.0), (fx, fy, 6.8), 0.22, 0.16, segs=8)
        b.add_floodlight_head(fx, fy, 6.65, yaw_deg=fyaw, pitch_deg=-36.0)
        b.add_cylinder("raw", "mp_emi_worklamp", (fx, fy, 6.95), (fx, fy, 7.35), 0.18, 0.18, segs=8)

    # Wave 6F Tier-3 Pit-Floor Bore Chamber Tie-Downs, Hydraulic Stabilizers, Dewatering Valves & Hopper Armor
    # (ALL 4 cardinal 4.8m walkways |X|<2.4 and |Y|<2.4 & bore collar service ring kept 100% OPEN!)
    a = t3.Tier3Adapter(b, palette=_MP_T3_PALETTE)
    for sx_d in (-1.0, 1.0):
        for sy_d in (-1.0, 1.0):
            t3.add_tie_down_d_ring_recess(
                a, center=(sx_d * 10.5, sy_d * 21.0, 0.02), size=0.60, depth=0.07, ring_r=0.16,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )
    for k in range(0, 8, 2):
        ang = math.tau * k / 8.0 + math.pi / 8.0
        ca, sa = math.cos(ang), math.sin(ang)
        t3.add_machined_anchor_flange(
            a, center=(ca * 11.4, sa * 11.4, 0.06), outer_r=0.82, inner_r=0.44, height=0.20,
            bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_telescoping_hydraulic_piston(
            a, p0=(ca * 10.2, sa * 10.2, 2.7), p1=(ca * 7.2, sa * 7.2, 1.6),
            barrel_r=0.22, extend_frac=0.45, stages=2,
            barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome", seal_mat="rubber",
        )
    for sy_h in (-1.0, 1.0):
        t3.add_corrugated_ribbed_sheet_panel(
            a, center=(15.8, sy_h * 11.2, 4.8), width=4.6, height=2.6, depth=0.14, ribs=11,
            rot=(0.0, 0.0, 0.0), sheet_mat="copper", frame_mat="gunmetal", rivet_mat="chrome",
        )
    # SW dewatering pump flanged manifolds & rotary shutoff valves
    for px_p in (-18.4, -13.4):
        t3.add_flanged_pipe_elbow_manifold(
            a, center=(px_p, -13.6, 5.4), pipe_r=0.38, bend_r=0.78, angle_deg=90.0, bolt_count=8,
            rot=(0.0, 0.0, 0.0), pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_rotary_handwheel_valve(
            a, center=(px_p, -12.6, 2.4), radius=0.34, spokes=5, stem_h=0.28,
            rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent", body_mat="gunmetal", stem_mat="chrome",
        )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-11.2, 15.8, 2.2), width=0.78, height=0.60, depth=0.12, cols=4, rows=2,
        rot=(0.0, 0.0, math.pi * 0.5), panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome",
        guard_mat="accent", led_mat="emi_amber",
    )
    t3.add_grated_trench_frame(
        a, center=(-8.5, -4.6, 0.01), length=8.0, width=0.52, depth=0.07, bar_pitch=0.16,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    for fx_b, fy_b in ((-22.5, -22.5), (22.5, -22.5), (-22.5, 22.5), (22.5, 22.5)):
        t3.add_fresnel_strobe_beacon(
            a, center=(fx_b, fy_b, 7.36), radius=0.20, height=0.36,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
        )
    return b.finish()


def build_mp_ore_conveyor_incline_32m(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """Steep enclosed steel-truss ore conveyor & bucket-hoist spine climbing +16.0m Z over +21.0m X run!

    Origin at bottom intake saddle (0, 0, 0) w/ -4m anchor plinth; top discharge portal at (+21.0, 0, +16.0).
    Angle = atan2(16, 21) = 37.3 deg; total physical length ~31.5m w/ intake & discharge headframes.
    """
    b = MinePitBuilder("mp_ore_conveyor_incline_32m", mats)

    dx_tot, dz_tot = 21.0, 16.0
    ang_rad = math.atan2(dz_tot, dx_tot)
    ang_deg = math.degrees(ang_rad)
    # Normal vector perpendicular-up to slope in XZ plane
    ca, sa = math.cos(ang_rad), math.sin(ang_rad)
    nx, nz = -sa, ca

    def _sp(t: float, y: float, n_off: float) -> tuple[float, float, float]:
        return (t * dx_tot + nx * n_off, y, t * dz_tot + nz * n_off)

    # 1. Bottom Intake Saddle Plinth (X = -2.2..+2.0, Z = -4.0..+2.8) + Top Discharge Hopper (+19.5..+24.2, Z = +14.5..+19.5)
    b.add_box_bounds("heavy", "mp_concrete_wall", -2.4, -2.8, -4.0, 2.2, 2.8, 0.35)
    b.add_box_bounds("steel", "mp_steel_forged", -2.2, -2.6, 0.3, 2.0, 2.6, 1.45)
    # Top steel discharge headframe & transfer chute
    b.add_box_bounds("steel", "mp_mining_ochre", 19.2, -2.75, 14.4, 24.4, 2.75, 19.6)
    b.add_box_bounds("steel", "mp_steel_forged", 19.0, -2.9, 13.8, 24.6, 2.9, 14.7)
    # Track M1 Overhaul: External I-beam exoskeleton ribs, dust-extractor louvers, tensioning cylinders & deck on headframe!
    for rx_h in (19.3, 21.8, 24.3):
        b.add_box_bounds("steel", "mp_steel_forged", rx_h - 0.22, -2.96, 14.3, rx_h + 0.22, 2.96, 19.85)
    b.add_box_bounds("steel", "mp_steel_forged", 19.1, -2.92, 19.45, 24.5, 2.92, 19.92)
    # Recessed exhaust louver grates on rear (+X = 24.4) and side flanks of discharge headframe
    for lz_h in (15.4, 16.2, 17.0, 17.8, 18.6):
        b.add_box_bounds("fine", "mp_steel_satin", 24.35, -1.85, lz_h - 0.14, 24.65, 1.85, lz_h + 0.14)
    # Twin external hydraulic belt-tensioning cylinders flanking the headframe drive shaft
    for sy_t in (-3.05, 3.05):
        b.add_cylinder("steel", "mp_steel_satin", (19.6, sy_t, 15.2), (23.8, sy_t, 15.2), 0.24, 0.20, segs=10)
        b.add_box_bounds("fine", "mp_steel_forged", 21.2, sy_t - 0.30, 14.8, 22.0, sy_t + 0.30, 15.6)
    # Cantilevered headframe inspection platform & railing at Z=14.4 + downward floodlight
    b.add_grate_deck(24.4, -2.6, 26.2, 2.6, 14.45, bar_along="y", bar_pitch=0.28)
    b.add_railing_run((26.1, -2.55, 14.45), (26.1, 2.55, 14.45), height=1.12, post_spacing=2.4)
    b.add_floodlight_head(24.5, 0.0, 19.2, yaw_deg=-90.0, pitch_deg=-42.0)
    b.add_box_bounds("raw", "mp_signage_plate", 20.0, -2.82, 16.0, 23.6, -2.72, 17.6)
    b.add_box_bounds("raw", "mp_signage_plate", 20.0, 2.72, 16.0, 23.6, 2.82, 17.6)

    # 2. Main Inclined Heavy Steel Box-Truss Gallery (Y in [-2.6, +2.6], climbing t in [-0.04..1.04])
    n_bays = 8
    for sy in (-2.55, 2.55):
        # Lower & upper longitudinal heavy chords
        b.add_beam("steel", "mp_steel_forged", _sp(-0.04, sy, 0.35), _sp(1.04, sy, 0.35), 0.28, 0.32)
        b.add_beam("steel", "mp_steel_forged", _sp(-0.04, sy, 3.65), _sp(1.04, sy, 3.65), 0.26, 0.28)
        b.add_beam("steel", "mp_mining_ochre", _sp(-0.02, sy, 1.95), _sp(1.02, sy, 1.95), 0.16, 0.20)
        for k in range(n_bays + 1):
            tk = k / n_bays
            b.add_beam("steel", "mp_steel_forged", _sp(tk, sy, 0.35), _sp(tk, sy, 3.65), 0.22, 0.22)
            if k < n_bays:
                t1 = (k + 1) / n_bays
                if k % 2 == 0:
                    b.add_beam("fine", "mp_steel_forged", _sp(tk, sy, 0.4), _sp(t1, sy, 3.6), 0.14, 0.14)
                else:
                    b.add_beam("fine", "mp_steel_forged", _sp(tk, sy, 3.6), _sp(t1, sy, 0.4), 0.14, 0.14)
    # Cross-beams at floor and roof of truss every bay
    for k in range(n_bays + 1):
        tk = k / n_bays
        b.add_beam("steel", "mp_steel_forged", _sp(tk, -2.55, 0.35), _sp(tk, 2.55, 0.35), 0.22, 0.24)
        b.add_beam("steel", "mp_steel_forged", _sp(tk, -2.55, 3.65), _sp(tk, 2.55, 3.65), 0.20, 0.22)

    # 3. Corrugated-Rust Upper Weather Hood covering upper 60% of gallery + Exposed Belt & Bucket-Hoist Flights!
    L_tot = math.hypot(dx_tot, dz_tot)
    mid_hood = _sp(0.50, -0.45, 3.62)
    b.add_box("steel", "mp_corrugated_rust", mid_hood, (L_tot * 0.96, 3.45, 0.28), rot_deg=(0.0, -ang_deg, 0.0))
    # Side hood skirts
    for sy_h in (-2.25, 1.35):
        sh_c = _sp(0.50, sy_h, 2.85)
        b.add_box("steel", "mp_corrugated_rust", sh_c, (L_tot * 0.94, 0.16, 1.55), rot_deg=(0.0, -ang_deg, 0.0))

    # Heavy Dark Rubber Conveyor Belt Bed (Y in [-1.85, +0.95])
    belt_c = _sp(0.50, -0.45, 0.85)
    b.add_box("raw", "mp_rubber_belt", belt_c, (L_tot * 1.02, 2.65, 0.28), rot_deg=(0.0, -ang_deg, 0.0))
    # 14 Heavy Forged-Steel Bucket-Hoist Cleats loaded with Dark Crushed Basalt Ore Chunks!
    for bi in range(14):
        tb = 0.05 + bi * (0.90 / 13.0)
        bc = _sp(tb, -0.45, 1.18)
        b.add_box("steel", "mp_mining_ochre", bc, (0.48, 2.45, 0.44), rot_deg=(0.0, -ang_deg, 0.0))
        oc = _sp(tb - 0.015, -0.45, 1.48)
        b.add_box("raw", "mp_basalt_ore", oc, (0.72, 2.05, 0.46), rot_deg=(0.0, -ang_deg + 10.0 * ((bi % 3) - 1), 12.0 * (bi % 2)))

    # 4. Side Grated Maintenance Catwalk & Handrail climbing alongside belt (Y in [+1.35, +2.45])!
    n_treads = 26
    for ti in range(n_treads):
        tt = (ti + 0.5) / n_treads
        tc = _sp(tt, 1.92, 0.62)
        b.add_box("raw", "mp_rusty_grate", tc, (0.86, 1.02, 0.08))
        b.add_box("fine", "mp_safety_amber", (tc[0] + 0.40, 1.92, tc[2] + 0.02), (0.06, 1.00, 0.06))
    b.add_railing_run(_sp(0.0, 2.46, 0.65), _sp(1.0, 2.46, 0.65), height=1.12, post_spacing=2.6)

    # 5. Twin Braced Steel A-Frame Trestle Support Bents plunging down to solid bench footings!
    for ts, foot_z in ((0.34, -4.5), (0.68, 1.5), (0.96, 9.5)):
        top_l = _sp(ts, -2.55, 0.35)
        top_r = _sp(ts, 2.55, 0.35)
        bot_l = (top_l[0], -3.65, foot_z)
        bot_r = (top_r[0], 3.65, foot_z)
        b.add_beam("steel", "mp_steel_forged", bot_l, top_l, 0.42, 0.42)
        b.add_beam("steel", "mp_steel_forged", bot_r, top_r, 0.42, 0.42)
        # Diagonal A-frame X-bracing between trestle legs
        mid_z = 0.5 * (foot_z + top_l[2])
        b.add_beam("fine", "mp_steel_forged", (top_l[0], -3.1, mid_z), (top_r[0], 3.1, mid_z), 0.18, 0.18)
        b.add_beam("fine", "mp_steel_forged", bot_l, (top_r[0], 3.1, mid_z), 0.14, 0.14)
        b.add_beam("fine", "mp_steel_forged", bot_r, (top_l[0], -3.1, mid_z), 0.14, 0.14)
        # Concrete anchor footpads
        b.add_box_bounds("slab", "mp_concrete_deck", bot_l[0] - 0.85, bot_l[1] - 0.85, foot_z - 2.0, bot_l[0] + 0.85, bot_l[1] + 0.85, foot_z + 0.35)
        b.add_box_bounds("slab", "mp_concrete_deck", bot_r[0] - 0.85, bot_r[1] - 0.85, foot_z - 2.0, bot_r[0] + 0.85, bot_r[1] + 0.85, foot_z + 0.35)

    # 6. Warm Amber Ridge Warning Lamps along upper conveyor truss!
    for tl in (0.16, 0.50, 0.84):
        lc = _sp(tl, 0.0, 4.05)
        b.add_cylinder("raw", "mp_emi_worklamp", (lc[0], lc[1], lc[2] - 0.12), (lc[0], lc[1], lc[2] + 0.24), 0.22, 0.22, segs=8)
    b.add_cylinder("raw", "mp_emi_beacon", (22.0, 0.0, 19.6), (22.0, 0.0, 20.2), 0.24, 0.20, segs=8)

    # Wave 6F Tier-3 Inclined Ore Conveyor Trestle Flanges, Tensioning Pistons, Headframe Armor & Dust Valves
    # (Side grated maintenance catwalk Y=1.35..2.45 & headframe platform X=24.4..26.2 kept 100% OPEN!)
    a = t3.Tier3Adapter(b, palette=_MP_T3_PALETTE)
    for ts_f, fz_f in ((0.34, -4.5), (0.68, 1.5), (0.96, 9.5)):
        tx_f = ts_f * dx_tot
        for sy_f in (-3.65, 3.65):
            t3.add_machined_anchor_flange(
                a, center=(tx_f, sy_f, fz_f + 0.36), outer_r=0.58, inner_r=0.30, height=0.16,
                bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
    for sy_h in (-1.0, 1.0):
        t3.add_telescoping_hydraulic_piston(
            a, p0=(19.8, sy_h * 2.95, 16.4), p1=(23.6, sy_h * 2.95, 16.4),
            barrel_r=0.18, extend_frac=0.42, stages=2,
            barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome", seal_mat="rubber",
        )
        t3.add_corrugated_ribbed_sheet_panel(
            a, center=(21.8, sy_h * 2.82, 18.2), width=4.2, height=1.8, depth=0.10, ribs=10,
            rot=(0.0, 0.0, 0.0), sheet_mat="copper", frame_mat="gunmetal", rivet_mat="chrome",
        )
        t3.add_gusset_bracket_rib(
            a, center=(24.5, sy_h * 2.1, 13.8), length=1.15, height=0.95, thick=0.10, flange_w=0.24,
            lightening_holes=2, rot=(0.0, 0.0, 0.0), mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(1.6, -2.6, 1.8), pipe_r=0.22, bend_r=0.46, angle_deg=90.0, bolt_count=8,
        rot=(0.0, 0.0, 0.0), pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_rotary_handwheel_valve(
        a, center=(0.4, -2.75, 1.1), radius=0.26, spokes=5, stem_h=0.22,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent", body_mat="gunmetal", stem_mat="chrome",
    )
    t3.add_recessed_hex_bolt_plate(
        a, center=(21.8, -2.85, 15.0), width=1.4, height=0.95, thick=0.07,
        cols=3, rows=2, bolt_r=0.032, rot=(math.pi * 0.5, 0.0, 0.0),
        plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-2.25, -1.4, 0.95), width=0.68, height=0.52, depth=0.10, cols=4, rows=2,
        rot=(0.0, 0.0, -math.pi * 0.5), panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome",
        guard_mat="accent", led_mat="emi_amber",
    )
    t3.add_braided_hose_loom(
        a, p0=_sp(0.10, -2.4, 0.25), p1=_sp(0.38, -2.4, -0.25),
        p2=_sp(0.68, -2.4, -0.25), p3=_sp(0.92, -2.4, 0.25),
        radius=0.09, strands=2, n_clamps=5, hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome",
    )
    t3.add_fresnel_strobe_beacon(
        a, center=(20.2, 0.0, 19.98), radius=0.20, height=0.36,
        base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
    )
    return b.finish()


# ---------------------------------------------------------------------------
# 5. Canonical 6-Module Registry, Cache Builder & GLB Exporter
# ---------------------------------------------------------------------------
MINE_PIT_SPECS: list[tuple[str, str, Callable[[dict[str, bpy.types.Material]], bpy.types.Mesh]]] = [
    ("mp_pit_retaining_bench_32m",           "32m x 16m-drop battered rock-bolted concrete/steel pit retaining bench w/ -4m toe embed", build_mp_pit_retaining_bench_32m),
    ("mp_pit_corner_buttress_16m",           "16m x 16m x 16m-drop octagonal corner buttress pier w/ cantilevered floodlight rig",       build_mp_pit_corner_buttress_16m),
    ("mp_scaffolding_switchback_descent_16m","100% walkable 16m-drop grated-steel switchback stair & scaffolding tower w/ work-lamps",   build_mp_scaffolding_switchback_descent_16m),
    ("mp_scaffolding_catwalk_span_24m",      "24m cantilevered grated pit-wall catwalk w/ ore pipes, cables & pit floodlights",          build_mp_scaffolding_catwalk_span_24m),
    ("mp_pit_floor_bore_chamber_48m",        "48m x 48m pit-floor extraction deck w/ glowing plasma-bore collar, hoppers & lift base",   build_mp_pit_floor_bore_chamber_48m),
    ("mp_ore_conveyor_incline_32m",          "Steep 16m-rise enclosed steel-truss ore conveyor & bucket-hoist spine w/ catwalk",         build_mp_ore_conveyor_incline_32m),
]


def build_mine_pit_kit_cache(
    mats: dict[str, bpy.types.Material] | None = None,
    *,
    export_dir: str | None = None,
    part_ids: list[str] | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, Any]]:
    """Builds all 6 Mine Pit Engineering PBR meshes in memory and optionally exports `.glb` + manifest."""
    if mats is None:
        mats = build_mine_pit_materials()
    if export_dir is not None:
        os.makedirs(export_dir, exist_ok=True)

    wanted = set(part_ids) if part_ids else None
    cache: dict[str, bpy.types.Mesh] = {}
    records: list[dict[str, Any]] = []
    t_all = time.time()
    total_tris = 0

    for idx, (pid, desc, fn) in enumerate(MINE_PIT_SPECS, start=1):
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

        glb_rel = f"SourceAssets/generated/loc_kit/mine_pit_kit/{pid}.glb"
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
            "ue_static_mesh": f"{MP_UE_FOLDER}/SM_{pid}.SM_{pid}",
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
                f"  [MP {idx:02d}/{len(MINE_PIT_SPECS):02d}] {pid:38s} | tris={tris:6,d} | "
                f"size={size_m[0]:5.1f}x{size_m[1]:5.1f}x{size_m[2]:4.1f}m | z=[{bmin[2]:5.1f},{bmax[2]:4.1f}] | "
                f"{size_bytes // 1024:4d} KB | {rec['build_s']:.2f}s",
                flush=True,
            )

    manifest: dict[str, Any] = {
        "schema_version": "1.0.0",
        "kit": "mine_pit_kit",
        "culture": "mine_pit_kit",
        "display_name": "Engineered Open-Pit Mine Retaining Walls, Walkable Scaffolding & Bore Chamber Kit (6 Modules)",
        "tier": "tier2_3_flagship_nanite",
        "ue_content_folder": MP_UE_FOLDER,
        "biome": "arden_temperate_universal",
        "design_laws": "Docs/MODULAR_GRAMMAR.md (Permanent Manmade Design Laws — ZERO dark_metal, ZERO bare slabs)",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "module_count": len(records),
        "total_unique_tris": total_tris,
        "build_elapsed_s": round(time.time() - t_all, 2),
        "modules": records,
        "parts": records,
    }

    if export_dir is not None:
        man_path = os.path.join(export_dir, "mine_pit_kit_manifest.json")
        with open(man_path, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[mine_pit_kit] Exported {len(records)} GLBs ({total_tris:,d} unique tris) -> {man_path} "
                f"in {manifest['build_elapsed_s']:.2f}s",
                flush=True,
            )
    return cache, manifest


def main() -> None:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    mats = build_mine_pit_materials()
    build_mine_pit_kit_cache(mats, export_dir=MP_OUT_DIR, verbose=True)


if __name__ == "__main__":
    main()
